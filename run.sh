#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x .venv/bin/python ]]; then
    echo "Environnement absent. Exécutez d'abord ./install_kali.sh" >&2
    exit 1
fi

exec .venv/bin/python -m glasswave "$@"
