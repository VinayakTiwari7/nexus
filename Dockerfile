# ==========================================
# Multi-Stage Production Dockerfile for Nexus
# Stage 1: Build React/TypeScript Frontend
# Stage 2: Fast Python Backend with Static UI
# ==========================================

# --- Stage 1: Frontend Build ---
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# --- Stage 2: Production Backend & Unified Server ---
FROM python:3.11-slim AS production

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    HOST=0.0.0.0

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python backend requirements
COPY backend/requirements.txt /app/backend/
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend application source
COPY backend/ /app/backend/

# Copy built frontend assets to static serving directory
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

# Create ChromaDB data directory
RUN mkdir -p /app/backend/data/chroma_db

WORKDIR /app/backend

# Expose port (default 8000, dynamically overridden by cloud providers like Render / Railway via $PORT)
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
