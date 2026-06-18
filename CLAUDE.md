# TryonAR Monorepo — CLAUDE.md

> Operating manual for Claude Code working in this repository. Read this first before writing any code.

---

## What this project is

TryonAR is an AR try-on and AI sizing platform for e-commerce. Merchants add products (makeup and shoes in Phase 1), customers try them on through a browser widget embedded on the merchant's site, and for shoes, customers get an AI-recommended size.

**Design docs live at `/docs/design/`.** Always consult the latest design doc (`TryonAR_Platform_Design_v2.md`) before architectural decisions. Always consult `TryonAR_Wireframes_v1.md` before implementing any UI.

**Build model:** solo founder + Claude Code. No engineering team. Every architectural choice favors simplicity, strong typing, good documentation, and minimal DevOps surface area.

---

## Monorepo layout

```
tryonar/
├── apps/
│   ├── dashboard/         # Next.js 15 — merchant dashboard (web) — port 3000
│   ├── widget/            # Vite + plain TS — shopper try-on widget — port 5173
│   ├── embed/             # Vite + Lit — embed loader (widget.js) — port 5175
│   ├── marketing/         # Next.js 15 — tryonar.net — port 3001
│   ├── shopify/           # Remix 2 + Shopify CLI — Shopify app — port 3002
│   └── worker/            # Node + TS — Meshy 3D-gen job poller (no HTTP port)
├── packages/
│   ├── core/              # @tryonar/core — shared types, Zod schemas, billing model
│   ├── shoes-module/      # @tryonar/shoes-module — foot tracker + GLB loader + Three.js renderer
│   ├── measurement/       # @tryonar/measurement — A4 detector, homography, silhouette
│   ├── shade-match/       # @tryonar/shade-match — skin tone Lab color, undertone, shade ranking
│   ├── ui/                # @tryonar/ui — shared React components + design tokens
│   └── config/            # @tryonar/config — tsconfig presets, eslint base configs
├── plugins/
│   └── woocommerce/       # PHP 8.1 plugin (built separately, ZIP'd for distribution)
├── infrastructure/
│   └── supabase/          # Postgres migrations (29 files), Supabase CLI config, seeds
├── docs/
│   ├── design/            # Design docs (source of truth for all decisions)
│   └── specs/             # Per-slice specs (Slice 1–12b)
└── CLAUDE.md              # (this file)
```

Each `apps/*` and `packages/*` has its own `CLAUDE.md` with specifics. **Read the relevant CLAUDE.md before touching any module.**

---

## Core principles (non-negotiable)

1. **Tests first.** Every feature has a failing test before the implementation lands. Unit tests with Vitest; e2e with Playwright.
2. **Types everywhere.** No `any`. Prefer `unknown` + narrowing over escape hatches. TypeScript strict mode on across the repo.
3. **Design doc is canonical.** If the design doc and an implementation disagree, update the design doc first, then change the code. Never silently deviate.
4. **Privacy by default.** Body/face data stays on-device. Only derived measurements (numbers, not pixels) go to the server, and only with explicit user consent.
5. **Small PRs.** One slice = one branch = one PR. Never mix concerns.
6. **Honest loading states.** No generic "loading..." — every wait has a specific caption.
7. **Documentation is code.** If you add a pattern, update the relevant `CLAUDE.md` in the same PR.

---

## Stack summary

