# AlphaQuant AI - Production Multi-Stage Dockerfile
# Base Image: Python 3.12 Slim

FROM python:3.12-slim AS builder

WORKDIR /app

# Install build tools and system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir --upgrade pip wheel && \
    pip install --no-cache-dir .

# --- Final Production Stage ---
FROM python:3.12-slim AS runtime

WORKDIR /app

# Install runtime C libraries for PostgreSQL and system health
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    procps \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create unprivileged application user
RUN groupadd -g 999 alphaquant && \
    useradd -r -u 999 -g alphaquant alphaquant && \
    mkdir -p /app/logs /app/backups && \
    chown -R alphaquant:alphaquant /app

# Copy installed Python packages from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy source code and scripts
COPY --chown=alphaquant:alphaquant . /app

USER alphaquant

ENV PYTHONPATH=/app/src

EXPOSE 8000 9090

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "alphaquant.presentation.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
