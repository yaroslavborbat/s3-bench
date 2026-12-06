SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

BACKENDS := rustfs seaweedfs versitygw minio
OPERATIONS := put get stat list delete mixed
BACKEND ?= rustfs
OP ?= put
SIZE ?= 1KiB
CONCURRENT ?= 1
DURATION ?= 30s
OBJECTS ?= 1000
BUCKET ?= s3-bench-warp
BATCH ?= 1
CASE ?= manual
CASES ?=
EXTRA ?=
ARGS ?= --help
RUN ?=
NAME ?=
ALLOW_PARTIAL ?= 0
FILE ?=

ENDPOINT_rustfs := rustfs:9000
ENDPOINT_seaweedfs := seaweedfs:8333
ENDPOINT_versitygw := versitygw:7070
ENDPOINT_minio := minio:9000
ENDPOINT ?= $(ENDPOINT_$(BACKEND))
SCHEME ?= http

COMPOSE := docker compose --env-file images.env $(if $(wildcard .env),--env-file .env) -f compose.yaml
REPORTER := $(COMPOSE) --profile tools run --build --rm -T --user $(shell id -u):$(shell id -g) reporter
RUN_WARP := $(COMPOSE) --profile tools run --rm -T --user $(shell id -u):$(shell id -g) -e WARP_HOST=$(ENDPOINT) warp

.PHONY: help config build up up-all down destroy ps logs ready bench bench-all suite scenarios warp analyze validate-backend validate-op report publish report-test

help: ## Show commands and defaults.
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "%-18s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf '\nBACKEND=%s OP=%s SIZE=%s CONCURRENT=%s DURATION=%s OBJECTS=%s\n' '$(BACKEND)' '$(OP)' '$(SIZE)' '$(CONCURRENT)' '$(DURATION)' '$(OBJECTS)'
	@printf 'Backends: %s\nOperations: %s\n' '$(BACKENDS)' '$(OPERATIONS)'

validate-backend:
	@case ' $(BACKENDS) ' in *' $(BACKEND) '*) ;; *) echo 'Unknown BACKEND: $(BACKEND)' >&2; exit 2;; esac

validate-op:
	@case ' $(OPERATIONS) ' in *' $(OP) '*) ;; *) echo 'Unsupported OP: $(OP). Warp has no CopyObject benchmark.' >&2; exit 2;; esac
	@test -n '$(ENDPOINT)' || { echo 'Set BACKEND or ENDPOINT' >&2; exit 2; }

config: ## Validate all Compose profiles.
	$(COMPOSE) --profile '*' config --quiet

build: validate-backend ## Build the selected backend if needed (MinIO is built from source).
	$(COMPOSE) --profile $(BACKEND) build $(BACKEND)

up: validate-backend ## Start one backend, then wait for authenticated S3 connectivity.
	$(COMPOSE) --profile $(BACKEND) up -d $(BACKEND)
	$(MAKE) ready

up-all: ## Start all four backends and wait for each one.
	$(COMPOSE) $(foreach backend,$(BACKENDS),--profile $(backend)) up -d $(BACKENDS)
	@for backend in $(BACKENDS); do $(MAKE) ready BACKEND="$$backend"; done

down: ## Stop all backends, retaining their data volumes.
	$(COMPOSE) --profile '*' down

destroy: ## Remove all benchmark containers and data volumes; keep result files.
	$(COMPOSE) --profile '*' down -v

ps: ## Show all backend containers.
	$(COMPOSE) --profile '*' ps -a

logs: validate-backend ## Follow logs for the selected backend.
	$(COMPOSE) --profile $(BACKEND) logs -f $(BACKEND)

ready: ## Wait for ENDPOINT using the configured S3 credentials.
	@test -n '$(ENDPOINT)' || { echo 'Set BACKEND or ENDPOINT' >&2; exit 2; }
	$(COMPOSE) --profile tools run --rm -T -e AWS_ENDPOINT_URL=$(SCHEME)://$(ENDPOINT) aws

bench: validate-op ## Run one benchmark into a new or explicitly selected _out run.
	+@if [ -z '$(RUN)' ]; then \
	  run=$$(python3 scripts/run.py new --backends '$(BACKEND)' --cases '$(CASE)'); \
	  $(MAKE) --no-print-directory bench RUN="$$run"; \
	else \
	  python3 scripts/run.py execute --run '$(RUN)' --backend '$(BACKEND)' --case '$(CASE)' \
	    --op '$(OP)' --size '$(SIZE)' --concurrent '$(CONCURRENT)' --duration '$(DURATION)' \
	    --objects '$(OBJECTS)' --batch '$(BATCH)' --endpoint '$(ENDPOINT)' --bucket '$(BUCKET)' --extra='$(EXTRA)'; \
	fi

bench-all: ## Run all predefined scenarios sequentially under one shared run ID.
	+@if [ -z '$(RUN)' ]; then \
	  run=$$(python3 scripts/run.py new --backends '$(BACKENDS)' --cases '$(CASES)'); \
	  $(MAKE) --no-print-directory bench-all RUN="$$run"; \
	else \
	  for backend in $(BACKENDS); do $(MAKE) --no-print-directory suite BACKEND="$$backend"; done; \
	fi

suite: ## Run predefined scenarios on one backend under one run ID; filter with CASES.
	+@if [ -z '$(RUN)' ]; then \
	  run=$$(python3 scripts/run.py new --backends '$(BACKEND)' --cases '$(CASES)'); \
	  $(MAKE) --no-print-directory suite RUN="$$run"; \
	else \
	  MAKE='$(MAKE)' BACKEND='$(BACKEND)' CASES='$(CASES)' sh scripts/suite.sh; \
	fi

scenarios: ## List predefined benchmark scenarios and their parameters.
	@sh scripts/suite.sh list

warp: ## Run a custom Warp command; /out and /results expose local and published data.
	@mkdir -p _out results
	$(RUN_WARP) $(ARGS)

analyze: ## Analyze one saved Warp aggregate; requires FILE.
	@test -n '$(FILE)' || { echo 'Set FILE to a Warp aggregate, or use make report for a full run' >&2; exit 2; }
	$(RUN_WARP) analyze '$(if $(filter _out/%,$(FILE)),/out/$(patsubst _out/%,%,$(FILE)),$(if $(filter results/%,$(FILE)),/results/$(patsubst results/%,%,$(FILE)),$(FILE)))'

report: ## Generate Markdown, structured summaries, Warp analysis, and SVG charts; RUN defaults to latest.
	@mkdir -p _out results
	$(REPORTER) report --run '$(RUN)'

publish: report ## Copy the verified report into results/NAME; never commits, pushes, or overwrites.
	$(REPORTER) publish --run '$(RUN)' --name '$(NAME)' $(if $(filter 1,$(ALLOW_PARTIAL)),--allow-partial)

report-test: ## Run report/parser/publication regression tests without S3 servers.
	$(COMPOSE) --profile tools run --build --rm -T --entrypoint python reporter -m unittest discover -s /app/tests -v
