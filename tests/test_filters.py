"""
Tests unitarios para la lógica de filtrado client-side de productos y pedidos.

Testea las funciones de filtrado como lógica pura, sin instanciar
controles de Flet. Extrae la lógica directamente para que sea
testeable de forma aislada.
"""

from __future__ import annotations

from datetime import date

# ---------------------------------------------------------------------------
# Helpers — reimplementan la lógica de filtrado de DataPage y OrdersPage
# sin depender de Flet para poder testearlas de forma unitaria.
# ---------------------------------------------------------------------------


def filter_by_id(products: list[dict], id_val: int) -> list[dict]:
    """Filtro por ID exacto — máxima prioridad."""
    return [p for p in products if p.get("id") == id_val]


def filter_by_parent(products: list[dict], parent_id: int) -> list[dict]:
    """Filtro por producto padre: incluye el padre y todas sus variaciones."""
    return [
        p for p in products
        if p.get("id") == parent_id or p.get("parent") == parent_id
    ]


def filter_by_variation(products: list[dict], variation_id: int) -> list[dict]:
    """Filtro por variación exacta."""
    return [p for p in products if p.get("id") == variation_id]


def filter_by_price(
    products: list[dict],
    price_min: float | None = None,
    price_max: float | None = None,
) -> list[dict]:
    """Filtro de precio client-side (min y/o max)."""
    result = products
    if price_min is not None:
        result = [p for p in result if float(p.get("price") or 0) >= price_min]
    if price_max is not None:
        result = [p for p in result if float(p.get("price") or 0) <= price_max]
    return result


def filter_by_date(
    products: list[dict],
    d_from: date,
    d_to: date,
) -> list[dict]:
    """Filtro de fecha client-side."""
    return [
        p for p in products
        if d_from <= date.fromisoformat((p.get("date_created") or "")[:10]) <= d_to
    ]


def filter_orders_by_status(orders: list[dict], status: str) -> list[dict]:
    """Filtro de pedidos por estado."""
    if status == "all":
        return orders
    return [o for o in orders if o.get("status") == status]


def filter_orders_by_product(
    orders: list[dict],
    products: list[dict],
    product_id: int,
) -> list[dict]:
    """Filtra pedidos que contienen el producto o sus variaciones."""
    valid_ids = {
        p["id"] for p in products
        if p.get("id") == product_id or p.get("parent") == product_id
    }
    return [
        o for o in orders
        if any(item.get("product_id") in valid_ids for item in o.get("line_items", []))
    ]


# ---------------------------------------------------------------------------
# Tests — filtros de productos
# ---------------------------------------------------------------------------


class TestFilterById:
    def test_finds_existing_id(self, sample_products: list[dict]) -> None:
        """Devuelve el producto con el ID exacto."""
        result = filter_by_id(sample_products, 100)
        assert len(result) == 1
        assert result[0]["id"] == 100

    def test_returns_empty_for_unknown_id(self, sample_products: list[dict]) -> None:
        """Devuelve lista vacía si el ID no existe."""
        result = filter_by_id(sample_products, 9999)
        assert result == []

    def test_returns_only_one_product(self, sample_products: list[dict]) -> None:
        """Solo devuelve exactamente el producto con ese ID."""
        result = filter_by_id(sample_products, 101)
        assert len(result) == 1
        assert result[0]["name"] == "Pantalón Chino"


class TestFilterByParent:
    def test_includes_parent_itself(self, sample_products: list[dict]) -> None:
        """El padre mismo está incluido en los resultados."""
        result = filter_by_parent(sample_products, 101)
        ids = [p["id"] for p in result]
        assert 101 in ids

    def test_includes_all_variations(self, sample_products: list[dict]) -> None:
        """Todas las variaciones del padre están incluidas."""
        result = filter_by_parent(sample_products, 101)
        ids = {p["id"] for p in result}
        assert 200 in ids  # Talla S
        assert 201 in ids  # Talla M

    def test_excludes_other_products(self, sample_products: list[dict]) -> None:
        """No incluye productos de otro padre."""
        result = filter_by_parent(sample_products, 101)
        assert all(
            p.get("id") == 101 or p.get("parent") == 101
            for p in result
        )

    def test_simple_product_has_no_variations(self, sample_products: list[dict]) -> None:
        """Un producto simple solo devuelve él mismo."""
        result = filter_by_parent(sample_products, 100)
        assert len(result) == 1
        assert result[0]["id"] == 100


class TestFilterByVariation:
    def test_finds_variation(self, sample_products: list[dict]) -> None:
        """Devuelve la variación exacta."""
        result = filter_by_variation(sample_products, 200)
        assert len(result) == 1
        assert result[0]["id"] == 200

    def test_variation_not_parent(self, sample_products: list[dict]) -> None:
        """No devuelve el padre cuando se filtra por una variación."""
        result = filter_by_variation(sample_products, 200)
        assert all(p["id"] == 200 for p in result)


