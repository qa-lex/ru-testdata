# ru-testdata

Генераторы и валидаторы российских тестовых данных: ИНН, СНИЛС, ОГРН, КПП, полис ОМС, номера
карт, ФИО и связанные профили. Только для тестирования.

Лицензия: [MIT](LICENSE).

## Структура

| Папка            | Что внутри                                               |
| ---------------- | -------------------------------------------------------- |
| `core/`          | Python-библиотека `ru_testdata`: генераторы и валидаторы |
| `pytest-plugin/` | pytest-плагин                                            |
| `js/`            | TypeScript-порт генераторов (`@ru-testdata/js`)          |
| `tests/`         | golden data и перекрёстная проверка Python ↔ JS          |

## Разработка

Нужны Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js 22+ и pnpm 10
(`corepack enable`).

```sh
uv sync                       # Python: ruff, mypy, pytest, pre-commit
pnpm install                  # JS: eslint, prettier, typescript
uv run pre-commit install     # хуки на каждый коммит
uv run pre-commit run --all-files
```

Отдельные проверки:

```sh
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest --cov            # тесты Python с покрытием
pnpm lint && pnpm format:check && pnpm typecheck
pnpm test:coverage             # Vitest с покрытием
```

## CI

GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) на каждый PR и пуш в `main`:

- **Линтеры** — `pre-commit run --all-files` (ruff, mypy, eslint, tsc, prettier и базовые хуки);
- **pytest** на Python 3.12, 3.13 и 3.14, отчёт покрытия pytest-cov;
- **Vitest** на Node 22, отчёт покрытия v8.

Покрытие видно в сводке прогона (вкладка Summary), полный HTML-отчёт лежит в артефактах
`coverage-python` и `coverage-js`. Итоговая проверка **CI OK** зелёная, только если прошли все
остальные; branch protection на `main` требует именно её, так что упавший тест блокирует merge.
