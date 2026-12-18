#include "Quay.h"
#include <cassert>
#include <cstdio>

// The measured boot envelope is 177.446 mm from the ankle pivot including
// the toe cap. The lip must clear it when a planted diver turns in place.
int main()
{
    using Lemuria::FQuay;
    int Cases=0;
    for(int Riser=0;Riser<22;++Riser)
    {
        const double Lip=7900.+Riser*36.;
        for(int I=0;I<360;++I)
        {
            const double At=FQuay::Land(Lip+.10*I);
            assert(At-Lip>17.75 && Lip+36.-At>17.75);
            ++Cases;
        }
    }
    std::printf("%d heel/toe placements centred on 22 stone treads\n",Cases);
}
