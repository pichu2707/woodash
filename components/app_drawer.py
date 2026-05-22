"""
Componente de menú lateral (Drawer) de WooDash.

``AppDrawer`` es el único punto de navegación global de la app.
Se instancia desde cada página y se añade a ``page.drawer``.

Estructura
----------
- Cabecera: nombre de la app, versión y URL de la tienda activa.
- Sección Navegación: Dashboard, Analíticas, Productos, Pedidos.
- Sección Herramientas: Gemini AI (próximamente).
- Sección Soporte: Ayuda.

Uso
---
    from components.app_drawer import AppDrawer

    drawer = AppDrawer(page, active_route="/dashboard")
    page.drawer = drawer.build()
    page.update()

Para abrir el drawer desde un botón:
    page.drawer.open = True
    page.update()
"""

from __future__ import annotations

import asyncio

import flet as ft

from i18n.es import (
    APP_NAME,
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
)
from services.app_state import AppState


class AppDrawer:
    """
    Menú lateral de navegación global.

    Args:
        page: Instancia de ``ft.Page``.
        active_route: Ruta activa para resaltar el ítem correspondiente.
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
        self._drawer: ft.NavigationDrawer | None = None

    def open(self, _: ft.ControlEvent | None = None) -> None:
        """Abre el drawer."""
        if self._drawer:
            self._drawer.open = True
            self._page.update()

    def build(self) -> ft.NavigationDrawer:
        """
        Construye, registra en ``page`` y devuelve el ``ft.NavigationDrawer``.

        En Flet 0.85.x el drawer debe estar en el árbol de controles
        (``page.drawer`` + ``page.add(drawer)``) para que ``open=True`` funcione.

        Returns:
            ``ft.NavigationDrawer`` con todos los controles.
        """
        self._drawer = ft.NavigationDrawer(
            controls=self._build_controls(),
        )
        self._page.drawer = self._drawer
        self._page.update()
        return self._drawer

    def _build_controls(self) -> list:
        """Construye la lista de controles del drawer."""
        controls: list = []

        # --- Cabecera ---
        controls.append(self._build_header())
        controls.append(ft.Divider(thickness=1))

        # --- Navegación ---
        controls.append(self._section_label(DRAWER_SECTION_NAV))
        for icon, label, route in self._NAV_ITEMS:
            controls.append(self._nav_item(icon, label, route))

        controls.append(ft.Divider(thickness=1))

        # --- Herramientas ---
        controls.append(self._section_label(DRAWER_SECTION_TOOLS))
        controls.append(self._nav_item_disabled(
            ft.Icons.AUTO_AWESOME,
            DRAWER_ITEM_GEMINI,
            DRAWER_ITEM_GEMINI_SOON,
        ))

        controls.append(ft.Divider(thickness=1))

        # --- Soporte ---
        controls.append(self._section_label(DRAWER_SECTION_SUPPORT))
        controls.append(self._nav_item(ft.Icons.HELP_OUTLINE, DRAWER_ITEM_HELP, "/help"))

        return controls

    def _build_header(self) -> ft.Container:
        """Cabecera con nombre de app, versión y URL de la tienda."""
        state = AppState.from_page(self._page)
        store_url = ""
        if state.is_authenticated and state.credentials:
            store_url = state.credentials.url

        try:
            import importlib.metadata
            version = importlib.metadata.version("woodash")
        except Exception:
            version = ""

        subtitle = store_url or (f"v{version}" if version else APP_NAME)

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        APP_NAME,
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.BLUE_700,
                    ),
                    ft.Text(
                        subtitle,
                        size=12,
                        color=ft.Colors.GREY_500,
                        no_wrap=False,
                    ),
                    ft.Text(
                        f"v{version}" if version and store_url else "",
                        size=11,
                        color=ft.Colors.GREY_400,
                    ),
                ],
                spacing=2,
            ),
            padding=ft.Padding(left=16, top=24, right=16, bottom=16),
        )

    def _section_label(self, text: str) -> ft.Container:
        """Etiqueta de sección en mayúsculas."""
        return ft.Container(
            content=ft.Text(
                text.upper(),
                size=11,
                weight=ft.FontWeight.W_600,
                color=ft.Colors.GREY_500,
            ),
            padding=ft.Padding(left=16, top=8, right=16, bottom=4),
        )

    def _nav_item(self, icon: str, label: str, route: str) -> ft.Container:
        """
        Ítem de navegación activo.

        El ítem correspondiente a la ruta activa se resalta con fondo azul claro.
        """
        is_active = self._active == route
        bg = ft.Colors.BLUE_50 if is_active else ft.Colors.TRANSPARENT
        text_color = ft.Colors.BLUE_700 if is_active else ft.Colors.GREY_800
        icon_color = ft.Colors.BLUE_700 if is_active else ft.Colors.GREY_600

        async def _navigate(_: ft.ControlEvent) -> None:
            if self._drawer:
                self._drawer.open = False
            self._page.update()
            await self._page.push_route(route)

        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, color=icon_color, size=20),
                    ft.Text(label, size=14, color=text_color, weight=ft.FontWeight.W_500),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(left=16, top=10, right=16, bottom=10),
            bgcolor=bg,
            border_radius=8,
            margin=ft.Margin(left=8, right=8, top=2, bottom=2),
            on_click=lambda e: asyncio.create_task(_navigate(e)),
            ink=True,
        )

    def _nav_item_disabled(self, icon: str, label: str, badge: str) -> ft.Container:
        """Ítem deshabilitado con badge informativo (ej. 'Próximamente')."""
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, color=ft.Colors.GREY_400, size=20),
                    ft.Text(label, size=14, color=ft.Colors.GREY_400, weight=ft.FontWeight.W_500),
                    ft.Container(
                        content=ft.Text(badge, size=10, color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.GREY_400,
                        border_radius=8,
                        padding=ft.Padding(left=6, right=6, top=2, bottom=2),
                    ),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(left=16, top=10, right=16, bottom=10),
            border_radius=8,
            margin=ft.Margin(left=8, right=8, top=2, bottom=2),
        )
