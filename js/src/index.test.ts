import { describe, expect, it } from "vitest";

import { VERSION } from "./index.js";

describe("пакет", () => {
  it("экспортирует версию", () => {
    expect(VERSION).toBe("0.0.0-red");
  });
});
