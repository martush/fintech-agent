.PHONY: deploy destroy test query lint fmt release

TERRAFORM_DIR := terraform
BUILD_DIR     := build
VERSION       := $(shell cat VERSION)

# Deploy infrastructure and write agent config for scripts/
deploy:
	mkdir -p $(BUILD_DIR)
	cd $(TERRAFORM_DIR) && terraform init && terraform apply -auto-approve -var="app_version=$(VERSION)"
	@echo "FINTECH_AGENT_ID=$$(cd $(TERRAFORM_DIR) && terraform output -raw agent_id)"       > .agent_config
	@echo "FINTECH_AGENT_ALIAS_ID=$$(cd $(TERRAFORM_DIR) && terraform output -raw agent_alias_id)" >> .agent_config
	@echo "AWS_REGION=$$(cd $(TERRAFORM_DIR) && terraform output -raw aws_region)"           >> .agent_config
	@echo "\nDeployed. Run: make query Q=\"Your question here\""

destroy:
	cd $(TERRAFORM_DIR) && terraform destroy

# Run local unit tests (no AWS needed)
test:
	python3 -m pytest tests/ -v

# Query the deployed agent
# Usage: make query Q="What should we offer customer C-1234 to prevent churn?"
query:
	@if [ -z "$(Q)" ]; then echo "Usage: make query Q=\"your question\""; exit 1; fi
	python3 scripts/query_agent.py "$(Q)"

query-verbose:
	@if [ -z "$(Q)" ]; then echo "Usage: make query-verbose Q=\"your question\""; exit 1; fi
	python3 scripts/query_agent.py --verbose "$(Q)"

# Run the LangChain alternative locally (no deploy needed)
query-langchain:
	@if [ -z "$(Q)" ]; then echo "Usage: make query-langchain Q=\"your question\""; exit 1; fi
	python3 scripts/query_agent_langchain.py "$(Q)"

lint:
	ruff check lambda/ scripts/ tests/

fmt:
	ruff format lambda/ scripts/ tests/

# Tag the current commit and push the tag.
# Usage: make release          (uses VERSION file, e.g. v0.1.0)
#        make release V=1.2.3  (overrides version)
release:
	$(eval TAG := v$(if $(V),$(V),$(VERSION)))
	@echo "Tagging $(TAG)..."
	git tag -a $(TAG) -m "Release $(TAG)"
	git push origin $(TAG)
	@echo "Tagged and pushed $(TAG). Deploy with: make deploy"
