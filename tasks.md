# HouseHunt — Project Task File
> **For subagents:** Phase 1 tasks are marked `[P1 - PRIORITY]` and must be completed before any Phase 2 or Phase 3 work begins. Phase 2 and Phase 3 tasks are included for completeness and future implementation.

---

## Project Overview

**HouseHunt** is a free, ad-free US housing search platform that aggregates rental and for-sale listings and surfaces price intelligence — helping users identify genuinely good deals relative to local market rates. It is not a monetized product. There are no ads, no upsells, no dark patterns.

**Stack:**
- **Frontend:** Next.js 14 (App Router) + Tailwind CSS — deployed on Vercel
- **Backend / API:** Python (FastAPI) — deployed on Vercel serverless functions or Railway
- **Database:** PostgreSQL + PostGIS extension (Railway or Supabase)
- **Search:** Meilisearch (self-hosted on Railway) or Supabase full-text search as fallback
- **Cache:** Redis (Upstash — serverless-friendly)
- **Maps:** Mapbox GL JS
- **Data Pipeline:** Python scripts + cron jobs (Railway cron or GitHub Actions)
- **Image Storage:** Cloudflare R2 (free tier) for user-submitted listing photos

---

## Repository Structure

```
househunt/
├── apps/
│   ├── web/                  # Next.js frontend
│   └── api/                  # FastAPI backend
├── packages/
│   └── shared-types/         # Shared TypeScript/Pydantic types
├── pipeline/                 # Data ingestion scripts (Python)
├── infra/                    # DB migrations, seed scripts
├── docs/                     # Architecture notes
└── TASKS.md                  # This file
```

---

## Phase 1 — MVP 🚀 `[PRIORITY]`

> Goal: A working, deployable product where users can search US housing listings, view them on a map, and see a basic price score. Data comes from HUD public datasets and one aggregated API source.

---

### TASK 1.1 `[P1 - PRIORITY]` — Project Scaffolding

**Description:** Initialize the monorepo and configure all tooling.

**Acceptance Criteria:**
- [ ] Monorepo initialized with `pnpm workspaces` (or `turborepo`)
- [ ] `apps/web` — Next.js 14 app created with App Router, Tailwind CSS configured
- [ ] `apps/api` — FastAPI app created with a `/health` endpoint returning `{ "status": "ok" }`
- [ ] `pipeline/` — Python package initialized with `pyproject.toml` and virtual env setup
- [ ] `infra/` — PostgreSQL migration tooling set up (use `alembic` for Python migrations)
- [ ] `.env.example` files in each app with all required environment variable keys documented (no real values)
- [ ] ESLint + Prettier configured for frontend; `ruff` + `black` for Python
- [ ] `README.md` at repo root with setup instructions, how to run locally, and how to run migrations
- [ ] All apps run locally without errors

---

### TASK 1.2 `[P1 - PRIORITY]` — Database Schema

**Description:** Design and migrate the core PostgreSQL schema. PostGIS must be enabled for geospatial queries.

**Tables to create:**

