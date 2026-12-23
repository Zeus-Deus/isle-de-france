"""Can a visitor watch the direct load reach the window, without a blind sprint?
Use the actual drive, guide and centre-of-prop sight contract. Separately check
occlusion and motion in the lit game. This does not substitute for the return.
"""
from pathlib import Path
import os,subprocess,re,tempfile

root=Path(__file__).resolve().parents[2]
skiff=root/'Source/Morne'
walk=(root/'Tools/tests/check_glass_mcp.py').read_text().split('    async def drawer(',1)[1].split('    async def coast(',1)[0]
path=walk.split('        else:',1)[1]
station=re.findall(r'\(([0-9.]+),(-[0-9.]+)\)',path.split('await self.look(',1)[0])[-1]
initial,final=re.findall(r'self.look\(([-.0-9]+),([-.0-9]+)\)',path)
source=(skiff/'WindWorks.cpp').read_text()
assert 'Seen(Sail,FVector::ZeroVector,314.)' in source and 'Seen(Drawer,FVector::ZeroVector,485.)' in source
code=r'''
#include "WindRig.h"
#include "SightFrame.h"
#include "GlassRow.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
using namespace Lemuria;
int main(int argc,char** argv)
{
    assert(argc==7);
    const auto get=[&](int i){return std::atof(argv[i]);};
    const double rad=std::acos(-1.)/180.;
    const FSightFrame Frame{1./std::tan(44.*rad),16./9./std::tan(44.*rad),10.};
    int checks=0;
    for(int Rate:{15,24,37,60,101})for(double X:{get(1)-.05,get(1)+.05})
    for(double Y:{get(2)-.05,get(2)+.05})for(double aim:{-.4,.4})
    {
        assert(FGlassRow::Free(X,Y,1.94));
        FRindAir Air;
        auto visible=[&](FWindRig::V P,int at,double limit){
            double yaw=(get(at)+aim)*rad,pitch=(get(at+1)+aim)*rad;
            const double dx=P.X-X-.1*std::cos(yaw),dy=P.Y-Y-.1*std::sin(yaw),dz=P.Z-1.94;
            const double u=dx*std::cos(yaw)+dy*std::sin(yaw),v=-dx*std::sin(yaw)+dy*std::cos(yaw);
            return std::hypot(dx,dy,dz)<limit && Frame.Contains(100.*(u*std::cos(pitch)+dz*std::sin(pitch)),
                100.*v,100.*(dz*std::cos(pitch)-u*std::sin(pitch)));
        };
        auto dock=FWindRig::Pose(Air);
        assert(visible(dock.Sail,3,3.14) && visible(dock.Tray,3,4.85));
        Air.Basket.Air(true);Air.Basket.Advance(26.,18.);Air.Basket.Air(false);
        assert(!Air.Basket.Around());double seen=0.;const double dt=1./Rate;
        for(int i=0;i<Rate*12;++i){
            auto load=FWindRig::Pose(Air).Tray;
            if(load.X>=FWindShift::Throat && Air.Basket.Stop()!=FWindShift::EStop::Lower && load.Z>2.55)
                assert(visible(load,5,4.85) && "the walk loses the table while the drawer arrives");
            if(Air.Basket.Stop()==FWindShift::EStop::Table)seen+=dt;
            Air.Basket.Advance(dt,0.);
        }
        assert(seen>4.);++checks;
    }
    std::printf("%d direct journeys, both sail and drawer, then the whole table dwell at one stop\n",checks);
}
'''
with tempfile.TemporaryDirectory()as d:
    exe=Path(d)/'sight'
    subprocess.run([os.environ.get('CXX','clang++'),'-std=c++17','-Wall','-Wextra','-Wshadow','-Werror','-O2',
                    '-I',skiff,'-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe,*station,*initial,*final],check=True)
assert 'await self.through' not in path.split("'clear of the rails'",1)[-1], 'a turn and a walk between lift and delivery can outlast the stop'
