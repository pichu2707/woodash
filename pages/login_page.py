"""
Módulo de la página de autenticación de WooDash.

Contiene ``LoginPage``, la primera vista que ve el usuario al abrir la app.
Ofrece dos modos de conexión:

1. **Conexión rápida por link** — el usuario pega un link con formato
   ``woodash://connect?url=...&key=...&secret=...`` generado por WordPress
   o enviado por correo. La app parsea el link, rellena los campos y conecta.

2. **Formulario manual** — el usuario introduce URL, Consumer Key y
   Consumer Secret a mano.

Mejoras 3.1:
- Validación de formato de URL antes de llamar a la API.
- ``ProgressRing`` visible durante la conexión, botón deshabilitado.
- La URL se persiste en ``shared_preferences`` para no tener que reescribirla.
"""

import asyncio

import flet as ft

from i18n.es import (
    LOGIN_BUTTON,
    LOGIN_CONNECTING,
    LOGIN_DIVIDER_MANUAL,
    LOGIN_ERROR_CONNECTION,
    LOGIN_ERROR_EMPTY,
    LOGIN_FIELD_KEY,
    LOGIN_FIELD_SECRET,
    LOGIN_FIELD_URL,
    LOGIN_LINK_BUTTON,
    LOGIN_LINK_ERROR_EMPTY,
    LOGIN_LINK_ERROR_FORMAT,
    LOGIN_LINK_FIELD_HINT,
    LOGIN_LINK_SECTION_SUBTITLE,
    LOGIN_LINK_SECTION_TITLE,
    LOGIN_SHARE_COPIED,
    LOGIN_SHARE_COPY_BUTTON,
    LOGIN_SHARE_SUBTITLE,
    LOGIN_SHARE_TITLE,
    LOGIN_SUCCESS,
    LOGIN_TITLE,
    LOGIN_URL_INVALID,
)
from services.app_state import AppState
from services.link_parser import LinkParseError, build_connection_link, parse_connection_link
from services.ui_helpers import notify_error, notify_success
from services.woocommerce_service import WooCommerceService, WooConnectionError, WooCredentials

_PREFS_KEY_URL = "last_wc_url"