```sql
listings
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid()
  external_id       TEXT               -- source system's ID (for deduplication)
  source            TEXT NOT NULL      -- 'hud', 'realtor_api', 'user_submitted'
  listing_type      TEXT NOT NULL      -- 'rent' | 'sale'
  title             TEXT
  description       TEXT
  address_raw       TEXT
  street            TEXT
  city              TEXT NOT NULL
  state             TEXT NOT NULL
  zip               TEXT NOT NULL
  lat               DECIMAL(9,6)
  lng               DECIMAL(9,6)
  location          GEOGRAPHY(POINT, 4326)  -- PostGIS column for geo queries
  price             INTEGER NOT NULL   -- monthly rent in cents OR sale price in cents
  bedrooms          SMALLINT
  bathrooms         DECIMAL(3,1)
  sqft              INTEGER
  amenities         JSONB              -- { pets: bool, parking: bool, laundry: bool, ... }
  photos            TEXT[]             -- array of image URLs
  contact_method    TEXT               -- phone, email, or URL — shown only to opt-in users
  is_active         BOOLEAN DEFAULT TRUE
  is_moderated      BOOLEAN DEFAULT FALSE  -- for user submissions only
  listed_at         TIMESTAMPTZ
  ingested_at       TIMESTAMPTZ DEFAULT NOW()
  expires_at        TIMESTAMPTZ        -- set to ingested_at + 72h for aggregated listings
  price_score       DECIMAL(5,2)       -- computed: % difference from local median (negative = deal)
  price_score_at    TIMESTAMPTZ        -- when the score was last computed

price_comparables
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid()
  zip               TEXT NOT NULL
  listing_type      TEXT NOT NULL      -- 'rent' | 'sale'
  bedrooms          SMALLINT
  median_price      INTEGER            -- in cents
  sample_size       INTEGER
  computed_at       TIMESTAMPTZ DEFAULT NOW()

moderation_queue
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid()
  listing_id        UUID REFERENCES listings(id)
  submitted_at      TIMESTAMPTZ DEFAULT NOW()
  status            TEXT DEFAULT 'pending'  -- 'pending' | 'approved' | 'rejected'
  rejection_reason  TEXT

reports
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid()
  listing_id        UUID REFERENCES listings(id)
  reason            TEXT NOT NULL
  reported_at       TIMESTAMPTZ DEFAULT NOW()
  ip_hash           TEXT               -- hashed IP for spam detection, never raw
```

**Acceptance Criteria:**
- [ ] All tables created via Alembic migration (not raw SQL run manually)
- [ ] PostGIS extension enabled and `location` column uses `GEOGRAPHY` type
- [ ] Indexes created on: `zip`, `city`, `state`, `listing_type`, `price`, `bedrooms`, `is_active`, `expires_at`, and a GiST index on `location`
- [ ] Seed script in `infra/seed.py` that inserts 20 fake listings across 3 cities for local dev/testing

---

### TASK 1.3 `[P1 - PRIORITY]` — Data Pipeline: HUD Ingestion

**Description:** Write a Python ingestion script that pulls HUD Fair Market Rents data and populates the `price_comparables` table. This is the foundation of the price scoring system.

**Data source:** HUD Fair Market Rents (FMR) — publicly available at `https://www.huduser.gov/portal/datasets/fmr.html`

**Acceptance Criteria:**
- [ ] Script lives at `pipeline/ingest/hud_fmr.py`
- [ ] Downloads the current FMR dataset (CSV or API — HUD has a public API at `https://www.huduser.gov/hudapi/public/fmr`)
- [ ] Parses FMR data and upserts into `price_comparables` by zip + bedroom count
- [ ] Script is idempotent — running it twice does not duplicate rows (use `ON CONFLICT DO UPDATE`)
- [ ] Script logs ingestion stats: rows fetched, rows inserted, rows updated, errors
- [ ] Errors are caught and logged — a single bad row does not crash the job
- [ ] Script can be run via `python -m pipeline.ingest.hud_fmr`
- [ ] Unit tests in `pipeline/tests/test_hud_fmr.py` covering: parse logic, upsert behavior, error handling

---

### TASK 1.4 `[P1 - PRIORITY]` — Data Pipeline: Realtor.com / RapidAPI Listings Ingestion

**Description:** Pull real listing data from a legitimate API source and populate the `listings` table. Use the RapidAPI "Realtor" or "Zillow" endpoint (both have free tiers). The specific API should be configurable via environment variable.

**Acceptance Criteria:**
- [ ] Script lives at `pipeline/ingest/listings_api.py`
- [ ] Accepts a list of target cities/zips to ingest (configured via `pipeline/config/targets.json`)
- [ ] Fetches both rental and for-sale listings
- [ ] Maps API response fields to the `listings` schema — document the field mapping in a comment block at the top of the file
- [ ] Deduplicates by `external_id` + `source` — no duplicate rows
- [ ] Sets `expires_at` to `NOW() + 72 hours` for all ingested listings
- [ ] Script is rate-limit aware — respects API tier limits with configurable delay between requests
- [ ] Logs ingestion stats per city: fetched, new, updated, skipped, errors
- [ ] Can be run via `python -m pipeline.ingest.listings_api --cities "New York, NY" "Austin, TX"`
- [ ] Unit tests covering field mapping and dedup logic

---

### TASK 1.5 `[P1 - PRIORITY]` — Price Scoring Engine

