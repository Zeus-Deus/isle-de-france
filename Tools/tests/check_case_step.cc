#include <cassert>
#include <cstdio>
#include <cmath>
#include "Crew.h"
int main()
{
    using namespace Lemuria;
    for(int Rate:{15,24,28,60})for(double X:{83.,103.,116.,120.})for(double Y:{-50.,-39.,-25.})
    {
        FCrew C;C.State=FCrew::EState::Deck;C.X=X;C.Y=Y;
        if(C.Range(116.,-39.)>35.)continue;
        assert(C.ReadCase(0));double Dt=1./Rate;
        for(int I=0;I<Rate*3;++I)
        {
            const double A=C.X,B=C.Y;C.Inspect(Dt);
            assert(std::hypot(C.X-A,C.Y-B)<85.*Dt && FBoarding::Inside(C.X,C.Y));
            if(C.Latches>0.)assert(C.Range(116.,-39.)<3.);
        }
        assert(C.Lid>.999 && C.Draw==0. && C.ReadCase(0));
        for(int I=0;I<Rate*2;++I)C.Inspect(Dt);
        assert(C.Draw==1. && !C.Bearing && C.ReadCase(0));
        for(int I=0;I<Rate*3;++I)C.Inspect(Dt);
        assert(!C.Reading() && C.Range(116.,-39.)<.1);
    }
    // Everywhere on the gangway it can be opened from, the walk up is floor.
    int Far=0;
    for(double X=-100.;X<193.;X+=3.)for(double Y=-55.;Y<55.;Y+=3.)
    {
        FCrew C;C.State=FCrew::EState::Deck;C.X=X;C.Y=Y;
        if(!FBoarding::Inside(X,Y) || !C.AtCase())continue;
        Far+=C.Range(116.,-39.)>35.;assert(C.ReadCase(0));
        for(int I=0;I<240;++I){C.Inspect(1./60.);assert(FBoarding::Inside(C.X,C.Y) && "through the console");}
        assert(C.Lid>.999 && C.Range(116.,-39.)<3.);
    }
    {
        // Where a player stood with the case filling the view (Dec 22).
        FCrew C;C.State=FCrew::EState::Deck;C.X=49.;C.Y=-34.;assert(C.AtCase() && Far>100);
        C.X=-8.5;C.Y=29.2;assert(!C.AtCase());C.X=-52.;C.Y=-30.;assert(!C.AtCase());
    }
    std::puts("Step into reach before testing either catch.");
}
