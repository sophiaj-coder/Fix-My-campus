# Dockerfile for deploying FixMyCampus to Fly.io
FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the project
COPY . .

# Make sure the uploads folder exists inside the image
RUN mkdir -p static/uploads

# Seed the database at build time so the demo data is there on first boot.
# (Fly's filesystem may reset between deploys - this keeps the demo
# populated every time a fresh deploy happens.)
RUN python seed.py

EXPOSE 8080

# Run with gunicorn (production WSGI server) instead of the Flask dev server.
# app:app means "in app.py, use the variable named app"
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "app:app"]
