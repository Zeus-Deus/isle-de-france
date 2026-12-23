"""Compile the actual optional bay branch, including UE's block-shaped log macro."""
from pathlib import Path
import os
import subprocess
import tempfile

src = Path(__file__).resolve().parents[2] / 'Source/Morne/Intake.cpp'
mount = src.read_text().split('        MountPortage();', 1)[1].split('    }\n    Works=Set;', 1)[0]
body = r'''
#include <cassert>
#include <initializer_list>
#define UE_LOG(...) { ++warnings; }
int main(){
    for (bool row : {false,true}) for (bool fan : {false,true})
    for (bool baker : {false,true}) for (bool proof : {false,true})
    for (bool stall : {false,true}) for (bool porter : {false,true}) {
        int warnings=0;
        enum { W=0 };
        struct {struct {bool Glass=false;} Branch;} Shelf;
        struct Kit {
            struct {bool open; bool OpenRow(int,int) const {return open;}} Freight;
            struct {bool ok; int calls; bool Mount(int,int){++calls;return ok;}} Drying;
            struct {
                bool ok; int calls; bool stall; int stalls; bool porter; int porters;
                bool MountBaker(int){++calls;return ok;}
                bool MountStall(int){++stalls;return stall;}
                bool MountPorter(int,int){++porters;return porter;}
            } Workers;
            struct {bool ok; int calls; bool Mount(int,int){++calls;return ok;}} Copies;
        } kit{{row},{fan,0},{baker,0,stall,0,porter,0},{proof,0}};
        auto* Set=&kit;
        const int Piece=0;
        const auto Placed=[](){return 0;};
''' + mount + r'''
        assert(Shelf.Branch.Glass==row);
        assert(kit.Drying.calls==int(row));
        assert(kit.Workers.calls==int(row));
        assert(kit.Copies.calls==int(row && baker));
        // Neither of the market's own people waits on the oven's.
        assert(kit.Workers.stalls==int(row) && kit.Workers.porters==int(row));
        assert(warnings==int(!row || !fan)+int(row && !baker)+int(row && baker && !proof)
            +int(row && !stall)+int(row && !porter));
    }
}
'''
with tempfile.TemporaryDirectory() as working:
    exe = Path(working) / 'mount'
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-Wall', '-Wextra', '-Werror',
                    '-x', 'c++', '-', '-o', exe], input=body, text=True, check=True)
    subprocess.run([exe], check=True)
print('No movement behind a closed passage. Missing gear or staff leaves the open street usable.')
