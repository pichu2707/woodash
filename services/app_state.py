"""
Estado global en memoria de la sesión de WooDash.

``AppState`` es la única fuente de verdad para el estado volátil de la app:
qué servicio de WooCommerce está activo y qué credenciales se usaron.

Vive en ``page.session.store`` (key-value en memoria, por sesión) bajo
la clave ``"app_state"``, de forma que todas las vistas comparten el mismo
objeto sin reconstruir la conexión en cada navegación.

Arquitectura de estado en WooDash:
    - ``page.shared_preferences`` → PERSISTENTE entre sesiones, async,
      solo tipos básicos (str/int/float/bool/list[str]).
      Se usa para las credenciales (3 claves separadas) y la URL guardada.
    - ``page.session.store``      → VOLÁTIL en memoria, síncrono.
      Se usa para el objeto ``AppState`` (servicio ya instanciado).

IMPORTANTE: En Flet 0.85 ``page.shared_preferences.get/set/remove``
son métodos **async** y deben ser awaited desde un contexto async.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import flet as ft

from services.commerce_connector import CommerceConnector, CommerceCredentials
from services.woocommerce_service import WooCommerceService, WooCredentials

_SESSION_KEY = "app_state"

# Claves en shared_preferences — tipos básicos (str)
_PREF_URL = "wc_url"
_PREF_KEY = "wc_consumer_key"
_PREF_SECRET = "wc_consumer_secret"


@dataclass
class AppState:
    """
    Estado global en memoria de la sesión activa.

    Almacena el servicio de WooCommerce ya instanciado y autenticado.
    Las credenciales se persisten en ``shared_preferences`` de forma
    async (llamar a ``save_credentials`` / ``clear_credentials``).

    Attributes:
        service:     Instancia activa de ``WooCommerceService``, o ``None``.
        credentials: Credenciales en uso, o ``None`` si no hay sesión.
    """

    service: CommerceConnector | None = field(default=None)
    credentials: CommerceCredentials | None = field(default=None)
    is_demo: bool = field(default=False)

    @property
    def is_authenticated(self) -> bool:
        """``True`` si hay servicio instanciado activo (real o demo)."""
        return self.service is not None

    @classmethod
    def activate_demo(cls, page: ft.Page) -> AppState:
        """
        Activa el modo demo: instancia ``DemoService`` y lo registra en sesión.

        Llama a esto desde ``main`` cuando ``WOODASH_DEMO=true``.
        Las páginas reciben el ``DemoService`` exactamente igual que el real.

        Args:
            page: Instancia de ``ft.Page``.

        Returns:
            ``AppState`` con el servicio de demo activo.
        """
        from services.demo_service import DemoService

        demo = DemoService()
        state = cls(
            service=demo,  # type: ignore[arg-type]
            credentials=demo.credentials,
            is_demo=True,
        )
        page.session.store.set(_SESSION_KEY, state)
        return state

    # ------------------------------------------------------------------
    # Fábrica — leer/escribir en page.session.store (síncrono)
    # ------------------------------------------------------------------

    @classmethod
    def from_page(cls, page: ft.Page) -> AppState:
        """
        Obtiene el ``AppState`` de la sesión o crea uno vacío.

        Usa ``page.session.store`` (síncrono). Si no existe, crea uno
        vacío — las credenciales se restauran de forma async en
        ``restore_from_preferences``, que debe llamarse desde un
        contexto async antes de llegar aquí.

        Args:
            page: Instancia de ``ft.Page``.

        Returns:
            Instancia de ``AppState`` asociada a la sesión.
        """
        state: AppState | None = page.session.store.get(_SESSION_KEY)
        if state is None:
            state = cls()
            page.session.store.set(_SESSION_KEY, state)
        return state

    def save_to_session(self, page: ft.Page) -> None:
        """Persiste el estado en ``page.session.store``."""
        page.session.store.set(_SESSION_KEY, self)

    # ------------------------------------------------------------------
    # Autenticación — parte síncrona (sesión en memoria)
    # ------------------------------------------------------------------

    def set_service(self, service: CommerceConnector, page: ft.Page) -> None:
        """
        Registra el servicio en memoria y actualiza la sesión.

        La persistencia de credenciales en ``shared_preferences`` (async)
        se hace por separado en ``save_credentials``.

        Args:
            service: Instancia de ``WooCommerceService`` ya validada.
            page: Instancia de ``ft.Page`` para ``session.store``.
        """
        self.service = service
        self.credentials = service.credentials
        self.save_to_session(page)

    def clear_service(self, page: ft.Page) -> None:
        """Limpia el servicio de memoria."""
        self.service = None
        self.credentials = None
        self.save_to_session(page)

    # ------------------------------------------------------------------
    # Credenciales — async (shared_preferences)
    # ------------------------------------------------------------------

    async def authenticate(self, service: WooCommerceService, page: ft.Page) -> None:
        """
        Registra la sesión en memoria Y persiste las credenciales.

        Args:
            service: Servicio WooCommerce ya validado.
            page: Instancia de ``ft.Page``.
        """
        self.set_service(service, page)
        await self.save_credentials(page)

    async def save_credentials(self, page: ft.Page) -> None:
        """
        Persiste las credenciales en ``shared_preferences`` (async).

        Guarda URL, consumer key y consumer secret como tres claves
        separadas porque ``shared_preferences`` solo acepta tipos básicos.

        Args:
            page: Instancia de ``ft.Page``.
        """
        if self.credentials is None:
            return

        if not isinstance(self.credentials, WooCredentials):
            raise TypeError("Only WooCommerce credentials can be persisted")

        await page.shared_preferences.set(_PREF_URL, self.credentials.url)
        await page.shared_preferences.set(_PREF_KEY, self.credentials.consumer_key)
        await page.shared_preferences.set(_PREF_SECRET, self.credentials.consumer_secret)

    async def logout(self, page: ft.Page) -> None:
        """
        Cierra la sesión y elimina las credenciales persistidas.

        Args:
            page: Instancia de ``ft.Page``.
        """
        self.clear_service(page)
        await page.shared_preferences.remove(_PREF_URL)
        await page.shared_preferences.remove(_PREF_KEY)
        await page.shared_preferences.remove(_PREF_SECRET)

    @classmethod
    async def restore_from_preferences(cls, page: ft.Page) -> AppState:
        """
        Recupera credenciales de ``shared_preferences`` y reconstruye el servicio.

        Debe llamarse en el arranque (``main``) antes de cargar la primera vista,
        para que ``AppState.from_page`` encuentre el estado ya restaurado.
        Si no hay credenciales o falla la red, devuelve un estado vacío.

        Args:
            page: Instancia de ``ft.Page``.

        Returns:
            Instancia de ``AppState`` con servicio activo o vacío.
        """
        state = cls()
        try:
            url = await page.shared_preferences.get(_PREF_URL)
            key = await page.shared_preferences.get(_PREF_KEY)
            secret = await page.shared_preferences.get(_PREF_SECRET)

            if url and key and secret:
                credentials = WooCredentials(url=url, consumer_key=key, consumer_secret=secret)
                # Reconstruye sin validar red (no llama a .connect())
                state.service = WooCommerceService(credentials)
                state.credentials = credentials
        except Exception:
            pass  # Sin red o credenciales caducadas — arrancar limpio

        page.session.store.set(_SESSION_KEY, state)
        return state

    # ------------------------------------------------------------------
    # Caché offline (3.5) — async
    # ------------------------------------------------------------------

    @staticmethod
    async def save_cache(page: ft.Page, key: str, data: list) -> None:
        """
        Guarda la última respuesta de la API en ``shared_preferences``.

        Solo los primeros 50 items para no exceder el límite de almacenamiento.
        Los valores se serializan como lista de strings JSON.

        Args:
            page: Instancia de ``ft.Page``.
            key:  Clave: ``"cache_products"`` o ``"cache_orders"``.
            data: Lista de dicts devuelta por la API.
        """
        import json

        try:
            serialized = [json.dumps(item) for item in data[:50]]
            await page.shared_preferences.set(key, serialized)
        except Exception:
            pass

    @staticmethod
    async def load_cache(page: ft.Page, key: str) -> list:
        """
        Recupera los últimos datos guardados de la caché.

        Returns:
            Lista de dicts si existe la caché, lista vacía si no.
        """
        import json

        try:
            raw = await page.shared_preferences.get(key)
            if isinstance(raw, list):
                return [json.loads(item) for item in raw]
        except Exception:
            pass
        return []
