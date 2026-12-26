# Build and edit West Shore

[Back to the walk](README.md)

Install Git LFS and run `git lfs pull` from the checkout before opening the project. Unreal cannot load pointer files as assets.

## Open and build

The map is `Content/LeMorne/WestShore.umap`. The authored assets and the map are already saved; **do not run the generators just to edit the scene**. Point `UE_ROOT` at the directory containing `Engine/` in Epic's Linux 5.9 installation. The launchers also recognise `$HOME/Downloads/UnrealEngine-5.9.0`. Build the editor target first if you extracted the sources on a new machine.

```sh
./build.sh                         # MorneEditor, Linux Development
./editor.sh                        # open the level in Unreal Editor
MORNE_EDITOR_GAME=1 ./play.sh      # game from editable content, bypass any package
./package.sh "$PWD/Builds"         # BuildCookRun; use an empty output directory
```

If `Builds/Linux/Morne.sh` exists, `./play.sh` prefers it. It does **not** silently recook after an edit. `./package.sh` protects an existing package; choose a fresh output directory for another edition. `MORNE_WIDTH` / `MORNE_HEIGHT` select the window dimensions. `MORNE_JOBS` limits build parallelism.

**Small BAR GPUs.** On the test RTX 3090 the host-visible device-local aperture is 256 MiB, distinct from the 24 GiB texture/geometry memory. With two editors already open UE tried to allocate 1 MiB temporary blocks on the saturated aperture before retrying in coherent host memory. The packaged Linux launcher requests a local Vulkan layer (`Tools/linux/`) that removes the small BAR from the eligible types for that exact temporary uniform/upload buffer recipe when a coherent host alternative exists. It never writes a driver setting, filters a failed allocation, changes a render target or alters the associated GI passes. UMA and large BAR devices keep the native choice. Set `MORNE_UPLOADS=stock` for the standard path or `MORNE_UPLOAD_TRACE=1` to log the actual bindings on stderr. Building this helper requires `g++` with C++17 and the Vulkan development headers; `MORNE_UPLOADS=stock ./package.sh ...` omits it. The standalone build needs neither compiler nor SDK.

The separate ray-tracing geometry budget is 2048 MiB. About 303 MiB of proxy geometry stays resident on the test GPU in the original walk. This leaves room to turn toward the mountain without shrinking texture quality or changing Unreal's residency warning threshold. The budget limits eviction, not an up-front allocation.

The runtime lives in `Source/Morne`. `BeachWalker` owns player input, sun and movement, `FollowShore` is the same walk used by **P** and the recorder, `Stride` and `Imprints` handle the body and sand, and `StepWater` and `ShoreSound` react to contact. `LightStudy` and `ShoreLinear` export from the real game view; no second camera is used. `Source/MorneWorkshop` is editor-only. The main render materials are under `Content/LeMorne/Materials`; their authored shader source is in `Tools/coast/shaders`. The collision surface is separate from the detailed Nanite beach. The landscape looks outward well beyond the bounds of play.

## Rebuild the procedural art (optional)

Use a **disposable project copy** for this process. `prepare` writes field audio and a run-up grid under `Content/Field`, and `author` replaces the generated level. A Python 3.12 environment matching `Tools/requirements.txt` and sufficient space for several gigabytes of work data are required. The first preparation retrieves the credited scans, elevation and sound. Public download availability is outside the project. Photographs used for scale and lighting are references, not part of the build.

```sh
python3.12 -m venv Tools/.venv
Tools/.venv/bin/python -m pip install -r Tools/requirements.txt
ART="$PWD/ArtCache"
Tools/.venv/bin/python -B Tools/rebuild.py --cache "$ART" --stage prepare
# Repeat just the data checks:
Tools/.venv/bin/python -B Tools/rebuild.py --cache "$ART" --stage validate
```

Authoring uses **Epic's bundled Unreal MCP**, not a third-party bridge. The editor-only plugins are listed in `Morne.uproject`. Use the 5.9 editor's local MCP server for this copy of the project and its Python scripting toolset. The client imports Epic's own `Engine/Extras/AgentTools/mcp/mcp_smoke.py`, checks `unreal-mcp` and `5.9.*`, and addresses the loopback endpoint. Keep this editor local. Do not send write requests to an editor running an unrelated project.

