// Превращает coverage-summary.json от Vitest (v8) в markdown-таблицу
// для сводки прогона GitHub Actions. Использование:
//   node vitest-coverage-summary.js path/to/coverage-summary.json
import { readFileSync } from "node:fs";

const [, , path] = process.argv;
if (!path) {
  console.error("Укажите путь к coverage-summary.json");
  process.exit(2);
}

const { total } = JSON.parse(readFileSync(path, "utf8"));
const metrics = [
  ["Строки", "lines"],
  ["Инструкции", "statements"],
  ["Ветки", "branches"],
  ["Функции", "functions"],
];

const rows = metrics.map(([label, key]) => {
  const m = total[key];
  return `| ${label} | ${m.covered}/${m.total} | ${m.pct}% |`;
});

console.log(
  [
    "### Покрытие JS (Vitest)",
    "",
    "| Метрика | Покрыто | % |",
    "| --- | --- | --- |",
    ...rows,
  ].join("\n"),
);
