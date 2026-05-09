import { describe, expect, it } from "vitest";

import { formatPrice, priceScoreColor } from "./api";

describe("formatPrice", () => {
  it("formats rent with /mo suffix", () => {
    expect(formatPrice(185000, "rent")).toBe("$1,850/mo");
  });
  it("formats sale without suffix", () => {
    expect(formatPrice(45000000, "sale")).toBe("$450,000");
  });
});

describe("priceScoreColor", () => {
  it("returns nodata for null", () => {
    expect(priceScoreColor(null)).toBe("nodata");
  });
  it("returns deal for < -5", () => {
    expect(priceScoreColor(-10)).toBe("deal");
  });
  it("returns over for > 5", () => {
    expect(priceScoreColor(10)).toBe("over");
  });
  it("returns fair near zero", () => {
    expect(priceScoreColor(0)).toBe("fair");
    expect(priceScoreColor(-3)).toBe("fair");
  });
});
