# Le Morne and regional terrain — credits and usage

## Required notices for redistribution or public presentation

produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

This interpretation is not endorsed by the data providers, Licensor or Copernicus organisations. Anyone granted redistribution or public communication rights must retain the above notices, comply with Article 6 and bind subsequent recipients to the same obligations. See `WorldDEM-30-Licence.txt`, extracted from the GLO-30-F licence on pp. 22–24 of ESA's licence document.[5][6]

## Production sources

- Elevation: Copernicus Digital Elevation Model GLO-30 Public (S21 E057), Airbus Defence and Space GmbH / DLR, distributed under COPERNICUS by the EU and ESA; hosted by AWS.[1][2] Modified: local projection, resampling, height, coast and scarp sculpting, secondary relief and plant geometry. This is scenery, not a survey.
- Rock Face (Poly Haven) by Greg Zaal (photography) and Dario Barresi (processing), CC0.[12][9]
  Adapted from the 2K diffuse and DirectX normal maps, desaturated, rescaled and combined with original procedural weathering and foliage.[7][8]
- No site photographs in any mesh or texture. Visual checks only: Beach Verdict's Le Morne Beach aerial,[4] Bilaal Sadeer's Le Morne photograph,[10] and le-morne.com sunset reference.[11] No redistribution of those reference images is implied.

## Build

Use Python 3.12 with NumPy, SciPy, requests, Pillow, OpenCV and rasterio. `python Tools/massif/generate.py --out /absolute/path/to/massif/out` writes four NPZ meshes and two PNG maps. SHA-256 verified inputs are fetched into the parent of the output directory, or set `--cache` to a separate persistent folder. To test, run `python Tools/massif/test_massif.py /absolute/path/to/massif` (the cache, not its `out` directory).

All meshes use one material: vertex RGB times the sRGB diffuse sample, vertex A for roughness, tangent-space DirectX normal. Both textures use UV0 with wrapping. Retain full precision UVs. Instance at world origin without additional transform; coordinates are in metres before import. The normal and colour files are details for a physically shaded mesh, not camera imagery.

## Sources

[1] https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S21_00_E057_00_DEM/Copernicus_DSM_COG_10_S21_00_E057_00_DEM.tif
[2] https://registry.opendata.aws/copernicus-dem
[4] https://beachverdict.com/images/beaches/le-morne-beach.jpg
[5] https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM
[6] https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf
[7] https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/rock_face/rock_face_diff_2k.jpg
[8] https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/rock_face/rock_face_nor_dx_2k.jpg
[9] https://polyhaven.com/license
[10] https://www.bilaalsadeer.com/images/region/South/LeMorne/bilaal-sadeer-le-morne-aerial-02-mauritius.webp
[11] https://le-morne.com/images/rooms/custom/best-sunset-spots-le-morne-1784285879874.webp
[12] https://polyhaven.com/a/rock_face
