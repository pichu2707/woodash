"""
Módulo de la página de datos de productos de WooDash.

Contiene ``DataPage``, la vista principal de consulta de productos.
Permite filtrar el catálogo de WooCommerce por rango de fechas,
rango de precio y producto padre, mostrando los resultados en una tabla.

Toda la comunicación con la API se delega a ``WooCommerceService``
a través de ``AppState``. Esta página solo gestiona la UI y los filtros.
"""

import flet as ft
from datetime import date

from i18n.es import (
    DATA_TITLE, DATA_FILTER_DATE_LABEL, DATA_FILTER_DATE_FROM, DATA_FILTER_DATE_TO,
    DATA_FILTER_PRICE_FROM, DATA_FILTER_PRICE_TO, DATA_FILTER_PARENT_ALL,
    DATA_FILTER_PARENT_PLACEHOLDER, DATA_TABLE_COL_ID, DATA_TABLE_COL_NAME,
    DATA_TABLE_COL_TYPE, DATA_TABLE_COL_PRICE, DATA_TABLE_COL_DATE,
    DATA_TOOLTIP_ANALYTICS, ERROR_NO_CONNECTION,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, require_auth


class DataPage(ft.View):
    """
    Vista de datos de productos (ruta ``/data``).

    Muestra una tabla con los productos de la tienda WooCommerce conectada,
    con filtros por rango de fechas, precio y producto padre.

    Requiere sesión autenticada en ``AppState``. Si no existe, redirige a ``/``.
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de datos.

        Inicializa el layout con encabezado, filtros y tabla vacía.
        Después de montar la vista, verifica la sesión y carga los
        productos padre para el dropdown de filtro.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        super().__init__(
            route="/data",
            padding=20,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(DATA_TITLE, size=30, weight=ft.FontWeight.BOLD),
                        ft.IconButton(
                            icon=ft.Icons.ANALYTICS,
                            tooltip=DATA_TOOLTIP_ANALYTICS,
                            on_click=lambda _: page.go("/analytics"),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                self._build_filters(page),
                self._build_table(),
            ],
        )
        self.page = page

        if not require_auth(page):
            return

        self._state = AppState.from_page(page)
        self._service = self._state.service
        self._load_parent_products()

    # ------------------------------------------------------------------
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_filters(self, page: ft.Page) -> ft.Container:
        """
        Construye el panel de filtros.

        Crea los ``DatePicker``, ``TextField`` de precio y el ``Dropdown``
        de producto padre como atributos de instancia. Los ``DatePicker``
        se añaden al ``page.overlay`` para que puedan mostrarse sobre el
        contenido de la página.

        Args:
            page: Necesaria para acceder a ``page.overlay``.

        Returns:
            ``ft.Container`` con el layout de filtros en filas.
        """
        self.date_from = ft.DatePicker(
            on_change=lambda _: self._update_data(),
            first_date=date(2000, 1, 1),
            last_date=date(2100, 12, 31),
        )
        self.date_to = ft.DatePicker(
            on_change=lambda _: self._update_data(),
            first_date=date(2000, 1, 1),
            last_date=date(2100, 12, 31),
        )
        page.overlay.extend([self.date_from, self.date_to])

        self.price_from = ft.TextField(
            label=DATA_FILTER_PRICE_FROM,
            width=150,
            on_change=lambda _: self._update_data(),
        )
        self.price_to = ft.TextField(
            label=DATA_FILTER_PRICE_TO,
            width=150,
            on_change=lambda _: self._update_data(),
        )
        self.parent_filter = ft.Dropdown(
            label=DATA_FILTER_PARENT_PLACEHOLDER,
            width=300,
            options=[ft.dropdown.Option("todos", DATA_FILTER_PARENT_ALL)],
            on_change=lambda _: self._update_data(),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(DATA_FILTER_DATE_LABEL),
                            ft.TextButton(
                                DATA_FILTER_DATE_FROM,
                                on_click=lambda _: self.date_from.pick_date(),
                            ),
                            ft.TextButton(
                                DATA_FILTER_DATE_TO,
                                on_click=lambda _: self.date_to.pick_date(),
                            ),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            self.price_from,
                            self.price_to,
                        ]
                    ),
                    self.parent_filter,
                ],
                spacing=20,
            ),
            padding=ft.Padding(all=20),
        )

    def _build_table(self) -> ft.DataTable:
        """
        Construye la tabla de datos vacía con las columnas fijas.

        Returns:
            ``ft.DataTable`` con columnas definidas y sin filas.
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
        )
        return self.data_table

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    def _load_parent_products(self) -> None:
        """
        Carga los productos padre en el dropdown de filtro.

        Llama a ``WooCommerceService.get_parent_products`` y construye
        las opciones del dropdown. La opción "Todos" siempre es la primera.
        Los errores de red se muestran con ``notify_error``.
        """
        if not self._service:
            return
        try:
            products = self._service.get_parent_products()
            self.parent_filter.options = [
                ft.dropdown.Option("todos", DATA_FILTER_PARENT_ALL)
            ] + [
                ft.dropdown.Option(str(p["id"]), p["name"])
                for p in products
            ]
            self.update()
        except Exception as exc:
            notify_error(self.page, str(exc))

    def _update_data(self) -> None:
        """
        Consulta la API con los filtros activos y actualiza la tabla.

        Lee los valores actuales de todos los controles de filtro,
        construye los argumentos para ``WooCommerceService.get_products``
        y reemplaza las filas de la tabla con los resultados.

        El filtro de precio se aplica en el servicio (client-side) porque
        la API de WooCommerce v3 no lo soporta en el servidor.
        Los errores de red se muestran con ``notify_error``.
        """
        if not self._service:
            notify_error(self.page, ERROR_NO_CONNECTION)
            return

        date_from = self.date_from.value.date() if self.date_from.value else None
        date_to = self.date_to.value.date() if self.date_to.value else None

        parent_id: int | None = None
        if self.parent_filter.value and self.parent_filter.value != "todos":
            parent_id = int(self.parent_filter.value)

        price_min: float | None = None
        price_max: float | None = None
        try:
            if self.price_from.value:
                price_min = float(self.price_from.value)
            if self.price_to.value:
                price_max = float(self.price_to.value)
        except ValueError:
            notify_error(self.page, "Los valores de precio deben ser números.")
            return

        try:
            products = self._service.get_products(
                date_from=date_from,
                date_to=date_to,
                parent_id=parent_id,
                price_min=price_min,
                price_max=price_max,
            )
            self.data_table.rows = [
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(p["id"]))),
                        ft.DataCell(ft.Text(p.get("name", ""))),
                        ft.DataCell(ft.Text(p.get("type", ""))),
                        ft.DataCell(ft.Text(str(p.get("price", "")))),
                        ft.DataCell(ft.Text((p.get("date_created") or "").split("T")[0])),
                    ]
                )
                for p in products
            ]
            self.update()
        except Exception as exc:
            notify_error(self.page, str(exc))
