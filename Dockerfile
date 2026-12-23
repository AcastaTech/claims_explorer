FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "httpx>=0.27" "pyogrio==0.13.0" "pyarrow>=17" "shapely>=2" "psycopg[binary]>=3.2" "google-cloud-storage>=2.18"
COPY loader loader
ENTRYPOINT ["python", "-m", "loader"]
