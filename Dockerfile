FROM node:24-bookworm-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN npm install --global pnpm@11.25.0 && pnpm install --frozen-lockfile
COPY frontend/index.html frontend/vite.config.js ./
COPY frontend/src ./src
RUN pnpm build

FROM python:3.14-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt \
    && groupadd --gid 10001 pokemon \
    && useradd --uid 10001 --gid pokemon --no-create-home pokemon \
    && install -d -o pokemon -g pokemon /data /backups
COPY backend/app ./app
COPY --from=frontend /build/frontend/dist /app/frontend/dist
COPY deploy/backup.py /app/deploy/backup.py
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "--factory", "app.main:create_app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
