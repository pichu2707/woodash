"""
Componente de menú de navegación global de WooDash.

``AppMenu`` construye un ``ft.PopupMenuButton`` (tres puntos ⋮) que se
coloca en la cabecera de cada página. Funciona de forma fiable en Flet 0.85.1
en web, desktop y Android APK.

Estructura del menú
-------------------
- Sección Navegación: Dashboard, Analíticas, Productos, Pedidos.
- Separador
- Sección Herramientas: Gemini AI (próximamente — deshabilitado).
- Separador
- Sección Soporte: Ayuda.

Uso
---
    from components.app_drawer import AppMenu

    menu = AppMenu(page, active_route="/dashboard")
    # Usar menu.build() como control en la cabecera
    ft.Row(controls=[ft.Text("Título"), menu.build()])
"""

from __future__ import annotations

import asyncio

import flet as ft

from i18n.es import (
    DRAWER_ITEM_ANALYTICS,
    DRAWER_ITEM_DASHBOARD,
    DRAWER_ITEM_GEMINI,
    DRAWER_ITEM_GEMINI_SOON,
    DRAWER_ITEM_HELP,
    DRAWER_ITEM_ORDERS,
    DRAWER_ITEM_PRODUCTS,
    DRAWER_SECTION_NAV,
    DRAWER_SECTION_SUPPORT,
    DRAWER_SECTION_TOOLS,
    DRAWER_TOOLTIP_OPEN,
)


class AppMenu:
    """
    Menú de navegación global como ``PopupMenuButton``.

    Args:
        page: Instancia de ``ft.Page``.
        active_route: Ruta activa para marcar visualmente el ítem actual.
    """

    _NAV_ITEMS = [
        (ft.Icons.DASHBOARD,    DRAWER_ITEM_DASHBOARD,  "/dashboard"),
        (ft.Icons.ANALYTICS,    DRAWER_ITEM_ANALYTICS,  "/analytics"),
        (ft.Icons.TABLE_CHART,  DRAWER_ITEM_PRODUCTS,   "/data"),
        (ft.Icons.RECEIPT_LONG, DRAWER_ITEM_ORDERS,     "/orders"),
    ]

    def __init__(self, page: ft.Page, active_route: str = "") -> None:
        self._page = page
        self._active = active_route

    def build(self) -> ft.PopupMenuButton:
        """
        Construye y devuelve el ``ft.PopupMenuButton`` listo para usar.

        Returns:
            ``ft.PopupMenuButton`` con todos los ítems de navegación.
        """
        items: list = []

        # --- Sección Navegación ---
        items.append(ft.PopupMenuItem(
            content=ft.Text(
                DRAWER_SECTION_NAV.upper(),
                size=10,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.GREY_700,
            ),
            disabled=True,
        ))

        for icon, label, route in self._NAV_ITEMS:
            is_active = self._active == route
            items.append(self._menu_item(icon, label, route, is_active))

        items.append(ft.PopupMenuItem())  # separador

        # --- Sección Herramientas ---
        items.append(ft.PopupMenuItem(
            content=ft.Text(
                DRAWER_SECTION_TOOLS.upper(),
                size=10,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.GREY_700,
            ),
            disabled=True,
        ))
        items.append(ft.PopupMenuItem(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.AUTO_AWESOME, color=ft.Colors.GREY_400, size=18),
                    ft.Text(DRAWER_ITEM_GEMINI, color=ft.Colors.GREY_400, size=14),
                    ft.Container(
                        content=ft.Text(
                            DRAWER_ITEM_GEMINI_SOON,
                            size=10,
                            color=ft.Colors.WHITE,
                        ),
                        bgcolor=ft.Colors.GREY_400,
                        border_radius=8,
                        padding=ft.Padding(left=6, right=6, top=2, bottom=2),
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            disabled=True,
        ))

        items.append(ft.PopupMenuItem())  # separador

        # --- Sección Soporte ---
        items.append(ft.PopupMenuItem(
            content=ft.Text(
                DRAWER_SECTION_SUPPORT.upper(),
                size=10,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.GREY_700,
            ),
            disabled=True,
        ))
        items.append(self._menu_item(ft.Icons.HELP_OUTLINE, DRAWER_ITEM_HELP, "/help", False))

        return ft.Container(
            content=ft.PopupMenuButton(
                icon=ft.Icons.MORE_VERT,
                icon_color=ft.Colors.GREY_800,
                tooltip=DRAWER_TOOLTIP_OPEN,
                items=items,
            ),
            margin=ft.Margin(left=0, top=0, right=16, bottom=0),
        )

    def _menu_item(
        self, icon: str, label: str, route: str, is_active: bool
    ) -> ft.PopupMenuItem:
        """Ítem de navegación con icono, resaltado si está activo."""
        color = ft.Colors.BLUE_700 if is_active else ft.Colors.GREY_800
        icon_color = ft.Colors.BLUE_700 if is_active else ft.Colors.GREY_600
        weight = ft.FontWeight.W_600 if is_active else ft.FontWeight.NORMAL

        async def _navigate(_: ft.ControlEvent) -> None:
            await self._page.push_route(route)

        return ft.PopupMenuItem(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, color=icon_color, size=18),
                    ft.Text(label, color=color, size=14, weight=weight),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=lambda e: asyncio.create_task(_navigate(e)),
        )
