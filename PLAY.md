# Le Morne • West Shore

A quiet pocket of the Mauritian coast, late in the afternoon. Start `./Morne.sh` from the extracted Linux build. From the project folder run `./play.sh` instead. If you have an older package, run `./build.sh` and then `MORNE_EDITOR_GAME=1 ./play.sh` to use the current controls. Use a current Vulkan SM6-capable Linux graphics driver. This is a desktop build intended for a hardware ray tracing GPU. It runs locally, without an account or editor connection. The first launch can take longer while the driver builds its pipeline cache.

## Walk

- **W A S D** move. **Mouse** or **arrow keys** look around. **Shift** quickens your pace. Hold **C** or **left Ctrl** to crouch. Controller sticks also drive movement and view.
- **O** opens Settings. Adjust **Volume** (0–100%) and **Look sensitivity** (0.25×–3.00× for the mouse and right stick). **M** mutes or restores your previous level. **Reset defaults** restores 100% and 1.00×. Choose **Done**, **O** or **Esc** to close. The native player remembers these settings separately from the browser and field book.
- **R** returns to the start. **B** toggles body-camera movement. **Esc** quits the game when Settings is closed.
- **P** starts a 42-second guided walk from the tree line. Press it again, move, or look around to take over immediately without jumping back. You can also launch with `-MorneTour`. Normal play starts under your own control.
- There is no HUD. Try looking at your boots, then walk to the fine line of foam. Turn back from the shallows to see the western face of the mountain. The detailed walk is one short stretch, not the whole peninsula. The offshore channel is an underwater feature, not a waterfall above the sea.

## Light

For the highest-detail walk at a specific resolution, try:

```sh
./Morne.sh -windowed -ResX=1920 -ResY=1080 -MorneStudy '-ExecCmds=r.ScreenPercentage 100'
```

In the project directory use `MORNE_WIDTH=1920 MORNE_HEIGHT=1080 ./play.sh -MorneStudy '-ExecCmds=r.ScreenPercentage 100'` instead. Keep the quotes around the last argument. **P** takes the same route at any setting. For a smoother walk, drop `-MorneStudy` and the last argument. The lighting preset and internal resolution are independent. At automatic resolution Unreal can render fewer pixels than the window and reconstruct the rest. The two sizes are recorded in `Light.json`.

- **G** switches dynamic global illumination off and back on. Watch the shaded sides of trees, rocks and clothing. Reflections, sky and exposure remain live, so this is not a pure indirect-light buffer.
- **L** switches between the regular walk (hit lighting on reflections) and more expensive hit lighting on both diffuse GI and reflections. To start at the highest study setting run `./Morne.sh -MorneStudy` or `./play.sh -MorneStudy` from the project. This also raises final-gather quality and allows a second reflection bounce. **L** leaves study mode and returns to the walking setting.
- **T** holds or releases the sun. **[** lowers it and **]** raises it. Near the end of the range the lower face goes into shade. Stay in the same position for a comparison. The sun stops above the horizon; there is no night cycle.
- **K** saves one light study. In the Linux build, look under `Morne/Saved/LightStudies/`; in an editor game, `Saved/LightStudies/`. Each complete folder has `Scene.exr` (32-bit linear RGB before the lens effects, with pre-exposure removed) and `Light.json` (the eye, sun and actual lighting settings). On an SDR viewport it also contains `View.png` from the same draw. The EXR is deliberately bright: start near −13 stops in a linear viewer. Saving it can briefly pause the game. It is not a PQ image or a measurement of your screen.
- **H** requests HDR display output if Unreal reports a compatible display path. It does nothing on an SDR-only desktop. The renderer works in linear high dynamic range either way. For fixed conditions add `-StillSun -SunHeight=8`. For a window use `-windowed -ResX=1920 -ResY=1080`.

The packaged game and the project use the same `WestShore` map. [Field notes](FIELD-NOTES.md) links the location photographs to the choices made in the game and explains how the water and lighting work. See [credits](CREDITS.md) and the notices for licensing.

On Linux the launcher can use a bundled Vulkan helper to keep small temporary uploads out of a busy graphics-card aperture. This is local to the game. The helper shipped here uses glibc 2.38 symbols. On older distributions, or if your driver or graphics tools object to the extra layer, run `MORNE_UPLOADS=stock ./Morne.sh` to disable it. Close other GPU-heavy applications if you run out of video memory.
