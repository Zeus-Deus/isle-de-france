#pragma once
#include "PilotChart.h"
#include <algorithm>
#include <array>

#define LEMURIA_REEF_SIGHT 1

namespace Lemuria
{
// RF01: the artist's facet-aligned placements. Keep the same table for both
// the six instancers and the swimming clearance field, in world metres.
class FGarden
{
public:
    struct FRow
    {
        std::uint32_t Kind;
        float X,Y,Z,Pitch,Yaw,Roll,Scale;
    };
    static constexpr int Total=1866;
    bool Load(const unsigned char* Data,std::size_t Bytes,const FPilotChart& Survey)
    {
        static_assert(sizeof(FRow)==32);
        Loaded=false;
        if(!Data || Bytes!=8+Total*sizeof(FRow) || std::memcmp(Data,"RF01",4))return false;
        std::uint32_t Size=0;std::memcpy(&Size,Data+4,4);
        if(Size!=Total)return false;
        std::memcpy(Rows.data(),Data+8,Size*sizeof(FRow));
        int Counts[6]={};
        Starts.fill(-1);
        for(int I=0;I<Total;++I)
        {
            const auto& R=Rows[I];
            if(R.Kind>=6 || !(R.Scale>.7f && R.Scale<1.3f && R.X> -475.f && R.X< -386.f &&
               R.Y> -643.f && R.Y< -530.f && R.Z> -18.f && R.Z< -1.9f &&
               std::abs(R.Pitch)<=36.f && std::abs(R.Yaw)<=180.f && std::abs(R.Roll)<=36.f &&
               std::abs(Survey.Depth(R.X,R.Y)+R.Z)<.012))return false;
            ++Counts[R.Kind];
            const int K=Cell(R.X,R.Y);
            Next[I]=Starts[K];Starts[K]=I;
        }
        constexpr int Expected[]={435,526,205,238,448,14};
        Loaded=std::equal(Counts,Counts+6,Expected);return Loaded;
    }
    int Count() const {return Loaded?Total:0;}
    const FRow& operator[](int I) const {return Rows[I];}
    // Non-colliding coral cannot stop a physics trace. Only expose a
    // nearby fish if the entire eye ray also clears the planted envelopes.
    bool ClearView(const FPilotChart& Survey,double X,double Y,double Z,double A,double B,double H) const
    {
        const double U=A-X,V=B-Y,W=H-Z,Length2=U*U+V*V+W*W;
        if(!Loaded || !(Length2>.0009 && Length2<=3.75*3.75))return false;
        for(int I=0;I<=32;++I)
        {
            const double T=I/32.;
            if(!(Z+T*W+Survey.Depth(X+T*U,Y+T*V)>.03))return false;
        }
        for(const auto& R:Rows)
        {
            const double DX=R.X-X,DY=R.Y-Y,DZ=R.Z-Z;
            if(std::abs(DX)>4.55 || std::abs(DY)>4.55)continue;
            const double T=std::clamp((DX*U+DY*V+DZ*W)/Length2,0.,1.);
            const double I=DX-T*U,J=DY-T*V,K=DZ-T*W;
            const double Bound=Radius[R.Kind]*R.Scale;
            if(I*I+J*J+K*K<=Bound*Bound)return false;
        }
        return true;
    }
    double Depth(const FPilotChart& Survey,double X,double Y) const
    {
        const double Bed=Survey.Depth(X,Y);
        double Limit=Bed;
        if(!Loaded || X< -479. || X> -382. || Y< -647. || Y> -526.)return Limit;
        // Turning radius includes the face, chest and aft fin sweep. Fade
        // only outside the expanded bound so a kick doesn't catch a crown.
        const int K=Cell(X,Y);
        for(int A=-1;A<=1;++A)for(int B=-1;B<=1;++B)
        for(int I=Starts[K+B+Width*A];I>=0;I=Next[I])
        {
            const auto& R=Rows[I];
            const double DX=X-R.X,DY=Y-R.Y,D2=DX*DX+DY*DY;
            if(D2>16.)continue;
            const double Bound=Radius[R.Kind]*R.Scale;
            // Rejoin the actual local bottom before leaving the last cell,
            // including the steep shelf where a fixed falloff makes a step.
            const double RadiusToFin=Bound+1.97;
            const double T=std::clamp((std::sqrt(D2)-RadiusToFin)/(4.-RadiusToFin),0.,1.);
            const double Crown=-R.Z-Bound;
            Limit=std::min(Limit,Crown+(Bed-Crown)*(T*T*(3.-2.*T)));
        }
        return Limit;
    }
private:
    // Enclosing radii of the six decoded source meshes, padded outward.
    // A world-space rotation cannot enlarge these spheres.
    static constexpr double Radius[]={.493,.388,.611,.414,.407,.264};
    static constexpr int Width=28;
    static int Cell(double X,double Y){return int((X+485.)*.25)+Width*int((Y+653.)*.25);}
    std::array<FRow,Total> Rows{};
    std::array<int,Total> Next{};
    std::array<int,Width*34> Starts{};
    bool Loaded=false;
};
}
