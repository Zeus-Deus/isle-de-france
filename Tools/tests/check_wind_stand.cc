// Exercise the real support layout and the paths through the open arches.
#include "FilterRun.h"
#include "WindRig.h"
#include <cassert>
#include <cstdio>
#include <string>
#if !__has_include("WindStand.h")
int main(){assert(false && "Glass Row has no working register or carriage mounts");}
#else
#include "WindStand.h"
using namespace Lemuria;
using R=FWindRig;
using B=FWindStand;
using W=FWindShift;
using V=R::V;
static bool Same(V A,V C){return std::hypot(A.X-C.X,A.Y-C.Y,A.Z-C.Z)<1.e-9;}

static void Check(const R& P)
{
    const B Table(P);
    using I=B::EPart;
    int J=0;
    for(int K=0;K<B::Count;++K)
    {
        const auto& A=Table.Parts[K];
        assert(std::isfinite(A.XTurn+A.YTurn+A.Size+A.At.X+A.At.Y+A.At.Z) && A.Size>.35 && A.Size<=1.);
        assert(A.XTurn==0. || A.Kind==I::Sail);
        assert(A.YTurn==0. || A.Kind==I::Roller || A.Kind==I::Cuff);
        assert(A.Size==1. || A.Kind==I::Reed);
        if(K<B::Fixed)assert(A.Kind==I::Bed || A.Kind==I::Rack || A.Kind==I::Way || A.Kind==I::Flue);
        else assert(A.Kind!=I::Bed && A.Kind!=I::Rack && A.Kind!=I::Way && A.Kind!=I::Flue);
        if(A.Kind==I::Reed || A.Kind==I::Roller)++J;
    }
    assert(J==16);
    auto Pick=[&](I Kind,int Index=0)
    {
        for(const auto& Part:Table.Parts)if(Part.Kind==Kind && !Index--)return Part;
        assert(false && "incomplete mount");return Table.Parts[0];
    };
    assert(Same(Pick(I::Bed).At,{-W::Setback,0.,0.}) && Same(Pick(I::Rack).At,Pick(I::Bed).At));
    assert(Same(Pick(I::Way).At,{}) && Same(Pick(I::Flue).At,{}));
    for(auto Item:{I::Fruit,I::Tray,I::Fork})assert(Same(Pick(Item).At,P.Tray));
    assert(Same(Pick(I::Clutch).At,P.Head));
    assert(Same(Pick(I::Sail).At,P.Sail) && Pick(I::Sail).XTurn==P.Turn);
    assert(Same(Pick(I::Gate).At,{0.,0.,P.Intake*.052}));
    assert(Same(Pick(I::Cuff).At,{83.175,-14.73,2.795}) && Pick(I::Cuff).YTurn==P.Tell);
    for(int Side=0;Side<2;++Side)
    {
        const double Y=W::Lane+(Side?.217:-.217);
        for(int Axle=0;Axle<2;++Axle)
        {
            auto A=Pick(I::Roller,2*Side+Axle);
            assert(Same(A.At,{P.Tray.X+.255+(Axle?.112:-.112),Y,3.036}));
            assert(std::abs(A.YTurn*.036-(P.Tray.X-W::Home))<1.e-9);
        }
        for(int Tube=0;Tube<6;++Tube)
        {
            auto A=Pick(I::Reed,Side*6+Tube);
            assert(Same(A.At,{P.Tray.X+.255,Y,P.Tube(Tube)}) && A.Size==P.Size(Tube));
        }
    }
}

int main()
{
    static_assert(B::Fixed==4 && B::Count==27);
    for(bool Named:{false,true})
    {
        FFilterRun F;if(Named)assert(F.Ledger.Meter.Restore(7));
        int Read=0,Open=0;
        for(int I=0;I<120*380 && F.Rind.Basket.Delivered()<2;++I)
        {
            F.Tick(1./120.,EDryGardenState::Closed,true);const auto Rigid=R::Pose(F.Rind);
            Check(Rigid);++Read;Open+=Rigid.Intake==1.;
        }
        assert((Open==0)==Named && F.Rind.Basket.Delivered()==2);
        std::printf("%s: %d layouts, %d open\n",Named?"pair":"rota",Read,Open);
    }
    // Stand directly opposite the moving load, inside and outside the jamb.
    // Hearing follows a clear mouth, rather than a source inside the masonry.
    const V Full{82.48,-14.73,2.612},Here{82.48,-15.52,1.94};
    const auto Clear=B::SoundPath(Here,Full);
    assert(Same(Clear.Toward,Full) && std::abs(Clear.Metres-std::hypot(.79,.672))<.00001);
    const V West{74.915,-14.01,2.214},Street{74.915,-11.85,1.94};
    const auto Wall=B::SoundPath(Street,West);
    assert(Wall.Metres>4. && Wall.Toward.X>76.34 && Wall.Toward.Y< -12.90);
    const V Near{79.48,-11.85,1.94},Load{79.48,-14.73,2.612};
    const auto Direct=B::SoundPath(Near,Load);
    assert(std::abs(Direct.Metres-std::hypot(2.88,.672))<.00001 && Same(Direct.Toward,Load));
    for(int I=0;I<3000;++I)
    {
        const V Ear{69.+.008*I,-11.33,1.94};
        auto A=B::SoundPath(Ear,Full);auto C=B::SoundPath({Ear.X+.008,Ear.Y,Ear.Z},Full);
        assert(A.Metres>=std::hypot(Full.X-Ear.X,Full.Y-Ear.Y,Full.Z-Ear.Z)-.00001);
        assert(std::abs(A.Metres-C.Metres)<.24);
        assert(std::abs(A.Toward.X-C.Toward.X)<.14);
    }
    std::puts("Three doors, hearing and loaded mounts OK");
}
#endif
