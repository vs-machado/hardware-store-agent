# ÉFácil Ferragista

## Install dependencies

With `uv` and Python 3.10 installed, run the following from the project root:

```sh
export UV_PROJECT_ENVIRONMENT=.worktools/venv
uv sync --locked --python 3.10
uv run --locked python -c "import xlrd; print('xlrd:', xlrd.__version__)"
```

For the frontend, use Node.js 20.19 or later in the 20.x series, or Node.js 22.12 or later:

```sh
npm --prefix frontend ci
```

The resolved dependency versions are recorded in `uv.lock` and `frontend/package-lock.json`. The backend uses LlamaIndex Core and the `PGVectorStore` integration. The embedding and generation models have not yet been selected. The `pgvector` Python package does not install the extension on the PostgreSQL server.
