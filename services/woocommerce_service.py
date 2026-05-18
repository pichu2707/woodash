"""
Servicio de acceso a la API REST de WooCommerce.

Toda la comunicación con WooCommerce pasa por esta capa.
Las páginas y componentes de UI NUNCA instancian `woocommerce.API`
directamente — siempre usan `WooCommerceService`.

Responsabilidades:
- Inicializar y mantener la conexión autenticada con la API.
- Exponer métodos de negocio con nombres claros (get_products, get_orders…).
- Traducir los errores HTTP/red en excepciones tipadas y manejables.
- Mantener los parámetros de cada endpoint en un único lugar.

Esto sigue el patrón Repository/Service: la UI no sabe nada de HTTP,
solo llama a métodos de negocio y recibe datos o excepciones.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from woocommerce import API

if TYPE_CHECKING:
    import flet as ft


# ---------------------------------------------------------------------------
# Excepciones propias del servicio
# ---------------------------------------------------------------------------


class WooConnectionError(Exception):
    """
    Se lanza cuando la conexión inicial con WooCommerce falla.

    Puede deberse a credenciales incorrectas, URL inaccesible o
    respuesta HTTP distinta de 200 en el endpoint de prueba.
    """


class WooRequestError(Exception):
    """
    Se lanza cuando una petición a la API devuelve un código de error HTTP.

    Attributes:
        status_code: Código HTTP devuelto por el servidor.
    """

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


# ---------------------------------------------------------------------------
# Dataclass de credenciales
# ---------------------------------------------------------------------------


@dataclass
class WooCredentials:
    """
    Agrupa las credenciales necesarias para conectar con WooCommerce.

    Attributes:
        url: URL base de la tienda (sin barra final). Ej: ``https://mitienda.com``.
        consumer_key: Consumer Key de la API REST. Formato: ``ck_…``.
        consumer_secret: Consumer Secret de la API REST. Formato: ``cs_…``.
    """

    url: str
    consumer_key: str
    consumer_secret: str

    def to_dict(self) -> dict[str, str]:
        """
        Serializa las credenciales a un diccionario plano.

        Necesario para guardarlas en ``page.shared_preferences``,
        que solo acepta tipos básicos de Python.

        Returns:
            Diccionario con las tres claves: ``url``, ``consumer_key``,
            ``consumer_secret``.
        """
        return {
            "url": self.url,
            "consumer_key": self.consumer_key,
            "consumer_secret": self.consumer_secret,
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> WooCredentials:
        """
        Reconstruye las credenciales desde un diccionario plano.

        Complementario a `to_dict`. Se usa al leer desde
        ``page.shared_preferences``.

        Args:
            data: Diccionario con las claves ``url``, ``consumer_key``
                  y ``consumer_secret``.

        Returns:
            Instancia de `WooCredentials`.
        """
        return cls(
            url=data["url"],
            consumer_key=data["consumer_key"],
            consumer_secret=data["consumer_secret"],
        )


# ---------------------------------------------------------------------------
# Servicio principal
# ---------------------------------------------------------------------------


class WooCommerceService:
    """
    Servicio de acceso a la API REST de WooCommerce v3.

    Encapsula toda la comunicación HTTP con WooCommerce.
    Se instancia una vez en `AppState` y se reutiliza en todas las vistas.

    Attributes:
        credentials: Credenciales de conexión actuales.

    Example:
        service = WooCommerceService.connect(credentials)
        products = service.get_products(per_page=50)
    """

    _API_VERSION = "wc/v3"
    _TEST_ENDPOINT = "products"
    _DEFAULT_PER_PAGE = 100

    def __init__(self, credentials: WooCredentials) -> None:
        """
        Inicializa el cliente HTTP. No realiza ninguna llamada de red.

        Para validar la conexión usa el método de clase `connect`.

        Args:
            credentials: Credenciales de la tienda WooCommerce.
        """
        self.credentials = credentials
        self._api = API(
            url=credentials.url,
            consumer_key=credentials.consumer_key,
            consumer_secret=credentials.consumer_secret,
            version=self._API_VERSION,
        )

    @classmethod
    def connect(cls, credentials: WooCredentials) -> WooCommerceService:
        """
        Crea una instancia validando que las credenciales son correctas.

        Realiza una petición de prueba ``GET /products?per_page=1``.
        Si la respuesta no es 200, lanza `WooConnectionError`.

        Args:
            credentials: Credenciales a validar.

        Returns:
            Instancia de `WooCommerceService` lista para usar.

        Raises:
            WooConnectionError: Si la conexión falla o las credenciales
                son incorrectas.
        """
        service = cls(credentials)
        try:
            response = service._api.get(cls._TEST_ENDPOINT, params={"per_page": 1})
            if response.status_code != 200:
                raise WooConnectionError(
                    f"Credenciales incorrectas o tienda inaccesible (HTTP {response.status_code})"
                )
        except WooConnectionError:
            raise
        except Exception as exc:
            raise WooConnectionError(f"No se pudo conectar: {exc}") from exc
        return service

    # ------------------------------------------------------------------
    # Productos
    # ------------------------------------------------------------------

    def get_products(
        self,
        *,
        per_page: int = _DEFAULT_PER_PAGE,
        date_from: date | None = None,
        date_to: date | None = None,
        parent_id: int | None = None,
        price_min: float | None = None,
        price_max: float | None = None,
        page: ft.Page | None = None,
    ) -> list[dict[str, Any]]:
        """
        Devuelve la lista de productos con filtros opcionales.

        Los filtros de fecha y producto padre se aplican en el servidor
        (parámetros de la API). El filtro de precio se aplica en el cliente
        porque la API de WooCommerce v3 no lo soporta en este endpoint.

        Args:
            per_page: Número máximo de resultados por petición (máx. 100).
            date_from: Fecha de inicio del rango (inclusive). Formato: date.
            date_to: Fecha de fin del rango (inclusive). Formato: date.
            parent_id: ID del producto padre para filtrar variaciones.
                       ``None`` devuelve todos los productos.
            price_min: Precio mínimo (filtrado en cliente). ``None`` sin límite.
            price_max: Precio máximo (filtrado en cliente). ``None`` sin límite.

        Returns:
            Lista de diccionarios con los datos de cada producto.

        Raises:
            WooRequestError: Si la API responde con un código de error HTTP.
        """
        params: dict[str, Any] = {"per_page": per_page}

        if date_from and date_to:
            params["after"] = date_from.strftime("%Y-%m-%dT00:00:00")
            params["before"] = date_to.strftime("%Y-%m-%dT23:59:59")

        if parent_id is not None:
            params["parent"] = parent_id

        try:
            products = self._get("products", params)
        except Exception:
            # Sin red — devolver caché si existe
            if page is not None:
                from services.app_state import AppState

                cached = AppState.load_cache(page, "cache_products")
                if cached:
                    return cached
            raise

        # Guardar en caché
        if page is not None:
            from services.app_state import AppState

            AppState.save_cache(page, "cache_products", products)

        if price_min is not None:
            products = [p for p in products if float(p.get("price") or 0) >= price_min]
        if price_max is not None:
            products = [p for p in products if float(p.get("price") or 0) <= price_max]

        return products

    def get_parent_products(self) -> list[dict[str, Any]]:
        """
        Devuelve únicamente los productos raíz (sin variaciones).

        Usa ``parent=0`` en la API para filtrar solo los productos padre.
        Útil para poblar el dropdown de filtro en `DataPage`.

        Returns:
            Lista de diccionarios con ``id`` y ``name`` de cada producto padre.

        Raises:
            WooRequestError: Si la API responde con un código de error HTTP.
        """
        return self._get("products", {"parent": 0})

    # ------------------------------------------------------------------
    # Pedidos
    # ------------------------------------------------------------------

    def get_orders(
        self,
        *,
        per_page: int = _DEFAULT_PER_PAGE,
        date_from: date | None = None,
        date_to: date | None = None,
        status: str = "completed",
        page: ft.Page | None = None,
    ) -> list[dict[str, Any]]:
        """
        Devuelve la lista de pedidos con filtros opcionales.

        Args:
            per_page: Número máximo de resultados por petición.
            date_from: Fecha de inicio del rango de creación.
            date_to: Fecha de fin del rango de creación.
            status: Estado de los pedidos a consultar.
                    Valores comunes: ``"completed"``, ``"processing"``,
                    ``"pending"``, ``"any"``.

        Returns:
            Lista de diccionarios con los datos de cada pedido.

        Raises:
            WooRequestError: Si la API responde con un código de error HTTP.
        """
        params: dict[str, Any] = {"per_page": per_page, "status": status}

        if date_from and date_to:
            params["after"] = date_from.strftime("%Y-%m-%dT00:00:00")
            params["before"] = date_to.strftime("%Y-%m-%dT23:59:59")

        try:
            orders = self._get("orders", params)
        except Exception:
            if page is not None:
                from services.app_state import AppState

                cached = AppState.load_cache(page, "cache_orders")
                if cached:
                    return cached
            raise

        if page is not None:
            from services.app_state import AppState

            AppState.save_cache(page, "cache_orders", orders)

        return orders

    # ------------------------------------------------------------------
    # Métodos internos
    # ------------------------------------------------------------------

    def _get(self, endpoint: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Ejecuta una petición GET contra la API y valida la respuesta.

        Punto único de salida para todas las peticiones del servicio.
        Traduce los errores HTTP en `WooRequestError` para que las
        páginas no tengan que conocer los códigos HTTP.

        Args:
            endpoint: Endpoint relativo de la API (p. ej. ``"products"``).
            params: Parámetros de query string.

        Returns:
            Lista de diccionarios con la respuesta JSON de la API.

        Raises:
            WooRequestError: Si el código HTTP no es 200.
        """
        response = self._api.get(endpoint, params=params)
        if response.status_code != 200:
            raise WooRequestError(
                f"Error en GET /{endpoint}: HTTP {response.status_code}",
                status_code=response.status_code,
            )
        return response.json()