For a **field book** change, keep the existing map and the measured game photographs. The expedition kit is a separate recipe from the base landscape. `Tools/expedition/kit.py OUT FONTS PLATES` generates the packet and instruments together. `PLATES` holds the matching in-game `0.jpg` through `3.jpg` (including both original camera views); do not substitute location photographs. Use `check_field_assets.py OUT --kit`, `check_dispatch_assets.py OUT` and `check_field_set_fit.py OUT` under `Tools/tests/`. For a lettering-only revision, `Tools/expedition/dispatch.py NEW_OUT FONTS PLATES` makes the four-package subset, including the reader. Rebuild whenever the words or order in `Source/Morne/Dispatch.h` change. Use `Tools/editor/author.py NEW_OUT --stage assets --port "$MCP_PORT"` in a disposable copy with the saved coast materials and textures. In a fresh editor compare source pixels, material expressions and mesh positions using `ShoreWorkshop.inspect_source` before adopting any package. The printed answers and the runtime card index must ship together.

On Linux, run `Tools/tests/check_logbook_mcp.py PLAYRELAY SEAT BOOK` in the relay Python environment against a fresh **private** game. `BOOK` is the absolute path to the new slot's `.logbook` under `Saved/Lemuria`. The test answers Noémie and takes the first photograph. It watches the directory for an uninterrupted replacement and checks both records. Restart that game and check the photograph and the reply together. This tests live file visibility, not power-loss recovery.

For **the gate**, `Tools/expedition/warmrail.py NEW_OUT` makes the moving pair and their shelter. The stand-alone subset uses the existing `M_FieldTimber`; the full prepare path includes the material. The two printed textures come from the field kit above. Check `check_ornata_assets.py NEW_OUT`, `check_warm_rail_assets.py NEW_OUT GATE_DIR` (`GATE_DIR` contains the original `SM_FieldGate.bin`) and the kit checks. Compile `Tools/tests/check_rail_strike.cc` with C++17 and `-I Source/Morne`. Pass `--samples`, redirect its output to a scratch file and run `check_rail_contact.py NEW_OUT SAMPLE_FILE`. This measures a mesh-space approximation, not the Vulkan result. Compare shapes and resident triangle counts again on a fresh native readback. Run `check_rail_mcp.py` on a blank private game, then with `--resume` after restarting that slot. It does not navigate by the guide or place the player at the gate.

For **the cleaning station**, `Tools/expedition/cleaner.py NEW_OUT` emits `SM_Cleaner` and `M_Cleaner`. Run `check_cleaner_assets.py NEW_OUT` and `check_cleaner_player.py` under `Tools/tests/`. The optional `check_cleaner_shaders.py NEW_OUT` needs `glslangValidator` and `spirv-val` and does not compile Unreal permutations. Compile `check_cleaner.cc` with C++17 and `-I Source/Morne`, run from the project root with a scratch trace filename and give that file to `check_cleaner_assets.py NEW_OUT --trace TRACE_FILE` to include clearance against the moving grazer. Reopen both packages, check source positions with `check_field_shapes.py` and verify the two shader bodies and scalar bindings. Use `check_cleaner_mcp.py` on a fresh isolated game. It takes the boat from shore, not a recorder start at the reef.

For **tropicbirds and the lagoon schools**, `rebuild.py` appends both to the coast library. To reproduce just the seven packages in an empty directory, run the following from the project root using the art environment. `--shader` and `--shaders` check standalone shader stages with `glslangValidator` and `spirv-val`, not the live Unreal draw.

```sh
Tools/.venv/bin/python -B Tools/expedition/tropicbird.py "$LIFE"
Tools/.venv/bin/python -B Tools/expedition/lagoon_life.py "$LIFE" "$LIFE"
Tools/.venv/bin/python -B Tools/tests/check_tropicbird_assets.py "$LIFE" --shader
Tools/.venv/bin/python -B Tools/tests/check_lagoon_assets.py "$LIFE" --shaders
```

