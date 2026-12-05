# backend：python:3.13-slim + uv（research.md D6：先装依赖再拷源码，利于缓存）
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

WORKDIR /app
ENV PYTHONUNBUFFERED=1

# 先拷依赖清单，锁定的依赖层可被 Docker 缓存
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY src ./src
COPY alembic ./alembic
COPY alembic.ini ./

# 启动：先迁移再起服务（main.py 于 T020 落地后即可运行）
CMD ["sh", "-c", "uv run alembic upgrade head && uv run uvicorn src.main:app --host 0.0.0.0 --port 8000"]
