"""
Módulo de la página de configuración inicial de WooDash.

Contiene ``SetupPage``, la guía visual paso a paso para conectar
una tienda WooCommerce. No requiere autenticación previa.

Ruta: ``/setup``
Acceso: botón «¿Cómo conectar?» en la página de login.
"""

from __future__ import annotations

import asyncio

import flet as ft

from i18n.es import (
    SETUP_BUTTON_GO_LOGIN,
    SETUP_NOTE_BODY,
    SETUP_NOTE_TITLE,
    SETUP_STEP1_BODY,
    SETUP_STEP1_TITLE,
    SETUP_STEP2_BODY,
    SETUP_STEP2_TITLE,
    SETUP_STEP3_BODY,
    SETUP_STEP3_TITLE,
    SETUP_STEP4_BODY,
    SETUP_STEP4_TITLE,
    SETUP_STEP5_BODY,
    SETUP_STEP5_TITLE,
    SETUP_SUBTITLE,
    SETUP_TITLE,
    SETUP_TOOLTIP_BACK,
)


class SetupPage:
    """
    Guía visual paso a paso para conectar WooDash con WooCommerce.

    No requiere sesión activa — accesible directamente desde el login.
    """

    _STEPS = [
        (1, ft.Icons.LANGUAGE,       ft.Colors.BLUE_600,   SETUP_STEP1_TITLE, SETUP_STEP1_BODY),
        (2, ft.Icons.SETTINGS,       ft.Colors.TEAL_600,   SETUP_STEP2_TITLE, SETUP_STEP2_BODY),
        (3, ft.Icons.VPN_KEY,        ft.Colors.ORANGE_700, SETUP_STEP3_TITLE, SETUP_STEP3_BODY),
        (4, ft.Icons.QR_CODE,        ft.Colors.PURPLE_600, SETUP_STEP4_TITLE, SETUP_STEP4_BODY),
        (5, ft.Icons.WIFI,           ft.Colors.GREEN_600,  SETUP_STEP5_TITLE, SETUP_STEP5_BODY),
    ]

    def render(self, page: ft.Page) -> None:
        """
        Limpia ``page`` y construye todos los controles de la guía.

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
                    spacing=16,
                    expand=True,
                ),
                padding=ft.Padding(left=20, top=20, right=8, bottom=20),
                expand=True,
            )
        )
        page.update()

    def _build_controls(self, page: ft.Page) -> list:
        """Construye la lista de controles de la página de setup."""
        controls = [
            # Cabecera
            ft.Row(
                controls=[
                    ft.Column(
                        controls=[
                            ft.Text(SETUP_TITLE, size=20, weight=ft.FontWeight.BOLD),
                            ft.Text(SETUP_SUBTITLE, size=12, color=ft.Colors.GREY_500),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        tooltip=SETUP_TOOLTIP_BACK,
                        on_click=lambda _: asyncio.create_task(
                            page.push_route("/")
                        ),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Divider(thickness=1),
        ]

        # Pasos
        for number, icon, color, title, body in self._STEPS:
            controls.append(self._build_step(number, icon, color, title, body))

        # Nota importante
        controls.append(self._build_note())

        # Botón ir a conectar
        controls.append(
            ft.Container(
                content=ft.ElevatedButton(
                    SETUP_BUTTON_GO_LOGIN,
                    icon=ft.Icons.WIFI,
                    on_click=lambda _: asyncio.create_task(
                        page.push_route("/")
                    ),
                    style=ft.ButtonStyle(
                        color={ft.ControlState.DEFAULT: "white"},
                        bgcolor={ft.ControlState.DEFAULT: ft.Colors.BLUE_700},
                    ),
                ),
                padding=ft.Padding(top=8, left=0, right=0, bottom=16),
                alignment=ft.alignment.Alignment(0, 0),
            )
        )

        return controls

    def _build_step(
        self,
        number: int,
        icon: str,
        color: str,
        title: str,
        body: str,
    ) -> ft.Container:
        """Construye una tarjeta de paso numerado."""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            # Número del paso en círculo
                            ft.Container(
                                content=ft.Text(
                                    str(number),
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.WHITE,
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                width=28,
                                height=28,
                                bgcolor=color,
                                border_radius=14,
                                alignment=ft.alignment.Alignment(0, 0),
                            ),
                            ft.Icon(icon, color=color, size=18),
                            ft.Text(
                                title,
                                size=15,
                                weight=ft.FontWeight.W_600,
                                color=color,
                                expand=True,
                            ),
                        ],
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Text(
                        body,
                        size=13,
                        color=ft.Colors.GREY_700,
                        no_wrap=False,
                    ),
                ],
                spacing=10,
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

    def _build_note(self) -> ft.Container:
        """Tarjeta de nota importante al final."""
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.ORANGE_700, size=18),
                            ft.Text(
                                SETUP_NOTE_TITLE,
                                size=14,
                                weight=ft.FontWeight.W_600,
                                color=ft.Colors.ORANGE_700,
                            ),
                        ],
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Text(
                        SETUP_NOTE_BODY,
                        size=13,
                        color=ft.Colors.GREY_700,
                        no_wrap=False,
                    ),
                ],
                spacing=8,
            ),
            padding=16,
            bgcolor=ft.Colors.ORANGE_50,
            border_radius=12,
            border=ft.Border(
                left=ft.BorderSide(width=4, color=ft.Colors.ORANGE_700),
            ),
        )
