#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -d .venv ]]; then
  echo "Virtual environment not found. Run ./install.sh first."
  exit 1
fi

source .venv/bin/activate

if [[ ! -f storage/certs/server.pem ]] || [[ ! -f storage/certs/server.key ]]; then
  echo "Generating SSL certificates..."
  python generate_ssl.py
fi

python run.py
