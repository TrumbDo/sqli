FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY config.py init_db.py ./
COPY webapp ./webapp
COPY dashboard ./dashboard
COPY ids ./ids

EXPOSE 5000 5001

