#!/usr/bin/env bash
# Prefer the self-contained Linux build. With only sources present run the actual UE game.
set -euo pipefail
P=$(cd -- "$(dirname -- "$0")" && pwd)
U=${UE_ROOT:-"$HOME/Downloads/UnrealEngine-5.9.0"}
GAME="$P/Builds/Linux/Morne.sh"
if [[ ${1:-} == --check ]]; then
    test -s "$P/Morne.uproject" && test -s "$P/Content/LeMorne/WestShore.umap" && test -s "$P/Content/Field/Swash.pcm" && test -s "$P/Content/Field/Runup.hgt" || exit 2
    if [[ -x $GAME && ${MORNE_EDITOR_GAME:-0} != 1 ]]; then printf 'UE 5.9 / Morne.uproject → %s\n' "$GAME"; exit 0; fi
    [[ -x $U/Engine/Binaries/Linux/UnrealEditor ]] || { printf 'Missing UE 5.9, set UE_ROOT.\n' >&2; exit 2; }
    printf 'UE 5.9 / %s (game mode)\n' "$P/Morne.uproject"; exit 0
fi
opts=(-NoCrashReports -NoCrashReportClient -NoAnalytics -NoLiveCoding -NoSteam -NoLauncher -NoSplash -windowed -ResX="${MORNE_WIDTH:-1600}" -ResY="${MORNE_HEIGHT:-900}")
if [[ -x $GAME && ${MORNE_EDITOR_GAME:-0} != 1 ]]; then exec "$GAME" "${opts[@]}" "$@"; fi
[[ -x $U/Engine/Binaries/Linux/UnrealEditor ]] || { printf 'No package found. Set UE_ROOT to your UE 5.9 installation.\n' >&2; exit 2; }
if [[ ! -f $P/Binaries/Linux/libUnrealEditor-Morne.so || ! -f $P/Binaries/Linux/libUnrealEditor-MorneWorkshop.so ]]; then "$P/build.sh"; fi
exec "$U/Engine/Binaries/Linux/UnrealEditor" "$P/Morne.uproject" -game "${opts[@]}" "$@"
