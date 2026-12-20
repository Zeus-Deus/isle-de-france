#include "Ledger.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#if __has_include("FilterRun.h")
#include "FilterRun.h"
#endif

// A wardrobe, a route and two immaculate ledger entries still can't prove
// anyone did the work. Follow the clay from rinsing to the night freight.
int main()
{
#if !__has_include("FilterRun.h")
    assert(false && "the brake dries out but nobody has to carry anything");
#else
    using namespace Lemuria;
    using Run=FFilterRun;
    using F=Run::EWork;
    using G=EDryGardenState;
    using Bin=EShare;
    auto Watch=[](Run& A,int Hz,double Duration,G Garden=G::Closed,bool Feed=true)
    {
        double Dt=1./Hz;
        for(int I=0;I<int(std::llround(Duration*Hz));++I)
        {
            auto Before=A.Step();auto Job=A.Work();int Holding=A.Load();
            auto Shipped=A.Sent();A.Tick(Dt,Garden,Feed);auto After=A.Step();
            assert(std::isfinite(After.X+After.Y+After.Z+After.Yaw));
            assert(std::hypot(Before.X-After.X,Before.Y-After.Y)<1.86*Dt);
            assert(std::abs(Before.Yaw-After.Yaw)<128.*Dt);
            assert(A.Stock()>=0 && A.Stock()<=4 && A.Load()>=0 && A.Load()<=2);
            assert(A.Made()==A.Sent()+A.Stock()+A.Load());
            if(A.Work()==F::Carry)assert(A.Load() && !A.Present());
            if(A.Work()==F::Return)assert(!A.Load() && !A.Present());
            if(A.Present())assert(A.Work()==F::Sort && After.Y== -3.12 && After.Planted==3);
            if(Shipped!=A.Sent())assert(Job==F::Unload && After.Y==5.98 && A.Sent()==Shipped+Holding);
            if(Holding!=A.Load())assert(After.Planted==3 && (After.Y== -3.12 || After.Y==5.98));
            if(A.Load()==2)assert(A.Ledger.Meter.Count(Bin::Menders)>0);
        }
    };
    Run Absent;
    Absent.Tick(-2.,G::Closed,true);Absent.Tick(std::numeric_limits<double>::quiet_NaN(),G::Drained,true);
    assert(!Absent.Made() && !Absent.Ledger.Here());
    Absent.Tick(864.,G::Closed,false);assert(!Absent.Sent() && !Absent.Made() && Absent.Present());
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        Run A;Watch(A,Rate,32.);assert(!A.Made() && !A.Load());
        Watch(A,Rate,4.);assert(A.Made()==2 && !A.Sent() && !A.Ledger.Here());
        auto Shortcut=A,Salt=A;
        Watch(A,Rate,4.);Watch(Shortcut,Rate,4.,G::Drained);Watch(Salt,Rate,4.,G::Salted);
        assert(Shortcut.Step().Y>A.Step().Y+.45 && A.Step().Y>Salt.Step().Y+.25);
        Run Bulk;Bulk.Tick(40.,G::Closed,true);assert(Bulk.Work()==A.Work() && std::abs(Bulk.Step().Y-A.Step().Y)<1.e-7);
        Watch(A,Rate,7.);assert(!A.Sent() && A.Load()==1 && A.Ledger.Meter.Debt());
        auto Off=A;Watch(Off,Rate,96.,G::Closed,false);
        assert(Off.Sent()==Off.Made() && Off.Sent()==2 && Off.Present());
        Run B;B.Ledger.Enter();
        auto Contact=[&](FLedger::EPlate Face){for(int I=0;I<Rate;++I)B.Ledger.Attend(1./Rate,Face,false,true);assert(B.Ledger.Say(Face));};
        Contact(FLedger::EPlate::Gauge);
        for(int I=0;I<Rate*47;++I){B.Tick(1./Rate,G::Closed,true);B.Ledger.Meter.Watch(1./Rate,true,true);}
        assert(B.Ledger.Meter.Seen() && !A.Ledger.Meter.Seen() && A.Step().Y==B.Step().Y);
        Contact(FLedger::EPlate::Gauge);
        // The printer's lock outlasts the first half of a quick glance.
        for(int I=0;I<Rate;++I)B.Ledger.Attend(1./Rate,FLedger::EPlate::Public,false,true);
        assert(!B.Ledger.Say(FLedger::EPlate::Public));
        Contact(FLedger::EPlate::Public);
        assert(B.Ledger.Meter.Pending() && B.Load()==1);
        Watch(B,Rate,45.);Watch(A,Rate,45.);
        assert(B.Ledger.Meter.Pending() && B.Sent()==A.Sent() && A.Load()==B.Load());
        Watch(B,Rate,3.);Watch(A,Rate,3.);
        assert(!B.Ledger.Meter.Pending() && B.Ledger.Meter.Count(Bin::Menders)==1);
        Watch(B,Rate,157.);Watch(A,Rate,157.);
        assert(A.Sent()>=4 && B.Sent()>=A.Sent()+2 && !A.Ledger.Here());
        Run Long;Long.Tick(252.,G::Closed,true);assert(Long.Made()==A.Made() && Long.Sent()==A.Sent());
        assert(std::abs(Long.Step().Y-A.Step().Y)<1.e-7);
        auto Prior=A;A.Tick(0.,G::Trickle,true);assert(A.Step().Y==Prior.Step().Y);
        std::printf("%d Hz, %llu on stairs, %llu with brake wash. No lost loads.\n",Rate,
            static_cast<unsigned long long>(A.Sent()),static_cast<unsigned long long>(B.Sent()));
    }
#endif
}
