"""
Módulo del componente de conexión y tabla de datos (legacy).

Contiene `InputData`, un componente de Flet que combina el formulario
de credenciales y la tabla de productos en un único control.

ADVERTENCIA: Este módulo es legacy y está marcado para revisión.
Su funcionalidad está dividida y mejorada en:
- `pages/login_page.py` → formulario de credenciales.
- `pages/data_page.py`  → tabla con filtros.

Mantener este archivo genera deuda técnica (DT9 en el ROADMAP):
duplicación de lógica con las páginas actuales. Se conserva como
referencia durante la migración.

NOTA: Usa `ft.UserControl` (deprecado) y `ft.MaterialState` en lugar
de `ft.ControlState` (deuda técnica DT1 y DT2).
"""

import flet as ft
from woocommerce import API
import datetime


class InputData(ft.UserControl):
    """
    Componente legacy de conexión y visualización de productos (deprecado).

    Encapsula en un único control tanto el formulario de credenciales
    de WooCommerce como la tabla de productos con filtro por producto padre.

    Este diseño viola el principio de responsabilidad única (SRP):
    mezcla autenticación, conexión a API y presentación de datos en el
    mismo componente. Las páginas `LoginPage` y `DataPage` son su reemplazo.

    Attributes:
        page: Instancia de `ft.Page` para mostrar notificaciones.
        wcapi: Instancia de `woocommerce.API`, inicialmente `None`.
               Se asigna al conectar correctamente en `buttonClick`.
        data_table: `ft.DataTable` para mostrar los productos.
                    Inicialmente `None`; se crea en `build`.
        current_start_date: Fecha de inicio del filtro activo (str ``YYYY-MM-DD``).
        current_end_date: Fecha de fin del filtro activo (str ``YYYY-MM-DD``).
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Inicializa el componente con la página y la conexión nula.

        Args:
            page: Instancia de `ft.Page`. Necesaria para mostrar
                  `SnackBar` desde los manejadores de eventos.
        """
        super().__init__()
        self.page = page
        self.wcapi = None
        self.data_table = None
        print("✅ InputData ha sido inicializado correctamente")

    def build(self) -> ft.Column:
        """
        Construye el árbol de controles del componente.

        Crea e inicializa como atributos de instancia:
        - `self.text_field_url`: campo para la URL de la tienda.
        - `self.text_field_consumer_key`: campo para la API Key (oculto).
        - `self.text_field_consumer_secret`: campo para el Secret (oculto).
        - `self.button`: botón "Conectar".
        - `self.product_filter`: dropdown de producto padre (oculto hasta conectar).
        - `self.data_table`: tabla de productos (oculta hasta conectar).

        El dropdown y la tabla empiezan con `visible=False` y se muestran
        solo después de una conexión exitosa en `buttonClick`.

        Returns:
            `ft.Column` con todos los controles del componente.
        """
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

        self.product_filter = ft.Dropdown(
            label="Filtrar por producto padre",
            options=[],
            visible=False,
            on_change=self.filter_products
        )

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

    def buttonClick(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Conectar".

        Valida que los tres campos estén rellenos antes de intentar la
        conexión. Si alguno está vacío, muestra un `SnackBar` de error
        y retorna sin hacer nada.

        Si los campos están completos:
        1. Instancia `woocommerce.API` con las credenciales introducidas.
        2. Realiza una petición de prueba ``GET /products`` (sin límite).
        3. Si responde 200 → guarda la instancia en `self.wcapi`, carga
           los productos padre y hace visibles el dropdown y la tabla.
        4. Si falla → muestra el error en un `SnackBar`.

        Args:
            e: Evento de click del botón. No se usa directamente.

        Note:
            A diferencia de `LoginPage.connect_woo`, este método NO persiste
            las credenciales en `client_storage`. La instancia de la API
            solo existe en memoria mientras el componente está activo.
        """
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

    def load_parent_products(self) -> None:
        """
        Carga los productos padre en el dropdown de filtro.

        Consulta ``GET /products?parent=0`` para obtener solo los productos
        raíz. Construye las opciones del dropdown con el ID y nombre de
        cada producto. La opción "Todos los productos" (valor ``"todos"``)
        se añade siempre como primera opción.

        Solo ejecuta si `self.wcapi` está inicializado. No gestiona errores
        de red (los delega a quien llama a este método).
        """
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

    def filter_products(self, e: ft.ControlEvent) -> None:
        """
        Manejador del evento `on_change` del dropdown de producto padre.

        Cuando el usuario cambia el producto padre seleccionado, recarga
        la tabla llamando a `actualizarTabla` con las fechas del último
        filtro aplicado.

        Solo actúa si `self.wcapi` está inicializado Y si ya existe un
        rango de fechas previo (`current_start_date` y `current_end_date`).
        Si no hay fechas previas, no hace nada (la tabla permanece vacía).

        Args:
            e: Evento de cambio del dropdown. No se usa directamente.
        """
        if self.wcapi and hasattr(self, 'current_start_date') and hasattr(self, 'current_end_date'):
            self.actualizarTabla(self.current_start_date, self.current_end_date)

    def actualizarTabla(self, start_date: str, end_date: str) -> None:
        """
        Consulta la API y actualiza la tabla con los filtros activos.

        Persiste las fechas recibidas en `self.current_start_date` y
        `self.current_end_date` para que `filter_products` pueda reusar
        el rango al cambiar el dropdown.

        Construye los parámetros de la petición:
        - ``after``: ``{start_date}T00:00:00`` (inicio del día).
        - ``before``: ``{end_date}T23:59:59`` (fin del día).
        - ``per_page``: 100.
        - ``parent``: ID del producto padre si está seleccionado y no es ``"todos"``.

        Reconstruye las filas de `self.data_table` con los productos recibidos
        y llama a `self.update()` para refrescar la UI.

        Args:
            start_date: Fecha de inicio en formato ``YYYY-MM-DD``.
            end_date: Fecha de fin en formato ``YYYY-MM-DD``.

        Note:
            Los errores de red se imprimen en consola pero no se muestran
            al usuario. En `DataPage` este comportamiento está mejorado
            con `SnackBar`.
        """
        if not self.wcapi:
            print("⚠️ No hay conexión con WooCommerce")
            return

        self.current_start_date = start_date
        self.current_end_date = end_date

        params = {
            "after": f"{start_date}T00:00:00",
            "before": f"{end_date}T23:59:59",
            "per_page": 100
        }

        if self.product_filter.value and self.product_filter.value != "todos":
            params["parent"] = self.product_filter.value

        try:
            response = self.wcapi.get("products", params=params)
            if response.status_code == 200:
                products = response.json()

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
