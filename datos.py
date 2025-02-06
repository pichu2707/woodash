import flet as ft
from woocommerce import API
import datetime

class InputData(ft.UserControl):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.wcapi = None
        self.data_table = None
        print("✅ InputData ha sido inicializado correctamente")

    def build(self):
        self.text_field_url = ft.TextField(
            hint_text="URL de la tienda",
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
        )

        self.text_field_consumer_key = ft.TextField(
            hint_text="API Key de WooCommerce",
            password=True,
            can_reveal_password=True,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
        )

        self.text_field_consumer_secret = ft.TextField(
            hint_text="Secret Key de WooCommerce",
            password=True,
            can_reveal_password=True,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
        )

        self.button = ft.ElevatedButton(
            "Conectar",
            on_click=self.buttonClick,
            style=ft.ButtonStyle(
                color={ft.MaterialState.DEFAULT: "white"},
                bgcolor={ft.MaterialState.DEFAULT: "blue"},
            ),
        )

        # Product filter dropdown
        self.product_filter = ft.Dropdown(
            label="Filtrar por producto padre",
            options=[],
            visible=False,
            on_change=self.filter_products
        )

        # Data table
        self.data_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Producto")),
                ft.DataColumn(ft.Text("Tipo")),
                ft.DataColumn(ft.Text("Precio")),
                ft.DataColumn(ft.Text("Fecha")),
            ],
            rows=[],
            visible=False
        )

        return ft.Column(
            controls=[
                self.text_field_url,
                self.text_field_consumer_key,
                self.text_field_consumer_secret,
                self.button,
                self.product_filter,
                self.data_table,
            ],
            spacing=10,
        )

    def buttonClick(self, e):
        url = self.text_field_url.value
        consumer_key = self.text_field_consumer_key.value
        consumer_secret = self.text_field_consumer_secret.value

        if not url or not consumer_key or not consumer_secret:
            print("⚠️ Error: Debes introducir los datos de conexión")
            self.page.show_snack_bar(
                ft.SnackBar(content=ft.Text("Por favor, completa todos los campos"))
            )
            return

        try:
            self.wcapi = API(
                url=url,
                consumer_key=consumer_key,
                consumer_secret=consumer_secret,
                version="wc/v3"
            )
            
            # Test connection
            response = self.wcapi.get("products")
            if response.status_code == 200:
                print("✅ Conexión exitosa con WooCommerce")
                self.page.show_snack_bar(
                    ft.SnackBar(content=ft.Text("Conexión exitosa!"))
                )
                self.load_parent_products()
                self.product_filter.visible = True
                self.data_table.visible = True
                self.update()
            else:
                raise Exception(f"Error de conexión: {response.status_code}")
                
        except Exception as e:
            print(f"⚠️ Error de conexión: {str(e)}")
            self.page.show_snack_bar(
                ft.SnackBar(content=ft.Text(f"Error de conexión: {str(e)}"))
            )

    def load_parent_products(self):
        """Cargar productos padre para el filtro"""
        if self.wcapi:
            response = self.wcapi.get("products", params={"parent": 0})
            if response.status_code == 200:
                products = response.json()
                self.product_filter.options = [
                    ft.dropdown.Option("todos", "Todos los productos")
                ] + [
                    ft.dropdown.Option(str(product["id"]), product["name"])
                    for product in products
                ]
                self.update()

    def filter_products(self, e):
        """Filtrar productos por producto padre"""
        if self.wcapi and hasattr(self, 'current_start_date') and hasattr(self, 'current_end_date'):
            self.actualizarTabla(self.current_start_date, self.current_end_date)

    def actualizarTabla(self, start_date, end_date):
        """Actualizar tabla con productos filtrados por fecha"""
        if not self.wcapi:
            print("⚠️ No hay conexión con WooCommerce")
            return

        self.current_start_date = start_date
        self.current_end_date = end_date

        # Parámetros de filtrado
        params = {
            "after": f"{start_date}T00:00:00",
            "before": f"{end_date}T23:59:59",
            "per_page": 100
        }

        # Agregar filtro de producto padre si está seleccionado
        if self.product_filter.value and self.product_filter.value != "todos":
            params["parent"] = self.product_filter.value

        try:
            response = self.wcapi.get("products", params=params)
            if response.status_code == 200:
                products = response.json()
                
                # Actualizar tabla
                self.data_table.rows = []
                for product in products:
                    self.data_table.rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(str(product["id"]))),
                                ft.DataCell(ft.Text(product["name"])),
                                ft.DataCell(ft.Text(product["type"])),
                                ft.DataCell(ft.Text(product["price"])),
                                ft.DataCell(ft.Text(product["date_created"].split("T")[0])),
                            ]
                        )
                    )
                self.update()
                print(f"✅ Tabla actualizada con {len(products)} productos")
            else:
                print(f"⚠️ Error al obtener productos: {response.status_code}")
        except Exception as e:
            print(f"⚠️ Error: {str(e)}")