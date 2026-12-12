.DEFAULT_GOAL := help
SHELL := /bin/sh

COMPOSE_DEV := docker compose --env-file .env -f deploy/compose.base.yml -f deploy/compose.dev.yml -f deploy/compose.ml.yml --profile n1 --profile n2 --profile n3 --profile n4
COMPOSE_TWO := docker compose --env-file .env --env-file deploy/env/node1.env -f deploy/compose.base.yml -f deploy/compose.node1.yml -f deploy/compose.ml.yml -f deploy/compose.node2.yml --profile n1 --profile n2 --profile promtail
COMPOSE_NODE1 := docker compose --env-file .env --env-file deploy/env/node1.env -f deploy/compose.base.yml -f deploy/compose.node1.yml
COMPOSE_NODE2 := docker compose --env-file .env --env-file deploy/env/node2.env -f deploy/compose.base.yml -f deploy/compose.ml.yml -f deploy/compose.node2.yml
COMPOSE_NODE3 := docker compose --env-file .env --env-file deploy/env/node3.env -f deploy/compose.base.yml -f deploy/compose.node3.yml
COMPOSE_NODE4 := docker compose --env-file .env --env-file deploy/env/node4.env -f deploy/compose.base.yml -f deploy/compose.node4.yml
COMPOSE_CLUSTER := docker compose --env-file .env --env-file deploy/env/node1.env -f deploy/compose.base.yml
STREAM_GROUP ?= ohlcv-builder-replay
PREFECT_WORK_POOL ?= local-process
C3B_AS_OF ?= 2026-11-17T00:00:00Z
BACKFILL_START ?= 2026-11-10
BACKFILL_END ?= 2026-12-11
BACKFILL_SOCIAL_START ?= 2026-11-13
BACKFILL_SOCIAL_END ?= 2026-12-11

ifeq ($(OS),Windows_NT)
PYTHON := .venv/Scripts/python.exe
PYTHON_BOOT ?= python
else
PYTHON := .venv/bin/python
PYTHON_BOOT ?= python3.11
endif

.PHONY: help setup secrets dev-up dev-down reset doctor health bootstrap compose-config two-node-config node1-config node2-config node3-config node4-config three-node-config four-node-config node1-up node2-up node3-up node4-up node1-down node2-down node3-down node4-down two-node-local two-node-local-down lint test ci ingest-once ingest-live replay stream stream-once stream-lag transform prefect-deploy prefect-worker quality gold e2e-smoke smoke test-cov backup restore serving serving-counts api-dev dashboard-dev e2e-m1 reconcile obs-up obs-down metrics-check certs users governance governance-up catalog-dev scan-w2c c3b-feast-build c3b-feast-apply c3b-parity c3b-drift c3b-per-symbol c3b-promotion c3b-feature-age docs c3c-nodes c3c-nodes-live c3c-acl c3c-loki c3c-migrate c3c-governance c3c-catalog c3c-lifecycle c3c-docs

