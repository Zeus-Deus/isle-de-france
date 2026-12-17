#!/usr/bin/env bash
# Add our controls, field notes, data notices and local launcher to a
# freshly staged Linux client. This never edits an Unreal installation.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
P=$(cd -- "$src/../.." && pwd)
root=${1:?pass the staged Linux directory}
[[ -f $root/Morne.sh && -x $root/Morne/Binaries/Linux/Morne && -r $root/Morne/Content/Paks/Morne-Linux.utoc ]] || exit 3
cp "$P/CREDITS.md" "$P/PLAY.md" "$P/FIELD-NOTES.md" "$root/"
mkdir -p "$root/Notices"
for section in massif filao wrack stride; do cp "$P/Tools/$section/CREDITS.md" "$root/Notices/$section.md"; done
cp "$P/Tools/massif/WorldDEM-30-Licence.txt" "$root/Notices/"
if [[ ${MORNE_UPLOADS:-auto} != stock ]]; then
    bash "$src/build-uploads.sh" "$P/Intermediate/MorneUploads"
    mkdir -p "$root/Uploads"
    install -m 0644 "$P/Intermediate/MorneUploads/"{libMorneUploads.so,VK_LAYER_MORNE_uploads.json} "$root/Uploads/"
fi
install -m 0755 "$src/Morne.sh" "$root/Morne.sh"
