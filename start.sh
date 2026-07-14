#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -d .venv ]]; then
  echo "Virtual environment not found. Run ./install.sh first."
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

if [[ ! -f web/icon-192.png ]] || [[ ! -f web/icon-512.png ]]; then
  python generate_icons.py || true
fi

if [[ ! -f storage/certs/server.pem ]] || [[ ! -f storage/certs/server.key ]]; then
  echo "Generating SSL certificates..."
  python generate_ssl.py
fi

python run.py
