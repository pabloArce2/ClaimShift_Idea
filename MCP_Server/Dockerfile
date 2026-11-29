FROM python:3.13-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY claimshift ./claimshift

# Render and most hosts set PORT; the server listens on it (default 8000).
EXPOSE 8000
CMD ["python", "-m", "claimshift.server"]
