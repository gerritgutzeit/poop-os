FROM --platform=$BUILDPLATFORM node:24-alpine AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
COPY frontend/ ./
ARG SOURCE_REVISION=main
RUN npm ci --no-fund --no-audit && VITE_SOURCE_REVISION="$SOURCE_REVISION" npm run build

FROM ghcr.io/home-assistant/base:3.24
RUN apk add --no-cache python3 py3-pip openssh-client-default
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages --require-hashes -r /tmp/requirements.txt
WORKDIR /opt/poop-os
COPY backend/app /opt/poop-os/app
COPY relay/server.py /opt/poop-os/relay/
COPY --from=frontend /src/dist /opt/poop-os/static
COPY run.sh /run.sh
RUN chmod a+x /run.sh
ENV PYTHONPATH=/opt/poop-os
ENV POOP_OS_STATIC_DIR=/opt/poop-os/static
CMD ["/run.sh"]
