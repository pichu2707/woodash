"""
Módulo del Dashboard de WooDash.

Contiene ``DashboardPage``, la vista principal tras el login.
Muestra los KPIs más importantes de la tienda en tiempo real:
- Ventas del día, la semana y el mes (importes y número de pedidos).
- Top 5 productos más vendidos en los últimos 30 días.
- Información del último pedido recibido.

Los datos se obtienen del endpoint ``/orders`` de WooCommerce.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

import flet as ft

from i18n.es import (
    DASHBOARD_CURRENCY,
    DASHBOARD_KPI_LAST_SALE,
    DASHBOARD_KPI_MONTH,
    DASHBOARD_KPI_TODAY,
    DASHBOARD_KPI_TOP5,
    DASHBOARD_KPI_WEEK,
    DASHBOARD_LOADING,
    DASHBOARD_NO_SALES,
    DASHBOARD_ORDERS_BY_STATUS,
    DASHBOARD_TITLE,
    DASHBOARD_TOOLTIP_ANALYTICS,
    DASHBOARD_TOOLTIP_DATA,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, require_auth


class DashboardPage(ft.View):
    """
    Vista de dashboard (ruta ``/dashboard``).

    Primera vista que ve el usuario después de conectarse.
    Muestra KPIs de ventas, top 5 productos y última venta.

    Requiere sesión autenticada en ``AppState``. Si no existe, redirige a ``/``.
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye el dashboard.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        super().__init__(
            route="/dashboard",
            padding=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(DASHBOARD_TITLE, size=20, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.TABLE_CHART,
                                    tooltip=DASHBOARD_TOOLTIP_DATA,
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/data")
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.RECEIPT_LONG,
                                    tooltip="Pedidos por estado",
                                    on_click=lambda _: asyncio.create_task(
                                        page.push_route("/orders")
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.ANALYTICS,
                                    tooltip=DASHBOARD_TOOLTIP_ANALYTICS,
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
                self._build_body(),
            ],
        )
        self._pg = page

        if not require_auth(page):
            return

        self._service = AppState.from_page(page).service
        asyncio.create_task(self._deferred_load())  # noqa: RUF006

    def build_content(self, page: ft.Page) -> ft.Container:
        """
        Devuelve un ``ft.Container`` fresh con el dashboard completo.

        Usado por ``main.py`` para renderizar tanto en Android APK como en
        web/desktop con un único sistema de routing.

        Args:
            page: Instancia global de ``ft.Page``.

        Returns:
            ``ft.Container`` con scroll y todos los controles del dashboard.
        """
        fresh = DashboardPage(page)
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
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_body(self) -> ft.Column:
        """
        Construye el cuerpo del dashboard con un indicador de carga inicial.

        El contenido se reemplaza al completar ``_load_data``.

        Returns:
            ``ft.Column`` con el indicador de carga.
        """
        self._body = ft.Column(
            controls=[
                ft.Row(
                    controls=[ft.ProgressRing(), ft.Text(DASHBOARD_LOADING)],
                    spacing=12,
                )
            ],
            spacing=24,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return self._body

    def _kpi_card(
        self, title: str, value: str, subtitle: str = "", color: str = ft.Colors.BLUE_600
    ) -> ft.Container:
        """
        Construye una tarjeta de KPI.

        Args:
            title: Etiqueta del KPI (ej. "Ventas hoy").
            value: Valor principal a mostrar en grande (ej. "1.234 €").
            subtitle: Texto secundario opcional (ej. "12 pedidos").
            color: Color del valor principal.

        Returns:
            ``ft.Container`` con estilo de tarjeta de KPI.
        """
        controls = [
            ft.Text(title, size=12, color=ft.Colors.GREY_600),
            ft.Text(value, size=20, weight=ft.FontWeight.BOLD, color=color, no_wrap=False),
        ]
        if subtitle:
            controls.append(ft.Text(subtitle, size=11, color=ft.Colors.GREY_500))

        return ft.Container(
            content=ft.Column(controls=controls, spacing=4),
            padding=12,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            expand=True,
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
        )

    def _section_title(self, text: str) -> ft.Text:
        """Retorna un texto con estilo de título de sección."""
        return ft.Text(text, size=18, weight=ft.FontWeight.W_600)

    # ------------------------------------------------------------------
    # Carga y construcción de datos
    # ------------------------------------------------------------------

    async def _deferred_load(self) -> None:
        """
        Espera a que la vista esté montada y carga los datos sin bloquear la UI.

        Las llamadas a la API se ejecutan en un thread separado con
        ``asyncio.to_thread`` para no congelar el hilo principal de Flet.
        """
        await asyncio.sleep(0)
        if not self._service:
            return

        try:
            today = datetime.now().date()
            week_start = today - timedelta(days=6)
            month_start = today.replace(day=1)
            start_30 = today - timedelta(days=29)

            try:
                # Una sola llamada mensual en thread separado — filtramos en cliente
                orders_month = await asyncio.to_thread(
                    self._service.get_orders,
                    date_from=month_start,
                    date_to=today,
                    status="any",
                    per_page=100,
                )
                # Guardar en caché para uso offline
                await AppState.save_cache(self._pg, "cache_orders", orders_month)
            except Exception:
                # Sin red — intentar caché
                orders_month = await AppState.load_cache(self._pg, "cache_orders")
                if not orders_month:
                    raise

            orders_today = [
                o for o in orders_month if o.get("date_created", "").startswith(str(today))
            ]
            orders_week = [
                o for o in orders_month if o.get("date_created", "")[:10] >= str(week_start)
            ]

            # Pedidos de los últimos 30 días para top 5
            if month_start > start_30:
                try:
                    orders_30d = await asyncio.to_thread(
                        self._service.get_orders,
                        date_from=start_30,
                        date_to=today,
                        status="any",
                        per_page=100,
                    )
                except Exception:
                    orders_30d = orders_month
            else:
                orders_30d = orders_month

            self._render_dashboard(orders_today, orders_week, orders_month, orders_30d)

        except Exception as exc:
            notify_error(self._pg, str(exc))
            self._body.controls = [ft.Text(str(exc), color=ft.Colors.RED_400)]
            self.update()

    def _total(self, orders: list[dict]) -> float:
        """Suma el campo ``total`` de una lista de pedidos."""
        return sum(float(o.get("total") or 0) for o in orders)

    def _fmt_currency(self, amount: float) -> str:
        """Formatea un importe con el símbolo de moneda."""
        return f"{amount:,.2f} {DASHBOARD_CURRENCY}"

    def _render_dashboard(
        self,
        today: list[dict],
        week: list[dict],
        month: list[dict],
        last30: list[dict],
    ) -> None:
        """
        Construye y muestra todos los bloques del dashboard.

        Args:
            today: Pedidos del día actual.
            week: Pedidos de los últimos 7 días.
            month: Pedidos del mes actual.
            last30: Pedidos de los últimos 30 días (para Top 5).
        """
        self._body.controls = [
            # --- KPIs de ventas ---
            self._section_title("Resumen de ventas"),
            ft.Column(
                controls=[
                    self._kpi_card(
                        DASHBOARD_KPI_TODAY,
                        self._fmt_currency(self._total(today)),
                        f"{len(today)} pedidos",
                        ft.Colors.BLUE_600,
                    ),
                    self._kpi_card(
                        DASHBOARD_KPI_WEEK,
                        self._fmt_currency(self._total(week)),
                        f"{len(week)} pedidos",
                        ft.Colors.GREEN_600,
                    ),
                    self._kpi_card(
                        DASHBOARD_KPI_MONTH,
                        self._fmt_currency(self._total(month)),
                        f"{len(month)} pedidos",
                        ft.Colors.ORANGE_700,
                    ),
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            # --- Resumen por estado ---
            self._section_title(DASHBOARD_ORDERS_BY_STATUS),
            self._build_status_summary(last30),
            # --- Última venta ---
            self._section_title(DASHBOARD_KPI_LAST_SALE),
            self._build_last_sale(month),
            # --- Top 5 productos ---
            self._section_title(DASHBOARD_KPI_TOP5),
            self._build_top5(last30),
        ]
        self.update()

    def _build_status_summary(self, orders: list[dict]) -> ft.Container:
        """
        Resumen visual de pedidos agrupados por estado.

        Muestra una fila compacta por estado con barra de color,
        número de pedidos e importe total. Toca para ir a /orders.

        Args:
            orders: Lista de pedidos de los últimos 30 días.
        """
        _STATUS_META = {
            "completed":  ("Completados",  ft.Colors.GREEN_500),
            "processing": ("En proceso",   ft.Colors.BLUE_500),
            "pending":    ("Pendientes",   ft.Colors.ORANGE_500),
            "refunded":   ("Devueltos",    ft.Colors.RED_400),
            "cancelled":  ("Cancelados",   ft.Colors.GREY_500),
            "on-hold":    ("En espera",    ft.Colors.PURPLE_400),
            "failed":     ("Fallidos",     ft.Colors.RED_700),
        }

        by_status: dict[str, list[dict]] = {}
        for o in orders:
            s = o.get("status", "unknown")
            by_status.setdefault(s, []).append(o)

        if not by_status:
            return ft.Container(
                content=ft.Text(DASHBOARD_NO_SALES, color=ft.Colors.GREY_500),
                padding=16,
            )

        rows = []
        for status, status_orders in sorted(by_status.items()):
            label, color = _STATUS_META.get(status, (status.capitalize(), ft.Colors.GREY_500))
            total = sum(float(o.get("total") or 0) for o in status_orders)
            rows.append(
                ft.Row(
                    controls=[
                        ft.Container(width=4, height=32, bgcolor=color, border_radius=2),
                        ft.Text(label, size=12, expand=True, color=ft.Colors.GREY_700),
                        ft.Text(
                            f"{len(status_orders)} ped.",
                            size=12,
                            weight=ft.FontWeight.W_600,
                            color=color,
                            width=55,
                        ),
                        ft.Text(
                            f"{total:,.0f} €",
                            size=12,
                            color=ft.Colors.GREY_600,
                            width=70,
                            text_align=ft.TextAlign.END,
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )

        return ft.Container(
            content=ft.Column(controls=rows, spacing=6),
            padding=14,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
            on_click=lambda _: asyncio.create_task(
                self._pg.push_route("/orders")
            ),
            ink=True,
        )

    def _build_last_sale(self, orders: list[dict]) -> ft.Container:
        """
        Construye la tarjeta de la última venta.

        Ordena los pedidos por ``date_created`` y muestra el más reciente.

        Args:
            orders: Lista de pedidos del período.

        Returns:
            ``ft.Container`` con los detalles del último pedido.
        """
        if not orders:
            return ft.Container(
                content=ft.Text(DASHBOARD_NO_SALES, color=ft.Colors.GREY_500),
                padding=16,
            )

        last = max(orders, key=lambda o: o.get("date_created", ""))
        date_str = last.get("date_created", "")[:10]
        total_str = self._fmt_currency(float(last.get("total") or 0))
        status = last.get("status", "—")
        billing = last.get("billing", {})
        customer = (
            f"{billing.get('first_name', '')} {billing.get('last_name', '')}".strip()
            or "Cliente anónimo"
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(f"Pedido #{last.get('id', '—')}", weight=ft.FontWeight.W_600),
                            ft.Text(
                                total_str, color=ft.Colors.GREEN_700, weight=ft.FontWeight.BOLD
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            ft.Text(customer, color=ft.Colors.GREY_600, size=13),
                            ft.Text(date_str, color=ft.Colors.GREY_500, size=12),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(f"Estado: {status}", size=12, color=ft.Colors.BLUE_GREY_400),
                ],
                spacing=6,
            ),
            padding=16,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
        )

    def _build_top5(self, orders: list[dict]) -> ft.Container:
        """
        Construye la lista del Top 5 de productos más vendidos.

        Recorre los ``line_items`` de cada pedido, suma las cantidades
        por nombre de producto y muestra los 5 primeros.

        Args:
            orders: Lista de pedidos de los últimos 30 días.

        Returns:
            ``ft.Container`` con la lista de Top 5.
        """
        if not orders:
            return ft.Container(
                content=ft.Text(DASHBOARD_NO_SALES, color=ft.Colors.GREY_500),
                padding=16,
            )

        # Contar unidades vendidas por producto
        sales: dict[str, int] = {}
        for order in orders:
            for item in order.get("line_items", []):
                name = item.get("name", "Producto desconocido")
                qty = int(item.get("quantity") or 1)
                sales[name] = sales.get(name, 0) + qty

        top5 = sorted(sales.items(), key=lambda x: x[1], reverse=True)[:5]

        if not top5:
            return ft.Container(
                content=ft.Text(DASHBOARD_NO_SALES, color=ft.Colors.GREY_500),
                padding=16,
            )

        max_qty = top5[0][1] or 1
        rows = []
        for i, (name, qty) in enumerate(top5, 1):
            bar_pct = qty / max_qty
            rows.append(
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(f"{i}. {name}", size=13, expand=True),
                                ft.Text(
                                    f"{qty} ud.",
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                    color=ft.Colors.BLUE_700,
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.ProgressBar(
                            value=bar_pct,
                            height=6,
                            color=ft.Colors.BLUE_400,
                            bgcolor=ft.Colors.GREY_200,
                        ),
                    ],
                    spacing=4,
                )
            )

        return ft.Container(
            content=ft.Column(controls=rows, spacing=14),
            padding=16,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
        )


def _build_android_dashboard(page: ft.Page) -> None:
    """Dashboard completo para Android usando Container+Column fresh."""
    import asyncio
    from datetime import datetime
    from collections import Counter
    from services.app_state import AppState
    from i18n.es import (
        DASHBOARD_TITLE, DASHBOARD_LOADING, DASHBOARD_CURRENCY,
        DASHBOARD_KPI_TODAY, DASHBOARD_KPI_WEEK, DASHBOARD_KPI_MONTH,
        DASHBOARD_KPI_TOP5, DASHBOARD_KPI_LAST_SALE, DASHBOARD_NO_SALES,
        DASHBOARD_ORDERS_BY_STATUS,
    )

    state = AppState.from_page(page)
    navigate = page.data.get("navigate") if page.data else None
    is_demo = state.is_demo

    status = ft.Text(DASHBOARD_LOADING, color=ft.Colors.BLUE_600)
    kpi_today = ft.Text("", size=16)
    kpi_week = ft.Text("", size=16)
    kpi_month = ft.Text("", size=16)
    last_sale = ft.Text("", size=14, color=ft.Colors.GREY_700)
    top5_col = ft.Column([], spacing=4)
    status_col = ft.Column([], spacing=4)

    async def load_data():
        try:
            svc = state.service
            orders = await asyncio.to_thread(svc.get_orders, per_page=100)
            now = datetime.now()

            completed = [o for o in orders if o.get("status") == "completed"]
            today_sales = sum(float(o.get("total", 0)) for o in completed
                             if o.get("date_created", "")[:10] == now.strftime("%Y-%m-%d"))
            week_sales = sum(float(o.get("total", 0)) for o in completed
                            if (now - datetime.fromisoformat(o["date_created"][:19])).days <= 7)
            month_sales = sum(float(o.get("total", 0)) for o in completed
                             if (now - datetime.fromisoformat(o["date_created"][:19])).days <= 30)

            kpi_today.value = f"{DASHBOARD_KPI_TODAY}: {DASHBOARD_CURRENCY}{today_sales:.2f}"
            kpi_week.value = f"{DASHBOARD_KPI_WEEK}: {DASHBOARD_CURRENCY}{week_sales:.2f}"
            kpi_month.value = f"{DASHBOARD_KPI_MONTH}: {DASHBOARD_CURRENCY}{month_sales:.2f}"

            # Última venta
            if orders:
                o = orders[0]
                billing = o.get("billing", {})
                name = f"{billing.get('first_name', '')} {billing.get('last_name', '')}".strip()
                last_sale.value = f"{DASHBOARD_KPI_LAST_SALE}: {name} · {DASHBOARD_CURRENCY}{o.get('total', '0')} · {o.get('status', '')}"
            else:
                last_sale.value = DASHBOARD_NO_SALES

            # Top 5 productos
            product_counts: Counter = Counter()
            for o in completed:
                for item in o.get("line_items", []):
                    product_counts[item.get("name", "?")] += item.get("quantity", 1)
            top5_col.controls.clear()
            top5_col.controls.append(ft.Text(DASHBOARD_KPI_TOP5, size=15, weight=ft.FontWeight.W_600))
            for name, qty in product_counts.most_common(5):
                top5_col.controls.append(ft.Text(f"  {name}: {qty} uds", size=13))

            # Pedidos por estado
            status_counts = Counter(o.get("status", "?") for o in orders)
            status_col.controls.clear()
            status_col.controls.append(ft.Text(DASHBOARD_ORDERS_BY_STATUS, size=15, weight=ft.FontWeight.W_600))
            for s, cnt in status_counts.most_common():
                status_col.controls.append(ft.Text(f"  {s}: {cnt}", size=13))

            status.value = ""
            page.update()
        except Exception as ex:
            status.value = f"Error: {ex}"
            page.update()

    async def go_logout(e):
        if navigate:
            await navigate("/")

    async def go_orders(e):
        if navigate:
            await navigate("/orders")

    async def go_analytics(e):
        if navigate:
            await navigate("/analytics")

    async def go_data(e):
        if navigate:
            await navigate("/data")

    demo_banner = ft.Container(
        content=ft.Text("⚠️ MODO DEMO — datos ficticios", size=12, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
        bgcolor=ft.Colors.ORANGE_700,
        padding=8,
        visible=is_demo,
    )

    page.add(ft.Container(
        content=ft.Column(
            controls=[
                demo_banner,
                ft.Text(DASHBOARD_TITLE, size=28, weight=ft.FontWeight.BOLD),
                ft.TextButton("← Cerrar sesión", on_click=go_logout),
                ft.Divider(),
                status,
                kpi_today,
                kpi_week,
                kpi_month,
                ft.Divider(),
                last_sale,
                ft.Divider(),
                top5_col,
                ft.Divider(),
                status_col,
                ft.Divider(),
                ft.ElevatedButton("📦 Pedidos", on_click=go_orders),
                ft.ElevatedButton("📊 Analíticas", on_click=go_analytics),
                ft.ElevatedButton("🛍️ Productos", on_click=go_data),
            ],
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
        ),
        padding=20,
        expand=True,
    ))

    asyncio.create_task(load_data())
