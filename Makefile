.PHONY: help install demo api ui eval test lint clean fetch-data

PY := .venv/bin/python
PIP := .venv/bin/pip

help:
	@echo "TourMind commands:"
	@echo "  make install     Install Python deps into .venv"
	@echo "  make demo        Seed SQLite warehouse + doc index (offline)"
	@echo "  make api         Run FastAPI on :8504"
	@echo "  make ui          Run Streamlit chat UI on :8505"
	@echo "  make ops         Run Agent Ops Console on :8506"
	@echo "  make eval        Run golden-set evaluation"
	@echo "  make test        Run pytest"
	@echo "  make lint        Run ruff"
	@echo "  make fetch-data  Optional data fetch (demo uses bundled cache)"

install:
	python3 -m venv .venv
	$(PIP) install -r requirements-dev.txt

demo:
	TOURMIND_OFFLINE=true $(PY) -m scripts.seed_demo

api:
	.venv/bin/uvicorn app.api:app --reload --port 8504

ui:
	TOURMIND_OFFLINE=true .venv/bin/streamlit run ui/streamlit_app.py --server.port 8505

ops:
	@echo "Ops Console is a page inside the main app — run: make ui"
	@echo "Then use the sidebar or 'Open Agent Ops Console' link."

eval:
	TOURMIND_OFFLINE=true $(PY) -m scripts.evaluate

test:
	TOURMIND_OFFLINE=true .venv/bin/pytest -q

lint:
	.venv/bin/ruff check app scripts tests ui

fetch-data:
	$(PY) -m scripts.fetch_data

clean:
	rm -rf data/index data/warehouse.db data/models .pytest_cache .ruff_cache
