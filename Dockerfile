FROM python:3.12-slim-bookworm AS runtime

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /uvx /bin/

ENV BETFOLIO_DB=/data/betfolio.sqlite3 \
    BETFOLIO_DEV=0 \
    BETFOLIO_HOST=0.0.0.0 \
    BETFOLIO_MCP_PATH=/mcp \
    BETFOLIO_PORT=8080 \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml README.md uv.lock ./
COPY src ./src

RUN uv sync --frozen --no-dev \
    && uv cache clean \
    && groupadd --system betfolio \
    && useradd --system --gid betfolio --home-dir /app betfolio \
    && mkdir -p /data \
    && chown -R betfolio:betfolio /app /data

USER betfolio

EXPOSE 8080

CMD ["betfolio"]
