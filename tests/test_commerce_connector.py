"""Connector contract tests for current commerce data providers."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date
from typing import Any
from unittest.mock import patch

import pytest

from services.app_state import AppState
from services.commerce_connector import CommerceConnector
from services.demo_service import DemoService
from services.woocommerce_service import WooCommerceService, WooCredentials


class _SessionStore:
    def __init__(self) -> None:
        self.values: dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        self.values[key] = value


class _SharedPreferences:
    def __init__(self) -> None:
        self.values: dict[str, Any] = {}

    async def set(self, key: str, value: Any) -> None:
        self.values[key] = value


class _Page:
    def __init__(self) -> None:
        self.session = type("Session", (), {"store": _SessionStore()})()
        self.shared_preferences = _SharedPreferences()


@dataclass
class _GenericCredentials:
    url: str


class _GenericConnector:
    platform = "generic"

    def __init__(self) -> None:
        self.credentials = _GenericCredentials(url="https://example.test")

    def get_products(
        self,
        *,
        per_page: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        parent_id: int | None = None,
        price_min: float | None = None,
        price_max: float | None = None,
    ) -> list[dict[str, Any]]:
        return []

    def get_parent_products(self) -> list[dict[str, Any]]:
        return []

    def get_orders(
        self,
        *,
        per_page: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        status: str = "completed",
    ) -> list[dict[str, Any]]:
        return []


def test_woocommerce_service_matches_commerce_connector_contract(
    woo_credentials: WooCredentials,
) -> None:
    with patch("services.woocommerce_service.API"):
        service = WooCommerceService(woo_credentials)

    assert isinstance(service, CommerceConnector)
    assert service.platform == "woocommerce"


def test_demo_service_matches_commerce_connector_contract(demo_service: DemoService) -> None:
    assert isinstance(demo_service, CommerceConnector)
    assert demo_service.platform == "demo"


def test_generic_connector_credentials_are_not_persisted_as_woocommerce() -> None:
    page = _Page()
    state = AppState()

    state.set_service(_GenericConnector(), page)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Only WooCommerce credentials"):
        asyncio.run(state.save_credentials(page))  # type: ignore[arg-type]

    assert page.shared_preferences.values == {}
