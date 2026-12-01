"""Venue registry.

    from tradelab.venues import get_venue, find_product

    get_venue("DCE").products["M"]   # Product(code='M', name='Soybean Meal', ...)
    find_product("I").venue          # 'DCE'
"""

from __future__ import annotations

from .base import Product, Venue

_VENUES: dict[str, Venue] = {}


def register(venue: Venue) -> Venue:
    if venue.code in _VENUES:
        raise ValueError(f"venue {venue.code!r} is already registered")
    _VENUES[venue.code] = venue
    return venue


def get_venue(code: str) -> Venue:
    try:
        return _VENUES[code]
    except KeyError:
        raise KeyError(f"unknown venue {code!r}; known: {sorted(_VENUES)}") from None


def all_venues() -> list[Venue]:
    return list(_VENUES.values())


def find_product(code: str) -> Product:
    """Look a product up by code across all venues. Raises if missing or ambiguous."""
    matches = [v.products[code] for v in _VENUES.values() if code in v.products]
    if not matches:
        raise KeyError(f"no venue lists product {code!r}")
    if len(matches) > 1:
        raise KeyError(f"product {code!r} is listed on several venues "
                       f"({', '.join(p.venue for p in matches)}); use get_venue(...).products")
    return matches[0]


# Built-in venues register themselves on import.
from . import china  # noqa: E402,F401

__all__ = ["Product", "Venue", "all_venues", "find_product", "get_venue", "register"]
