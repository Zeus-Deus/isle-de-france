// The far rack has to earn its heat from what actually passed through the
// washhouse, not the name on the water register or a visitor arriving.
#include "FilterRun.h"
#include <cassert>
#include <cstdio>
#include <limits>
using namespace Lemuria;

int main()
{
#ifndef LEMURIA_RIND_AIR
    assert(false && "nothing on Glass Row feels the returning warm air");
#else
    using G=EDryGardenState;
    auto Tick=[](FFilterRun& Run,double Dt,bool Feed=true){Run.Tick(Dt,G::Closed,Feed);};
    FFilterRun Dry,Twin,Fit;
    assert(Twin.Ledger.Meter.Restore(7));
    Tick(Dry,33.);Tick(Twin,33.);Fit=Dry;assert(Fit.Borrow() && Fit.Fit());
    // One visitor can be late, but not a single grain of work may run early.
    for(auto* Run:{&Dry,&Twin,&Fit})
    {
        while(!Run->Wash.Turns())Tick(*Run,.01);
        assert(Run->Rind.Speed()==0. && Run->Rind.Useful()==0. && Run->Rind.Wheel()==0.);
        Tick(*Run,FRindAir::Transit-.04);
        assert(Run->Wash.Speed()>.4 && Run->Rind.Speed()==0.);
        Tick(*Run,.60);assert(Run->Rind.Speed()>0. && Run->Rind.Speed()<Run->Wash.Speed());
        Tick(*Run,6.);assert(Run->Rind.Wheel()>0. && Run->Rind.Useful()>0.);
    }
    assert(Twin.Rind.Speed()>Dry.Rind.Speed()*4. && Fit.Rind.Speed()>Dry.Rind.Speed()*4.);
    auto Late=Dry;Tick(Late,30.);while(Late.Wash.Turns()<2)Tick(Late,.04);
    Tick(Late,6.);auto Alone=Late;assert(Late.Borrow() && Late.Fit());
    auto Same=[](const FFilterRun& A,const FFilterRun& B)
    {
        assert(std::abs(A.Rind.Speed()-B.Rind.Speed())<1.e-6);
        assert(std::abs(A.Rind.Useful()-B.Rind.Useful())<1.e-6);
        assert(std::abs(std::remainder(A.Rind.Wheel()-B.Rind.Wheel(),6.283185307179586))<1.e-5);
    };
    Tick(Late,FRindAir::Transit-.05);Tick(Alone,FRindAir::Transit-.05);Same(Alone,Late);
    Tick(Late,4.);Tick(Alone,4.);assert(Late.Rind.Speed()>Alone.Rind.Speed()*3.);
    // The thin sail can coast but cooling iron doesn't continue drying a load.
    Tick(Late,17.);assert(Late.Wash.Draw()==FReturnHeat::EDraw::Cold);
    Tick(Late,3.);const double Work=Late.Rind.Useful(),Speed=Late.Rind.Speed();
    Tick(Late,1.);assert(Work==Late.Rind.Useful() && Speed>Late.Rind.Speed());
    FFilterRun Shut;Tick(Shut,720.,false);assert(!Shut.Rind.Wheel() && !Shut.Rind.Useful());
    for(double Dt:{0.,-13.,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity()})
    {
        auto Past=Late;Tick(Late,Dt);Same(Past,Late);
    }
    for(int Rate:{15,30,37,60,101,165})for(bool Signed:{false,true})
    {
        FFilterRun Whole,Near;
        if(Signed)assert(Whole.Ledger.Meter.Restore(7));
        Near=Whole;
        for(int Seconds:{307,93,15,212,90,507,771})
        {
            const bool Feed=Seconds!=93 && Seconds!=771;
            Tick(Whole,Seconds,Feed);
            for(int I=0;I<Seconds*Rate;++I)
            {
                const auto Old=Near.Rind;Tick(Near,1./Rate,Feed);
                assert(Near.Rind.Useful()>=Old.Useful() && Near.Rind.Useful()-Old.Useful()<=1.00001/Rate);
                assert(Near.Rind.Useful()<=Near.Wash.Dried()+1.e-6);
                assert(std::abs(Near.Rind.Speed()-Old.Speed())<=8./Rate);
                assert(std::abs(std::remainder(Near.Rind.Wheel()-Old.Wheel(),6.283185307179586))<=7./Rate);
            }
            Same(Whole,Near);
        }
        assert(Whole.Rind.Speed()<1.e-6 && Whole.Rind.Useful()>0.);
        std::printf("%d Hz %s: %.4f equivalents through the rack; %.4f through the wash\n",Rate,
            Signed?"pair":"rota",Whole.Rind.Useful(),Whole.Wash.Dried());
    }
#endif
}