help:
	@echo "BMIP targets:"
	@echo "  setup        Create .venv and install dependencies"
	@echo "  secrets      Generate .env with random local secrets (once)"
	@echo "  certs        Create the local CA and wildcard Traefik certificate"
	@echo "  users        Write Traefik users.htpasswd from BMIP_UI_USERS"
	@echo "  dev-up       Start the dev profile and bootstrap storage"
	@echo "  dev-down     Stop the dev profile"
	@echo "  reset        Remove dev volumes and redeploy clean"
	@echo "  doctor       Check every service and print health evidence"
	@echo "  bootstrap    Create MinIO buckets/users and Lakekeeper namespaces"
	@echo "  compose-config  Validate the dev compose file"
	@echo "  node1-up     Start N1 (edge, storage, query)"
	@echo "  node2-up     Start N2 (processing, orchestration, ML)"
	@echo "  node3-up     Start N3 (governance, UI, docs)"
	@echo "  node4-up     Start N4 (observability, security)"
	@echo "  nodeN-down   Stop a node compose project"
	@echo "  three-node-config / four-node-config  Validate a composed cluster"
	@echo "  two-node-local  Run N1+N2 on one host"
	@echo "  lint         Run ruff and sqlfluff"
	@echo "  test         Run unit and contract tests"
	@echo "  ci           Local mirror of the CI gate"
	@echo "  ingest-once  Replay one trade and one post batch"
	@echo "  ingest-live  Read a few records from the live sources"
	@echo "  replay       Replay fixtures without writing evidence"
	@echo "  stream       Run the market stream processor until stopped"
	@echo "  stream-once  Drain market.trades and exit"
	@echo "  stream-lag   Print committed offsets and consumer lag"
	@echo "  transform    Run dbt silver and gold"
	@echo "  prefect-deploy  Create work pool and deploy Prefect flows"
	@echo "  prefect-worker  Start the local Prefect worker"
	@echo "  quality      Run the GX checkpoint"
	@echo "  gold         Build gold marts and publish to Iceberg"
	@echo "  e2e-smoke    Health + replay + bronze + ledger smoke"
	@echo "  serving      Load gold into the serving schema"
	@echo "  serving-counts  Print serving table counts"
	@echo "  api-dev      Run the Query API on the host (port 8000)"
	@echo "  dashboard-dev   Run Streamlit on the host (port 8501)"
	@echo "  e2e-m1       M1 gate: bronze -> silver -> gold -> serving -> API"
	@echo "  reconcile    API vs serving SQL vs Iceberg"
	@echo "  backup       Back up PostgreSQL databases"
	@echo "  restore      Restore from the latest backup manifest"
	@echo "  obs-up       Start Prometheus, Alertmanager, Grafana, exporters"
	@echo "  obs-down     Stop the observability services"
	@echo "  metrics-check  Check scrape targets and pipeline metrics"
	@echo "  governance   Apply ops schema, seed registry, seed RBAC keys"
	@echo "  governance-up  Start postgres-gov, Marquez API, and Marquez web"
	@echo "  catalog-dev  Run the catalog portal on port 8502"
	@echo "  scan-w2c     PII, port, gitleaks, TLS, RBAC, and ACL scan"
	@echo "  c3b-*        Feast build/apply, parity, drift, promotion, feature age"
	@echo "  docs         Build and host dbt/GX docs"
	@echo "  c3c-*        Node/ACL/Loki/migrate/governance/catalog/lifecycle checks"

$(PYTHON):
	$(PYTHON_BOOT) -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev,ml,dashboard]"

setup: $(PYTHON)

secrets: $(PYTHON)
	@$(PYTHON) scripts/gen_env.py --merge

certs: $(PYTHON)
	@$(PYTHON) scripts/gen_certs.py

users: $(PYTHON)
	@$(PYTHON) scripts/gen_htpasswd.py

governance: $(PYTHON)
	@$(PYTHON) scripts/w2c_migrate.py
	@$(PYTHON) scripts/w2c_seed_registry.py
	@$(PYTHON) scripts/w2c_seed_keys.py
	@$(PYTHON) scripts/c3c_migrate.py

governance-up: certs users
	$(COMPOSE_DEV) --profile governance up -d postgres-gov marquez marquez-web

catalog-dev: $(PYTHON)
	$(PYTHON) -m streamlit run src/bmip/catalog/app.py --server.port 8502



scan-w2c: $(PYTHON)
	$(PYTHON) scripts/w2c_scan.py

dev-up: secrets certs users
	$(COMPOSE_DEV) up -d --build
	$(PYTHON) scripts/doctor.py --wait --services-only --timeout 300
	$(MAKE) bootstrap
	$(PYTHON) scripts/doctor.py --evidence

dev-down:
	$(COMPOSE_DEV) down --remove-orphans

reset:
	$(COMPOSE_DEV) down -v --remove-orphans
	$(MAKE) dev-up

doctor: $(PYTHON)
	@$(PYTHON) scripts/doctor.py --evidence

health: doctor

bootstrap:
	$(COMPOSE_DEV) --profile bootstrap run --rm minio-init
	$(COMPOSE_DEV) --profile bootstrap run --rm lakekeeper-bootstrap

compose-config: secrets
	@$(COMPOSE_DEV) config --quiet
	@echo "dev compose config valid"

two-node-config: secrets
	@$(COMPOSE_TWO) config --quiet
	@echo "two-node compose config valid"

node1-config: secrets
	@$(COMPOSE_NODE1) --profile n1 --profile promtail config --quiet
	@echo "node1 compose config valid"

node2-config: secrets
	@$(COMPOSE_NODE2) --profile n2 --profile promtail config --quiet
	@echo "node2 compose config valid"

node3-config: secrets
	@$(COMPOSE_NODE3) --profile n3 --profile governance --profile docs --profile promtail config --quiet
	@echo "node3 compose config valid"

node4-config: secrets
	@$(COMPOSE_NODE4) --profile n4 --profile loki --profile promtail config --quiet
	@echo "node4 compose config valid"

