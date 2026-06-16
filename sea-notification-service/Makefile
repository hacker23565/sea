.PHONY: install dev test lint build docker-build deploy

install:
	pip install -r requirements.txt -r requirements-dev.txt

dev:
	docker-compose up -d
	uvicorn src.api.main:app --reload --port 8080

test:
	pytest tests/unit/ tests/integration/ -v --cov=src --cov-report=html

test-unit:
	pytest tests/unit/ -v --cov=src

test-integration:
	pytest tests/integration/ -v

lint:
	ruff check src/ tests/
	ruff format --check src/ tests/
	bandit -r src/

build:
	docker build -t smart-energy-africa/sea-notification-service:latest .

push:
	docker push smart-energy-africa/sea-notification-service:latest

simulate:
	python -m src.simulator --module all --duration 3600

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .pytest_cache htmlcov .coverage