class LoginPage(ft.View):
    """
    Vista de autenticación con WooCommerce (ruta ``/``).

    Layout (de arriba a abajo):
    - Título de la app.
    - Sección de conexión rápida: campo para pegar el link + botón.
    - Divisor visual.
    - Formulario manual: URL (pre-rellena la última usada), API Key, Secret + botón.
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
                ft.Container(
                    content=ft.Text("WooDash", size=32, weight=ft.FontWeight.BOLD),
                    alignment="center",
                    padding=ft.Padding(left=0, right=0, top=8, bottom=4),
                ),
                ft.Text(LOGIN_TITLE, size=24, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                self._build_quick_connect(),
                self._build_divider(),
                self._build_manual_form(page),
            ],
        )
        self._pg = page

        # Pre-rellenar la URL desde las credenciales de la sesión restaurada
        state = AppState.from_page(page)
        if state.is_authenticated and state.credentials:
            self.url_field.value = state.credentials.url
            self.controls.append(self._build_share_section(state))

    def build_content(self, page: ft.Page) -> ft.Container:
        """
        Devuelve un ``ft.Container`` fresh con todos los controles del login.

        Usado por ``main.py`` para renderizar tanto en Android APK como en
        web/desktop con un único sistema de routing.

        Args:
            page: Instancia global de ``ft.Page``.

        Returns:
            ``ft.Container`` con scroll y todos los controles construidos fresh.
        """
        # Construir instancia fresh para obtener controles sin parent
        fresh = LoginPage(page)
        return ft.Container(
            content=ft.Column(
                controls=fresh.controls,
                scroll=ft.ScrollMode.AUTO,
                spacing=12,
                expand=True,
            ),
            padding=20,
            expand=True,
        )

    # ------------------------------------------------------------------
    # Sección 1 — Conexión rápida por link
    # ------------------------------------------------------------------

    def _build_quick_connect(self) -> ft.Container:
        """
        Construye la sección de conexión rápida por link.

        Returns:
            ``ft.Container`` con campo de texto y botón de conexión rápida.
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
                    ft.Text(LOGIN_LINK_SECTION_TITLE, size=18, weight=ft.FontWeight.W_600),
                    ft.Text(LOGIN_LINK_SECTION_SUBTITLE, size=13, color=ft.Colors.GREY_600),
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

        Parsea el link, rellena el formulario manual y llama a ``_do_connect``.

        Args:
            e: Evento de click.
        """
        raw = (self._link_field.value or "").strip()
        if not raw:
            notify_error(self._pg, LOGIN_LINK_ERROR_EMPTY)
            return
        try:
            result = parse_connection_link(raw)
        except LinkParseError as exc:
            notify_error(self._pg, f"{LOGIN_LINK_ERROR_FORMAT}\n{exc}")
            return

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
        Divisor visual entre los dos modos de conexión.

        Returns:
            ``ft.Row`` con líneas y texto central.
        """
        return ft.Row(
            controls=[
                ft.Divider(expand=True, thickness=1),
                ft.Text(LOGIN_DIVIDER_MANUAL, size=12, color=ft.Colors.GREY_500, no_wrap=True),
                ft.Divider(expand=True, thickness=1),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    # ------------------------------------------------------------------
    # Sección 2 — Formulario manual
    # ------------------------------------------------------------------

    def _build_manual_form(self, page: ft.Page) -> ft.Container:
        """
        Construye el formulario manual de credenciales.

        Incluye un ``ProgressRing`` que aparece durante la conexión
        y desaparece al terminar (éxito o error).

        Args:
            page: Necesaria para leer la URL persistida.

        Returns:
            ``ft.Container`` con los tres campos, indicador de carga y botón.
        """
        self.url_field = ft.TextField(
            label=LOGIN_FIELD_URL,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
            keyboard_type=ft.KeyboardType.URL,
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
        self._progress = ft.ProgressRing(visible=False, width=24, height=24, stroke_width=3)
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
                    ft.Row(
                        controls=[self._connect_btn, self._progress],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=16,
            ),
            padding=ft.Padding(top=8, left=0, right=0, bottom=0),
        )

    def connect_woo(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Conectar" del formulario manual.

        Valida el formato de la URL, deshabilita el botón, muestra el
        ProgressRing y llama a ``_do_connect``.

        Args:
            e: Evento de click.
        """
        url = (self.url_field.value or "").strip()
        key = (self.key_field.value or "").strip()
        secret = (self.secret_field.value or "").strip()

        if not url or not key or not secret:
            notify_error(self._pg, LOGIN_ERROR_EMPTY)
            return

        if not url.startswith(("http://", "https://")):
            notify_error(self._pg, LOGIN_URL_INVALID)
            return

        self._do_connect(WooCredentials(url=url, consumer_key=key, consumer_secret=secret))

    # ------------------------------------------------------------------
    # Sección 3 — Compartir link
    # ------------------------------------------------------------------

    def _build_share_section(self, state: AppState) -> ft.Container:
        """
        Construye la sección para copiar el link de conexión propio.

        Solo visible con sesión activa.

        Args:
            state: Estado de sesión activo con credenciales disponibles.

        Returns:
            ``ft.Container`` con el link y botón de copiar.
        """
        link = build_connection_link(state.credentials)
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Divider(thickness=1),
                    ft.Text(LOGIN_SHARE_TITLE, size=18, weight=ft.FontWeight.W_600),
                    ft.Text(LOGIN_SHARE_SUBTITLE, size=13, color=ft.Colors.GREY_600),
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
        Copia el link al portapapeles.

        Args:
            link: Link ``woodash://connect?...`` a copiar.
        """
        self._pg.set_clipboard(link)
        notify_success(self._pg, LOGIN_SHARE_COPIED)

    # ------------------------------------------------------------------
    # Lógica de conexión común
    # ------------------------------------------------------------------

    def _set_loading(self, loading: bool) -> None:
        """
        Activa o desactiva el estado de carga en el formulario.

        Muestra el ProgressRing y deshabilita el botón mientras se conecta,
        para que el usuario sepa que la app está trabajando.

        Args:
            loading: ``True`` para activar la carga, ``False`` para desactivarla.
        """
        self._progress.visible = loading
        self._connect_btn.disabled = loading
        self._connect_btn.text = LOGIN_CONNECTING if loading else LOGIN_BUTTON
        self.update()

    def _do_connect(self, credentials: WooCredentials) -> None:
        """
        Punto único de conexión — lanza la coroutine async en el event loop.

        Delega el trabajo real a ``_do_connect_async`` vía ``asyncio.create_task``
        para poder usar ``await`` en las llamadas async de Flet 0.85
        sin bloquear el hilo de UI.

        Args:
            credentials: Credenciales listas para intentar la conexión.
        """
        self._set_loading(True)
        asyncio.create_task(self._do_connect_async(credentials))  # noqa: RUF006

    async def _do_connect_async(self, credentials: WooCredentials) -> None:
        """
        Lógica async de conexión: valida, autentica y navega.

        Args:
            credentials: Credenciales a validar contra la API de WooCommerce.
        """
        try:
            service = WooCommerceService.connect(credentials)
            state = AppState.from_page(self._pg)
            await state.authenticate(service, self._pg)

            # Persistir la URL para pre-rellenarla en la próxima sesión
            await self._pg.shared_preferences.set(_PREFS_KEY_URL, credentials.url)

            notify_success(self._pg, LOGIN_SUCCESS)
            await self._pg.push_route("/dashboard")

        except WooConnectionError as exc:
            notify_error(self._pg, f"{LOGIN_ERROR_CONNECTION}\n{exc}")
        except Exception as exc:
            notify_error(self._pg, str(exc))
        finally:
            self._set_loading(False)


def _build_android_login(page: ft.Page) -> None:
    """
    Construye la UI de login para Android usando Container+Column fresh.
    Los controles se construyen desde cero para evitar el problema de parent.
    """
    url_field = ft.TextField(label=LOGIN_FIELD_URL, hint_text="https://mi-tienda.com", expand=True)
    key_field = ft.TextField(label=LOGIN_FIELD_KEY, expand=True)
    secret_field = ft.TextField(label=LOGIN_FIELD_SECRET, expand=True, password=True, can_reveal_password=True)
    link_field = ft.TextField(
        hint_text=LOGIN_LINK_FIELD_HINT,
        expand=True,
        multiline=True,
        min_lines=2,
        max_lines=4,
    )
    status_text = ft.Text("", color=ft.Colors.RED_600)
    progress = ft.ProgressRing(visible=False, width=24, height=24)
    connect_btn = ft.ElevatedButton(LOGIN_BUTTON, icon=ft.Icons.LOGIN)
    link_btn = ft.ElevatedButton(
        LOGIN_LINK_BUTTON,
        icon=ft.Icons.LINK,
        style=ft.ButtonStyle(
            color={ft.ControlState.DEFAULT: "white"},
            bgcolor={ft.ControlState.DEFAULT: ft.Colors.INDIGO_600},
        ),
    )

    async def do_connect(e):
        url = url_field.value.strip()
        key = key_field.value.strip()
        secret = secret_field.value.strip()
        if not url or not key or not secret:
            status_text.value = LOGIN_ERROR_EMPTY
            status_text.color = ft.Colors.RED_600
            page.update()
            return
        connect_btn.disabled = True
        progress.visible = True
        status_text.value = LOGIN_CONNECTING
        status_text.color = ft.Colors.BLUE_600
        page.update()
        try:
            creds = WooCredentials(url=url, consumer_key=key, consumer_secret=secret)
            svc = WooCommerceService(creds)
            svc.get_orders(per_page=1)
            state = AppState.from_page(page)
            await state.authenticate(svc, page)
            navigate = page.data.get("navigate") if page.data else None
            if navigate:
                await navigate("/dashboard")
        except Exception as ex:
            status_text.value = f"{LOGIN_ERROR_CONNECTION}: {ex}"
            status_text.color = ft.Colors.RED_600
            connect_btn.disabled = False
            progress.visible = False
            page.update()

    async def do_connect_link(e):
        raw = link_field.value.strip()
        if not raw:
            status_text.value = LOGIN_LINK_ERROR_EMPTY
            status_text.color = ft.Colors.RED_600
            page.update()
            return
        try:
            result = parse_connection_link(raw)
            creds = result.credentials
            url_field.value = creds.url
            key_field.value = creds.consumer_key
            secret_field.value = creds.consumer_secret
            page.update()
            await do_connect(e)
        except LinkParseError:
            status_text.value = LOGIN_LINK_ERROR_FORMAT
            status_text.color = ft.Colors.RED_600
            page.update()

    connect_btn.on_click = do_connect
    link_btn.on_click = do_connect_link

    state = AppState.from_page(page)
    if state.is_authenticated and state.credentials:
        url_field.value = state.credentials.url

    navigate = page.data.get("navigate") if page.data else None

    async def do_demo(e):
        AppState.activate_demo(page)
        if navigate:
            await navigate("/dashboard")

    demo_btn = ft.TextButton(
        "Explorar en modo demo →",
        icon=ft.Icons.PLAY_CIRCLE_OUTLINE,
        on_click=do_demo,
        style=ft.ButtonStyle(color=ft.Colors.INDIGO_400),
    )

    page.add(ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("WooDash", size=32, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Text(LOGIN_TITLE, size=18, text_align=ft.TextAlign.CENTER),
                demo_btn,
                ft.Divider(),
                ft.Text(LOGIN_LINK_SECTION_TITLE, size=16, weight=ft.FontWeight.W_600),
                ft.Text(LOGIN_LINK_SECTION_SUBTITLE, size=13, color=ft.Colors.GREY_600),
                link_field,
                link_btn,
                ft.Divider(),
                ft.Text(LOGIN_DIVIDER_MANUAL, size=14, color=ft.Colors.GREY_600, text_align=ft.TextAlign.CENTER),
                url_field,
                key_field,
                secret_field,
                progress,
                status_text,
                connect_btn,
            ],
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
        ),
        padding=20,
        expand=True,
    ))