three-node-config: secrets
	@BMIP_BIND_ADDRESS=127.0.0.1 BMIP_EDGE_BIND_ADDRESS=127.0.0.1 \
		$(COMPOSE_CLUSTER) -f deploy/compose.node1.yml -f deploy/compose.node2.yml \
		-f deploy/compose.node3.yml --profile n1 --profile n2 --profile n3 \
		--profile governance --profile docs --profile promtail config --quiet
	@echo "three-node compose config valid"

four-node-config: secrets
	@BMIP_BIND_ADDRESS=127.0.0.1 BMIP_EDGE_BIND_ADDRESS=127.0.0.1 \
		$(COMPOSE_CLUSTER) -f deploy/compose.node1.yml -f deploy/compose.node2.yml \
		-f deploy/compose.node3.yml -f deploy/compose.node4.yml \
		--profile n1 --profile n2 --profile n3 --profile n4 \
		--profile governance --profile docs --profile loki --profile promtail config --quiet
	@echo "four-node compose config valid"

node1-up: node1-config
	$(COMPOSE_NODE1) --profile n1 --profile promtail --profile bootstrap up -d

node2-up: node2-config
	$(COMPOSE_NODE2) --profile n2 --profile promtail up -d

node3-up: node3-config
	$(COMPOSE_NODE3) --profile n3 --profile governance --profile docs --profile promtail up -d

node4-up: node4-config
	$(COMPOSE_NODE4) --profile n4 --profile loki --profile promtail up -d

node1-down:
	$(COMPOSE_NODE1) --profile n1 --profile promtail --profile bootstrap down --remove-orphans

node2-down:
	$(COMPOSE_NODE2) --profile n2 --profile promtail down --remove-orphans

node3-down:
	$(COMPOSE_NODE3) --profile n3 --profile governance --profile docs --profile promtail down --remove-orphans

node4-down:
	$(COMPOSE_NODE4) --profile n4 --profile loki --profile promtail down --remove-orphans

two-node-local: secrets
	BMIP_BIND_ADDRESS=127.0.0.1 BMIP_EDGE_BIND_ADDRESS=127.0.0.1 \
	BMIP_N1_HOST=127.0.0.1 BMIP_N2_HOST=127.0.0.1 \
	BMIP_N3_HOST=127.0.0.1 BMIP_N4_HOST=127.0.0.1 \
	BMIP_API_2_HOST_PORT=8001 BMIP_PG_ML_PORT=5434 \
		$(COMPOSE_TWO) --profile bootstrap up -d

two-node-local-down:
	BMIP_BIND_ADDRESS=127.0.0.1 BMIP_EDGE_BIND_ADDRESS=127.0.0.1 \
	BMIP_N1_HOST=127.0.0.1 BMIP_N2_HOST=127.0.0.1 \
	BMIP_N3_HOST=127.0.0.1 BMIP_N4_HOST=127.0.0.1 \
	BMIP_API_2_HOST_PORT=8001 BMIP_PG_ML_PORT=5434 \
		$(COMPOSE_TWO) --profile bootstrap down --remove-orphans

lint: $(PYTHON)
	$(PYTHON) -m ruff check src scripts tests deploy
	@files=$$(find dbt -name '*.sql' -not -path 'dbt/target/*' 2>/dev/null); \
	if [ -n "$$files" ]; then \
		$(PYTHON) -m sqlfluff lint $$files --dialect duckdb; \
	else \
		echo "sqlfluff: no SQL files yet"; \
	fi

test: $(PYTHON)
	$(PYTHON) -m pytest

ci: compose-config two-node-config lint test

ingest-once: $(PYTHON)
	$(PYTHON) -m bmip.ingestion.cli market --replay tests/fixtures/binance_agg_trades.jsonl
	$(PYTHON) -m bmip.ingestion.cli social --replay tests/fixtures/bluesky_posts.json

ingest-live: $(PYTHON)
	$(PYTHON) -m bmip.ingestion.cli market --live --max-records 5
	$(PYTHON) -m bmip.ingestion.cli social --live --max-pages 1

replay: $(PYTHON)
	$(PYTHON) -m bmip.ingestion.cli market --replay tests/fixtures/binance_agg_trades.jsonl
	$(PYTHON) -m bmip.ingestion.cli social --replay tests/fixtures/bluesky_posts.json

backfill-binance: $(PYTHON)
	$(PYTHON) scripts/backfill_binance.py --start $(BACKFILL_START) --end $(BACKFILL_END)

