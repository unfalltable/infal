# Minimal single-binary production image for Infal Flagship #1 (zero Node.js / zero Rust runtime required)
# Build from repository root after placing Linux x86_64/arm64 `infal` binary at ./bin/infal:
#   docker build -f examples/11-opc-order-and-control-hub/Dockerfile -t infal-opc-hub:latest .
FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -r -u 10001 -m infal

WORKDIR /app
COPY --chown=infal:infal bin/infal /usr/local/bin/infal
COPY --chown=infal:infal packages /app/packages
COPY --chown=infal:infal examples/11-opc-order-and-control-hub /app/examples/11-opc-order-and-control-hub

RUN chmod +x /usr/local/bin/infal && mkdir -p /app/data && chown -R infal:infal /app/data

USER infal
EXPOSE 4320

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -fsS http://127.0.0.1:4320/readyz || exit 1

STOPSIGNAL SIGTERM

ENTRYPOINT ["/usr/local/bin/infal"]
CMD ["serve", "/app/examples/11-opc-order-and-control-hub/main.infal", \
     "--host", "0.0.0.0", "--port", "4320", "--workers", "4", \
     "--sandbox", "/app/data", \
     "--web", "/app/examples/11-opc-order-and-control-hub/web", \
     "--drain-timeout", "15", \
     "--access-log", \
     "--record-traffic", "/app/data/recorded_traffic.jsonl"]
