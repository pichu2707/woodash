"""
Módulo principal de WooDash.

Punto de entrada de la aplicación. Carga las variables de entorno,
configura la página raíz de Flet y arranca el router.

Sistema de routing unificado
-----------------------------
Todas las páginas exponen ``build_content(page)`` que devuelve un
``ft.Container`` fresh con todos los controles. ``main.py`` usa ese
método tanto en web/desktop como en Android APK, eliminando el doble
sistema de routing que existía anteriormente.

Modo demo
---------
Para explorar la app con datos ficticios sin necesidad de una tienda real::

    WOODASH_DEMO=true uv run python main.py

O añadir ``WOODASH_DEMO=true`` al archivo ``.env``.
En modo demo la app salta directamente al dashboard sin pedir credenciales.
"""

import sys
import os

# Detectar si estamos en Android (serious_python embebido)
_IS_ANDROID = hasattr(sys, 'getandroidapilevel') or os.environ.get('ANDROID_ROOT') is not None

# Configurar logging a ARCHIVO en Android (logcat no captura stderr de Python)
import logging
if _IS_ANDROID:
    # En Android, serious_python ejecuta la app con cwd en el directorio privado
    # de la app (/data/user/0/<package>/files/), que sí tiene permisos de escritura.
    _app_files_dir = os.getcwd()
    _log_path = os.path.join(_app_files_dir, 'woodash.log')
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s [WOODASH] %(message)s',
        handlers=[logging.FileHandler(_log_path, mode='w')]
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

    # --- Restaurar sesión desde preferencias persistentes ---
    if not _DEMO_MODE:
        await AppState.restore_from_preferences(page)
        log.info("session restored from preferences")

    if _DEMO_MODE:
        AppState.activate_demo(page)
        log.info("demo mode activated")

    # FilePicker solo en no-mobile (no disponible en viewer móvil)
    _file_picker: ft.FilePicker | None = None
    if not page.platform.is_mobile():
        _file_picker = ft.FilePicker()
        page.overlay.append(_file_picker)

    _demo_landed = False

    async def _load_route() -> None:
        nonlocal _demo_landed
        log.info(f"_load_route() route={page.route}")

        # En demo mode, la primera carga SIEMPRE va al dashboard
        if _DEMO_MODE and not _demo_landed:
            _demo_landed = True
            page.route = "/dashboard"

        # Construir la vista según la ruta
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

        # Sistema de routing unificado:
        # build_content() devuelve un Container fresh que funciona en Android APK
        # y en web/desktop sin duplicar código.
        page.controls.clear()
        content = view.build_content(page)

        if demo_banner:
            page.add(demo_banner)

        page.add(content)
        log.info(f"view rendered: {type(view).__name__}")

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
