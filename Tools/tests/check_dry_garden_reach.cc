#include "Overhang.h"
#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <vector>

int main()
{
    constexpr std::size_t Header=24;
    constexpr int Width=Lemuria::FOverhang::Width;
    constexpr int Height=Lemuria::FOverhang::Height;
    std::vector<std::uint8_t> bytes(Header+4u*Width*Height,0);
    std::memcpy(bytes.data(),"FOL1",4);
    const std::uint32_t count[]={Width,Height};
    const float frame[]={-24.f,-24.f,.25f};
    std::memcpy(bytes.data()+4,count,sizeof(count));
    std::memcpy(bytes.data()+12,frame,sizeof(frame));

    Lemuria::FOverhang map;
    Lemuria::FSluice gate;
    assert(map.Bind(bytes.data(),bytes.size()));
    // Neither the old drawn extension nor a missing roof is a valid floor.
    assert(!map.Free(107.55,0.,1.94,true,gate));
    assert(!map.Free(115.35,2.05,1.94,true,gate));
    assert(map.Free(99.95,5.6,1.94,true,gate));
    assert(!map.Free(98.25,3.54,1.94,true,gate));
    map.Branch.Available=true;
    assert(!map.Free(98.25,3.54,1.94,true,gate));
    for(int I=0;I<Width*Height;++I)
    {
        const std::int16_t crown=790;
        std::memcpy(bytes.data()+Header+4*I,&crown,sizeof(crown));
    }
    assert(map.Free(98.25,3.54,1.94,true,gate));
    assert(map.Free(98.25,1.20,1.94,true,gate));
    assert(map.Free(98.25,-4.85,1.94,true,gate));
    assert(!map.Free(98.25,1.20,.85,true,gate));
    assert(!map.Free(98.25,-4.85,2.40,true,gate));
    assert(!map.Free(118.4,0.,1.94,true,gate));
    assert(!map.Free(112.,5.5,1.94,true,gate));
    assert(!map.Free(112.,0.,.85,true,gate));
    std::cout<<"Dry Garden bounded landing admission passed.\n";
}
