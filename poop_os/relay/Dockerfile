FROM python:3.12-slim
ARG SOURCE_REVISION=main
LABEL org.opencontainers.image.source="https://github.com/gerritgutzeit/poop-os" org.opencontainers.image.revision=$SOURCE_REVISION
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt && mkdir /data && chown 10001 /data
WORKDIR /srv
COPY server.py manage.py .
USER 10001
CMD ["uvicorn","server:production","--factory","--host","0.0.0.0","--port","8080","--no-access-log"]
