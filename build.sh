#!/usr/bin/env bash
set -euo pipefail
P=$(cd -- "$(dirname -- "$0")" && pwd)
U=${UE_ROOT:-"$HOME/Downloads/UnrealEngine-5.9.0"}
if [[ ! -x "$U/Engine/Build/BatchFiles/Linux/Build.sh" ]]; then
    printf 'Set UE_ROOT to the directory containing Engine/ for UE 5.9.
' >&2; exit 2
fi
exec "$U/Engine/Build/BatchFiles/Linux/Build.sh" "${1:-MorneEditor}" Linux Development -Project="$P/Morne.uproject" -NoHotReloadFromIDE -MaxParallelActions="${MORNE_JOBS:-5}"
