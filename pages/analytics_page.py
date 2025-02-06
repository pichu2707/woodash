import flet as ft
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from woocommerce import API

class AnalyticsPage(ft.View):
    def __init__(self, page: ft.Page):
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

    def _init_wcapi(self):
        credentials = self.page.client_storage.get("wc_credentials")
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

    def _build_charts(self, page):
        self.charts_column = ft.Column(spacing=20)
        return self.charts_column

    def load_data(self):
        if not self.wcapi:
            return

        try:
            # Get last 30 days of data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            
            response = self.wcapi.get("products", params={
                "after": start_date.strftime("%Y-%m-%d"),
                "before": end_date.strftime("%Y-%m-%d"),
                "per_page": 100
            })
            
            if response.status_code == 200:
                products = response.json()
                
                # Convert to DataFrame
                df = pd.DataFrame(products)
                
                # Create charts
                self._create_price_distribution(df)
                self._create_product_types(df)
                self._create_daily_products(df)
                
                self.update()
                
        except Exception as e:
            snack = ft.SnackBar(content=ft.Text(f"Error: {str(e)}"))
            self.page.show_snack_bar = snack
            snack.open = True

    def _create_price_distribution(self, df):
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
                    bgcolor=ft.colors.WHITE,
                    border_radius=10
                )
            )

    def _create_product_types(self, df):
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
                    bgcolor=ft.colors.WHITE,
                    border_radius=10
                )
            )

    def _create_daily_products(self, df):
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
                    bgcolor=ft.colors.WHITE,
                    border_radius=10
                )
            )