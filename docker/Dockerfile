FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY configs ./configs
COPY scripts ./scripts
COPY src ./src

RUN pip install --no-cache-dir . google-cloud-storage

ENTRYPOINT ["python", "-m", "analogdex.infra.vertex_worker"]
