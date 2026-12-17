# Le Morne / West Shore

**A walk at the foot of the mountain.** Stand just inside the trees. Look at a patch of sand lit through the branchlets and take three steps toward the sea. Let your eyes adjust, then turn inland. The important test is whether the cliff, pale ground and blue shadows still belong in the same picture.

## What the photographs changed

- **Beach, both directions.** Le Morne Beach photographs show a fairly clear, pale middle strip, damp flat sand at the water and an irregular accumulation of wrack. Footprints break up the dry side. The grove casts long, overlapping shadows.[11][12][18] That is why the debris here collects in little pockets against wood, in shallow swales and under trees instead of being sprinkled uniformly. Furniture, buildings and visitors are deliberately omitted.
- **The view inland.** Seen across the beach, the broad summit towers over the grove. Close palm fronds hide the lower slopes.[19]
  The upper rock is split into steep, dark grey and brown faces. A few green ledges interrupt it; the apron below has much more continuous cover.[13][14]
  Copernicus GLO-30 supplies the regional landform, not the detail of individual cliffs.[34][35]
  I used that contrast to shape the relief and place small crowns on the ledges. The projecting ribs, drainage, talus, trees, near beach and underwater relief are interpretations. This is not a survey or a navigational model.
- **The drop.** The nearshore aerial image shows a wide pale lagoon and a thin, broken outer line. Regional reef imagery distinguishes shallow sand and coral rubble.[15][80]
  The apparent waterfall is a perspective effect involving sand and silt at the edge of the shelf, recognizable from the air.[87][90]
  At eye level it should read as breaking surf and a change to deep blue, not a vertical curtain of water. The shelf, channels and submerged plume here are authored, not a live sediment simulation.
- **The grove.** The hanging, needle-like structures of *Casuarina equisetifolia* are thin, jointed branchlets. Its bark is scaly and dark.[50][91]
  Coconut fronds can be metres long and carry many pairs of leaflets.[54]
  The model separates drooping filao sprays from individually folded palm leaflets. Fallen sprays gather around their source trees.
  The two-lobed leaves of *Ipomoea pes-caprae*, locally called liane batatran, contrast with the finer litter.[74][77]
  On the model, exposed runners stay low to the sand while sheltered ones grow broader leaves.

- **A person in the scene.** The hand references informed the relative lengths, the thumb web, the raised side of each nail and the taper from forearm to wrist.[119][120]
  The FAA anthropometry tables provided a scale check, not a scan of a particular person.[118] The model has a folded linen cuff and a mirrored left arm. As weight passes to one foot, the other arm swings forward. Below the cuff a separate, small motion lets the wrist and fingers relax at different times on each side. The nail beds move with the fingers. The head and neck cast shadows but stay out of the camera.

## Why the light moves

The west-facing reference is a direction and a time of day, not a photograph used as a backdrop. A movable sun points in from slightly south of west. Its direction drives the visible disc, cloud projection and the incident ray for the water. Unreal measures a directional light in lux.[9] The model uses a reference of 48,000 lux and 4,020 K at 11.4° elevation. A relative air-mass curve informs the falloff at low angles.[64] The attenuation and colour are art-directed, not location weather measurements.

The cloud plate and its optical-depth estimate are linked: a surface and a line of sight can meet the same moving cloud. The skylight refreshes in the renderer. The rock has a cooler, wetter material down in the joints. Its ledges still need light to turn gold. At beach distance the individual rock triangles are only a few pixels wide. Averaging their normals along the connected face reduced sharp changes of light without moving the skyline or the trees. The crowns at the base stand for clumps of leaves, not individual branches.

At eye height, open ocean occupies a sliver of the view. The distant surf rises on the water mesh itself. Each advancing crest has a steeper face and a fading trail of aerated water. Returning streams leave breaks in the white line. Inshore, the water scatters less light where the sand has settled; moving feet and the foamy front disturb it. These are local approximations, not a forecast of the waves, sediment transport or tide at Le Morne.

Lumen handles diffuse interreflection and indirect specular reflection. Evaluating materials where rays hit can improve lighting, while higher final gather quality costs GPU time.[8] Normal walking uses reflection hit lighting. **L** switches the camera to hit lighting for GI as well. The optional `-MorneStudy` launch increases final gather to 6, scene lighting and reflection quality to 2, and the maximum reflection bounce count to 2. These are quality settings, not measured bounce counts. **G** is the more obvious comparison: disable and restore dynamic GI while standing in shade. The sky, direct light, reflections, exposure and material effects remain; this is not an isolated indirect-light buffer.

