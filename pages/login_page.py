"""
Módulo de la página de autenticación de WooDash.

Contiene `LoginPage`, la primera vista que ve el usuario al abrir la app.
Su única responsabilidad es recoger las credenciales de la API de WooCommerce,
validar la conexión contra el endpoint real y, si tiene éxito, persisitir
las credenciales en `client_storage` para que el resto de páginas puedan
usarlas sin pedir los datos de nuevo.
"""

import flet as ft
from woocommerce import API


class LoginPage(ft.View):
    """
    Vista de autenticación con WooCommerce (ruta ``/``).

    Presenta un formulario con tres campos:
    - URL de la tienda WooCommerce.
    - Consumer Key (API Key).
    - Consumer Secret (API Secret).

    Al pulsar "Conectar", realiza una petición de prueba a la API.
    Si la respuesta es 200, almacena las credenciales en `page.client_storage`
    bajo la clave ``"wc_credentials"`` y navega a ``/data``.
    Si falla, muestra el error en un `SnackBar` sin salir de la vista.
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de login.

        Llama a `super().__init__()` con la ruta ``/`` y los controles
        iniciales (título + formulario). El formulario se construye en
        `_build_form` para mantener el `__init__` limpio.

        Args:
            page: Instancia global de `ft.Page`. Se guarda en `self.page`
                  para poder navegar y mostrar notificaciones desde los
                  manejadores de eventos.
        """
        super().__init__(
            route="/",
            padding=20,
            controls=[
                ft.Text("Conexión WooCommerce", size=30, weight=ft.FontWeight.BOLD),
                self._build_form(page)
            ]
        )
        self.page = page

    def _build_form(self, page: ft.Page) -> ft.Container:
        """
        Construye y devuelve el contenedor del formulario de credenciales.

        Crea e inicializa los tres `TextField` como atributos de instancia
        (`self.url_field`, `self.key_field`, `self.secret_field`) para que
        `connect_woo` pueda leer sus valores. También crea el botón
        "Conectar" vinculado a `self.connect_woo`.

        Args:
            page: Instancia de `ft.Page`. Recibida como parámetro porque
                  este método se llama desde `__init__` antes de que
                  `self.page` esté asignado.

        Returns:
            `ft.Container` que envuelve un `ft.Column` con los tres campos
            y el botón de conexión.
        """
        self.url_field = ft.TextField(
            label="URL de la tienda",
            border_radius=ft.BorderRadius.all(15),
            width=400
        )
        
        self.key_field = ft.TextField(
            label="API Key",
            password=True,
            can_reveal_password=True,
            border_radius=ft.BorderRadius.all(15),
            width=400
        )
        
        self.secret_field = ft.TextField(
            label="API Secret",
            password=True,
            can_reveal_password=True,
            border_radius=ft.BorderRadius.all(15),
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
            padding=ft.Padding(top=20, left=0, right=0, bottom=0)
        )

    def connect_woo(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Conectar".

        Ejecuta el flujo de autenticación contra WooCommerce:
        1. Instancia la API con las credenciales del formulario.
        2. Realiza una petición de prueba ``GET /products?per_page=1``.
        3. Si responde 200 → guarda credenciales en `client_storage` y navega a ``/data``.
        4. Si el código HTTP no es 200 o se lanza una excepción → muestra
           el error en un `SnackBar` y permanece en la vista.

        Las credenciales se persisten como diccionario en `client_storage`
        con la clave ``"wc_credentials"`` para que `DataPage` y `AnalyticsPage`
        puedan reconstruir la conexión sin pedir los datos de nuevo.

        Args:
            e: Evento de click del botón. No se usa directamente,
               pero Flet lo requiere en la firma del manejador.
        """
        try:
            wcapi = API(
                url=self.url_field.value,
                consumer_key=self.key_field.value,
                consumer_secret=self.secret_field.value,
                version="wc/v3"
            )

            response = wcapi.get("products", params={"per_page": 1})
            if response.status_code == 200:
                self.page.shared_preferences.set("wc_credentials", {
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
