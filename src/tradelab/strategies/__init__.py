"""Strategies. One module per strategy; see base.py for how to add one.

    from tradelab.strategies import get_strategy

    strategy = get_strategy("carry")(**params)
"""

from __future__ import annotations

from .base import Strategy, StrategyContext

_STRATEGIES: dict[str, type[Strategy]] = {}


def register_strategy(cls: type[Strategy]) -> type[Strategy]:
    """Class decorator that makes a strategy available by name."""
    if cls.name in _STRATEGIES:
        raise ValueError(f"strategy {cls.name!r} is already registered")
    _STRATEGIES[cls.name] = cls
    return cls


def get_strategy(name: str) -> type[Strategy]:
    try:
        return _STRATEGIES[name]
    except KeyError:
        raise KeyError(f"unknown strategy {name!r}; known: {sorted(_STRATEGIES)}") from None


def all_strategies() -> dict[str, type[Strategy]]:
    return dict(_STRATEGIES)


__all__ = ["Strategy", "StrategyContext", "all_strategies", "get_strategy", "register_strategy"]
