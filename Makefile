# Makefile for homechef-agent

.PHONY: install playground run test lint

install:
	python -m uv sync

playground:
	python -m uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents

run:
	python -m uv run python -m app.agent_runtime_app

test:
	python -m uv run pytest

lint:
	python -m uv run ruff check app
