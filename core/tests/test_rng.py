import json
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from ru_testdata import MAX_SEED, Rng

VECTORS: dict[str, Any] = json.loads(
    (Path(__file__).parents[2] / "tests" / "cross" / "rng.json").read_text(encoding="utf-8")
)


def test_matches_splitmix64_reference() -> None:
    # Опубликованные значения SplitMix64 (Vigna, splitmix64.c) для seed 1234567.
    rng = Rng(1234567)
    assert [rng.next_u64() for _ in range(3)] == [
        6457827717110365317,
        3203168211198807973,
        9817491932198370423,
    ]


@pytest.mark.parametrize("case", VECTORS["next_u64"], ids=lambda c: f"seed={c['seed']}")
def test_next_u64_vectors(case: dict[str, Any]) -> None:
    rng = Rng(int(case["seed"]))
    assert [str(rng.next_u64()) for _ in case["values"]] == case["values"]


@pytest.mark.parametrize("case", VECTORS["randint"], ids=lambda c: f"{c['low']}..{c['high']}")
def test_randint_vectors(case: dict[str, Any]) -> None:
    rng = Rng(int(case["seed"]))
    low, high = int(case["low"]), int(case["high"])
    assert [str(rng.randint(low, high)) for _ in case["values"]] == case["values"]


@pytest.mark.parametrize("case", VECTORS["digits"], ids=lambda c: f"seed={c['seed']}")
def test_digits_vectors(case: dict[str, Any]) -> None:
    assert Rng(int(case["seed"])).digits(case["length"]) == case["value"]


def test_same_seed_same_sequence() -> None:
    a, b = Rng(99), Rng(99)
    assert [a.next_u64() for _ in range(100)] == [b.next_u64() for _ in range(100)]


def test_different_seeds_differ() -> None:
    assert Rng(1).next_u64() != Rng(2).next_u64()


def test_none_seed_is_random_and_recorded() -> None:
    a, b = Rng(), Rng()
    assert 0 <= a.seed <= MAX_SEED
    assert a.seed != b.seed  # вероятность совпадения 2**-64
    replay = Rng(a.seed)
    assert a.next_u64() == replay.next_u64()


@pytest.mark.parametrize("seed", [0, MAX_SEED])
def test_seed_bounds_accepted(seed: int) -> None:
    assert Rng(seed).seed == seed


@pytest.mark.parametrize("seed", [-1, MAX_SEED + 1])
def test_seed_out_of_range(seed: int) -> None:
    with pytest.raises(ValueError, match="seed должен быть от 0"):
        Rng(seed)


@pytest.mark.parametrize("seed", [True, 1.0, "1"])
def test_seed_wrong_type(seed: Any) -> None:
    with pytest.raises(TypeError, match="seed должен быть целым"):
        Rng(seed)


def test_randint_bounds_and_uniformity() -> None:
    rng = Rng(5)
    counts = Counter(rng.randint(1, 6) for _ in range(60_000))
    assert set(counts) == {1, 2, 3, 4, 5, 6}
    assert all(9_000 < n < 11_000 for n in counts.values())


def test_randint_single_value() -> None:
    assert Rng(0).randint(7, 7) == 7


def test_randint_rejects_tail() -> None:
    # Для span = 2**63 + 1 отбрасывается почти половина чисел — проверяем, что
    # результат всё равно в диапазоне.
    rng = Rng(3)
    assert all(0 <= rng.randint(0, 2**63) <= 2**63 for _ in range(200))


def test_randint_errors() -> None:
    rng = Rng(0)
    with pytest.raises(ValueError, match="пустой диапазон"):
        rng.randint(2, 1)
    with pytest.raises(ValueError, match="шире 2\\*\\*64"):
        rng.randint(0, 2**64)


def test_choice() -> None:
    rng = Rng(11)
    items = ("а", "б", "в")
    assert {rng.choice(items) for _ in range(100)} == set(items)
    with pytest.raises(ValueError, match="пустой"):
        rng.choice([])


def test_digits() -> None:
    value = Rng(1).digits(50)
    assert len(value) == 50
    assert value.isdigit()
    assert Rng(1).digits(0) == ""
    with pytest.raises(ValueError, match="отрицательной"):
        Rng(1).digits(-1)


def test_fork_is_deterministic_and_independent() -> None:
    parent_a, parent_b = Rng(8), Rng(8)
    child_a, child_b = parent_a.fork(), parent_b.fork()
    assert child_a.seed == child_b.seed
    assert child_a.next_u64() == child_b.next_u64()
    assert parent_a.next_u64() == parent_b.next_u64()
