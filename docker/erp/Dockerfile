# syntax=docker/dockerfile:1.7
# K8-01: multi-stage, non-root ERP image built on the official Odoo image.
ARG ODOO_VERSION=18.0

# ---------------------------------------------------------------------------
# Stage 1: build wheels for extra Python dependencies (compilers stay here)
# ---------------------------------------------------------------------------
FROM odoo:${ODOO_VERSION} AS builder
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential python3-dev \
 && rm -rf /var/lib/apt/lists/*
COPY requirements-extra.txt /tmp/requirements-extra.txt
RUN python3 -m pip wheel --no-cache-dir --wheel-dir /wheels -r /tmp/requirements-extra.txt

# ---------------------------------------------------------------------------
# Stage 2: runtime
# ---------------------------------------------------------------------------
FROM odoo:${ODOO_VERSION}
ARG ODOO_VERSION
ARG VCS_REF=unknown
LABEL org.opencontainers.image.title="odoo-reliability-platform-erp" \
      org.opencontainers.image.description="Odoo Community ${ODOO_VERSION} for Odoo Reliability Platform" \
      org.opencontainers.image.source="https://github.com/Anasoufkir/odoo-reliability-platform" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.licenses="LGPL-3.0"

USER root
COPY --from=builder /wheels /wheels
RUN python3 -m pip install --no-cache-dir --no-index --find-links=/wheels --break-system-packages /wheels/* \
 && rm -rf /wheels \
 && apt-get update \
 && apt-get upgrade -y \
 && rm -rf /var/lib/apt/lists/*

COPY --chown=odoo:odoo addons/ /mnt/extra-addons/
COPY --chown=root:odoo odoo.conf /etc/odoo/odoo.conf

USER odoo
EXPOSE 8069 8072
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8069/web/health || exit 1
