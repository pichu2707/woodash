"""
Módulo del Dashboard de WooDash.

Contiene ``DashboardPage``, la vista principal tras el login.
Muestra los KPIs más importantes de la tienda en tiempo real:
- Ventas del día, la semana y el mes (importes y número de pedidos).
- Resumen de pedidos agrupados por estado (últimos 30 días).
- Top 5 productos más vendidos en los últimos 30 días.
- Información del último pedido recibido.

Los datos se obtienen del endpoint ``/orders`` de WooCommerce.

Arquitectura:
    ``DashboardPage`` no hereda de ``ft.View``. En su lugar expone
    ``render(page)`` que construye los controles directamente sobre
    ``page`` con ``page.add()``. Esto evita el problema de controles
    con ``parent`` ya asignado que impedía el rendering en Flet 0.85.1.
"""

from __future__ import annotations

import asyncio
import logging
import traceback
from datetime import datetime, timedelta

import flet as ft

from components.app_drawer import AppMenu

log = logging.getLogger("woodash")

from i18n.es import (
    DASHBOARD_CURRENCY,
    DASHBOARD_GEMINI_BUTTON,
    DASHBOARD_GEMINI_TOOLTIP,
    DASHBOARD_KPI_LAST_SALE,
    DASHBOARD_KPI_MONTH,
    DASHBOARD_KPI_TODAY,
    DASHBOARD_KPI_TOP5,
    DASHBOARD_KPI_WEEK,
    DASHBOARD_LOADING,
    DASHBOARD_NO_SALES,
    DASHBOARD_ORDERS_BY_STATUS,
    DASHBOARD_SUBTITLE,
    DASHBOARD_TITLE,
    DASHBOARD_TOOLTIP_STATUS_CARD,
    DASHBOARD_VS_LAST_MONTH,
    DASHBOARD_VS_LAST_WEEK,
    DASHBOARD_VS_YESTERDAY,
)
from services.app_state import AppState
from services.gemini_service import StoreContext
from services.ui_helpers import friendly_error, notify_error, require_auth


