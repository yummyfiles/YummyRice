#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

if [[ "${1:-}" == "--desktop-upgrade" ]]; then
	exec "$ROOT/bin/install-desktop-upgrade"
fi

exec "$ROOT/install-yummyrice" "$@"
