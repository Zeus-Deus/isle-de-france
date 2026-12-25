![Late sunlight through the filao trees, reflected across the lagoon at Le Morne](docs/last-light.png)

# Le Morne · West Shore

A first-person walk along the southwest coast of Mauritius in **Unreal Engine 5.9**. Step out of the shade, wade into the lagoon, then turn back to see the last light on the basalt cliffs.

**[LEMURIA · play the expedition](docs/PLAYTEST.md)** starts in the same grove. Follow Ada’s photographs up the mountain, fly back to the coast and take the launch out to the reef. The expedition is a work in progress. For local browser play, the PlayRelay station streams the actual Unreal camera and stereo mix. The [build journal](docs/BUILD-JOURNAL.md) covers tested routes and remaining frame-rate issues.

## How it works

The terrain, trees and paths of receding waves are prepared ahead of time. As you walk, the water shader bends light over the seabed, waves leave a sheen on the sand, and your steps leave footprints or stir the shallows.

**Lumen** calculates bounced light and reflections in real time. Stand under a tree, press **T** to hold the sun, then **G** to toggle global illumination. Watch the shaded side of the trunk. **K** saves the HDR view as a scene-linear EXR before tone mapping.

## Run on Linux

Install [Git LFS](https://git-lfs.com/) and Unreal Engine 5.9. Use a Vulkan SM6 driver and a GPU with hardware ray tracing. From the cloned repository:

```sh
git lfs pull
export UE_ROOT=/path/to/UnrealEngine-5.9.0
./build.sh
./play.sh
```

**WASD** to walk · **Mouse** to look · **Shift** to run · **C** to crouch · **P** for a guided walk · **Esc** for settings and quit

The editable map is included. Run `./editor.sh` to open it. No art generation or MCP server is needed to play.

For the expedition without the browser, run `MORNE_EDITOR_GAME=1 ./play.sh -Lemuria` after building. Starting without `-Lemuria` keeps the original walk.

[Controls](PLAY.md) · [Build guide](BUILDING.md) · [Field notes](FIELD-NOTES.md) · [Credits and terrain licence](CREDITS.md)
