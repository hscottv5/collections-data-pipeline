# Run `make help` to see the targets.
PY ?= python
DB ?= postgresql://pipeline:pipeline@localhost:5432/collections

.PHONY: help setup up down reset generate load load-expected all psql test

help:            ## Show this help
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

setup:           ## Create .venv and install Python packages
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
	@echo "Now run: source .venv/bin/activate"

up:              ## Start Postgres in Docker
	docker compose up -d --wait

down:            ## Stop Postgres (keeps data)
	docker compose down

reset:           ## Stop Postgres and delete all its data
	docker compose down -v

generate:        ## Write fake lender files to data/
	$(PY) -m generator.generate

load:            ## Load data/incoming into raw tables
	$(PY) -m loader.load_raw

load-expected:   ## Load the answer key into the expected schema
	$(PY) -m loader.load_expected

all: up generate load load-expected  ## Start fresh: DB up, generate, load

psql:            ## Open a SQL prompt inside the Postgres container
	docker exec -it collections-postgres psql -U pipeline -d collections

test:            ## Run pytest
	$(PY) -m pytest -q