backfill-bluesky: $(PYTHON)
	$(PYTHON) scripts/backfill_bluesky.py --start $(BACKFILL_SOCIAL_START) --end $(BACKFILL_SOCIAL_END) --window-hours 12

backfill: backfill-binance backfill-bluesky



stream: $(PYTHON)
	$(PYTHON) -m bmip.transform.cli stream --follow

stream-once: $(PYTHON)
	$(PYTHON) -m bmip.transform.cli stream --once --group $(STREAM_GROUP)

stream-lag: $(PYTHON)
	$(PYTHON) -m bmip.transform.cli lag --group $(STREAM_GROUP)



transform: $(PYTHON)
	$(PYTHON) scripts/run_dbt.py

prefect-deploy: $(PYTHON)
	$(PYTHON) scripts/prefect_bootstrap.py

prefect-worker: $(PYTHON)
	$(PYTHON) -m prefect worker start -p $(PREFECT_WORK_POOL)

quality: $(PYTHON)
	$(PYTHON) scripts/quality.py

gold: $(PYTHON)
	$(PYTHON) scripts/build_gold.py


e2e-smoke: $(PYTHON)
	$(PYTHON) scripts/e2e_smoke.py

smoke: e2e-smoke

serving: $(PYTHON)
	$(PYTHON) scripts/serve_load.py

serving-counts: $(PYTHON)
	$(PYTHON) scripts/serve_load.py --counts

api-dev: $(PYTHON)
	$(PYTHON) -m uvicorn bmip.api.main:create_app --factory --host 0.0.0.0 --port 8000

dashboard-dev: $(PYTHON)
	$(PYTHON) -m streamlit run src/bmip/dashboard/app.py --server.port 8501 --server.headless true



e2e-m1: $(PYTHON)
	$(PYTHON) scripts/m1_smoke.py

reconcile: $(PYTHON)
	$(PYTHON) scripts/reconciliation.py


test-cov: $(PYTHON)
	@mkdir -p evidence/tests
	$(PYTHON) -m pytest --cov=bmip --cov-report=term --cov-report=json:evidence/tests/coverage.json --cov-fail-under=40


backup: $(PYTHON)
	$(PYTHON) scripts/w2d_backup.py

restore: $(PYTHON)
	$(PYTHON) scripts/w2d_restore.py










c3b-feast-build: $(PYTHON)
	$(PYTHON) scripts/c3b_feast_build.py

c3b-feast-apply: $(PYTHON)
	$(PYTHON) scripts/c3b_feast.py

c3b-parity: $(PYTHON)
	$(PYTHON) scripts/c3b_parity.py

c3b-drift: $(PYTHON)
	$(PYTHON) scripts/c3b_drift.py

c3b-per-symbol: $(PYTHON)
	$(PYTHON) scripts/c3b_per_symbol.py

c3b-promotion: $(PYTHON)
	$(PYTHON) scripts/c3b_promotion_check.py

c3b-feature-age: $(PYTHON)
	$(PYTHON) scripts/c3b_feature_age.py --as-of $(C3B_AS_OF)


OBS_SERVICES := prometheus alertmanager pushgateway postgres-exporter cadvisor notify grafana

obs-up:
	$(COMPOSE_DEV) up -d $(OBS_SERVICES)

obs-down:
	$(COMPOSE_DEV) stop $(OBS_SERVICES)

metrics-check: $(PYTHON)
	$(PYTHON) scripts/w2b_metrics_check.py




c3c-nodes: $(PYTHON)
	$(PYTHON) scripts/c3c_nodes.py

c3c-nodes-live: $(PYTHON)
	$(PYTHON) scripts/c3c_nodes.py --live

c3c-acl: $(PYTHON)
	$(PYTHON) scripts/c3c_acl.py

c3c-loki: $(PYTHON)
	$(PYTHON) scripts/c3c_loki.py

c3c-migrate: $(PYTHON)
	$(PYTHON) scripts/c3c_migrate.py

c3c-governance: $(PYTHON)
	$(PYTHON) scripts/c3c_governance.py workflow
	$(PYTHON) scripts/c3c_governance.py metadata-test

c3c-catalog: $(PYTHON)
	$(PYTHON) scripts/c3c_catalog.py

c3c-lifecycle: $(PYTHON)
	$(PYTHON) scripts/c3c_lifecycle.py

docs: c3c-docs

c3c-docs: $(PYTHON)
	$(PYTHON) scripts/c3c_docs.py --serve
