FROM python:3.11-slim
RUN pip install --no-cache-dir requests psycopg2-binary
WORKDIR /app
COPY app.py /app/app.py
CMD ["python", "app.py"]
