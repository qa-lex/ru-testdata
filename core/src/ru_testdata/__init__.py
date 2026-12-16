"""Генераторы и валидаторы российских тестовых данных."""

from ru_testdata.base import Generator, ValidationResult
from ru_testdata.inn import Inn
from ru_testdata.registry import get_generator, list_generators, register
from ru_testdata.rng import MAX_SEED, Rng

__version__ = "0.0.1"

__all__ = [
    "MAX_SEED",
    "Generator",
    "Inn",
    "Rng",
    "ValidationResult",
    "__version__",
    "get_generator",
    "list_generators",
    "register",
]
