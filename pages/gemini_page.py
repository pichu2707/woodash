"""
Módulo de la página de Gemini AI de WooDash.

Contiene ``GeminiPage``, la vista de análisis inteligente de ventas.
Permite al usuario:
- Introducir y guardar su API Key de Gemini
- Obtener un análisis automático de sus datos de ventas
- Chatear libremente sobre su tienda

Ruta: ``/gemini``
"""

from __future__ import annotations

import asyncio
import logging
import traceback

import flet as ft

from components.app_drawer import AppMenu
from i18n.es import (
    GEMINI_ANALYZE_BUTTON,
    GEMINI_ANALYZE_LOADING,
    GEMINI_ANALYZE_TOOLTIP,
    GEMINI_APIKEY_CHANGE,
    GEMINI_APIKEY_ERROR_EMPTY,
    GEMINI_APIKEY_ERROR_FORMAT,
    GEMINI_APIKEY_HELP,
    GEMINI_APIKEY_HINT,
    GEMINI_APIKEY_LABEL,
    GEMINI_APIKEY_SAVE,
    GEMINI_APIKEY_SAVED,
    GEMINI_CHAT_CLEAR,
    GEMINI_CHAT_CLEAR_TOOLTIP,
    GEMINI_CHAT_HINT,
    GEMINI_CHAT_LOADING,
    GEMINI_CHAT_SEND_TOOLTIP,
    GEMINI_CHAT_WELCOME,
    GEMINI_ERROR_NO_DATA,
    GEMINI_ERROR_NO_KEY,
    GEMINI_SUBTITLE,
    GEMINI_TITLE,
)
from services.app_state import AppState
from services.gemini_service import GeminiAuthError, GeminiError, GeminiService, StoreContext
from services.ui_helpers import notify_error, notify_success, require_auth

_PREFS_KEY_GEMINI = "gemini_api_key"

log = logging.getLogger("woodash")


