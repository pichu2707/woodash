"""
Módulo de la página de datos de productos de WooDash.

Contiene ``DataPage``, la vista principal de consulta de productos.
Permite filtrar el catálogo de WooCommerce por rango de fechas,
rango de precio y producto padre, con paginación y exportación a CSV.

Mejoras 3.2:
- Paginación: controles Anterior / Página X / Siguiente sobre la tabla.
- Exportar CSV: genera un archivo con los productos visibles actualmente.
"""

import asyncio
import csv
import io
from datetime import date
from pathlib import Path

import flet as ft

from i18n.es import (
    DATA_EMPTY,
    DATA_EXPORT_CSV_BUTTON,
    DATA_EXPORT_CSV_ERROR,
    DATA_EXPORT_CSV_SUCCESS,
    DATA_FILTER_DATE_FROM,
    DATA_FILTER_DATE_LABEL,
    DATA_FILTER_DATE_TO,
    DATA_FILTER_ID_PLACEHOLDER,
    DATA_FILTER_PARENT_ALL,
    DATA_FILTER_PARENT_PLACEHOLDER,
    DATA_FILTER_PRICE_FROM,
    DATA_FILTER_PRICE_TO,
    DATA_FILTER_VARIATION_ALL,
    DATA_FILTER_VARIATION_PLACEHOLDER,
    DATA_PAGINATION_NEXT,
    DATA_PAGINATION_PAGE,
    DATA_PAGINATION_PREV,
    DATA_TABLE_COL_DATE,
    DATA_TABLE_COL_ID,
    DATA_TABLE_COL_NAME,
    DATA_TABLE_COL_PRICE,
    DATA_TABLE_COL_TYPE,
    DATA_TITLE,
    DATA_TOOLTIP_ANALYTICS,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, notify_success, require_auth

_PAGE_SIZE = 20  # productos por página


class DataPage(ft.View):
    """
    Vista de datos de productos (ruta ``/data``).

    Muestra una tabla con los productos de WooCommerce con filtros,
    paginación client-side y exportación a CSV.

    Requiere sesión autenticada en ``AppState``. Si no existe, redirige a ``/``.

    Attributes:
        _all_products: Lista completa de productos cargados desde la API.
        _current_page: Página actual del paginador (0-indexed).
    """

    def __init__(self, page: ft.Page, *, file_picker: ft.FilePicker | None) -> None:
        """
        Construye la vista de datos.

        Args:
            page: Instancia global de ``ft.Page``.
            file_picker: FilePicker registrado en ``page.overlay`` por ``main.py``.
                         ``None`` en el viewer móvil de Flet, donde FilePicker
                         no está soportado. En ese caso el botón CSV queda oculto.
        """
        self._all_products: list[dict] = []
        self._current_page: int = 0
        self._file_picker = file_picker

        super().__init__(
            route="/data",
            padding=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(DATA_TITLE, size=20, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.RECEIPT_LONG,
                                    tooltip="Pedidos por estado",
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/orders")
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.ANALYTICS,
                                    tooltip=DATA_TOOLTIP_ANALYTICS,
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/analytics")
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DASHBOARD,
                                    tooltip="Dashboard",
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/dashboard")
                                    ),
                                ),
                            ],
                            spacing=0,
                            tight=True,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                self._build_filters(page),
                self._build_pagination(),
                self._build_table(),
                self._build_csv_button(),
            ],
        )
        self._pg = page

        if not require_auth(page):
            return

        self._state = AppState.from_page(page)
        self._service = self._state.service
        asyncio.create_task(self._deferred_load_parents())  # noqa: RUF006

    def build_content(self, page: ft.Page) -> ft.Container:
        """
        Devuelve un ``ft.Container`` fresh con la página de datos completa.

        Usado por ``main.py`` para renderizar tanto en Android APK como en
        web/desktop con un único sistema de routing.

        Args:
            page: Instancia global de ``ft.Page``.

        Returns:
            ``ft.Container`` con scroll, filtros en cascada y paginación.
        """
        fresh = DataPage(page, file_picker=self._file_picker)
        return ft.Container(
            content=ft.Column(
                controls=fresh.controls,
                scroll=ft.ScrollMode.AUTO,
                spacing=12,
                expand=True,
            ),
            padding=20,
            expand=True,
        )

    # ------------------------------------------------------------------
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_filters(self, page: ft.Page) -> ft.Container:
        """
        Construye el panel de filtros en tres niveles:
        - Fechas y precio (server/client side)
        - ID exacto (campo de texto, prioridad máxima)
        - Producto padre (dropdown) + Variación (dropdown dependiente)

        Cuando se escribe un ID, los dropdowns se ignoran.
        Cuando se elige un padre, el dropdown de variación se actualiza.
        """
        self.date_from = ft.DatePicker(
            on_change=lambda _: self._apply_filters_and_render(),
            first_date=date(2000, 1, 1),
            last_date=date(2100, 12, 31),
        )
        self.date_to = ft.DatePicker(
            on_change=lambda _: self._apply_filters_and_render(),
            first_date=date(2000, 1, 1),
            last_date=date(2100, 12, 31),
        )

        self.price_from = ft.TextField(
            label=DATA_FILTER_PRICE_FROM,
            expand=True,
            on_change=lambda _: self._apply_filters_and_render(),
        )
        self.price_to = ft.TextField(
            label=DATA_FILTER_PRICE_TO,
            expand=True,
            on_change=lambda _: self._apply_filters_and_render(),
        )

        # Filtro por ID exacto — prioridad sobre los dropdowns
        self.id_filter = ft.TextField(
            label=DATA_FILTER_ID_PLACEHOLDER,
            expand=True,
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=lambda _: self._apply_filters_and_render(),
        )

        # Dropdown de producto padre — expand para ocupar ancho disponible
        self.parent_filter = ft.Dropdown(
            label=DATA_FILTER_PARENT_PLACEHOLDER,
            expand=True,
            options=[ft.dropdown.Option(key="todos", text=DATA_FILTER_PARENT_ALL)],
            on_select=self._on_parent_change,
        )

        # Dropdown de variación — dependiente del padre
        self.variation_filter = ft.Dropdown(
            label=DATA_FILTER_VARIATION_PLACEHOLDER,
            expand=True,
            disabled=True,
            options=[ft.dropdown.Option(key="todas", text=DATA_FILTER_VARIATION_ALL)],
            on_select=lambda _: self._apply_filters_and_render(),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    # Fechas
                    ft.Row(
                        controls=[
                            ft.Text(DATA_FILTER_DATE_LABEL),
                            ft.TextButton(
                                DATA_FILTER_DATE_FROM,
                                on_click=lambda _: self._pg.show_dialog(self.date_from),
                            ),
                            ft.TextButton(
                                DATA_FILTER_DATE_TO,
                                on_click=lambda _: self._pg.show_dialog(self.date_to),
                            ),
                        ],
                    ),
                    # Precio
                    ft.Row(controls=[self.price_from, self.price_to], spacing=8),
                    # ID
                    self.id_filter,
                    # Producto padre — ocupa todo el ancho
                    self.parent_filter,
                    # Variación — ocupa todo el ancho, debajo del padre
                    self.variation_filter,
                ],
                spacing=12,
            ),
            padding=ft.Padding(left=12, top=12, right=12, bottom=12),
        )

    def _build_pagination(self) -> ft.Row:
        """
        Construye la barra de paginación.

        Returns:
            ``ft.Row`` con botones Anterior, indicador de página y Siguiente.
        """
        self._btn_prev = ft.TextButton(
            DATA_PAGINATION_PREV,
            icon=ft.Icons.ARROW_BACK_IOS,
            on_click=self._prev_page,
            disabled=True,
        )
        self._page_label = ft.Text(f"{DATA_PAGINATION_PAGE} 1", size=14)
        self._btn_next = ft.TextButton(
            DATA_PAGINATION_NEXT,
            icon=ft.Icons.ARROW_FORWARD_IOS,
            icon_color=ft.Colors.PRIMARY,
            on_click=self._next_page,
            disabled=True,
        )
        return ft.Row(
            controls=[self._btn_prev, self._page_label, self._btn_next],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _build_table(self) -> ft.Column:
        """
        Construye el contenedor de productos como lista de tarjetas.

        Se usa una ``Column`` de tarjetas en lugar de ``DataTable`` para
        que sea completamente responsive en mobile: cada producto ocupa
        el ancho completo de la pantalla con sus campos apilados.
        """
        self._cards_column = ft.Column(
            spacing=8,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return self._cards_column

    def _build_csv_button(self) -> ft.Row:
        """
        Construye el botón de exportar a CSV.

        En el viewer móvil de Flet, FilePicker no está soportado,
        por lo que el botón queda oculto (visible=False).
        En desktop, web y APK compilado sí está disponible.
        """
        return ft.Row(
            controls=[
                ft.OutlinedButton(
                    DATA_EXPORT_CSV_BUTTON,
                    icon=ft.Icons.DOWNLOAD,
                    on_click=self._export_csv,
                    visible=self._file_picker is not None,
                )
            ],
            alignment=ft.MainAxisAlignment.END,
        )

    # ------------------------------------------------------------------
    # Carga y filtrado de datos
    # ------------------------------------------------------------------

    async def _deferred_load_parents(self) -> None:
        """
        Espera a que la vista esté montada y carga los productos sin bloquear la UI.

        La llamada a la API se ejecuta en un thread separado con
        ``asyncio.to_thread`` para no congelar el hilo principal de Flet.
        """
        await asyncio.sleep(0)
        if not self._service:
            return
        try:
            try:
                self._all_products = await asyncio.to_thread(
                    self._service.get_products, per_page=100
                )
                # Guardar en caché para uso offline
                await self._state.save_cache(self._pg, "cache_products", self._all_products)
            except Exception:
                # Sin red — intentar caché
                self._all_products = await self._state.load_cache(self._pg, "cache_products")
                if not self._all_products:
                    raise

            parents = [p for p in self._all_products if p.get("parent") == 0]
            self.parent_filter.options = [
                ft.dropdown.Option(key="todos", text=DATA_FILTER_PARENT_ALL),
            ] + [ft.dropdown.Option(key=str(p["id"]), text=p["name"]) for p in parents]
            self._apply_filters_and_render()
        except Exception as exc:
            notify_error(self._pg, str(exc))

    def _on_parent_change(self, e: ft.ControlEvent) -> None:
        """
        Manejador del dropdown de producto padre.

        Cuando se selecciona un padre, actualiza el dropdown de variación
        con las variaciones de ese padre y lo habilita.
        Cuando se selecciona «Todos», deshabilita y limpia el de variación.
        """
        parent_val = self.parent_filter.value

        if not parent_val or parent_val == "todos":
            # Sin padre: deshabilitar variación y limpiar selección
            self.variation_filter.options = [
                ft.dropdown.Option(key="todas", text=DATA_FILTER_VARIATION_ALL)
            ]
            self.variation_filter.value = None
            self.variation_filter.disabled = True
        else:
            parent_id = int(parent_val)
            variations = [p for p in self._all_products if p.get("parent") == parent_id]
            if variations:
                self.variation_filter.options = [
                    ft.dropdown.Option(key="todas", text=DATA_FILTER_VARIATION_ALL),
                ] + [ft.dropdown.Option(key=str(v["id"]), text=v["name"]) for v in variations]
                self.variation_filter.value = None
                self.variation_filter.disabled = False
            else:
                # Producto simple: no tiene variaciones
                self.variation_filter.options = [
                    ft.dropdown.Option(key="todas", text=DATA_FILTER_VARIATION_ALL)
                ]
                self.variation_filter.value = None
                self.variation_filter.disabled = True

        self._apply_filters_and_render()

    def _apply_filters_and_render(self) -> None:
        """
        Aplica todos los filtros client-side y actualiza la tabla.

        Orden de precedencia:
        1. ID exacto — si hay valor, ignora el resto de filtros de producto.
        2. Variación específica — filtra por ID de variación.
        3. Producto padre — muestra el padre + todas sus variaciones.
        4. Precio mínimo / máximo.
        5. Rango de fechas.
        """
        products = list(self._all_products)

        id_raw = (self.id_filter.value or "").strip()
        if id_raw:
            # Prioridad máxima: ID exacto
            try:
                target_id = int(id_raw)
                products = [p for p in products if p.get("id") == target_id]
            except ValueError:
                products = []
        else:
            # Filtro por variación específica (tiene prioridad sobre el padre)
            variation_val = self.variation_filter.value
            if variation_val and variation_val != "todas":
                variation_id = int(variation_val)
                products = [p for p in products if p.get("id") == variation_id]
            else:
                # Filtro por producto padre
                parent_val = self.parent_filter.value
                if parent_val and parent_val != "todos":
                    parent_id = int(parent_val)
                    # Incluir el padre mismo + todas sus variaciones
                    products = [
                        p
                        for p in products
                        if p.get("id") == parent_id or p.get("parent") == parent_id
                    ]

        # Filtro de precio (client-side, siempre aplicado)
        try:
            if self.price_from.value:
                price_min = float(self.price_from.value)
                products = [p for p in products if float(p.get("price") or 0) >= price_min]
            if self.price_to.value:
                price_max = float(self.price_to.value)
                products = [p for p in products if float(p.get("price") or 0) <= price_max]
        except ValueError:
            notify_error(self._pg, "Los valores de precio deben ser números.")
            return

        # Filtro de fechas (client-side)
        if self.date_from.value and self.date_to.value:
            d_from = (
                self.date_from.value.date()
                if hasattr(self.date_from.value, "date")
                else self.date_from.value
            )
            d_to = (
                self.date_to.value.date()
                if hasattr(self.date_to.value, "date")
                else self.date_to.value
            )
            products = [
                p
                for p in products
                if d_from <= date.fromisoformat((p.get("date_created") or "")[:10]) <= d_to
            ]

        self._filtered_products = products
        self._current_page = 0
        self._render_page()

    def _render_page(self) -> None:
        """
        Renderiza la página actual del paginador sobre la tabla.

        Calcula el slice de ``_filtered_products`` correspondiente a
        ``_current_page``, construye las filas y actualiza los controles
        de paginación.
        """
        products = getattr(self, "_filtered_products", self._all_products)
        total = len(products)
        start = self._current_page * _PAGE_SIZE
        end = start + _PAGE_SIZE
        page_products = products[start:end]

        def _row(label: str, value: str, value_color: str | None = None) -> ft.Row:
            return ft.Row(
                controls=[
                    ft.Text(label, size=12, color=ft.Colors.GREY_600, width=80),
                    ft.Text(
                        value,
                        size=13,
                        weight=ft.FontWeight.W_500,
                        color=value_color,
                        expand=True,
                        no_wrap=False,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.START,
            )

        def _card(p: dict) -> ft.Container:
            product_type = p.get("type", "")
            type_color = (
                ft.Colors.PURPLE_400
                if product_type == "variable"
                else ft.Colors.TEAL_400
                if product_type == "variation"
                else ft.Colors.BLUE_400
            )
            return ft.Container(
                content=ft.Column(
                    controls=[
                        _row(DATA_TABLE_COL_ID, str(p.get("id", ""))),
                        _row(DATA_TABLE_COL_NAME, p.get("name", "")),
                        _row(DATA_TABLE_COL_TYPE, product_type, type_color),
                        _row(DATA_TABLE_COL_PRICE, str(p.get("price", ""))),
                        _row(DATA_TABLE_COL_DATE, (p.get("date_created") or "").split("T")[0]),
                    ],
                    spacing=6,
                ),
                padding=12,
                bgcolor=ft.Colors.WHITE,
                border_radius=10,
                shadow=ft.BoxShadow(
                    blur_radius=4,
                    color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
                ),
            )

        if not page_products and total == 0:
            self._cards_column.controls = [
                ft.Container(
                    content=ft.Text(DATA_EMPTY, color=ft.Colors.GREY_500),
                    padding=16,
                )
            ]
        else:
            self._cards_column.controls = [_card(p) for p in page_products]

        total_pages = max(1, (total + _PAGE_SIZE - 1) // _PAGE_SIZE)
        self._page_label.value = f"{DATA_PAGINATION_PAGE} {self._current_page + 1} / {total_pages}"
        self._btn_prev.disabled = self._current_page == 0
        self._btn_next.disabled = end >= total
        self.update()

    # ------------------------------------------------------------------
    # Paginación
    # ------------------------------------------------------------------

    def _prev_page(self, e: ft.ControlEvent) -> None:
        """Retrocede a la página anterior si no está en la primera."""
        if self._current_page > 0:
            self._current_page -= 1
            self._render_page()

    def _next_page(self, e: ft.ControlEvent) -> None:
        """Avanza a la página siguiente si hay más productos."""
        products = getattr(self, "_filtered_products", self._all_products)
        if (self._current_page + 1) * _PAGE_SIZE < len(products):
            self._current_page += 1
            self._render_page()

    # ------------------------------------------------------------------
    # Exportar CSV
    # ------------------------------------------------------------------

    def _export_csv(self, e: ft.ControlEvent) -> None:
        """Dispara la exportación CSV como tarea async."""
        asyncio.create_task(self._export_csv_async())  # noqa: RUF006

    async def _export_csv_async(self) -> None:
        """
        Exporta los productos visibles a CSV.

        En desktop abre un diálogo "Guardar como" y escribe el archivo.
        En web y APK compilado, ``save_file(src_bytes=...)`` dispara la descarga.
        No disponible en el viewer móvil de Flet (file_picker es None).
        """
        if self._file_picker is None:
            return

        products = getattr(self, "_filtered_products", self._all_products)
        if not products:
            notify_error(self._pg, DATA_EMPTY)
            return

        try:
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(
                [
                    DATA_TABLE_COL_ID,
                    DATA_TABLE_COL_NAME,
                    DATA_TABLE_COL_TYPE,
                    DATA_TABLE_COL_PRICE,
                    DATA_TABLE_COL_DATE,
                ]
            )
            for p in products:
                writer.writerow(
                    [
                        p.get("id", ""),
                        p.get("name", ""),
                        p.get("type", ""),
                        p.get("price", ""),
                        (p.get("date_created") or "").split("T")[0],
                    ]
                )

            csv_bytes = output.getvalue().encode("utf-8-sig")  # BOM para Excel

            # save_file con src_bytes funciona en web, Android e iOS.
            # En desktop devuelve la ruta elegida y hay que escribir el archivo.
            save_path = await self._file_picker.save_file(
                dialog_title="Guardar productos como CSV",
                file_name="woodash_productos.csv",
                allowed_extensions=["csv"],
                src_bytes=csv_bytes,
            )

            # En desktop save_path es la ruta; en web/Android es None
            # porque el sistema ya gestionó la descarga con src_bytes.
            if save_path:
                Path(save_path).write_bytes(csv_bytes)
                notify_success(self._pg, f"{DATA_EXPORT_CSV_SUCCESS}\n{save_path}")
            else:
                notify_success(self._pg, DATA_EXPORT_CSV_SUCCESS)

        except Exception as exc:
            notify_error(self._pg, f"{DATA_EXPORT_CSV_ERROR}\n{exc}")


def _build_android_data(page: ft.Page) -> None:
    """Página de productos para Android — Container+Column fresh."""
    import asyncio
    from services.app_state import AppState
    from i18n.es import DATA_TITLE, DATA_EMPTY, DATA_FILTER_PRICE_LABEL

    state = AppState.from_page(page)
    navigate = page.data.get("navigate") if page.data else None

    all_products: list = []
    status_text = ft.Text("Cargando productos...", color=ft.Colors.BLUE_600)
    products_col = ft.Column([], spacing=6, scroll=ft.ScrollMode.AUTO)
    search_field = ft.TextField(label="Buscar producto", expand=True)
    price_from = ft.TextField(label="Precio desde", width=120, keyboard_type=ft.KeyboardType.NUMBER)
    price_to = ft.TextField(label="Precio hasta", width=120, keyboard_type=ft.KeyboardType.NUMBER)

    def render_products(products):
        products_col.controls.clear()
        query = search_field.value.strip().lower()
        p_from = float(price_from.value) if price_from.value else None
        p_to = float(price_to.value) if price_to.value else None

        filtered = products
        if query:
            filtered = [p for p in filtered if query in p.get("name", "").lower()]
        if p_from is not None:
            filtered = [p for p in filtered if float(p.get("price") or 0) >= p_from]
        if p_to is not None:
            filtered = [p for p in filtered if float(p.get("price") or 0) <= p_to]

        if not filtered:
            products_col.controls.append(ft.Text(DATA_EMPTY, color=ft.Colors.GREY_600))
        for p in filtered:
            name = p.get("name", "Sin nombre")
            price = p.get("price", "0")
            stock = p.get("stock_quantity", "N/A")
            sku = p.get("sku", "")
            pid = p.get("id", "")
            ptype = p.get("type", "")
            products_col.controls.append(ft.Text(
                f"#{pid} · {name}\n{price}€ · Stock: {stock} · {ptype}{' · ' + sku if sku else ''}",
                size=13,
            ))
            products_col.controls.append(ft.Divider(height=1))
        page.update()

    def on_search_change(e):
        render_products(all_products)

    search_field.on_change = on_search_change
    price_from.on_change = on_search_change
    price_to.on_change = on_search_change

    async def load_data():
        nonlocal all_products
        try:
            svc = state.service
            all_products = await asyncio.to_thread(svc.get_products, per_page=50)
            status_text.value = f"{len(all_products)} productos"
            render_products(all_products)
        except Exception as ex:
            status_text.value = f"Error: {ex}"
            page.update()

    async def go_back(e):
        if navigate:
            await navigate("/dashboard")

    page.add(ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(DATA_TITLE, size=28, weight=ft.FontWeight.BOLD),
                ft.TextButton("← Dashboard", on_click=go_back),
                search_field,
                ft.Text(DATA_FILTER_PRICE_LABEL, size=13, color=ft.Colors.GREY_600),
                ft.Row([price_from, price_to], spacing=8),
                ft.Divider(),
                status_text,
                products_col,
            ],
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
            expand=True,
        ),
        padding=20,
        expand=True,
    ))

    asyncio.create_task(load_data())
