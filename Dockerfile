FROM python:3.11-slim-bookworm

ARG APP_VERSION=1.0.0
ENV APP_VERSION=${APP_VERSION} \
    ENVIRONMENT=dev \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY app/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY app/main.py ./main.py

USER 10001:10001
EXPOSE 5000
CMD ["gunicorn", "--no-control-socket", "--workers", "1", "--bind", "0.0.0.0:5000", "main:app"]