| Layer               | Choice                                                                              |
| ------------------- | ----------------------------------------------------------------------------------- |
| Package manager     | pnpm (workspaces)                                                                   |
| Build               | Turborepo                                                                           |
| Language            | TypeScript 5.x strict                                                               |
| Dashboard           | Next.js 15 App Router + React 19                                                    |
| Widget              | Vite + plain TypeScript (no framework)                                              |
| Embed loader        | Vite + Lit (web components)                                                         |
| Marketing           | Next.js 15                                                                          |
| Shopify app         | Remix 2 + Shopify CLI + Polaris                                                     |
| Worker              | Node + TypeScript (tsx watch)                                                       |
| Styling             | Tailwind CSS 4 (dashboard/marketing); plain CSS (widget/embed)                      |
| DB + Auth + Storage | Supabase (Postgres + GoTrue + S3)                                                   |
| ORM                 | Drizzle (migrations + complex queries)                                              |
| 3D                  | Three.js (WebGL2, WebGPU where available)                                           |
| Face tracking       | MediaPipe Tasks Vision — Face Landmarker (478 landmarks)                            |
| Pose tracking       | MediaPipe Tasks Vision — Pose Landmarker (33 keypoints)                             |
| 3D shoe gen         | Meshy API (external; worker polls)                                                  |
| Payments            | Stripe Billing (checkout sessions + webhooks)                                       |
| Email               | Resend                                                                              |
| Analytics           | PostHog (server + client) + custom `widget_events` table                            |
| Monitoring          | Sentry                                                                              |
| AI / LLM            | AWS Bedrock (Claude via `bedrock-normalizer.ts` — bulk automap, text normalization) |
| Hosting             | Hetzner VPS (Docker Compose)                                                        |
| CI                  | GitHub Actions                                                                      |
| Testing             | Vitest (unit) + Playwright (e2e)                                                    |

**Do not add new major dependencies without updating this file and the design doc.**

---

## Commands

```bash
# install
pnpm install

# run everything in dev
pnpm dev

# run one app
pnpm --filter dashboard dev
pnpm --filter widget dev
pnpm --filter embed dev
pnpm --filter marketing dev
pnpm --filter shopify dev
pnpm --filter worker dev

# test
pnpm test            # all tests (unit)
pnpm test:unit       # vitest unit tests
pnpm test:e2e        # playwright e2e

# integration tests (needs supabase start + dashboard dev running)
VITEST_INTEGRATION=1 pnpm --filter dashboard test:integration

# lint + typecheck
pnpm lint
pnpm typecheck

# build
pnpm build
pnpm build:plugin    # build embed → copy widget.js into woocommerce plugin
                     # requires PHP 8.1+ and Composer in PATH

# woocommerce plugin tests (no WP needed)
cd plugins/woocommerce && composer test

# db migrations
pnpm db:migrate      # (from apps/dashboard) drizzle-kit push
pnpm db:studio       # drizzle studio

# supabase local
cd infrastructure/supabase && supabase start
supabase db reset    # wipe + replay all migrations
supabase db push     # push to linked project
```

---

## Module quick-reference (read per-CLAUDE.md for details)

### apps/dashboard — Next.js 15 merchant dashboard

**What:** Merchant signs up, creates/publishes products, manages integrations + billing, views analytics.
**Key files:** `app/(app)/` (pages), `app/api/` (route handlers), `lib/` (auth, db, billing, integrations).
**Auth:** `getAuthContext()` → `{ userId, storeId }`. Three Supabase clients: `server`, `browser`, `service`.
**DB:** Drizzle schema at `lib/db/schema.ts`. Use Supabase client for RLS-respecting reads; Drizzle for complex joins/mutations.
**Test:** unit at `lib/**/*.test.ts`; integration at `tests/integration/` (needs `supabase start` + dev server).
→ See `apps/dashboard/CLAUDE.md`

### apps/widget — Vite + TS makeup/shoe try-on widget

**What:** Shopper-facing try-on. Loaded in an iframe by the embed loader. Two modes: makeup (face tracking + canvas regions) and shoes (pose tracking + Three.js GLB).
**Key files:** `src/app.ts` (state machine), `src/render/` (makeup), `src/ui/` (UI elements), `src/tracker/`.
**No framework.** Pure TypeScript + DOM. MediaPipe WASM + models in `public/`.
→ See `apps/widget/CLAUDE.md`

### apps/embed — Vite + Lit embed loader

**What:** Single-file JS bundle (`widget.js`) that merchants drop on their site. Renders `<tryonar-button>`, opens fullscreen iframe modal, bridges addToCart back to Shopify/WooCommerce/custom.
**Bundle ceiling:** 25 KB gzipped — hard limit.
**Key files:** `src/index.ts`, `src/button.ts`, `src/modal.ts`, `src/protocol/host.ts`, `src/bridges/`.
→ See `apps/embed/CLAUDE.md`