**Description:** For each active listing, compute a `price_score` by comparing it against the `price_comparables` table for the same zip, listing type, and bedroom count.

**Scoring formula:**
```
price_score = ((listing.price - comparable.median_price) / comparable.median_price) * 100
```
A negative score means the listing is below market (a deal). Example: `-15.0` means 15% below median.

**Acceptance Criteria:**
- [ ] Scoring logic lives at `pipeline/scoring/price_score.py`
- [ ] Runs as a batch job over all listings where `price_score IS NULL` OR `price_score_at < NOW() - INTERVAL '24 hours'`
- [ ] Widens comparison radius to county level if fewer than 5 comparables exist for that zip (log a warning)
- [ ] If no comparables exist at all, leaves `price_score` as NULL (do not guess)
- [ ] Updates `price_score` and `price_score_at` columns in `listings`
- [ ] Score is capped at ±100 to prevent outliers from breaking UI display
- [ ] Can be run via `python -m pipeline.scoring.price_score`
- [ ] Unit tests covering: normal case, sparse-data widening, null fallback, capping logic

---

### TASK 1.6 `[P1 - PRIORITY]` — FastAPI Backend

**Description:** Build the core API that the frontend consumes. All endpoints are read-only (no auth required) except the submission endpoint.

**Endpoints:**

```
GET  /api/listings/search         Search listings with filters
GET  /api/listings/:id            Single listing detail
POST /api/listings/submit         User-submitted listing (goes to moderation)
POST /api/listings/:id/report     Report a listing
GET  /api/comparables/:zip        Market data for a zip code
GET  /health                      Health check
```

**`GET /api/listings/search` query params:**
| Param | Type | Description |
|---|---|---|
| `location` | string | City name, zip, or "lat,lng" |
| `radius_miles` | int | Default 10, max 50 |
| `listing_type` | enum | `rent` \| `sale` |
| `price_min` | int | Cents |
| `price_max` | int | Cents |
| `bedrooms` | int | Exact match |
| `bathrooms` | float | Min value |
| `pets` | bool | |
| `parking` | bool | |
| `laundry` | bool | |
| `deals_only` | bool | If true, only return listings with `price_score < 0` |
| `page` | int | Default 1 |
| `per_page` | int | Default 25, max 100 |

**Acceptance Criteria:**
- [ ] All endpoints return JSON with consistent envelope: `{ data, meta, error }`
- [ ] Search uses PostGIS `ST_DWithin` for radius-based geo queries
- [ ] Search results include `price_score` and a human-readable `price_score_label` (e.g. `"11% below market"`, `"At market rate"`, `"No data"`)
- [ ] Expired listings (`expires_at < NOW()`) are excluded from all search results
- [ ] Unmoderated user submissions are excluded from search results
- [ ] Submit endpoint validates all fields, sanitizes input, and inserts into `moderation_queue` + `listings` (with `is_moderated = false`)
- [ ] Report endpoint inserts into `reports` table; after 5 reports on one listing, auto-sets `is_active = false` pending review
- [ ] Rate limiting: 60 req/min per IP on search, 5 req/min on submit (use `slowapi`)
- [ ] CORS configured to allow only the frontend domain
- [ ] All endpoints have integration tests using `pytest` + `httpx`
- [ ] OpenAPI docs auto-generated at `/docs` (FastAPI default)

---

### TASK 1.7 `[P1 - PRIORITY]` — Frontend: Layout & Design System

**Description:** Build the shell of the Next.js app — global layout, navigation, typography, color system, and reusable UI components.

**Design principles:**
- Clean, minimal, no clutter
- Map-first (the map is the hero of the search experience)
- No ads, no banners, no popups, no cookie consent walls (no tracking = no consent needed)
- Accessible: WCAG 2.1 AA minimum

