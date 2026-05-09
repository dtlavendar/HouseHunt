# 🏠 HouseHunt

A free, ad-free housing search platform for the US that helps people find genuinely good deals — not just listings.

HouseHunt aggregates rental and for-sale listings and scores each one against local market data, so you can see at a glance whether a listing is priced fairly, underpriced, or overpriced. No ads. No upsells. No dark patterns. Just housing data, presented honestly.

---

## Why HouseHunt?

Most housing sites are built to serve landlords and advertisers, not renters and buyers. HouseHunt is different:

- **Price intelligence** — every listing is scored against comparable local listings so you know if it's a deal
- **Ad-free** — permanently. No sponsored listings, no promoted results, no tracking
- **No account required** — browse and search freely; an account is only needed to submit a listing
- **Community + aggregated data** — listings come from public APIs and community submissions, not paywalled sources

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router) + Tailwind CSS |
| Backend API | Python + FastAPI |
| Database | PostgreSQL + PostGIS |
| Cache | Redis (Upstash) |
| Maps | Mapbox GL JS |
| Data Pipeline | Python + cron (GitHub Actions) |
| Image Storage | Cloudflare R2 |
| Hosting | Vercel (frontend) + Railway (API + DB) |

---

## Project Structure

```
househunt/
├── apps/
│   ├── web/                  # Next.js frontend
│   └── api/                  # FastAPI backend
├── packages/
│   └── shared-types/         # Shared TypeScript/Pydantic type definitions
├── pipeline/                 # Data ingestion and scoring scripts (Python)
│   ├── ingest/
│   │   ├── hud_fmr.py        # HUD Fair Market Rents ingestion
│   │   └── listings_api.py   # Realtor API listings ingestion
│   ├── scoring/
│   │   └── price_score.py    # Price score computation
│   └── config/
│       └── targets.json      # Target cities/zips for ingestion
├── infra/
│   ├── migrations/           # Alembic database migrations
│   └── seed.py               # Local development seed data
├── docs/
│   ├── architecture.md       # System design notes
│   └── data-sources.md       # API field mappings and data provenance
├── TASKS.md                  # Subagent task file
└── README.md                 # You are here
```

---

## Getting Started

### Prerequisites

- Node.js 20+
- Python 3.11+
- PostgreSQL 15+ with PostGIS extension
- A Mapbox account (free tier is sufficient)
- pnpm (`npm install -g pnpm`)

### 1. Clone and install dependencies

```bash
git clone https://github.com/your-org/househunt.git
cd househunt

# Install frontend dependencies
pnpm install

# Set up Python environment for the API and pipeline
cd apps/api && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cd ../../pipeline && pip install -r requirements.txt
```

### 2. Set up environment variables

Copy the example env files and fill in your values:

```bash
cp apps/web/.env.example apps/web/.env.local
cp apps/api/.env.example apps/api/.env
cp pipeline/.env.example pipeline/.env
```

