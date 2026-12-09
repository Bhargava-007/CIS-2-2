import { describe, expect, it } from "vitest";
import { formatINR, formatTimeRemaining } from "./format";

describe("formatINR", () => {
  it("formats whole rupees with Indian grouping", () => {
    expect(formatINR(12450000)).toBe("₹1,24,500");
    expect(formatINR(450000)).toBe("₹4,500");
  });

  it("formats fractional paise when non-zero", () => {
    expect(formatINR(125050)).toBe("₹1,250.50");
  });
});

describe("formatTimeRemaining", () => {
  it("marks under 1 hour as urgent", () => {
    const now = Date.parse("2026-12-09T10:00:00Z");
    const res = formatTimeRemaining("2026-12-09T10:42:15Z", now);
    expect(res.isUrgent).toBe(true);
    expect(res.isEnded).toBe(false);
    expect(res.label).toBe("42m 15s");
  });

  it("returns Ended when past end time", () => {
    const now = Date.parse("2026-12-09T10:00:00Z");
    const res = formatTimeRemaining("2026-12-09T09:59:59Z", now);
    expect(res.isEnded).toBe(true);
    expect(res.label).toBe("Ended");
  });
});
