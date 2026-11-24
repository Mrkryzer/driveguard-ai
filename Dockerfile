# DriveGuard AI — Production Container Deployment
FROM python:3.11-slim

# Prevent Python from writing .pyc files and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV YOLO_CONFIG_DIR=/app/.yolo

WORKDIR /app

# Install system dependencies for OpenCV, MediaPipe, audio and video processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ffmpeg \
    libsm6 \
    libxext6 \
    libgl1 \
    libglib2.0-0 \
    espeak-ng \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install PyTorch CPU build
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code and models
COPY . .

# Expose Streamlit default port
EXPOSE 8501

# Healthcheck to verify the web service is responding
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Launch DriveGuard AI Master Command Center
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