**Acceptance Criteria:**
- [ ] Global layout with a slim top nav: logo + "Find Housing" + "Submit a Listing" + "About"
- [ ] Color palette: neutral base (white/slate), one accent color (suggest: a calm teal or indigo — not red/orange which signal urgency)
- [ ] Price score badge component: green for deals (< -5%), yellow for fair (-5% to +5%), red for overpriced (> +5%), gray for no data
- [ ] Reusable components: `ListingCard`, `PriceScoreBadge`, `FilterPanel`, `SearchBar`, `Button`, `Spinner`, `EmptyState`
- [ ] All components are keyboard-navigable and have proper ARIA labels
- [ ] Responsive breakpoints: mobile (< 768px), tablet (768–1024px), desktop (> 1024px)
- [ ] No external font CDN calls (use Next.js `next/font` with a system or self-hosted font)
- [ ] Storybook or a `/ui-kit` dev route is optional but encouraged for component review

---

### TASK 1.8 `[P1 - PRIORITY]` — Frontend: Home Page

**Description:** The landing page. Simple and purposeful — get the user into a search immediately.

**Acceptance Criteria:**
- [ ] Hero section with a single prominent search bar: placeholder "Search by city, neighborhood, or zip code"
- [ ] Rent / Buy toggle beneath the search bar
- [ ] Below hero: a brief 2-sentence explanation of what makes this different (price intelligence, no ads)
- [ ] "Popular cities" quick-links: e.g. New York, Austin, Chicago, Los Angeles, Seattle — clicking navigates to `/search?location=...`
- [ ] No carousel, no stock photo hero, no animations that can't be disabled (respect `prefers-reduced-motion`)
- [ ] Page is statically generated (no server-side data fetching on the homepage)
- [ ] Lighthouse score ≥ 90 on Performance, Accessibility, Best Practices

---

### TASK 1.9 `[P1 - PRIORITY]` — Frontend: Search Page

**Description:** The core product experience. Split-pane layout: map on the right, listing cards on the left. This is the most important page in the app.

**Acceptance Criteria:**

**Layout:**
- [ ] Desktop: 40% left panel (filters + cards) / 60% right panel (map). Both panels are independently scrollable
- [ ] Mobile: tabs or toggle between "List" and "Map" views (map and list cannot both fit on mobile)
- [ ] Filter panel is collapsible on desktop, slide-in drawer on mobile

**Map:**
- [ ] Mapbox GL JS initialized with a clean, minimal map style (avoid busy default styles)
- [ ] Listing pins rendered as custom markers showing price (e.g. `$1,650/mo`)
- [ ] Pin color matches price score: green / yellow / red / gray
- [ ] Clicking a pin opens a small popup with listing thumbnail, price, beds/baths, and "View" link
- [ ] Map viewport updates URL params so the search is shareable/bookmarkable (`?lat=...&lng=...&zoom=...`)
- [ ] Moving the map triggers a new search for listings in the current viewport (with a small debounce ~500ms)

**Listing Cards:**
- [ ] Each card shows: photo (or placeholder), price, price score badge, address, beds/baths, sqft (if available), source badge ("Community" vs "Listed")
- [ ] Cards are sorted by price score by default (best deals first)
- [ ] Pagination or infinite scroll (infinite scroll preferred)
- [ ] Loading skeleton shown while fetching

**Filters:**
- [ ] Price range slider with live histogram (histogram rendered from current result set)
- [ ] Bedrooms: 0 (studio), 1, 2, 3, 4+ buttons
- [ ] Bathrooms: 1+, 2+, 3+ buttons
- [ ] Amenity checkboxes: Pets allowed, Parking, In-unit laundry
- [ ] "Deals only" toggle (hides listings above market rate)
- [ ] "Clear all filters" button
- [ ] Filter state synced to URL params for shareability

---

### TASK 1.10 `[P1 - PRIORITY]` — Frontend: Listing Detail Page

**Description:** Full detail view for a single listing.

**Acceptance Criteria:**
- [ ] Route: `/listing/[id]`
- [ ] Photo gallery (carousel if multiple photos, single image if one, placeholder if none)
- [ ] Full address, price, beds/baths/sqft
- [ ] Price score section: large badge + explanation text, e.g. "This listing is 15% below the median rent for 2-bedroom units in this zip code ($1,850/mo median, 34 comparable listings)"
- [ ] Amenities list
- [ ] Small embedded map showing pin location
- [ ] "Contact / View Original" button — opens original listing URL in new tab, or shows contact info if user-submitted. No contact info is shown inline without a click (prevents scraping)
- [ ] "Report this listing" link → opens a simple modal with reason dropdown + submit
- [ ] Source attribution: "Data sourced from [source]" with link
- [ ] If listing is expired, show a banner: "This listing may no longer be available. Last seen [date]."
- [ ] Page is server-side rendered for SEO

