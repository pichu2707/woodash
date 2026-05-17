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
    DATA_TITLE, DATA_FILTER_DATE_LABEL, DATA_FILTER_DATE_FROM, DATA_FILTER_DATE_TO,
    DATA_FILTER_PRICE_FROM, DATA_FILTER_PRICE_TO, DATA_FILTER_PARENT_ALL,
    DATA_FILTER_PARENT_PLACEHOLDER, DATA_TABLE_COL_ID, DATA_TABLE_COL_NAME,
    DATA_TABLE_COL_TYPE, DATA_TABLE_COL_PRICE, DATA_TABLE_COL_DATE,
    DATA_TOOLTIP_ANALYTICS, ERROR_NO_CONNECTION,
    DATA_PAGINATION_PAGE, DATA_PAGINATION_PREV, DATA_PAGINATION_NEXT,
    DATA_EXPORT_CSV_BUTTON, DATA_EXPORT_CSV_SUCCESS, DATA_EXPORT_CSV_ERROR,
    DATA_EMPTY,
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

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de datos.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        self._all_products: list[dict] = []
        self._current_page: int = 0

        super().__init__(
            route="/data",
            padding=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(DATA_TITLE, size=30, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                        ft.IconButton(
                            icon=ft.Icons.ANALYTICS,
                            tooltip=DATA_TOOLTIP_ANALYTICS,
                            on_click=lambda _: asyncio.create_task(page.push_route("/analytics")),
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DASHBOARD,
                            tooltip="Dashboard",
                            on_click=lambda _: asyncio.create_task(page.push_route("/dashboard")),
                        ),
                            ],
                            spacing=0,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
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
        asyncio.create_task(self._deferred_load_parents())

    # ------------------------------------------------------------------
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_filters(self, page: ft.Page) -> ft.Container:
        """
        Construye el panel de filtros (fechas, precio, producto padre).

        Args:
            page: Necesaria para acceder a ``page.overlay``.

        Returns:
            ``ft.Container`` con el layout de filtros.
        """
        self.date_from = ft.DatePicker(
            on_change=lambda _: self._fetch_and_render(),
            first_date=date(2000, 1, 1),
            last_date=date(2100, 12, 31),
        )
        self.date_to = ft.DatePicker(
            on_change=lambda _: self._fetch_and_render(),
            first_date=date(2000, 1, 1),
            last_date=date(2100, 12, 31),
        )
        self.price_from = ft.TextField(
            label=DATA_FILTER_PRICE_FROM,
            width=150,
            on_change=lambda _: self._apply_filters_and_render(),
        )
        self.price_to = ft.TextField(
            label=DATA_FILTER_PRICE_TO,
            width=150,
            on_change=lambda _: self._apply_filters_and_render(),
        )
        self.parent_filter = ft.DropdownM2(
            label=DATA_FILTER_PARENT_PLACEHOLDER,
            width=300,
            options=[ft.dropdownm2.Option(key="todos", text=DATA_FILTER_PARENT_ALL)],
            on_change=lambda _: self._fetch_and_render(),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(DATA_FILTER_DATE_LABEL),
                            ft.TextButton(DATA_FILTER_DATE_FROM, on_click=lambda _: self._pg.show_dialog(self.date_from)),
                            ft.TextButton(DATA_FILTER_DATE_TO, on_click=lambda _: self._pg.show_dialog(self.date_to)),
                        ]
                    ),
                    ft.Row(controls=[self.price_from, self.price_to]),
                    self.parent_filter,
                ],
                spacing=20,
            ),
            padding=ft.Padding(left=20, top=20, right=20, bottom=20),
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

    def _build_table(self) -> ft.DataTable:
        """
        Construye la tabla de datos vacía.

        Returns:
            ``ft.DataTable`` con columnas fijas y sin filas.
        """
        self.data_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text(DATA_TABLE_COL_ID)),
                ft.DataColumn(ft.Text(DATA_TABLE_COL_NAME)),
                ft.DataColumn(ft.Text(DATA_TABLE_COL_TYPE)),
                ft.DataColumn(ft.Text(DATA_TABLE_COL_PRICE)),
                ft.DataColumn(ft.Text(DATA_TABLE_COL_DATE)),
            ],
            rows=[],
            expand=True,
        )
        return self.data_table

    def _build_csv_button(self) -> ft.Row:
        """
        Construye el botón de exportar a CSV.

        Returns:
            ``ft.Row`` alineado a la derecha con el botón de exportación.
        """
        return ft.Row(
            controls=[
                ft.OutlinedButton(
                    DATA_EXPORT_CSV_BUTTON,
                    icon=ft.Icons.DOWNLOAD,
                    on_click=self._export_csv,
                )
            ],
            alignment=ft.MainAxisAlignment.END,
        )

    # ------------------------------------------------------------------
    # Carga y filtrado de datos
    # ------------------------------------------------------------------

    async def _deferred_load_parents(self) -> None:
        """Espera a que la vista esté montada y luego carga productos padre."""
        await asyncio.sleep(0)
        self._load_parent_products()

    def _load_parent_products(self) -> None:
        """Carga los productos padre en el dropdown de filtro."""
        if not self._service:
            return
        try:
            products = self._service.get_parent_products()
            self.parent_filter.options = [
                ft.dropdownm2.Option(key="todos", text=DATA_FILTER_PARENT_ALL)
            ] + [ft.dropdownm2.Option(key=str(p["id"]), text=p["name"]) for p in products]
            self.update()
        except Exception as exc:
            notify_error(self._pg, str(exc))

    def _fetch_and_render(self) -> None:
        """
        Llama a la API con los filtros server-side activos y renderiza.

        Reemplaza ``_all_products`` con la respuesta, reinicia la paginación
        y delega el filtrado client-side a ``_apply_filters_and_render``.
        """
        if not self._service:
            notify_error(self._pg, ERROR_NO_CONNECTION)
            return

        date_from = self.date_from.value.date() if self.date_from.value else None
        date_to = self.date_to.value.date() if self.date_to.value else None

        parent_id: int | None = None
        if self.parent_filter.value and self.parent_filter.value != "todos":
            parent_id = int(self.parent_filter.value)

        try:
            self._all_products = self._service.get_products(
                date_from=date_from,
                date_to=date_to,
                parent_id=parent_id,
                per_page=100,
            )
            self._current_page = 0
            self._apply_filters_and_render()
        except Exception as exc:
            notify_error(self._pg, str(exc))

    def _apply_filters_and_render(self) -> None:
        """
        Aplica los filtros client-side (precio) y actualiza la tabla.

        No llama a la API — opera sobre ``_all_products`` ya cargados.
        Reinicia la paginación al primer página al cambiar el filtro de precio.
        """
        products = self._all_products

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

        if not page_products and total == 0:
            self.data_table.rows = [
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(DATA_EMPTY, color=ft.Colors.GREY_500)),
                    ft.DataCell(ft.Text("")),
                    ft.DataCell(ft.Text("")),
                    ft.DataCell(ft.Text("")),
                    ft.DataCell(ft.Text("")),
                ])
            ]
        else:
            self.data_table.rows = [
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(p["id"]))),
                    ft.DataCell(ft.Text(p.get("name", ""))),
                    ft.DataCell(ft.Text(p.get("type", ""))),
                    ft.DataCell(ft.Text(str(p.get("price", "")))),
                    ft.DataCell(ft.Text((p.get("date_created") or "").split("T")[0])),
                ])
                for p in page_products
            ]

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
        """
        Exporta los productos visibles actualmente a un archivo CSV.

        Genera el CSV en memoria, lo guarda en el directorio de descargas
        del usuario y notifica el resultado.

        El archivo se llama ``woodash_productos.csv`` y contiene las mismas
        columnas que la tabla: ID, Producto, Tipo, Precio, Fecha.

        Args:
            e: Evento de click del botón.
        """
        products = getattr(self, "_filtered_products", self._all_products)
        if not products:
            notify_error(self._pg, DATA_EMPTY)
            return

        try:
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                DATA_TABLE_COL_ID, DATA_TABLE_COL_NAME,
                DATA_TABLE_COL_TYPE, DATA_TABLE_COL_PRICE, DATA_TABLE_COL_DATE,
            ])
            for p in products:
                writer.writerow([
                    p.get("id", ""),
                    p.get("name", ""),
                    p.get("type", ""),
                    p.get("price", ""),
                    (p.get("date_created") or "").split("T")[0],
                ])

            # Guardar en el directorio home del usuario
            csv_path = Path.home() / "woodash_productos.csv"
            csv_path.write_text(output.getvalue(), encoding="utf-8-sig")  # BOM para Excel
            notify_success(self._pg, f"{DATA_EXPORT_CSV_SUCCESS}\n{csv_path}")
        except Exception as exc:
            notify_error(self._pg, f"{DATA_EXPORT_CSV_ERROR}\n{exc}")
