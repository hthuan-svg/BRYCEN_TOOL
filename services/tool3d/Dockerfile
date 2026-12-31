FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    USER=tool3d \
    HOME=/data \
    PYTHONPATH=/opt/tool3d:/opt/tool3d/app \
    BRYCEN_BPO3D_HOME=/data \
    BRYCEN_BPO3D_PORT=8770 \
    BRYCEN_BPO3D_STATUS_PORT=55195 \
    TOOL3D_AUTH_USERNAME_FILE=/run/secrets/tool3d_auth_username \
    TOOL3D_AUTH_PASSWORD_FILE=/run/secrets/tool3d_auth_password \
    JWT_SECRET_FILE=/run/secrets/tool3d_jwt_secret

RUN mkdir -p /opt/tool3d /data \
    && chown 10001:10001 /data

WORKDIR /opt/tool3d
COPY app/ ./app/
COPY core/ ./core/
COPY static/ ./static/
COPY ontology.json ./ontology.json

USER 10001:10001

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8770/health', timeout=2)"]

CMD ["python3", "app/server.py", "--no-browser"]
