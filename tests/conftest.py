"""
Configuración global de pytest para WooDash.

Define fixtures compartidas entre todos los módulos de test:
- Datos de productos y pedidos cargados desde JSON.
- Instancias de servicios pre-configuradas.
- Credenciales de prueba.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.woocommerce_service import WooCredentials

# Ruta a los fixtures JSON
_FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def woo_credentials() -> WooCredentials:
    """Credenciales de prueba — nunca se usan para llamadas reales."""
    return WooCredentials(
        url="https://tienda-test.com",
        consumer_key="ck_test1234567890abcdef",
        consumer_secret="cs_test1234567890abcdef",
    )


@pytest.fixture
def sample_products() -> list[dict]:
    """Lista de productos cargada desde fixtures/products.json."""
    return json.loads((_FIXTURES_DIR / "products.json").read_text(encoding="utf-8"))


@pytest.fixture
def sample_orders() -> list[dict]:
    """Lista de pedidos cargada desde fixtures/orders.json."""
    return json.loads((_FIXTURES_DIR / "orders.json").read_text(encoding="utf-8"))


@pytest.fixture
def demo_service():
    """Instancia de DemoService con datos ficticios."""
    from services.demo_service import DemoService

    return DemoService()
