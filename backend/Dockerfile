FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for psycopg2, matplotlib, fonts, curl
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    libhdf5-dev \
    freetype2-demos \
    libfreetype6-dev \
    libpng-dev \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . /app

RUN mkdir -p /app/uploads /app/exports /app/models && chmod -R 777 /app/uploads /app/exports /app/models

EXPOSE 8000

CMD ["sh", "-c", "python -m app.seeds.seed_data || true; exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
