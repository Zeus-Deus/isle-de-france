#include "Ledger.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#if __has_include("RunSight.h")
#include "RunSight.h"
#endif

// Aim through the physical print at both distances. The central crease,
// frame, text and the neighbouring ticket must not choose an answer.
int main()
{
#if !__has_include("RunSight.h")
    assert(false && "the decision has no eye ray to either piece of ink");
#else
    using namespace Lemuria;
    using Face=FLedger::EPlate;
    using R=FRunSight;
    int Read=0;
    for(double X:{104.26,104.7,105.14})for(double Side:{-.26,0.,.26})for(int I=0;I<2;++I)
    {
        double Y=I?-1.43:-4.;
        R::FPoint Eye{X,Y+Side,1.94};
        auto Pick=[&](double U,double V,bool Offered){
            // Deliberately use the buckled surface of the asset recipe,
            // not the tangent plane evaluated by the interaction.
            const double A=22.*std::acos(-1.)/180.,C=std::cos(A),S=std::sin(A);
            const double B=-.0152-.0011*std::sin(V*std::acos(-1.)),Z=.163-.326*V;
            R::FPoint Ray{105.64+C*B+S*Z-X,(U-.5)*.502-Side,1.485-S*B+C*Z-Eye.Z};
            return R::Read(Eye,Ray,Offered);
        };
        assert(Pick(.5,.4,false)==(I?Face::Filter:Face::Gauge));
        assert(Pick(.15,.16,false)==(I?Face::Filter:Face::Gauge));
        assert(Pick(.5,-.05,false)==Face::None && Pick(-.1,.5,false)==Face::None);
        for(double U:{.12,.25,.41,.58,.75,.9})
        {
            assert(Pick(U,.85,true)==(I?Face::Filter:(U<.5?Face::Public:Face::Seal)));
            assert(Pick(U,.85,false)==(I?Face::Filter:Face::Gauge));++Read;
        }
        if(!I)for(auto U:{.49,.5,.507})assert(Pick(U,.85,true)==Face::None);
        if(!I)assert(Pick(.25,.68,true)==Face::None && Pick(.75,.963,true)==Face::None);
        assert(R::Read(Eye,{-1.,0.,0.},true)==Face::None);
        assert(R::Read(Eye,{0.,0.,0.},false)==Face::None);
        assert(R::Read(Eye,{std::numeric_limits<double>::quiet_NaN(),0.,0.},true)==Face::None);
    }
    assert(R::Read({103.7,-4.,1.94},{1.93,0.,-.45},false)==Face::None);
    assert(R::Read({106.5,-4.,1.8},{-.9,0.,-.3},true)==Face::None);
    assert(!R::AtWeighing({101.39,-6.32,1.94}) && !R::AtWeighing({105.17,-5.75,1.94}));
    assert(R::AtWeighing({104.10,-5.60,1.94}));
    assert(R::AtWeighing({104.75,-5.60,1.94}));
    std::printf("%d off-centre ink targets, dead strip, backs, witness zone and both printers passed.\n",Read);
#endif
}
