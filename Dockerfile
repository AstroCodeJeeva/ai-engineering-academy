FROM node:22-alpine AS frontend-build
WORKDIR /build
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home academy
COPY backend/app ./app
COPY backend/deploy.py ./deploy.py
COPY --from=frontend-build /build/dist ./dist
USER academy
ENV PYTHONUNBUFFERED=1
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn deploy:app --host 0.0.0.0 --port ${PORT:-10000}"]
