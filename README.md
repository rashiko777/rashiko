# Rashiko

The source code of [rashiko.com](https://rashiko.com): Vedic astrology (Jyotish) birth charts and
Kundli reports, calculated with the Swiss Ephemeris and made as PDFs.

| Folder | What it is |
|---|---|
| `engine/` | The calculations: planet positions, houses, divisional charts, dashas, strengths |
| `interpret/` | The rules that turn a chart into readings |
| `server/` | API, report worker, PDF reports |
| `web/` | The website (Next.js) |
| `deploy/` | Docker Compose, Caddy and backups, as run on the live site |
| `scripts/` | Setup and admin scripts |

## Running it

With Docker: copy `deploy/.env.example` to `deploy/.env`, fill in the values it explains, then

```sh
docker compose -f deploy/compose.yaml up -d --build
docker compose -f deploy/compose.yaml exec api python scripts/load_places.py --data-dir /tmp/geonames
docker compose -f deploy/compose.yaml exec api python scripts/import_rules.py
```

## Licence

AGPL-3.0 (`LICENSE`). The Swiss Ephemeris is used under its AGPL licence; place names come from
GeoNames (CC BY 4.0). See `NOTICE.md` for all third-party notices.
