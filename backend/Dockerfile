FROM python:3.12-slim

WORKDIR /app

# System deps for healthchecks + sqlite tooling
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first for layer caching
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e .

# Copy application code
COPY app ./app
COPY scripts ./scripts

# Persistent volume mount point (Fly volumes)
RUN mkdir -p /data

ENV DATABASE_URL=sqlite:////data/prescreen.db
ENV HOST=0.0.0.0
ENV PORT=8000
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
