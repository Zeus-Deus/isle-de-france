#!/usr/bin/env bash
# Build and stage the native Linux client. The editor toolsets stay outside the game.
set -euo pipefail
P=$(cd -- "$(dirname -- "$0")" && pwd)
U=${UE_ROOT:-"$HOME/Downloads/UnrealEngine-5.9.0"}
OUT=${1:-"$P/Builds"}
[[ -f $P/Content/LeMorne/WestShore.umap && -s $P/Content/Field/Swash.pcm && -s $P/Content/Field/Runup.hgt ]] || { printf 'Missing saved map or sound. See README.\n' >&2; exit 2; }
[[ -x $U/Engine/Build/BatchFiles/RunUAT.sh ]] || { printf 'Set UE_ROOT to the directory containing Engine/ for UE 5.9.\n' >&2; exit 2; }
if [[ -e $OUT/Linux/Morne.sh ]]; then printf 'Preserving an existing package. Supply a new archive directory.\n' >&2; exit 2; fi
mkdir -p "$OUT"
# Linux AutomationTool selects the first file called env, even if it is merely
# a non-executable shell fragment. Resolve the real utility for this invocation.
PATH="/usr/bin:/bin:$PATH" "$U/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$P/Morne.uproject" -nop4 -utf8output -unattended -build -platform=Linux -clientconfig=Development -cook -map=/Game/LeMorne/WestShore -stage -pak -iostore -compressed -archive -archivedirectory="$OUT" -nodebuginfo -nocompileeditor -noP4 -NoTurnkeyVariables -NoCrashReports -NoCrashReportClient -additionalcookeroptions="-NoSound -NoAnalytics -NoLiveCoding -NoCrashReports -NoCrashReportClient -NoTrace -unattended" -ubtargs="-MaxParallelActions=${MORNE_JOBS:-5}"
bash "$P/Tools/linux/finish.sh" "$OUT/Linux"
