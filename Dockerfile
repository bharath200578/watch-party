# Use official Python base image
FROM python:3.11-slim

# Install system dependencies (FFmpeg for video processing)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Collect static files and prepare media directories
RUN mkdir -p media/raw_videos media/hls
RUN python manage.py collectstatic --noinput || true

# Expose port and run Daphne (ASGI server for WebSockets)
EXPOSE 8000
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "watchparty.asgi:application"]