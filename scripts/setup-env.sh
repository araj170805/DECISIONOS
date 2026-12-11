#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT_ENV="$ROOT_DIR/.env"
ROOT_EXAMPLE="$ROOT_DIR/.env.example"
FRONTEND_ENV="$ROOT_DIR/frontend/.env.local"
FRONTEND_EXAMPLE="$ROOT_DIR/frontend/.env.example"
FORCE="${1:-}"

generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 32
  else
    python3 -c "import secrets; print(secrets.token_hex(32))"
  fi
}

if [[ ! -f "$ROOT_ENV" || "$FORCE" == "--force" ]]; then
  SECRET="$(generate_secret)"
  sed "s|replace-with-a-strong-64-char-random-secret-key|$SECRET|g" "$ROOT_EXAMPLE" > "$ROOT_ENV"
  echo "[DecisionOS] Created .env with a freshly generated SECRET_KEY."
else
  echo "[DecisionOS] .env already exists (pass --force to overwrite)."
fi

if [[ ! -f "$FRONTEND_ENV" || "$FORCE" == "--force" ]]; then
  cp "$FRONTEND_EXAMPLE" "$FRONTEND_ENV"
  echo "[DecisionOS] Created frontend/.env.local."
else
  echo "[DecisionOS] frontend/.env.local already exists (pass --force to overwrite)."
fi

echo ""
echo "Next steps:"
echo "  1. Edit .env and add GOOGLE_API_KEY (or OPENAI_API_KEY) for natural-language AI Analyst queries."
echo "  2. For PostgreSQL + pgvector via Docker, set DATABASE_URL=postgresql+psycopg://decisionos:decisionos@localhost:5432/decisionos"
