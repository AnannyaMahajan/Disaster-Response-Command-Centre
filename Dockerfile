# Production-grade multi-stage Docker build for DRCC
FROM python:3.12-slim AS base

# Prevent Python from writing pyc files and buffer stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies & pip requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create unprivileged user for security compliance (Least Privilege Principle)
RUN adduser --disabled-password --gecos "" --uid 10001 appuser

# Copy application code
COPY . /app

# Ensure directories for persistence exist & set ownership
RUN mkdir -p /app/data /app/reports /app/logs /app/backups \
    && chown -R appuser:appuser /app

USER appuser

# Healthcheck to verify system integrity
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import utils; utils.JSONDataManager.ensure_directories()" || exit 1

# Launch application in Web Dashboard mode
CMD ["python", "main.py", "--web"]
