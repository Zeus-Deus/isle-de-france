# Filao • Casuarina equisetifolia

The bark source is **Bark Brown 02** by **Rob Tuytel**, Poly Haven, [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Asset page](https://polyhaven.com/a/bark_brown_02) · [Poly Haven license](https://polyhaven.com/license) · [metadata and file list](https://api.polyhaven.com/files/bark_brown_02).

Included original, seamless 2K JPEG inputs:

- https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/bark_brown_02/bark_brown_02_diff_2k.jpg — diffuse; generator desaturates, grades and samples relief.
- https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/bark_brown_02/bark_brown_02_nor_dx_2k.jpg — tangent DirectX normal; converted to PNG without channel inversion.

All mesh designs, atlas paintings and generation code are original to this project. The bark scan is a surface analogue, not a botanical identification. No plant reference photos are embedded or sampled. Visual study only: [Monaco Nature Encyclopedia, Casuarina equisetifolia](https://www.monaconatureencyclopedia.com/casuarina-equisetifolia/?lang=en) and [Useful Tropical Plants, Casuarina equisetifolia](https://tropical.theferns.info/viewtropical.php?id=Casuarina+equisetifolia).

## Rebuild

Python 3.12 with NumPy, SciPy, Pillow and OpenCV (headless works), no network fetch. From this directory:

```sh
python -B test_filao.py -v
python -B generate.py --native --out /absolute/path/to/output
```

Each `SM_Filao` identifier (`A`, `B`, `C`, `D`, `Far`) has matching `Bark` and `Leaf` meshes. Pair at the same transform. Units metres, Z up, Y negative seaward. `--only A` etc. rebuild one pair. `--only bark` and `--only sprays` build textures. `--only wood` is a development scaffold, not the finished mesh: use a separate output directory.

Vertex RGBA: tonal variation, local ambient occlusion, warm/dry variation, wind weight. Sample bark in wrap mode, sprays as a two-sided masked material with straight alpha. Preserve normals and UV precision. The compact generator is tested independently. `--native` halves the sampling pitch on near root fans, forks and lower trunks for Nanite; the far silhouette keeps its original budget.
