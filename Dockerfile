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

FROM python-base AS backend
COPY --from=python-deps /opt/venv /opt/venv
COPY backend/ ./backend/
COPY alembic.ini ./
COPY migrations/ ./migrations/
RUN install -d -m 0700 -o nobody -g nogroup /var/lib/hardware-store/imports /var/lib/hardware-store/catalogs
USER nobody
CMD ["python", "-c", "import fastapi, psycopg, xlrd; print('Backend dependencies OK')"]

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
