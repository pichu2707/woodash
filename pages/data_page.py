"""
Módulo de la página de datos de productos de WooDash.

Contiene `DataPage`, la vista principal de consulta de productos.
Permite filtrar el catálogo de WooCommerce por rango de fechas,
rango de precio y producto padre, mostrando los resultados en
una tabla paginada (hasta 100 productos por petición).

Los filtros de fecha y producto padre se aplican en el lado del servidor
(parámetros de la API). El filtro de precio se aplica en el cliente
sobre la lista ya recibida.
"""

import flet as ft
from datetime import datetime
from woocommerce import API


class DataPage(ft.View):
    """
    Vista de datos de productos (ruta ``/data``).

    Muestra una tabla con los productos de la tienda WooCommerce conectada,
    con controles para filtrar por:
    - Rango de fechas de creación del producto.
    - Rango de precio (filtrado en cliente).
    - Producto padre (útil para variaciones de producto).

    Requiere que `page.client_storage` contenga la clave ``"wc_credentials"``
    con las credenciales guardadas por `LoginPage`. Si no existen, redirige
    automáticamente a ``/``.
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de datos.

        Inicializa el layout con un encabezado, el panel de filtros y la
        tabla de datos. Después del `super().__init__`, reconstruye la
        conexión a la API y carga los productos padre para el dropdown.

        Args:
            page: Instancia global de `ft.Page`. Se guarda en `self.page`
                  para navegación, notificaciones y acceso al overlay.
        """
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

    def _init_wcapi(self) -> None:
        """
        Reconstruye la instancia de la API de WooCommerce.

        Lee las credenciales desde `page.client_storage` (clave ``"wc_credentials"``)
        y crea una instancia de `woocommerce.API`. Si no existen credenciales,
        asigna `None` a `self.wcapi` y redirige al usuario a ``/`` para
        que se autentique de nuevo.

        Esta reconstrucción es necesaria porque `client_storage` solo puede
        serializar tipos básicos (dict, str, int), no objetos de Python.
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

    def _build_filters(self, page: ft.Page) -> ft.Container:
        """
        Construye y devuelve el panel de filtros de la vista.

        Crea los siguientes controles como atributos de instancia para que
        `update_data` pueda leer sus valores:
        - `self.date_from` / `self.date_to`: `ft.DatePicker` para el rango de fechas.
        - `self.price_from` / `self.price_to`: `ft.TextField` para el rango de precio.
        - `self.parent_filter`: `ft.Dropdown` para filtrar por producto padre.

        Los `DatePicker` se añaden al `page.overlay` porque Flet requiere que
        los diálogos nativos (calendarios) estén en el overlay de la página
        para poder mostrarse sobre el resto del contenido.

        Todos los controles tienen `on_change=self.update_data` para que
        cualquier cambio en los filtros recargue la tabla automáticamente.

        Args:
            page: Instancia de `ft.Page`. Necesaria para acceder a `page.overlay`.

        Returns:
            `ft.Container` con el layout de filtros organizado en filas.
        """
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
            padding=ft.Padding(all=20)
        )

    def _build_table(self) -> ft.DataTable:
        """
        Construye y devuelve la tabla de datos vacía.

        Define las cinco columnas fijas (ID, Producto, Tipo, Precio, Fecha)
        y la almacena en `self.data_table` para que `update_data` pueda
        reemplazar sus filas sin reconstruir el widget.

        Returns:
            `ft.DataTable` con columnas definidas y sin filas (se pobla
            al llamar a `update_data` o `load_parent_products`).
        """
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

    def load_parent_products(self) -> None:
        """
        Carga los productos padre en el dropdown de filtro.

        Consulta el endpoint ``GET /products?parent=0`` para obtener solo
        los productos raíz (sin variaciones). Construye las opciones del
        `self.parent_filter` con el ID y nombre de cada producto.

        La opción "Todos los productos" siempre se incluye como primera
        opción con el valor ``"todos"``.

        Solo ejecuta la petición si `self.wcapi` está inicializado.
        Los errores de red se muestran en un `SnackBar`.
        """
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

    def update_data(self, e: ft.ControlEvent) -> None:
        """
        Consulta la API y actualiza la tabla con los filtros activos.

        Se invoca automáticamente cada vez que cambia cualquier control
        de filtro (fechas, precio, producto padre). Construye los parámetros
        de la petición combinando los filtros server-side (fecha, padre)
        con el filtro client-side (precio).

        Flujo:
        1. Construye `params` con ``per_page=100``.
        2. Si hay fechas seleccionadas, añade ``after`` y ``before``.
        3. Si hay un producto padre seleccionado (distinto de ``"todos"``),
           añade ``parent``.
        4. Llama a ``GET /products`` con esos parámetros.
        5. Aplica el filtro de precio sobre la lista recibida.
        6. Reconstruye las filas de `self.data_table` y llama a `self.update()`.

        Args:
            e: Evento del control que disparó el cambio. No se usa
               directamente, pero Flet lo requiere en la firma.

        Note:
            El filtro de precio se aplica en cliente porque la API de
            WooCommerce v3 no soporta filtrado por precio en el endpoint
            de productos.
        """
        if not self.wcapi:
            return

        params = {"per_page": 100}

        if self.date_from.value and self.date_to.value:
            params["after"] = self.date_from.value.strftime("%Y-%m-%d")
            params["before"] = self.date_to.value.strftime("%Y-%m-%d")

        if self.parent_filter.value and self.parent_filter.value != "todos":
            params["parent"] = self.parent_filter.value

        try:
            response = self.wcapi.get("products", params=params)
            if response.status_code == 200:
                products = response.json()

                if self.price_from.value:
                    products = [
                        p for p in products
                        if float(p.get("price", 0)) >= float(self.price_from.value)
                    ]
                if self.price_to.value:
                    products = [
                        p for p in products
                        if float(p.get("price", 0)) <= float(self.price_to.value)
                    ]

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
