FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements.txt from backend
COPY backend/requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy app.py from backend
COPY backend/app.py .

# Copy frontend
COPY frontend /app/frontend

EXPOSE 10000
CMD gunicorn --bind 0.0.0.0:${PORT:-10000} --timeout 120 app:app

