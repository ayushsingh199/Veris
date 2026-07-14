import { cn } from "@/lib/utils";

type DiffSegment = { type: "equal" | "added" | "removed"; value: string };

/**
 * A word-level LCS diff — good enough for short model outputs (labels,
 * summaries) without pulling in a diffing library for one small feature.
 */
function computeWordDiff(oldText: string, newText: string): DiffSegment[] {
  const oldWords = oldText.split(/(\s+)/);
  const newWords = newText.split(/(\s+)/);
  const m = oldWords.length;
  const n = newWords.length;

  const lengths: number[][] = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      lengths[i][j] =
        oldWords[i] === newWords[j] ? lengths[i + 1][j + 1] + 1 : Math.max(lengths[i + 1][j], lengths[i][j + 1]);
    }
  }

  const segments: DiffSegment[] = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (oldWords[i] === newWords[j]) {
      segments.push({ type: "equal", value: oldWords[i] });
      i++;
      j++;
    } else if (lengths[i + 1][j] >= lengths[i][j + 1]) {
      segments.push({ type: "removed", value: oldWords[i] });
      i++;
    } else {
      segments.push({ type: "added", value: newWords[j] });
      j++;
    }
  }
  while (i < m) segments.push({ type: "removed", value: oldWords[i++] });
  while (j < n) segments.push({ type: "added", value: newWords[j++] });

  return segments;
}

export interface TextDiffProps {
  oldText: string;
  newText: string;
  /**
   * "unified" renders one span with both removed (struck through) and
   * added (highlighted) words inline. "old"/"new" render only that side's
   * words (skipping the other side's insertions/deletions entirely) —
   * for side-by-side panes where each pane should read as complete text.
   */
  side?: "unified" | "old" | "new";
  className?: string;
}

/** Renders word-level diff highlighting: removed words struck through, added words highlighted. */
export function TextDiff({ oldText, newText, side = "unified", className }: TextDiffProps) {
  if (oldText === newText) {
    return <span className={cn("whitespace-pre-wrap", className)}>{newText}</span>;
  }

  const segments = computeWordDiff(oldText, newText).filter((segment) => {
    if (side === "old") return segment.type !== "added";
    if (side === "new") return segment.type !== "removed";
    return true;
  });

  return (
    <span className={cn("whitespace-pre-wrap leading-relaxed", className)}>
      {segments.map((segment, index) => {
        if (segment.type === "equal") return <span key={index}>{segment.value}</span>;
        if (segment.type === "removed") {
          return (
            <span
              key={index}
              className="rounded-sm bg-rose-500/15 text-rose-700 line-through decoration-rose-500/60 dark:text-rose-300"
            >
              {segment.value}
            </span>
          );
        }
        return (
          <span
            key={index}
            className="rounded-sm bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
          >
            {segment.value}
          </span>
        );
      })}
    </span>
  );
}
