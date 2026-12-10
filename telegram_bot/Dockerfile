FROM node:22-alpine AS player-assets
WORKDIR /build
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY scripts ./scripts
COPY src ./src
RUN npm run build:player

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=player-assets /build/static ./static
RUN mkdir -p /app/data /app/media/posters
EXPOSE 8000
CMD ["python", "main.py"]
