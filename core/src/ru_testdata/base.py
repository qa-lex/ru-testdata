"""Общий интерфейс генераторов: ``generate(count, seed, **options)`` и ``validate(value)``.

Каждый генератор (ИНН, СНИЛС, ОГРН…) наследует :class:`Generator`, задаёт ``name``
и реализует два метода: :meth:`Generator.generate_one` и :meth:`Generator.validate`.
Всё остальное — проверка аргументов, seed и детерминизм — общее.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar

from ru_testdata.rng import Rng

__all__ = ["Generator", "ValidationResult"]


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Результат проверки значения.

    ``reason`` объясняет ошибку человеческим языком; ``expected`` и ``actual``
    показывают, что ожидалось и что стоит на самом деле (например, контрольная
    цифра). У корректного значения все три поля — ``None``.
    Объект истинен, если значение корректно: ``if inn.validate(x): ...``.
    """

    valid: bool
    reason: str | None = None
    expected: str | None = None
    actual: str | None = None

    @classmethod
    def ok(cls) -> ValidationResult:
        return cls(valid=True)

    @classmethod
    def fail(
        cls, reason: str, *, expected: str | None = None, actual: str | None = None
    ) -> ValidationResult:
        return cls(valid=False, reason=reason, expected=expected, actual=actual)

    def __bool__(self) -> bool:
        return self.valid

    def to_dict(self) -> dict[str, Any]:
        """Словарь ``{valid, reason, expected, actual}`` — для API, CLI и JSON."""
        return {
            "valid": self.valid,
            "reason": self.reason,
            "expected": self.expected,
            "actual": self.actual,
        }


class Generator[T](ABC):
    """Базовый класс генератора значений типа ``T`` (обычно ``str``).

    Детерминизм: ``generate(n, seed=s)`` всегда возвращает один и тот же список,
    а первые ``k`` значений совпадают с ``generate(k, seed=s)`` — значения берутся
    из одного потока :class:`~ru_testdata.rng.Rng` по очереди.
    """

    name: ClassVar[str]
    """Короткое имя для реестра, CLI и API: ``"inn"``, ``"snils"``…"""

    def generate(self, count: int = 1, seed: int | None = None, **options: Any) -> list[T]:
        """Список из ``count`` значений.

        :param count: сколько значений нужно, от 0.
        :param seed: целое от 0 до 2**64 - 1; ``None`` — случайный seed.
        :param options: параметры конкретного генератора (регион, тип лица…).
        """
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError(f"count должен быть целым числом, получено {type(count).__name__}")
        if count < 0:
            raise ValueError(f"count не может быть отрицательным: {count}")
        self.check_options(**options)
        rng = Rng(seed)
        return [self.generate_one(rng, **options) for _ in range(count)]

    def one(self, seed: int | None = None, **options: Any) -> T:
        """Одно значение; то же, что ``generate(1, seed, **options)[0]``."""
        return self.generate(1, seed, **options)[0]

    def check_options(self, **options: Any) -> None:  # noqa: B027 (хук, не абстрактный)
        """Проверяет параметры до генерации; бросает ``ValueError``/``TypeError``.

        По умолчанию ничего не проверяет. Переопределите, чтобы неверный параметр
        падал сразу, а не на первом значении.
        """

    @abstractmethod
    def generate_one(self, rng: Rng, **options: Any) -> T:
        """Одно значение. Вся случайность — только из ``rng``."""

    @abstractmethod
    def validate(self, value: str) -> ValidationResult:
        """Проверяет значение и объясняет, что с ним не так."""
