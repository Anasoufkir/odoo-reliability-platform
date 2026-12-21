# Odoo Reliability Platform - single entry point.
# Local secrets are read from .env (git-ignored, see .env.example).

SHELL := /usr/bin/env bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

-include .env
export

ENV            ?= demo-vps
TF_DIR          = terraform/envs/$(ENV)
TF             ?= terraform
ANSIBLE_DIR    := ansible
INVENTORY      ?= inventories/vps
PLAYBOOK        = cd $(ANSIBLE_DIR) && ansible-playbook -i $(INVENTORY)
GITLAB_URL     ?= https://gitlab.com
TF_STATE_NAME  ?= $(ENV)
# http = GitLab-managed state (TF-05); local = state file in the env folder,
# for a first run without a GitLab project (git-ignored, keep a copy).
TF_BACKEND     ?= http
DNS_ZONE       ?= anasoufkir.com
AWS_DIR        := terraform/envs/demo-aws
AWS_SHARED_DIR := terraform/envs/aws-shared
PYTHON         ?= python3
IMAGE          ?= registry.gitlab.com/anasoufkir/odoo-reliability-platform/erp
VERSION        ?=
SCENARIOS      := lock disk-full connections module-error cert-expired

# TF-05: GitLab-managed Terraform state (http backend). Recursive variables
# so that a target can override TF_STATE_NAME.
TF_HTTP_ADDRESS        = $(GITLAB_URL)/api/v4/projects/$(GITLAB_PROJECT_ID)/terraform/state/$(TF_STATE_NAME)
TF_HTTP_LOCK_ADDRESS   = $(TF_HTTP_ADDRESS)/lock
TF_HTTP_UNLOCK_ADDRESS = $(TF_HTTP_ADDRESS)/lock
TF_HTTP_LOCK_METHOD    = POST
TF_HTTP_UNLOCK_METHOD  = DELETE
TF_HTTP_USERNAME       = $(GITLAB_USERNAME)
TF_HTTP_PASSWORD       = $(GITLAB_TOKEN)
TF_HTTP_RETRY_WAIT_MIN = 5

.PHONY: help
help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^##@/ {printf "\n\033[1m%s\033[0m\n", substr($$0, 5)} /^[a-zA-Z0-9_%-]+:.*?## / {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

##@ Quality

.PHONY: tf-lock lint lint-yaml lint-tf lint-ansible lint-shell lint-python lint-helm test test-tf test-rules test-aiops molecule checkov fmt dashboards
lint: lint-yaml lint-tf lint-ansible lint-shell lint-python ## Run every linter available locally

test: test-tf test-rules test-aiops ## Run every offline test

lint-yaml: ## Lint YAML files
	yamllint .

lint-tf: ## terraform fmt -check, validate (no backend) and tflint
	$(TF) fmt -check -recursive -diff terraform/
	@for d in terraform/envs/*/; do \
	  echo ">> validate $$d"; \
	  $(TF) -chdir="$$d" init -backend=false -input=false >/dev/null; \
	  $(TF) -chdir="$$d" validate; \
	done
	tflint --init --config "$(CURDIR)/.tflint.hcl"
	tflint --recursive --config "$(CURDIR)/.tflint.hcl"

lint-ansible: ## ansible-lint (production profile)
	cd $(ANSIBLE_DIR) && ansible-lint

lint-shell: ## shellcheck on every shell script
	shellcheck -x -S warning local/chaos.sh chaos/*.sh chaos/lib/*.sh scripts/*.sh scripts/ci/*.sh ansible/roles/backup/files/erp-*

lint-python: ## ruff and mypy on the AIOps package
	cd aiops && ruff check . && ruff format --check . && mypy aiops

lint-helm: ## helm lint the ERP chart
	helm lint k8s/charts/erp -f k8s/charts/erp/values-demo.yaml

test-tf: ## Offline Terraform module tests (mocked provider)
	@for d in terraform/modules/*/; do \
	  if [ -d "$$d"tests ]; then \
	    echo ">> test $$d"; \
	    $(TF) -chdir="$$d" init -backend=false -input=false >/dev/null; \
	    $(TF) -chdir="$$d" test; \
	  fi; \
	done

