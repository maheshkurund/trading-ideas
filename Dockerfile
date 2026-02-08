# =============================================================================
# Stock AI Trading Tool - Dockerfile
# =============================================================================
# Multi-stage build for optimized image size
# Supports both CPU and GPU (NVIDIA) variants
#
# Build:
#   docker build -t stock-ai:latest .
#
# Run:
#   docker run -d --name stock-ai stock-ai:latest
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Builder
# -----------------------------------------------------------------------------
FROM python:3.11-slim-bookworm AS builder

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# -----------------------------------------------------------------------------
# Stage 2: Runtime
# -----------------------------------------------------------------------------
FROM python:3.11-slim-bookworm AS runtime

# Labels
LABEL maintainer="Stock AI Tool" \
      version="1.0.0" \
      description="Personal AI-powered stock analysis for Indian markets"

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    TZ=Asia/Kolkata \
    # Default configuration profile
    STOCK_AI_PROFILE=default \
    # Disable GPU for smaller image (override with docker-compose)
    CUDA_VISIBLE_DEVICES=""

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create non-root user for security
RUN groupadd -r stockai && useradd -r -g stockai stockai

# Create application directories
RUN mkdir -p /app/stock_ai/data \
             /app/stock_ai/models \
             /app/logs \
             /app/configs \
    && chown -R stockai:stockai /app

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=stockai:stockai stock_ai/ /app/stock_ai/
COPY --chown=stockai:stockai main.py /app/
COPY --chown=stockai:stockai configs/ /app/configs/

# Switch to non-root user
USER stockai

# Health check
HEALTHCHECK --interval=5m --timeout=30s --start-period=60s --retries=3 \
    CMD python -c "from stock_ai.config import CONFIG; print('OK')" || exit 1

# Default command
CMD ["python", "main.py"]

# -----------------------------------------------------------------------------
# Build variants:
# 
# CPU only (default):
#   docker build -t stock-ai:cpu .
#
# With GPU support:
#   docker build --build-arg USE_GPU=true -t stock-ai:gpu .
# -----------------------------------------------------------------------------
