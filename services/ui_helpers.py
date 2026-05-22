"""
Helpers de interfaz de usuario para WooDash.

SnackBar en Flet 0.85 + viewer móvil:
- page.show_dialog() acumula en _dialogs y en el viewer Android se renderiza
  como una columna lateral visible (bug del cliente mobile).
- Solución: registrar UN SnackBar en page.overlay al inicio y reutilizarlo
  cambiando su contenido y llamando a page.update() — mismo patrón que Flet < 0.80.
"""

from __future__ import annotations

import asyncio

import flet as ft

from i18n.es import (
    ERROR_FRIENDLY_FORBIDDEN,
    ERROR_FRIENDLY_NO_INTERNET,
    ERROR_FRIENDLY_NOT_FOUND,
    ERROR_FRIENDLY_PARSE,
    ERROR_FRIENDLY_SERVER,
    ERROR_FRIENDLY_SSL,
    ERROR_FRIENDLY_TIMEOUT,
    ERROR_FRIENDLY_WRONG_CREDENTIALS,
    ERROR_GENERIC,
)

# Clave en page.session para el SnackBar global registrado en main.py
_SNACK_SESSION_KEY = "_woodash_snackbar"


def _get_snack(page: ft.Page) -> ft.SnackBar:
    """Obtiene o crea el SnackBar global registrado en el overlay."""
    snack = page.session.store.get(_SNACK_SESSION_KEY)
    if snack is None:
        snack = ft.SnackBar(
            content=ft.Text(""),
            behavior=ft.SnackBarBehavior.FLOATING,
            margin=ft.Margin(left=16, right=16, top=0, bottom=16),
            duration=3000,
        )
        page.overlay.append(snack)
        page.session.store.set(_SNACK_SESSION_KEY, snack)
    return snack


def _show(page: ft.Page, message: str, bgcolor: str, icon: str) -> None:
    snack = _get_snack(page)
    snack.content = ft.Row(
        controls=[
            ft.Icon(icon, color=ft.Colors.WHITE, size=18),
            ft.Text(message, color=ft.Colors.WHITE, expand=True),
        ],
        spacing=8,
        tight=True,
    )
    snack.bgcolor = bgcolor
    snack.open = True
    page.update()


def friendly_error(exc: Exception) -> str:
    """
    Traduce una excepción técnica a un mensaje comprensible para el usuario.

    Detecta los tipos de error más comunes en la comunicación con WooCommerce
    y devuelve un texto en español sin tecnicismos.

    Args:
        exc: Excepción capturada en un bloque ``except``.

    Returns:
        Mensaje de error legible para el usuario final.
    """
    msg = str(exc).lower()

    # Sin internet / DNS
    if any(k in msg for k in ("network is unreachable", "name or service not known",
                               "nodename nor servname", "getaddrinfo", "nameresolution",
                               "connectionerror", "connection error")):
        return ERROR_FRIENDLY_NO_INTERNET

    # Timeout
    if any(k in msg for k in ("timed out", "timeout", "read timeout", "connect timeout")):
        return ERROR_FRIENDLY_TIMEOUT

    # SSL
    if any(k in msg for k in ("ssl", "certificate", "cert verify")):
        return ERROR_FRIENDLY_SSL

    # 401 — credenciales incorrectas
    if any(k in msg for k in ("401", "unauthorized", "invalid key", "consumer_key")):
        return ERROR_FRIENDLY_WRONG_CREDENTIALS

    # 403 — sin permisos
    if any(k in msg for k in ("403", "forbidden")):
        return ERROR_FRIENDLY_FORBIDDEN

    # 404 — URL incorrecta
    if any(k in msg for k in ("404", "not found")):
        return ERROR_FRIENDLY_NOT_FOUND

    # 5xx — error del servidor
    if any(k in msg for k in ("500", "502", "503", "504", "server error", "bad gateway")):
        return ERROR_FRIENDLY_SERVER

    # JSON / parse error
    if any(k in msg for k in ("json", "decode", "expecting value", "invalid response")):
        return ERROR_FRIENDLY_PARSE

    # Fallback — error genérico
    return ERROR_GENERIC


def notify_error(page: ft.Page, message: str) -> None:
    """Muestra una notificación de error en la parte inferior de la pantalla."""
    _show(page, message, ft.Colors.RED_700, ft.Icons.ERROR_OUTLINE)


def notify_success(page: ft.Page, message: str) -> None:
    """Muestra una notificación de éxito en la parte inferior de la pantalla."""
    _show(page, message, ft.Colors.GREEN_700, ft.Icons.CHECK_CIRCLE_OUTLINE)


def notify_info(page: ft.Page, message: str) -> None:
    """Muestra una notificación informativa en la parte inferior de la pantalla."""
    _show(page, message, ft.Colors.BLUE_GREY_700, ft.Icons.INFO_OUTLINE)


def require_auth(page: ft.Page) -> bool:
    """
    Comprueba si hay sesión activa y redirige al login si no la hay.

    Returns:
        ``True`` si hay sesión autenticada, ``False`` si se redirigió al login.
    """
    from services.app_state import AppState

    state = AppState.from_page(page)
    if not state.is_authenticated:
        asyncio.create_task(page.push_route("/"))  # noqa: RUF006
        return False
    return True
