from collections.abc import Iterator
from typing import Any

import pytest

from ru_testdata import (
    Generator,
    Rng,
    ValidationResult,
    get_generator,
    list_generators,
    register,
)
from ru_testdata.registry import _unregister


class DigitsWithCheck(Generator[str]):
    """Учебный генератор: ``length`` цифр + контрольная цифра (сумма по модулю 10)."""

    name = "test-digits"

    def check_options(self, **options: Any) -> None:
        unknown = set(options) - {"length"}
        if unknown:
            raise TypeError(f"неизвестные параметры: {sorted(unknown)}")
        length = options.get("length", 5)
        if not isinstance(length, int) or length < 1:
            raise ValueError("length должен быть целым от 1")

    def generate_one(self, rng: Rng, **options: Any) -> str:
        body = rng.digits(options.get("length", 5))
        return body + str(sum(map(int, body)) % 10)

    def validate(self, value: str) -> ValidationResult:
        if not value.isdigit() or len(value) < 2:
            return ValidationResult.fail("нужны только цифры, не меньше двух")
        expected = str(sum(map(int, value[:-1])) % 10)
        if value[-1] != expected:
            return ValidationResult.fail(
                "неверная контрольная цифра", expected=expected, actual=value[-1]
            )
        return ValidationResult.ok()


GEN = DigitsWithCheck()


def test_same_seed_same_result() -> None:
    """Критерий приёмки CORE-9."""
    assert GEN.generate(50, seed=2026) == GEN.generate(50, seed=2026)
    assert GEN.generate(5, seed=1, length=8) == GEN.generate(5, seed=1, length=8)


def test_different_seeds_differ() -> None:
    assert GEN.generate(10, seed=1) != GEN.generate(10, seed=2)


def test_prefix_is_stable() -> None:
    assert GEN.generate(3, seed=7) == GEN.generate(10, seed=7)[:3]


def test_seed_none_gives_random_values() -> None:
    assert GEN.generate(10) != GEN.generate(10)


def test_options_are_passed() -> None:
    values = GEN.generate(20, seed=3, length=9)
    assert all(len(v) == 10 for v in values)


def test_one() -> None:
    assert GEN.one(seed=4) == GEN.generate(1, seed=4)[0]
    assert len(GEN.one(length=2)) == 3


def test_generated_values_pass_validation() -> None:
    assert all(GEN.validate(v) for v in GEN.generate(1000, seed=0))


def test_zero_count() -> None:
    assert GEN.generate(0, seed=1) == []


@pytest.mark.parametrize("count", [1.5, "3", True, None])
def test_count_wrong_type(count: Any) -> None:
    with pytest.raises(TypeError, match="count должен быть целым"):
        GEN.generate(count)


def test_count_negative() -> None:
    with pytest.raises(ValueError, match="count не может быть отрицательным"):
        GEN.generate(-1)


def test_bad_options_fail_before_generation() -> None:
    with pytest.raises(TypeError, match="неизвестные параметры"):
        GEN.generate(0, region=77)
    with pytest.raises(ValueError, match="length"):
        GEN.generate(0, length=0)


def test_default_check_options_accepts_anything() -> None:
    class Plain(Generator[int]):
        name = "plain"

        def generate_one(self, rng: Rng, **options: Any) -> int:
            return rng.randint(0, 9)

        def validate(self, value: str) -> ValidationResult:
            return ValidationResult.ok()

    assert len(Plain().generate(3, seed=1, anything=True)) == 3


def test_validation_result_fields() -> None:
    result = GEN.validate("12345")
    assert not result
    assert result == ValidationResult(
        valid=False, reason="неверная контрольная цифра", expected="0", actual="5"
    )
    assert result.to_dict() == {
        "valid": False,
        "reason": "неверная контрольная цифра",
        "expected": "0",
        "actual": "5",
    }


def test_validation_result_bad_format() -> None:
    result = GEN.validate("12a")
    assert not result
    assert result.reason == "нужны только цифры, не меньше двух"
    assert result.expected is None


def test_validation_result_ok() -> None:
    result = ValidationResult.ok()
    assert result
    assert result.to_dict() == {"valid": True, "reason": None, "expected": None, "actual": None}


def test_cannot_instantiate_abstract() -> None:
    with pytest.raises(TypeError):
        Generator()  # type: ignore[abstract]


@pytest.fixture
def registered() -> Iterator[type[DigitsWithCheck]]:
    cls = register(DigitsWithCheck)
    yield cls
    _unregister(DigitsWithCheck.name)


@pytest.mark.usefixtures("registered")
def test_registry_lookup() -> None:
    assert "test-digits" in list_generators()
    gen = get_generator("test-digits")
    assert isinstance(gen, DigitsWithCheck)
    assert gen.generate(3, seed=1) == GEN.generate(3, seed=1)


@pytest.mark.usefixtures("registered")
def test_registry_duplicate() -> None:
    with pytest.raises(ValueError, match="уже зарегистрирован"):
        register(DigitsWithCheck)


def test_registry_unknown_name() -> None:
    with pytest.raises(KeyError, match="неизвестный генератор 'nope'"):
        get_generator("nope")


def test_registry_requires_name() -> None:
    class Nameless(DigitsWithCheck):
        name = ""

    with pytest.raises(TypeError, match="непустое имя"):
        register(Nameless)
