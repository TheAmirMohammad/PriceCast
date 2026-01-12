.PHONY: install test lint type backtest up
install: ; uv sync
test: ; uv run pytest -q
lint: ; uv run ruff check pricecast tests
type: ; uv run mypy pricecast
backtest: ; uv run pricecast ingest && uv run pricecast train
up: ; docker compose up --build
