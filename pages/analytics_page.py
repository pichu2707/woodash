"""
Módulo de la página de análisis de ventas de WooDash.

Contiene ``AnalyticsPage``, la vista de visualización de datos analíticos.
Consulta los **pedidos** de los últimos 30 días (no productos) y renderiza
tres gráficos nativos de Flet usando ``flet-charts``:

- ``ft_charts.BarChart``  — ingresos por día
- ``ft_charts.LineChart`` — evolución de pedidos por día
- ``ft_charts.PieChart``  — distribución por estado de pedido

Los gráficos son compatibles con Android, iOS y Web.

Mejoras 3.3:
- Cambiado de endpoint ``/products`` a ``/orders`` para datos de ventas reales.
- Gráficos renderizados con ``flet-charts`` en lugar de placeholders de texto.
- Eliminadas las importaciones de Plotly (ya no se usan en esta página).
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

import flet as ft

from i18n.es import (
    ANALYTICS_CHART_CATEGORIES,
    ANALYTICS_CHART_DAILY,
    ANALYTICS_CHART_PRICES,
    ANALYTICS_CHART_TYPES,
    ANALYTICS_TITLE,
    ANALYTICS_TOOLTIP_DATA,
    ERROR_NO_CONNECTION,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, require_auth

# Paleta de colores para los gráficos
_COLORS = [
    ft.Colors.BLUE_400,
    ft.Colors.GREEN_400,
    ft.Colors.ORANGE_400,
    ft.Colors.PURPLE_400,
    ft.Colors.RED_400,
    ft.Colors.TEAL_400,
]


class AnalyticsPage(ft.View):
    """
    Vista de análisis de ventas (ruta ``/analytics``).

    Carga los pedidos de los últimos 30 días al montarse y construye
    tres gráficos nativos con ``flet-charts``.

    Requiere sesión autenticada en ``AppState``. Si no existe, redirige a ``/``.
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de analytics.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        super().__init__(
            route="/analytics",
            padding=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(ANALYTICS_TITLE, size=20, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.TABLE_CHART,
                                    tooltip=ANALYTICS_TOOLTIP_DATA,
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
                self._build_charts_container(),
            ],
        )
        self._pg = page

        if not require_auth(page):
            return

        self._service = AppState.from_page(page).service
        asyncio.create_task(self._deferred_load())  # noqa: RUF006

    def build_content(self, page: ft.Page) -> ft.Container:
        """
        Devuelve un ``ft.Container`` fresh con la página de analíticas completa.

        Incluye los tres gráficos nativos (BarChart, LineChart, PieChart) y
        las barras horizontales por categoría. Funciona en Android APK y web.

        Args:
            page: Instancia global de ``ft.Page``.

        Returns:
            ``ft.Container`` con scroll y todos los gráficos.
        """
        fresh = AnalyticsPage(page)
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

    def _build_charts_container(self) -> ft.Column:
        """
        Inicializa el contenedor de gráficos vacío.

        Returns:
            ``ft.Column`` donde se insertan los gráficos dinámicamente.
        """
        self.charts_column = ft.Column(
            spacing=30,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        return self.charts_column

    def _card(self, title: str, content: ft.Control) -> ft.Container:
        """
        Envuelve un gráfico en una tarjeta con título.

        Args:
            title: Título visible sobre el gráfico.
            content: Control del gráfico a mostrar.

        Returns:
            ``ft.Container`` con estilo de tarjeta.
        """
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=16, weight=ft.FontWeight.W_600),
                    content,
                ],
                spacing=12,
            ),
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
        )

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    async def _deferred_load(self) -> None:
        """
        Espera a que la vista esté montada y carga los datos sin bloquear la UI.

        Todas las llamadas a la API se ejecutan en threads separados con
        ``asyncio.to_thread`` para no congelar el hilo principal de Flet.
        """
        await asyncio.sleep(0)
        if not self._service:
            notify_error(self._pg, ERROR_NO_CONNECTION)
            return

        # Lazy imports — pueden no estar disponibles en Android
        try:
            import pandas as pd
            import flet_charts as ftc
            # Guardar referencia para los métodos _build_*
            self._pd = pd
            self._ftc = ftc
        except ImportError as e:
            self.charts_column.controls.append(
                ft.Text(
                    f"Los gráficos de análisis no están disponibles en esta versión móvil.\n({e})",
                    color=ft.Colors.ORANGE_700,
                    text_align=ft.TextAlign.CENTER,
                )
            )
            self.update()
            return

        try:
            end_date = datetime.now().date()
            start_date = (datetime.now() - timedelta(days=30)).date()

            # Lanzar pedidos y productos en paralelo
            orders, products = await asyncio.gather(
                asyncio.to_thread(
                    self._service.get_orders,
                    date_from=start_date,
                    date_to=end_date,
                    status="any",
                    per_page=100,
                ),
                asyncio.to_thread(self._service.get_products, per_page=100),
            )

            if not orders:
                self.charts_column.controls.append(
                    ft.Text("Sin pedidos en los últimos 30 días.", color=ft.Colors.GREY_500)
                )
                self.update()
                return

            df = pd.DataFrame(orders)
            df["date_created"] = pd.to_datetime(df["date_created"])
            df["total"] = pd.to_numeric(df["total"], errors="coerce").fillna(0)

            category_map: dict[int, list[str]] = {
                p["id"]: [c["name"] for c in p.get("categories", [])] for p in products
            }

            self._build_revenue_chart(df)
            self._build_orders_line_chart(df)
            self._build_status_pie_chart(df)
            self._build_category_chart(orders, category_map)

            self.update()

        except Exception as exc:
            notify_error(self._pg, str(exc))

    # ------------------------------------------------------------------
    # Gráficos nativos con flet-charts
    # ------------------------------------------------------------------

    def _build_revenue_chart(self, df) -> None:
        """
        Construye el gráfico de barras de ingresos por día.

        Agrupa los pedidos por fecha y suma el campo ``total``.
        Añade un ``BarChart`` nativo a ``charts_column``.

        Args:
            df: DataFrame de pedidos con columnas ``date_created`` y ``total``.
        """
        daily = df.groupby(df["date_created"].dt.date)["total"].sum()
        if daily.empty:
            return

        max_val = float(daily.max()) or 1.0
        dates = list(daily.index)

        groups = [
            self._ftc.BarChartGroup(
                x=i,
                rods=[
                    self._ftc.BarChartRod(
                        from_y=0,
                        to_y=float(daily.iloc[i]),
                        width=16,
                        color=ft.Colors.BLUE_400,
                        border_radius=ft.BorderRadius(
                            top_left=4, top_right=4, bottom_left=0, bottom_right=0
                        ),
                    )
                ],
            )
            for i in range(len(daily))
        ]

        # Etiquetas del eje X: mostrar cada 5 días para no saturar
        x_labels = [
            self._ftc.ChartAxisLabel(
                value=i,
                label=ft.Text(str(dates[i].strftime("%d/%m")), size=10),
            )
            for i in range(0, len(dates), max(1, len(dates) // 6))
        ]

        # Etiquetas Y: valores abreviados (ej: 1.2k) para que no se pisen
        y_interval = max_val / 4
        y_labels = [
            self._ftc.ChartAxisLabel(
                value=y_interval * i,
                label=ft.Text(
                    f"{y_interval * i / 1000:.1f}k"
                    if y_interval * i >= 1000
                    else f"{int(y_interval * i)}",
                    size=9,
                    color=ft.Colors.GREY_600,
                ),
            )
            for i in range(5)
        ]

        chart = self._ftc.BarChart(
            groups=groups,
            max_y=max_val * 1.15,
            interactive=True,
            expand=True,
            height=220,
            bottom_axis=self._ftc.ChartAxis(labels=x_labels, show_labels=True),
            left_axis=self._ftc.ChartAxis(
                labels=y_labels,
                show_labels=True,
                label_size=46,
            ),
            horizontal_grid_lines=self._ftc.ChartGridLines(
                interval=max_val / 4,
                color=ft.Colors.GREY_200,
            ),
        )

        self.charts_column.controls.append(self._card(ANALYTICS_CHART_PRICES, chart))

    def _build_orders_line_chart(self, df) -> None:
        """
        Construye el gráfico de línea con la evolución de pedidos por día.

        Agrupa por fecha y cuenta el número de pedidos.
        Añade un ``LineChart`` nativo a ``charts_column``.

        Args:
            df: DataFrame de pedidos con columna ``date_created``.
        """
        daily_count = df.groupby(df["date_created"].dt.date).size()
        if daily_count.empty:
            return

        max_val = float(daily_count.max()) or 1.0

        points = [
            self._ftc.LineChartDataPoint(x=i, y=float(daily_count.iloc[i]))
            for i in range(len(daily_count))
        ]

        dates = list(daily_count.index)
        x_labels = [
            self._ftc.ChartAxisLabel(
                value=i,
                label=ft.Text(str(dates[i].strftime("%d/%m")), size=10),
            )
            for i in range(0, len(dates), max(1, len(dates) // 6))
        ]

        chart = self._ftc.LineChart(
            data_series=[
                self._ftc.LineChartData(
                    points=points,
                    color=ft.Colors.GREEN_500,
                    stroke_width=2,
                    curved=True,
                )
            ],
            max_y=max_val * 1.2,
            interactive=True,
            expand=True,
            height=220,
            bottom_axis=self._ftc.ChartAxis(labels=x_labels, show_labels=True),
            left_axis=self._ftc.ChartAxis(show_labels=True),
            horizontal_grid_lines=self._ftc.ChartGridLines(
                interval=max(1, max_val / 4), color=ft.Colors.GREY_200
            ),
        )

        self.charts_column.controls.append(self._card(ANALYTICS_CHART_DAILY, chart))

    def _build_status_pie_chart(self, df) -> None:
        """
        Construye el gráfico circular de distribución por estado de pedido.

        Agrupa por el campo ``status`` de los pedidos.
        Añade un ``PieChart`` nativo a ``charts_column``.

        Args:
            df: DataFrame de pedidos con columna ``status``.
        """
        if "status" not in df.columns:
            return

        status_counts = df["status"].value_counts()
        if status_counts.empty:
            return

        sections = [
            self._ftc.PieChartSection(
                value=float(count),
                title=f"{label}\n{count}",
                color=_COLORS[i % len(_COLORS)],
                radius=90,
                title_style=ft.TextStyle(
                    size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600
                ),
            )
            for i, (label, count) in enumerate(status_counts.items())
        ]

        chart = self._ftc.PieChart(
            sections=sections,
            sections_space=2,
            center_space_radius=40,
            expand=True,
            height=260,
        )

        self.charts_column.controls.append(self._card(ANALYTICS_CHART_TYPES, chart))

    def _build_category_chart(
        self,
        orders: list[dict],
        category_map: dict[int, list[str]],
    ) -> None:
        """
        Construye un gráfico de barras horizontales con las unidades vendidas
        por categoría de producto en los últimos 30 días.

        Recorre los ``line_items`` de cada pedido, busca la categoría del
        producto en ``category_map`` y suma las cantidades.

        Args:
            orders: Lista de pedidos de los últimos 30 días.
            category_map: Diccionario ``{product_id: [categoria, ...]}``.
        """
        # Sumar unidades por categoría
        sales: dict[str, int] = {}
        for order in orders:
            for item in order.get("line_items", []):
                pid = item.get("product_id")
                qty = int(item.get("quantity") or 1)
                cats = category_map.get(pid, ["Sin categoría"])
                for cat in cats:
                    sales[cat] = sales.get(cat, 0) + qty

        if not sales:
            return

        # Ordenar de mayor a menor
        sorted_sales = sorted(sales.items(), key=lambda x: x[1], reverse=True)
        max_qty = sorted_sales[0][1] or 1

        # Barras horizontales como filas de progreso — funciona en cualquier
        # ancho de pantalla sin que los nombres de categoría se pisen.
        rows = []
        for i, (cat, qty) in enumerate(sorted_sales):
            bar_pct = qty / max_qty
            rows.append(
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(
                                    cat,
                                    size=12,
                                    expand=True,
                                    no_wrap=False,
                                ),
                                ft.Text(
                                    f"{qty} ud.",
                                    size=12,
                                    weight=ft.FontWeight.W_600,
                                    color=_COLORS[i % len(_COLORS)],
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.ProgressBar(
                            value=bar_pct,
                            height=8,
                            color=_COLORS[i % len(_COLORS)],
                            bgcolor=ft.Colors.GREY_100,
                            border_radius=4,
                        ),
                    ],
                    spacing=4,
                )
            )

        chart = ft.Column(controls=rows, spacing=14, expand=True)

        self.charts_column.controls.append(self._card(ANALYTICS_CHART_CATEGORIES, chart))


def _build_android_analytics(page: ft.Page) -> None:
    """Página de analíticas para Android — Container+Column fresh."""
    import asyncio
    from datetime import datetime
    from collections import Counter
    from services.app_state import AppState
    from i18n.es import ANALYTICS_TITLE, DASHBOARD_CURRENCY

    state = AppState.from_page(page)
    navigate = page.data.get("navigate") if page.data else None

    status_text = ft.Text("Calculando analíticas...", color=ft.Colors.BLUE_600)
    summary_col = ft.Column([], spacing=6)
    daily_col = ft.Column([], spacing=4)
    status_col = ft.Column([], spacing=4)
    top_products_col = ft.Column([], spacing=4)
    chart_container = ft.Column([], spacing=4)  # gráfico de barras si flet-charts funciona

    async def load_data():
        try:
            svc = state.service
            orders = await asyncio.to_thread(svc.get_orders, per_page=100)
            now = datetime.now()
            month_orders = [o for o in orders
                           if (now - datetime.fromisoformat(o["date_created"][:19])).days <= 30]

            total_rev = sum(float(o.get("total", 0)) for o in month_orders)
            n = len(month_orders)
            avg = total_rev / n if n > 0 else 0

            summary_col.controls = [
                ft.Text("Últimos 30 días", size=16, weight=ft.FontWeight.W_600),
                ft.Text(f"Ingresos totales: {DASHBOARD_CURRENCY}{total_rev:.2f}", size=15),
                ft.Text(f"Número de pedidos: {n}", size=15),
                ft.Text(f"Ticket medio: {DASHBOARD_CURRENCY}{avg:.2f}", size=15),
            ]

            # Por estado
            statuses = Counter(o.get("status", "?") for o in month_orders)
            status_col.controls = [ft.Text("Por estado:", size=15, weight=ft.FontWeight.W_600)]
            for s, cnt in statuses.most_common():
                pct = cnt / n * 100 if n > 0 else 0
                status_col.controls.append(ft.Text(f"  {s}: {cnt} ({pct:.0f}%)", size=13))

            # Ingresos por día (últimos 7 días)
            daily_rev: dict = {}
            for o in month_orders:
                day = o.get("date_created", "")[:10]
                daily_rev[day] = daily_rev.get(day, 0) + float(o.get("total", 0))
            daily_col.controls = [ft.Text("Ingresos por día (últimos 7):", size=15, weight=ft.FontWeight.W_600)]
            for day in sorted(daily_rev)[-7:]:
                daily_col.controls.append(ft.Text(f"  {day}: {DASHBOARD_CURRENCY}{daily_rev[day]:.2f}", size=13))

            # Top productos
            product_counts: Counter = Counter()
            for o in month_orders:
                for item in o.get("line_items", []):
                    product_counts[item.get("name", "?")] += item.get("quantity", 1)
            top_products_col.controls = [ft.Text("Top productos (30 días):", size=15, weight=ft.FontWeight.W_600)]
            for name, qty in product_counts.most_common(5):
                top_products_col.controls.append(ft.Text(f"  {name}: {qty} uds", size=13))

            # Test gráfico de barras con flet-charts
            try:
                import flet_charts as ftc
                bar_groups = []
                days_sorted = sorted(daily_rev)[-7:]
                max_val = max(daily_rev[d] for d in days_sorted) if days_sorted else 1
                for i, day in enumerate(days_sorted):
                    val = daily_rev[day]
                    bar_groups.append(ftc.BarChartGroup(
                        x=i,
                        rods=[ftc.BarChartRod(
                            from_y=0,
                            to_y=val,
                            color=ft.Colors.INDIGO_400,
                            width=20,
                            tooltip=ftc.BarChartRodTooltip(
                                text=f"{val:.0f}€",
                                text_style=ft.TextStyle(
                                    color=ft.Colors.WHITE,
                                    weight=ft.FontWeight.BOLD,
                                    size=12,
                                ),
                            ),
                        )],
                    ))
                # Etiquetas eje X: día/mes abreviado
                bottom_labels = [
                    ftc.ChartAxisLabel(
                        value=i,
                        label=ft.Text(
                            datetime.strptime(day, "%Y-%m-%d").strftime("%d/%m"),
                            size=10,
                            color=ft.Colors.BLACK,
                        ),
                    )
                    for i, day in enumerate(days_sorted)
                ]
                chart_container.controls = [
                    ft.Text("Ingresos últimos 7 días:", size=15, weight=ft.FontWeight.W_600),
                    ftc.BarChart(
                        groups=bar_groups,
                        max_y=max_val * 1.2,
                        height=220,
                        expand=True,
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, ft.Colors.GREY_300),
                        tooltip=ftc.BarChartTooltip(
                            bgcolor=ft.Colors.INDIGO_700,
                            border_radius=6,
                        ),
                        bottom_axis=ftc.ChartAxis(
                            labels=bottom_labels,
                            label_size=30,
                        ),
                        left_axis=ftc.ChartAxis(
                            show_labels=True,
                            label_size=45,
                        ),
                    ),
                ]
            except Exception as chart_ex:
                chart_container.controls = [ft.Text(f"Gráfico no disponible: {chart_ex}", size=12, color=ft.Colors.GREY_500)]

            status_text.value = ""
            page.update()
        except Exception as ex:
            status_text.value = f"Error: {ex}"
            page.update()

    async def go_back(e):
        if navigate:
            await navigate("/dashboard")

    page.add(ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(ANALYTICS_TITLE, size=28, weight=ft.FontWeight.BOLD),
                ft.TextButton("← Dashboard", on_click=go_back),
                ft.Divider(),
                status_text,
                summary_col,
                ft.Divider(),
                chart_container,
                ft.Divider(),
                status_col,
                ft.Divider(),
                daily_col,
                ft.Divider(),
                top_products_col,
            ],
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
        ),
        padding=20,
        expand=True,
    ))

    asyncio.create_task(load_data())
