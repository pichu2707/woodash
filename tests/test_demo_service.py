"""
Tests de integración para services/demo_service.py.

Verifica que los datos generados por DemoService son coherentes:
estructura padre-hijo, categorías, filtros y contratos de interfaz.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from services.demo_service import DemoService


class TestDemoServiceProducts:
    def test_get_products_returns_list(self, demo_service: DemoService) -> None:
        """get_products devuelve una lista."""
        result = demo_service.get_products()
        assert isinstance(result, list)
        assert len(result) > 0

    def test_parent_products_have_parent_zero(self, demo_service: DemoService) -> None:
        """Todos los productos raíz tienen parent=0."""
        parents = demo_service.get_parent_products()
        assert all(p["parent"] == 0 for p in parents)

    def test_variations_have_nonzero_parent(self, demo_service: DemoService) -> None:
        """Las variaciones tienen parent distinto de 0."""
        all_products = demo_service.get_products()
        variations = [p for p in all_products if p["type"] == "variation"]
        assert all(p["parent"] != 0 for p in variations)

    def test_variation_parent_exists(self, demo_service: DemoService) -> None:
        """El padre de cada variación existe en el catálogo."""
        all_products = demo_service.get_products()
        all_ids = {p["id"] for p in all_products}
        variations = [p for p in all_products if p["type"] == "variation"]
        for v in variations:
            assert v["parent"] in all_ids, f"Variación {v['id']} tiene parent={v['parent']} inexistente"

    def test_variable_products_have_variations(self, demo_service: DemoService) -> None:
        """Los productos de tipo 'variable' tienen al menos una variación."""
        all_products = demo_service.get_products()
        variables = [p for p in all_products if p["type"] == "variable"]
        for var in variables:
            children = [p for p in all_products if p["parent"] == var["id"]]
            assert len(children) > 0, f"Producto variable {var['name']} no tiene variaciones"

    def test_simple_products_have_no_variations(self, demo_service: DemoService) -> None:
        """Los productos simples no tienen variaciones."""
        all_products = demo_service.get_products()
        simples = [p for p in all_products if p["type"] == "simple"]
        for simple in simples:
            children = [p for p in all_products if p["parent"] == simple["id"]]
            assert len(children) == 0, f"Producto simple {simple['name']} tiene variaciones"

    def test_all_products_have_categories(self, demo_service: DemoService) -> None:
        """Todos los productos tienen al menos una categoría."""
        all_products = demo_service.get_products()
        for p in all_products:
            assert "categories" in p
            assert len(p["categories"]) > 0, f"Producto {p['name']} sin categorías"

    def test_filter_by_parent_id(self, demo_service: DemoService) -> None:
        """get_products(parent_id=X) devuelve solo hijos de X."""
        parents = demo_service.get_parent_products()
        # Buscar un padre variable (que tenga hijos)
        variable_parent = next(
            (p for p in parents if p["type"] == "variable"), None
        )
        if variable_parent is None:
            pytest.skip("No hay productos variables en los datos demo")

        children = demo_service.get_products(parent_id=variable_parent["id"])
        assert len(children) > 0
        assert all(c["parent"] == variable_parent["id"] for c in children)

    def test_filter_by_price_min(self, demo_service: DemoService) -> None:
        """get_products(price_min=X) filtra correctamente."""
        price_min = 30.0
        result = demo_service.get_products(price_min=price_min)
        assert all(float(p["price"]) >= price_min for p in result)

    def test_filter_by_price_max(self, demo_service: DemoService) -> None:
        """get_products(price_max=X) filtra correctamente."""
        price_max = 40.0
        result = demo_service.get_products(price_max=price_max)
        assert all(float(p["price"]) <= price_max for p in result)

    def test_filter_by_price_range(self, demo_service: DemoService) -> None:
        """price_min y price_max combinados funcionan."""
        result = demo_service.get_products(price_min=20.0, price_max=50.0)
        assert all(20.0 <= float(p["price"]) <= 50.0 for p in result)

    def test_filter_by_date_range(self, demo_service: DemoService) -> None:
        """get_products con date_from/date_to filtra por fecha de creación."""
        today = date.today()
        d_from = today - timedelta(days=30)
        result = demo_service.get_products(date_from=d_from, date_to=today)
        for p in result:
            created = date.fromisoformat(p["date_created"][:10])
            assert d_from <= created <= today

    def test_per_page_limit(self, demo_service: DemoService) -> None:
        """per_page limita el número de resultados."""
        result = demo_service.get_products(per_page=3)
        assert len(result) <= 3

    def test_product_required_fields(self, demo_service: DemoService) -> None:
        """Todos los productos tienen los campos que espera la UI."""
        required = {"id", "name", "type", "price", "date_created", "parent", "status"}
        for p in demo_service.get_products():
            assert required.issubset(p.keys()), f"Producto {p.get('id')} faltan campos"

    def test_get_parent_products_same_instance(self, demo_service: DemoService) -> None:
        """get_parent_products devuelve los mismos datos en llamadas repetidas."""
        first = demo_service.get_parent_products()
        second = demo_service.get_parent_products()
        assert first == second


class TestDemoServiceOrders:
    def test_get_orders_returns_list(self, demo_service: DemoService) -> None:
        """get_orders devuelve una lista."""
        result = demo_service.get_orders(status="any")
        assert isinstance(result, list)
        assert len(result) > 0

    def test_orders_have_required_fields(self, demo_service: DemoService) -> None:
        """Todos los pedidos tienen los campos que espera la UI."""
        required = {"id", "status", "date_created", "total", "billing", "line_items"}
        for o in demo_service.get_orders(status="any"):
            assert required.issubset(o.keys()), f"Pedido {o.get('id')} faltan campos"

    def test_filter_by_status_completed(self, demo_service: DemoService) -> None:
        """get_orders(status='completed') devuelve solo pedidos completados."""
        result = demo_service.get_orders(status="completed")
        assert all(o["status"] == "completed" for o in result)

    def test_filter_by_status_any_returns_all(self, demo_service: DemoService) -> None:
        """get_orders(status='any') devuelve pedidos de todos los estados."""
        all_orders = demo_service.get_orders(status="any")
        statuses = {o["status"] for o in all_orders}
        assert len(statuses) > 1, "Se esperan pedidos de más de un estado"

    def test_filter_by_date_range(self, demo_service: DemoService) -> None:
        """get_orders con date_from/date_to filtra por fecha de creación."""
        today = date.today()
        d_from = today - timedelta(days=7)
        result = demo_service.get_orders(date_from=d_from, date_to=today, status="any")
        for o in result:
            created = date.fromisoformat(o["date_created"][:10])
            assert d_from <= created <= today

    def test_per_page_limit(self, demo_service: DemoService) -> None:
        """per_page limita el número de pedidos devueltos."""
        result = demo_service.get_orders(status="any", per_page=5)
        assert len(result) <= 5

    def test_line_items_not_empty(self, demo_service: DemoService) -> None:
        """Todos los pedidos tienen al menos un line_item."""
        for o in demo_service.get_orders(status="any"):
            assert len(o["line_items"]) > 0, f"Pedido {o['id']} sin line_items"

    def test_billing_has_required_fields(self, demo_service: DemoService) -> None:
        """El campo billing tiene los campos que usa la UI."""
        required = {"first_name", "last_name", "city"}
        for o in demo_service.get_orders(status="any"):
            billing = o.get("billing", {})
            assert required.issubset(billing.keys()), f"Pedido {o['id']} billing incompleto"

    def test_orders_sorted_descending_by_date(self, demo_service: DemoService) -> None:
        """Los pedidos devueltos están ordenados de más reciente a más antiguo."""
        orders = demo_service.get_orders(status="any")
        dates = [o["date_created"] for o in orders]
        assert dates == sorted(dates, reverse=True)

    def test_total_is_numeric_string(self, demo_service: DemoService) -> None:
        """El campo total es un string convertible a float."""
        for o in demo_service.get_orders(status="any"):
            try:
                float(o["total"])
            except (ValueError, TypeError):
                pytest.fail(f"Pedido {o['id']} tiene total no numérico: {o['total']!r}")
