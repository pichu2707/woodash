import flet as ft
from woocommerce import API
from requests.exceptions import HTTPError
from filter_date import DatePickerField

class InputData(ft.Column):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.spacing=5
        self.alignment = ft.MainAxisAlignment.START

        self.name = "Introduce los datos de conexión de WooCommerce"
        self.value=None
        self.url = None
        self.consumer_key = None
        self.consumer_secret = None
        self.on_change = None

        self.text_label = ft.Text(
            self.name,
            color="#717171",
            size=18,
            weight=ft.FontWeight.BOLD,
        )

        self.text_field_url = ft.TextField(
            hint_text="URL de la tienda",
            read_only=False,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            bgcolor="#F11F11",
            border_color="#E0E0E0",
            border_width=0.5,
            on_click=self.on_change,
        )

        self.text_field_consumer_key = ft.TextField(
            password=True,
            can_reveal_password=True,
            hint_text="API key de la tienda",
            read_only=False,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            bgcolor="#F11F11",
            border_color="#E0E0E0",
            border_width=0.5,
            on_click=self.on_change,
        )

        self.text_field_consumer_secret = ft.TextField(
            password=True,
            can_reveal_password=True,
            hint_text="Secret key de la tienda",
            read_only=False,
            border_radius=ft.border_radius.all(15),
            content_padding=ft.padding.symmetric(horizontal=20, vertical=15),
            bgcolor="#F11F11",
            border_color="#E0E0E0",
            border_width=0.5,
            on_click=self.on_change,
        )

        self.button = ft.ElevatedButton(
            "Conectar",
            on_click=self.buttonClick,
            bgcolor="#F11F11",
        )


        self.controls = [
            self.text_label,
            self.text_field_url,
            self.text_field_consumer_key,
            self.text_field_consumer_secret,
            self.button,
        ]

    def configWcapi(self):
        if not self.url or not self.consumer_key or not self.consumer_secret:
            print("Error: Debes introducir los datos de conexión")
            return None
        try:
            wcapi = API(
                url=self.url,
                consumer_key=self.consumer_key,
                consumer_secret=self.consumer_secret,
                version="wc/v3",
                timeout=10 #Tiempo de espera para evitar bloqueos
            )
            return wcapi
        except Exception as e:
            print(f"Error: configurando la API de Woocommerce: {str(e)}")
            return None
    
    def filter_data_by_date(self ):#date
        wcapi = self.configWcapi()
        if wcapi is None:
            print("Error: No se ha podido configurar la API de WooCommerce")
            return 
        #Configurar la API de Woocommerce
        pedidos = self.obtener_ventas(wcapi)#date
        #Actualizar la UI con los pedidos filtrados
        self.actualizarTabla(pedidos)

    def obtener_ventas(self, wcapi ):#date
        if wcapi is None:
            print("Error: No se ha podido configurar la API de WooCommerce")
            return []
        try:
            pedidos = wcapi.get("orders", params={
                "status": "completed",
                "date":"1-1-2025" #date
            }).json()
            if isinstance(pedidos, dict) and pedidos.get("code") == "woocommerce_rest_cannot_view":
                print(f"Error: {pedidos['message']} (Código: {pedidos['data']['status']})")
            return pedidos
        except HTTPError as e:
            print(f"Error al obtener pedidos {e}")
            return []
        except AttributeError as e:
            print(f"Error inesperado: {e}")
            return []
    
    # def create_table(self):
    #     self.tabla = ft.DataTable(
    #         columns=[
    #             ft.DataColumn(ft.Text("ID Pedido")),
    #             ft.DataColumn(ft.Text("date_created")),
    #             ft.DataColumn(ft.Text("total")),
    #             ft.DataColumn(ft.Text("Productos")),
    #         ],
    #         rows=[]
    #     )
    #     return self.tabla

    def create_table(self):
        self.tabla = ft.DataTable(
            columns=[
                ft.DataColumn(label="ID Pedido"),
                ft.DataColumn(label="Fecha Creación"),
                ft.DataColumn(label="Total"),
                ft.DataColumn(label="Productos"),
            ],
            rows=[]
        )
        return self.tabla

    # def actualizarTabla(self):
    #     if self.url and self.consumer_key and self.consumer_secret:
    #         wcapi = self.configWcapi()
    #         if wcapi:
    #             tabla = self.create_table()
    #             ventas = self.obtener_ventas(wcapi, self.filter_data_by_date)
    #             tabla.rows.clear()
    #             for venta in ventas:
    #                 for item in venta.get('line_items', []):
    #                     print(f"item: {item}")
    #                     tabla.rows.append(
    #                         ft.DataRow([
    #                             ft.DataCell(ft.Text(str(venta['id']))),
    #                             ft.DataCell(ft.Text(venta['date_created'])),
    #                             ft.DataCell(ft.Text(f"{venta['total']} €")),
    #                             ft.DataCell(ft.Text(f"{item['name']}"))
    #                         ])
    #                     )
    #             self.page.update()
    #     return tabla

    def actualizarTabla(self):
        if not (self.url and self.consumer_key and self.consumer_secret):
            print("Error: Datos de conexión incompletos.")
            return
        wcapi = self.configWcapi()
        if not wcapi:
            print("Error: No se pudo configurar la API de WooCommerce.")
            return
        ventas = self.obtener_ventas(wcapi)
        if not ventas:
            print("Error: No se pudieron obtener datos o datos vacíos.")
            return
        tabla = self.create_table()
        for venta in ventas:
            productos = ", ".join([item['name'] for item in venta.get('line_items', [])])
            tabla.rows.append(
                ft.DataRow([
                    ft.DataCell(ft.Text(str(venta['id']))),
                    ft.DataCell(ft.Text(venta['date_created'])),
                    ft.DataCell(ft.Text(f"{venta['total']} €")),
                    ft.DataCell(ft.Text(productos))
                ])
            )
        self.page.add(tabla)
        self.page.update()


    def buttonClick(self, e):
        self.url = self.text_field_url.value
        self.consumer_key = self.text_field_consumer_key.value
        self.consumer_secret = self.text_field_consumer_secret.value
        if not self.url or not self.consumer_key or not self.consumer_secret:
            print("Error: Debes introducir los datos de conexión")
            return
        self.actualizarTabla()


def main(page: ft.Page):
    page.title="Datos de conexión"
    app = InputData(page)

    page.add(app)


ft.app(target=main)