### apps/shopify — Remix 2 Shopify app

**What:** Embedded admin app. OAuth install, product sync, webhooks, theme app block for storefront.
**Key files:** `app/routes/`, `app/lib/sync/`, `shopify.app.toml`, `extensions/tryonar-button-block/`.
→ See `apps/shopify/CLAUDE.md`

### apps/worker — Node job worker

**What:** Long-running poller. Claims `meshy_jobs` rows, calls Meshy API, downloads `.glb`, upserts `shoe_assets`. State machine: `pending → uploading → processing → succeeded | failed`.
**Key files:** `src/processor/pipeline.ts`, `src/providers/`, `src/db/jobs.ts`.
→ See `apps/worker/CLAUDE.md`

### apps/marketing — Next.js marketing + docs

**What:** Static site — `tryonar.net`. Homepage placeholder + embed loader developer docs. No auth, no Supabase.
→ See `apps/marketing/CLAUDE.md`

### packages/core — @tryonar/core

**What:** Wire-format contract. Types (`Product`, `Variant`, `Store`, `Profile`, `PublicProduct`, shoe types), Zod schemas, billing model, embed protocol events, analytics event shapes, attribution types, shoe-gen-job status.
**Import from `@tryonar/core`**, not sub-paths, unless tree-shaking matters.
→ See `packages/core/CLAUDE.md`

### packages/shoes-module — @tryonar/shoes-module

**What:** Foot tracker (MediaPipe Pose), foot-frame math, GLB loader + normalizer, Three.js scene + renderer. Sub-path exports so Three.js doesn't pollute the embed bundle.
**Import:** `@tryonar/shoes-module/tracker`, `/loader`, `/render` individually.
→ See `packages/shoes-module/CLAUDE.md`

### packages/measurement — @tryonar/measurement

**What:** On-device foot measurement pipeline. A4 paper detection (Sobel → Hough → corners), homography (DLT → paper-mm), silhouette extraction (Otsu + connected components), foot extents (PCA).
**Status:** Feature-complete (PR-8a through 8e shipped).
→ See `packages/measurement/CLAUDE.md`

### packages/shade-match — @tryonar/shade-match

**What:** Foundation shade-match algorithm. sRGB → CIELAB conversion, white-balance correction, skin tone sampling from face region, undertone detection (warm/cool/neutral), ΔE-weighted ranking against product variants.
**Status:** Feature-complete (Slice 12a).
→ See `packages/shade-match/CLAUDE.md`

### packages/ui — @tryonar/ui

**What:** Shared React components and design token CSS variables (`tokens.css`). Used only by `apps/dashboard` and `apps/marketing`. `tokens.css` is the single source of truth for brand colors, type scale, font families, and logo asset locations — see its header comment for logo usage rules.

### packages/config — @tryonar/config

**What:** Shared `tsconfig.base.json`, `tsconfig.app.json`, `tsconfig.node.json`, ESLint base configs. All workspaces extend these.

### plugins/woocommerce — PHP 8.1 WooCommerce plugin

**What:** Adds `<tryonar-button>` to WC product pages, handles AJAX cart shim, product sync to TryonAR, outbound order/refund webhooks (HMAC-signed). Also: Gutenberg block, shortcode, admin settings, per-product meta box, color variation field, auto-config.
**Test:** `composer test` (PHPUnit unit tests, no WP needed).
→ See `plugins/woocommerce/CLAUDE.md`

### infrastructure/supabase — DB + Auth

**What:** Supabase CLI project config + 29 migration files (0000–0028). Migrations are SQL only; Drizzle generates the initial DDL and hand-written migrations extend it with RLS, triggers, pg_cron jobs, etc.
**Never hand-edit generated SQL.** Make schema changes in `lib/db/schema.ts`, run `db:generate`, commit both.
→ See `infrastructure/supabase/README.md`

---

## Development workflow

### 1. Tickets (Linear)

Create Linear issues under the **TryonAR Makeup AR** project in the **TryonAR** team.

