import json
from pathlib import Path
from typing import Any

import pytest

from ru_testdata import Inn, ValidationResult, get_generator
from ru_testdata.inn import KINDS, REGION_CODES, inn_check_digits

INN = Inn()
CROSS = json.loads(
    (Path(__file__).parents[2] / "tests" / "cross" / "inn.json").read_text(encoding="utf-8")
)

# Реальные ИНН из открытых источников (ЕГРЮЛ, примеры ФНС).
REAL_LEGAL = ["7707083893", "7736050003", "7728168971"]  # Сбербанк, Газпром, Альфа-Банк
REAL_INDIVIDUAL = ["500100732259", "773370857141"]


def test_registered() -> None:
    assert isinstance(get_generator("inn"), Inn)


@pytest.mark.parametrize("value", REAL_LEGAL + REAL_INDIVIDUAL)
def test_real_inn_valid(value: str) -> None:
    assert INN.validate(value) == ValidationResult.ok()


@pytest.mark.parametrize(("kind", "length"), [("individual", 12), ("legal", 10), ("ip", 12)])
def test_lengths_and_validity(kind: str, length: int) -> None:
    values = INN.generate(2000, seed=7, kind=kind)
    assert all(len(v) == length and v.isdigit() for v in values)
    assert all(INN.validate(v) for v in values)


def test_default_kind_is_individual() -> None:
    assert INN.generate(10, seed=3) == INN.generate(10, seed=3, kind="individual")


def test_default_region_from_list() -> None:
    values = INN.generate(3000, seed=11)
    regions = {v[:2] for v in values}
    assert regions <= set(REGION_CODES)
    assert len(regions) > 50


@pytest.mark.parametrize(("region", "prefix"), [(77, "77"), ("05", "05"), (5, "05"), ("99", "99")])
@pytest.mark.parametrize("kind", KINDS)
def test_region(region: Any, prefix: str, kind: str) -> None:
    values = INN.generate(200, seed=1, kind=kind, region=region)
    assert all(v.startswith(prefix) for v in values)
    assert all(INN.validate(v) for v in values)


def test_inspection_never_00() -> None:
    assert all(v[2:4] != "00" for v in INN.generate(3000, seed=5))


def test_deterministic() -> None:
    assert INN.generate(50, seed=2026, kind="legal") == INN.generate(50, seed=2026, kind="legal")
    assert INN.generate(10, seed=1) != INN.generate(10, seed=2)


def test_region_none_same_as_absent() -> None:
    assert INN.generate(5, seed=9, region=None) == INN.generate(5, seed=9)


@pytest.mark.parametrize("case", CROSS["cases"], ids=lambda c: f"{c['seed']}-{c['options']}")
def test_cross_reference(case: dict[str, Any]) -> None:
    """Эталоны для порта на TypeScript: значения не должны меняться."""
    assert (
        INN.generate(len(case["values"]), seed=int(case["seed"]), **case["options"])
        == case["values"]
    )


# --- параметры ---


def test_unknown_option() -> None:
    with pytest.raises(TypeError, match="неизвестные параметры ИНН: gender"):
        INN.generate(1, gender="m")


@pytest.mark.parametrize("kind", ["company", "", None, 10])
def test_bad_kind(kind: Any) -> None:
    with pytest.raises(ValueError, match="kind должен быть одним из"):
        INN.generate(0, kind=kind)


@pytest.mark.parametrize("region", ["7", "777", "7a", "٧٧", 0, 100, -1, "00"])
def test_bad_region_value(region: Any) -> None:
    with pytest.raises(ValueError, match="region"):
        INN.generate(0, region=region)


@pytest.mark.parametrize("region", [True, 77.0, [77]])
def test_bad_region_type(region: Any) -> None:
    with pytest.raises(TypeError, match="region должен быть строкой или целым"):
        INN.generate(0, region=region)


# --- валидатор ---


def test_wrong_check_digit_legal() -> None:
    assert INN.validate("7707083894") == ValidationResult.fail(
        "неверная контрольная цифра (10-я)", expected="3", actual="4"
    )


def test_wrong_12th_digit() -> None:
    assert INN.validate("500100732258") == ValidationResult.fail(
        "неверная контрольная цифра (12-я)", expected="59", actual="58"
    )


def test_wrong_11th_digit() -> None:
    # 11-я неверна; 12-я случайно совпала с правильной.
    assert INN.validate("500100732219") == ValidationResult.fail(
        "неверная контрольная цифра (11-я)", expected="59", actual="19"
    )


def test_both_check_digits_wrong() -> None:
    assert INN.validate("500100732268") == ValidationResult.fail(
        "неверные контрольные цифры (11-я и 12-я)", expected="59", actual="68"
    )


@pytest.mark.parametrize("value", ["", "123", "12345678901", "1234567890123"])
def test_wrong_length(value: str) -> None:
    result = INN.validate(value)
    assert not result
    assert result.reason is not None
    assert result.reason.startswith("ИНН должен содержать 10 цифр")
    assert result.expected == "10 или 12"
    assert result.actual == str(len(value))


@pytest.mark.parametrize(
    "value", ["77070838 3", "7707-083893", " 7707083893", "７７０７０８３８９３"]
)
def test_not_digits(value: str) -> None:
    assert INN.validate(value) == ValidationResult.fail("ИНН должен состоять только из цифр")


def test_region_00() -> None:
    # 0000000000 проходит контрольную сумму, но кода региона 00 нет.
    assert inn_check_digits("000000000") == "0"
    result = INN.validate("0000000000")
    assert not result
    assert result.reason == "код региона (первые две цифры) не может быть 00"


def test_not_string() -> None:
    result = INN.validate(7707083893)  # type: ignore[arg-type]
    assert result.reason == "ИНН должен быть строкой, получено int"


def test_check_digit_change_always_detected() -> None:
    for value in INN.generate(300, seed=13) + INN.generate(300, seed=13, kind="legal"):
        last = value[-1]
        for d in "0123456789":
            if d != last:
                assert not INN.validate(value[:-1] + d)


@pytest.mark.parametrize("body", ["", "12345678", "12345678901", "12345678a", "١٢٣٤٥٦٧٨٩"])
def test_check_digits_bad_body(body: str) -> None:
    with pytest.raises(ValueError, match="нужно 9 или 10 цифр"):
        inn_check_digits(body)
