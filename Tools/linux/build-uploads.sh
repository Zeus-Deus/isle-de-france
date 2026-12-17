#!/usr/bin/env bash
# Build into an explicitly named private directory. No driver installation.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
where=${1:?pass an output directory}
mkdir -p "$where"
g++ -std=c++17 -Wall -Wextra -Werror -O2 "$src/../tests/upload-policy.cc" -o "$where/check-policy"
"$where/check-policy"
g++ -std=c++17 -Wall -Wextra -Werror -shared -pthread -O2 -fvisibility=hidden -fvisibility-inlines-hidden -fPIC -Wl,-z,defs,-z,relro,-z,now,--exclude-libs,ALL -static-libstdc++ -static-libgcc "$src/MorneUploads.cpp" -o "$where/libMorneUploads.so"
cp "$src/VK_LAYER_MORNE_uploads.json" "$where/"