---

### TASK 1.11 `[P1 - PRIORITY]` — Frontend: Submit a Listing Page

**Description:** Allow community members to submit listings that aren't in the aggregated data.

**Acceptance Criteria:**
- [ ] Route: `/submit`
- [ ] Form fields: listing type (rent/sale), full address, price, bedrooms, bathrooms, sqft (optional), amenities checkboxes, description, photos (up to 8, max 5MB each), contact method (phone/email/URL — only one required)
- [ ] Address autocomplete using Mapbox Geocoding API — shows a pin preview before submission
- [ ] Client-side validation with clear inline error messages
- [ ] On submit: POST to `/api/listings/submit`, show success state ("Your listing has been submitted for review. It will appear within 24 hours if approved.")
- [ ] No account required to submit
- [ ] Honeypot field + rate limiting on the API side (see Task 1.6) to deter spam bots
- [ ] Photos uploaded directly to Cloudflare R2 via presigned URL (do not send images through the API server)

---

### TASK 1.12 `[P1 - PRIORITY]` — Cron Jobs & Pipeline Orchestration

**Description:** Wire up all pipeline scripts to run on a schedule automatically.

**Acceptance Criteria:**
- [ ] Cron schedule (via GitHub Actions or Railway cron):
  - HUD FMR ingestion: weekly (Sundays at 2am UTC)
  - Listings API ingestion: nightly (2am UTC)
  - Price scoring: nightly (3am UTC — after ingestion completes)
  - Expired listing cleanup: nightly (4am UTC — set `is_active = false` where `expires_at < NOW()`)
- [ ] Each job sends a summary log to a configured webhook (optional Slack/Discord webhook via env var — not required but scaffolded)
- [ ] Jobs are designed to be re-runnable (idempotent) — a failure and re-run does not corrupt data
- [ ] A `pipeline/run_all.sh` script runs the full pipeline locally in sequence for development

---

### TASK 1.13 `[P1 - PRIORITY]` — Deployment & Infrastructure

**Description:** Deploy the full stack to production.

**Acceptance Criteria:**
- [ ] Frontend deployed to Vercel — auto-deploys on push to `main`
- [ ] FastAPI backend deployed (Railway or Vercel serverless functions — Railway preferred for persistent connections)
- [ ] PostgreSQL provisioned on Railway or Supabase with PostGIS enabled
- [ ] Redis provisioned on Upstash (serverless)
- [ ] All environment variables set in Vercel and Railway dashboards — never committed to repo
- [ ] Database migrations run as part of deploy pipeline (not manually)
- [ ] Production domain configured (can be a free `.vercel.app` subdomain for MVP)
- [ ] Basic uptime monitoring configured (UptimeRobot free tier — monitors `/health` endpoint)
- [ ] `CONTRIBUTING.md` documents the deploy process

---

## Phase 2 — Enhanced UX

> Implement after Phase 1 is stable and deployed. These features significantly improve the product but are not required for initial launch.

---

### TASK 2.1 — Saved Searches (No Account Required)

**Description:** Allow users to save search configurations locally, and optionally subscribe to email alerts for new matches.

**Acceptance Criteria:**
- [ ] "Save this search" button on the search page
- [ ] Saved searches stored in `localStorage` — no account, no server state
- [ ] Optional: user enters email to receive a daily digest of new listings matching their saved search
- [ ] Email digest sent via Resend (free tier) — plain text, no HTML marketing template, just a simple list of new listings
- [ ] Unsubscribe link in every email; unsubscribe is immediate and requires no account

---

### TASK 2.2 — Neighborhood Quality Signals

**Description:** Enrich listings with publicly available quality-of-life signals from free APIs.

**Data sources:**
- Walk Score API (free tier) — walkability, transit, bike scores
- NCES (National Center for Education Statistics) — nearby school ratings
- EPA EJScreen API — environmental quality indicators

