# Data sources

## HUD Fair Market Rents

- Endpoint: `https://www.huduser.gov/hudapi/public/fmr/data/{state_code}`
- Auth: bearer token from huduser.gov (free).
- Update frequency: pulled weekly (Sundays 2am UTC).
- Field mapping (HUD → `price_comparables`):

| HUD field           | Our field        | Notes                                  |
|---------------------|------------------|----------------------------------------|
| `zip_code` (each)   | `zip`            | zero-padded to 5 digits                |
| `efficiency`        | `bedrooms = 0`   | dollars → cents                        |
| `one_bedroom`       | `bedrooms = 1`   | dollars → cents                        |
| `two_bedroom`       | `bedrooms = 2`   | dollars → cents                        |
| `three_bedroom`     | `bedrooms = 3`   | dollars → cents                        |
| `four_bedroom`      | `bedrooms = 4`   | dollars → cents                        |

`listing_type` is hardcoded to `'rent'` since FMR is rental data.

## RapidAPI listings provider

- Default: `realty-in-us.p.rapidapi.com`. Configurable via
  `LISTINGS_API_HOST`.
- Auth: `LISTINGS_API_KEY` header.
- Update frequency: nightly (2am UTC).
- TTL: rows get `expires_at = NOW() + 72h`. Re-ingestion refreshes that
  window.
- Field mapping documented in `pipeline/ingest/listings_api.py` header.

## Community submissions

- Submitted via `POST /api/listings/submit`. Stored with `is_moderated =
  false`; require manual approval (or a Phase 3 admin panel) before they
  appear in search.
- Photos uploaded directly to Cloudflare R2 via a future presigned-URL
  endpoint. MVP frontend currently sends an empty `photos` array.

## Attribution

Every listing detail page shows "Data sourced from {source}". For aggregated
sources, this is the API provider's name. For community posts, it's "user
submitted".
