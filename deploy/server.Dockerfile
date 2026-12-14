# The Python side: API, worker, migrations and the admin scripts all run from this one image.
#   docker build -f deploy/server.Dockerfile -t rashiko-server .
# The build context is the repository root (see .dockerignore).

# ---------------------------------------------------------------- build
FROM python:3.12-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.9.7 /uv /usr/local/bin/uv
# A compiler, in case a dependency (e.g. pyswisseph) has no ready-made wheel for this platform.
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Dependencies first (cached until uv.lock changes), then our own packages.
COPY pyproject.toml uv.lock ./
COPY engine/pyproject.toml engine/
COPY interpret/pyproject.toml interpret/
COPY server/pyproject.toml server/
RUN uv sync --locked --no-dev --no-install-workspace
COPY engine engine
COPY interpret interpret
COPY server server
COPY scripts scripts
RUN uv sync --locked --no-dev

# The pinned, checksum-verified Swiss Ephemeris files are part of the image.
RUN .venv/bin/python scripts/fetch_ephemeris.py /app/.ephe

# DB-IP's City Lite database (CC BY 4.0), for the approximate city in the analytics. Refreshed
# when the month changes (deploy/update.sh passes it); a failed download only means no cities.
ARG GEOIP_MONTH=""
RUN .venv/bin/python scripts/fetch_geoip.py /app/geo "$GEOIP_MONTH"

# ---------------------------------------------------------------- run
FROM python:3.12-slim-bookworm
# Libraries WeasyPrint needs for the PDF reports, and the reports' font (same as CI).
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10001 --home-dir /app rashiko \
    && mkdir -p /data/blobs && chown rashiko /data/blobs
WORKDIR /app
COPY --from=build --chown=rashiko /app /app
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    JYOTISH_EPHE_PATH=/app/.ephe \
    GEOIP_PATH=/app/geo/dbip-city-lite.mmdb \
    BLOB_DIR=/data/blobs \
    LOG_FORMAT=json
USER rashiko
EXPOSE 8000
# The API sits behind the website and Caddy on a private network, so it trusts their
# X-Forwarded-For (the client address used by the rate limits). It is never published itself.
CMD ["uvicorn", "jyotish_server.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "2", "--proxy-headers", "--forwarded-allow-ips", "*"]