class DashboardPage:
    """
    Página de dashboard (ruta ``/dashboard``).

    Primera vista que ve el usuario después de conectarse.
    Muestra KPIs de ventas, top 5 productos y última venta.

    Requiere sesión autenticada en ``AppState``. Si no existe, redirige a ``/``.

    Uso::

        page = DashboardPage()
        page.render(flet_page)
    """

    def __init__(self) -> None:
        self._store_context: StoreContext | None = None

    def render(self, page: ft.Page) -> None:
        """
        Limpia ``page`` y construye todos los controles del dashboard.

        Registra los datos de la página para uso interno y lanza la
        carga asíncrona de datos. Los controles iniciales muestran un
        indicador de carga que se reemplaza al terminar.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        self._pg = page

        if not require_auth(page):
            return

        self._service = AppState.from_page(page).service

        self._menu = AppMenu(page, active_route="/dashboard")

        page.controls.clear()
        page.add(
            ft.Container(
                content=ft.Column(
                    controls=self._build_controls(page),
                    scroll=ft.ScrollMode.AUTO,
                    spacing=16,
                    expand=True,
                ),
                padding=ft.Padding(left=20, top=20, right=8, bottom=20),
                expand=True,
            )
        )
        page.update()

        asyncio.create_task(self._deferred_load())  # noqa: RUF006

    def _build_controls(self, page: ft.Page) -> list:
        """Construye la lista de controles inicial (cabecera + cuerpo de carga)."""
        return [
            ft.Row(
                controls=[
                    ft.Column(
                        controls=[
                            ft.Text(DASHBOARD_TITLE, size=20, weight=ft.FontWeight.BOLD),
                            ft.Text(DASHBOARD_SUBTITLE, size=12, color=ft.Colors.GREY_500),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    self._menu.build(),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            self._build_body(),
        ]

    # ------------------------------------------------------------------
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_body(self) -> ft.Column:
        """
        Construye el cuerpo del dashboard con un indicador de carga inicial.

        El contenido se reemplaza al completar ``_deferred_load``.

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
        self,
        title: str,
        value: str,
        subtitle: str = "",
        color: str = ft.Colors.BLUE_600,
        prev_total: float | None = None,
        curr_total: float | None = None,
        vs_label: str = "",
    ) -> ft.Container:
        """
        Construye una tarjeta de KPI con comparativa opcional.

        Args:
            title: Etiqueta del KPI (ej. "Ventas hoy").
            value: Valor principal a mostrar en grande (ej. "1.234 €").
            subtitle: Texto secundario opcional (ej. "12 pedidos").
            color: Color del valor principal.
            prev_total: Importe del período anterior (para calcular variación).
            curr_total: Importe del período actual (para calcular variación).
            vs_label: Etiqueta del período de comparación (ej. "vs ayer").

        Returns:
            ``ft.Container`` con estilo de tarjeta de KPI.
        """
        controls = [
            ft.Text(title, size=12, color=ft.Colors.GREY_600),
            ft.Text(value, size=20, weight=ft.FontWeight.BOLD, color=color, no_wrap=False),
        ]
        if subtitle:
            controls.append(ft.Text(subtitle, size=11, color=ft.Colors.GREY_500))

        # Comparativa: solo si tenemos ambos valores
        if prev_total is not None and curr_total is not None and vs_label:
            if prev_total == 0:
                if curr_total == 0:
                    delta_text = f"— {vs_label}"
                    delta_color = ft.Colors.GREY_400
                else:
                    delta_text = f"↑ nuevo {vs_label}"
                    delta_color = ft.Colors.GREEN_600
            else:
                pct = ((curr_total - prev_total) / prev_total) * 100
                arrow = "↑" if pct >= 0 else "↓"
                sign = "+" if pct >= 0 else ""
                delta_color = ft.Colors.GREEN_600 if pct >= 0 else ft.Colors.RED_500
                delta_text = f"{arrow} {sign}{pct:.1f}% {vs_label}"

            controls.append(
                ft.Text(delta_text, size=11, color=delta_color, weight=ft.FontWeight.W_500)
            )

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
        Espera un ciclo de eventos y carga los datos sin bloquear la UI.

        Una sola llamada a la API cubre 2 meses completos (mes anterior +
        mes actual) para poder calcular comparativas MoM, WoW y PoP sin
        llamadas adicionales. Todo el filtrado por período se hace en cliente.
        """
        await asyncio.sleep(0)
        if not self._service:
            return

        try:
            today = datetime.now().date()

            # --- Períodos actuales ---
            yesterday        = today - timedelta(days=1)
            week_start       = today - timedelta(days=6)
            month_start      = today.replace(day=1)

            # --- Períodos anteriores (comparativa) ---
            # Ayer → antes de ayer
            prev_day_start   = yesterday - timedelta(days=1)
            prev_day_end     = yesterday

            # Semana anterior: los 7 días que preceden a esta semana
            prev_week_end    = week_start - timedelta(days=1)
            prev_week_start  = prev_week_end - timedelta(days=6)

            # Mes anterior: del día 1 al último día del mes anterior
            prev_month_end   = month_start - timedelta(days=1)
            prev_month_start = prev_month_end.replace(day=1)

            # Rango global de la llamada: desde el inicio del mes anterior
            fetch_from = prev_month_start

            try:
                # Una sola llamada cubre todo el rango necesario
                all_orders = await asyncio.to_thread(
                    self._service.get_orders,
                    date_from=fetch_from,
                    date_to=today,
                    status="any",
                    per_page=100,
                )
                # Guardamos solo el mes actual en caché para uso offline
                orders_month = [
                    o for o in all_orders
                    if o.get("date_created", "")[:10] >= str(month_start)
                ]
                await AppState.save_cache(self._pg, "cache_orders", orders_month)
            except Exception:
                # Sin red — caché solo cubre el mes actual, sin comparativas
                all_orders = await AppState.load_cache(self._pg, "cache_orders")
                if not all_orders:
                    raise

            def _filter(orders: list, date_from, date_to) -> list:
                """Filtra pedidos por rango de fechas inclusive en cliente."""
                f, t = str(date_from), str(date_to)
                return [
                    o for o in orders
                    if f <= o.get("date_created", "")[:10] <= t
                ]

            # Períodos actuales
            orders_today  = _filter(all_orders, today, today)
            orders_week   = _filter(all_orders, week_start, today)
            orders_month  = _filter(all_orders, month_start, today)

            # Períodos anteriores para comparativa
            orders_yesterday   = _filter(all_orders, prev_day_start, prev_day_end)
            orders_prev_week   = _filter(all_orders, prev_week_start, prev_week_end)
            orders_prev_month  = _filter(all_orders, prev_month_start, prev_month_end)

            # Top 5 usa el mes actual
            orders_30d = orders_month

            self._render_dashboard(
                orders_today, orders_week, orders_month, orders_30d,
                orders_yesterday, orders_prev_week, orders_prev_month,
            )

        except Exception as exc:
            tb = traceback.format_exc()
            log.error(f"DashboardPage._deferred_load EXCEPTION: {type(exc).__name__}: {exc}")
            log.error(f"TRACEBACK:\n{tb}")
            notify_error(self._pg, friendly_error(exc))
            self._body.controls = [ft.Text(friendly_error(exc), color=ft.Colors.RED_400)]
            self._pg.update()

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
        prev_day: list[dict] | None = None,
        prev_week: list[dict] | None = None,
        prev_month: list[dict] | None = None,
    ) -> None:
        """
        Construye y muestra todos los bloques del dashboard.

        Args:
            today: Pedidos del día actual.
            week: Pedidos de los últimos 7 días.
            month: Pedidos del mes actual.
            last30: Pedidos de los últimos 30 días (para Top 5).
            prev_day: Pedidos de ayer (comparativa hoy).
            prev_week: Pedidos de la semana anterior (comparativa semana).
            prev_month: Pedidos del mes anterior (comparativa mes).
        """
        total_today      = self._total(today)
        total_week       = self._total(week)
        total_month      = self._total(month)
        total_prev_day   = self._total(prev_day)   if prev_day   is not None else None
        total_prev_week  = self._total(prev_week)  if prev_week  is not None else None
        total_prev_month = self._total(prev_month) if prev_month is not None else None

        self._body.controls = [
            # --- KPIs de ventas ---
            self._section_title("Resumen de ventas"),
            ft.Column(
                controls=[
                    self._kpi_card(
                        DASHBOARD_KPI_TODAY,
                        self._fmt_currency(total_today),
                        f"{len(today)} pedidos",
                        ft.Colors.BLUE_600,
                        prev_total=total_prev_day,
                        curr_total=total_today,
                        vs_label=DASHBOARD_VS_YESTERDAY,
                    ),
                    self._kpi_card(
                        DASHBOARD_KPI_WEEK,
                        self._fmt_currency(total_week),
                        f"{len(week)} pedidos",
                        ft.Colors.GREEN_600,
                        prev_total=total_prev_week,
                        curr_total=total_week,
                        vs_label=DASHBOARD_VS_LAST_WEEK,
                    ),
                    self._kpi_card(
                        DASHBOARD_KPI_MONTH,
                        self._fmt_currency(total_month),
                        f"{len(month)} pedidos",
                        ft.Colors.ORANGE_700,
                        prev_total=total_prev_month,
                        curr_total=total_month,
                        vs_label=DASHBOARD_VS_LAST_MONTH,
                    ),
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            # --- Botón Gemini ---
            self._build_gemini_button(
                today, week, month, last30,
                prev_day, prev_week, prev_month,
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
        self._pg.update()

    def _build_gemini_button(
        self,
        today: list[dict],
        week: list[dict],
        month: list[dict],
        last30: list[dict],
        prev_day: list[dict],
        prev_week: list[dict],
        prev_month: list[dict],
    ) -> ft.Container:
        """Botón para lanzar el análisis de Gemini con el contexto actual."""

        # Construir top productos
        sales: dict[str, int] = {}
        for order in last30:
            for item in order.get("line_items", []):
                name = item.get("name", "Producto desconocido")
                qty = int(item.get("quantity") or 1)
                sales[name] = sales.get(name, 0) + qty
        top_products = sorted(sales.items(), key=lambda x: x[1], reverse=True)[:5]

        # Construir pedidos por estado
        by_status: dict[str, tuple[int, float]] = {}
        _STATUS_LABELS = {
            "completed": "Completados", "processing": "En proceso",
            "pending": "Pendientes", "refunded": "Devueltos",
            "cancelled": "Cancelados", "on-hold": "En espera",
        }
        for o in last30:
            s = o.get("status", "unknown")
            label = _STATUS_LABELS.get(s, s.capitalize())
            count, total = by_status.get(label, (0, 0.0))
            by_status[label] = (count + 1, total + float(o.get("total") or 0))

        state = AppState.from_page(self._pg)
        store_url = state.credentials.url if state.credentials else ""

        self._store_context = StoreContext(
            today_total=self._total(today),
            today_orders=len(today),
            week_total=self._total(week),
            week_orders=len(week),
            month_total=self._total(month),
            month_orders=len(month),
            prev_day_total=self._total(prev_day) if prev_day else 0.0,
            prev_week_total=self._total(prev_week) if prev_week else 0.0,
            prev_month_total=self._total(prev_month) if prev_month else 0.0,
            top_products=top_products,
            orders_by_status=by_status,
            store_url=store_url,
        )

        def _go_gemini(_: ft.ControlEvent) -> None:
            from pages.gemini_page import GeminiPage
            gemini = GeminiPage(store_context=self._store_context)
            gemini.render(self._pg)

        return ft.Container(
            content=ft.ElevatedButton(
                DASHBOARD_GEMINI_BUTTON,
                icon=ft.Icons.AUTO_AWESOME,
                tooltip=DASHBOARD_GEMINI_TOOLTIP,
                on_click=_go_gemini,
                style=ft.ButtonStyle(
                    color={ft.ControlState.DEFAULT: "white"},
                    bgcolor={ft.ControlState.DEFAULT: ft.Colors.PURPLE_600},
                ),
            ),
            alignment=ft.alignment.center_left,
            padding=ft.Padding(top=4, bottom=4, left=0, right=0),
        )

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
            tooltip=DASHBOARD_TOOLTIP_STATUS_CARD,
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
