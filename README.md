# HomeFind Backend (FastAPI)

REST API for the HomeFind real-estate site: listings & search, favorites, agents, neighborhood guides,
mortgage tools, and JWT login. SQLite by default (Postgres-ready). Python 3.10+.

## Run

```bash
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1   (cmd: .venv\Scripts\activate.bat)
pip install -r requirements.txt
cp .env.example .env                 # Windows: copy .env.example .env   (optional for local dev)
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000/api/...      Interactive docs: http://localhost:8000/docs
- Demo data is seeded on first start. Reset: `python -m app.seed --reset`
- Tests: `pytest -q`
- Coordinate migration: `python -m app.migrations`
- Geocode existing listings: `python -m app.geocoding --batch-size 100`

## Configuration (`.env`)

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | JWT signing key. **Set a long random value in production** (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `CORS_ORIGINS` | Comma-separated frontend origins allowed to call the API (default `http://localhost:8443,http://localhost:5173`). **Add your deployed frontend URL.** |
| `DATABASE_URL` | Default `sqlite:///./homefind.db`. For Postgres: `postgresql+psycopg://user:pass@host/db` (and `pip install "psycopg[binary]"`) |
| `SEED_ON_STARTUP` | `true` loads demo data when the database is empty |
| `RATE_30Y_FIXED`, ... | Illustrative mortgage rates (%) |
| `FRONTEND_DIST` | Optional path to the frontend `dist/` to serve the site from this API too |
| `GEOCODING_PROVIDER` | Batch geocoding provider; currently `nominatim` |
| `NOMINATIM_URL` | Nominatim-compatible search endpoint |
| `GEOCODING_API_KEY` | Optional provider API key/bearer token |
| `GEOCODING_USER_AGENT` | Identifying user agent sent to the provider |
| `GEOCODING_TIMEOUT`, `GEOCODING_RETRIES` | Provider timeout and retry count |

## UTM coordinates

Existing property rows are migrated by `python -m app.migrations`; application startup also ensures these nullable columns exist for SQLite. Run `python -m app.geocoding --batch-size 100` to geocode existing rows in batches. Use `--reprocess` only to replace existing valid coordinates, and `--limit N` for a small test run. This is a separate manual process and never runs during normal startup.

The `/api/properties` endpoint supports existing filters plus:

- UTM box: `utm_zone=18&utm_hemisphere=N&utm_min_easting=...&utm_max_easting=...&utm_min_northing=...&utm_max_northing=...`
- GPS radius: `center_latitude=33.64&center_longitude=-117.69&radius_miles=10`

UTM values are calculated from WGS84 with `pyproj`; radius searches use haversine distance with a latitude/longitude bounding prefilter. The frontend's Location radius control passes these parameters to the existing property search API.

## Endpoints (all under `/api`)

| Area | Endpoints |
|---|---|
| Health | `GET /health` |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Properties | `GET /properties` (q, listing_type, category, min_price, max_price, beds, baths, home_type, sort, page, page_size), `GET /properties/{id}`, `/properties/trending`, `/properties/recommended`, `/properties/categories`, `/properties/suggestions?q=` |
| Favorites (auth) | `GET /favorites`, `GET /favorites/ids`, `PUT /favorites/{id}`, `DELETE /favorites/{id}` |
| Agents | `GET /agents`, `GET /agents/{id}`, `POST /agents/{id}/contact` |
| Neighborhoods | `GET /neighborhoods?q=`, `GET /neighborhoods/{zip}` |
| Mortgage | `GET /mortgage/rates`, `POST /mortgage/calculate`, `/mortgage/affordability`, `/mortgage/pre-approval` |
| Misc | `POST /subscribe` |

Authenticated requests send `Authorization: Bearer <token>` (returned by login/register).

## Placeholders to replace before launch

- Listings, agents, neighborhood stats are demo data (`app/seed.py`). Property image paths such as `/assets/xxx.png` are resolved by the **frontend's** origin.
- Mortgage rates are illustrative; pre-approval is an estimate (28/36 DTI), not a lender decision.
- Contact Agent / pre-approval / subscribe store records in the database but do not send email yet.

## Coordinate and UTM filtering

Properties may store WGS84 latitude/longitude and WGS84 UTM zone, hemisphere, easting, and northing. The conversion is performed with `pyproj`; it uses EPSG 326xx in the north and 327xx in the south.

Apply migration/schema updates for an existing SQLite database without resetting listings:

```powershell
python -m app.migrations
```

Process already-crawled listings separately (this does not run during startup):

```powershell
python -m app.geocoding --batch-size 100
python -m app.geocoding --batch-size 100 --limit 500
python -m app.geocoding --batch-size 100 --reprocess
```

Configure `NOMINATIM_URL`, `GEOCODING_API_KEY`, `GEOCODING_USER_AGENT`, `GEOCODING_TIMEOUT`, `GEOCODING_RETRIES`, and `GEOCODING_RATE_LIMIT_SECONDS` in `.env`. The default provider is Nominatim/OpenStreetMap and requests are batched, retried, cached by address, and rate-limited. Do not run it against a provider whose bulk policy disallows the usage.

The property search endpoint accepts existing filters plus:

- UTM bounding box: `utm_zone`, `utm_hemisphere`, `utm_min_easting`, `utm_max_easting`, `utm_min_northing`, `utm_max_northing`
- GPS radius: `center_latitude`, `center_longitude`, `radius_miles` (geographically correct haversine distance)

Example:

```text
GET /api/properties?listing_type=buy&min_price=500000&utm_zone=10&utm_hemisphere=N&utm_min_easting=500000&utm_max_easting=550000&utm_min_northing=4100000&utm_max_northing=4200000&page=1&page_size=12
```
