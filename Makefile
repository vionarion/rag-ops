.PHONY: fetch up down index eval test

fetch:
	bash scripts/fetch_corpus.sh

up:
	docker compose up -d postgres

down:
	docker compose down

index:
	.venv/bin/python scripts/build_index.py

eval:
	.venv/bin/python scripts/run_eval.py

test:
	.venv/bin/pytest -q
