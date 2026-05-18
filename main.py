"""
Módulo principal de WooDash.

Punto de entrada de la aplicación. Carga las variables de entorno,
configura la página raíz de Flet y arranca el router.

Modo demo
---------
Para explorar la app con datos ficticios sin necesidad de una tienda real::

    WOODASH_DEMO=true uv run python main.py

O añadir ``WOODASH_DEMO=true`` al archivo ``.env``.
En modo demo la app salta directamente al dashboard sin pedir credenciales.
"""

import os

import flet as ft
from dotenv import load_dotenv

from pages.analytics_page import AnalyticsPage
from pages.dashboard_page import DashboardPage
from pages.data_page import DataPage
from pages.login_page import LoginPage
from pages.orders_page import OrdersPage
from services.app_state import AppState

load_dotenv()

_DEMO_MODE = os.getenv("WOODASH_DEMO", "").lower() in ("true", "1", "yes")


async def main(page: ft.Page) -> None:
    page.title = "WooDash" + (" — DEMO" if _DEMO_MODE else "")
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT

    if _DEMO_MODE:
        AppState.activate_demo(page)

    # FilePicker global — solo en desktop/web. En el viewer móvil de Flet
    # (flet run --android) no está soportado y se renderiza como
    # "Unknown control", por lo que lo omitimos en mobile.
    _file_picker: ft.FilePicker | None = None
    if not page.platform.is_mobile():
        _file_picker = ft.FilePicker()
        page.overlay.append(_file_picker)

    _demo_landed = False

    def _load_route() -> None:
        nonlocal _demo_landed

        # En demo mode, la primera carga SIEMPRE va al dashboard,
        # incluso si Flet restaura un hash viejo del browser
        if _DEMO_MODE and not _demo_landed:
            _demo_landed = True
            page.route = "/dashboard"

        page.views.clear()

        # Banner de demo visible en todas las vistas
        demo_banner = (
            ft.Container(
                content=ft.Text(
                    "⚠️  MODO DEMO — datos ficticios, sin conexión real",
                    size=12,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                ),
                bgcolor=ft.Colors.ORANGE_700,
                padding=ft.Padding(left=8, top=8, right=8, bottom=8),
                expand=True,
            )
            if _DEMO_MODE
            else None
        )

        if page.route == "/":
            view = LoginPage(page)
        elif page.route == "/dashboard":
            view = DashboardPage(page)
        elif page.route == "/data":
            view = DataPage(page, file_picker=_file_picker)
        elif page.route == "/analytics":
            view = AnalyticsPage(page)
        elif page.route == "/orders":
            view = OrdersPage(page)
        else:
            view = LoginPage(page)

        if demo_banner:
            view.controls.insert(0, demo_banner)

        page.views.append(view)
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

    # Cargar la vista inicial
    _load_route()


if __name__ == "__main__":
    import sys

    # En web/desktop se arranca con el browser; en móvil (APK/IPA) Flet
    # ignora el argumento `view` — el entrypoint es el mismo binario.
    _view = ft.AppView.WEB_BROWSER if sys.platform != "android" else None
    ft.run(main, view=_view, port=8888, assets_dir="assets")