See [Environment Variables](#environment-variables) below for what each value does.

### 3. Set up the database

Make sure PostgreSQL is running and PostGIS is installed, then:

```bash
# Create the database
createdb househunt

# Enable PostGIS
psql househunt -c "CREATE EXTENSION postgis;"

# Run migrations
cd apps/api
alembic upgrade head

# Seed with sample data (optional, recommended for local dev)
cd ../../infra
python seed.py
```

### 4. Run the pipeline (optional for local dev)

The seed script gives you fake listings for local development. To pull real data:

```bash
cd pipeline

# Ingest HUD Fair Market Rents (price comparables)
python -m pipeline.ingest.hud_fmr

# Ingest listings for target cities
python -m pipeline.ingest.listings_api --cities "Austin, TX" "Chicago, IL"

# Compute price scores
python -m pipeline.scoring.price_score
```

Or run the full pipeline in sequence:

```bash
bash pipeline/run_all.sh
```

### 5. Start the development servers

```bash
# In one terminal — start the API
cd apps/api
source .venv/bin/activate
uvicorn main:app --reload --port 8000

# In another terminal — start the frontend
cd apps/web
pnpm dev
```

The app will be running at `http://localhost:3000`. The API docs are at `http://localhost:8000/docs`.

---

## Environment Variables

### `apps/web/.env.local`

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_MAPBOX_TOKEN` | Mapbox public token — restrict to your domain in the Mapbox dashboard |
| `NEXT_PUBLIC_API_URL` | URL of the FastAPI backend (e.g. `http://localhost:8000` in dev) |

### `apps/api/.env`

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Upstash Redis REST URL |
| `REDIS_TOKEN` | Upstash Redis token |
| `ALLOWED_ORIGINS` | Comma-separated list of allowed CORS origins |
| `R2_ACCOUNT_ID` | Cloudflare R2 account ID (for user-submitted listing photos) |
| `R2_ACCESS_KEY_ID` | Cloudflare R2 access key |
| `R2_SECRET_ACCESS_KEY` | Cloudflare R2 secret key |
| `R2_BUCKET_NAME` | Cloudflare R2 bucket name |

### `pipeline/.env`

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (same as API) |
| `LISTINGS_API_KEY` | RapidAPI key for the listings data source |
| `HUD_API_KEY` | HUD API key (free, register at huduser.gov) |
| `NOTIFY_WEBHOOK_URL` | (Optional) Slack or Discord webhook for pipeline job summaries |

---

## API Reference

The FastAPI backend auto-generates interactive docs at `/docs` (Swagger UI) and `/redoc`.

Key endpoints:

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/listings/search` | Search listings with filters and geo |
| `GET` | `/api/listings/:id` | Single listing detail |
| `POST` | `/api/listings/submit` | Submit a community listing |
| `POST` | `/api/listings/:id/report` | Report a listing |
| `GET` | `/api/comparables/:zip` | Market rate data for a zip code |
| `GET` | `/health` | Health check |

### Search parameters

```
location        string   City name, zip, or "lat,lng"
radius_miles    int      Default: 10, max: 50
listing_type    string   "rent" or "sale"
price_min       int      Price in cents
price_max       int      Price in cents
bedrooms        int      Exact bedroom count
bathrooms       float    Minimum bathrooms
pets            bool     Pet-friendly only
parking         bool     Parking included only
laundry         bool     In-unit laundry only
deals_only      bool     Only show listings below market rate
page            int      Default: 1
per_page        int      Default: 25, max: 100
```

---

## Price Score

The price score is the core feature of HouseHunt. For each listing, it computes:

```
price_score = ((listing_price - median_comparable_price) / median_comparable_price) × 100
```

A **negative score** means the listing is below market — a deal. A **positive score** means it's above market.

| Score | Label | Badge Color |
|---|---|---|
| < −5% | Below market | 🟢 Green |
| −5% to +5% | At market rate | 🟡 Yellow |
| > +5% | Above market | 🔴 Red |
| No data | Insufficient comparables | ⚪ Gray |

Comparables are sourced from HUD Fair Market Rents data and aggregated listing history within the same zip code, bedroom count, and listing type. If fewer than 5 comparables exist for a zip, the radius widens to county level.

---

## Deployment

### Frontend (Vercel)

The frontend auto-deploys on every push to `main` via the Vercel GitHub integration.

```bash
# Manual deploy (if needed)
cd apps/web
npx vercel --prod
```

### API & Database (Railway)

The API and PostgreSQL are hosted on Railway. Database migrations run automatically as part of the deploy:

```bash
# From the Railway dashboard or CLI
railway up
```

### Pipeline (GitHub Actions)

Ingestion and scoring jobs run on a cron schedule via GitHub Actions. See `.github/workflows/pipeline.yml`.

| Job | Schedule |
|---|---|
| HUD FMR ingestion | Sundays 2am UTC |
| Listings ingestion | Nightly 2am UTC |
| Price scoring | Nightly 3am UTC |
| Expired listing cleanup | Nightly 4am UTC |

---

## Contributing

HouseHunt is a public-good project — contributions are welcome.

1. Fork the repo and create a branch: `git checkout -b feature/your-feature`
2. Make your changes and add tests
3. Run the test suite: `pnpm test` (frontend) and `pytest` (API + pipeline)
4. Open a pull request with a clear description of what changed and why

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR.

### Running tests

```bash
# Frontend
cd apps/web && pnpm test

# API
cd apps/api && pytest

# Pipeline
cd pipeline && pytest
```

---

## Data Sources

| Source | Type | Update Frequency | License |
|---|---|---|---|
| HUD Fair Market Rents | Price comparables | Weekly | Public domain |
| Realtor API (via RapidAPI) | Listings | Nightly | API terms of service |
| Community submissions | Listings | Real-time | User-submitted |

See [docs/data-sources.md](docs/data-sources.md) for full field mappings and attribution details.

---

## Fair Housing

HouseHunt is committed to compliance with the Fair Housing Act. The platform does not allow filtering by any protected characteristic. If you believe a listing violates fair housing laws, please use the "Report" feature on the listing page.

---

## License

MIT — see [LICENSE](LICENSE) for details.

---

*HouseHunt is not affiliated with, endorsed by, or connected to any real estate company, MLS, or listing service.*
