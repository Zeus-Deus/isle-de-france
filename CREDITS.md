# Le Morne • sources and notices

This quiet shoreline is an artistic interpretation, not a survey. The landscape, body and materials are editable Unreal assets. Location photographs guided proportions, colour and composition. The beach was not copied from a panorama, and the borrowed scans and audio are natural analogues, not recordings made on this site.

## Terrain

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

This interpretation is not endorsed by those organisations. Retain the notices and the conditions of Article 6 for redistribution or public presentation. See the accompanying `WorldDEM-30-Licence.txt` and massif credits. The source project keeps these in `Tools/massif/`, the Linux build in `Notices/`. [GLO-30 public distribution](https://registry.opendata.aws/copernicus-dem/). The local terrain was reprojected, resampled, sculpted and vegetated. Lagoon bathymetry is authored, not measured.

## Materials and scans

[Poly Haven assets](https://polyhaven.com/license) are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Texture roles include colour, DirectX normal, roughness and height, as appropriate; derived maps are rebalanced, cropped, tiled or combined. Rock and understory scans were separated into reusable parts.

- Rob Tuytel: [Bark Brown 02](https://polyhaven.com/a/bark_brown_02), [Coast Sand 03](https://polyhaven.com/a/coast_sand_03), [Coral Gravel](https://polyhaven.com/a/coral_gravel).
- Rob Tuytel with Rico Cilliers: [Coast Rocks 01](https://polyhaven.com/a/coast_rocks_01), [Coast Rocks 03](https://polyhaven.com/a/coast_rocks_03), [Coast Land Rocks 02](https://polyhaven.com/a/coast_land_rocks_02), [Fern 02](https://polyhaven.com/a/fern_02).
- Dimitrios Savva: [Damp Beach Sand 02](https://polyhaven.com/a/damp_beach_sand_02); with Rico Cilliers: [Palm Tree Bark](https://polyhaven.com/a/palm_tree_bark).
- Rico Cilliers: [Shrub 01](https://polyhaven.com/a/shrub_01), [Shrub 04](https://polyhaven.com/a/shrub_04). Amal Kumar: [Periwinkle Plant](https://polyhaven.com/a/periwinkle_plant).
- Greg Zaal and Jarod Guest: [Kloppenheim 06 Pure Sky](https://polyhaven.com/a/kloppenheim_06_puresky) and [Qwantani Late Afternoon Pure Sky](https://polyhaven.com/a/qwantani_late_afternoon_puresky). The source discs are suppressed; a movable light and a matched shader disc supply the sun.
- Greg Zaal and Dario Barresi: [Rock Face](https://polyhaven.com/a/rock_face).
- Lennart Demes, ambientCG: [Ground 092 A](https://ambientcg.com/view?id=Ground092A), [CC0](https://docs.ambientcg.com/license/). Ground 092 B was also evaluated during development.

## Location sound design

Joseph SARDIN, BigSoundBank, CC0: [Small waves and beach #1](https://bigsoundbank.com/small-waves-and-beach-1-s1446.html), [Wind in the Trees](https://bigsoundbank.com/forest-wind-in-the-trees-s0904.html), [Shoes in the Water](https://bigsoundbank.com/shoes-in-the-water-s0690.html), [Feet on pebbles](https://bigsoundbank.com/feet-on-pebbles-s0839.html). Cut, filtered, looped and re-mixed according to the player's location, heading and footfalls. No music track.

The filao, wrack, stride and massif source notes contain more credits and reproduction details. The compiled game does not require the Python authoring toolchain.

## LEMURIA

The expedition adds synthesized woodland, wing, launch, diving and tide-court sounds. The generators live in `Tools/expedition/` (`upland.py`, `marine.py`, `tidevoice.py`, `reply.py`). The field book uses in-game photographs and lettering rendered with Kalam, Courier Prime and Caveat from [Google Fonts](https://github.com/google/fonts/tree/main/ofl). Font files are not included. See [field research](docs/FIELD-RESEARCH.md) for sources and the distinction between geography and fiction.

The optional browser playtest uses the stock Unreal adapter from [PlayRelay 0.5.0](https://github.com/Zeus-Deus/playrelay/tree/v0.5.0). The broker and a separate Unreal installation are required for streaming.

Senn, Neri, Oren, Iri, Suri and Tavi are fictional adults. The fitting recipe uses graphical data from the MakeHuman team's MPFB project: the base mesh, vertex groups, shapes, game rig and weights. See [the pinned asset grant, section C](https://raw.githubusercontent.com/makehumancommunity/mpfb2/232321450cb8f1090efb30dd70465c6749dc94d6/LICENSE.md) and its [CC0 1.0 terms](https://raw.githubusercontent.com/makehumancommunity/mpfb2/232321450cb8f1090efb30dd70465c6749dc94d6/LICENSE.ASSETS.md). `Tools/expedition/worker_sources.json` records the individual inputs. The project adapts the proportions, skin, hands and joints, fits the working clothes and authors the paint and motion. It does not ship the MPFB add-on, photographs of models or third-party clothing packs. The measuring street, washhouse, allocation rules, letters, printed rolls and sounds are fiction.

## Engine

Le Morne uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved. Engine code and binaries are subject to Epic's licence, not the terms of any individual art asset above. The public project requires a separate Unreal Engine installation. This repository does not distribute the engine or a packaged game.
