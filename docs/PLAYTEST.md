# LEMURIA · playing the development build

**Start at the grove.** Choose **Enter the shore**, then **N** to read the field book. Use **E** to turn a page and **N** to put it away. Walk up to the orange tripod near the water. Use **E** to look through it, let the view settle, then use **E** again. The next sheet unlocks when you take the picture, not when you walk past the camera.

**Calling Noémie is optional.** With the book open, tap **J** to unfold the reader. **Q** brings it closer. Choose the top reply with **E**, the other with **J**, or fold the book with **N** without answering. After a reply, **E** returns to the paper. Once sent, your words stand. Leave the book packed and take the photograph first for a different conversation. On land with the book closed, **J** still follows the trail.

**Sound and look speed.** Choose **Settings** beside **Controls**, press **O** while playing, or tap the sliders beside Pause on a touch screen. Volume runs from 0 to 100%. **M** mutes and restores the last audible level. Look sensitivity runs from 0.25× to 3.00× for both mouse and drag. The original feel is **1.00×**. Use **Reset defaults** to restore both.

You can adjust the sound while listening in the game. The panel releases your movement keys, but the live world keeps running. Choose **Done** to return to play. **Esc** closes Settings first; outside the panel it releases control. The cover stays silent until you enter. Settings stay in this browser on this site when local storage is available, not in the field book. The native player has a separate **O** menu for volume and mouse/right-stick sensitivity.

**By the tripod.** Look for little tracks under the curled bark on the sand. Crouch with **C** a step or two back, book closed. When the crab comes out, watch it quietly and press **E**. Fold the reader with **N**, with or without answering. If you see the small claw scoop and lift sand to its mouth, try **E** again. The conversation can wait. Nothing here takes a picture or answers the original call.

**At the low gate.** Try **C** on the beach side and back off a step. Keep the book closed. Hold **Q** to look closer if you like. If something comes out from under the repair, watch it without moving for a second, then use **E**. Try again if you see it catch an ant. It can miss, hide or leave. This is not a timed objective or a third exposure.

## Local PlayRelay station

The browser shows the actual Unreal camera, not a WebGL scene or a recording. Use one tab on the same Linux machine as the game. The station uses PlayRelay 0.5.1, its Docker Compose broker and an isolated, offscreen Unreal 5.9 development player. It streams the game's stereo mix. No desktop, microphone or speaker capture is needed.

