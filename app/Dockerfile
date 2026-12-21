FROM python:3.12-slim AS build
WORKDIR /src
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir --target=/opt/deps -r requirements.txt

FROM python:3.12-slim
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y pip setuptools
COPY --from=build /opt/deps /opt/deps
WORKDIR /srv
COPY service.py .
ARG APP_VERSION=dev
ARG APP_CHANNEL=
ENV APP_VERSION=$APP_VERSION APP_CHANNEL=$APP_CHANNEL \
    PYTHONPATH=/opt/deps PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 65534:65534
EXPOSE 8000
CMD ["python", "-m", "gunicorn", "--no-control-socket", "--bind", "0.0.0.0:8000", "service:make_app()"]
