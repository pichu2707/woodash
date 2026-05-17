"""
Módulo principal de WooDash.

Punto de entrada de la aplicación. Carga las variables de entorno,
configura la página raíz de Flet y arranca el router.
"""

import asyncio

import flet as ft
from dotenv import load_dotenv

from pages.analytics_page import AnalyticsPage
from pages.dashboard_page import DashboardPage
from pages.data_page import DataPage
from pages.login_page import LoginPage
from services.app_state import AppState

load_dotenv()


async def main(page: ft.Page) -> None:
    """
    Configura e inicializa la aplicación WooDash.

    Es async porque restaura credenciales desde ``shared_preferences``
    (API async de Flet 0.85) antes de cargar la primera vista.

    Args:
        page: Instancia de ``ft.Page`` inyectada por Flet.
    """
    page.title = "WooDash"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT

    # Restaurar sesión previa desde shared_preferences (async obligatorio)
    await AppState.restore_from_preferences(page)

    def _load_route() -> None:
        """Carga la vista correspondiente a la ruta activa."""
        page.views.clear()

        if page.route == "/":
            page.views.append(LoginPage(page))
        elif page.route == "/dashboard":
            page.views.append(DashboardPage(page))
        elif page.route == "/data":
            page.views.append(DataPage(page))
        elif page.route == "/analytics":
            page.views.append(AnalyticsPage(page))

        page.update()

    def route_change(e: ft.RouteChangeEvent) -> None:
        """Manejador de cambio de ruta (síncrono)."""
        _load_route()

    async def view_pop(e: ft.ViewPopEvent) -> None:
        """Manejador del botón de retroceso (async — usa push_route)."""
        if e.view is not None:
            page.views.remove(e.view)
        if page.views:
            top_view = page.views[-1]
            await page.push_route(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop

    _load_route()


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8888)
