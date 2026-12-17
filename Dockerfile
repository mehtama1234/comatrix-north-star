FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8090 \
    COMATRIX_DATA_DIR=/data

RUN useradd --create-home --uid 10001 comatrix && mkdir -p /data && chown 10001:10001 /data
WORKDIR /app

COPY pyproject.toml README.md NORTH_STAR_VISION.md ./
COPY packages ./packages
COPY cli ./cli
COPY ventures ./ventures
COPY examples ./examples
COPY docs ./docs

USER comatrix
EXPOSE 8090
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8090/readyz', timeout=2)" || exit 1

CMD ["python", "cli/comatrix_cli.py", "serve", "--host", "0.0.0.0", "--port", "8090"]
