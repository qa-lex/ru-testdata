"""Реестр генераторов по имени — для CLI, pytest-плагина и API."""

from __future__ import annotations

from typing import Any

from ru_testdata.base import Generator

__all__ = ["get_generator", "list_generators", "register"]

_REGISTRY: dict[str, Generator[Any]] = {}


def register[G: type[Generator[Any]]](cls: G) -> G:
    """Декоратор класса: создаёт экземпляр и регистрирует его под ``cls.name``."""
    name = getattr(cls, "name", None)
    if not isinstance(name, str) or not name:
        raise TypeError(f"{cls.__name__}: у генератора должно быть непустое имя name")
    if name in _REGISTRY:
        raise ValueError(f"генератор {name!r} уже зарегистрирован")
    _REGISTRY[name] = cls()
    return cls


def get_generator(name: str) -> Generator[Any]:
    """Генератор по имени; ``KeyError`` с перечнем доступных, если имени нет."""
    try:
        return _REGISTRY[name]
    except KeyError:
        available = ", ".join(sorted(_REGISTRY)) or "пока нет"
        raise KeyError(f"неизвестный генератор {name!r}; доступны: {available}") from None


def list_generators() -> list[str]:
    """Имена зарегистрированных генераторов по алфавиту."""
    return sorted(_REGISTRY)


def _unregister(name: str) -> None:
    """Только для тестов."""
    _REGISTRY.pop(name, None)
