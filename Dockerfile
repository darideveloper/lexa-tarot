# Python 3.12 — same minor as every deployed Django project (parity over novelty).
# The patch level comes from this tag: docker-library builds CPython, so
# `apt upgrade` cannot bump it. Re-pull the base on patch days.
FROM python:3.12-slim

# Debian security updates — the floating base tag lags behind *-security.
RUN apt-get update && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY . /app/

RUN chmod +x /app/start.sh

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Pinned in requirements.txt — do not upgrade pip/setuptools/wheel here.
RUN pip install --no-cache-dir -r requirements.txt

# collectstatic must run as production (DEBUG=False). With STORAGE_AWS the
# static files go to the bucket, so every AWS_* value the settings read is
# declared as a build ARG (Coolify passes env vars as build args, but Docker
# only exposes the ones named here) and scoped to the collectstatic layer.
ARG STORAGE_AWS=False
ARG AWS_ACCESS_KEY_ID
ARG AWS_SECRET_ACCESS_KEY
ARG AWS_STORAGE_BUCKET_NAME
ARG AWS_S3_REGION_NAME
ARG AWS_S3_ENDPOINT_URL
ARG AWS_S3_CUSTOM_DOMAIN
ARG AWS_PROJECT_FOLDER
RUN SECRET_KEY=change-me-build-only-000000000000000000000000000000 \
    DEBUG=False \
    STORAGE_AWS=${STORAGE_AWS} \
    AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID} \
    AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY} \
    AWS_STORAGE_BUCKET_NAME=${AWS_STORAGE_BUCKET_NAME} \
    AWS_S3_REGION_NAME=${AWS_S3_REGION_NAME} \
    AWS_S3_ENDPOINT_URL=${AWS_S3_ENDPOINT_URL} \
    AWS_S3_CUSTOM_DOMAIN=${AWS_S3_CUSTOM_DOMAIN} \
    AWS_PROJECT_FOLDER=${AWS_PROJECT_FOLDER} \
    python manage.py collectstatic --noinput

EXPOSE 80

CMD ["./start.sh"]
