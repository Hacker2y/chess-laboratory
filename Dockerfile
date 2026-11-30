FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl tar \
    && rm -rf /var/lib/apt/lists/*
# Official Stockfish 19 universal Linux x86-64 release includes its NNUE network.
RUN mkdir -p /opt/stockfish \
    && curl -fsSL "https://github.com/official-stockfish/Stockfish/releases/download/sf_19/stockfish-linux-x86-64-universal.tar.gz" -o /tmp/stockfish.tar.gz \
    && tar -xzf /tmp/stockfish.tar.gz -C /opt/stockfish \
    && rm /tmp/stockfish.tar.gz \
    && STOCKFISH_BIN="$(find /opt/stockfish -type f -name 'stockfish*' | head -n 1)" \
    && test -n "$STOCKFISH_BIN" \
    && chmod +x "$STOCKFISH_BIN" \
    && ln -sf "$STOCKFISH_BIN" /usr/local/bin/stockfish
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY analysis_core.py server.py ./
ENV STOCKFISH_PATH=/usr/local/bin/stockfish
EXPOSE 10000
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port \${PORT:-10000}"]
