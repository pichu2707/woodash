import flet as ft
from woocommerce import API

class LoginPage(ft.View):
    def __init__(self, page: ft.Page):
        super().__init__(
            route="/",
            padding=20,
            controls=[
                ft.Text("Conexión WooCommerce", size=30, weight=ft.FontWeight.BOLD),
                self._build_form(page)
            ]
        )
        self.page = page

    def _build_form(self, page):
        self.url_field = ft.TextField(
            label="URL de la tienda",
            border_radius=ft.border_radius.all(15),
            width=400
        )
        
        self.key_field = ft.TextField(
            label="API Key",
            password=True,
            can_reveal_password=True,
            border_radius=ft.border_radius.all(15),
            width=400
        )
        
        self.secret_field = ft.TextField(
            label="API Secret",
            password=True,
            can_reveal_password=True,
            border_radius=ft.border_radius.all(15),
            width=400
        )
        
        return ft.Container(
            content=ft.Column(
                controls=[
                    self.url_field,
                    self.key_field,
                    self.secret_field,
                    ft.ElevatedButton(
                        "Conectar",
                        on_click=self.connect_woo,
                        style=ft.ButtonStyle(
                            color={ft.ControlState.DEFAULT: "white"},
                            bgcolor={ft.ControlState.DEFAULT: "blue"}
                        )
                    )
                ],
                spacing=20
            ),
            padding=ft.padding.only(top=20)
        )

    def connect_woo(self, e):
        try:
            wcapi = API(
                url=self.url_field.value,
                consumer_key=self.key_field.value,
                consumer_secret=self.secret_field.value,
                version="wc/v3"
            )
            
            # Test connection
            response = wcapi.get("products", params={"per_page": 1})
            if response.status_code == 200:
                # Store credentials instead of API object
                self.page.client_storage.set("wc_credentials", {
                    "url": self.url_field.value,
                    "consumer_key": self.key_field.value,
                    "consumer_secret": self.secret_field.value
                })
                snack = ft.SnackBar(content=ft.Text("¡Conexión exitosa!"))
                self.page.show_snack_bar = snack
                snack.open = True
                self.page.go("/data")
            else:
                raise Exception(f"Error de conexión: {response.status_code}")
                
        except Exception as e:
            snack = ft.SnackBar(content=ft.Text(f"Error: {str(e)}"))
            self.page.show_snack_bar = snack
            snack.open = True