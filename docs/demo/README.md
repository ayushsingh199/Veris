# Demo assets

This folder holds the animated GIFs referenced by the root
[`README.md`](../../README.md)'s "See It In Action" section. None of them
are recorded yet — this file is the spec for capturing them, and the
filenames below are exactly what the root README already links to, so
dropping in a matching file makes it appear with no other changes.

Record every GIF against `make demo` (root) + `make frontend-dev`
(`frontend/`) — Demo Mode's seeded data, not a live API key — so the
capture is reproducible by anyone who clones the repo.

| File | Shows | Suggested length |
|---|---|---|
| `veris-demo.gif` | The 10-second "hero" loop: landing page → ⌘K palette → regression viewer → report. Used at the very top of the README. | 8–12s |
| `landing-page.gif` | Scrolling the public marketing page (`/`) — hero, features, architecture overview, testimonials, FAQ. | 6–10s |
| `dashboard.gif` | The executive dashboard (`/dashboard`) — KPI cards, trend charts, recent activity populating. | 6–10s |
| `regression.gif` | The flagship regression viewer (`/regressions/[comparisonId]`) — opening a comparison, side-by-side output diffing, severity badges. | 10–15s |
| `pipeline.gif` | A `python -m veris.pipeline` run in a terminal, plus the resulting GitHub PR comment / check run it posts. | 8–12s |
| `report.gif` | Opening a generated standalone HTML report (`demo/reports/*.html`) — charts, dark-mode toggle, sticky nav. | 6–10s |
| `prompt-browser.gif` | The prompt version browser (`/prompts/[version]`) — diffing `v1` against `v2`. | 6–10s |

Keep each file under a few MB (short loop, reasonable frame rate) so the
README stays fast to load — the same discipline already applied to the
bundled `demo/reports/*.html` files.
