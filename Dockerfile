FROM node:22-alpine AS web
WORKDIR /ui
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/ .
RUN npm run build

FROM python:3.12-slim
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server/ server/
COPY web/questions.json web/questions.json
COPY --from=web /ui/dist web/dist
RUN mkdir /srv/objects && chown 10001 /srv/objects && chmod 700 /srv/objects
USER 10001
CMD ["python","-m","uvicorn","server.app:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers"]