test-rules: ## promtool check and unit-test the alerting rules
	promtool check rules observability/prometheus/rules/*.yml
	promtool test rules observability/prometheus/tests/*.yml

test-aiops: ## pytest for the AIOps package (offline, no LLM call)
	cd aiops && AIOPS_DISABLE_LLM=1 pytest

molecule: ## Molecule test of the common role (needs Docker)
	cd $(ANSIBLE_DIR)/roles/common && molecule test

checkov: ## Static security scan of Terraform, Dockerfile and the rendered Helm chart
	checkov --config-file .checkov.yaml
	mkdir -p rendered
	helm template erp k8s/charts/erp -n erp -f k8s/charts/erp/values-demo.yaml > rendered/erp.yaml
	checkov --config-file .checkov-k8s.yaml

tf-lock: ## Write provider lock files for Linux and macOS (commit them afterwards)
	@for d in terraform/envs/*/; do \
	  $(TF) -chdir="$$d" providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=darwin_amd64; \
	done

fmt: ## Format Terraform and Python code
	$(TF) fmt -recursive terraform/
	cd aiops && ruff format .

dashboards: ## Regenerate the Grafana dashboards JSON
	$(PYTHON) observability/grafana/build_dashboards.py

##@ Image

.PHONY: build scan
build: ## Build the ERP image (VERSION=18.0-2)
	@test -n "$(VERSION)" || { echo "usage: make build VERSION=18.0-2"; exit 1; }
	docker build -t $(IMAGE):$(VERSION) docker/erp

scan: ## Trivy scan of the ERP image (VERSION=18.0-2)
	@test -n "$(VERSION)" || { echo "usage: make scan VERSION=18.0-2"; exit 1; }
	trivy image --severity HIGH,CRITICAL --ignore-unfixed --ignorefile docker/erp/.trivyignore $(IMAGE):$(VERSION)

##@ Terraform (ENV=demo-vps by default)

.PHONY: check-env tf-backend tf-init tf-plan tf-apply tf-import-dns tf-output
check-env:
	@case "$(TF_BACKEND)" in http|local) ;; *) echo "TF_BACKEND must be http or local"; exit 1 ;; esac
	@if [ "$(TF_BACKEND)" = http ]; then \
	  test -n "$(GITLAB_PROJECT_ID)" || { echo "GITLAB_PROJECT_ID is not set (.env), or use TF_BACKEND=local"; exit 1; }; \
	  test -n "$(GITLAB_TOKEN)" || { echo "GITLAB_TOKEN is not set (.env), or use TF_BACKEND=local"; exit 1; }; \
	fi
	@if [ "$(ENV)" = demo-vps ]; then \
	  test -n "$(OVH_APPLICATION_KEY)" || { echo "OVH_APPLICATION_KEY is not set (.env)"; exit 1; }; \
	fi
	@if [ "$(ENV)" = demo-vps-grafana ]; then \
	  test -n "$(GRAFANA_URL)" || { echo "GRAFANA_URL is not set (.env)"; exit 1; }; \
	  test -n "$(GRAFANA_AUTH)" || { echo "GRAFANA_AUTH is not set (.env)"; exit 1; }; \
	fi

# The local backend is selected with a git-ignored backend_override.tf.
# Going back to GitLab needs an explicit state migration, never a silent
# -reconfigure that would start from an empty state.
tf-backend: check-env
	@if [ "$(TF_BACKEND)" = local ]; then \
	  printf 'terraform {\n  backend "local" {}\n}\n' > $(TF_DIR)/backend_override.tf; \
	elif [ -f $(TF_DIR)/backend_override.tf ]; then \
	  echo "$(TF_DIR) uses a local state. To move it to GitLab: rm $(TF_DIR)/backend_override.tf"; \
	  echo "then run terraform -chdir=$(TF_DIR) init -migrate-state with the TF_HTTP_* variables exported"; \
	  exit 1; \
	fi

tf-init: tf-backend ## Initialise Terraform (GitLab backend, or TF_BACKEND=local)
	$(TF) -chdir=$(TF_DIR) init -input=false -reconfigure

