import flet as ft
from datetime import datetime
from woocommerce import API

class DataPage(ft.View):
    def __init__(self, page: ft.Page):
        super().__init__(
            route="/data",
            padding=20,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("Datos de Productos", size=30, weight=ft.FontWeight.BOLD),
                        ft.IconButton(
                            icon=ft.Icons.ANALYTICS,
                            tooltip="Ver Análisis",
                            on_click=lambda _: page.go("/analytics")
                        )
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                ),
                self._build_filters(page),
                self._build_table()
            ]
        )
        self.page = page
        self._init_wcapi()
        self.load_parent_products()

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

    def _build_filters(self, page):
        # Date filter
        self.date_from = ft.DatePicker(
            on_change=lambda e: self.update_data(e),
            first_date=datetime(2000, 1, 1),
            last_date=datetime(2100, 12, 31)
        )
        self.date_to = ft.DatePicker(
            on_change=lambda e: self.update_data(e),
            first_date=datetime(2000, 1, 1),
            last_date=datetime(2100, 12, 31)
        )
        page.overlay.extend([self.date_from, self.date_to])
        
        # Price filter
        self.price_from = ft.TextField(
            label="Precio desde",
            width=150,
            on_change=self.update_data
        )
        self.price_to = ft.TextField(
            label="Precio hasta",
            width=150,
            on_change=self.update_data
        )
        
        # Parent product filter
        self.parent_filter = ft.Dropdown(
            label="Producto padre",
            width=300,
            options=[ft.dropdown.Option("todos", "Todos los productos")],
            on_change=self.update_data
        )
        
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("Fechas:"),
                            ft.TextButton(
                                "Desde",
                                on_click=lambda _: self.page.overlay.append(self.date_from)
                                if self.date_from not in self.page.overlay else
                                self.date_from.pick_date()
                            ),
                            ft.TextButton(
                                "Hasta",
                                on_click=lambda _: self.page.overlay.append(self.date_to)
                                if self.date_to not in self.page.overlay else
                                self.date_to.pick_date()
                            )
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Precio:"),
                            self.price_from,
                            self.price_to
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ft.Text("Filtrar por:"),
                            self.parent_filter
                        ]
                    )
                ],
                spacing=20
            ),
            padding=20
        )

    def _build_table(self):
        self.data_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Producto")),
                ft.DataColumn(ft.Text("Tipo")),
                ft.DataColumn(ft.Text("Precio")),
                ft.DataColumn(ft.Text("Fecha"))
            ],
            rows=[]
        )
        return self.data_table

    def load_parent_products(self):
        if self.wcapi:
            try:
                response = self.wcapi.get("products", params={"parent": 0})
                if response.status_code == 200:
                    products = response.json()
                    self.parent_filter.options = [
                        ft.dropdown.Option("todos", "Todos los productos")
                    ] + [
                        ft.dropdown.Option(str(product["id"]), product["name"])
                        for product in products
                    ]
                    self.update()
            except Exception as e:
                snack = ft.SnackBar(content=ft.Text(f"Error: {str(e)}"))
                self.page.show_snack_bar = snack
                snack.open = True

    def update_data(self, e):
        if not self.wcapi:
            return

        params = {"per_page": 100}
        
        # Add date filters
        if self.date_from.value and self.date_to.value:
            params["after"] = self.date_from.value.strftime("%Y-%m-%d")
            params["before"] = self.date_to.value.strftime("%Y-%m-%d")
            
        # Add parent filter
        if self.parent_filter.value and self.parent_filter.value != "todos":
            params["parent"] = self.parent_filter.value
            
        try:
            response = self.wcapi.get("products", params=params)
            if response.status_code == 200:
                products = response.json()
                
                # Apply price filters
                if self.price_from.value:
                    products = [p for p in products if float(p.get("price", 0)) >= float(self.price_from.value)]
                if self.price_to.value:
                    products = [p for p in products if float(p.get("price", 0)) <= float(self.price_to.value)]
                
                # Update table
                self.data_table.rows = [
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(product["id"]))),
                            ft.DataCell(ft.Text(product["name"])),
                            ft.DataCell(ft.Text(product["type"])),
                            ft.DataCell(ft.Text(product["price"])),
                            ft.DataCell(ft.Text(product["date_created"].split("T")[0]))
                        ]
                    )
                    for product in products
                ]
                self.update()
        except Exception as e:
            snack = ft.SnackBar(content=ft.Text(f"Error: {str(e)}"))
            self.page.show_snack_bar = snack
            snack.open = True