- **Parent issue:** one per spec. Use the spec summary as the description. Progress rolls up from sub-issues automatically.
- **Sub-issues:** one per task, linked via `parentId`. Each must include:
  - Clear title + description with file paths and acceptance criteria
  - `Spec: specs/<feature>.md` reference
  - Label: `feature` | `bug` | `cleanup` | `tech-debt` | `dx` | `enhancement`
  - Priority: `1` Urgent · `2` High · `3` Normal · `4` Low

### 2. Implement (branch per sub-issue)

1. Read the sub-issue and its parent for full context (why, constraints, current state).
2. Read the spec file if more detail is needed.
3. Set sub-issue status → **In Progress**.
4. Create a branch following the naming convention below.
5. Implement the change.
6. Run `pnpm build` — never commit code that doesn't build.
7. Commit with the Linear issue ID in the message (e.g. `GRA-12`).

**Branch naming:** `<prefix>/<issue-id>-<slug>`

| Prefix         | Use                               |
| -------------- | --------------------------------- |
| `feature/`     | New functionality                 |
| `fix/`         | Bug fixes                         |
| `enhancement/` | Enhance existing feature          |
| `cleanup/`     | Refactoring, dead code, tech debt |
| `docs/`        | Documentation-only changes        |

Examples: `feature/gra-12-add-supabase-sync` · `fix/gra-15-broken-dark-mode-toggle`

**Commit messages:**

- Imperative mood: `Add`, `Fix`, `Remove`, `Update`
- Issue ID at end: `Remove unused exports (GRA-7)`
- First line under 72 characters

### 3. Push & PR (GitHub)

Push branch to origin. Create PR with `gh pr create` — description must summarize changes and include the Linear issue URL.

---

## Working style for Claude Code

When asked to implement a feature:

1. **Read the relevant design doc section first.** Never invent features that aren't in the design doc — if the user asks for something not specced, push back and ask whether to update the design doc.
2. **Read the relevant package `CLAUDE.md`.** Each package has its own conventions.
3. **Plan before coding.** Output a short plan (files to create/modify, test approach, acceptance criteria). Wait for user confirmation before writing code, unless the task is a trivial edit.
4. **Write the test first.** Commit a failing test. Then implement.
5. **Keep PRs under 400 LOC changed where possible.** If a feature is larger, slice it.
6. **Update docs in the same PR.** If you add a convention, a new env var, or a new pattern — update `CLAUDE.md`.
7. **PR review:** use the `review` skill (`/review`) before merging. One slice = one PR; review catches drift from design doc and type regressions.

### Cross-cutting tasks

| Task                            | Where to start                                                                                                                                                                                                                                                       |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| New API endpoint                | `apps/dashboard/app/api/`, then `apps/dashboard/CLAUDE.md`                                                                                                                                                                                                           |
| New dashboard page              | `apps/dashboard/app/(app)/`, sidebar in `_components/sidebar.tsx`                                                                                                                                                                                                    |
| New makeup region               | `apps/widget/CLAUDE.md` → adding a region section                                                                                                                                                                                                                    |
| New shoe category               | `packages/core/src/shoes.ts` + schema enum + widget UI                                                                                                                                                                                                               |
| New DB table/column             | `apps/dashboard/lib/db/schema.ts` → `db:generate` → new migration SQL                                                                                                                                                                                                |
| New billing plan/limit          | `packages/core/src/billing.ts` + env vars in `apps/dashboard/lib/billing/plans.ts`                                                                                                                                                                                   |
| New WC integration feature      | `plugins/woocommerce/src/` + `apps/dashboard/lib/integrations/`                                                                                                                                                                                                      |
| New Shopify integration feature | `apps/shopify/app/` + `apps/dashboard/app/api/shopify/`                                                                                                                                                                                                              |
| Shopify makeup bulk automap     | `apps/shopify/app/routes/app.bulk-import*.tsx` (UI) + `apps/shopify/app/lib/{scanner,deduplication,cascade}/` (services) + `apps/dashboard/app/api/shopify/sync-jobs/` + `apps/dashboard/lib/ai/bedrock-normalizer.ts` — see `apps/shopify/CLAUDE.md § Bulk Automap` |
| New analytics event             | `packages/core/src/analytics-events.ts` + `apps/widget/src/analytics/`                                                                                                                                                                                               |
| New embed attribute             | `apps/embed/src/button.ts` + `apps/marketing/app/docs/embed/page.tsx`                                                                                                                                                                                                |
| New shade-match feature         | `packages/shade-match/src/` + widget UI in `apps/widget/src/ui/shade-match/`                                                                                                                                                                                         |
| New foot measurement feature    | `packages/measurement/src/` + widget UI in `apps/widget/src/ui/measure-modal.ts`                                                                                                                                                                                     |
| New size chart logic            | `apps/dashboard/lib/shoes/` + `packages/core/src/shoes.ts`                                                                                                                                                                                                           |

