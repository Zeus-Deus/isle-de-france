#!/usr/bin/env bash
set -euo pipefail
P=$(cd -- "$(dirname -- "$0")" && pwd)
U=${UE_ROOT:-"$HOME/Downloads/UnrealEngine-5.9.0"}
[[ -f $P/Morne.uproject && -x $U/Engine/Binaries/Linux/UnrealEditor ]] || { printf 'Set UE_ROOT to the directory containing Engine/ for UE 5.9.\n' >&2; exit 2; }
if [[ ${1:-} == --check ]]; then printf 'UE 5.9 / %s\n' "$P/Morne.uproject";exit 0;fi
if [[ ! -f $P/Binaries/Linux/libUnrealEditor-Morne.so || ! -f $P/Binaries/Linux/libUnrealEditor-MorneWorkshop.so ]]; then "$P/build.sh";fi
exec "$U/Engine/Binaries/Linux/UnrealEditor" "$P/Morne.uproject" -NoCrashReports -NoCrashReportClient -NoRestoreOpenAssetTabs -NoLiveCoding -NoSteam -NoLauncher -NoAnalytics "$@"