tf-plan: tf-init ## Plan and save it to tfplan
	$(TF) -chdir=$(TF_DIR) plan -input=false -out=tfplan

tf-apply: ## Apply the saved plan (run make tf-plan first and review it)
	@test -f $(TF_DIR)/tfplan || { echo "No saved plan: run make tf-plan first"; exit 1; }
	$(TF) -chdir=$(TF_DIR) apply -input=false tfplan
	rm -f $(TF_DIR)/tfplan

tf-import-dns: tf-init ## Adopt an existing A record in the demo-vps state (RECORD_ID from the OVH API)
	@test "$(ENV)" = demo-vps || { echo "tf-import-dns only applies to ENV=demo-vps"; exit 1; }
	@test -n "$(RECORD_ID)" || { echo "usage: make tf-import-dns RECORD_ID=1234567890"; exit 1; }
	$(TF) -chdir=$(TF_DIR) import -input=false 'module.vps.ovh_domain_zone_record.a[0]' '$(RECORD_ID).$(DNS_ZONE)'

tf-output: ## Show Terraform outputs
	$(TF) -chdir=$(TF_DIR) output

##@ Platform (VPS)

.PHONY: up preflight ansible-site release rollback backup restore grafana-plan grafana-apply alert-test aiops-diagnose seal-secrets exposure-report
up: tf-plan tf-apply ansible-site ## Provision and configure the full environment (TF-01 + AN-02)

preflight: ## Read-only check before the first deployment on a VPS that already runs other services
	$(PLAYBOOK) playbooks/preflight.yml

ansible-site: ## Configure the VPS (AN-02)
	$(PLAYBOOK) playbooks/site.yml

release: ## Release an ERP image tag with backup, smoke test and auto-rollback (AN-03, VERSION=18.0-2)
	@test -n "$(VERSION)" || { echo "usage: make release VERSION=18.0-2"; exit 1; }
	$(PLAYBOOK) playbooks/release.yml -e erp_new_tag=$(VERSION)

rollback: ## Roll back to the version recorded by the last release (AN-04)
	$(PLAYBOOK) playbooks/rollback.yml

backup: ## Run a backup now (AN-05)
	cd $(ANSIBLE_DIR) && ansible -i $(INVENTORY) erp -b -m ansible.builtin.command -a "systemctl start erp-backup.service"

restore: ## Restore a dump (AN-05, FILE=/var/backups/erp/<name>.dump)
	@test -n "$(FILE)" || { echo "usage: make restore FILE=/var/backups/erp/<name>.dump"; exit 1; }
	$(PLAYBOOK) playbooks/restore.yml -e restore_file=$(FILE)

grafana-plan: ## Plan Grafana datasources, dashboards and rules (TF-03)
	$(MAKE) tf-plan ENV=demo-vps-grafana

grafana-apply: ## Apply the saved Grafana plan (run make grafana-plan first)
	$(MAKE) tf-apply ENV=demo-vps-grafana

alert-test: ## Send a test alert through Alertmanager and show the delivery counters (OB-07)
	$(PLAYBOOK) playbooks/alert-test.yml

aiops-diagnose: ## Ask the AIOps module for a diagnosis of the last 15 minutes (AI-01)
	cd $(ANSIBLE_DIR) && ansible -i $(INVENTORY) erp -b -m ansible.builtin.command -a "/usr/local/bin/aiops diagnose --since 15m --no-notify"

seal-secrets: ## Generate the SealedSecrets for k3s from the Ansible Vault (K8-04)
	scripts/seal-secrets.sh

exposure-report: ## External port scan of the VPS (SE-03, HOST=erp.example.com)
	scripts/exposure-report.sh $(or $(HOST),$(ERP_FQDN))

##@ Chaos (AI-07): lock disk-full connections module-error cert-expired

.PHONY: chaos-list
chaos-list: ## List the chaos scenarios
	@printf '%s\n' $(SCENARIOS)

chaos-stop-%: ## Stop a scenario (make chaos-stop-lock)
	$(PLAYBOOK) playbooks/chaos.yml -e scenario=$* -e chaos_action=stop

