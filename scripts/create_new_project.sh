#!/usr/bin/bash
# ==============================================================================
# Universal AI Development Framework - Project Scaffolder & Blueprint Generator
# ==============================================================================
# Usage:
#   ./scripts/create_new_project.sh --name my_app --target /path/to/my_app --profiles python,docker --template telegram-rag-bot
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PROJECT_NAME=""
TARGET_DIR=""
PROFILES="python,docker"
TEMPLATE="blank"
CREATE_VENV=false
JURISDICTIONS="EU_GDPR,EPRIVACY,UK_GDPR,US_CCPA_CPRA,RU_152FZ"

print_usage() {
    cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  -n, --name NAME           Project name (required)
  -t, --target PATH         Target project directory (required)
  -p, --profiles LIST       Comma-separated active profiles (default: python,docker)
                            Available: python, typescript, docker, n8n, supabase
  -m, --template NAME       Production blueprint preset (default: blank)
                            Available: blank, telegram-rag-bot
  -j, --jurisdictions LIST  Comma-separated privacy regimes (default: all 5)
                            Available: EU_GDPR, EPRIVACY, UK_GDPR, US_CCPA_CPRA, RU_152FZ, CH_FADP
  -v, --venv                Create isolated Python virtual environment (.venv) and install dependencies
  -h, --help                Show this help message and exit

Examples:
  # Scaffold standard blank project
  $(basename "$0") --name my_project --target /path/to/my_project --profiles python,docker

  # Scaffold full production-ready Wiki-first RAG Telegram bot with .venv
  $(basename "$0") --name clinic_bot --target /path/to/clinic_bot --template telegram-rag-bot --venv
EOF
}

# Parse CLI options
while [[ $# -gt 0 ]]; do
    case "$1" in
        -n|--name)
            PROJECT_NAME="$2"
            shift 2
            ;;
        -t|--target)
            TARGET_DIR="$2"
            shift 2
            ;;
        -p|--profiles)
            PROFILES="$2"
            shift 2
            ;;
        -m|--template)
            TEMPLATE="$2"
            shift 2
            ;;
        -j|--jurisdictions)
            JURISDICTIONS="$2"
            shift 2
            ;;
        -v|--venv)
            CREATE_VENV=true
            shift 1
            ;;
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo "Error: Unknown argument: $1" >&2
            print_usage
            exit 1
            ;;
    esac
done

if [[ -z "${PROJECT_NAME}" || -z "${TARGET_DIR}" ]]; then
    echo "Error: Both --name and --target arguments are required." >&2
    print_usage
    exit 1
fi

echo "================================================================="
echo "  Universal AI Development Framework - Scaffolding Project       "
echo "================================================================="
echo "▶ Project Name: ${PROJECT_NAME}"
echo "▶ Target Path:  ${TARGET_DIR}"
echo "▶ Profiles:     ${PROFILES}"
echo "▶ Template:     ${TEMPLATE}"
echo "-----------------------------------------------------------------"

# Create target directory
mkdir -p "${TARGET_DIR}"
TARGET_DIR="$(cd "${TARGET_DIR}" && pwd)"

echo "▶ Copying standard core files..."
# Copy root configurations
cp "${TEMPLATE_ROOT}/GEMINI.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/CLAUDE.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.cursorrules" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/CONTRIBUTING.md" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.gitignore" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/.pre-commit-config.yaml" "${TARGET_DIR}/"
cp "${TEMPLATE_ROOT}/Makefile" "${TARGET_DIR}/"
# Place developer manuals in project root (keep docs/ strictly reserved for RAG Wiki)
if [[ -f "${TEMPLATE_ROOT}/docs/DEVELOPER_MANUAL.md" ]]; then
    cp "${TEMPLATE_ROOT}/docs/DEVELOPER_MANUAL.md" "${TARGET_DIR}/"
fi
if [[ -f "${TEMPLATE_ROOT}/docs/DEVELOPER_MANUAL_RU.md" ]]; then
    cp "${TEMPLATE_ROOT}/docs/DEVELOPER_MANUAL_RU.md" "${TARGET_DIR}/"
fi

# Copy directories
mkdir -p "${TARGET_DIR}/.agents" "${TARGET_DIR}/.gemini" "${TARGET_DIR}/standards" "${TARGET_DIR}/config" "${TARGET_DIR}/scripts" "${TARGET_DIR}/locales" "${TARGET_DIR}/.github"

