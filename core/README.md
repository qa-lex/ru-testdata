# ru-testdata

Python-библиотека: генераторы и валидаторы российских тестовых данных.
Без внешних зависимостей. Конкретные генераторы появятся в CORE-1…CORE-8.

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

## Случайность

`Rng` — SplitMix64, а не `random.Random`: его легко повторить бит в бит в TypeScript-порте,
чтобы один seed давал одни и те же значения в библиотеке, на сайте и в расширении.
Эталонные последовательности — в [`tests/cross/rng.json`](../tests/cross/rng.json); порт
обязан их воспроизводить. Методы: `next_u64()`, `randint(low, high)` (без смещения по
модулю), `choice(items)`, `digits(n)`, `fork()`.
