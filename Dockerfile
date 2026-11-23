FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RIFT_STATE_DIR=/data
WORKDIR /app
COPY requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt && useradd --uid 10001 --create-home rift && mkdir /data && chown rift:rift /data
COPY rift ./rift
COPY web ./web
COPY corpora ./corpora
COPY lab/retrieval ./lab/retrieval
COPY retrieval_scenarios ./retrieval_scenarios
COPY trusted_records ./trusted_records
USER 10001
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--timeout", "60", "rift.web_app:create_app()"]
