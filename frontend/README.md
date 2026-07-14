# Veris Studio

The product frontend for [Veris](../README.md) — Next.js 15 (App Router),
React 19, TypeScript, Tailwind CSS, and shadcn/ui, talking to `veris.api`
over REST.

See the root [README's "Veris Studio (Frontend)" section](../README.md#veris-studio-frontend)
for the full picture — architecture, design system, running locally, and
Demo Mode — and [docs/architecture/frontend-platform.md](../docs/architecture/frontend-platform.md)
for the layered-architecture diagrams.

## Quick start

```bash
npm install
cp .env.example .env.local
npm run dev
```

Requires the Veris API running separately (`uv run veris serve` from the
repository root, or `make demo` for pre-seeded sample data).

## Scripts

| Command              | Purpose                          |
|-----------------------|-----------------------------------|
| `npm run dev`         | Start the dev server               |
| `npm run build`       | Production build                     |
| `npm run lint`        | ESLint                                 |
| `npm run type-check`  | `tsc --noEmit`                          |
| `npm run test`        | Vitest + Testing Library                 |
