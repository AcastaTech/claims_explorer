FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "fastapi>=0.115" "uvicorn>=0.30" "psycopg[binary]>=3.2" "psycopg-pool>=3.2"
COPY . explorer
RUN useradd --no-create-home web
USER web
CMD ["sh", "-c", "exec uvicorn explorer.app:app --host 0.0.0.0 --port ${PORT:-8080}"]
