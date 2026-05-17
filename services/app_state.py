"""
Estado global en memoria de la sesión de WooDash.

`AppState` es la única fuente de verdad para el estado volátil de la app:
qué servicio de WooCommerce está activo y qué credenciales se usaron.

Vive en `page.session` (un dict propio de Flet por sesión de usuario)
bajo la clave ``"app_state"``, de forma que todas las vistas comparten
el mismo objeto sin tener que reconstuir la conexión en cada navegación.

Arquitectura de estado en WooDash:
    - `page.shared_preferences` → estado PERSISTENTE entre sesiones (credenciales)
    - `AppState` en `page.session` → estado VOLÁTIL en memoria (servicio activo)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import flet as ft

from services.woocommerce_service import WooCommerceService, WooCredentials

_SESSION_KEY = "app_state"


@dataclass
class AppState:
    """
    Estado global en memoria de la sesión activa.

    Almacena el servicio de WooCommerce ya instanciado y autenticado,
    evitando que cada página tenga que reconstruir la conexión desde
    `shared_preferences` en cada navegación.

    Attributes:
        service: Instancia activa de `WooCommerceService`, o ``None``
                 si el usuario todavía no se ha autenticado.
        credentials: Credenciales en uso, o ``None`` si no hay sesión.

    Example:
        state = AppState.from_page(page)
        if state.is_authenticated:
            products = state.service.get_products()
        else:
            page.go("/")
    """

    service: WooCommerceService | None = field(default=None)
    credentials: WooCredentials | None = field(default=None)

    @property
    def is_authenticated(self) -> bool:
        """
        Indica si hay una sesión autenticada activa.

        Returns:
            ``True`` si `service` está inicializado, ``False`` en caso contrario.
        """
        return self.service is not None

    # ------------------------------------------------------------------
    # Fábrica — leer/escribir en page.session
    # ------------------------------------------------------------------

    @classmethod
    def from_page(cls, page: ft.Page) -> "AppState":
        """
        Obtiene el `AppState` de la sesión actual o crea uno vacío.

        Usa `page.session` como almacén efímero por sesión de usuario.
        Si no existe todavía, lo crea e intenta recuperar la sesión
        anterior desde `page.shared_preferences`.

        Args:
            page: Instancia de `ft.Page` de la vista que solicita el estado.

        Returns:
            Instancia de `AppState` asociada a la sesión actual.
        """
        state: AppState | None = page.session.get(_SESSION_KEY)
        if state is None:
            state = cls()
            state._try_restore_from_preferences(page)
            page.session.set(_SESSION_KEY, state)
        return state

    def save_to_page(self, page: ft.Page) -> None:
        """
        Persiste el estado actualizado en la sesión de la página.

        Llamar a este método después de modificar `service` o `credentials`
        garantiza que el objeto actualizado esté disponible en todas las vistas.

        Args:
            page: Instancia de `ft.Page` donde se guarda el estado.
        """
        page.session.set(_SESSION_KEY, self)

    # ------------------------------------------------------------------
    # Autenticación
    # ------------------------------------------------------------------

    def authenticate(self, service: WooCommerceService, page: ft.Page) -> None:
        """
        Registra una sesión autenticada y la persiste.

        Guarda el servicio en memoria y las credenciales tanto en
        `shared_preferences` (persistencia entre sesiones) como en
        la sesión actual.

        Args:
            service: Instancia de `WooCommerceService` ya validada.
            page: Instancia de `ft.Page` para acceder a `shared_preferences`.
        """
        self.service = service
        self.credentials = service.credentials
        page.shared_preferences.set(
            "wc_credentials", service.credentials.to_dict()
        )
        self.save_to_page(page)

    def logout(self, page: ft.Page) -> None:
        """
        Cierra la sesión y elimina las credenciales persistidas.

        Limpia tanto el estado en memoria como las credenciales guardadas
        en `shared_preferences`.

        Args:
            page: Instancia de `ft.Page` para limpiar `shared_preferences`.
        """
        self.service = None
        self.credentials = None
        page.shared_preferences.remove("wc_credentials")
        self.save_to_page(page)

    # ------------------------------------------------------------------
    # Métodos internos
    # ------------------------------------------------------------------

    def _try_restore_from_preferences(self, page: ft.Page) -> None:
        """
        Intenta reconstruir la sesión desde las credenciales persistidas.

        Si `shared_preferences` contiene credenciales guardadas de una
        sesión anterior, reconstruye el servicio silenciosamente.
        Si falla (red, credenciales caducadas…) deja el estado vacío
        sin interrumpir el arranque de la app.

        Args:
            page: Instancia de `ft.Page` para leer `shared_preferences`.
        """
        try:
            data = page.shared_preferences.get("wc_credentials")
            if data:
                credentials = WooCredentials.from_dict(data)
                self.service = WooCommerceService(credentials)
                self.credentials = credentials
        except Exception:
            # Credenciales inválidas o red sin conexión — arrancar limpio
            self.service = None
            self.credentials = None