class GeminiPage:
    """
    Página de análisis inteligente con Gemini AI (ruta ``/gemini``).

    Layout:
    - Cabecera con menú
    - Si no hay API Key: formulario para introducirla
    - Si hay API Key: botón de análisis + chat
    """

    def __init__(self, store_context: StoreContext | None = None) -> None:
        """
        Args:
            store_context: Datos de la tienda precargados desde el dashboard.
                           Si es None, se muestra un aviso para volver al dashboard.
        """
        self._context = store_context
        self._gemini: GeminiService | None = None
        self._api_key: str = ""

    def render(self, page: ft.Page) -> None:
        """Limpia ``page`` y construye todos los controles."""
        self._pg = page

        if not require_auth(page):
            return

        self._menu = AppMenu(page, active_route="/gemini")

        page.controls.clear()
        page.add(
            ft.Container(
                content=ft.Column(
                    controls=[self._build_header()],
                    scroll=ft.ScrollMode.AUTO,
                    spacing=16,
                    expand=True,
                ),
                padding=ft.Padding(left=20, top=20, right=8, bottom=20),
                expand=True,
            )
        )
        page.update()

        asyncio.create_task(self._init())  # noqa: RUF006

    def _build_header(self) -> ft.Row:
        """Cabecera con título y menú."""
        return ft.Row(
            controls=[
                ft.Column(
                    controls=[
                        ft.Text(GEMINI_TITLE, size=20, weight=ft.FontWeight.BOLD),
                        ft.Text(GEMINI_SUBTITLE, size=12, color=ft.Colors.GREY_500),
                    ],
                    spacing=2,
                    expand=True,
                ),
                self._menu.build(),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    async def _init(self) -> None:
        """Carga la API Key guardada y construye la UI correspondiente."""
        try:
            saved_key = await self._pg.shared_preferences.get(_PREFS_KEY_GEMINI)
            if saved_key:
                self._api_key = saved_key
                self._gemini = GeminiService(api_key=saved_key)
                self._build_chat_ui()
            else:
                self._build_apikey_ui()
        except Exception:
            self._build_apikey_ui()

    # ------------------------------------------------------------------
    # UI — formulario de API Key
    # ------------------------------------------------------------------

    def _build_apikey_ui(self) -> None:
        """Muestra el formulario para introducir la API Key."""
        self._key_field = ft.TextField(
            label=GEMINI_APIKEY_LABEL,
            hint_text=GEMINI_APIKEY_HINT,
            password=True,
            can_reveal_password=True,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
        )

        container = self._pg.controls[0].content
        container.controls = [
            self._build_header(),
            ft.Divider(thickness=1),
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.AUTO_AWESOME, color=ft.Colors.PURPLE_600, size=32),
                                ft.Column(
                                    controls=[
                                        ft.Text(
                                            "Conecta Gemini AI",
                                            size=18,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        ft.Text(
                                            "Necesitas una API Key gratuita de Google",
                                            size=13,
                                            color=ft.Colors.GREY_600,
                                        ),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                            ],
                            spacing=12,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Container(height=8),
                        self._key_field,
                        ft.Text(
                            GEMINI_APIKEY_HELP,
                            size=12,
                            color=ft.Colors.BLUE_600,
                        ),
                        ft.ElevatedButton(
                            GEMINI_APIKEY_SAVE,
                            icon=ft.Icons.SAVE,
                            on_click=self._save_api_key,
                            style=ft.ButtonStyle(
                                color={ft.ControlState.DEFAULT: "white"},
                                bgcolor={ft.ControlState.DEFAULT: ft.Colors.PURPLE_600},
                            ),
                        ),
                    ],
                    spacing=12,
                ),
                padding=16,
                bgcolor=ft.Colors.WHITE,
                border_radius=12,
                shadow=ft.BoxShadow(
                    blur_radius=8,
                    color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
                ),
            ),
        ]
        self._pg.update()

    def _save_api_key(self, e: ft.ControlEvent) -> None:
        """Valida y guarda la API Key."""
        key = (self._key_field.value or "").strip()
        if not key:
            notify_error(self._pg, GEMINI_APIKEY_ERROR_EMPTY)
            return
        if not GeminiService.validate_key_format(key):
            notify_error(self._pg, GEMINI_APIKEY_ERROR_FORMAT)
            return
        self._api_key = key
        self._gemini = GeminiService(api_key=key)
        asyncio.create_task(self._persist_key_and_show_chat(key))  # noqa: RUF006

    async def _persist_key_and_show_chat(self, key: str) -> None:
        await self._pg.shared_preferences.set(_PREFS_KEY_GEMINI, key)
        notify_success(self._pg, GEMINI_APIKEY_SAVED)
        self._build_chat_ui()

    # ------------------------------------------------------------------
    # UI — chat principal
    # ------------------------------------------------------------------

    def _build_chat_ui(self) -> None:
        """Construye la UI de análisis y chat."""
        # Historial de mensajes
        self._chat_column = ft.Column(
            controls=[self._chat_bubble(GEMINI_CHAT_WELCOME, is_ai=True)],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        # Campo de entrada
        self._input_field = ft.TextField(
            hint_text=GEMINI_CHAT_HINT,
            border_radius=ft.BorderRadius.all(15),
            expand=True,
            multiline=False,
            on_submit=self._send_message,
        )

        self._send_btn = ft.IconButton(
            icon=ft.Icons.SEND,
            tooltip=GEMINI_CHAT_SEND_TOOLTIP,
            icon_color=ft.Colors.PURPLE_600,
            on_click=self._send_message,
        )

        self._analyze_btn = ft.ElevatedButton(
            GEMINI_ANALYZE_BUTTON,
            icon=ft.Icons.AUTO_AWESOME,
            tooltip=GEMINI_ANALYZE_TOOLTIP,
            on_click=self._run_analysis,
            style=ft.ButtonStyle(
                color={ft.ControlState.DEFAULT: "white"},
                bgcolor={ft.ControlState.DEFAULT: ft.Colors.PURPLE_600},
            ),
        )

        container = self._pg.controls[0].content
        container.controls = [
            self._build_header(),
            ft.Divider(thickness=1),
            # Botones de acción
            ft.Row(
                controls=[
                    self._analyze_btn,
                    ft.IconButton(
                        icon=ft.Icons.REFRESH,
                        tooltip=GEMINI_CHAT_CLEAR_TOOLTIP,
                        on_click=self._clear_chat,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.KEY,
                        tooltip=GEMINI_APIKEY_CHANGE,
                        on_click=lambda _: self._build_apikey_ui(),
                    ),
                ],
                spacing=8,
                wrap=True,
            ),
            # Historial del chat
            ft.Container(
                content=self._chat_column,
                expand=True,
                height=400,
                bgcolor=ft.Colors.GREY_50,
                border_radius=12,
                padding=12,
            ),
            # Campo de entrada
            ft.Row(
                controls=[self._input_field, self._send_btn],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ]
        self._pg.update()

    def _chat_bubble(self, text: str, is_ai: bool) -> ft.Container:
        """Construye una burbuja de chat."""
        bgcolor = ft.Colors.PURPLE_50 if is_ai else ft.Colors.BLUE_50
        border_color = ft.Colors.PURPLE_200 if is_ai else ft.Colors.BLUE_200
        icon = ft.Icons.AUTO_AWESOME if is_ai else ft.Icons.PERSON
        icon_color = ft.Colors.PURPLE_600 if is_ai else ft.Colors.BLUE_600
        align = ft.CrossAxisAlignment.START if is_ai else ft.CrossAxisAlignment.END

        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, color=icon_color, size=16) if is_ai else ft.Container(),
                    ft.Container(
                        content=ft.Text(
                            text,
                            size=13,
                            color=ft.Colors.GREY_800,
                            no_wrap=False,
                            selectable=True,
                        ),
                        bgcolor=bgcolor,
                        border_radius=12,
                        padding=12,
                        border=ft.Border.all(1, border_color),
                        expand=True,
                    ),
                    ft.Icon(icon, color=icon_color, size=16) if not is_ai else ft.Container(),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            alignment=ft.alignment.center_left if is_ai else ft.alignment.center_right,
        )

    def _loading_bubble(self) -> ft.Container:
        """Burbuja de carga con indicador."""
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.AUTO_AWESOME, color=ft.Colors.PURPLE_600, size=16),
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.ProgressRing(width=14, height=14, stroke_width=2),
                                ft.Text(GEMINI_CHAT_LOADING, size=13, color=ft.Colors.GREY_600),
                            ],
                            spacing=8,
                        ),
                        bgcolor=ft.Colors.PURPLE_50,
                        border_radius=12,
                        padding=12,
                        border=ft.Border.all(1, ft.Colors.PURPLE_200),
                    ),
                ],
                spacing=8,
            ),
        )

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------

    def _set_loading(self, loading: bool) -> None:
        """Habilita o deshabilita los controles durante la carga."""
        self._analyze_btn.disabled = loading
        self._analyze_btn.text = GEMINI_ANALYZE_LOADING if loading else GEMINI_ANALYZE_BUTTON
        self._send_btn.disabled = loading
        self._input_field.disabled = loading
        self._pg.update()

    def _run_analysis(self, e: ft.ControlEvent) -> None:
        """Lanza el análisis automático."""
        asyncio.create_task(self._do_analysis())  # noqa: RUF006

    async def _do_analysis(self) -> None:
        if not self._gemini:
            notify_error(self._pg, GEMINI_ERROR_NO_KEY)
            return
        if not self._context:
            notify_error(self._pg, GEMINI_ERROR_NO_DATA)
            return

        self._set_loading(True)
        loading = self._loading_bubble()
        self._chat_column.controls.append(loading)
        self._pg.update()

        try:
            response = await self._gemini.analyze(self._context)
            self._chat_column.controls.remove(loading)
            self._chat_column.controls.append(
                self._chat_bubble(response, is_ai=True)
            )
        except GeminiAuthError as exc:
            self._chat_column.controls.remove(loading)
            notify_error(self._pg, str(exc))
        except GeminiError as exc:
            self._chat_column.controls.remove(loading)
            notify_error(self._pg, str(exc))
        except Exception as exc:
            self._chat_column.controls.remove(loading)
            log.error(f"GeminiPage._do_analysis: {traceback.format_exc()}")
            notify_error(self._pg, f"Error inesperado: {exc}")
        finally:
            self._set_loading(False)

    def _send_message(self, e: ft.ControlEvent) -> None:
        """Envía un mensaje del usuario al chat."""
        question = (self._input_field.value or "").strip()
        if not question:
            return
        self._input_field.value = ""
        self._pg.update()
        asyncio.create_task(self._do_chat(question))  # noqa: RUF006

    async def _do_chat(self, question: str) -> None:
        if not self._gemini:
            notify_error(self._pg, GEMINI_ERROR_NO_KEY)
            return
        if not self._context:
            notify_error(self._pg, GEMINI_ERROR_NO_DATA)
            return

        # Añadir burbuja del usuario
        self._chat_column.controls.append(
            self._chat_bubble(question, is_ai=False)
        )

        self._set_loading(True)
        loading = self._loading_bubble()
        self._chat_column.controls.append(loading)
        self._pg.update()

        try:
            response = await self._gemini.chat(self._context, question)
            self._chat_column.controls.remove(loading)
            self._chat_column.controls.append(
                self._chat_bubble(response, is_ai=True)
            )
        except GeminiAuthError as exc:
            self._chat_column.controls.remove(loading)
            notify_error(self._pg, str(exc))
        except GeminiError as exc:
            self._chat_column.controls.remove(loading)
            notify_error(self._pg, str(exc))
        except Exception as exc:
            self._chat_column.controls.remove(loading)
            log.error(f"GeminiPage._do_chat: {traceback.format_exc()}")
            notify_error(self._pg, f"Error inesperado: {exc}")
        finally:
            self._set_loading(False)

    def _clear_chat(self, e: ft.ControlEvent) -> None:
        """Limpia el historial de conversación."""
        if self._gemini:
            self._gemini.clear_history()
        self._chat_column.controls = [
            self._chat_bubble(GEMINI_CHAT_WELCOME, is_ai=True)
        ]
        self._pg.update()
