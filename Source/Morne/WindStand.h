#pragma once
#include "WindRig.h"

namespace Lemuria
{
// One physical layout for first mounting, every stroke and the return
// check. The loads, wheels and guide centres all live in street metres.
struct FWindStand
{
    using R=FWindRig;
    using V=R::V;
    enum class EPart : std::uint8_t { Bed,Rack,Way,Flue,Tray,Fruit,Fork,Clutch,Sail,Gate,Cuff,Roller,Reed };
    struct FSeat
    {
        EPart Kind;
        V At;
        double XTurn=0.,YTurn=0.,Size=1.;
    };
    static constexpr int Fixed=4,Count=Fixed+7+2*(2+R::Count);
    FSeat Parts[Count];
    explicit FWindStand(const R& P)
    {
        using K=EPart;
        int I=0;
        for(auto Kind:{K::Bed,K::Rack})Parts[I++]={Kind,{-FWindShift::Setback,0.,0.}};
        Parts[I++]={K::Way,{}};
        Parts[I++]={K::Flue,{}};
        for(auto Kind:{K::Tray,K::Fruit,K::Fork})Parts[I++]={Kind,P.Tray};
        Parts[I++]={K::Clutch,P.Head};
        Parts[I++]={K::Sail,P.Sail,P.Turn};
        Parts[I++]={K::Gate,{0.,0.,R::Travel*P.Intake}};
        Parts[I++]={K::Cuff,R::Pivot,0.,P.Tell};
        for(double Side:{-R::Spread,R::Spread})
        {
            for(double Axle:{-.112,.112})
                Parts[I++]={K::Roller,{P.Hub.X+Axle,P.Hub.Y+Side,P.Hub.Z},0.,P.Roll};
            for(int J=0;J<R::Count;++J)
                Parts[I++]={K::Reed,{P.Head.X,P.Head.Y+Side,P.Tube(J)},0.,0.,R::Size(J)};
        }
    }

    struct FRay {double Metres;V Toward;};
    static FRay SoundPath(V Ear,V Source)
    {
        // In the room itself the sound crosses the listener. In the street
        // it bends around the three reveals. Blend adjacent arrivals so the
        // image doesn't jump ears as someone passes the middle pier.
        const auto Length=[](V A,V B){return std::hypot(A.X-B.X,A.Y-B.Y,A.Z-B.Z);};
        constexpr double Jamb=-13.05;
        const double Direct=Length(Ear,Source);
        if(Ear.Y<=Jamb || Source.Y>=Jamb)return {Direct,Source};
        const double T=(Ear.Y-Jamb)/(Ear.Y-Source.Y);
        const double X=Ear.X+(Source.X-Ear.X)*T;
        const double Z=std::min(2.56,Ear.Z+(Source.Z-Ear.Z)*T);
        constexpr double Open[3][2]={{76.40,77.76},{78.14,80.83},{81.25,82.59}};
        double Best=1.e6,Miss=1.e6;
        FRay Via[3];
        for(int I=0;I<3;++I)
        {
            V Centre{std::clamp(X,Open[I][0],Open[I][1]),Jamb,Z};
            if(Centre.X==X)return {Direct,Source};
            Via[I]={Length(Ear,Centre)+Length(Centre,Source),Centre};
            Best=std::min(Best,Via[I].Metres);
            Miss=std::min(Miss,std::abs(Centre.X-X));
        }
        double Sum=0.,Across=0.;
        for(auto Path:Via)
        {
            const double Weight=std::exp(-2.35*(Path.Metres-Best));
            Sum+=Weight;Across+=Weight*Path.Toward.X;
        }
        const double U=std::min({1.,Miss/.45,(Ear.Y-Jamb)/.30});
        const double Bend=U*U*(3.-2.*U);
        return {Direct+Bend*(Best-Direct+2.6),
                {Source.X+Bend*(Across/Sum-Source.X),Source.Y+Bend*(Jamb-Source.Y),Source.Z+Bend*(Z-Source.Z)}};
    }
};
}
