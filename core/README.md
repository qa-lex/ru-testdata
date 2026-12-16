# ru-testdata

Python-библиотека: генераторы и валидаторы российских тестовых данных.
Без внешних зависимостей. Готово: ИНН (CORE-1); остальные генераторы появятся в CORE-2…CORE-8.

## Общий интерфейс

У каждого генератора два метода:

```python
gen.generate(count=1, seed=None, **options) -> list[str]
gen.validate(value) -> ValidationResult  # valid, reason, expected, actual
```

- **Детерминизм.** Одинаковые `seed` и `options` всегда дают одинаковый список, а первые
  `k` значений `generate(n, seed=s)` совпадают с `generate(k, seed=s)`. `seed` — целое от 0
  до 2⁶⁴−1; `None` — случайный.
- **Валидация объясняет ошибку.** `ValidationResult` истинен для корректного значения,
  а для ошибочного содержит `reason` и, где это имеет смысл, `expected`/`actual`
  (например, какая контрольная цифра ожидалась и какая стоит). `to_dict()` отдаёт
  `{valid, reason, expected, actual}` для API и CLI.
- **Реестр.** `get_generator("inn")` и `list_generators()` — по имени для CLI, pytest-плагина и API.

Новый генератор:

```python
from typing import Any

from ru_testdata import Generator, Rng, ValidationResult, register


@register
class Snils(Generator[str]):
    name = "snils"

    def generate_one(self, rng: Rng, **options: Any) -> str:
        ...  # вся случайность — только из rng

    def validate(self, value: str) -> ValidationResult:
        ...
```

`check_options(**options)` можно переопределить, чтобы неверный параметр падал до генерации.

## ИНН

```python
from ru_testdata import get_generator

inn = get_generator("inn")
inn.generate(3, seed=1)                            # физлицо, 12 цифр, случайный регион
inn.generate(3, seed=1, kind="legal", region=77)   # юрлицо, 10 цифр, Москва
inn.generate(3, kind="ip", region="05")            # ИП — тот же 12-значный ИНН физлица
inn.validate("7707083894").to_dict()
# {'valid': False, 'reason': 'неверная контрольная цифра (10-я)', 'expected': '3', 'actual': '4'}
```

- `kind`: `individual` (по умолчанию), `legal`, `ip`.
- `region`: код субъекта 01–99, строкой или числом. По умолчанию — случайный из справочника
  ФНС (`ru_testdata.inn.REGION_CODES`). Номер инспекции (3–4-я цифры) — от 01 до 99.
- Валидатор проверяет формат (только цифры, длина 10 или 12, регион не 00) и контрольные цифры.
  У 12-значного ИНН `expected`/`actual` — обе последние цифры, а `reason` называет, какая
  из них неверна. Регион валидатор не сверяет со справочником: у старых ИНН встречаются коды
  упразднённых субъектов.
- `inn_check_digits(body)` считает контрольные цифры для 9 или 10 цифр.

## Случайность

`Rng` — SplitMix64, а не `random.Random`: его легко повторить бит в бит в TypeScript-порте,
чтобы один seed давал одни и те же значения в библиотеке, на сайте и в расширении.
Эталонные последовательности — в [`tests/cross/rng.json`](../tests/cross/rng.json); порт
обязан их воспроизводить. Методы: `next_u64()`, `randint(low, high)` (без смещения по
модулю), `choice(items)`, `digits(n)`, `fork()`.
