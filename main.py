"""
Módulo principal de WooDash.

Punto de entrada de la aplicación. Carga las variables de entorno,
configura la página raíz de Flet, registra los manejadores de navegación
y arranca el router que gestiona las tres vistas principales:
login, datos y analytics.
"""

import flet as ft
from dotenv import load_dotenv

from pages.analytics_page import AnalyticsPage
from pages.data_page import DataPage
from pages.login_page import LoginPage

# Carga las variables de entorno desde .env si existe.
# En producción (build móvil) no hay .env y las variables se configuran
# en el entorno del sistema o se omiten sin error.
load_dotenv()


async def main(page: ft.Page) -> None:
    """
    Configura e inicializa la aplicación WooDash.

    Es el entrypoint que Flet llama al arrancar. Se encarga de:
    - Establecer la configuración visual global de la página.
    - Registrar el manejador de cambio de ruta (``on_route_change``).
    - Registrar el manejador de navegación hacia atrás (``on_view_pop``).
    - Redirigir a la ruta inicial para que la primera vista se cargue.

    Args:
        page: Instancia de ``ft.Page`` que Flet inyecta automáticamente.
              Representa la ventana o pantalla completa de la app.
    """
    page.title = "WooDash"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT

    async def route_change(e: ft.RouteChangeEvent) -> None:
        """
        Manejador de cambio de ruta.

        Se ejecuta cada vez que ``page.go(ruta)`` es llamado en cualquier
        parte de la app. Limpia la pila de vistas y carga la vista
        correspondiente a la ruta activa.

        Rutas soportadas:
            - ``/``          → LoginPage  (autenticación con WooCommerce)
            - ``/data``      → DataPage   (tabla de productos con filtros)
            - ``/analytics`` → AnalyticsPage (gráficos de análisis de ventas)

        Args:
            e: Evento de cambio de ruta emitido por Flet.
        """
        page.views.clear()

        if page.route == "/":
            page.views.append(LoginPage(page))
        elif page.route == "/data":
            page.views.append(DataPage(page))
        elif page.route == "/analytics":
            page.views.append(AnalyticsPage(page))

        page.update()

    async def view_pop(e: ft.ViewPopEvent) -> None:
        """
        Manejador del botón de retroceso (back navigation).

        Elimina la vista superior de la pila y navega a la vista
        que queda en la cima, replicando el comportamiento nativo
        de back en Android e iOS.

        Args:
            e: Evento emitido por Flet cuando el usuario pulsa
               el botón de retroceso del sistema o el AppBar.
        """
        page.views.pop()
        top_view = page.views[-1]
        page.go(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop

    await page.push_route(page.route)


if __name__ == "__main__":
    ft.run(main, view=None, port=8550)
