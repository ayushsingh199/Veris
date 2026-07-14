import { describe, expect, it } from "vitest";

import {
  formatCost,
  formatDuration,
  formatNumber,
  formatPercent,
  formatRelativeTime,
  initials,
  truncate,
} from "@/lib/format";

describe("formatNumber", () => {
  it("formats with the requested fraction digits", () => {
    expect(formatNumber(1234, 0)).toBe("1,234");
    expect(formatNumber(1.2345, 2)).toBe("1.23");
  });
});

describe("formatPercent", () => {
  it("converts a fraction to a percent string", () => {
    expect(formatPercent(0.5)).toBe("50.0%");
    expect(formatPercent(0.123, 2)).toBe("12.30%");
  });
});

describe("formatDuration", () => {
  it("renders sub-second durations in milliseconds", () => {
    expect(formatDuration(0.25)).toBe("250ms");
  });

  it("renders sub-minute durations in seconds", () => {
    expect(formatDuration(12.3)).toBe("12.3s");
  });

  it("renders durations over a minute as minutes and seconds", () => {
    expect(formatDuration(125)).toBe("2m 5s");
  });
});

describe("formatCost", () => {
  it("formats as USD currency", () => {
    expect(formatCost(0.0027)).toBe("$0.0027");
  });
});

describe("truncate", () => {
  it("leaves short text untouched", () => {
    expect(truncate("hello", 10)).toBe("hello");
  });

  it("truncates long text with an ellipsis", () => {
    expect(truncate("hello world", 6)).toBe("hello…");
  });
});

describe("initials", () => {
  it("takes the first letter of up to two words", () => {
    expect(initials("Priya Nair")).toBe("PN");
    expect(initials("cher")).toBe("C");
  });
});

describe("formatRelativeTime", () => {
  it("renders a past timestamp as a relative phrase", () => {
    const past = new Date(Date.now() - 60_000).toISOString();
    expect(formatRelativeTime(past)).toMatch(/minute/);
  });
});
