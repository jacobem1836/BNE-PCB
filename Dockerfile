FROM python:3.11-slim

WORKDIR /app

# Install dependencies first for layer caching
COPY api/requirements.txt /app/api/requirements.txt
RUN pip install --no-cache-dir -r /app/api/requirements.txt

# Copy the api package (includes data/ subdir)
COPY api/ /app/api/

# Healthcheck: hits /health on the same port
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3)" || exit 1

EXPOSE 8080

CMD ["gunicorn", "--workers=1", "--threads=2", "--bind=0.0.0.0:8080", "--access-logfile=-", "api.app:app"]
