import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TextDiff } from "@/components/diff/text-diff";

describe("TextDiff", () => {
  it("renders unchanged text as-is when old and new are identical", () => {
    render(<TextDiff oldText="hello world" newText="hello world" />);
    expect(screen.getByText("hello world")).toBeInTheDocument();
  });

  it("renders both removed and added words in unified mode", () => {
    const { container } = render(<TextDiff oldText="the cat sat" newText="the dog sat" />);
    expect(container.textContent).toContain("cat");
    expect(container.textContent).toContain("dog");
    expect(container.textContent).toContain("the");
    expect(container.textContent).toContain("sat");
  });

  it("omits added words when side is 'old'", () => {
    const { container } = render(
      <TextDiff oldText="the cat sat" newText="the dog sat" side="old" />,
    );
    expect(container.textContent).toContain("cat");
    expect(container.textContent).not.toContain("dog");
  });

  it("omits removed words when side is 'new'", () => {
    const { container } = render(
      <TextDiff oldText="the cat sat" newText="the dog sat" side="new" />,
    );
    expect(container.textContent).toContain("dog");
    expect(container.textContent).not.toContain("cat");
  });
});