Use the asset-only authoring pass in a disposable copy. Reopen the two materials, three meshes and both texture sources in a fresh editor and compare against `LIFE` with `check_native_payload.py` and the material graph checks. Leave the map and existing reef kit in place. Compile `Tools/tests/check_tropicbird.cc`, `check_lagoon.cc` and `check_attention.cc` separately with C++20 and `-I Source/Morne`; run from the project root with real LFS data. Run `check_tropicbird_player.py`, `check_lagoon_player.py` and `check_attention_runtime.py` too. The latter uses pose sinks, not a renderer. Inspect the shore and ridge sky, dive near the beach and approach both working and interrupted residents in the live game.

For **Pic-Pic** use `Tools/expedition/picpic.py NEW_OUT` and `Tools/tests/check_picpic_assets.py NEW_OUT --shader`. The two trees come from the existing `Spur.trail`. Compile `check_picpic.cc` and `check_canopy_audio.cc` separately with C++17 and `-I Source/Morne`. Run from the project root. Give the first executable a scratch trace filename and run `check_picpic_pose.py NEW_OUT TRACE PICTURES` from `Tools/tests` with the art Python. After reopening the six packages in a fresh editor, run `check_canopy.py NEW_OUT --reopened`. In play, listen from both sides of each tree, approach slowly, run past, then give the birds room to return. Check moving wing tips at the frame edge.

For **Dry Garden**, `Tools/expedition/drygarden.py NEW_OUT` creates the ten meshes (including the opened `SM_Returns`) and `M_DryGarden`. It needs the existing coast textures and `M_Spillway` in the disposable project. The full prepare path also builds the adjoining pressure works. Check `check_dry_garden_assets.py`, `check_garden_graph.py`, `check_return_arch.py`, `check_branch_mesh.py` and `check_shutter_well.py` on the merged library. Use only `--stage assets` for this change and restart the editor. Compare the reopened source report to `NEW_OUT` with `check_field_shapes.py` and `check_field_lods.py`. Transfer the complete group only. Do not regenerate the map or overwrite the field data.

For **the measuring street**, keep the coast from `--stage prepare` separate from the fitted equipment. The steps below use the same Python environment as the coast, the field kit's fonts and four measured plates, and empty output directories outside the project. Omit the acquisition step if the exact pinned graphical inputs are already in `INPUT/scaffold`. The [credits](CREDITS.md) distinguish those files from add-on code.

```sh
Tools/.venv/bin/python -B Tools/expedition/tailor.py --acquire "$INPUT"
Tools/.venv/bin/python -B Tools/tests/check_worker_sources.py "$INPUT"
Tools/.venv/bin/python -B Tools/expedition/tailor.py "$INPUT" "$FITTED"
Tools/.venv/bin/python -B Tools/expedition/intake.py "$JOINED" "$ART/compiled" "$FONTS" "$PLATES" "$FITTED"
Tools/.venv/bin/python -B Tools/tests/check_intake_plan.py "$JOINED"
Tools/.venv/bin/python -B Tools/tests/check_run_slips.py "$JOINED"
Tools/.venv/bin/python -B Tools/tests/check_press_type.py "$JOINED" "$JOINED"
Tools/.venv/bin/python -B Tools/tests/check_stand_plan.py
Tools/.venv/bin/python -B Tools/tests/check_stand_cull.py
```

`JOINED` carries the original `placement.json`. Don't replace the coast with a partial assembly or rebuild the map for a street change. In the disposable editor use `Tools/editor/author.py "$JOINED" --port "$MCP_PORT" --stage assets --only` followed by the exact changed asset names, in one invocation. Select a figure by its mesh name, not the skeleton. Each new `SK_` mesh creates its matching `Rig_` in the same pass. To refit an existing figure, start from a disposable copy **without either member** of that pair. The importer refuses a half-installed or in-place replacement. Reopen in a separate process and run `--stage verify` on the **whole** joined library. Check `check_native_payload.py`, `check_worker_readback.py` and `check_instance_seating.py` against that directory. Check the printed stock after changing `Ledger.h` or `Dispatch.h`. For a shift study use the developer-only `-MorneTraceShift` option with an unused save directory and follow `check_shift_trace.py` and `check_shift_feet.py`. A pose readback cannot show whether someone looks at you naturally.

