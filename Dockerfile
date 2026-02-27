FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml README.md ./
COPY pricecast ./pricecast
RUN uv pip install --system --no-cache .
COPY data ./data
ENV PRICECAST_DATA_DIR=/app/data/raw
EXPOSE 8000
CMD ["pricecast", "serve"]
