.PHONY: help guide setup validate validate-i18n sync-i18n security privacy web-audit test version release-check bump-patch bump-minor bump-major clean

PYTHON ?= python3
TOPIC ?= all

help:
	@echo "Universal AI Development Framework"
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  guide          Show interactive developer cheatsheet (TOPIC=all|new|dev|i18n|security|release|bot|troubleshoot)"
	@echo "  setup          Install pre-commit hooks and verify environment"
	@echo "  validate       Execute master project validation suite across active profiles"
	@echo "  validate-i18n  Validate i18n translation key parity across all 7 locales"
	@echo "  sync-i18n      Synchronize missing keys from en/common.json across locales"
	@echo "  security       Run automated security, secret leak, and Docker scanner"
	@echo "  privacy        Validate multi-jurisdiction privacy policy & code compliance"
	@echo "  web-audit      Scan frontend code for legacy web patterns (modern-web-guidance)"
	@echo "  test           Execute pytest unit test suites"
	@echo "  version        Show current SemVer VERSION and latest Git tag"
	@echo "  release-check  Dry-run auto SemVer bump and CHANGELOG preview"
	@echo "  bump-patch     Increment PATCH version (x.y.Z)"
	@echo "  bump-minor     Increment MINOR version (x.Y.0)"
	@echo "  bump-major     Increment MAJOR version (X.0.0)"
	@echo "  clean          Remove temporary caches, build artifacts, and pycache"

guide:
	@$(PYTHON) scripts/dev_guide.py --topic $(TOPIC)

setup:
	@./scripts/install_hooks.sh

validate:
	@$(PYTHON) scripts/validate_project.py

validate-i18n:
	@$(PYTHON) scripts/validate_i18n.py

sync-i18n:
	@$(PYTHON) scripts/sync_i18n.py

security:
	@$(PYTHON) scripts/security_check.py

privacy:
	@$(PYTHON) scripts/validate_privacy.py

web-audit:
	@npx -y modern-web-guidance@latest legacy-scan frontend/src

test:
	@pytest -v tests/

version:
	@echo "Current VERSION: $$(cat VERSION)"
	@echo "Latest Git Tag:  $$(git describe --tags --abbrev=0 2>/dev/null || echo 'none')"

release-check:
	@$(PYTHON) scripts/bump_version.py --auto --dry-run

bump-patch:
	@$(PYTHON) scripts/bump_version.py patch

bump-minor:
	@$(PYTHON) scripts/bump_version.py minor

bump-major:
	@$(PYTHON) scripts/bump_version.py major

clean:
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type d -name ".ruff_cache" -exec rm -rf {} +
	@find . -type d -name ".mypy_cache" -exec rm -rf {} +
	@echo "✓ Cleanup completed."
