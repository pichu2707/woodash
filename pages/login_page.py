"""
Módulo de la página de autenticación de WooDash.

Contiene ``LoginPage``, la primera vista que ve el usuario al abrir la app.
Ofrece dos modos de conexión:

1. **Conexión rápida por link** — el usuario pega un link con formato
   ``woodash://connect?url=...&key=...&secret=...`` generado por WordPress
   o enviado por correo. La app parsea el link, rellena los campos y conecta.

2. **Formulario manual** — el usuario introduce URL, Consumer Key y
   Consumer Secret a mano.

Ambos modos delegan la validación a ``WooCommerceService.connect`` y
registran la sesión en ``AppState`` al tener éxito.

La lógica de red vive en ``services/woocommerce_service.py``.
El parseo de links vive en ``services/link_parser.py``.
Esta página solo gestiona la UI.
"""

import flet as ft

from i18n.es import (
    LOGIN_TITLE,
    LOGIN_FIELD_URL, LOGIN_FIELD_KEY, LOGIN_FIELD_SECRET,
    LOGIN_BUTTON, LOGIN_SUCCESS,
    LOGIN_ERROR_EMPTY, LOGIN_ERROR_CONNECTION,
    LOGIN_LINK_SECTION_TITLE, LOGIN_LINK_SECTION_SUBTITLE,
    LOGIN_LINK_FIELD_HINT, LOGIN_LINK_BUTTON,
    LOGIN_LINK_ERROR_EMPTY, LOGIN_LINK_ERROR_FORMAT,
    LOGIN_DIVIDER_MANUAL,
    LOGIN_SHARE_TITLE, LOGIN_SHARE_SUBTITLE,
    LOGIN_SHARE_COPY_BUTTON, LOGIN_SHARE_COPIED,
)
from services.app_state import AppState
from services.link_parser import parse_connection_link, build_connection_link, LinkParseError
from services.woocommerce_service import WooCommerceService, WooCredentials, WooConnectionError
from services.ui_helpers import notify_error, notify_success


