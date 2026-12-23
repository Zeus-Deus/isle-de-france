#pragma once
#include "Weir.h"
#include "Sluice.h"
#include "GardenPlan.h"
#include "FreightStair.h"
#include "GlassRow.h"
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace Lemuria
{
// One point on the plan can have three different floors. The only wet
// connection is the opening in the seaward face. A swimmer on top must
// not be able to descend through the roof by crossing its footprint.
struct FOverhang
{
    static constexpr int Width=609,Height=193;
    static constexpr double Step=.25,West=-24.,South=-24.;
    const unsigned char* Map=nullptr;
    FGardenPlan Branch;
    // Somebody at work on the floor. You can't walk into them, and you can
    // always step away, whichever of you arrived there first.
    // Reach is the signed length of floor his unfinished steps still need.
    struct FPasser
    {
        double X=0.,Y=0.;bool Here=false;double Reach=0.;
        double Distance(double A,double B) const
        {
            const double Near=std::clamp(A-X,std::min(0.,Reach),std::max(0.,Reach));
            return std::hypot(A-X-Near,B-Y);
        }
    } Passer;
    bool Crowded(double FromX,double FromY,double X,double Y) const
    {
        if(!Passer.Here)return false;
        const double Next=Passer.Distance(X,Y);
        return Next<.56 && Next<Passer.Distance(FromX,FromY)-1.e-9;
    }
    bool Bind(const unsigned char* Data,std::size_t Size)
    {
        Map=nullptr;Branch={};
        if(!Data || Size!=24+4*Width*Height)return false;
        const std::uint32_t Count[]={Width,Height};
        const float Frame[]={float(West),float(South),float(Step)};
        if(std::memcmp(Data,"FOL1",4) || std::memcmp(Data+4,Count,8) || std::memcmp(Data+12,Frame,12))return false;
        Map=Data+24;return true;
    }
    double Sample(double X,double Y,bool Crown) const
    {
        const double U=(X-West)/Step,V=(Y-South)/Step;
        if(!Map || !(U>=0. && V>=0. && U<Width-1 && V<Height-1))return -250.;
        const int I=int(U),J=int(V);
        const auto Value=[this,Crown](int A,int B)
        {
            std::int16_t Z;std::memcpy(&Z,Map+4*(A*Height+B)+(Crown?0:2),2);return Z*.01;
        };
        if(Crown && X< -3.)return -250.;
        const double A=U-I,B=V-J;
        // Same diagonal as the indexed terrain, not a smoothed quad.
        return (1.-std::max(A,B))*Value(I,J)+std::min(A,B)*Value(I+1,J+1)+
            (A>B?(A-B)*Value(I+1,J):(B-A)*Value(I,J+1));
    }
    static bool Aperture(double Y,double Z){return std::abs(Y)<2.33 && Z> -2.31 && Z<4.64;}
    static bool RowSupport(double X,double Y)
    {
        // The hall paving runs to -11.47 (measure.py), past the limit for
        // a body centre. Over the door let the freight slab select its face
        // by eye height, even for the leading foot. Keep Free on the strips.
        if(FFreightStair::Separated(X) && !FFreightStair::Flight(X) && Y>=-11.47)return false;
        return FGlassRow::Beyond(X,Y);
    }
    static double Floor(double X,double Y,double Eye=1.94)
    {
        if(RowSupport(X,Y))return FGlassRow::Level(X,Y,false);
        if(FFreightStair::Separated(X))return FFreightStair::Floor(X,Y,Eye);
        if(X<9.5)return -2.665;
        if(X<79.)return -3.20;
        if(Y< -3.60 || Y>-.60)return .32;
        return -3.20+.16*std::clamp(std::floor((X-79.)/.36)+1.,0.,22.);
    }
    static double WalkEye(double X,double Y,double Eye=1.94)
    {
        if(RowSupport(X,Y))return FGlassRow::EyeAt(X,Y);
        if(FFreightStair::Separated(X))return FFreightStair::WalkEye(X,Y,Eye);
        // Take weight a few stairs before air. The treads are discrete,
        // but the head describes a continuous path between planted soles.
        if(Y< -3.60 || Y>-.60)return 1.94;
        return std::max(.154,std::min(1.94,-1.58+.16*((X-79.)/.36+.5)));
    }
    double Outside(double X,double Y) const
    {
        const double Edge=std::max(Sample(X,Y,true),Sample(X,Y,false));
        return Edge+(X< -2.5?.24:.12);
    }
    bool Free(double X,double Y,double Z,bool Inside,const FSluice& Gate) const
    {
        if(!std::isfinite(X+Y+Z) || !Map)return false;
        const double A=std::abs(Y);
        if(!Inside)
        {
            if(X< -24. || X>128. || A>24.)return true;
            if(Z<Outside(X,Y)+.33)return false;
            if(X>=-4.91 && X< -3. && !Aperture(Y,Z) && Z<Sample(-3.,Y,true)+.52 &&
               Z>Sample(-3.,Y,false)-.94)return false;
            return true;
        }
        if(X< -3.)return Aperture(Y,Z);
        if(FGlassRow::Here(X,Y,Z))
            return Branch.OpenRow() && FGlassRow::Free(X,Y,Z) &&
                   Sample(X,Y,true)>Z+.8 && Sample(X,Y,false)<Floor(X,Y,Z)-.52;
        if(X>100.38 || FGardenPlan::Beyond(X,Y))
        {
            // Only the transverse opening leads off the quay. Never advance
            // through the return bars or outside the measured cover.
            if(!(Sample(X,Y,true)>Z+.8))return false;
            if(Branch.Available && Branch.Street && Branch.Freight && FFreightStair::Free(X,Y,Z))
                return Sample(X,Y,false)<Floor(X,Y,Z)-.52;
            return Branch.Contains(X,Y) && Z>=1.12 && Z<=2.11;
        }
        if(A>9. || Z<Floor(X,Y)+.54)return false;
        // The rough canopy drops before the first jamb. Include the head
        // offset and the cylinder before entering the low section.
        if(X<7.50)return A<(X<2.?2.23:1.99) && Z<4.49 && Z> -2.03;
        if(X<72.55 && (Z>-.99 || Z< -2.18))return false;
        if(X<22.54)
        {
            for(int J=0;J<2;++J)
            {
                const double Delta=std::abs(X-FSluice::Stop(J));
                if(Delta<1.46 && A>1.015)return false;
                if(Delta<.96 && !Gate.Through(J))return false;
            }
            // Recesses for the pulls lie upstream of the jambs. Keep
            // loaded shoulders away from the raised beds along the edges.
            if(A>1.74 || (A>1.23 && Z< -1.65))return false;
            return true;
        }
        if(X<58.95)
        {
            if(A>4.22)return false;
            if(X>23.38 && X<55.83 && A>1.18 && A<3.31 && Z<(Y<0.?-1.11:-.995))return false;
            return true;
        }
        if(X<63.05)return std::abs(Y-2.7)<1.02;
        if(X<67.93)return A<4.12;
        if(X<72.55)return std::abs(Y+2.10)<1.02;
        if(X<78.38)return A<7.62 && Z<.40;
        if(X<86.94)return std::abs(Y+2.1)<1.05 && Z<2.1;
        if(Y< -3.07 || Y>6.36 || Z<1.12 || Z>2.11)return false;
        if(X<89.43)return Y<-.96 || X>=87.50;
        return Y>4.58 && Y<6.26;
    }
};
}
