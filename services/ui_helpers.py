"""
Helpers de interfaz de usuario para WooDash.

Centraliza los patrones repetitivos de UI que aparecen en todas las vistas:
notificaciones de error, indicadores de carga y navegación con guardia.

En Flet 0.85 el API correcto para mostrar un SnackBar es:
    page.show_dialog(ft.SnackBar(...))

``page.open()`` fue eliminado. ``page.show_snack_bar`` tampoco existe.
"""

from __future__ import annotations

import asyncio

import flet as ft


def notify_error(page: ft.Page, message: str) -> None:
    """
    Muestra una notificación de error al usuario.

    Presenta un ``SnackBar`` con fondo rojo en la parte inferior de la pantalla.

    Args:
        page: Instancia de ``ft.Page`` donde mostrar la notificación.
        message: Texto comprensible para el usuario final.
    """
    page.show_dialog(
        ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.RED_700,
        )
    )


def notify_success(page: ft.Page, message: str) -> None:
    """
    Muestra una notificación de éxito al usuario.

    Presenta un ``SnackBar`` con fondo verde.

    Args:
        page: Instancia de ``ft.Page`` donde mostrar la notificación.
        message: Texto informativo a mostrar.
    """
    page.show_dialog(
        ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.GREEN_700,
        )
    )


def notify_info(page: ft.Page, message: str) -> None:
    """
    Muestra una notificación informativa neutra al usuario.

    Args:
        page: Instancia de ``ft.Page`` donde mostrar la notificación.
        message: Texto informativo a mostrar.
    """
    page.show_dialog(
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
        page: Instancia de ``ft.Page`` con acceso al estado de sesión.

    Returns:
        ``True`` si hay sesión autenticada, ``False`` si se redirigió al login.
    """
    from services.app_state import AppState

    state = AppState.from_page(page)
    if not state.is_authenticated:
        asyncio.create_task(page.push_route("/"))
        return False
    return True
