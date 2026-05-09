# HouseHunt Architecture

## Topology

```
                         ┌────────────────────┐
                         │   Next.js (web)    │  Vercel
                         └────────┬───────────┘
                                  │ JSON over HTTPS
                                  ▼
                         ┌────────────────────┐
                         │  FastAPI (api)     │  Railway
                         └────────┬───────────┘
                                  │ SQL
                                  ▼
                         ┌────────────────────┐
                         │ PostgreSQL+PostGIS │  Railway / Supabase
                         └────────┬───────────┘
                                  │
                ┌─────────────────┴─────────────────┐
                ▼                                   ▼
    ┌──────────────────────┐               ┌──────────────────┐
    │  Pipeline (Python)   │               │  Upstash Redis   │
    │  GitHub Actions cron │               │  (rate limiting) │
    └──────────────────────┘               └──────────────────┘
```

## Components

- **apps/web** — Next.js 14 App Router. Server-rendered listing detail and
  about pages; client-rendered search (because of map interaction). Talks to
  the API via `NEXT_PUBLIC_API_URL`.
- **apps/api** — FastAPI. Read-heavy. Geo queries via PostGIS `ST_DWithin`.
  Rate limiting via `slowapi` (in-memory in dev; Redis-backed in prod).
- **pipeline/** — Python ingestion + scoring. Lives outside the API process so
  long batch jobs don't compete with request handling.
- **infra/migrations** — Alembic. Run as part of deploy.

## Data Flow

1. Cron triggers `pipeline.ingest.hud_fmr` weekly → upserts
   `price_comparables`.
2. Cron triggers `pipeline.ingest.listings_api` nightly → upserts `listings`
   from RapidAPI source. Sets `expires_at = NOW() + 72h`.
3. `pipeline.scoring.price_score` joins the two and writes `price_score`,
   `price_score_at` per listing.
4. `pipeline.cleanup_expired` deactivates listings whose `expires_at` has
   passed.
5. Frontend hits `GET /api/listings/search`, which filters out expired and
   unmoderated rows and returns scored results.

## Why these tradeoffs

- **PostGIS over a search engine:** the dataset is small enough (single-digit
  millions of listings) that PostGIS is fast and saves us a service.
- **Map renders client-side:** Mapbox GL JS needs WebGL; it doesn't make sense
  to SSR. The list panel can fall back to SSR cleanly though.
- **Listings expire after 72h:** stale listings are worse than no listings.
  Re-ingest replaces / extends the row's `expires_at`.

## Open architectural questions

- Multi-region API. For MVP a single region is fine.
- A search service (Meilisearch / Typesense) becomes worthwhile once
  free-text search across descriptions is needed.