**Acceptance Criteria:**
- [ ] Signals displayed on listing detail page as a compact row of badges
- [ ] Scores fetched and cached in the `listings` table (new JSONB column `neighborhood_signals`)
- [ ] Scores refreshed monthly
- [ ] If a signal API is unavailable, that signal is simply hidden — it does not break the page
- [ ] Data source attribution shown for each signal

---

### TASK 2.3 — Price Histogram on Search Page

**Description:** Show the distribution of listing prices in the current search results as a histogram above the price range slider, so users understand the local market at a glance.

**Acceptance Criteria:**
- [ ] Histogram rendered using a lightweight SVG chart (no Chart.js dependency for this — keep it simple)
- [ ] Histogram updates when filters change
- [ ] Price range slider handles are overlaid on the histogram (the slider IS the histogram interaction)
- [ ] Histogram shows a vertical marker at the median price

---

### TASK 2.4 — "Good Deal" Email Digest

> Depends on TASK 2.1

**Description:** Automatically find and send the top 5 deals per week in a saved search area to subscribed users.

**Acceptance Criteria:**
- [ ] Weekly job queries for listings with `price_score < -10` in each saved search's target area
- [ ] Sends a simple digest email: "5 deals this week in Austin, TX" — listing title, price, score, and link
- [ ] Does not send if fewer than 3 new deals since last digest
- [ ] Respects unsubscribes from TASK 2.1

---

## Phase 3 — Power Features

> Longer-term enhancements. Plan for these but do not build until Phase 2 is complete.

---

### TASK 3.1 — Draw-on-Map Search

**Description:** Allow users to draw a freehand polygon on the map to define their search area, rather than relying on radius from a point.

**Notes:** Mapbox GL Draw plugin supports this. The polygon is serialized to GeoJSON and sent to the API, which uses PostGIS `ST_Within` for the query.

---

### TASK 3.2 — Historical Price Trends

**Description:** Show a time-series chart of median rent/sale prices per zip code over the past 12 months, using accumulated `price_comparables` historical data.

**Notes:** Requires `price_comparables` to retain historical rows rather than overwriting them. Schema change needed: add a unique constraint on `(zip, listing_type, bedrooms, computed_at::date)` rather than just `(zip, listing_type, bedrooms)`.

---

### TASK 3.3 — Commute Time Filter

**Description:** Allow users to filter listings by commute time to a specified workplace address, using Mapbox Isochrone API (free tier).

**Notes:** User sets a "work address" and a max commute time. The API generates an isochrone polygon and uses it as the search boundary. This is a significant UX differentiator.

---

### TASK 3.4 — Moderation Admin Panel

**Description:** A simple, password-protected admin page for reviewing user-submitted listings in the moderation queue.

**Notes:** Not public-facing. Can be a simple Next.js route protected by HTTP Basic Auth via Vercel edge config. Shows pending submissions, allows approve/reject with a reason. Approved listings immediately become searchable.

---

## Non-Functional Requirements (All Phases)

These apply throughout and should be revisited at each phase:

| Requirement | Target |
|---|---|
| Page load (LCP) | < 2.5s on a 4G connection |
| Search API response time | < 300ms p95 |
| Accessibility | WCAG 2.1 AA |
| Mobile usability | Fully usable on 375px viewport |
| Fair Housing Act compliance | No demographic filters; quarterly audit of filter set |
| Data freshness | Listings never older than 72h without a staleness warning |
| Privacy | No user tracking, no analytics (or privacy-first analytics like Plausible if desired), no cookies except functional |
| Security | All inputs sanitized; rate limiting on all write endpoints; no raw IPs stored (hash only) |

---

## Open Questions (Resolve Before TASK 1.4)

1. **Which listings API?** Confirm which RapidAPI endpoint to use before building the ingestion script. Recommended: search "Realtor" or "Realty in US" on RapidAPI and verify free tier limits. Document the chosen API and its field mapping in `docs/data-sources.md`.
2. **Mapbox token management:** Mapbox tokens are public (used client-side) but should be restricted to your production domain in the Mapbox dashboard to prevent abuse.
3. **Image moderation for user submissions:** Phase 1 relies on manual moderation. Phase 2 should evaluate automated image scanning (e.g. AWS Rekognition or Google Vision SafeSearch) if submission volume grows.

---

*Last updated: May 2026 — HouseHunt v0.1 MVP task file*
