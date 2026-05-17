"""
Módulo de la página de análisis de ventas de WooDash.

Contiene ``AnalyticsPage``, la vista de visualización de datos analíticos.
Consulta los productos creados en los últimos 30 días a través de
``WooCommerceService``, los convierte en un DataFrame de pandas y genera
tres gráficos de análisis.

NOTA: Los gráficos de Plotly no son compatibles con builds nativos de Flet
para Android/iOS. Para móvil deberán migrarse a ``ft.BarChart``,
``ft.LineChart`` y ``ft.PieChart`` (ROADMAP tarea 3.3).
"""

import flet as ft
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

from i18n.es import (
    ANALYTICS_TITLE, ANALYTICS_TOOLTIP_DATA,
    ANALYTICS_CHART_PRICES, ANALYTICS_CHART_TYPES, ANALYTICS_CHART_DAILY,
    ANALYTICS_CHART_PRICES_X, ANALYTICS_CHART_PRICES_Y,
    ANALYTICS_CHART_DAILY_X, ANALYTICS_CHART_DAILY_Y,
    ERROR_NO_CONNECTION,
)
from services.app_state import AppState
from services.ui_helpers import notify_error, require_auth


class AnalyticsPage(ft.View):
    """
    Vista de análisis de datos de productos (ruta ``/analytics``).

    Carga automáticamente los datos de los últimos 30 días al montarse
    y construye tres contenedores de gráficos.

    Requiere sesión autenticada en ``AppState``. Si no existe, redirige a ``/``.

    Attributes:
        charts_column: ``ft.Column`` donde se insertan los gráficos dinámicamente.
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
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(ANALYTICS_TITLE, size=30, weight=ft.FontWeight.BOLD),
                        ft.IconButton(
                            icon=ft.Icons.TABLE_CHART,
                            tooltip=ANALYTICS_TOOLTIP_DATA,
                            on_click=lambda _: page.go("/data"),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                self._build_charts(),
            ],
        )
        self.page = page

        if not require_auth(page):
            return

        self._service = AppState.from_page(page).service
        self._load_data()

    # ------------------------------------------------------------------
    # Construcción de UI
    # ------------------------------------------------------------------

    def _build_charts(self) -> ft.Column:
        """
        Inicializa y devuelve la columna contenedora de gráficos.

        Los gráficos se añaden dinámicamente en ``_load_data``.

        Returns:
            ``ft.Column`` vacía que actúa de contenedor.
        """
        self.charts_column = ft.Column(spacing=20)
        return self.charts_column

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    def _load_data(self) -> None:
        """
        Carga los datos de los últimos 30 días y genera los gráficos.

        Usa ``WooCommerceService.get_products`` con el rango de fechas
        de los últimos 30 días. Convierte la respuesta en un ``pd.DataFrame``
        y llama a los tres métodos de creación de gráficos en secuencia.

        Note:
            La consulta usa el endpoint ``/products``. Para analítica real
            de ventas debería usarse ``/orders`` (ROADMAP tarea 3.3).
        """
        if not self._service:
            notify_error(self.page, ERROR_NO_CONNECTION)
            return

        try:
            end_date = datetime.now().date()
            start_date = (datetime.now() - timedelta(days=30)).date()

            products = self._service.get_products(
                date_from=start_date,
                date_to=end_date,
            )
            df = pd.DataFrame(products)

            self._create_price_distribution(df)
            self._create_product_types(df)
            self._create_daily_products(df)

            self.update()

        except Exception as exc:
            notify_error(self.page, str(exc))

    # ------------------------------------------------------------------
    # Gráficos
    # ------------------------------------------------------------------

    def _create_price_distribution(self, df: pd.DataFrame) -> None:
        """
        Crea el gráfico de distribución de precios.

        Convierte la columna ``price`` a numérico y genera un histograma.
        Añade un contenedor placeholder a ``charts_column`` porque
        ``ft.PlotlyChart`` no es compatible con builds móviles de Flet.
        Pendiente de migrar a ``ft.BarChart`` (ROADMAP tarea 3.3).

        Args:
            df: DataFrame con los productos. Necesita la columna ``"price"``.
        """
        if "price" not in df.columns or df.empty:
            return

        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        px.histogram(
            df,
            x="price",
            title=ANALYTICS_CHART_PRICES,
            labels={"price": ANALYTICS_CHART_PRICES_X, "count": ANALYTICS_CHART_PRICES_Y},
        )
        self.charts_column.controls.append(
            ft.Container(
                content=ft.Text(ANALYTICS_CHART_PRICES, weight=ft.FontWeight.BOLD),
                padding=10,
                bgcolor=ft.Colors.WHITE,
                border_radius=10,
            )
        )

    def _create_product_types(self, df: pd.DataFrame) -> None:
        """
        Crea el gráfico de tipos de productos.

        Agrupa por la columna ``type`` y genera un gráfico circular.
        Pendiente de migrar a ``ft.PieChart`` (ROADMAP tarea 3.3).

        Args:
            df: DataFrame con los productos. Necesita la columna ``"type"``.
        """
        if "type" not in df.columns or df.empty:
            return

        type_counts = df["type"].value_counts()
        px.pie(
            values=type_counts.values,
            names=type_counts.index,
            title=ANALYTICS_CHART_TYPES,
        )
        self.charts_column.controls.append(
            ft.Container(
                content=ft.Text(ANALYTICS_CHART_TYPES, weight=ft.FontWeight.BOLD),
                padding=10,
                bgcolor=ft.Colors.WHITE,
                border_radius=10,
            )
        )

    def _create_daily_products(self, df: pd.DataFrame) -> None:
        """
        Crea el gráfico de productos creados por día.

        Convierte ``date_created`` a datetime, agrupa por fecha y genera
        un gráfico de línea temporal.
        Pendiente de migrar a ``ft.LineChart`` (ROADMAP tarea 3.3).

        Args:
            df: DataFrame con los productos. Necesita la columna ``"date_created"``.
        """
        if "date_created" not in df.columns or df.empty:
            return

        df["date_created"] = pd.to_datetime(df["date_created"])
        daily_counts = df.groupby(df["date_created"].dt.date).size()
        px.line(
            x=daily_counts.index,
            y=daily_counts.values,
            title=ANALYTICS_CHART_DAILY,
            labels={"x": ANALYTICS_CHART_DAILY_X, "y": ANALYTICS_CHART_DAILY_Y},
        )
        self.charts_column.controls.append(
            ft.Container(
                content=ft.Text(ANALYTICS_CHART_DAILY, weight=ft.FontWeight.BOLD),
                padding=10,
                bgcolor=ft.Colors.WHITE,
                border_radius=10,
            )
        )