For **the night freight**, the coast preparation includes the two stair turns, the opened street and the lower room. `intake.py` adds the brake and its fittings. In `Tools/tests/` run `check_freight_library.py`, `check_freight_shell.py`, `check_freight_seal.py` and `check_brake_bore.py` on `JOINED`. The ordinary street, its headworks and the sling dock changed too: replacing only the moving parts leaves a wall across the stair. For an update from the measuring street, use the asset-only procedure above with this group:

```text
SM_MeasureStreet SM_Headworks SM_SlingDock SM_FreightStair SM_Undercroft
SM_FreightFrame SM_FreightTray SM_FreightRings SM_FreightWheel SM_FreightShoe
SM_FreightLine SM_FreightFork SM_FreightHatch
```

Reopen against the whole library. Retain the old map and the complete placement plan. Check the full and distant models of the new stonework and use `check_freight_mcp.py` in private games at the return bars with both earned receipts. In a separate disposable copy omit `SM_FreightHatch` and check `--missing`: the upper room should still work, but both openings must be sealed. Verify the return to the launch and the stored book independently. Use the actual player camera to judge sight lines and the sound at both ends of the rope.

Run `check_freight_rejoin.cc` and `check_dial_layer.cc` with the four field files `Tongue.cave`, `Slip.hgt`, `Cap.hgt`, `Rocks.hgt` in that order. In play, step against the inside of the flight and request a return without steering away. Repeat against the west wall below. Look up towards the return dial from there, then face it from the gallery: only the exposed side should answer.

For **the washhouse**, run the measuring street recipe again, including `tailor.py`. From the night freight and wrack line build, author this group together. Include the paper stock even if the upstairs desks haven't moved. `Rig_Oren` is produced by `SK_Oren`.

```text
T_Oren T_WardLinen T_WardWeft T_RunSlips M_Oren M_WardLinen SK_Oren
SM_FreightPost SM_FreightDryer SM_FreightHorse SM_FreightLinen SM_NightDesk
SM_FilterCradle SM_FilterHearth SM_FilterFan SM_BearHand1 SM_BearHand2 SM_BearHand3 SM_BearHand4
```

Run `check_wash_library.py`, `check_wash_delivery.py`, `check_ward_stand.py`, `check_linen.py` and `check_worker_parents.py` on `JOINED`. Compare the rack and moving grips against their neighbours and the open dive hand. `HEARTH` and `OPEN` are two separate, empty scratch directories outside the project. Neither replaces the joined library.

```sh
Tools/.venv/bin/python -B Tools/expedition/hearth.py "$HEARTH"
Tools/.venv/bin/python -B Tools/expedition/scull.py "$OPEN"
Tools/.venv/bin/python -B Tools/tests/check_hearth.py "$HEARTH" "$JOINED"
Tools/.venv/bin/python -B Tools/tests/check_bearhand.py "$JOINED" "$OPEN" "$JOINED"
```

Check the full cold readback, not just the new packages. Run `check_portage_road.cc` with the same four inputs as `check_freight_rejoin.cc`. Run `check_load_sight.cc`, `check_desk_step.py` and `check_reach_idle.py` as well.

Run `python3 -B Tools/tests/check_press_attention.py` for the two upper rolls and Oren's desk. It compiles the player code through the save decision with stand-ins for the scene and write sink. In a separate live test, aim low at the shut rack before meeting Oren and hand back control. Let it open and close. When you resume, the first knock must still give his account of the boot. Stay for the next opening yourself, then check the new question and reload the book. Don't pause the wash to prevent an unattended discovery.

In private games at the return bars, `check_ward_mcp.py` covers talking first and `--thread-first`; use `--resume` on each earned result. `check_portage_mcp.py` uses `--case install` on a sealed entry and `--case fitted` on the saved result, or `--case paired` on a named entry. Try omitting one hand or the fan in separate disposable copies with `--case missing`. With stream timing active, release before and after transfer and try backing up during a knock. Look down until the load covers the button, then over the rim from the same spot. Check both landings with the player camera and get back to the boat.

