"""
Helpers de interfaz de usuario para WooDash.

Centraliza los patrones repetitivos de UI que aparecen en todas las vistas:
notificaciones de error, indicadores de carga y navegación con guardia.

SnackBar en Flet 0.85:
- behavior=FLOATING + margin para que aparezca abajo en móvil, no en el lateral.
- page.show_dialog() es el método correcto para mostrarlo.
"""

from __future__ import annotations

import asyncio

import flet as ft

_SNACK_MARGIN = ft.Margin(left=16, right=16, top=0, bottom=16)


def _snack(message: str, bgcolor: str, *, icon: str | None = None) -> ft.SnackBar:
    """Construye un SnackBar flotante que aparece abajo en todas las plataformas."""
    content: ft.Control
    if icon:
        content = ft.Row(
            controls=[
                ft.Icon(icon, color=ft.Colors.WHITE, size=18),
                ft.Text(message, color=ft.Colors.WHITE, expand=True),
            ],
            spacing=8,
            tight=True,
        )
    else:
        content = ft.Text(message, color=ft.Colors.WHITE)

    return ft.SnackBar(
        content=content,
        bgcolor=bgcolor,
        behavior=ft.SnackBarBehavior.FLOATING,
        margin=_SNACK_MARGIN,
        duration=3000,
    )


def notify_error(page: ft.Page, message: str) -> None:
    """Muestra una notificación de error en la parte inferior de la pantalla."""
    page.show_dialog(_snack(message, ft.Colors.RED_700, icon=ft.Icons.ERROR_OUTLINE))


def notify_success(page: ft.Page, message: str) -> None:
    """Muestra una notificación de éxito en la parte inferior de la pantalla."""
    page.show_dialog(_snack(message, ft.Colors.GREEN_700, icon=ft.Icons.CHECK_CIRCLE_OUTLINE))


def notify_info(page: ft.Page, message: str) -> None:
    """Muestra una notificación informativa en la parte inferior de la pantalla."""
    page.show_dialog(_snack(message, ft.Colors.BLUE_GREY_700, icon=ft.Icons.INFO_OUTLINE))


def require_auth(page: ft.Page) -> bool:
    """
    Comprueba si hay sesión activa y redirige al login si no la hay.

    Returns:
        ``True`` si hay sesión autenticada, ``False`` si se redirigió al login.
    """
    from services.app_state import AppState

    state = AppState.from_page(page)
    if not state.is_authenticated:
        asyncio.create_task(page.push_route("/"))
        return False
    return True
