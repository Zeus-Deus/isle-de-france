#!/usr/bin/env bash
# This game only. Never write to the system or user Vulkan installation.
set -euo pipefail
here=$(dirname -- "$(readlink -f -- "$0")")
layer="$here/Uploads"
app="$here/Morne/Binaries/Linux/Morne"
if [[ ! -x $app ]]; then
    printf 'Missing executable %s. Extract the complete Linux folder with permissions.\n' "$app" >&2
    exit 2
fi
mode=${MORNE_UPLOADS:-auto}
case $mode in
    stock) ;;
    auto|coherent)
        if [[ -r $layer/libMorneUploads.so && -r $layer/VK_LAYER_MORNE_uploads.json && $layer != *:* ]]; then
            # UE 5.9 Linux sets VK_LAYER_PATH itself when the SDK isn't
            # installed, so VK_ADD_LAYER_PATH alone is not sufficient.
            export VK_LAYER_PATH="$layer${VK_LAYER_PATH:+:$VK_LAYER_PATH}"
            export VK_INSTANCE_LAYERS="VK_LAYER_MORNE_uploads${VK_INSTANCE_LAYERS:+:$VK_INSTANCE_LAYERS}"
        elif [[ $mode == coherent ]]; then
            printf 'The optional Vulkan upload layer is unavailable. Use MORNE_UPLOADS=stock.\n' >&2
            exit 2
        fi
        ;;
    *) printf 'MORNE_UPLOADS must be auto, coherent or stock.\n' >&2; exit 2 ;;
esac
exec "$app" Morne "$@"
