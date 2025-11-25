# Azure Visitor Monitor - Docker Container Configuration
# ======================================================
# This Dockerfile creates a containerized environment for the Flask application
# It uses Python 3.11 slim image for a smaller footprint and faster deployment

# Base Image: Python 3.11 slim (Debian-based, minimal Python installation)
# The 'slim' variant reduces image size by excluding unnecessary packages
FROM python:3.11-slim

# Set the working directory inside the container
# All subsequent commands will run from this directory
WORKDIR /app

# Install Python dependencies
# Copy requirements.txt first (before other files) to leverage Docker layer caching
# If requirements.txt hasn't changed, Docker will use the cached layer
COPY requirements.txt .

# Install Python packages listed in requirements.txt
# --no-cache-dir: Don't cache pip packages, reduces image size
# This installs Flask and gunicorn (production WSGI server)
RUN pip install --no-cache-dir -r requirements.txt

# Copy all application files into the container
# This includes app.py, templates/, static/, etc.
COPY . .

# Create directory for database storage
# The SQLite database file will be stored here
# In production, you may want to mount a volume to this directory for data persistence
RUN mkdir -p /app/data

# Expose port 5000 to the host
# This tells Docker that the container listens on port 5000
# The Flask app is configured to run on this port
EXPOSE 5000

# Health check configuration
# Docker will run this command periodically to verify the container is healthy
# --interval=30s: Check every 30 seconds
# --timeout=3s: Wait max 3 seconds for response
# --start-period=5s: Give app 5 seconds to start before first check
# --retries=3: Mark unhealthy after 3 consecutive failures
# The check makes an HTTP request to /health endpoint
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000/health')" || exit 1

# Run the application using gunicorn (production WSGI server)
# gunicorn: Production-ready Python WSGI HTTP server
# --bind 0.0.0.0:5000: Listen on all network interfaces, port 5000
# --workers 2: Use 2 worker processes to handle concurrent requests
# --threads 4: Each worker uses 4 threads (total 8 threads)
# app:app: Module name is 'app', Flask instance is 'app'
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "app:app"]
