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
from collections import defaultdict
from datetime import datetime, timedelta

import flet as ft
import flet_charts as ftc
import pandas as pd

from i18n.es import (
    ANALYTICS_TITLE, ANALYTICS_TOOLTIP_DATA,
    ANALYTICS_CHART_PRICES, ANALYTICS_CHART_TYPES, ANALYTICS_CHART_DAILY,
    ANALYTICS_CHART_DAILY_X, ANALYTICS_CHART_DAILY_Y,
    ERROR_NO_CONNECTION,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, require_auth

# Paleta de colores para los gráficos
_COLORS = [
    ft.Colors.BLUE_400, ft.Colors.GREEN_400, ft.Colors.ORANGE_400,
    ft.Colors.PURPLE_400, ft.Colors.RED_400, ft.Colors.TEAL_400,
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
                        ft.Text(ANALYTICS_TITLE, size=30, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                        ft.IconButton(
                            icon=ft.Icons.TABLE_CHART,
                            tooltip=ANALYTICS_TOOLTIP_DATA,
                            on_click=lambda _: asyncio.create_task(page.push_route("/data")),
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
                self._build_charts_container(),
            ],
        )
        self._pg = page

        if not require_auth(page):
            return

        self._service = AppState.from_page(page).service
        asyncio.create_task(self._deferred_load())

    # ------------------------------------------------------------------
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_charts_container(self) -> ft.Column:
        """
        Inicializa el contenedor de gráficos vacío.

        Returns:
            ``ft.Column`` donde se insertan los gráficos dinámicamente.
        """
        self.charts_column = ft.Column(spacing=30, expand=True)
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
        """Espera a que la vista esté montada y luego carga datos."""
        await asyncio.sleep(0)
        self._load_data()

    def _load_data(self) -> None:
        """
        Carga los pedidos completados de los últimos 30 días.

        Usa ``WooCommerceService.get_orders`` con ``status="any"`` para
        incluir todos los estados. Convierte la respuesta en un DataFrame
        y genera los tres gráficos.
        """
        if not self._service:
            notify_error(self._pg, ERROR_NO_CONNECTION)
            return

        try:
            end_date = datetime.now().date()
            start_date = (datetime.now() - timedelta(days=30)).date()

            orders = self._service.get_orders(
                date_from=start_date,
                date_to=end_date,
                status="any",
                per_page=100,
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

            self._build_revenue_chart(df)
            self._build_orders_line_chart(df)
            self._build_status_pie_chart(df)

            self.update()

        except Exception as exc:
            notify_error(self._pg, str(exc))

    # ------------------------------------------------------------------
    # Gráficos nativos con flet-charts
    # ------------------------------------------------------------------

    def _build_revenue_chart(self, df: pd.DataFrame) -> None:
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
            ftc.BarChartGroup(
                x=i,
                rods=[
                    ftc.BarChartRod(
                        from_y=0,
                        to_y=float(daily.iloc[i]),
                        width=16,
                        color=ft.Colors.BLUE_400,
                        border_radius=ft.BorderRadius(top_left=4, top_right=4, bottom_left=0, bottom_right=0),
                    )
                ],
            )
            for i in range(len(daily))
        ]

        # Etiquetas del eje X: mostrar cada 5 días para no saturar
        x_labels = [
            ftc.ChartAxisLabel(
                value=i,
                label=ft.Text(str(dates[i].strftime("%d/%m")), size=10),
            )
            for i in range(0, len(dates), max(1, len(dates) // 6))
        ]

        chart = ftc.BarChart(
            groups=groups,
            max_y=max_val * 1.15,
            interactive=True,
            expand=True,
            height=220,
            bottom_axis=ftc.ChartAxis(labels=x_labels, show_labels=True),
            left_axis=ftc.ChartAxis(show_labels=True),
            horizontal_grid_lines=ftc.ChartGridLines(interval=max_val / 4, color=ft.Colors.GREY_200),
        )

        self.charts_column.controls.append(
            self._card(ANALYTICS_CHART_PRICES, chart)
        )

    def _build_orders_line_chart(self, df: pd.DataFrame) -> None:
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
            ftc.LineChartDataPoint(x=i, y=float(daily_count.iloc[i]))
            for i in range(len(daily_count))
        ]

        dates = list(daily_count.index)
        x_labels = [
            ftc.ChartAxisLabel(
                value=i,
                label=ft.Text(str(dates[i].strftime("%d/%m")), size=10),
            )
            for i in range(0, len(dates), max(1, len(dates) // 6))
        ]

        chart = ftc.LineChart(
            data_series=[
                ftc.LineChartData(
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
            bottom_axis=ftc.ChartAxis(labels=x_labels, show_labels=True),
            left_axis=ftc.ChartAxis(show_labels=True),
            horizontal_grid_lines=ftc.ChartGridLines(interval=max(1, max_val / 4), color=ft.Colors.GREY_200),
        )

        self.charts_column.controls.append(
            self._card(ANALYTICS_CHART_DAILY, chart)
        )

    def _build_status_pie_chart(self, df: pd.DataFrame) -> None:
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
            ftc.PieChartSection(
                value=float(count),
                title=f"{label}\n{count}",
                color=_COLORS[i % len(_COLORS)],
                radius=90,
                title_style=ft.TextStyle(size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
            )
            for i, (label, count) in enumerate(status_counts.items())
        ]

        chart = ftc.PieChart(
            sections=sections,
            sections_space=2,
            center_space_radius=40,
            expand=True,
            height=260,
        )

        self.charts_column.controls.append(
            self._card(ANALYTICS_CHART_TYPES, chart)
        )
