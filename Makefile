.PHONY: help sync data baselines eval demo test lint

help:
	@echo "Targets: sync data baselines eval demo test lint"

sync:
	uv sync --all-extras

data:
	uv run python scripts/download.py

baselines:
	@echo "TODO: run RCAEval baselines -> experiments/"

eval:
	@echo "TODO: compute metrics over experiments/ -> experiments/*.md"

demo:
	@echo "TODO: docker compose -f demo/docker-compose.yml up"

test:
	uv run pytest

lint:
	uv run ruff check .
