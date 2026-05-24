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

# Log de emergencia — escribe a /data/local/tmp/ (accesible con adb pull sin root ni debuggable)
# serious_python redirige stderr ANTES de ejecutar main.py, así que stdout/stderr
# ya no llegan a logcat. Usamos un archivo en /data/local/tmp que sí es legible con adb.
def _elog(msg):
    try:
        with open("/data/local/tmp/woodash_debug.log", "a") as _f:
            _f.write(f"[WD] {msg}\n")
    except Exception:
        pass

_elog("main.py TOP")

# Detectar si estamos en Android (serious_python embebido)
_IS_ANDROID_BOOT = (hasattr(sys, 'getandroidapilevel') 
    or os.environ.get('ANDROID_ROOT') is not None
    or os.path.exists('/system/build.prop')
    or os.path.exists('/data/data')
    )

_elog(f"IS_ANDROID={_IS_ANDROID_BOOT} platform={sys.platform}")

# Android SSL fix — DEBE estar antes de cualquier import que use requests/certifi
if _IS_ANDROID_BOOT:
    _dir = os.path.dirname(os.path.abspath(__file__))
    _certs = os.path.join(_dir, "services", "cacert.pem")
    _elog(f"cacert path={_certs} exists={os.path.exists(_certs)}")
    os.environ["SSL_CERT_FILE"] = _certs
    os.environ["REQUESTS_CA_BUNDLE"] = _certs
    _elog("SSL env vars set")


# Importación explícita de certifi para que flet build lo incluya en el bundle Android.
# certifi es dependencia transitiva de requests (via woocommerce) — sin este import
# serious_python no lo detecta y el APK falla con ModuleNotFoundError: certifi.
_elog("importing certifi...")
try:
    import certifi  # noqa: F401
    _elog(f"certifi OK — where={certifi.where()}")
except ImportError as _e:
    _elog(f"certifi ImportError: {_e}")
except Exception as _e:
    _elog(f"certifi ERROR: {type(_e).__name__}: {_e}")


import logging

if _IS_ANDROID_BOOT:
    # En serious_python, stderr no va a logcat con etiqueta propia.
    # Usamos ctypes para llamar a __android_log_write y aparecer en logcat
    # con etiqueta WOODASH. Leer con: adb logcat -s WOODASH
    import ctypes

    class _AndroidLogHandler(logging.Handler):
        _PRIO = {
            logging.DEBUG:    3,  # ANDROID_LOG_DEBUG
            logging.INFO:     4,  # ANDROID_LOG_INFO
            logging.WARNING:  5,  # ANDROID_LOG_WARN
            logging.ERROR:    6,  # ANDROID_LOG_ERROR
            logging.CRITICAL: 7,  # ANDROID_LOG_FATAL
        }
        def __init__(self):
            super().__init__()
            try:
                self._lib = ctypes.cdll.LoadLibrary("liblog.so")
                self._log_fn = self._lib.__android_log_write
                self._log_fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p]
                self._log_fn.restype = ctypes.c_int
                self._ok = True
            except Exception:
                self._ok = False

        def emit(self, record):
            if not self._ok:
                return
            try:
                prio = self._PRIO.get(record.levelno, 4)
                msg = self.format(record).encode('utf-8', errors='replace')
                self._log_fn(prio, b"WOODASH", msg)
            except Exception:
                pass

    _handler = _AndroidLogHandler()
    _handler.setFormatter(logging.Formatter('%(levelname)s %(name)s: %(message)s'))
    logging.root.setLevel(logging.DEBUG)
    logging.root.addHandler(_handler)
else:
    logging.basicConfig(
        level=logging.DEBUG,
        format='[WOODASH] %(message)s',
        handlers=[logging.StreamHandler(sys.stderr)]
    )
log = logging.getLogger("woodash")

log.info(f"main.py started (Android={_IS_ANDROID_BOOT}, platform={sys.platform})")
log.info(f"Python version: {sys.version}")
log.info(f"Working dir: {os.getcwd()}")

try:
    _elog("importing flet...")
    import flet as ft
    _elog("flet OK")
    log.info("flet imported")

    _elog("importing dotenv...")
    from dotenv import load_dotenv
    _elog("dotenv OK")

    _elog("importing pages...")
    from pages.analytics_page import AnalyticsPage
    from pages.dashboard_page import DashboardPage
    from pages.data_page import DataPage
    from pages.gemini_page import GeminiPage
    from pages.help_page import HelpPage
    from pages.login_page import LoginPage
    from pages.orders_page import OrdersPage
    from pages.setup_page import SetupPage
    from services.app_state import AppState
    _elog("ALL IMPORTS OK")
    log.info("ALL IMPORTS OK")

except Exception as e:
    import traceback as _tb
    _msg = f"IMPORT ERROR: {type(e).__name__}: {e}\n{_tb.format_exc()}"
    _elog(_msg)
    log.error(_msg)
    # Relanzar para que el error sea visible en la ErrorScreen de Flet
    raise

# load_dotenv puede no estar definida si el import falló — hacerlo seguro
try:
    load_dotenv()
except NameError:
    _elog("load_dotenv not defined — skipping (import failed above)")
except Exception as e:
    _elog(f"load_dotenv error: {e}")

_DEMO_MODE = os.getenv("WOODASH_DEMO", "").lower() in ("true", "1", "yes")


async def main(page: ft.Page) -> None:
    log.info(f"main() called platform={page.platform}")

    # Fondo blanco fijo para evitar el gris por defecto
    page.bgcolor = ft.Colors.WHITE
    log.info("bgcolor set")

    # Restaurar sesión desde preferencias persistentes
    if not _DEMO_MODE:
        try:
            import asyncio as _asyncio
            await _asyncio.wait_for(AppState.restore_from_preferences(page), timeout=5.0)
            log.info("session restored from preferences")
        except _asyncio.TimeoutError:
            log.warning("restore_from_preferences timed out — starting fresh")
        except Exception as _e:
            log.error(f"restore_from_preferences error: {_e}")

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
                    "DEMO — datos ficticios",
                    size=10,
                    color=ft.Colors.WHITE,
                    text_align=ft.TextAlign.CENTER,
                    weight=ft.FontWeight.W_600,
                ),
                bgcolor=ft.Colors.ORANGE_700,
                padding=ft.Padding(left=8, top=4, right=8, bottom=4),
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
        elif page.route == "/help":
            HelpPage().render(page)
        elif page.route == "/setup":
            SetupPage().render(page)
        elif page.route == "/gemini":
            GeminiPage().render(page)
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
        if _IS_ANDROID_BOOT:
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


if __name__ == "__main__" or _IS_ANDROID_BOOT:
    log.info("Calling _start_app()...")
    _start_app()
    log.info("_start_app() returned")
