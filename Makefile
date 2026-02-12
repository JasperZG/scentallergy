.PHONY: help install dev test lint format clean docker-build docker-run docker-stop train seed api

# Default target
help:
	@echo "ScentAllergy - Fragrance Allergen Prediction System"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Development:"
	@echo "  install     Install dependencies"
	@echo "  dev         Install with dev dependencies"
	@echo "  test        Run tests"
	@echo "  lint        Run linters"
	@echo "  format      Format code"
	@echo "  clean       Clean cache files"
	@echo ""
	@echo "Application:"
	@echo "  api         Start API server"
	@echo "  seed        Seed database with initial data"
	@echo "  train       Train ML models"
	@echo "  tune        Tune hyperparameters"
	@echo ""
	@echo "Docker:"
	@echo "  docker-build    Build Docker image"
	@echo "  docker-run      Run with docker-compose"
	@echo "  docker-stop     Stop containers"
	@echo "  docker-prod     Run production stack"
	@echo "  docker-logs     View container logs"

# Development
install:
	pip install -r requirements.txt

dev:
	pip install -r requirements.txt
	pip install -e .

test:
	pytest tests/ -v --cov=src --cov-report=term-missing

lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/ scripts/
	isort src/ tests/ scripts/

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true

# Application
api:
	python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

seed:
	python scripts/seed_database.py

train:
	python scripts/train_ml_models.py

tune:
	python scripts/tune_hyperparameters.py

train-synthetic:
	python scripts/train_ml_models.py --synthetic --samples 500

# Docker
docker-build:
	docker build -t scentallergy:latest .

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

docker-prod:
	docker-compose -f docker-compose.prod.yml up -d

docker-logs:
	docker-compose logs -f

docker-shell:
	docker-compose exec api /bin/bash

# Database
db-migrate:
	alembic upgrade head

db-revision:
	alembic revision --autogenerate -m "$(MSG)"

db-downgrade:
	alembic downgrade -1