## What is precomputed, and what is not

| Prepared before the walk | Evaluated as you move |
| --- | --- |
| Elevation, faulted rock, visible and collision surfaces, locally triangulated older footprints | Contact traces, foot placement, loading of loose sand and new impressions |
| Plant geometry, branch weights, ground litter, shell and grain detail, pressure slopes beside rocks | Wind, sun visibility, moving shadows, indirect light and surface response |
| A 24-second shallow-flow field with a 6.25 cm cell spacing, and two staggered histories for drifting foam | Interpolated velocity, incoming and retreating water, surface deformation, turbidity, film breakup, delayed wetting of rocks and drying of sand |
| A 3 m ripple field with 256 time samples over eight seconds. For the crossing waves, refracted sunlight is projected onto planes 13, 30, 56 and 90 cm below the surface. | The material samples the two wave directions at different rates, follows the sun ray to its entry point, blends the light at the local bed depth and refracts the view separately. Glints move with your eye and the surface. |
| Body meshes, cloth weave and source sound recordings | Walking, crouching, wet cuffs, small camera movement and a location- and step-dependent stereo mix |

Pore water reduces refractive-index contrast in granular surfaces.[85] The retreating sheet and the damp sand beneath it therefore have separate roughness and colour histories. Shallow-water studies show curved ripple crests and centimetre-scale bedforms.[79][82] The near bed has real relief; the water is a separate, displaced surface. The volume uses Unreal's Single Layer Water model, with different absorption and scattering over the reef and offshore.[7][84]

The shallow-flow solver uses a hydrostatic reconstruction of bed steps; the moving foam is carried by flow rather than attached to the camera.[40][94] A small live 128 × 128 perturbation grid with 2 cm cells advances at 120 Hz when disturbed. Old ripples stay in the water when the foot moves. The background flow does not re-simulate the entire ocean. Focused sunlight on the bed uses a refracted irradiance field and a local ray-bundle approximation, **not** a claim that Lumen traces the optical caustic itself. Foam brightness is also partly modelled in the material. The screen-space part of refraction fades where a sample would leave the viewport.

## How to read the evidence

The saved UE 5.9 content was authored through Epic's experimental Unreal MCP server and its editor-side Python tools.[1] The server is not required for play. A frame tagged as gameplay comes from the game viewport. The review recorder warms several directions before collecting frames. A fixed-step clip reproduces the pace of the walk, not how many frames the GPU rendered per wall-clock second. The separate timing path does not read back images.

The linear path captures pre-tonemap game-view RGB in half floats before depth of field. The OpenEXR export removes Unreal's recorded pre-exposure and stores 32-bit linear Rec.709/D65 values. The ordinary video shows the game’s SDR rendering. The PQ export instead maps the original linear buffer to a 1,000-nit target, encodes BT.2020/ST 2084, and is distinct from Unreal's own HDR output transform.[10] This proves neither a specific panel's brightness nor HDR scanout. **H** only requests display HDR when Unreal reports support.

Source photographs are references, not included scenery textures. See `CREDITS.md` and the accompanying notices for the elevation data, scans, skies, audio and redistribution terms.

## Sources

[1] <https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor?lang=en-US> — Epic Games — Unreal MCP in Unreal Editor

[7] <https://dev.epicgames.com/documentation/unreal-engine/single-layer-water-shading-model-in-unreal-engine?lang=en-US> — Epic Games — Single Layer Water shading model

[8] <https://dev.epicgames.com/documentation/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine?lang=en-US> — Epic Games — Lumen global illumination and reflections

[9] <https://dev.epicgames.com/documentation/unreal-engine/using-physical-lighting-units-in-unreal-engine?lang=en-US> — Epic Games — Physical lighting units

[10] <https://dev.epicgames.com/documentation/unreal-engine/high-dynamic-range-display-output-in-unreal-engine> — Epic Games — High Dynamic Range display output

[11] <https://commons.wikimedia.org/wiki/File:Le_Morne_Beach_in_Mauritius_(53698123559).jpg> — Wikimedia Commons — Le Morne Beach in Mauritius (53698123559)

[12] <https://commons.wikimedia.org/wiki/File:Le_Morne_Beach_in_Mauritius,_a_view_from_the_southwest_(53698123904).jpg> — Wikimedia Commons — Le Morne Beach in Mauritius, a view from the southwest (53698123904)

[13] <https://commons.wikimedia.org/wiki/File:Le_Morne_Mauritius_tunliweb_02.jpg> — Wikimedia Commons — Le Morne Mauritius tunliweb 02

