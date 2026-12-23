// A counter with a working side needs more than exits at the two ends.
#include "RowPath.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

int main()
{
    using G=FGlassRow;
    int Crossings=0;
    for(double X:{34.63,46.19})
    {
        FRowPath Walk;
        FRowPath::FPlace Front{X,-13.59},Rear{X,-10.11};
        assert(Walk.Find(Front,Rear));
        double Dist=0.;auto P=Front;
        for(int I=0;I<Walk.Size;++I){Dist+=P.Distance(Walk.Stops[I]);P=Walk.Stops[I];}
        assert(Dist<3.65 && "staff have to walk round the whole exchange");
        for(int I=0;I<=174;++I)
        {
            for(double DX:{-.22,0.,.22})assert(G::Free(X+DX,Front.Y+.02*I,1.94));
            ++Crossings;
        }
        for(double DX:{-1.42,1.42})assert(!G::Free(X+DX,-10.91,1.94));
    }
    // Pass through the long opening in front of the borrowed heat instead
    // of walking through its posts or an inaccessible row of counters.
    for(double X:{78.61,79.18,80.34})
        for(int J=0;J<21;++J)assert(G::Free(X,-12.-J*.10,1.94));
    assert(!G::Free(78.09,-13.01,1.94) && !G::Free(80.87,-13.01,1.94));
    // The widened oven entry still protects the long tray on the east.
    assert(G::Free(96.86,-13.30,1.94) && !G::Free(98.45,-13.64,1.94));
    assert(!G::Free(96.45,-13.76,1.94));
    // The public lane must still have a continuous through-line even if
    // nobody talks to us or the workshop has lost the warm current.
    for(int I=0;I<775;++I)assert(G::Free(23.6+.1*I,G::Street,1.94));
    std::printf("%d crossings, independent storefronts and continuous passage\n",Crossings);
}
