"""
Tests unitarios para WooCommerceService.

Cubre:
- connect(): conexión exitosa, credenciales inválidas, error de red.
- get_products(): parámetros enviados, filtro de precio client-side.
- get_orders(): parámetros enviados, filtro de fechas.

Estrategia: mock de ``woocommerce.API`` para no hacer llamadas reales.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from services.woocommerce_service import (
    WooCommerceService,
    WooConnectionError,
    WooCredentials,
    WooRequestError,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mock_response(status_code: int, data: list | dict) -> MagicMock:
    """Crea un objeto response simulado con status_code y json()."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = data
    return resp


# ---------------------------------------------------------------------------
# WooCredentials
# ---------------------------------------------------------------------------


class TestWooCredentials:
    def test_to_dict_round_trip(self, woo_credentials: WooCredentials) -> None:
        """to_dict y from_dict son operaciones inversas."""
        d = woo_credentials.to_dict()
        restored = WooCredentials.from_dict(d)
        assert restored == woo_credentials

    def test_to_dict_keys(self, woo_credentials: WooCredentials) -> None:
        """to_dict devuelve exactamente las tres claves esperadas."""
        d = woo_credentials.to_dict()
        assert set(d.keys()) == {"url", "consumer_key", "consumer_secret"}

    def test_from_dict_preserves_values(self, woo_credentials: WooCredentials) -> None:
        """from_dict asigna los valores correctamente."""
        d = {"url": "https://t.com", "consumer_key": "ck_x", "consumer_secret": "cs_y"}
        creds = WooCredentials.from_dict(d)
        assert creds.url == "https://t.com"
        assert creds.consumer_key == "ck_x"
        assert creds.consumer_secret == "cs_y"


# ---------------------------------------------------------------------------
# WooCommerceService.connect
# ---------------------------------------------------------------------------


class TestConnect:
    def test_connect_success(self, woo_credentials: WooCredentials) -> None:
        """connect() devuelve una instancia válida si la API responde 200."""
        with patch("services.woocommerce_service.API") as MockAPI:
            MockAPI.return_value.get.return_value = _mock_response(200, [])
            service = WooCommerceService.connect(woo_credentials)
        assert isinstance(service, WooCommerceService)
        assert service.credentials == woo_credentials

    def test_connect_invalid_credentials(self, woo_credentials: WooCredentials) -> None:
        """connect() lanza WooConnectionError si la API responde 401."""
        with patch("services.woocommerce_service.API") as MockAPI:
            MockAPI.return_value.get.return_value = _mock_response(401, {})
            with pytest.raises(WooConnectionError, match="HTTP 401"):
                WooCommerceService.connect(woo_credentials)

    def test_connect_network_error(self, woo_credentials: WooCredentials) -> None:
        """connect() lanza WooConnectionError si hay error de red."""
        with patch("services.woocommerce_service.API") as MockAPI:
            MockAPI.return_value.get.side_effect = ConnectionError("timeout")
            with pytest.raises(WooConnectionError, match="No se pudo conectar"):
                WooCommerceService.connect(woo_credentials)

    def test_connect_500_error(self, woo_credentials: WooCredentials) -> None:
        """connect() lanza WooConnectionError si el servidor responde 500."""
        with patch("services.woocommerce_service.API") as MockAPI:
            MockAPI.return_value.get.return_value = _mock_response(500, {})
            with pytest.raises(WooConnectionError):
                WooCommerceService.connect(woo_credentials)


# ---------------------------------------------------------------------------
# WooCommerceService.get_products
# ---------------------------------------------------------------------------


