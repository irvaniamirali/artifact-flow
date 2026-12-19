.DEFAULT_GOAL := help
.PHONY: help install env-example validate docker kubernetes ghcr gcr quay pypi npm helm ubuntu debian all test

PYTHON ?= python3
ENV_FILE ?= .env

help: ## Show available commands
	@printf '%s\n' \
		'Usage: make <target>' \
		'' \
		'  help         Show available commands' \
		'  install      Install Python requirements' \
		'  env-example  Create $(ENV_FILE) from .env.example without overwriting it' \
		'  validate     Validate configuration without contacting Nexus' \
		'  docker       Provision the Docker proxy repository' \
		'  kubernetes   Provision the registry.k8s.io proxy repository' \
		'  ghcr         Provision the GitHub Container Registry proxy repository' \
		'  gcr          Provision the Google Container Registry proxy repository' \
		'  quay         Provision the Quay proxy repository' \
		'  pypi         Provision the PyPI proxy repository' \
		'  npm          Provision the npm proxy repository' \
		'  helm         Provision the Helm proxy repository' \
		'  ubuntu       Provision the Ubuntu APT proxy repository' \
		'  debian       Provision the Debian APT proxy repository' \
		'  all          Provision all ten repositories' \
		'  test         Run the test suite'

install: ## Install Python requirements
	$(PYTHON) -m pip install -r requirements.txt

env-example: ## Create the local environment file without overwriting it
	@if [ -e "$(ENV_FILE)" ]; then \
		printf '%s already exists; leaving it unchanged.\n' "$(ENV_FILE)"; \
	else \
		cp .env.example "$(ENV_FILE)"; \
		printf 'Created %s from .env.example.\n' "$(ENV_FILE)"; \
	fi

validate: ## Validate configuration without contacting Nexus
	$(PYTHON) -m src.provisioner.provisioner --validate --env-file "$(ENV_FILE)"

docker: ## Provision the Docker proxy repository
	./scripts/docker.sh --env-file "$(ENV_FILE)"

kubernetes: ## Provision the Kubernetes registry proxy repository
	./scripts/kubernetes.sh --env-file "$(ENV_FILE)"

ghcr: ## Provision the GitHub Container Registry proxy repository
	./scripts/ghcr.sh --env-file "$(ENV_FILE)"

gcr: ## Provision the Google Container Registry proxy repository
	./scripts/gcr.sh --env-file "$(ENV_FILE)"

quay: ## Provision the Quay proxy repository
	./scripts/quay.sh --env-file "$(ENV_FILE)"

pypi: ## Provision the PyPI proxy repository
	./scripts/pypi.sh --env-file "$(ENV_FILE)"

npm: ## Provision the npm proxy repository
	./scripts/npm.sh --env-file "$(ENV_FILE)"

helm: ## Provision the Helm proxy repository
	./scripts/helm.sh --env-file "$(ENV_FILE)"

ubuntu: ## Provision the Ubuntu APT proxy repository
	./scripts/ubuntu.sh --env-file "$(ENV_FILE)"

debian: ## Provision the Debian APT proxy repository
	./scripts/debian.sh --env-file "$(ENV_FILE)"

all: ## Provision all ten repositories
	$(MAKE) docker
	$(MAKE) kubernetes
	$(MAKE) ghcr
	$(MAKE) gcr
	$(MAKE) quay
	$(MAKE) pypi
	$(MAKE) npm
	$(MAKE) helm
	$(MAKE) ubuntu
	$(MAKE) debian

test: ## Run the test suite
	$(PYTHON) -m unittest discover -s tests -v