chaos-status-%: ## Show a scenario state (make chaos-status-lock)
	$(PLAYBOOK) playbooks/chaos.yml -e scenario=$* -e chaos_action=status

chaos-%: ## Start a scenario (make chaos-lock)
	$(PLAYBOOK) playbooks/chaos.yml -e scenario=$* -e chaos_action=start

##@ Local demo (Docker on your laptop, no VPS): lock connections module-error

LOCAL ?= docker compose -f local/compose.yml
SINCE ?= 10m

.PHONY: local-up local-down local-ps local-logs local-diagnose
local-up: ## Build and start Odoo, PostgreSQL, Loki, Alloy, Prometheus, Grafana locally
	$(LOCAL) up -d --build
	@for i in $$(seq 1 60); do curl -sf -o /dev/null http://127.0.0.1:8069/web/health && break; sleep 5; done
	@curl -sf -o /dev/null http://127.0.0.1:8069/web/health && echo "ERP: http://127.0.0.1:8069  Grafana: http://127.0.0.1:3000" || { echo "ERP not healthy, see: $(LOCAL) logs erp"; exit 1; }

local-down: ## Stop the local stack and delete its data volumes
	$(LOCAL) --profile tools --profile chaos down --volumes

local-ps: ## Show the local containers
	$(LOCAL) ps

local-logs: ## Follow the ERP and PostgreSQL logs
	$(LOCAL) logs -f erp db

local-diagnose: ## AIOps diagnosis of the last SINCE (default 10m); SCENARIO=lock to benchmark
	$(LOCAL) --profile tools run --rm --build aiops diagnose --since $(SINCE) --no-notify $(if $(SCENARIO),--scenario $(SCENARIO))

local-chaos-stop-%: ## Stop a local scenario (make local-chaos-stop-lock)
	local/chaos.sh $* stop

local-chaos-%: ## Start a local scenario (make local-chaos-lock)
	local/chaos.sh $* start

##@ AWS variant (TF-07): create for a demo, destroy right after

.PHONY: aws-bootstrap aws-init aws-plan aws-up aws-inventory aws-configure aws-output aws-down
aws-bootstrap: ## One-time: state bucket, backup bucket, OIDC roles (local state, then migrate)
	$(TF) -chdir=$(AWS_SHARED_DIR) init -input=false
	$(TF) -chdir=$(AWS_SHARED_DIR) apply -input=false

aws-init: ## Initialise demo-aws with the S3 backend (backend.hcl, see backend.hcl.example)
	@test -f $(AWS_DIR)/backend.hcl || { echo "Copy $(AWS_DIR)/backend.hcl.example to backend.hcl"; exit 1; }
	$(TF) -chdir=$(AWS_DIR) init -input=false -reconfigure -backend-config=backend.hcl

aws-plan: aws-init ## Plan the AWS environment
	$(TF) -chdir=$(AWS_DIR) plan -input=false -out=tfplan

aws-up: aws-plan ## Create the AWS environment and configure it
	$(TF) -chdir=$(AWS_DIR) apply -input=false tfplan
	rm -f $(AWS_DIR)/tfplan
	$(MAKE) aws-inventory aws-configure

aws-inventory: ## Write ansible/inventories/aws/hosts.yml from the Terraform outputs
	@ip="$$($(TF) -chdir=$(AWS_DIR) output -raw app_public_ip)"; \
	printf '%s\n' '# Generated by make aws-inventory.' 'all:' '  children:' '    erp:' '      hosts:' \
	  '        erp-aws:' "          ansible_host: $$ip" '          ansible_user: ubuntu' \
	  > $(ANSIBLE_DIR)/inventories/aws/hosts.yml; \
	echo "inventory written for $$ip"

aws-configure: INVENTORY = inventories/aws
aws-configure: ## Run the site playbook on the AWS instance
	$(PLAYBOOK) playbooks/site.yml

aws-output: ## Show the AWS outputs
	$(TF) -chdir=$(AWS_DIR) output

aws-down: aws-init ## Destroy the AWS environment (the shared buckets are kept)
	$(TF) -chdir=$(AWS_DIR) destroy -input=false
