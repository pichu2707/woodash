"""
Módulo principal de WooDash.

Punto de entrada de la aplicación. Carga las variables de entorno,
configura la página raíz de Flet y arranca el router.

Routing unificado
-----------------
Todas las páginas exponen ``render(page)`` que construye los controles
directamente sobre ``page`` con ``page.controls.clear()`` + ``page.add()``.
Este patrón funciona en web, desktop y Android APK sin duplicar código.

La causa del cambio: ``ft.View`` en Flet 0.85.1 registra sus controles
internamente al instanciarse. Si se intenta moverlos a ``page`` (fuera
del sistema ``page.views``), Flet los ignora silenciosamente y renderiza
una pantalla gris. La solución es no heredar de ``ft.View`` y construir
los controles directamente sobre ``page``.

Modo demo
---------
Para explorar la app con datos ficticios sin necesidad de una tienda real::

    WOODASH_DEMO=true uv run python main.py

O añadir ``WOODASH_DEMO=true`` al archivo ``.env``.
En modo demo la app salta directamente al dashboard sin pedir credenciales.
"""

import sys
import os

# Importación explícita de certifi para que flet build lo incluya en el bundle Android.
# certifi es dependencia transitiva de requests (via woocommerce) — sin este import
# serious_python no lo detecta y el APK falla con ModuleNotFoundError: certifi.
try:
    import certifi  # noqa: F401
except ImportError:
    pass

# Detectar si estamos en Android (serious_python embebido)
_IS_ANDROID = hasattr(sys, 'getandroidapilevel') or os.environ.get('ANDROID_ROOT') is not None

import logging
if _IS_ANDROID:
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s [WOODASH] %(message)s',
        handlers=[logging.StreamHandler(sys.stderr)]
    )
else:
    logging.basicConfig(
        level=logging.DEBUG,
        format='[WOODASH] %(message)s',
        handlers=[logging.StreamHandler(sys.stderr)]
    )
log = logging.getLogger("woodash")

log.info(f"main.py started (Android={_IS_ANDROID}, platform={sys.platform})")
log.info(f"Python version: {sys.version}")
log.info(f"Working dir: {os.getcwd()}")

try:
    import flet as ft
    log.info("flet imported")

    from dotenv import load_dotenv
    log.info("dotenv imported")

    from pages.analytics_page import AnalyticsPage
    from pages.dashboard_page import DashboardPage
    from pages.data_page import DataPage
    from pages.login_page import LoginPage
    from pages.orders_page import OrdersPage
    from services.app_state import AppState
    log.info("ALL IMPORTS OK")

except Exception as e:
    log.error(f"IMPORT ERROR: {type(e).__name__}: {e}")
    import traceback
    log.error(traceback.format_exc())

load_dotenv()

_DEMO_MODE = os.getenv("WOODASH_DEMO", "").lower() in ("true", "1", "yes")


async def main(page: ft.Page) -> None:
    log.info(f"main() called platform={page.platform}")

    # Fondo blanco fijo para evitar el gris por defecto
    page.bgcolor = ft.Colors.WHITE

    # Restaurar sesión desde preferencias persistentes
    if not _DEMO_MODE:
        await AppState.restore_from_preferences(page)
        log.info("session restored from preferences")

    if _DEMO_MODE:
        AppState.activate_demo(page)
        log.info("demo mode activated")

    # FilePicker en Flet 0.85.1 hereda de Service — se registra en page.services
    # Solo disponible en desktop/web — no en el viewer móvil
    _file_picker: ft.FilePicker | None = None
    if not page.platform.is_mobile():
        _file_picker = ft.FilePicker()
        page.services.append(_file_picker)

    _demo_landed = False

    async def _load_route() -> None:
        nonlocal _demo_landed
        log.info(f"_load_route() route={page.route}")

        # En demo mode, la primera carga SIEMPRE va al dashboard
        if _DEMO_MODE and not _demo_landed:
            _demo_landed = True
            page.route = "/dashboard"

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

        # Cada página hace page.controls.clear() + page.add() internamente.
        # El banner de demo se inyecta DESPUÉS del render() de la página,
        # insertándolo al inicio de page.controls sin limpiar lo que ya hay.
        if page.route == "/":
            LoginPage().render(page)
        elif page.route == "/dashboard":
            DashboardPage().render(page)
        elif page.route == "/data":
            DataPage(file_picker=_file_picker).render(page)
        elif page.route == "/analytics":
            AnalyticsPage().render(page)
        elif page.route == "/orders":
            OrdersPage().render(page)
        else:
            LoginPage().render(page)

        # Insertar el banner de demo al inicio, tras el render de la página
        if demo_banner:
            page.controls.insert(0, demo_banner)
            page.update()

        log.info(f"view rendered: route={page.route}")

    async def route_change(e: ft.RouteChangeEvent) -> None:
        await _load_route()

    async def view_pop(e: ft.ViewPopEvent) -> None:
        """Botón atrás — navega al dashboard como fallback."""
        await page.push_route("/dashboard")

    page.on_route_change = route_change
    page.on_view_pop = view_pop

    # Carga inicial
    await _load_route()


def _start_app() -> None:
    """Arranca la aplicación Flet según la plataforma."""
    log.info("_start_app() called")

    try:
        if _IS_ANDROID:
            log.info("Starting Flet for Android...")
            try:
                ft.app(main)
            except Exception as _fe:
                log.error(f"ft.app EXCEPTION: {type(_fe).__name__}: {_fe}")
        else:
            log.info("Starting Flet for desktop/web...")
            ft.app(main, view=ft.AppView.WEB_BROWSER, port=8888, assets_dir="assets")
    except NameError as e:
        log.error(f"Flet not imported correctly: {e}")
    except Exception as e:
        log.error(f"Error starting Flet app: {type(e).__name__}: {e}")
        import traceback
        log.error(traceback.format_exc())


if __name__ == "__main__" or _IS_ANDROID:
    log.info("Calling _start_app()...")
    _start_app()
    log.info("_start_app() returned")
