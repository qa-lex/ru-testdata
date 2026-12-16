"""ИНН: генератор и валидатор.

Структура ИНН (приказ ФНС о порядке присвоения ИНН):

- **юрлицо** — 10 цифр: ``РР ИИ ННННН К``;
- **физлицо и ИП** — 12 цифр: ``РР ИИ НННННН К1 К2``. У ИП нет отдельного ИНН —
  это ИНН физлица, поэтому формат одинаковый.

``РР`` — код субъекта РФ, ``ИИ`` — номер инспекции, ``Н…`` — порядковый номер,
``К`` — контрольные цифры: взвешенная сумма предыдущих цифр по модулю 11, затем по
модулю 10.

Порядок обращений к :class:`~ru_testdata.rng.Rng` фиксирован, чтобы порт на TypeScript
давал те же значения: код региона (``choice(REGION_CODES)``, только если ``region`` не
задан), номер инспекции (``randint(1, 99)``), порядковый номер (``digits(5)`` или
``digits(6)``). Эталоны — в ``tests/cross/inn.json``.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from ru_testdata.base import Generator, ValidationResult
from ru_testdata.registry import register
from ru_testdata.rng import Rng

__all__ = [
    "KINDS",
    "REGION_CODES",
    "Inn",
    "InnKind",
    "inn_check_digits",
]

InnKind = Literal["individual", "legal", "ip"]

KINDS: Final[tuple[InnKind, ...]] = ("individual", "legal", "ip")
"""``individual`` — физлицо (12 цифр), ``legal`` — юрлицо (10), ``ip`` — ИП (12)."""

REGION_CODES: Final[tuple[str, ...]] = (
    *(f"{code:02d}" for code in range(1, 80)),
    "83",
    "86",
    "87",
    "89",
    "90",
    "91",
    "92",
    "93",
    "94",
    "95",
)
"""Коды субъектов, из которых выбирается регион по умолчанию (справочник ФНС).

Параметр ``region`` принимает любой код от 01 до 99: у старых ИНН встречаются коды
упразднённых субъектов (например, 80–82, 84, 85, 88).
"""

_WEIGHTS_10: Final = (2, 4, 10, 3, 5, 9, 4, 6, 8)
_WEIGHTS_11: Final = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
_WEIGHTS_12: Final = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)


def _check_digit(digits: str, weights: tuple[int, ...]) -> str:
    return str(sum(int(d) * w for d, w in zip(digits, weights, strict=True)) % 11 % 10)


def inn_check_digits(body: str) -> str:
    """Контрольные цифры для ИНН без них.

    :param body: 9 цифр (юрлицо) — вернёт одну цифру; 10 цифр (физлицо, ИП) — две.
    """
    if not body.isascii() or not body.isdigit() or len(body) not in (9, 10):
        raise ValueError(f"нужно 9 или 10 цифр, получено {body!r}")
    if len(body) == 9:
        return _check_digit(body, _WEIGHTS_10)
    first = _check_digit(body, _WEIGHTS_11)
    return first + _check_digit(body + first, _WEIGHTS_12)


def _normalize_region(region: object) -> str:
    """``77``, ``"77"`` или ``"05"``/``5`` → строка из двух цифр 01–99."""
    if isinstance(region, bool):
        raise TypeError("region должен быть строкой или целым числом, получено bool")
    if isinstance(region, int):
        code = region
    elif isinstance(region, str):
        if not region.isascii() or not region.isdigit() or len(region) != 2:
            raise ValueError(f"region должен состоять из двух цифр, получено {region!r}")
        code = int(region)
    else:
        raise TypeError(
            f"region должен быть строкой или целым числом, получено {type(region).__name__}"
        )
    if not 1 <= code <= 99:
        raise ValueError(f"region должен быть от 01 до 99, получено {region!r}")
    return f"{code:02d}"


@register
class Inn(Generator[str]):
    """ИНН физлица, юрлица или ИП.

    Параметры ``generate``:

    - ``kind`` — ``"individual"`` (по умолчанию), ``"legal"`` или ``"ip"``;
    - ``region`` — код субъекта, например ``77`` или ``"05"``; по умолчанию случайный
      из :data:`REGION_CODES`.
    """

    name = "inn"

    def check_options(self, **options: Any) -> None:
        unknown = set(options) - {"kind", "region"}
        if unknown:
            raise TypeError(
                f"неизвестные параметры ИНН: {', '.join(sorted(unknown))}; доступны: kind, region"
            )
        kind = options.get("kind", "individual")
        if kind not in KINDS:
            raise ValueError(f"kind должен быть одним из {', '.join(KINDS)}; получено {kind!r}")
        if options.get("region") is not None:
            _normalize_region(options["region"])

    def generate_one(self, rng: Rng, **options: Any) -> str:
        kind: InnKind = options.get("kind", "individual")
        region_opt = options.get("region")
        region = rng.choice(REGION_CODES) if region_opt is None else _normalize_region(region_opt)
        inspection = f"{rng.randint(1, 99):02d}"
        serial = rng.digits(5 if kind == "legal" else 6)
        body = region + inspection + serial
        return body + inn_check_digits(body)

    def validate(self, value: str) -> ValidationResult:
        raw: object = value  # из API и CLI может прийти не строка
        if not isinstance(raw, str):
            return ValidationResult.fail(f"ИНН должен быть строкой, получено {type(raw).__name__}")
        if value and not (value.isascii() and value.isdigit()):
            return ValidationResult.fail("ИНН должен состоять только из цифр")
        if len(value) not in (10, 12):
            return ValidationResult.fail(
                "ИНН должен содержать 10 цифр (юрлицо) или 12 цифр (физлицо, ИП), "
                f"а содержит {len(value)}",
                expected="10 или 12",
                actual=str(len(value)),
            )
        if value.startswith("00"):
            return ValidationResult.fail(
                "код региона (первые две цифры) не может быть 00", actual="00"
            )
        if len(value) == 10:
            expected = inn_check_digits(value[:9])
            if value[9] != expected:
                return ValidationResult.fail(
                    "неверная контрольная цифра (10-я)", expected=expected, actual=value[9]
                )
            return ValidationResult.ok()
        expected = inn_check_digits(value[:10])
        actual = value[10:]
        if actual == expected:
            return ValidationResult.ok()
        wrong = [
            pos for pos, a, e in zip(("11-я", "12-я"), actual, expected, strict=True) if a != e
        ]
        if len(wrong) == 2:
            reason = "неверные контрольные цифры (11-я и 12-я)"
        else:
            reason = f"неверная контрольная цифра ({wrong[0]})"
        return ValidationResult.fail(reason, expected=expected, actual=actual)
