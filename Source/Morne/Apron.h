#pragma once
#include "Garden.h"

namespace Lemuria
{
// Low, partly buried rubble shares exact attachment points with the living
// heads. Its upper extent lies inside their existing clearance envelopes.
class FApron
{
    static constexpr int Total=490;
    std::array<FGarden::FRow,Total> Rows;
    bool Ready=false;
public:
    bool Load(const unsigned char* Data,std::size_t Bytes,const FGarden& Reef)
    {
        Ready=false;
        if(!Data || Bytes!=8+sizeof(Rows) || std::memcmp(Data,"FOOT",4) || Reef.Count()!=FGarden::Total)return false;
        std::uint32_t Size=0;std::memcpy(&Size,Data+4,4);
        if(Size!=Total)return false;
        std::memcpy(Rows.data(),Data+8,sizeof(Rows));
        std::array<bool,FGarden::Total> Taken{};
        int Counts[6]={};
        for(const auto& P:Rows)
        {
            if(P.Kind>=6 || !(P.Scale>.38f && P.Scale<1.35f && std::abs(P.Pitch)<36.f &&
               std::abs(P.Yaw)<=180.f && std::abs(P.Roll)<36.f))return false;
            int I=0;
            for(;I<Reef.Count();++I)
            {
                const auto& R=Reef[I];
                if(P.X==R.X && P.Y==R.Y && P.Z==R.Z)break;
            }
            if(I==Reef.Count() || Taken[I] || Reef[I].Kind==5)return false;
            Taken[I]=true;++Counts[P.Kind];
        }
        constexpr int Expected[]={140,90,69,18,66,107};
        Ready=std::equal(Counts,Counts+6,Expected);return Ready;
    }
    int Count() const {return Ready?Total:0;}
    const FGarden::FRow& operator[](int I) const {return Rows[I];}
};
}
