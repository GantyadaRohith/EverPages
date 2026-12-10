# EverPages — native, Docker-free development tasks.
# Windows note: run these from Git Bash, or use the PowerShell scripts in scripts/.

PYTHON        ?= python
BACKEND       := backend
FRONTEND      := frontend
VENV          := $(BACKEND)/.venv
PY            := $(VENV)/Scripts/python
ifeq ($(OS),Windows_NT)
PY            := $(VENV)/Scripts/python.exe
else
PY            := $(VENV)/bin/python
endif

.PHONY: help setup venv install-backend install-frontend env \
        dev-backend dev-frontend dev test test-backend test-frontend \
        build init-db docs clean

help:
	@echo "EverPages development targets"
	@echo "  make setup            Create venv, install backend + frontend deps, copy .env"
	@echo "  make dev-backend      Run FastAPI with reload on 127.0.0.1:8000"
	@echo "  make dev-frontend     Run Vite on 127.0.0.1:5173"
	@echo "  make test             Run backend and frontend test suites"
	@echo "  make build            Typecheck and build the frontend"
	@echo "  make init-db          Create collections and indexes"
	@echo "  make clean            Remove caches and build output"

setup: venv install-backend install-frontend env
	@echo "Setup complete. Copy backend/.env and frontend/.env.local, then edit MONGODB_URI."

venv:
	@test -d $(VENV) || $(PYTHON) -m venv $(VENV)

install-backend: venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r $(BACKEND)/requirements.txt

install-frontend:
	cd $(FRONTEND) && npm install

env:
	@test -f .env || cp .env.example .env
	@test -f $(FRONTEND)/.env.local || cp $(FRONTEND)/.env.example $(FRONTEND)/.env.local
	@echo "Environment files ready."

dev-backend:
	cd $(BACKEND) && ../$(PY) -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

dev-frontend:
	cd $(FRONTEND) && npm run dev

test: test-backend test-frontend

test-backend:
	cd $(BACKEND) && ../$(PY) -m pytest -q

test-frontend:
	cd $(FRONTEND) && npm test

build:
	cd $(FRONTEND) && npm run build

init-db:
	cd $(BACKEND) && ../$(PY) ../scripts/init_db.py

clean:
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
	rm -rf $(FRONTEND)/dist $(BACKEND)/.pytest_cache
