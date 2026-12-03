FROM python:3.11-slim

WORKDIR /app

# Install system dependencies needed for WeasyPrint, psycopg2/asyncpg, etc.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz0b \
    libgdk-pixbuf-2.0-0 \
    shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

# Install calculation engine package
COPY engine /engine
RUN pip install --no-cache-dir --default-timeout=120 --retries 10 -e /engine

# Copy backend source and install python dependencies
COPY backend /app
RUN pip install --no-cache-dir --default-timeout=120 --retries 10 -e /app

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
