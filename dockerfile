FROM python:3.13-slim

# 1. Essential system libs for DB drivers
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 2. Install dependencies globally
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Copy application code
COPY . .

# 4. Standard Port
EXPOSE 4000

# 5. Production Config
ENV PYTHONUNBUFFERED=1

# 6. Run it directly
CMD ["gunicorn", "--bind", "0.0.0.0:4000", "--workers", "3", "main:app"]