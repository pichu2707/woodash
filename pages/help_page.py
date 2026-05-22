"""
Módulo de la página de ayuda de WooDash.

Contiene ``HelpPage``, la vista de guía rápida de uso de la app.
Explica qué hace cada sección con lenguaje claro y sin tecnicismos.

Ruta: ``/help``
Acceso: botón de interrogación en el Dashboard.
"""

from __future__ import annotations

import asyncio

import flet as ft

from components.app_drawer import AppDrawer
from i18n.es import (
    HELP_SECTION_ANALYTICS,
    HELP_SECTION_ANALYTICS_BODY,
    HELP_SECTION_CONNECTION,
    HELP_SECTION_CONNECTION_BODY,
    HELP_SECTION_DASHBOARD,
    HELP_SECTION_DASHBOARD_BODY,
    HELP_SECTION_ORDERS,
    HELP_SECTION_ORDERS_BODY,
    HELP_SECTION_PRODUCTS,
    HELP_SECTION_PRODUCTS_BODY,
    DRAWER_TOOLTIP_OPEN,
    HELP_SUBTITLE,
    HELP_TITLE,
)


class HelpPage:
    """
    Página de ayuda (ruta ``/help``).

    Muestra una guía rápida con explicaciones de cada sección de la app
    en lenguaje claro, sin tecnicismos, para usuarios sin experiencia previa.
    """

    # Icono y color por sección
    _SECTIONS = [
        (ft.Icons.DASHBOARD,      ft.Colors.BLUE_600,   HELP_SECTION_DASHBOARD,  HELP_SECTION_DASHBOARD_BODY),
        (ft.Icons.TABLE_CHART,    ft.Colors.TEAL_600,   HELP_SECTION_PRODUCTS,   HELP_SECTION_PRODUCTS_BODY),
        (ft.Icons.RECEIPT_LONG,   ft.Colors.ORANGE_700, HELP_SECTION_ORDERS,     HELP_SECTION_ORDERS_BODY),
        (ft.Icons.ANALYTICS,      ft.Colors.PURPLE_600, HELP_SECTION_ANALYTICS,  HELP_SECTION_ANALYTICS_BODY),
        (ft.Icons.WIFI,           ft.Colors.GREEN_600,  HELP_SECTION_CONNECTION, HELP_SECTION_CONNECTION_BODY),
    ]

    def render(self, page: ft.Page) -> None:
        """
        Limpia ``page`` y construye todos los controles de ayuda.

        Args:
            page: Instancia global de ``ft.Page``.
        """
        self._pg = page

        page.drawer = AppDrawer(page, active_route="/help").build()
        page.update()

        page.controls.clear()
        page.add(
            ft.Container(
                content=ft.Column(
                    controls=self._build_controls(page),
                    scroll=ft.ScrollMode.AUTO,
                    spacing=16,
                    expand=True,
                ),
                padding=20,
                expand=True,
            )
        )
        page.update()

    def _build_controls(self, page: ft.Page) -> list:
        """Construye la lista de controles de la página de ayuda."""
        controls = [
            # Cabecera con botón volver
            ft.Row(
                controls=[
                    ft.Column(
                        controls=[
                            ft.Text(HELP_TITLE, size=20, weight=ft.FontWeight.BOLD),
                            ft.Text(HELP_SUBTITLE, size=12, color=ft.Colors.GREY_500),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.MENU,
                        tooltip=DRAWER_TOOLTIP_OPEN,
                        on_click=lambda _: (setattr(page.drawer, 'open', True), page.update()),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Divider(thickness=1),
        ]

        # Secciones de ayuda
        for icon, color, title, body in self._SECTIONS:
            controls.append(self._build_section(icon, color, title, body))

        return controls

    def _build_section(
        self,
        icon: str,
        color: str,
        title: str,
        body: str,
    ) -> ft.Container:
        """
        Construye una tarjeta de sección de ayuda.

        Args:
            icon: Icono de Flet que identifica la sección.
            color: Color del icono y del borde izquierdo.
            title: Nombre de la sección.
            body: Texto explicativo de la sección.

        Returns:
            ``ft.Container`` con estilo de tarjeta de ayuda.
        """
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Container(
                                content=ft.Icon(icon, color=color, size=20),
                                padding=ft.Padding(left=0, right=8, top=0, bottom=0),
                            ),
                            ft.Text(
                                title,
                                size=15,
                                weight=ft.FontWeight.W_600,
                                color=color,
                            ),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=0,
                    ),
                    ft.Text(
                        body,
                        size=13,
                        color=ft.Colors.GREY_700,
                        no_wrap=False,
                    ),
                ],
                spacing=8,
            ),
            padding=16,
            bgcolor=ft.Colors.WHITE,
            border_radius=12,
            border=ft.Border(
                left=ft.BorderSide(width=4, color=color),
            ),
            shadow=ft.BoxShadow(
                blur_radius=6,
                color=ft.Colors.with_opacity(0.07, ft.Colors.BLACK),
            ),
        )