cp -r "${TEMPLATE_ROOT}/.agents/." "${TARGET_DIR}/.agents/"
cp -r "${TEMPLATE_ROOT}/.gemini/." "${TARGET_DIR}/.gemini/"
cp -r "${TEMPLATE_ROOT}/standards/." "${TARGET_DIR}/standards/"
cp -r "${TEMPLATE_ROOT}/locales/." "${TARGET_DIR}/locales/"
cp -r "${TEMPLATE_ROOT}/scripts/." "${TARGET_DIR}/scripts/"
cp -r "${TEMPLATE_ROOT}/.github/." "${TARGET_DIR}/.github/"
cp "${TEMPLATE_ROOT}/config/i18n-policy.json" "${TARGET_DIR}/config/"
cp "${TEMPLATE_ROOT}/config/privacy-policy.json" "${TARGET_DIR}/config/"

# Apply custom jurisdictions list to privacy-policy.json
python3 - "${TARGET_DIR}/config/privacy-policy.json" "${JURISDICTIONS}" <<'PYEOF'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
jurisdictions = [j.strip() for j in sys.argv[2].split(",") if j.strip()]
data = json.loads(path.read_text(encoding="utf-8"))
if jurisdictions:
    data["jurisdictions"] = jurisdictions
path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
PYEOF

# Build custom project-profile.json and initialize SemVer files
echo "▶ Configuring project-profile.json and SemVer baseline..."
FRAMEWORK_VERSION="1.2.0"
if [[ -f "${TEMPLATE_ROOT}/VERSION" ]]; then
    FRAMEWORK_VERSION="$(tr -d '[:space:]' < "${TEMPLATE_ROOT}/VERSION")"
fi
TODAY_DATE="$(date +%Y-%m-%d)"

echo "0.1.0" > "${TARGET_DIR}/VERSION"
cat <<EOF > "${TARGET_DIR}/CHANGELOG.md"
# Changelog

All notable changes to **${PROJECT_NAME}** are documented in this file.
Adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - ${TODAY_DATE}