For **Glass Row's market**, fit the two people first, then write the stalls, bakery end, struck stone, lamps, water, case lid and lifebuoy together. `FITTED` is the directory holding the MPFB `scaffold` checked by `check_worker_sources.py`. The three outputs must be new or empty. `T_Patch.png` from the coast preparation decides where water lies on the floor.

```sh
Tools/.venv/bin/python -B Tools/expedition/stallkeeper.py "$FITTED" "$SURI"
Tools/.venv/bin/python -B Tools/expedition/porter.py "$FITTED" "$TAVI"
Tools/.venv/bin/python -B Tools/expedition/market.py "$MARKET" "$SURI" "$TAVI" "$ART/compiled"
Tools/.venv/bin/python -B Tools/tests/check_market_stock.py "$MARKET"
Tools/.venv/bin/python -B Tools/tests/check_market_finish.py "$MARKET"
Tools/.venv/bin/python -B Tools/tests/check_market_spill.py "$MARKET" "$ART/compiled/T_Patch.png"
Tools/.venv/bin/python -B Tools/tests/check_bakery_end.py "$MARKET"
```

`drape.py` lets the bakery's aprons, towel and basket cloth fall until they rest, which takes a minute or two. The build stops if one is still moving or its threads are drawn out.

`check_porter_way.cc` walks a visitor into the water carrier's lane. `check_swim_off.cc` and `check_tow_escape.cc` look for places in the shallows that a swimmer can't leave; they take `Slip.hgt`, `Cap.hgt` and, for the first, `Rocks.hgt` from `Content/Field`. `M_MarketFlame` is additive and its mesh opts out of ray tracing. The heavy market meshes need the distant proxy in `ShoreWorkshop.cpp`, or the engine's resident geometry warning comes back.

For **the wrack line**, use the coast preparation with `sandrunner.py` and rebuild the field set from `Dispatch.h`. In a disposable project use the same asset-only procedure for `T_SandGrain T_StrandFibre T_Dispatches M_SandRunner SM_SandRunner SM_SandRefuge`. Save the packages and reopen the whole library, not just the six changes. Keep `WestShore` and its existing shoreline data. The toe samples in `SandFooting.h` belong to this triangulation.

Run `check_sandrunner_art.py`, `check_sandrunner_shaders.py` and `check_dispatch_assets.py` on `JOINED`. Give `check_sandrunner_patch.py` the joined directory, `Content/Field/Runup.hgt` and the joined directory again. Compile the C++17 checks `check_sandrunner.cc`, `check_sand_cadence.cc`, `check_sand_letter.cc` and `check_sand_watch.cc` with `Source/Morne` on the include path. Pass the watch executable's `--samples` output file as the second argument to `check_sand_veil.py` after `JOINED`.

In private PlayRelay games run `check_sand_mcp.py` with its two positional arguments as for the other player tests, then `--resume` on that earned book. Use a second new book for `--quiet`, followed by `--resume --quiet`. In a separate copy remove only `SM_SandRefuge` and use `--missing`. Don't use a player's book for these tests. Check a crouched, moving and returning view in the rendered game as well.

**Full landscape rebuild only** (not an equipment or street update):

```sh
# In the disposable copy only. Set MCP_PORT to the actual local port.
Tools/.venv/bin/python -B Tools/rebuild.py --cache "$ART" --stage author --port "$MCP_PORT" --replace-generated-map
# Close and start a fresh editor on the saved copy, then use its current port:
Tools/.venv/bin/python -B Tools/rebuild.py --cache "$ART" --stage verify --port "$MCP_PORT"
```

The fresh readback checks material graphs, mesh positions, texture sources, level bindings, lights and instance counts. Editing generated `.uasset` files by hand is possible; preserve those edits separately before re-authoring. The `prepare` stage also merges the authored Dry Garden tracer-bullet bundle (`SM_DryGardenBody`, channel, flow, salt and handle meshes plus `M_DryGarden`) into the compiled manifest; run `Tools/tests/check_dry_garden_assets.py` against that manifest before authoring. The runtime keeps the slice reversible when those packages are absent, so a source build alone does not claim that the garden is visible. See the [credits](CREDITS.md) before sharing terrain, audio, footage or a build.