class LoginPage(ft.View):
    """
    Vista de autenticación con WooCommerce (ruta ``/``).

    Layout (de arriba a abajo):
    - Título de la app.
    - Sección de conexión rápida: campo para pegar el link + botón.
    - Divisor visual con texto "o introduce los datos manualmente".
    - Formulario manual: URL, API Key, API Secret + botón.
    - Sección de compartir link (solo visible si hay sesión activa).
    """

    def __init__(self, page: ft.Page) -> None:
        """
        Construye la vista de login.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        super().__init__(
            route="/",
            padding=20,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text(LOGIN_TITLE, size=30, weight=ft.FontWeight.BOLD),
                self._build_quick_connect(),
                self._build_divider(),
                self._build_manual_form(),
            ],
        )
        self.page = page

        # Si ya hay sesión, mostrar sección de compartir link
        state = AppState.from_page(page)
        if state.is_authenticated:
            self.controls.append(self._build_share_section(state))

    # ------------------------------------------------------------------
    # Sección 1 — Conexión rápida por link
    # ------------------------------------------------------------------

    def _build_quick_connect(self) -> ft.Container:
        """
        Construye la sección de conexión rápida por link.

        Presenta un campo de texto donde el usuario pega el link
        ``woodash://connect?...`` y un botón que dispara ``_connect_from_link``.

        Returns:
            ``ft.Container`` con la sección completa.
        """
        self._link_field = ft.TextField(
            hint_text=LOGIN_LINK_FIELD_HINT,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
            multiline=True,
            min_lines=2,
            max_lines=4,
        )
        self._link_btn = ft.ElevatedButton(
            LOGIN_LINK_BUTTON,
            icon=ft.Icons.LINK,
            on_click=self._connect_from_link,
            style=ft.ButtonStyle(
                color={ft.ControlState.DEFAULT: "white"},
                bgcolor={ft.ControlState.DEFAULT: ft.Colors.INDIGO_600},
            ),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        LOGIN_LINK_SECTION_TITLE,
                        size=18,
                        weight=ft.FontWeight.W_600,
                    ),
                    ft.Text(
                        LOGIN_LINK_SECTION_SUBTITLE,
                        size=13,
                        color=ft.Colors.GREY_600,
                    ),
                    self._link_field,
                    self._link_btn,
                ],
                spacing=12,
            ),
            padding=ft.Padding(top=20, left=0, right=0, bottom=0),
        )

    def _connect_from_link(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Conectar con link".

        Flujo:
        1. Valida que el campo no esté vacío.
        2. Parsea el link con ``parse_connection_link``.
        3. Si el formato es correcto, rellena el formulario manual
           y llama a ``_do_connect`` con las credenciales extraídas.
        4. Si el formato es incorrecto, muestra el error con ``notify_error``.

        Args:
            e: Evento de click. No se usa directamente.
        """
        raw = (self._link_field.value or "").strip()
        if not raw:
            notify_error(self.page, LOGIN_LINK_ERROR_EMPTY)
            return

        try:
            result = parse_connection_link(raw)
        except LinkParseError as exc:
            notify_error(self.page, f"{LOGIN_LINK_ERROR_FORMAT}\n{exc}")
            return

        # Rellenar el formulario manual para que el usuario vea qué se usó
        creds = result.credentials
        self.url_field.value = creds.url
        self.key_field.value = creds.consumer_key
        self.secret_field.value = creds.consumer_secret
        self.update()

        self._do_connect(creds)

    # ------------------------------------------------------------------
    # Divisor visual
    # ------------------------------------------------------------------

    def _build_divider(self) -> ft.Row:
        """
        Construye el divisor visual entre los dos modos de conexión.

        Returns:
            ``ft.Row`` con una línea a cada lado y el texto central.
        """
        return ft.Row(
            controls=[
                ft.Divider(expand=True, thickness=1),
                ft.Text(
                    LOGIN_DIVIDER_MANUAL,
                    size=12,
                    color=ft.Colors.GREY_500,
                    no_wrap=True,
                ),
                ft.Divider(expand=True, thickness=1),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    # ------------------------------------------------------------------
    # Sección 2 — Formulario manual
    # ------------------------------------------------------------------

    def _build_manual_form(self) -> ft.Container:
        """
        Construye el formulario manual de credenciales.

        Crea los tres ``TextField`` como atributos de instancia para que
        ``_connect_from_link`` pueda rellenarlos al parsear un link y
        ``connect_woo`` pueda leerlos al pulsar el botón manual.

        Returns:
            ``ft.Container`` con los tres campos y el botón de conexión.
        """
        self.url_field = ft.TextField(
            label=LOGIN_FIELD_URL,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
        )
        self.key_field = ft.TextField(
            label=LOGIN_FIELD_KEY,
            password=True,
            can_reveal_password=True,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
        )
        self.secret_field = ft.TextField(
            label=LOGIN_FIELD_SECRET,
            password=True,
            can_reveal_password=True,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
        )
        self._connect_btn = ft.ElevatedButton(
            LOGIN_BUTTON,
            icon=ft.Icons.WIFI,
            on_click=self.connect_woo,
            style=ft.ButtonStyle(
                color={ft.ControlState.DEFAULT: "white"},
                bgcolor={ft.ControlState.DEFAULT: ft.Colors.BLUE_700},
            ),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    self.url_field,
                    self.key_field,
                    self.secret_field,
                    self._connect_btn,
                ],
                spacing=16,
            ),
            padding=ft.Padding(top=8, left=0, right=0, bottom=0),
        )

    def connect_woo(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Conectar" del formulario manual.

        Valida que los tres campos no estén vacíos, construye las
        credenciales y llama a ``_do_connect``.

        Args:
            e: Evento de click. No se usa directamente.
        """
        url    = (self.url_field.value or "").strip()
        key    = (self.key_field.value or "").strip()
        secret = (self.secret_field.value or "").strip()

        if not url or not key or not secret:
            notify_error(self.page, LOGIN_ERROR_EMPTY)
            return

        self._do_connect(WooCredentials(url=url, consumer_key=key, consumer_secret=secret))

    # ------------------------------------------------------------------
    # Sección 3 — Compartir link (visible solo con sesión activa)
    # ------------------------------------------------------------------

    def _build_share_section(self, state: AppState) -> ft.Container:
        """
        Construye la sección para copiar el link de conexión propio.

        Solo se muestra cuando ya hay sesión activa. Permite compartir
        el link ``woodash://connect?...`` con otro dispositivo sin tener
        que volver a escribir las credenciales.

        Args:
            state: Estado de sesión activo con credenciales disponibles.

        Returns:
            ``ft.Container`` con el link generado y el botón de copiar.
        """
        link = build_connection_link(state.credentials)

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Divider(thickness=1),
                    ft.Text(
                        LOGIN_SHARE_TITLE,
                        size=18,
                        weight=ft.FontWeight.W_600,
                    ),
                    ft.Text(
                        LOGIN_SHARE_SUBTITLE,
                        size=13,
                        color=ft.Colors.GREY_600,
                    ),
                    ft.TextField(
                        value=link,
                        read_only=True,
                        border_radius=ft.BorderRadius.all(15),
                        expand=True,
                        multiline=True,
                        min_lines=2,
                        max_lines=3,
                    ),
                    ft.ElevatedButton(
                        LOGIN_SHARE_COPY_BUTTON,
                        icon=ft.Icons.COPY,
                        on_click=lambda _: self._copy_link(link),
                        style=ft.ButtonStyle(
                            color={ft.ControlState.DEFAULT: "white"},
                            bgcolor={ft.ControlState.DEFAULT: ft.Colors.TEAL_600},
                        ),
                    ),
                ],
                spacing=12,
            ),
            padding=ft.Padding(top=20, left=0, right=0, bottom=20),
        )

    def _copy_link(self, link: str) -> None:
        """
        Copia el link de conexión al portapapeles del dispositivo.

        Args:
            link: Link ``woodash://connect?...`` a copiar.
        """
        self.page.set_clipboard(link)
        notify_success(self.page, LOGIN_SHARE_COPIED)

    # ------------------------------------------------------------------
    # Lógica de conexión común
    # ------------------------------------------------------------------

    def _do_connect(self, credentials: WooCredentials) -> None:
        """
        Punto único de conexión — usado por ambos modos (link y manual).

        Llama a ``WooCommerceService.connect``, registra la sesión en
        ``AppState`` y navega a ``/data`` si tiene éxito.
        Muestra el error con ``notify_error`` si falla.

        Args:
            credentials: Credenciales ya validadas en formato y listas
                         para intentar la conexión de red.
        """
        try:
            service = WooCommerceService.connect(credentials)
            state = AppState.from_page(self.page)
            state.authenticate(service, self.page)
            notify_success(self.page, LOGIN_SUCCESS)
            self.page.go("/data")

        except WooConnectionError as exc:
            notify_error(self.page, f"{LOGIN_ERROR_CONNECTION}\n{exc}")
        except Exception as exc:
            notify_error(self.page, str(exc))
