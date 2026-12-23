#pragma once
#include "GlassRow.h"

namespace Lemuria
{
// Only the doors and bends are authored. Reacquire from the actual position
// instead of keeping a sequence index when a person stops or goes around us.
struct FRowPath
{
    using G=FGlassRow;
    struct FPlace
    {
        double X,Y;
        constexpr unsigned Areas() const {return G::Areas(X,Y);}
        double Distance(FPlace B) const {return std::hypot(B.X-X,B.Y-Y);}
    };
    static constexpr FPlace Sill{G::Door,-9.66},Entry{G::Junction,G::Street};
    static constexpr FPlace Doors[]={
        {G::Door,G::Out},{G::Turn,G::Out},{G::Turn,G::In},{G::Junction,G::In},Entry,
        {G::Kitchen,G::Street},{G::Kitchen,-14.28},
        {G::DryEast,G::Street},{G::DryEast,-14.71},{G::DryWest,G::Street},{G::DryWest,-14.71},
        {G::MarketEast,G::Street},{G::MarketWest,G::Street},
        {G::MarketEast,-10.105},{G::MarketWest,-10.105},
        {G::Type,G::Street},{G::Type,-10.105},{G::Scale,G::Street},{G::Scale,-10.105},
        {G::Fold,G::Street},{G::Fold,-14.71}
    };
    static constexpr int Count=int(sizeof(Doors)/sizeof(Doors[0]));
    FPlace Stops[Count+1]={};
    int Size=0;
    // Visibility on a convex floor is just a shared bit. Search from the
    // destination so the predecessor list is already in walking order.
    bool Find(FPlace From,FPlace To)
    {
        Size=0;
        if(!From.Areas() || !To.Areas())return false;
        constexpr int End=Count,Start=Count+1,N=Count+2;
        struct FNode {FPlace At;unsigned Mask;double Cost;int Next;bool Used;};
        FNode Table[N];
        for(int I=0;I<N;++I)
        {
            const FPlace P=I==Start?From:I==End?To:Doors[I];
            Table[I]={P,P.Areas(),I==End?0.:1.e9,-1,false};
        }
        for(int K=0;K<N;++K)
        {
            int Best=-1;
            for(int I=0;I<N;++I)if(!Table[I].Used && (Best<0 || Table[I].Cost<Table[Best].Cost))Best=I;
            if(Best<0 || Table[Best].Cost>=1.e9)return false;
            if(Best==Start)break;
            auto& A=Table[Best];A.Used=true;
            for(auto& B:Table)
            {
                if(B.Used || !(A.Mask&B.Mask))continue;
                const double Cost=A.Cost+A.At.Distance(B.At);
                if(Cost<B.Cost){B.Cost=Cost;B.Next=Best;}
            }
        }
        for(int I=Table[Start].Next;I>=0 && Size<=Count;I=Table[I].Next)
        {
            Stops[Size++]=Table[I].At;
            if(I==End)return true;
        }
        Size=0;return false;
    }
};
}
