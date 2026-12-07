# ---- Build stage: install deps with uv ----
FROM python:3.12-slim AS builder

# Install uv (fast Python package manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy dependency files first for better layer caching
COPY pyproject.toml uv.lock ./

# Install into a local venv (NOT system python, so we can copy it)
RUN uv sync --frozen --no-install-project --no-dev

# Copy the rest of the source
COPY . .

# Install the project itself (your package) into the venv
RUN uv sync --frozen --no-dev


# ---- Runtime stage: small, no build tools ----
FROM python:3.12-slim AS runtime

# tzdata is required for zoneinfo("Africa/Nairobi") to work reliably
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# Non-root user
RUN useradd --create-home --uid 1000 appuser
WORKDIR /app

# Copy the ready-to-run venv from builder
COPY --from=builder --chown=appuser:appuser /app /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER appuser

# Your entry point. Adjust module path to match your package layout.
CMD ["python", "-m", "biasharabot.bot"]
