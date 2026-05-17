"""
Helpers de interfaz de usuario para WooDash.

Centraliza los patrones repetitivos de UI que aparecen en todas las vistas:
notificaciones de error, indicadores de carga y navegación con guardia.

En lugar de duplicar el mismo bloque de `ft.SnackBar` en cada página,
todas las vistas llaman a `notify_error` / `notify_success` y obtienen
un comportamiento consistente con un único punto de cambio.
"""

from __future__ import annotations

import flet as ft


def notify_error(page: ft.Page, message: str) -> None:
    """
    Muestra una notificación de error al usuario.

    Presenta un `SnackBar` con fondo rojo y el mensaje indicado.
    Reemplaza el patrón repetido en todas las páginas:
    ``snack = ft.SnackBar(...); page.show_snack_bar = snack; snack.open = True``.

    Args:
        page: Instancia de `ft.Page` donde mostrar la notificación.
        message: Texto del error a mostrar. Debe ser comprensible para
                 el usuario final, sin jerga técnica ni trazas de excepción.
    """
    page.open(
        ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_700,
        )
    )


def notify_success(page: ft.Page, message: str) -> None:
    """
    Muestra una notificación de éxito al usuario.

    Presenta un `SnackBar` con fondo verde y el mensaje indicado.

    Args:
        page: Instancia de `ft.Page` donde mostrar la notificación.
        message: Texto informativo a mostrar.
    """
    page.open(
        ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.GREEN_700,
        )
    )


def notify_info(page: ft.Page, message: str) -> None:
    """
    Muestra una notificación informativa neutra al usuario.

    Presenta un `SnackBar` con el estilo por defecto del tema.

    Args:
        page: Instancia de `ft.Page` donde mostrar la notificación.
        message: Texto informativo a mostrar.
    """
    page.open(
        ft.SnackBar(
            content=ft.Text(message),
        )
    )


def require_auth(page: ft.Page) -> bool:
    """
    Comprueba si hay sesión activa y redirige al login si no la hay.

    Patrón de guardia para usar al inicio de las vistas protegidas.
    Devuelve ``True`` si hay sesión y la vista puede continuar cargando.
    Devuelve ``False`` y navega a ``/`` si no hay sesión.

    Args:
        page: Instancia de `ft.Page` con acceso al estado de sesión.

    Returns:
        ``True`` si hay sesión autenticada, ``False`` si se redirigió al login.

    Example:
        def __init__(self, page):
            super().__init__(route="/data", ...)
            self.page = page
            if not require_auth(page):
                return
            self._load_data()
    """
    from services.app_state import AppState

    state = AppState.from_page(page)
    if not state.is_authenticated:
        page.go("/")
        return False
    return True
