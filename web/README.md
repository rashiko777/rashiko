# Rashiko website

Next.js (App Router, TypeScript strict, Tailwind). Talks to the FastAPI server through `/api`
(forwarded by `rewrites` in `next.config.ts`; set `API_ORIGIN` if the API is not on :8000).

| Command (from the repo root) | |
|---|---|
| `make web-install` | install dependencies (pnpm, locked) |
| `make api` + `make web` | run API and website locally → http://localhost:3000 |
| `make web-check` | lint, types, tests, production build (same as CI) |
| `make api-types` | regenerate `openapi.json` and the typed client after API changes |

Next.js 16 differs from older versions; its own docs ship in `node_modules/next/dist/docs/`.