class TestGetProducts:
    @pytest.fixture
    def service(self, woo_credentials: WooCredentials) -> WooCommerceService:
        """Instancia de servicio con API mockeada."""
        with patch("services.woocommerce_service.API"):
            return WooCommerceService(woo_credentials)

    def test_returns_products_list(
        self, service: WooCommerceService, sample_products: list[dict]
    ) -> None:
        """get_products devuelve la lista que devuelve la API."""
        service._api.get.return_value = _mock_response(200, sample_products)
        result = service.get_products()
        assert result == sample_products

    def test_per_page_param(self, service: WooCommerceService) -> None:
        """get_products pasa el parámetro per_page a la API."""
        service._api.get.return_value = _mock_response(200, [])
        service.get_products(per_page=50)
        call_params = service._api.get.call_args[1]["params"]
        assert call_params["per_page"] == 50

    def test_date_range_params(self, service: WooCommerceService) -> None:
        """get_products incluye after/before cuando se dan fechas."""
        service._api.get.return_value = _mock_response(200, [])
        service.get_products(
            date_from=date(2026, 1, 1),
            date_to=date(2026, 1, 31),
        )
        call_params = service._api.get.call_args[1]["params"]
        assert call_params["after"] == "2026-01-01T00:00:00"
        assert call_params["before"] == "2026-01-31T23:59:59"

    def test_no_date_range_no_params(self, service: WooCommerceService) -> None:
        """get_products no incluye after/before si no se dan fechas."""
        service._api.get.return_value = _mock_response(200, [])
        service.get_products()
        call_params = service._api.get.call_args[1]["params"]
        assert "after" not in call_params
        assert "before" not in call_params

    def test_parent_id_param(self, service: WooCommerceService) -> None:
        """get_products pasa parent cuando se especifica parent_id."""
        service._api.get.return_value = _mock_response(200, [])
        service.get_products(parent_id=101)
        call_params = service._api.get.call_args[1]["params"]
        assert call_params["parent"] == 101

    def test_price_min_filter_client_side(
        self, service: WooCommerceService, sample_products: list[dict]
    ) -> None:
        """price_min se aplica en cliente — filtra los productos con precio menor."""
        service._api.get.return_value = _mock_response(200, sample_products)
        result = service.get_products(price_min=30.0)
        assert all(float(p["price"]) >= 30.0 for p in result)
        assert len(result) < len(sample_products)

    def test_price_max_filter_client_side(
        self, service: WooCommerceService, sample_products: list[dict]
    ) -> None:
        """price_max se aplica en cliente — filtra los productos con precio mayor."""
        service._api.get.return_value = _mock_response(200, sample_products)
        result = service.get_products(price_max=25.0)
        assert all(float(p["price"]) <= 25.0 for p in result)

    def test_price_range_combined(
        self, service: WooCommerceService, sample_products: list[dict]
    ) -> None:
        """price_min y price_max combinados aplican ambos filtros."""
        service._api.get.return_value = _mock_response(200, sample_products)
        result = service.get_products(price_min=20.0, price_max=40.0)
        assert all(20.0 <= float(p["price"]) <= 40.0 for p in result)

    def test_api_error_raises_woo_request_error(self, service: WooCommerceService) -> None:
        """get_products lanza WooRequestError si la API responde con error HTTP."""
        service._api.get.return_value = _mock_response(403, {})
        with pytest.raises(WooRequestError) as exc_info:
            service.get_products()
        assert exc_info.value.status_code == 403


# ---------------------------------------------------------------------------
# WooCommerceService.get_orders
# ---------------------------------------------------------------------------


class TestGetOrders:
    @pytest.fixture
    def service(self, woo_credentials: WooCredentials) -> WooCommerceService:
        with patch("services.woocommerce_service.API"):
            return WooCommerceService(woo_credentials)

    def test_returns_orders_list(
        self, service: WooCommerceService, sample_orders: list[dict]
    ) -> None:
        """get_orders devuelve la lista que devuelve la API."""
        service._api.get.return_value = _mock_response(200, sample_orders)
        result = service.get_orders()
        assert result == sample_orders

    def test_status_param(self, service: WooCommerceService) -> None:
        """get_orders pasa status a la API."""
        service._api.get.return_value = _mock_response(200, [])
        service.get_orders(status="completed")
        call_params = service._api.get.call_args[1]["params"]
        assert call_params["status"] == "completed"

    def test_date_range_params(self, service: WooCommerceService) -> None:
        """get_orders incluye after/before cuando se dan fechas."""
        service._api.get.return_value = _mock_response(200, [])
        service.get_orders(
            date_from=date(2026, 4, 1),
            date_to=date(2026, 4, 30),
        )
        call_params = service._api.get.call_args[1]["params"]
        assert call_params["after"] == "2026-04-01T00:00:00"
        assert call_params["before"] == "2026-04-30T23:59:59"

    def test_api_error_raises_woo_request_error(self, service: WooCommerceService) -> None:
        """get_orders lanza WooRequestError si la API responde con error."""
        service._api.get.return_value = _mock_response(500, {})
        with pytest.raises(WooRequestError) as exc_info:
            service.get_orders()
        assert exc_info.value.status_code == 500
