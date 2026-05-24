"""
Módulo de la página de autenticación de WooDash.

Contiene ``LoginPage``, la primera vista que ve el usuario al abrir la app.
Ofrece dos modos de conexión:

1. **Conexión rápida por QR** — el usuario introduce la URL de la tienda,
   escanea el QR de WooCommerce con la cámara nativa del móvil, lo copia
   al portapapeles y lo pega en el campo. La app extrae ``ck_`` y ``cs_``
   del formato ``ck_...|cs_...`` y conecta automáticamente.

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
    LOGIN_QR_BUTTON,
    LOGIN_QR_ERROR_EMPTY,
    LOGIN_QR_ERROR_FORMAT,
    LOGIN_QR_FIELD_HINT,
    LOGIN_QR_FIELD_LABEL,
    LOGIN_QR_SECTION_SUBTITLE,
    LOGIN_QR_SECTION_TITLE,
    LOGIN_SUCCESS,
    LOGIN_SUBTITLE,
    LOGIN_TITLE,
    LOGIN_TOOLTIP_CONNECT_MANUAL,
    LOGIN_TOOLTIP_CONNECT_QR,
    LOGIN_URL_INVALID,
    SETUP_BUTTON_GO_LOGIN,
)
from services.app_state import AppState
from services.link_parser import LinkParseError, parse_qr_text
from services.ui_helpers import friendly_error, notify_error, notify_success
from services.woocommerce_service import WooCommerceService, WooConnectionError, WooCredentials

_PREFS_KEY_URL = "last_wc_url"


class LoginPage:
    """
    Página de autenticación con WooCommerce (ruta ``/``).

    No hereda de ``ft.View`` — construye controles frescos directamente
    sobre ``page`` mediante ``render(page)``. Esto evita el problema de
    controles con ``parent`` ya asignado que impedía el rendering en
    Flet 0.85.1.

    Layout (de arriba a abajo):
    - Título de la app.
    - Sección QR: campo URL + campo para pegar el QR + botón conectar.
    - Divisor visual.
    - Formulario manual: URL, API Key, Secret + botón.
    """

    def render(self, page: ft.Page) -> None:
        """
        Limpia ``page`` y construye todos los controles del login.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        self._pg = page

        page.controls.clear()
        page.add(
            ft.Container(
                content=ft.Column(
                    controls=self._build_controls(page),
                    scroll=ft.ScrollMode.AUTO,
                    spacing=12,
                    expand=True,
                ),
                padding=20,
                expand=True,
            )
        )
        page.update()

    def _build_controls(self, page: ft.Page) -> list:
        """Construye la lista de controles del login."""
        controls = [
            ft.Container(
                content=ft.Text("WooDash", size=32, weight=ft.FontWeight.BOLD),
                alignment=ft.Alignment(0, 0),
                padding=ft.Padding(left=0, right=0, top=8, bottom=4),
            ),
            ft.Text(LOGIN_TITLE, size=24, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
            ft.Text(LOGIN_SUBTITLE, size=13, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
            ft.Container(
                content=ft.TextButton(
                    "¿Cómo obtener las claves API?",
                    icon=ft.Icons.HELP_OUTLINE,
                    on_click=lambda _: asyncio.create_task(page.push_route("/setup")),
                    style=ft.ButtonStyle(color=ft.Colors.BLUE_600),
                ),
                alignment=ft.alignment.Alignment(0, 0),
            ),
            self._build_qr_connect(page),
            self._build_divider(),
            self._build_manual_form(page),
        ]
        return controls

    # ------------------------------------------------------------------
    # Sección 1 — Conexión rápida por QR
    # ------------------------------------------------------------------

    def _build_qr_connect(self, page: ft.Page) -> ft.Container:
        """
        Sección de conexión rápida por QR de WooCommerce.

        El usuario introduce la URL de la tienda, escanea el QR con la
        cámara nativa del móvil, copia el texto al portapapeles y lo pega
        en el campo. El formato es ``ck_...|cs_...``.

        Args:
            page: Necesaria para leer la URL persistida.

        Returns:
            ``ft.Container`` con los campos y botón de conexión por QR.
        """
        self._qr_url_field = ft.TextField(
            label=LOGIN_FIELD_URL,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
            keyboard_type=ft.KeyboardType.URL,
        )
        self._qr_field = ft.TextField(
            label=LOGIN_QR_FIELD_LABEL,
            hint_text=LOGIN_QR_FIELD_HINT,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
        )
        self._qr_progress = ft.ProgressRing(visible=False, width=24, height=24, stroke_width=3)
        self._qr_btn = ft.ElevatedButton(
            LOGIN_QR_BUTTON,
            icon=ft.Icons.QR_CODE_SCANNER,
            tooltip=LOGIN_TOOLTIP_CONNECT_QR,
            on_click=self._connect_from_qr,
            style=ft.ButtonStyle(
                color={ft.ControlState.DEFAULT: "white"},
                bgcolor={ft.ControlState.DEFAULT: ft.Colors.INDIGO_600},
            ),
        )

        # Pre-rellenar URL si hay una guardada
        asyncio.create_task(self._restore_url(page))  # noqa: RUF006

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(LOGIN_QR_SECTION_TITLE, size=18, weight=ft.FontWeight.W_600),
                    ft.Text(LOGIN_QR_SECTION_SUBTITLE, size=13, color=ft.Colors.GREY_600),
                    self._qr_url_field,
                    self._qr_field,
                    ft.Row(
                        controls=[self._qr_btn, self._qr_progress],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=12,
            ),
            padding=ft.Padding(top=20, left=0, right=0, bottom=0),
        )

    async def _restore_url(self, page: ft.Page) -> None:
        """Pre-rellena la URL guardada en shared_preferences."""
        try:
            saved_url = await page.shared_preferences.get(_PREFS_KEY_URL)
            if saved_url:
                self._qr_url_field.value = saved_url
                self.url_field.value = saved_url
                page.update()
        except Exception:
            pass

    def _connect_from_qr(self, e: ft.ControlEvent) -> None:
        """
        Manejador del botón "Conectar con QR".

        Extrae la URL del campo superior y parsea el QR ``ck_...|cs_...``
        del campo inferior. Llama a ``_do_connect`` si todo es válido.

        Args:
            e: Evento de click.
        """
        url = (self._qr_url_field.value or "").strip()
        raw_qr = (self._qr_field.value or "").strip()

        if not url or not raw_qr:
            notify_error(self._pg, LOGIN_QR_ERROR_EMPTY)
            return

        if not url.startswith(("http://", "https://")):
            notify_error(self._pg, LOGIN_URL_INVALID)
            return

        try:
            creds = parse_qr_text(raw_qr)
        except LinkParseError as exc:
            notify_error(self._pg, f"{LOGIN_QR_ERROR_FORMAT}\n{exc}")
            return

        # Inyectar la URL que el usuario introdujo manualmente
        creds = WooCredentials(
            url=url,
            consumer_key=creds.consumer_key,
            consumer_secret=creds.consumer_secret,
        )

        # Sincronizar también los campos manuales por consistencia
        self.url_field.value = url
        self.key_field.value = creds.consumer_key
        self.secret_field.value = creds.consumer_secret
        self._pg.update()

        self._set_loading(True)
        asyncio.create_task(self._do_connect_async(creds))  # noqa: RUF006

    # ------------------------------------------------------------------
    # Divisor visual
    # ------------------------------------------------------------------

    def _build_divider(self) -> ft.Row:
        """Divisor visual entre los dos modos de conexión."""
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
        Formulario manual de credenciales.

        Incluye un ``ProgressRing`` que aparece durante la conexión.

        Args:
            page: Instancia de ``ft.Page``.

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
            tooltip=LOGIN_TOOLTIP_CONNECT_MANUAL,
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
    # Lógica de conexión común
    # ------------------------------------------------------------------

    def _set_loading(self, loading: bool) -> None:
        """Activa o desactiva el estado de carga en ambos botones."""
        self._progress.visible = loading
        self._connect_btn.disabled = loading
        self._connect_btn.text = LOGIN_CONNECTING if loading else LOGIN_BUTTON
        self._qr_progress.visible = loading
        self._qr_btn.disabled = loading
        self._pg.update()

    def _do_connect(self, credentials: WooCredentials) -> None:
        """Punto único de conexión — lanza la coroutine async."""
        self._set_loading(True)
        asyncio.create_task(self._do_connect_async(credentials))  # noqa: RUF006

    async def _do_connect_async(self, credentials: WooCredentials) -> None:
        """Lógica async de conexión: valida, autentica y navega."""
        try:
            service = WooCommerceService.connect(credentials)
            state = AppState.from_page(self._pg)
            await state.authenticate(service, self._pg)

            await self._pg.shared_preferences.set(_PREFS_KEY_URL, credentials.url)

            notify_success(self._pg, LOGIN_SUCCESS)
            await self._pg.push_route("/dashboard")

        except WooConnectionError as exc:
            notify_error(self._pg, friendly_error(exc))
        except Exception as exc:
            notify_error(self._pg, friendly_error(exc))
        finally:
            self._set_loading(False)
