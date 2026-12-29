import { describe, it, expect } from "vitest";
import { safeUrl } from "./api";
describe("external link validation", () => {
  it("allows web links", () =>
    expect(safeUrl("https://openalex.org/W123")).toBe(
      "https://openalex.org/W123",
    ));
  it("rejects unsafe and malformed links", () => {
    expect(safeUrl("javascript:alert(1)")).toBeUndefined();
    expect(safeUrl(null)).toBeUndefined();
    expect(safeUrl("random")).toBeUndefined();
  });
});
