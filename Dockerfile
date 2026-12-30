FROM python:3.12-slim AS api
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && mkdir -p /app/data/build
COPY config/ config/
COPY pipeline/ pipeline/
COPY api.py ./
USER 10001:10001
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8000"]

FROM node:24-bookworm-slim AS web
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
ARG API_ORIGIN=http://api:8000
ENV API_ORIGIN=$API_ORIGIN
RUN npm run prepare-model && npm run build && chown -R node:node .next
ENV NODE_ENV=production
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","0.0.0.0","-p","3000"]
