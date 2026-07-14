import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RunStatusBadge, SeverityBadge } from "@/components/design-system/status-badge";

describe("SeverityBadge", () => {
  it("renders the human-readable label for a known severity", () => {
    render(<SeverityBadge severity="CRITICAL" />);
    expect(screen.getByText("Critical")).toBeInTheDocument();
  });

  it("falls back to PASS styling for an unrecognized severity string", () => {
    render(<SeverityBadge severity="unknown" />);
    expect(screen.getByText("Pass")).toBeInTheDocument();
  });
});

describe("RunStatusBadge", () => {
  it("renders the succeeded label", () => {
    render(<RunStatusBadge status="succeeded" />);
    expect(screen.getByText("Succeeded")).toBeInTheDocument();
  });

  it("renders the failed label", () => {
    render(<RunStatusBadge status="failed" />);
    expect(screen.getByText("Failed")).toBeInTheDocument();
  });
});
