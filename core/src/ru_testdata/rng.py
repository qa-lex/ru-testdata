"""Детерминированный генератор псевдослучайных чисел для всех генераторов.

Алгоритм — SplitMix64. Он выбран вместо ``random.Random`` потому, что его легко
повторить бит в бит на любом языке (в TypeScript-порте — через BigInt). Тогда один и
тот же seed даёт одни и те же значения в библиотеке, на сайте и в расширении.
Эталонные последовательности лежат в ``tests/cross/rng.json``.

Это не криптографический генератор: он нужен только для тестовых данных.
"""

from __future__ import annotations

import secrets
from collections.abc import Sequence

__all__ = ["MAX_SEED", "Rng", "normalize_seed"]

_MASK64 = (1 << 64) - 1
_GOLDEN_GAMMA = 0x9E3779B97F4A7C15
_MIX1 = 0xBF58476D1CE4E5B9
_MIX2 = 0x94D049BB133111EB

MAX_SEED = _MASK64
"""Наибольший допустимый seed: seed — целое от 0 до 2**64 - 1."""


def normalize_seed(seed: int | None) -> int:
    """Проверяет seed; для ``None`` выбирает случайный из системной энтропии."""
    if seed is None:
        return secrets.randbits(64)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError(f"seed должен быть целым числом или None, получено {type(seed).__name__}")
    if not 0 <= seed <= MAX_SEED:
        raise ValueError(f"seed должен быть от 0 до {MAX_SEED}, получено {seed}")
    return seed


class Rng:
    """Источник случайности с фиксированным алгоритмом.

    Все методы описаны так, чтобы порт на другой язык давал ту же последовательность:
    любое значение получается только из :meth:`next_u64` по правилам ниже.
    """

    __slots__ = ("_state", "seed")

    def __init__(self, seed: int | None = None) -> None:
        self.seed: int = normalize_seed(seed)
        """Seed, с которого начата последовательность (полезно, если он был ``None``)."""
        self._state = self.seed

    def next_u64(self) -> int:
        """Следующее 64-битное беззнаковое число (шаг SplitMix64)."""
        self._state = (self._state + _GOLDEN_GAMMA) & _MASK64
        z = self._state
        z = ((z ^ (z >> 30)) * _MIX1) & _MASK64
        z = ((z ^ (z >> 27)) * _MIX2) & _MASK64
        return z ^ (z >> 31)

    def randint(self, low: int, high: int) -> int:
        """Равномерное целое из отрезка ``[low, high]`` включительно.

        Без смещения по модулю: числа из «хвоста» ``[limit, 2**64)`` отбрасываются,
        где ``limit = 2**64 - 2**64 % span``.
        """
        if low > high:
            raise ValueError(f"пустой диапазон: low={low} > high={high}")
        span = high - low + 1
        if span > 1 << 64:
            raise ValueError("диапазон шире 2**64 не поддерживается")
        limit = (1 << 64) - (1 << 64) % span
        while True:
            x = self.next_u64()
            if x < limit:
                return low + x % span

    def choice[T](self, items: Sequence[T]) -> T:
        """Равномерно выбранный элемент непустой последовательности."""
        if not items:
            raise ValueError("нельзя выбрать из пустой последовательности")
        return items[self.randint(0, len(items) - 1)]

    def digits(self, length: int) -> str:
        """Строка из ``length`` случайных цифр; каждая — ``randint(0, 9)``."""
        if length < 0:
            raise ValueError(f"длина не может быть отрицательной: {length}")
        return "".join(str(self.randint(0, 9)) for _ in range(length))

    def fork(self) -> Rng:
        """Независимый поток с seed из :meth:`next_u64` (для вложенных генераторов)."""
        return Rng(self.next_u64())
