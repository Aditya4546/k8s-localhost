# Small, official Python base image
FROM python:3.12-slim

# Keep output unbuffered so logs appear immediately in `kubectl logs`
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install Python dependencies first so Docker caches this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Flask app and HTML template
COPY app.py .
COPY templates ./templates

# Run as a non-root user (security best practice)
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

# Container listens on port 5000
EXPOSE 5000

# Use Gunicorn as a production WSGI server.
# 1 worker + 4 threads keeps the per-Pod request counter accurate;
# Kubernetes scales horizontally across multiple Pod replicas.
# Exec form ensures Gunicorn master is PID 1 inside the container.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "app:app"]
