# Project commands. On Windows, GNU Make runs recipes with cmd.exe:
# keep them to plain commands (no shell syntax, no quotes or accents in echo lines).

.DEFAULT_GOAL := help
.PHONY: help install check test run doctor audit format

AUDIT_REQUIREMENTS := build/audit-requirements.txt

help:
	@echo Targets:
	@echo   install   install dependencies and Git hooks
	@echo   check     run every check: hooks, full Git history scan, tests
	@echo   test      run the test suite
	@echo   run       start StagePilot (DRY_RUN is on by default)
	@echo   doctor    diagnose the installation
	@echo   audit     look for known vulnerabilities in the locked dependencies
	@echo   format    fix lint issues and format the code

install:
	uv sync --locked
	uv run --locked pre-commit install --install-hooks

check:
	uv run --locked pre-commit run --all-files --hook-stage manual --show-diff-on-failure
	uv run --locked pytest

test:
	uv run --locked pytest

run:
	uv run --locked stagepilot run

doctor:
	uv run --locked stagepilot doctor

audit:
	uv export --quiet --locked --all-groups --no-emit-project --format requirements-txt --output-file $(AUDIT_REQUIREMENTS)
	uv run --locked pip-audit --requirement $(AUDIT_REQUIREMENTS) --require-hashes --disable-pip

format:
	uv run --locked ruff check --fix
	uv run --locked ruff format