### Added
- Initial project scaffolded from \`universal-ai-development\` v${FRAMEWORK_VERSION} (template: \`${TEMPLATE}\`).
EOF

IFS=',' read -r -a PROFILE_ARRAY <<< "${PROFILES}"
JSON_PROFILES="["
FIRST=true
for p in "${PROFILE_ARRAY[@]}"; do
    clean_p="$(echo "$p" | xargs)"
    if [ "$FIRST" = true ]; then
        JSON_PROFILES="${JSON_PROFILES}\"${clean_p}\""
        FIRST=false
    else
        JSON_PROFILES="${JSON_PROFILES}, \"${clean_p}\""
    fi
done
JSON_PROFILES="${JSON_PROFILES}]"

cat <<EOF > "${TARGET_DIR}/config/project-profile.json"
{
  "\$schema": "https://json-schema.org/draft/2020-12/schema",
  "project": "${PROJECT_NAME}",
  "version": "0.1.0",
  "frameworkVersion": "${FRAMEWORK_VERSION}",
  "profiles": ${JSON_PROFILES},
  "localization": {
    "enabled": true,
    "default": "en",
    "supported": [
      "en",
      "de",
      "fr",
      "fi",
      "ru",
      "ka",
      "el"
    ],
    "policyFile": "config/i18n-policy.json"
  },
  "quality": {
    "pre_commit": true,
    "tests_required": true,
    "security_checks": true,
    "privacy_checks": true
  },
  "privacy": {
    "enabled": true,
    "policyFile": "config/privacy-policy.json"
  }
}
EOF

if [[ -f "${TEMPLATE_ROOT}/templates/privacy/ROPA_AND_SUBPROCESSORS.md" ]]; then
    if [[ "${TEMPLATE}" == "telegram-rag-bot" ]]; then
        mkdir -p "${TARGET_DIR}/handover"
        cp "${TEMPLATE_ROOT}/templates/privacy/ROPA_AND_SUBPROCESSORS.md" "${TARGET_DIR}/handover/"
    else
        cp "${TEMPLATE_ROOT}/templates/privacy/ROPA_AND_SUBPROCESSORS.md" "${TARGET_DIR}/"
    fi
fi

# Handle Blueprint Templates
if [[ "${TEMPLATE}" == "telegram-rag-bot" ]]; then
    TEMPLATE_SRC="${TEMPLATE_ROOT}/templates/telegram-rag-bot"
    if [[ ! -d "${TEMPLATE_SRC}" ]]; then
        echo "Error: Template '${TEMPLATE}' not found at ${TEMPLATE_SRC}" >&2
        exit 1
    fi

    echo "▶ Injecting 'telegram-rag-bot' Golden Reference blueprint..."
    mkdir -p "${TARGET_DIR}/src" "${TARGET_DIR}/docs" "${TARGET_DIR}/tests" "${TARGET_DIR}/storage" "${TARGET_DIR}/deploy" "${TARGET_DIR}/handover"
    cp -r "${TEMPLATE_SRC}/src/." "${TARGET_DIR}/src/"
    cp -r "${TEMPLATE_SRC}/docs/." "${TARGET_DIR}/docs/"
    cp -r "${TEMPLATE_SRC}/locales/." "${TARGET_DIR}/locales/"
    cp -r "${TEMPLATE_SRC}/tests/." "${TARGET_DIR}/tests/"
    if [[ -d "${TEMPLATE_SRC}/deploy" ]]; then
        cp -r "${TEMPLATE_SRC}/deploy/." "${TARGET_DIR}/deploy/"
    fi
    if [[ -d "${TEMPLATE_SRC}/handover" ]]; then
        cp -r "${TEMPLATE_SRC}/handover/." "${TARGET_DIR}/handover/"
    fi
    cp "${TEMPLATE_SRC}/Dockerfile" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/docker-compose.yml" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/requirements.txt" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/.env.example" "${TARGET_DIR}/"
    cp "${TEMPLATE_SRC}/README.md" "${TARGET_DIR}/"
    if [[ -f "${TEMPLATE_SRC}/README_RU.md" ]]; then
        cp "${TEMPLATE_SRC}/README_RU.md" "${TARGET_DIR}/"
    fi
    if [[ -f "${TEMPLATE_SRC}/Makefile" ]]; then
        cp "${TEMPLATE_SRC}/Makefile" "${TARGET_DIR}/"
    fi

    mkdir -p "${TARGET_DIR}/storage"

    # Replace template placeholder project names
    sed -i "s/smart_bot_service/${PROJECT_NAME}_service/g" "${TARGET_DIR}/docker-compose.yml"
    sed -i "s/smart_bot/${PROJECT_NAME}/g" "${TARGET_DIR}/docker-compose.yml"
    sed -i "s/# Smart Bot/# ${PROJECT_NAME}/g" "${TARGET_DIR}/README.md"

elif [[ "${TEMPLATE}" == "blank" ]]; then
    # Generate base README.md for new blank project
    cat <<EOF > "${TARGET_DIR}/README.md"
# ${PROJECT_NAME}

Autonomous AI application developed under the **Universal AI Development Standard**.

## Active Technology Profiles
- ${PROFILES}

## Quality & Standards
- **AI Directives**: [\`GEMINI.md\`](./GEMINI.md) and [\`.agents/rules/\`](./.agents/rules/)
- **Technology Standards**: [\`standards/\`](./standards/)
- **Multilingual Support**: [\`locales/\`](./locales/) (en, de, fr, fi, ru, ka, el - default: en)
- **Pre-Commit Enforcement**: [\`.pre-commit-config.yaml\`](./.pre-commit-config.yaml)

## Quick Start
\`\`\`bash
# Install Git hooks and run initial validation
./scripts/install_hooks.sh

# Run project validation suite
python3 scripts/validate_project.py

# Audit frontend/web UI for legacy patterns (when typescript profile is active)
make web-audit
\`\`\`
EOF
else
    echo "Warning: Unknown template '${TEMPLATE}'. Proceeding with blank scaffold."
fi

# Ensure all scripts are executable
chmod +x "${TARGET_DIR}/scripts/"*.sh "${TARGET_DIR}/scripts/"*.py

echo "▶ Initializing Git repository and activating pre-commit in destination..."
(
    cd "${TARGET_DIR}"
    ./scripts/install_hooks.sh
)

if [[ "${CREATE_VENV}" == true ]]; then
    echo "▶ Initializing Python virtual environment in .venv..."
    python3 -m venv "${TARGET_DIR}/.venv"
    if [[ -f "${TARGET_DIR}/requirements.txt" ]]; then
        echo "▶ Installing dependencies from requirements.txt into .venv..."
        "${TARGET_DIR}/.venv/bin/pip" install --upgrade pip --quiet
        "${TARGET_DIR}/.venv/bin/pip" install -r "${TARGET_DIR}/requirements.txt" --quiet
    fi
    echo "✓ Python virtual environment ready at: ${TARGET_DIR}/.venv"
fi

echo "================================================================="
echo "✓ Successfully scaffolded project '${PROJECT_NAME}' at:"
echo "  ${TARGET_DIR}"
echo "================================================================="
