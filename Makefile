.PHONY: dev seed test lint e2e demo build down logs migrate eval-policylens clean help

PROJECT=Jan_Setu
API=http://localhost:8000

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

dev: ## Start all services (core + portal)
	@echo "🚀 Starting Jan Setu..."
	@test -f .env || cp .env.example .env
	docker compose --profile core --profile portal up --build -d --wait --wait-timeout 180
	@echo "⏳ Waiting for API to be ready..."
	@curl -fsS $(API)/health | python3 -m json.tool
	@curl -fsS http://localhost:3000/ >/dev/null
	@echo "✅ Jan Setu is running!"
	@echo "   Web: http://localhost:3000"
	@echo "   API: $(API)/api/docs"
	@echo "   Portal: http://localhost:5050"

seed: ## Load demo data into the database
	docker compose exec api python3 scripts/seed.py

test: ## Run API tests with isolated, temporary PostgreSQL and Redis
	@trap 'docker compose -f docker-compose.test.yml down' EXIT; \
	docker compose -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from test

lint: ## Lint Python and TypeScript
	docker compose exec -T api ruff check packages/ apps/api/ apps/workers/
	cd apps/web && npm run lint && npx tsc --noEmit

e2e: test ## Run end-to-end checks in the isolated suite

demo: ## Run the scripted demo path
	@echo "=== Jan Setu Demo ==="
	@echo "\n[1] Health check..."
	@curl -sf $(API)/health | python3 -m json.tool
	@echo "\n[2] PolicyLens — Upload demo policy..."
	@curl -sf -X POST $(API)/api/v1/policylens/documents \
	  -F "text=The State Scholarship Scheme 2026 provides up to 50000 rupees annually to SC/ST/OBC students with income below 8 lakh" \
	  -F "language=en" -F "doc_type=scheme" | python3 -m json.tool
	@echo "\n[3] FixMyCity — Report a pothole..."
	@curl -sf -X POST $(API)/api/v1/fixmycity/reports \
	  -F "description=Large pothole on MG Road" -F "category=pothole" \
	  -F "lat=12.9716" -F "lon=77.5946" | python3 -m json.tool
	@echo "\n[4] ServiceBot — List services..."
	@curl -sf $(API)/api/v1/servicebot/services | python3 -m json.tool
	@echo "\n[5] TruthShield — Verify a claim..."
	@curl -sf -X POST $(API)/api/v1/truthshield/verify/text \
	  -H "Content-Type: application/json" \
	  -d '{"text": "Government provides free rice to all BPL families"}' | python3 -m json.tool
	@echo "\n✅ Demo complete! See docs/DEMO_SCRIPT.md for the full guided journey."

build: ## Build all Docker images
	docker compose build

down: ## Stop all services
	docker compose --profile all down

clean: ## Stop and remove all data volumes
	docker compose --profile all down -v

logs: ## Tail logs from all services
	docker compose logs -f --tail=50

migrate: ## Run Alembic database migrations
	docker compose exec api alembic upgrade head

eval-policylens: ## Run PolicyLens eligibility eval suite
	docker compose exec api python3 evals/policylens/run_eval.py

worker: ## Start Celery worker separately
	docker compose --profile worker up -d

portal: ## Start mock portal separately
	docker compose --profile portal up -d