[14] <https://commons.wikimedia.org/wiki/File:Le_Morne,_Mauritius.JPG> — Wikimedia Commons — Le Morne, Mauritius

[15] <https://commons.wikimedia.org/wiki/File:Aerial_view_of_the_turquoise_waters_of_the_Indian_Ocean_at_Le_Morne_Beach,_Mauritius_(53697980443).jpg> — Wikimedia Commons — Aerial view of the turquoise waters of the Indian Ocean at Le Morne Beach, Mauritius (53697980443)

[18] <https://commons.wikimedia.org/wiki/File:Le_Morne_Beach_on_the_southwest_coast_of_Mauritius_(53697988958).jpg> — Wikimedia Commons — Le Morne Beach on the southwest coast of Mauritius (53697988958)

[19] <https://commons.wikimedia.org/wiki/File:Le_Morne_Beach_with_Le_Morne_Brabant_Mountain_in_the_background,_Mauritius_(53698223315).jpg> — Wikimedia Commons — Le Morne Beach with Le Morne Brabant Mountain in the background, Mauritius (53698223315)

[34] <https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S21_00_E057_00_DEM/Copernicus_DSM_COG_10_S21_00_E057_00_DEM.tif> — Copernicus GLO-30 — S21 E057 elevation tile

[35] <https://registry.opendata.aws/copernicus-dem> — AWS Registry of Open Data — Copernicus DEM

[40] <https://math.univ-paris13.fr/~audusse/articles/hydro.pdf> — Audusse et al. — Hydrostatic reconstruction for shallow water flows

[50] <https://www.iucngisd.org/gisd/speciesname/Casuarina%2Bequisetifolia> — GISD — Casuarina equisetifolia, morphology and coastal habitat

[54] <https://nparks.gov.sg/florafaunaweb/flora/5/6/5618> — NParks | Cocos nucifera L

[64] <https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.atmosphere.get_relative_airmass.html> — pvlib — Kasten–Young relative air mass

[74] <https://coralgardenconservation.org/green-solutions-to-combat-coastal-erosion-the-liane-batatran-project> — Green Solutions to Combat Coastal Erosion – The Liane Batatran Project - Coral Garden Conservation Mauritius

[77] <https://edis.ifas.ufl.edu/publication/fp283> — Ipomoea pes-caprae Beach Morning Glory

[79] <https://nora.nerc.ac.uk/id/eprint/531037/1/Guerreroetal_REsubmitted_CSR_2021.pdf> — Guerrero et al. — Small-scale bedforms and associated sediment transport

[80] <https://aslenv.com/assets/files/Towards-aManagementPlanforaTropicalReef.pdf> — Borstad et al. — Towards a Management Plan for a Tropical Reef-Lagoon System Using Airborne Multispectral Imaging and GIS

[82] <https://pubs.usgs.gov/of/2007/1232> — USGS — Seabed Ripple Morphology and Surficial Sediment Size

[84] <https://api.crossref.org/works/10.3390/rs11151757> — Russell, Dierssen & Hochberg — Water Column Optical Properties of Pacific Coral Reefs (publisher abstract via Crossref)

[85] <https://doi.org/10.1364/ao.45.008753> — Bidirectional reflectance study on dry, wet, and submerged particulate layers: effects of pore liquid refractive index and translucent particle concentrations

[87] <https://mauritiusnow.com/blog/things-to-do/underwater-waterfall-in-mauritius> — Mauritius Now — Underwater waterfall in Mauritius

[90] <https://mauritiusnow.com/blog/things-to-do/seaplane> — Mauritius Now — seaplane journeys

[91] <https://plantnet.rbgsyd.nsw.gov.au/cgi-bin/NSWfl.pl?lvl=sp&name=Casuarina~equisetifolia&page=nswfl> — NSW Flora Online — Casuarina equisetifolia L.

[94] <https://diglib.eg.org/bitstream/handle/10.2312/SCA.SCA10.197-206/197-206.pdf?sequence=1> — Chentanez & Müller — Real-time Simulation of Large Bodies of Water with Small Scale Details
[118] https://hf.tc.faa.gov/hfds/download-hfds/hfds_pdfs/App_B_Tech_Ops_Anthropometrics.pdf — FAA — Technical Operations anthropometry, Appendix B, Table 2
[119] https://commons.wikimedia.org/wiki/File:Human-Hands-Front-Back.jpg — Evan-Amos — Front and back of a right hand, 2012
[120] https://commons.wikimedia.org/wiki/File:Hand,_fingers_-_back.jpg — Tomas Gunnarsson — Back of the hand and fingers, Wikimedia Sverige
