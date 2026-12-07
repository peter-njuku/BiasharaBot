# ---- Build stage: install deps with uv ----
FROM python:3.12-slim AS builder

# Install uv (fast Python package manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy dependency files first for better Docker layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies into a local venv (skips installing the project itself for speed)
RUN uv sync --frozen --no-install-project --no-dev

# Copy the rest of the source code
COPY . .

# Install the project itself into the venv
RUN uv sync --frozen --no-dev


# ---- Runtime stage: small, secure, no build tools ----
FROM python:3.12-slim AS runtime

# tzdata is required for timezone("Africa/Nairobi") to work reliably in daily summaries
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user for security (prevents container breakout)
RUN useradd --create-home --uid 1000 appuser
WORKDIR /app

# Copy the ready-to-run venv and source code from the builder stage
COPY --from=builder --chown=appuser:appuser /app /app

# Set environment variables
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH="/app/src"

# Switch to the non-root user
USER appuser

# Entry point: run the bot. 
# (Matches your traceback path: src/biasharabot/bot.py)
CMD ["python", "src/biasharabot/telegram_bot.py"]
