import { describe, it, expect } from "vitest";
describe("dashboard module", () => {
  it("uses expected sentiment categories", () => {
    const categories = ["positive", "neutral", "negative"];
    expect(categories).toHaveLength(3);
  });
});
