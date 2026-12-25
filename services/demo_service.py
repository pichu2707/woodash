"""
Servicio de demostración de WooDash.

Implementa exactamente la misma interfaz pública que ``WooCommerceService``
pero devuelve datos ficticios realistas en lugar de llamar a la API REST.

Las páginas son completamente agnósticas — no saben si están hablando con
una tienda real o con este servicio de demo. El patrón es el mismo que usa
Flutter para sus «golden tests»: sustituir la fuente de datos sin tocar la UI.

Activación
----------
Arrancar con la variable de entorno ``WOODASH_DEMO=true``::

    WOODASH_DEMO=true uv run python main.py

O añadir ``WOODASH_DEMO=true`` al archivo ``.env``.

Datos generados
---------------
- 30 días de pedidos con variación realista de importes y estados.
- 8 productos padre con sus variaciones.
- Nombres, precios y fechas coherentes con una tienda de moda española.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from typing import Any

from services.woocommerce_service import WooCredentials

# ---------------------------------------------------------------------------
# Catálogo de datos ficticios
# ---------------------------------------------------------------------------

_PRODUCT_NAMES = [
    "Camiseta Básica Algodón",
    "Pantalón Chino Slim",
    "Vestido Floral Verano",
    "Sudadera Oversize",
    "Camisa Lino Manga Larga",
    "Falda Midi Plisada",
    "Chaqueta Vaquera",
    "Abrigo Lana Doble Faz",
]
_PRODUCT_TYPES = [
    "simple",
    "variable",
    "simple",
    "simple",
    "variable",
    "simple",
    "simple",
    "variable",
]
_PRODUCT_PRICES = [19.95, 39.95, 29.95, 34.95, 45.95, 24.95, 59.95, 129.95]
# Categorías por producto (mismo índice que _PRODUCT_NAMES)
_PRODUCT_CATEGORIES = [
    [{"id": 10, "name": "Camisetas"}],
    [{"id": 11, "name": "Pantalones"}],
    [{"id": 12, "name": "Vestidos"}],
    [{"id": 13, "name": "Sudaderas"}],
    [{"id": 14, "name": "Camisas"}],
    [{"id": 12, "name": "Vestidos"}],
    [{"id": 15, "name": "Chaquetas"}],
    [{"id": 15, "name": "Chaquetas"}],
]

# Variaciones por producto variable: (sufijo_nombre, precio)
_VARIATIONS: dict[str, list[tuple[str, float]]] = {
    "Pantalón Chino Slim": [("Talla S", 39.95), ("Talla M", 39.95), ("Talla L", 44.95)],
    "Camisa Lino Manga Larga": [("Blanco", 45.95), ("Azul", 45.95), ("Verde", 49.95)],
    "Abrigo Lana Doble Faz": [("Camel", 129.95), ("Negro", 129.95), ("Gris", 139.95)],
}

_ORDER_STATUSES = ["completed", "completed", "completed", "processing", "pending", "refunded"]
_CUSTOMER_NAMES = [
    ("Ana", "García"),
    ("Carlos", "Martínez"),
    ("Laura", "López"),
    ("Miguel", "Sánchez"),
    ("Sara", "Fernández"),
    ("Pablo", "Gómez"),
    ("Elena", "Díaz"),
    ("Javier", "Ruiz"),
    ("Marta", "Moreno"),
    ("Raúl", "Jiménez"),
]
_CITIES = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Bilbao", "Málaga", "Zaragoza"]


def _fmt_date(d: date) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%S")


def _make_products(n: int = 8) -> list[dict[str, Any]]:
    """
    Genera una lista de productos ficticios.

    Los productos de tipo ``variable`` incluyen sus variaciones como
    productos hijos (``parent == id_padre``), replicando la estructura
    real de WooCommerce para que el filtro de producto padre funcione.
    """
    today = date.today()
    products = []
    variation_id = 2000  # IDs de variaciones empiezan en 2000

    for i in range(n):
        created = today - timedelta(days=random.randint(1, 180))
        parent_id = 1000 + i
        name = _PRODUCT_NAMES[i % len(_PRODUCT_NAMES)]
        product_type = _PRODUCT_TYPES[i % len(_PRODUCT_TYPES)]
        base_price = _PRODUCT_PRICES[i % len(_PRODUCT_PRICES)]

        categories = _PRODUCT_CATEGORIES[i % len(_PRODUCT_CATEGORIES)]
        products.append(
            {
                "id": parent_id,
                "name": name,
                "type": product_type,
                "price": str(base_price),
                "regular_price": str(base_price),
                "date_created": _fmt_date(created),
                "parent": 0,
                "status": "publish",
                "stock_quantity": random.randint(5, 50),
                "categories": categories,
            }
        )

        # Generar variaciones para productos variables
        if product_type == "variable" and name in _VARIATIONS:
            for suffix, price in _VARIATIONS[name]:
                products.append(
                    {
                        "id": variation_id,
                        "name": f"{name} — {suffix}",
                        "type": "variation",
                        "price": str(price),
                        "regular_price": str(price),
                        "date_created": _fmt_date(created),
                        "parent": parent_id,
                        "status": "publish",
                        "stock_quantity": random.randint(1, 20),
                        "categories": categories,
                    }
                )
                variation_id += 1

    return products


def _make_orders(days: int = 30) -> list[dict[str, Any]]:
    """
    Genera una lista de pedidos ficticios para los últimos ``days`` días.

    Simula variación realista: más ventas entre semana, picos de fin de semana,
    importes variables según el número de productos en el pedido.
    """
    today = date.today()
    orders = []
    order_id = 5000

    for day_offset in range(days):
        current_date = today - timedelta(days=day_offset)
        weekday = current_date.weekday()  # 0=lunes, 6=domingo

        # Más pedidos en fin de semana y entre semana media
        n_orders = random.choice(
            [3, 4, 5]
            if weekday >= 4
            # vie-dom
            else [1, 2, 3]
            if weekday == 0
            # lunes (arrastre fin de semana)
            else [1, 2]  # mar-jue
        )

        for _ in range(n_orders):
            first, last = random.choice(_CUSTOMER_NAMES)
            city = random.choice(_CITIES)
            status = random.choice(_ORDER_STATUSES)
            hour = random.randint(8, 22)
            minute = random.randint(0, 59)
            order_date = datetime(
                current_date.year, current_date.month, current_date.day, hour, minute, 0
            )

            # Entre 1 y 3 productos por pedido
            n_items = random.randint(1, 3)
            line_items = []
            total = 0.0
            for _ in range(n_items):
                idx = random.randint(0, len(_PRODUCT_NAMES) - 1)
                qty = random.randint(1, 2)
                price = _PRODUCT_PRICES[idx]
                line_items.append(
                    {
                        "id": random.randint(10000, 99999),
                        "name": _PRODUCT_NAMES[idx],
                        "product_id": 1000 + idx,
                        "quantity": qty,
                        "price": str(price),
                        "total": str(round(price * qty, 2)),
                    }
                )
                total += price * qty

            orders.append(
                {
                    "id": order_id,
                    "status": status,
                    "date_created": _fmt_date(order_date.date()),
                    "total": str(round(total, 2)),
                    "currency": "EUR",
                    "billing": {
                        "first_name": first,
                        "last_name": last,
                        "city": city,
                        "country": "ES",
                        "email": f"{first.lower()}.{last.lower()}@ejemplo.com",
                    },
                    "line_items": line_items,
                }
            )
            order_id += 1

    return sorted(orders, key=lambda o: o["date_created"], reverse=True)


# ---------------------------------------------------------------------------
# Servicio de demo
# ---------------------------------------------------------------------------


class DemoService:
    """
    Implementación fake de ``WooCommerceService`` con datos ficticios.

    Expone exactamente los mismos métodos públicos que ``WooCommerceService``:
    ``get_products``, ``get_parent_products`` y ``get_orders``.

    Los datos se generan una sola vez al instanciar el servicio y se
    reutilizan en todas las llamadas para que los KPIs sean coherentes
    entre las distintas vistas (dashboard, analytics, data).
    """

    platform = "demo"

    #: Credenciales ficticias — nunca se usan para llamadas reales
    credentials = WooCredentials(
        url="https://demo.woodash.local",
        consumer_key="ck_DEMO_KEY",
        consumer_secret="cs_DEMO_SECRET",
    )

    def __init__(self) -> None:
        """Genera los datos ficticios al instanciar. 62 días para cubrir mes actual + anterior."""
        self._products = _make_products(8)
        self._orders = _make_orders(62)

    # ------------------------------------------------------------------
    # Productos
    # ------------------------------------------------------------------

    def get_products(
        self,
        *,
        per_page: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        parent_id: int | None = None,
        price_min: float | None = None,
        price_max: float | None = None,
        page: Any = None,
    ) -> list[dict[str, Any]]:
        """
        Devuelve productos ficticios aplicando los filtros opcionales.

        La firma es idéntica a ``WooCommerceService.get_products``.
        """
        products = list(self._products)

        if date_from and date_to:
            products = [
                p
                for p in products
                if date_from <= datetime.fromisoformat(p["date_created"]).date() <= date_to
            ]
        if parent_id is not None:
            products = [p for p in products if p.get("parent") == parent_id]
        if price_min is not None:
            products = [p for p in products if float(p["price"]) >= price_min]
        if price_max is not None:
            products = [p for p in products if float(p["price"]) <= price_max]

        return products[:per_page]

    def get_parent_products(self) -> list[dict[str, Any]]:
        """Devuelve solo los productos raíz (parent=0)."""
        return [p for p in self._products if p.get("parent") == 0]

    # ------------------------------------------------------------------
    # Pedidos
    # ------------------------------------------------------------------

    def get_orders(
        self,
        *,
        per_page: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        status: str = "completed",
        page: Any = None,
    ) -> list[dict[str, Any]]:
        """
        Devuelve pedidos ficticios aplicando los filtros opcionales.

        La firma es idéntica a ``WooCommerceService.get_orders``.
        """
        orders = list(self._orders)

        if date_from and date_to:
            orders = [
                o
                for o in orders
                if date_from <= datetime.fromisoformat(o["date_created"]).date() <= date_to
            ]
        if status and status != "any":
            orders = [o for o in orders if o["status"] == status]

        return orders[:per_page]
