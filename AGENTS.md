# Working on West Shore

This is a Linux UE 5.9 project. Pull Git LFS before opening `Morne.uproject`; the map, Unreal assets and field data must be real files, not pointers. Set `UE_ROOT` to the directory containing `Engine/`.

- Runtime code is in `Source/Morne`. Keep the guided route and free movement on the same player camera so lighting comparisons reflect what the player sees.
- `Source/MorneWorkshop` is editor-only. Art recipes and shaders live in `Tools/coast/`; changing a recipe does not update the saved Unreal asset. Use a disposable project copy, follow [BUILDING.md](BUILDING.md), and verify the result in a fresh editor before replacing generated content.
- Build with `./build.sh`. Check `./editor.sh --check` and `./play.sh --check`, then test `MORNE_EDITOR_GAME=1 ./play.sh` so a stale package cannot mask the edit. Walk from the grove to the water, crouch, turn inland and compare GI with **G**. Launcher checks alone do not prove rendering.
- For a source check run `python3 -B Tools/tests/check_portable.py`. The build guide covers art validation. Keep logs, captures and caches out of commits. Preserve [source notices](CREDITS.md) when sharing terrain or builds.
- Keep commits focused, run `git diff --cached --check` and `git lfs fsck`, and review the exact files and image metadata before pushing. Only publish when requested.

## PlayRelay

Use PlayRelay as this project's semantic game development and verification interface.
When PlayRelay MCP is available, inspect its current tools and capabilities and use
the appropriate ones throughout the project. Keep project-specific mechanics in
this repository and follow the current PlayRelay documentation for setup and updates.
