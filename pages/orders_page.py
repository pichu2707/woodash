"""
Módulo de la página de análisis de pedidos por estado.

Contiene ``OrdersPage``, la vista dedicada al análisis de pedidos
agrupados por su estado (completado, pendiente, en proceso, devuelto…).

Secciones:
- KPIs por estado: número de pedidos e importe total de cada estado.
- Gráfico de barras: productos más vendidos filtrado por estado.
- Gráfico de ingresos por estado: comparativa visual de importes.
- Filtros: estado de pedido + producto específico.
- Tabla de pedidos: lista detallada según los filtros activos.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

import flet as ft

from i18n.es import (
    ORDERS_CHART_BY_STATUS,
    ORDERS_CHART_PRODUCTS_BY_STATUS,
    ORDERS_CHART_REVENUE_BY_STATUS,
    ORDERS_FILTER_ALL_PRODUCTS,
    ORDERS_FILTER_PRODUCT,
    ORDERS_FILTER_STATUS,
    ORDERS_KPI_ORDERS,
    ORDERS_KPI_REVENUE,
    ORDERS_STATUS_ALL,
    ORDERS_STATUS_CANCELLED,
    ORDERS_STATUS_COMPLETED,
    ORDERS_STATUS_FAILED,
    ORDERS_STATUS_ON_HOLD,
    ORDERS_STATUS_PENDING,
    ORDERS_STATUS_PROCESSING,
    ORDERS_STATUS_REFUNDED,
    ORDERS_TABLE_COL_CLIENT,
    ORDERS_TABLE_COL_DATE,
    ORDERS_TABLE_COL_PRODUCTS,
    ORDERS_TABLE_COL_TOTAL,
    ORDERS_TABLE_EMPTY,
    ORDERS_TITLE,
    ORDERS_TOOLTIP_ANALYTICS,
    ORDERS_TOOLTIP_DASHBOARD,
    ORDERS_TOOLTIP_DATA,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, require_auth

# Mapa estado WooCommerce → etiqueta legible + color
_STATUS_META: dict[str, tuple[str, str]] = {
    "completed":  (ORDERS_STATUS_COMPLETED,  ft.Colors.GREEN_500),
    "processing": (ORDERS_STATUS_PROCESSING, ft.Colors.BLUE_500),
    "pending":    (ORDERS_STATUS_PENDING,    ft.Colors.ORANGE_500),
    "refunded":   (ORDERS_STATUS_REFUNDED,   ft.Colors.RED_400),
    "cancelled":  (ORDERS_STATUS_CANCELLED,  ft.Colors.GREY_500),
    "on-hold":    (ORDERS_STATUS_ON_HOLD,    ft.Colors.PURPLE_400),
    "failed":     (ORDERS_STATUS_FAILED,     ft.Colors.RED_700),
}

_CHART_COLORS = [
    ft.Colors.GREEN_400,
    ft.Colors.BLUE_400,
    ft.Colors.ORANGE_400,
    ft.Colors.RED_400,
    ft.Colors.GREY_400,
    ft.Colors.PURPLE_400,
    ft.Colors.RED_700,
]

_PAGE_SIZE = 15


class OrdersPage(ft.View):
    """
    Vista de análisis de pedidos por estado (ruta ``/orders``).

    Carga todos los pedidos de los últimos 30 días y permite
    filtrarlos por estado y por producto.

    Requiere sesión autenticada en ``AppState``.
    """

    def __init__(self, page: ft.Page) -> None:
        self._all_orders: list[dict] = []
        self._all_products: list[dict] = []
        self._current_page: int = 0

        super().__init__(
            route="/orders",
            padding=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(ORDERS_TITLE, size=20, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.DASHBOARD,
                                    tooltip=ORDERS_TOOLTIP_DASHBOARD,
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/dashboard")
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.TABLE_CHART,
                                    tooltip=ORDERS_TOOLTIP_DATA,
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/data")
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.ANALYTICS,
                                    tooltip=ORDERS_TOOLTIP_ANALYTICS,
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/analytics")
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
                self._build_loading(),
            ],
        )
        self._pg = page

        if not require_auth(page):
            return

        self._service = AppState.from_page(page).service
        asyncio.create_task(self._deferred_load())  # noqa: RUF006

    def build_content(self, page: ft.Page) -> ft.Container:
        """
        Devuelve un ``ft.Container`` fresh con la página de pedidos completa.

        Incluye KPIs por estado, filtros, gráficos de ingresos y productos,
        y tabla paginada. Funciona en Android APK y web.

        Args:
            page: Instancia global de ``ft.Page``.

        Returns:
            ``ft.Container`` con scroll y todos los controles de pedidos.
        """
        fresh = OrdersPage(page)
        return ft.Container(
            content=ft.Column(
                controls=fresh.controls,
                scroll=ft.ScrollMode.AUTO,
                spacing=16,
                expand=True,
            ),
            padding=20,
            expand=True,
        )

    # ------------------------------------------------------------------
    # Construcción de UI base
    # ------------------------------------------------------------------

    def _build_loading(self) -> ft.Column:
        """Contenedor principal — se rellena tras cargar los datos."""
        self._body = ft.Column(
            controls=[
                ft.Row(
                    controls=[ft.ProgressRing(), ft.Text("Cargando pedidos…")],
                    spacing=12,
                )
            ],
            spacing=20,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return self._body

    def _card(self, title: str, content: ft.Control) -> ft.Container:
        """Envuelve un control en una tarjeta con título."""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=15, weight=ft.FontWeight.W_600),
                    content,
                ],
                spacing=12,
            ),
            padding=16,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            shadow=ft.BoxShadow(
                blur_radius=6,
                color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
            ),
        )

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    async def _deferred_load(self) -> None:
        """Carga pedidos y productos en paralelo sin bloquear la UI."""
        await asyncio.sleep(0)
        if not self._service:
            return

        try:
            end_date = datetime.now().date()
            start_date = (datetime.now() - timedelta(days=30)).date()

            self._all_orders, self._all_products = await asyncio.gather(
                asyncio.to_thread(
                    self._service.get_orders,
                    date_from=start_date,
                    date_to=end_date,
                    status="any",
                    per_page=100,
                ),
                asyncio.to_thread(self._service.get_products, per_page=100),
            )

            self._render()

        except Exception as exc:
            notify_error(self._pg, str(exc))

    # ------------------------------------------------------------------
    # Render principal
    # ------------------------------------------------------------------

    def _render(self) -> None:
        """Construye toda la página con los datos cargados."""
        self._body.controls = [
            self._build_kpi_section(),
            self._build_filters(),
            self._build_charts_section(),
            self._build_table_section(),
        ]
        self.update()

    # ------------------------------------------------------------------
    # KPIs por estado
    # ------------------------------------------------------------------

    def _build_kpi_section(self) -> ft.Column:
        """4 tarjetas de KPI: una por cada estado con pedidos."""
        # Agrupa pedidos por estado
        by_status: dict[str, list[dict]] = {}
        for order in self._all_orders:
            s = order.get("status", "unknown")
            by_status.setdefault(s, []).append(order)

        cards = []
        for status, orders in sorted(by_status.items()):
            label, color = _STATUS_META.get(status, (status.capitalize(), ft.Colors.GREY_500))
            total = sum(float(o.get("total") or 0) for o in orders)
            cards.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Container(width=4, height=36, bgcolor=color, border_radius=2),
                                    ft.Column(
                                        controls=[
                                            ft.Text(label, size=12, color=ft.Colors.GREY_600),
                                            ft.Text(
                                                f"{len(orders)} {ORDERS_KPI_ORDERS}",
                                                size=18,
                                                weight=ft.FontWeight.BOLD,
                                                color=color,
                                            ),
                                            ft.Text(
                                                f"{total:,.2f} € {ORDERS_KPI_REVENUE}",
                                                size=11,
                                                color=ft.Colors.GREY_500,
                                            ),
                                        ],
                                        spacing=2,
                                        expand=True,
                                    ),
                                ],
                                spacing=10,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            )
                        ],
                    ),
                    padding=12,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10,
                    shadow=ft.BoxShadow(
                        blur_radius=4,
                        color=ft.Colors.with_opacity(0.07, ft.Colors.BLACK),
                    ),
                )
            )

        return ft.Column(
            controls=cards,
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    # ------------------------------------------------------------------
    # Filtros
    # ------------------------------------------------------------------

    def _build_filters(self) -> ft.Container:
        """Dropdown de estado + dropdown de producto."""
        # Opciones de estado disponibles en los datos
        statuses_in_data = sorted({o.get("status", "") for o in self._all_orders})
        status_options = [ft.dropdown.Option(key="all", text=ORDERS_STATUS_ALL)] + [
            ft.dropdown.Option(
                key=s,
                text=_STATUS_META.get(s, (s.capitalize(), ""))[0],
            )
            for s in statuses_in_data
        ]

        # Opciones de producto (solo padres)
        parents = [p for p in self._all_products if p.get("parent") == 0]
        product_options = [
            ft.dropdown.Option(key="all", text=ORDERS_FILTER_ALL_PRODUCTS)
        ] + [ft.dropdown.Option(key=str(p["id"]), text=p["name"]) for p in parents]

        self._status_filter = ft.Dropdown(
            label=ORDERS_FILTER_STATUS,
            expand=True,
            options=status_options,
            on_select=self._on_filter_change,
        )
        self._product_filter = ft.Dropdown(
            label=ORDERS_FILTER_PRODUCT,
            expand=True,
            options=product_options,
            on_select=self._on_filter_change,
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    self._status_filter,
                    self._product_filter,
                ],
                spacing=12,
            ),
            padding=ft.Padding(left=0, right=0, top=8, bottom=8),
        )

    def _on_filter_change(self, e: ft.ControlEvent) -> None:
        """Reconstruye gráficos y tabla al cambiar cualquier filtro."""
        self._apply_filters()

    def _get_filtered_orders(self) -> list[dict]:
        """Aplica los filtros activos y devuelve los pedidos resultantes."""
        orders = list(self._all_orders)

        status_val = getattr(self._status_filter, "value", None)
        if status_val and status_val != "all":
            orders = [o for o in orders if o.get("status") == status_val]

        product_val = getattr(self._product_filter, "value", None)
        if product_val and product_val != "all":
            pid = int(product_val)
            # Incluir pedidos que contienen ese producto o sus variaciones
            valid_ids = {
                p["id"]
                for p in self._all_products
                if p.get("id") == pid or p.get("parent") == pid
            }
            orders = [
                o
                for o in orders
                if any(item.get("product_id") in valid_ids for item in o.get("line_items", []))
            ]

        return orders

    def _apply_filters(self) -> None:
        """Actualiza gráficos y tabla con los filtros activos."""
        filtered = self._get_filtered_orders()
        self._charts_column.controls = self._build_charts(filtered)
        self._render_table(filtered)
        self.update()

    # ------------------------------------------------------------------
    # Gráficos
    # ------------------------------------------------------------------

    def _build_charts_section(self) -> ft.Column:
        """Contenedor de gráficos — se actualiza al cambiar filtros."""
        self._charts_column = ft.Column(
            controls=self._build_charts(self._all_orders),
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return self._charts_column

    def _build_charts(self, orders: list[dict]) -> list[ft.Control]:
        """Construye los tres gráficos con los pedidos dados."""
        controls: list[ft.Control] = []

        if not orders:
            controls.append(
                ft.Text(ORDERS_TABLE_EMPTY, color=ft.Colors.GREY_500, size=13)
            )
            return controls

        controls.append(self._build_revenue_by_status_chart(orders))
        controls.append(self._build_products_by_status_chart(orders))

        return controls

    def _build_revenue_by_status_chart(self, orders: list[dict]) -> ft.Container:
        """
        Barras de progreso horizontales: ingresos totales por estado.
        Igual que el gráfico de categorías — responsive en mobile.
        """
        by_status: dict[str, float] = {}
        for o in orders:
            s = o.get("status", "unknown")
            by_status[s] = by_status.get(s, 0.0) + float(o.get("total") or 0)

        if not by_status:
            return self._card(ORDERS_CHART_REVENUE_BY_STATUS, ft.Text("—"))

        sorted_statuses = sorted(by_status.items(), key=lambda x: x[1], reverse=True)
        max_val = sorted_statuses[0][1] or 1

        rows = []
        for _i, (status, revenue) in enumerate(sorted_statuses):
            label, color = _STATUS_META.get(status, (status.capitalize(), ft.Colors.GREY_500))
            rows.append(
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(label, size=12, expand=True),
                                ft.Text(
                                    f"{revenue:,.2f} €",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color=color,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.ProgressBar(
                            value=revenue / max_val,
                            height=8,
                            color=color,
                            bgcolor=ft.Colors.GREY_100,
                            border_radius=4,
                        ),
                    ],
                    spacing=4,
                )
            )

        return self._card(
            ORDERS_CHART_REVENUE_BY_STATUS,
            ft.Column(controls=rows, spacing=14, expand=True),
        )

    def _build_products_by_status_chart(self, orders: list[dict]) -> ft.Container:
        """
        Gráfico de barras: top productos vendidos en los pedidos filtrados.
        Muestra el nombre del producto y el estado de los pedidos donde aparece.
        """
        # Sumar unidades por (producto, estado)
        sales: dict[str, int] = {}
        for order in orders:
            status = order.get("status", "unknown")
            _label, _ = _STATUS_META.get(status, (status.capitalize(), ""))
            for item in order.get("line_items", []):
                name = item.get("name", "Desconocido")
                qty = int(item.get("quantity") or 1)
                key = f"{name}"
                sales[key] = sales.get(key, 0) + qty

        if not sales:
            return self._card(ORDERS_CHART_PRODUCTS_BY_STATUS, ft.Text("—"))

        sorted_sales = sorted(sales.items(), key=lambda x: x[1], reverse=True)[:8]
        max_qty = sorted_sales[0][1] or 1

        rows = []
        for i, (name, qty) in enumerate(sorted_sales):
            color = _CHART_COLORS[i % len(_CHART_COLORS)]
            rows.append(
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(name, size=12, expand=True, no_wrap=False),
                                ft.Text(
                                    f"{qty} ud.",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color=color,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.ProgressBar(
                            value=qty / max_qty,
                            height=8,
                            color=color,
                            bgcolor=ft.Colors.GREY_100,
                            border_radius=4,
                        ),
                    ],
                    spacing=4,
                )
            )

        return self._card(
            ORDERS_CHART_PRODUCTS_BY_STATUS,
            ft.Column(controls=rows, spacing=14, expand=True),
        )

    # ------------------------------------------------------------------
    # Tabla de pedidos
    # ------------------------------------------------------------------

    def _build_table_section(self) -> ft.Column:
        """Contenedor de la tabla de pedidos con paginación."""
        self._btn_prev = ft.TextButton(
            "Anterior",
            icon=ft.Icons.ARROW_BACK_IOS,
            on_click=self._prev_page,
            disabled=True,
        )
        self._page_label = ft.Text("Página 1", size=13)
        self._btn_next = ft.TextButton(
            "Siguiente",
            icon=ft.Icons.ARROW_FORWARD_IOS,
            on_click=self._next_page,
            disabled=True,
        )
        self._table_column = ft.Column(
            spacing=8,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        self._render_table(self._all_orders)

        return ft.Column(
            controls=[
                ft.Text(ORDERS_CHART_BY_STATUS, size=15, weight=ft.FontWeight.W_600),
                ft.Row(
                    controls=[self._btn_prev, self._page_label, self._btn_next],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                self._table_column,
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _render_table(self, orders: list[dict]) -> None:
        """Renderiza la página actual de la tabla de pedidos como tarjetas."""
        total = len(orders)
        start = self._current_page * _PAGE_SIZE
        end = start + _PAGE_SIZE
        page_orders = orders[start:end]

        total_pages = max(1, (total + _PAGE_SIZE - 1) // _PAGE_SIZE)
        self._page_label.value = f"Página {self._current_page + 1} / {total_pages}"
        self._btn_prev.disabled = self._current_page == 0
        self._btn_next.disabled = end >= total

        if not page_orders:
            self._table_column.controls = [
                ft.Container(
                    content=ft.Text(ORDERS_TABLE_EMPTY, color=ft.Colors.GREY_500),
                    padding=16,
                )
            ]
            return

        def _row(label: str, value: str, color: str | None = None) -> ft.Row:
            return ft.Row(
                controls=[
                    ft.Text(label, size=11, color=ft.Colors.GREY_500, width=70),
                    ft.Text(
                        value,
                        size=13,
                        weight=ft.FontWeight.W_500,
                        color=color,
                        expand=True,
                        no_wrap=False,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.START,
            )

        cards = []
        for order in page_orders:
            status = order.get("status", "")
            status_label, status_color = _STATUS_META.get(
                status, (status.capitalize(), ft.Colors.GREY_500)
            )
            billing = order.get("billing", {})
            customer = (
                f"{billing.get('first_name', '')} {billing.get('last_name', '')}".strip()
                or "Anónimo"
            )
            products_summary = ", ".join(
                f"{item.get('name', '?')} x{item.get('quantity', 1)}"
                for item in order.get("line_items", [])
            )
            total_str = f"{float(order.get('total') or 0):,.2f} €"
            date_str = (order.get("date_created") or "")[:10]

            cards.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Text(
                                        f"#{order.get('id', '—')}",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        expand=True,
                                    ),
                                    ft.Container(
                                        content=ft.Text(
                                            status_label,
                                            size=11,
                                            color=ft.Colors.WHITE,
                                            weight=ft.FontWeight.W_500,
                                        ),
                                        bgcolor=status_color,
                                        padding=ft.Padding(left=8, right=8, top=3, bottom=3),
                                        border_radius=10,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            _row(ORDERS_TABLE_COL_CLIENT, customer),
                            _row(ORDERS_TABLE_COL_TOTAL, total_str, ft.Colors.GREEN_700),
                            _row(ORDERS_TABLE_COL_DATE, date_str),
                            _row(ORDERS_TABLE_COL_PRODUCTS, products_summary),
                        ],
                        spacing=5,
                    ),
                    padding=12,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10,
                    shadow=ft.BoxShadow(
                        blur_radius=4,
                        color=ft.Colors.with_opacity(0.07, ft.Colors.BLACK),
                    ),
                )
            )

        self._table_column.controls = cards

    def _prev_page(self, e: ft.ControlEvent) -> None:
        if self._current_page > 0:
            self._current_page -= 1
            self._render_table(self._get_filtered_orders())
            self.update()

    def _next_page(self, e: ft.ControlEvent) -> None:
        filtered = self._get_filtered_orders()
        if (self._current_page + 1) * _PAGE_SIZE < len(filtered):
            self._current_page += 1
            self._render_table(filtered)
            self.update()


def _build_android_orders(page: ft.Page) -> None:
    """Página de pedidos para Android — Container+Column fresh."""
    import asyncio
    from services.app_state import AppState
    from i18n.es import (
        ORDERS_TITLE, ORDERS_STATUS_ALL, ORDERS_STATUS_COMPLETED,
        ORDERS_STATUS_PROCESSING, ORDERS_STATUS_PENDING, ORDERS_STATUS_CANCELLED,
        ORDERS_TABLE_EMPTY,
    )

    state = AppState.from_page(page)
    navigate = page.data.get("navigate") if page.data else None

    all_orders: list = []
    status_text = ft.Text("Cargando pedidos...", color=ft.Colors.BLUE_600)
    orders_col = ft.Column([], spacing=6, scroll=ft.ScrollMode.AUTO)
    status_filter = ft.Dropdown(
        label="Estado",
        options=[
            ft.dropdown.Option("all", ORDERS_STATUS_ALL),
            ft.dropdown.Option("completed", ORDERS_STATUS_COMPLETED),
            ft.dropdown.Option("processing", ORDERS_STATUS_PROCESSING),
            ft.dropdown.Option("pending", ORDERS_STATUS_PENDING),
            ft.dropdown.Option("cancelled", ORDERS_STATUS_CANCELLED),
        ],
        value="all",
        expand=True,
    )

    def render_orders(orders):
        orders_col.controls.clear()
        filtered = [o for o in orders
                   if status_filter.value == "all" or o.get("status") == status_filter.value]
        if not filtered:
            orders_col.controls.append(ft.Text(ORDERS_TABLE_EMPTY, color=ft.Colors.GREY_600))
        for o in filtered:
            num = o.get("number", "?")
            total = o.get("total", "0")
            st = o.get("status", "")
            date = o.get("date_created", "")[:10]
            billing = o.get("billing", {})
            name = f"{billing.get('first_name', '')} {billing.get('last_name', '')}".strip() or "Cliente"
            items = ", ".join(i.get("name", "") for i in o.get("line_items", [])[:2])
            orders_col.controls.append(ft.Text(
                f"#{num} · {name}\n{items}\n{total}€ · {st} · {date}",
                size=13,
            ))
            orders_col.controls.append(ft.Divider(height=1))
        page.update()

    def on_filter_change(e):
        render_orders(all_orders)

    status_filter.on_select = on_filter_change

    async def load_data():
        nonlocal all_orders
        try:
            svc = state.service
            all_orders = await asyncio.to_thread(svc.get_orders, per_page=50)
            status_text.value = f"{len(all_orders)} pedidos"
            render_orders(all_orders)
        except Exception as ex:
            status_text.value = f"Error: {ex}"
            page.update()

    async def go_back(e):
        if navigate:
            await navigate("/dashboard")

    page.add(ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(ORDERS_TITLE, size=28, weight=ft.FontWeight.BOLD),
                ft.TextButton("← Dashboard", on_click=go_back),
                status_filter,
                ft.Divider(),
                status_text,
                orders_col,
            ],
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
            expand=True,
        ),
        padding=20,
        expand=True,
    ))

    asyncio.create_task(load_data())