class TestFilterByPrice:
    def test_price_min_filters_out_cheaper(self, sample_products: list[dict]) -> None:
        """Excluye productos con precio menor al mínimo."""
        result = filter_by_price(sample_products, price_min=30.0)
        assert all(float(p["price"]) >= 30.0 for p in result)

    def test_price_max_filters_out_expensive(self, sample_products: list[dict]) -> None:
        """Excluye productos con precio mayor al máximo."""
        result = filter_by_price(sample_products, price_max=25.0)
        assert all(float(p["price"]) <= 25.0 for p in result)

    def test_combined_range(self, sample_products: list[dict]) -> None:
        """Aplica ambos límites simultáneamente."""
        result = filter_by_price(sample_products, price_min=30.0, price_max=42.0)
        assert all(30.0 <= float(p["price"]) <= 42.0 for p in result)

    def test_no_filter_returns_all(self, sample_products: list[dict]) -> None:
        """Sin filtros devuelve todos los productos."""
        result = filter_by_price(sample_products)
        assert result == sample_products

    def test_impossible_range_returns_empty(self, sample_products: list[dict]) -> None:
        """Un rango imposible devuelve lista vacía."""
        result = filter_by_price(sample_products, price_min=1000.0, price_max=0.0)
        assert result == []


class TestFilterByDate:
    def test_filters_within_range(self, sample_products: list[dict]) -> None:
        """Devuelve solo productos creados dentro del rango."""
        result = filter_by_date(
            sample_products,
            d_from=date(2026, 3, 1),
            d_to=date(2026, 3, 31),
        )
        for p in result:
            created = date.fromisoformat(p["date_created"][:10])
            assert date(2026, 3, 1) <= created <= date(2026, 3, 31)

    def test_excludes_outside_range(self, sample_products: list[dict]) -> None:
        """Excluye productos fuera del rango de fechas."""
        # Solo el producto del 2026-04-10 queda fuera de marzo
        result = filter_by_date(
            sample_products,
            d_from=date(2026, 3, 1),
            d_to=date(2026, 3, 31),
        )
        ids = {p["id"] for p in result}
        assert 102 not in ids  # Sudadera creada en abril


# ---------------------------------------------------------------------------
# Tests — filtros de pedidos
# ---------------------------------------------------------------------------


class TestFilterOrdersByStatus:
    def test_filters_completed(self, sample_orders: list[dict]) -> None:
        """Devuelve solo pedidos completados."""
        result = filter_orders_by_status(sample_orders, "completed")
        assert all(o["status"] == "completed" for o in result)
        assert len(result) == 2  # 5001 y 5005 en fixtures

    def test_filters_pending(self, sample_orders: list[dict]) -> None:
        """Devuelve solo pedidos pendientes."""
        result = filter_orders_by_status(sample_orders, "pending")
        assert all(o["status"] == "pending" for o in result)
        assert len(result) == 1

    def test_all_returns_all_orders(self, sample_orders: list[dict]) -> None:
        """El estado 'all' devuelve todos los pedidos sin filtrar."""
        result = filter_orders_by_status(sample_orders, "all")
        assert len(result) == len(sample_orders)

    def test_unknown_status_returns_empty(self, sample_orders: list[dict]) -> None:
        """Un estado inexistente devuelve lista vacía."""
        result = filter_orders_by_status(sample_orders, "nonexistent")
        assert result == []


class TestFilterOrdersByProduct:
    def test_filters_by_parent_product(
        self, sample_orders: list[dict], sample_products: list[dict]
    ) -> None:
        """Devuelve pedidos que contienen el producto padre o sus variaciones."""
        # Producto 101 (Pantalón) tiene variaciones 200 y 201
        result = filter_orders_by_product(sample_orders, sample_products, 101)
        # Pedidos 5001 (tiene variación 200) y 5002 (tiene variación 201) deben aparecer
        ids = {o["id"] for o in result}
        assert 5001 in ids
        assert 5002 in ids

    def test_filters_by_simple_product(
        self, sample_orders: list[dict], sample_products: list[dict]
    ) -> None:
        """Devuelve pedidos que contienen un producto simple exacto."""
        # Producto 100 (Camiseta) aparece en pedidos 5001 y 5004
        result = filter_orders_by_product(sample_orders, sample_products, 100)
        ids = {o["id"] for o in result}
        assert 5001 in ids
        assert 5004 in ids

    def test_excludes_orders_without_product(
        self, sample_orders: list[dict], sample_products: list[dict]
    ) -> None:
        """No incluye pedidos que no tienen ese producto."""
        # Producto 102 (Sudadera) solo aparece en pedidos 5003 y 5005
        result = filter_orders_by_product(sample_orders, sample_products, 102)
        ids = {o["id"] for o in result}
        assert 5001 not in ids
        assert 5002 not in ids

    def test_unknown_product_returns_empty(
        self, sample_orders: list[dict], sample_products: list[dict]
    ) -> None:
        """Un product_id inexistente devuelve lista vacía."""
        result = filter_orders_by_product(sample_orders, sample_products, 9999)
        assert result == []