---

## Environment variables

All env vars documented in `/apps/<app>/.env.example`. Never commit `.env`. Never reference env vars not in `.env.example`.

### Supabase / DB (dashboard, shopify, worker)

| Variable                        | Notes                                       |
| ------------------------------- | ------------------------------------------- |
| `NEXT_PUBLIC_SUPABASE_URL`      | Public — safe in browser bundle             |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Public — safe in browser bundle             |
| `SUPABASE_URL`                  | Server-side (non-public) for worker/shopify |
| `SUPABASE_SERVICE_ROLE_KEY`     | Server only — never in browser bundle       |
| `DATABASE_URL`                  | Drizzle migrations                          |

### Stripe (dashboard)

| Variable                     | Notes           |
| ---------------------------- | --------------- |
| `STRIPE_SECRET_KEY`          |                 |
| `STRIPE_WEBHOOK_SECRET`      |                 |
| `STRIPE_PRICE_PRO_MONTHLY`   | Stripe price ID |
| `STRIPE_PRICE_PRO_ANNUAL`    | Stripe price ID |
| `STRIPE_PRICE_SCALE_MONTHLY` | Stripe price ID |
| `STRIPE_PRICE_SCALE_ANNUAL`  | Stripe price ID |

### Shopify (dashboard + shopify app)

| Variable                     | Notes                                       |
| ---------------------------- | ------------------------------------------- |
| `SHOPIFY_API_KEY`            |                                             |
| `SHOPIFY_API_SECRET`         |                                             |
| `SHOPIFY_APP_URL`            | Public URL of the Shopify app               |
| `SHOPIFY_TOKEN_ENC_KEY`      | AES key for encrypting stored access tokens |
| `SHOPIFY_WEBHOOK_SECRET`     | HMAC verification for Shopify webhooks      |
| `TRYONAR_SHOPIFY_APP_HANDLE` | Default: `tryonar`                          |

### AWS / Bedrock (dashboard — bulk automap)

| Variable                      | Notes                                                  |
| ----------------------------- | ------------------------------------------------------ |
| `AWS_ACCESS_KEY_ID`           |                                                        |
| `AWS_SECRET_ACCESS_KEY`       |                                                        |
| `AWS_REGION`                  | Default: `us-east-1`                                   |
| `BEDROCK_HAIKU_MODEL_ID`      | Default: `us.anthropic.claude-3-5-haiku-20241022-v1:0` |
| `BEDROCK_NOVA_MICRO_MODEL_ID` | Default: `us.amazon.nova-micro-v1:0`                   |
| `ENABLE_BULK_AUTOMAP`         | Feature flag — set `true` to enable                    |

### Worker (apps/worker)

| Variable                      | Notes                                                     |
| ----------------------------- | --------------------------------------------------------- |
| `MESHY_API_KEY`               |                                                           |
| `MESHY_API_URL`               | Default: `https://api.meshy.ai`                           |
| `SHOE_GEN_PROVIDER`           | `meshy` or `mock`                                         |
| `JOB_POLL_INTERVAL_MS`        | Default: `10000`                                          |
| `PROVIDER_POLL_INTERVAL_MS`   | Default: `15000`                                          |
| `PROVIDER_TIMEOUT_MS`         | Default: `600000`                                         |
| `MOCK_FAILURE_RATE`           | Dev only — default: `0.0`                                 |
| `MOCK_PROCESSING_DURATION_MS` | Dev only — default: `30000`                               |
| `LOG_LEVEL`                   | Default: `info`                                           |
| `DASHBOARD_BASE_URL`          | Worker calls dashboard API — e.g. `http://localhost:3000` |

