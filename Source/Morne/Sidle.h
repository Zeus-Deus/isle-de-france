#pragma once
#include <cmath>

namespace Lemuria
{
/** Slip along whatever is in the way, however it lies. Finds the least turn
 *  that is clear, and loses only the part of the move that goes into it. */
struct FSidle
{
    /** Free says whether a move may be made. U and V change only on success. */
    template<class FFree> static bool Find(double& U,double& V,FFree&& Free)
    {
        const auto Turned=[U,V](double Turn,double& A,double& B)
        {
            const double C=std::cos(Turn),S=std::sin(Turn);
            A=C*(C*U-S*V);B=C*(S*U+C*V);
        };
        double A=0.,B=0.,Way=0.;
        for(double Turn=.15;Turn<1.51 && Way==0.;Turn+=.15)
            for(const double Side:{1.,-1.})
            {
                Turned(Side*Turn,A,B);
                if(Free(A,B)){Way=Side*Turn;break;}
            }
        if(Way==0.)return false;
        double Shut=Way-(Way>0.?.15:-.15);
        for(int K=0;K<6;++K)
        {
            const double Mid=.5*(Shut+Way);Turned(Mid,A,B);
            (Free(A,B)?Way:Shut)=Mid;
        }
        Turned(Way,U,V);
        return true;
    }
};
}
