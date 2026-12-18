# Infal 27-Tool MCP Safety Gate Container (Glama / Docker compatible)
# Fetches the latest official verified Linux binary from GitHub Releases, verifies SHA-256,
# drops privileges to non-root user `infal`, and serves stdio MCP (`infal mcp`).
FROM debian:bookworm-slim

ARG INFAL_VERSION=latest

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && ARCH="$(dpkg --print-architecture)" \
    && case "$ARCH" in \
         amd64) TARGET="linux-x86_64" ;; \
         arm64) TARGET="linux-arm64" ;; \
         *) echo "Unsupported architecture: $ARCH" >&2; exit 1 ;; \
       esac \
    && if [ "$INFAL_VERSION" = "latest" ]; then \
         LATEST_URL="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/unfalltable/infal/releases/latest)"; \
         VER="${LATEST_URL##*/}"; \
       else \
         VER="$INFAL_VERSION"; \
       fi \
    && BIN_NAME="infal-${VER}-${TARGET}" \
    && BASE_URL="https://github.com/unfalltable/infal/releases/download/${VER}" \
    && mkdir -p /tmp/infal-dl \
    && curl -fsSL "${BASE_URL}/${BIN_NAME}" -o "/tmp/infal-dl/${BIN_NAME}" \
    && curl -fsSL "${BASE_URL}/SHA256SUMS.txt" -o "/tmp/infal-dl/SHA256SUMS.txt" \
    && (cd /tmp/infal-dl && grep " ${BIN_NAME}\$" SHA256SUMS.txt | sha256sum -c -) \
    && install -m 0755 "/tmp/infal-dl/${BIN_NAME}" /usr/local/bin/infal \
    && rm -rf /tmp/infal-dl \
    && useradd --create-home --shell /bin/sh infal

USER infal
WORKDIR /workspace

ENTRYPOINT ["/usr/local/bin/infal", "mcp"]