### Analytics / Monitoring (dashboard, widget)

| Variable                  | Notes               |
| ------------------------- | ------------------- |
| `NEXT_PUBLIC_POSTHOG_KEY` | Client-side PostHog |
| `POSTHOG_PROJECT_KEY`     | Server-side PostHog |
| `SENTRY_DSN`              |                     |

### Misc (dashboard, shopify, embed)

| Variable                      | Notes                                                     |
| ----------------------------- | --------------------------------------------------------- |
| `RESEND_API_KEY`              | Transactional email                                       |
| `DRAFT_PREVIEW_SECRET`        | HMAC key for draft preview tokens                         |
| `NEXT_PUBLIC_WIDGET_URL`      | URL of the widget iframe — e.g. `https://try.tryonar.net` |
| `NEXT_PUBLIC_SHOPIFY_APP_URL` |                                                           |
| `TRYONAR_DASHBOARD_URL`       | Shopify app → dashboard URL                               |
| `VITE_API_URL`                | Widget/embed API base URL                                 |
| `VITE_DASHBOARD_ORIGIN`       | CORS origin check in widget                               |

---

## Branch → Environment Model

| Branch    | Auto-deploys to                     | Workflow file                             |
| --------- | ----------------------------------- | ----------------------------------------- |
| `develop` | Staging (`app-staging.tryonar.net`) | `.github/workflows/deploy.yml`            |
| `main`    | Production (`app.tryonar.net`)      | `.github/workflows/deploy-production.yml` |

**Standard flow:** feature branches → PR to `develop` → staging auto-deploys → PR `develop` → `main` → production auto-deploys.

`main` has branch protection: require PR, no direct push. Never commit or push directly to `main`.

### Required GitHub Secrets

Staging (already set):

- `HETZNER_HOST`, `HETZNER_SSH_PRIVATE_KEY`, `HETZNER_SSH_KNOWN_HOSTS`

Production (must be added by operator):

- `HETZNER_PROD_HOST` — production box public IP
- `HETZNER_PROD_SSH_PRIVATE_KEY` — private key for production box
- `HETZNER_PROD_SSH_KNOWN_HOSTS` — output of `ssh-keyscan <HETZNER_PROD_HOST>`

---

## Deployment (Hetzner + Docker Compose)

`docker-compose.yml` defines all services. `docker-compose.override.yml` is the local dev override (published ports, local env files). `docker-compose.staging.yml` for staging.

Local services after `docker compose up`:

- `dashboard` → `http://localhost:3000`
- `widget` → `http://localhost:8080`
- `embed` → `http://localhost:8081`
- `marketing` → `http://localhost:3001`
- `shopify` → `http://localhost:3002`
- `worker` → background (no port)

Production uses Caddy for TLS + hostname routing (profile: `production`).

**Secrets in production:** `.env` files on the Hetzner host, mounted via `env_file` in `docker-compose.yml`. No vault. Back them up manually — they are not in source control.

---

## Things that are explicitly out of scope

Do not propose, design, or implement any of these without an explicit design-doc update:

- Custom ML model training.
- Our own photogrammetry pipeline.
- Our own face or pose tracking (we use MediaPipe).
- Our own payment processor.
- Our own CDN (we use Cloudflare in front of Supabase Storage).
- Category support beyond makeup + shoes in Phase 1.
- Mobile merchant app (deferred to Phase 2+).

---

## When in doubt

- Prefer boring over clever.
- Prefer standard libraries over custom abstractions.
- Prefer explicit over implicit.
- Ask the user before making architectural decisions.
- Leave a comment explaining _why_ for anything non-obvious; don't comment _what_.

---

_Last updated: Slices 1–12b complete. Phase 1 feature-complete. Next: Phase 2 planning._
