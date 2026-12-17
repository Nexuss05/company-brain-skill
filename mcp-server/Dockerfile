# Company Brain MCP server (read-only). Build from the repository root:
#   docker build -f mcp-server/Dockerfile -t company-brain-mcp .
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 brain

WORKDIR /app
COPY skills/company-brain/scripts/brainlib /app/brainlib
COPY skills/company-brain/scripts/mcp_server.py /app/mcp_server.py

ENV BRAIN_LIB=/app \
    BRAIN_VAULT=/data/vault \
    BRAIN_PULL_SECONDS=300 \
    PORT=8080 \
    PYTHONUNBUFFERED=1

RUN mkdir -p /data && chown brain:brain /data
USER brain
EXPOSE 8080
CMD ["python3", "/app/mcp_server.py", "--http"]