For a clean start, [set up the engine](../BUILDING.md) and use the real Git LFS objects. You need Python 3.12 with `Tools/relay/requirements.txt`, a trusted [PlayRelay 0.5.1 checkout](https://github.com/Zeus-Deus/playrelay/tree/v0.5.1), Docker Compose, the pinned images from the game, station and installed broker definitions, the NVIDIA Vulkan ICD and a `nvidia.com/gpu=0` CDI device. Building the project-local Vulkan upload layer needs a C++17 compiler and Vulkan headers.

From the project directory, set `UE_ROOT` to the directory containing `Engine`, `RELAY` to the installed PlayRelay checkout and `PY` to the interpreter in your private virtual environment. For a new environment install the dependencies with `"$PY" -m pip install -r Tools/relay/requirements.txt`. Keep the store outside the project in a real directory owned by you, not a symlink.

```sh
git lfs pull
"$PY" -IB Tools/relay/prepare.py "$RELAY"
./build.sh
./editor.sh --check
./play.sh --check
MORNE_EDITOR_GAME=1 ./play.sh --check
"$PY" -IB Tools/relay/playtest.py "$RELAY" --engine "$UE_ROOT" --check
STORE="$HOME/.cache/lemuria-playtest"
mkdir -m 700 -p "$STORE"
"$PY" -IB Tools/relay/playtest.py "$RELAY" --engine "$UE_ROOT" --store "$STORE" --slot walk --scale 60
```

Wait for `Play LEMURIA:`. The first run may spend a while compiling shaders. Open the **printed loopback URL**. If the default port (8080) is busy, choose another with `--port`. `--check` alone doesn't run a game. The launcher waits for the map, prewarmed rendering, increasing camera frames and the live game actions. No token belongs in the URL or in chat. Don't expose the port to other machines or forward the broker. Keep the project and engine content read-only during a session.

For native play instead, close the station and use `MORNE_EDITOR_GAME=1 ./play.sh -Lemuria`. Omit `-Lemuria` for the original West Shore experiment. A previously packaged player can be older than these sources.

## Controls and recovery

- **WASD** move, **mouse / arrows** look, **Shift** brisk walk, **C** crouch, **Q** inspect, **E** use, **N** read or put away. **J** follows the next stretch or stops following. **Shift+J** takes the return direction. Steering by hand takes over. The cover's **Controls** section also explains the wing, launch, diving and touch controls. On touch, hold **J** to go back.
- **Esc** hands the controls back and stops browser sound. The wash keeps moving, but leaving the camera pointed at a clue won't put it in your book. Click to resume and take a fresh look. **M** mutes; **F** toggles fullscreen on supported browsers. **G** switches indirect lighting for comparison, **T** holds the sun and **R** returns to the beach. If the pointer stays free, drag to look.
- Close a previous tab before opening another. If a viewer was abandoned, allow a few seconds for the visit to expire. If fresh video stops, the page releases the controls rather than continuing blind. Competing GPU work can cause long gaps. Wait for a live picture, choose **Resume** and start the next movement yourself. Never copy a ticket or manually restore a lease.
- **Stop:** Ctrl-C in the launching terminal, or create an empty `stop` file in the exact private run directory printed at startup. Wait for `Closed this playtest.` before rebuilding. This does not stop unrelated editors. A clean, unexpected game exit after admission may restart the game **once**. A crash, failed rendering admission or intentional stop should not.
- **Progress:** accepted observations, sent replies, reaching the return, completed changes to the garden, the measuring street record, the mended hem, Oren's answers and a fitted screen survive restarting. Reusing the same store and slot starts at the grove with earned pages available. A promised delivery is remembered; a load in somebody's hands is not. Position, hand poses, steering, the pressure cycle, open messages and temporary camera alignment do not persist. Use a new slot (1–24 letters, numbers or hyphens) for a fresh test. The browser's logbook is under the private store's `Saved/Lemuria`, separate from a normal editor run. An unrecognised file is preserved, not repaired or overwritten.

## Optional route notes · spoilers

**Before taking either photograph:** walk to the launch, board, take the wheel and use **N** for the little reef. Stop the motor, fit the cylinder at the rack and go over the rail. From the swimming stop, turn back towards the launch. The two striped grazers work the crown partway back. Stay a body length or two away and let the smaller blue fish come up to one of them. Look away and come back; it doesn't wait for the camera. Nothing here spends a photograph or requires the case.

1. After the shore photograph, close the book and follow the orange webbing inland. At each rope look toward the anchor, use **E**, climb with **W** or descend with **S**. Rest by releasing the controls. At the high station hold the shot until the moving foam separates from the gap. If the shutter won't take, wait for the gap and try again.
2. Turn toward the bag by the windsock, use **E** and wait for the wing. Release the keys, hold **W** to run, then let go once clear. **J** resumes assistance after steering. On the beach, find the two rails of the launch, face them and use **E**. Walk up the deck or use **J**. Inspect and repack case 26 before taking the wheel.
3. For the separate shallow reef, **N** at the wheel steers to the cleaning station. For the second bearing, take **both** photos and examine the case dial. **J** at the wheel takes the launch to the cut; at rest press **J** again. At the next stop use **E** to leave the helm, **N** to approach the rack, **E** to fit the kit, **J** to approach the ladder and **E** to enter the water.
4. **N** switches the lamp underwater. **Q** raises the wrist: long hand depth, short hand reserve. **C** dives, **Space** rises. Use **J** for one leg at a time. At each pale pull, face it, use **E** and wait for the mechanism. Check the dial between the doors. Continue through the turning passage and out of the sheltered pool. At the grate, stand still, face the clamp and listen. Give the room time to answer.
5. At the receiver, turn back to the side opening. You can walk around the high end of the beds without turning anything. **J** walks one section, stopping by each pale handle. To use one, stand still, face the grip and press **E**. Walk away to break off before the hand releases. The first handle feeds the channel or closes it again. With water running, the lower one drains the street. Let the bars clear. A second draw at the lower handle will salt the beds; it is **not** necessary to cross.
6. Beyond either arch, find the two paper rolls. Stop within arm's reach, lower the gauge, look at the printing and wait for it to settle. **E** knocks. Neri has to be back at the bench. If Senn shields his eyes, turn the lamp away. You can visit in either order.
7. Stand back at the white lip. Look slightly down so you can see both the tipping bowl and where the fourth fall lands. Stay still through the splash. On Senn's two-name form, look at the words in one dark box, wait for the pointer, then press **E**. Turning away before contact cancels. The gutter between them is not a choice. You can leave without signing. Watch the next fourth fall and follow a load to the far end.
8. **Optional:** at the white lip or beyond it, use **J** again to take the dry stair, or walk to the far end of the street and turn the corner yourself. You can stop, look down, turn across the steps or climb back up. At the foot, walk under the street towards the other end of the rope. Lower the wrist and look through the slot to see what the carrier actually sent. The two presses are on the floor above; you can't knock through the ceiling.
9. **The washhouse:** wait until Oren has finished listening at the post. Knock at the roll beside him with **E**. Walk along the wash to the sliding rack. Look low on the hem when it comes all the way out. Give the stitch a moment, then take the question back to Oren. Try seeing the stitch first on another visit with a fresh book.
10. **The spare:** when the brake takes singles, look for a spare clay screen on two pale posts partway along the upper street. Neri takes her share first. Stow the lamp with **N**, lower your wrist, stop square to the cradle and use **E**. Wait for both hands to close. Walk the load down the stairs by hand. At the matching slides beside the little wheel beyond the washing, look over the tray so you can see the button and use **E**. You can put it back upstairs instead. Pull away before contact to cancel. Following, using the lamp and going back in the water all require free hands.
11. **Glass Row:** from the laundry go through the narrow door and up the turn by hand. Watch the lamps from underneath, wait for Suri to put the fruit down, then stand in Tavi's lane and let him come to you. Walk round him while he waits.
12. Stop following before using **Shift+J** to go back. From below, the return goes up the stair first. At the surfaced rail use **E** to climb aboard. Go to the rack and stow the kit, take the wheel, then use **Shift+J** to return. Back on land, open the book with **N**, then **J** for the field set; fold it unanswered or choose **E** or **J**. The routes, times, air model and pressure machinery are fictional gameplay, not guidance for hiking, flying or diving.

## Integration and updates

The project owns the pawn, `Source/Morne/SurveyRelay.cpp`, the stereo mix and `.playrelay/extensions/fieldwork.json`. The adapter under `Plugins/PlayRelay` belongs to PlayRelay. The lock is in `extension` / `follow` mode. One game-owned session registers the fieldwork actions plus bounded look; **do not** add an automatic second controller. The manifest declares a contract; it grants no access. `Tools/relay/control.py` uses the installed player MCP over stdio. The human, spectator and adapter have separate roles. Keep all private runtime files, generated modules and logs out of version control.

Ordinary `prepare.py` is read-only. Starting Compose or opening the editor does not update the adapter. If that check reports a mismatch, keep any local changes; inspect `"$PY" -IB "$RELAY" sync "$PWD" --dry-run` first. Use `"$PY" -IB Tools/relay/prepare.py "$RELAY" --build` only in a trusted, idle development copy with the engine set up. This invokes the managed run/build check and verifies live registration. Review the project lock and stock sources together, rebuild the modules, then retest movement, takeover, video and audible sound. A failed automatic update can restore managed sources and the lock, not your game edits or old compiled modules.

Native field kit authoring is separate from the PlayRelay player. The kit uses `Tools/expedition/kit.py`, metre-space fixtures, a marked contact sheet made from the project's own captures, and a material atlas whose pages can be changed on the actual field book. Do not copy the work-in-progress reference textures into any other project. The saved assets in `Content` are authoritative in play. Changing a recipe or shader does not rebuild a saved package. Use a disposable art copy and a separate cold reopen as in [BUILDING.md](../BUILDING.md). Preserve the [source notices](../CREDITS.md). See the [build journal](BUILD-JOURNAL.md) and [story and roadmap](LEMURIA.md).
