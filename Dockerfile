# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.13.6 AS uv

FROM python:3.10-slim-bookworm AS python-base
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /app

FROM python-base AS python-deps
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache --python /usr/local/bin/python

FROM python-deps AS embedding-deps
RUN uv sync --locked --no-dev --group semantic --no-cache --python /usr/local/bin/python \
    && apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

FROM node:22-bookworm-slim AS codex
RUN npm install --global @openai/codex@0.177.3 \
    && cp /usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-*/vendor/*/bin/codex /codex

FROM embedding-deps AS backend
COPY --from=codex /codex /usr/local/bin/codex
ENV STORE_CODEX_HOME=/var/lib/hardware-store/codex
RUN install -d -m 0700 -o nobody -g nogroup /var/lib/hardware-store/codex
COPY backend/ ./backend/
COPY alembic.ini ./
COPY migrations/ ./migrations/
RUN install -d -m 0700 -o nobody -g nogroup /var/lib/hardware-store/imports /var/lib/hardware-store/catalogs
USER nobody
CMD ["python", "-c", "import fastapi, psycopg, xlrd; print('Backend dependencies OK')"]

FROM embedding-deps AS semantic
COPY --from=codex /codex /usr/local/bin/codex
ENV STORE_CODEX_HOME=/var/lib/hardware-store/codex CODEX_HOME=/var/lib/hardware-store/codex
RUN install -d -m 0700 -o nobody -g nogroup /var/lib/hardware-store/codex
COPY backend/ ./backend/
USER nobody
CMD ["python", "-m", "backend.enrichment.semantic_worker"]

FROM python-deps AS worker
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers HOME=/tmp/worker
RUN uv sync --locked --no-dev --group worker --no-cache --python /usr/local/bin/python \
    && apt-get update && apt-get install -y --no-install-recommends libatomic1 \
    && playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/* \
    && install -d -m 0700 -o nobody -g nogroup /tmp/worker /var/lib/hardware-store/catalogs
COPY backend/ ./backend/
USER nobody

FROM node:22-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY biome.json /app/biome.json
USER node
CMD ["npm", "run", "check", "--", "../biome.json"]
