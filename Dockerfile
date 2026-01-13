# Use Alpine
FROM python:3.11-alpine

# Environment variables
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# System dependencies
RUN apk update && \
    apk add --no-cache \
        postgresql-client \
        bash \
        gcc \
        musl-dev \
        python3-dev && \
    rm -rf /var/cache/apk/*

# Install Python dependencies FIRST (layer cache friendly)
COPY requirements.txt .
RUN pip install --no-cache-dir --progress-bar off -r requirements.txt

# NOW copy the Django project (THIS WAS THE BUG)
COPY . .

# Collect static files (manage.py exists now ✅)
RUN python manage.py collectstatic --noinput

# ⚠️ Do NOT switch to nobody for now (breaks admin & migrations)
# USER nobody  ❌ remove this

# DO NOT use runserver in Docker (you already learned this 😉)
CMD ["gunicorn","dialog360.wsgi:application","--bind", "0.0.0.0:8000","--log-level", "info","--access-logfile", "-","--error-logfile", "-"]