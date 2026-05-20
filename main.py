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

import sys
import os

# Detectar si estamos en Android (serious_python embebido)
_IS_ANDROID = hasattr(sys, 'getandroidapilevel') or os.environ.get('ANDROID_ROOT') is not None

# Configurar logging a ARCHIVO en Android (logcat no captura stderr de Python)
import logging
if _IS_ANDROID:
    # En Android, serious_python ejecuta la app con cwd en el directorio privado
    # de la app (/data/user/0/<package>/files/), que sí tiene permisos de escritura.
    # /data/local/tmp pertenece al sistema — las apps NO pueden escribir ahí.
    _app_files_dir = os.getcwd()  # serious_python lo pone en files/ de la app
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
    import os
    log.info("os imported")

    import flet as ft
    log.info("flet imported")

    from dotenv import load_dotenv
    log.info("dotenv imported")

    from pages.analytics_page import AnalyticsPage
    log.info("AnalyticsPage imported")

    from pages.dashboard_page import DashboardPage
    log.info("DashboardPage imported")

    from pages.data_page import DataPage
    log.info("DataPage imported")

    from pages.login_page import LoginPage
    log.info("LoginPage imported")

    from pages.orders_page import OrdersPage
    log.info("OrdersPage imported")

    from services.app_state import AppState
    log.info("AppState imported - ALL IMPORTS OK")

except Exception as e:
    log.error(f"IMPORT ERROR: {type(e).__name__}: {e}")
    import traceback
    log.error(traceback.format_exc())

load_dotenv()

_DEMO_MODE = os.getenv("WOODASH_DEMO", "").lower() in ("true", "1", "yes")


async def main(page: ft.Page) -> None:
    _alog(f"main() called platform={page.platform}")

    if _DEMO_MODE:
        AppState.activate_demo(page)

    _file_picker: ft.FilePicker | None = None
    if not page.platform.is_mobile():
        _file_picker = ft.FilePicker()
        page.overlay.append(_file_picker)

    _demo_landed = False

    async def _load_route() -> None:
        nonlocal _demo_landed
        _alog(f"_load_route() route={page.route}")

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
            _alog("creating LoginPage")
            view = LoginPage(page)
            _alog("LoginPage created OK")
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

        # En Android los controles del View ya tienen parent — no se pueden reutilizar.
        # Llamamos al método build() de la vista para obtener controles frescos.
        if hasattr(view, 'build_content'):
            _alog("using build_content()")
            content = view.build_content(page)
            _alog(f"adding content: {type(content).__name__}")
            page.add(content)
            _alog("content added OK")
        else:
            _alog("using page.views (fallback)")
            page.views.clear()
            page.views.append(view)
            page.update()
        _alog("view rendered")

    async def route_change(e: ft.RouteChangeEvent) -> None:
        """Manejador de cambio de ruta (async)."""
        await _load_route()

    async def view_pop(e: ft.ViewPopEvent) -> None:
        """Manejador del botón de retroceso (async — usa push_route)."""
        if e.view is not None:
            page.views.remove(e.view)
        if page.views:
            top_view = page.views[-1]
            await page.push_route(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop

    # Sistema de navegación para Android
    # page.push_route() dispara route_change desde función anidada — bloquea.
    # Usamos un evento asyncio para navegar desde main().
    _nav_route: list = [None]  # [0] = ruta a navegar, None = sin cambio pendiente

    async def _android_navigate(route: str) -> None:
        """Navega a una ruta limpiando la página y reconstruyendo la UI."""
        _alog(f"navigating to {route}")
        page.controls.clear()
        page.update()
        if route == "/":
            from pages.login_page import _build_android_login
            _build_android_login(page)
        elif route == "/dashboard":
            from pages.dashboard_page import _build_android_dashboard
            _build_android_dashboard(page)
        elif route == "/orders":
            from pages.orders_page import _build_android_orders
            _build_android_orders(page)
        elif route == "/analytics":
            from pages.analytics_page import _build_android_analytics
            _build_android_analytics(page)
        elif route == "/data":
            from pages.data_page import _build_android_data
            _build_android_data(page)
        _alog(f"navigation to {route} done")

    # Guardar el navegador en page para que las páginas puedan usarlo
    page.data = {"navigate": _android_navigate}

    # En Android: construir UI sin instanciar ft.View
    _alog("building Android UI directly")
    from pages.login_page import _build_android_login
    _build_android_login(page)
    _alog("Android UI built")


def _alog(msg: str) -> None:
    """Log directo a Android logcat via liblog."""
    try:
        import ctypes
        _liblog = ctypes.cdll.LoadLibrary("liblog.so")
        _liblog.__android_log_write(3, b"WOODASH", str(msg).encode())
    except Exception:
        pass


def _start_app() -> None:
    """Arranca la aplicación Flet según la plataforma."""
    log.info("_start_app() called")
    _alog(f"_start_app called, IS_ANDROID={_IS_ANDROID}")
    _alog(f"FLET_SERVER_UDS_PATH={os.getenv('FLET_SERVER_UDS_PATH')}")

    try:
        if _IS_ANDROID:
            # En Android (APK), Flet maneja el view internamente
            log.info("Starting Flet for Android...")
            _port = os.getenv('FLET_SERVER_PORT')
            _alog(f"calling ft.app(main) port={_port}")
            try:
                ft.app(main)
                _alog("ft.app returned OK")
            except Exception as _fe:
                _alog(f"ft.app EXCEPTION: {type(_fe).__name__}: {_fe}")
        else:
            # En web/desktop, abrir en navegador
            log.info("Starting Flet for desktop/web...")
            ft.app(main, view=ft.AppView.WEB_BROWSER, port=8888, assets_dir="assets")
    except NameError as e:
        log.error(f"Flet not imported correctly: {e}")
    except Exception as e:
        log.error(f"Error starting Flet app: {type(e).__name__}: {e}")
        import traceback
        log.error(traceback.format_exc())


# En Android, serious_python ejecuta el módulo sin __name__ == "__main__"
# Flet espera que ft.app() se llame al importar el módulo
if __name__ == "__main__" or _IS_ANDROID:
    log.info("Calling _start_app()...")
    _start_app()
    log.info("_start_app() returned")
