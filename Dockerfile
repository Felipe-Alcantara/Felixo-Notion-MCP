# O servidor MCP hospedado (docs/HOSPEDADO.md). O Railway constrói este arquivo sozinho.
# O app local, a CLI e o MCP por stdio não usam contêiner.
FROM python:3.13-slim AS construcao
COPY --from=ghcr.io/astral-sh/uv:0.12.13 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# As dependências primeiro: mudar só o código não as instala de novo.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --locked --no-dev --extra servidor --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --extra servidor --no-editable

FROM python:3.13-slim
RUN useradd --system --no-create-home --shell /usr/sbin/nologin felixo
COPY --from=construcao /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
USER felixo
# Aplica as migrações e atende na porta de PORT.
CMD ["python", "-m", "felixo_notion_mcp.api.hospedado"]
