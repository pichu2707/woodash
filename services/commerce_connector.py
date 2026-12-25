"""Shared contract for commerce analytics connectors.

The UI works with product and order dictionaries today because WooCommerce and
demo data already expose that shape. This protocol keeps the first abstraction
small: new platforms can adapt their API into the same analytics contract before
the app needs platform-specific pages.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CommerceCredentials(Protocol):
    """Minimum credential data the app can safely share across connectors."""

    url: str


@runtime_checkable
class CommerceConnector(Protocol):
    """Read-only commerce analytics operations consumed by the UI."""

    platform: str
    credentials: CommerceCredentials

    def get_products(
        self,
        *,
        per_page: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        parent_id: int | None = None,
        price_min: float | None = None,
        price_max: float | None = None,
    ) -> list[dict[str, Any]]: ...

    def get_parent_products(self) -> list[dict[str, Any]]: ...

    def get_orders(
        self,
        *,
        per_page: int = 100,
        date_from: date | None = None,
        date_to: date | None = None,
        status: str = "completed",
    ) -> list[dict[str, Any]]: ...
