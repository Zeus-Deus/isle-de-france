"""Hot cupboard, draw-out horse and ward linen. Closed survey coordinates."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
from assets import Assets, block
import linen_fold
import linen_iron
import linen_weave


def build(lib):
    # The shared kit library supplies M_SurveyMetal on the stock stage.
    linen_iron.build(lib)
    linen_weave.chart(lib)
    lib.material('M_WardLinen',block('Two loom widths / washed linen',
                 (HERE/'shaders/linen.hlsl').read_text(),'Albedo Nrm Rough Spec',
                 Chart='UV',Linen='T_WardLinen',Weft='T_WardWeft'))
    linen_fold.build(lib)


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: linen.py OUT')
    library = Assets(Path(sys.argv[1]))
    build(library)
    library.commit()
