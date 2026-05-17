"""
Módulo de la página de análisis de ventas de WooDash.

Contiene `AnalyticsPage`, la vista de visualización de datos analíticos.
Consulta los productos creados en los últimos 30 días, los convierte en
un DataFrame de pandas y genera tres gráficos con Plotly:
- Distribución de precios (histograma).
- Tipos de productos (gráfico circular).
- Productos creados por día (línea temporal).

NOTA: Actualmente los gráficos de Plotly no son compatibles con los builds
nativos de Flet para Android/iOS. Para móvil se deberán migrar a los
controles nativos `ft.BarChart`, `ft.LineChart` y `ft.PieChart`.
"""

import flet as ft
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from woocommerce import API


class AnalyticsPage(ft.View):
    """
    Vista de análisis de datos de productos (ruta ``/analytics``).

    Carga automáticamente los productos de los últimos 30 días al
    montarse y construye tres gráficos de análisis sobre esos datos.

    Requiere que `page.client_storage` contenga la clave ``"wc_credentials"``
    con las credenciales guardadas por `LoginPage`. Si no existen, redirige
    automáticamente a ``/``.

    Attributes:
        wcapi: Instancia de `woocommerce.API` reconstruida desde
               `client_storage`, o `None` si no hay credenciales.
        charts_column: `ft.Column` donde se añaden los contenedores
                       de cada gráfico al llamar a `load_data`.
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de analytics.

        Inicializa el layout con un encabezado y la columna de gráficos.
        Después del `super().__init__`, reconstruye la conexión a la API
        y dispara la carga de datos.

        Args:
            page: Instancia global de `ft.Page`. Se guarda en `self.page`
                  para navegación y notificaciones.
        """
        super().__init__(
            route="/analytics",
            padding=20,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("Análisis de Ventas", size=30, weight=ft.FontWeight.BOLD),
                        ft.IconButton(
                            icon=ft.Icons.TABLE_CHART,
                            tooltip="Ver Datos",
                            on_click=lambda _: page.go("/data")
                        )
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                ),
                self._build_charts(page)
            ]
        )
        self.page = page
        self._init_wcapi()
        self.load_data()

    def _init_wcapi(self) -> None:
        """
        Reconstruye la instancia de la API de WooCommerce.

        Lee las credenciales desde `page.client_storage` (clave ``"wc_credentials"``)
        y crea una instancia de `woocommerce.API`. Si no existen credenciales,
        asigna `None` a `self.wcapi` y redirige al usuario a ``/``.

        Este método es idéntico al de `DataPage` porque la API de WooCommerce
        no es serializable y debe reconstruirse en cada vista que la necesite.
        """
        credentials = self.page.shared_preferences.get("wc_credentials")
        if credentials:
            self.wcapi = API(
                url=credentials["url"],
                consumer_key=credentials["consumer_key"],
                consumer_secret=credentials["consumer_secret"],
                version="wc/v3"
            )
        else:
            self.wcapi = None
            self.page.go("/")

    def _build_charts(self, page: ft.Page) -> ft.Column:
        """
        Inicializa y devuelve la columna contenedora de gráficos.

        Crea un `ft.Column` vacío y lo almacena en `self.charts_column`.
        Los gráficos se añaden dinámicamente a esta columna desde
        `_create_price_distribution`, `_create_product_types` y
        `_create_daily_products`.

        Args:
            page: Instancia de `ft.Page`. Recibida para mantener consistencia
                  con el patrón de construcción de la vista, aunque no se
                  usa directamente en este método.

        Returns:
            `ft.Column` vacía que actúa como contenedor de gráficos.
        """
        self.charts_column = ft.Column(spacing=20)
        return self.charts_column

    def load_data(self) -> None:
        """
        Carga los datos de los últimos 30 días y genera los gráficos.

        Consulta el endpoint ``GET /products`` con un rango de fechas de
        los últimos 30 días (hasta 100 productos). Convierte la respuesta
        en un `pd.DataFrame` y llama a los tres métodos de creación de
        gráficos en secuencia.

        Si el DataFrame resulta vacío, los métodos de gráficos comprueban
        la existencia de las columnas antes de operar, evitando errores.

        Solo ejecuta la petición si `self.wcapi` está inicializado.
        Los errores de red se muestran en un `SnackBar`.

        Note:
            La consulta se realiza sobre el endpoint ``/products``, no sobre
            ``/orders``. Para un análisis real de ventas se debería usar
            el endpoint de pedidos (``/orders``). Esto está identificado
            como tarea pendiente en el ROADMAP (tarea 3.3).
        """
        if not self.wcapi:
            return

        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)

            response = self.wcapi.get("products", params={
                "after": start_date.strftime("%Y-%m-%d"),
                "before": end_date.strftime("%Y-%m-%d"),
                "per_page": 100
            })

            if response.status_code == 200:
                products = response.json()
                df = pd.DataFrame(products)

                self._create_price_distribution(df)
                self._create_product_types(df)
                self._create_daily_products(df)

                self.update()

        except Exception as e:
            snack = ft.SnackBar(content=ft.Text(f"Error: {str(e)}"))
            self.page.show_snack_bar = snack
            snack.open = True

    def _create_price_distribution(self, df: pd.DataFrame) -> None:
        """
        Crea el gráfico de distribución de precios y lo añade a la columna.

        Convierte la columna ``price`` a numérico (los precios vienen como
        string en la API de WooCommerce) y genera un histograma con Plotly.

        Añade un `ft.Container` placeholder a `self.charts_column`.
        El gráfico de Plotly está generado pero no renderizado porque
        `ft.PlotlyChart` no es compatible con los builds móviles de Flet.
        Pendiente de migrar a `ft.BarChart` (ROADMAP tarea 3.3).

        Args:
            df: DataFrame con los productos obtenidos de la API.
                Debe contener la columna ``"price"`` para que el gráfico
                se genere; si no existe, el método retorna sin hacer nada.
        """
        if 'price' in df.columns:
            df['price'] = pd.to_numeric(df['price'], errors='coerce')
            fig = px.histogram(
                df,
                x='price',
                title='Distribución de Precios',
                labels={'price': 'Precio', 'count': 'Cantidad'}
            )
            self.charts_column.controls.append(
                ft.Container(
                    content=ft.Text("Distribución de Precios"),
                    padding=10,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10
                )
            )

    def _create_product_types(self, df: pd.DataFrame) -> None:
        """
        Crea el gráfico de tipos de productos y lo añade a la columna.

        Agrupa los productos por su campo ``type`` (e.g. ``simple``,
        ``variable``, ``grouped``) y genera un gráfico circular con Plotly.

        Añade un `ft.Container` placeholder a `self.charts_column`.
        Pendiente de migrar a `ft.PieChart` para compatibilidad móvil
        (ROADMAP tarea 3.3).

        Args:
            df: DataFrame con los productos obtenidos de la API.
                Debe contener la columna ``"type"`` para que el gráfico
                se genere; si no existe, el método retorna sin hacer nada.
        """
        if 'type' in df.columns:
            type_counts = df['type'].value_counts()
            fig = px.pie(
                values=type_counts.values,
                names=type_counts.index,
                title='Tipos de Productos'
            )
            self.charts_column.controls.append(
                ft.Container(
                    content=ft.Text("Tipos de Productos"),
                    padding=10,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10
                )
            )

    def _create_daily_products(self, df: pd.DataFrame) -> None:
        """
        Crea el gráfico de productos creados por día y lo añade a la columna.

        Convierte la columna ``date_created`` a `datetime`, agrupa por fecha
        (sin hora) y cuenta el número de productos creados cada día.
        Genera un gráfico de línea temporal con Plotly.

        Añade un `ft.Container` placeholder a `self.charts_column`.
        Pendiente de migrar a `ft.LineChart` para compatibilidad móvil
        (ROADMAP tarea 3.3).

        Args:
            df: DataFrame con los productos obtenidos de la API.
                Debe contener la columna ``"date_created"`` para que el
                gráfico se genere; si no existe, el método retorna sin
                hacer nada.
        """
        if 'date_created' in df.columns:
            df['date_created'] = pd.to_datetime(df['date_created'])
            daily_counts = df.groupby(df['date_created'].dt.date).size()
            fig = px.line(
                x=daily_counts.index,
                y=daily_counts.values,
                title='Productos por Día',
                labels={'x': 'Fecha', 'y': 'Cantidad'}
            )
            self.charts_column.controls.append(
                ft.Container(
                    content=ft.Text("Productos por Día"),
                    padding=10,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10
                )
            )
