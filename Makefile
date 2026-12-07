# Batterie de tests obligatoire avant chaque push (voir AGENTS.md).
# Pré-requis unique : uv (https://docs.astral.sh/uv/).

.PHONY: test lint

lint:
	uvx ruff check apps/worker/src --select E9,F63,F7,F82

test: lint
	uvx pytest tests -q
