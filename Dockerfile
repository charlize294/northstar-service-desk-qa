FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml README.md ./
COPY app ./app
COPY migrations ./migrations
RUN pip install --upgrade pip && pip install .


FROM python:3.12-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd --system --gid 10001 qafusion \
    && useradd --system --uid 10001 --gid qafusion --create-home qafusion

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY --chown=qafusion:qafusion alembic.ini ./alembic.ini
COPY --chown=qafusion:qafusion app ./app
COPY --chown=qafusion:qafusion migrations ./migrations
COPY --chown=qafusion:qafusion scripts ./scripts

USER qafusion
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
