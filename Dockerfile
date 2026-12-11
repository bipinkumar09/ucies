# Multi-stage Dockerfile for UCIES Ω∞
# Stage 1: Build dependencies
FROM python:3.13-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir --prefix=/install .

# Stage 2: Runtime
FROM python:3.13-slim AS runtime

# Create non-root user
RUN groupadd -r ucies && useradd -r -g ucies -d /app -s /sbin/nologin ucies

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY src/ ./src/
COPY registry/ ./registry/
COPY contracts/ ./contracts/

# Create data directory with proper permissions
RUN mkdir -p /app/data && chown -R ucies:ucies /app

# Switch to non-root user
USER ucies

# Expose port
EXPOSE 8000

# Health check — hits the /health HTTP endpoint (the real store probe).
# Requires curl (slim image ships it).
HEALTHCHECK --interval=30s --timeout=10s --start-period=8s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://localhost:8000/health', timeout=5)" || exit 1

# API server (the primary entry point for production)
ENTRYPOINT ["uvicorn", "ucies.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
CMD []

# CLI usage: docker run --rm ucies/api python -m ucies.cli [command]
