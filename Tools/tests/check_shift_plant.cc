#include "FilterRun.h"
#include <cassert>
#include <cstdio>
#include <cmath>
#include <cstring>

// Run check_shift_plant Saved/Intake.fit > support.tsv. This adds only
// support labels derived from the work clock; the feet themselves come
// from the component transforms, not this solver. Fail on mismatched roots.
int main(int argc,char** argv)
{
    assert(argc==2 && sizeof(double)==8);
    FILE* F=std::fopen(argv[1],"rb");assert(F);
    char Header[8];assert(std::fread(Header,1,8,F)==8);
    assert(!std::memcmp(Header,"FIT1\002\075\003\016",8));
    double A[14+2*64*7];int N=0;
    while(const auto Read=std::fread(A,1,sizeof(A),F))
    {
        assert(Read==sizeof(A) && N<16384);
        for(double Value:A)assert(std::isfinite(Value));
        assert(A[2]>=0. && A[2]<=6. && A[2]==std::floor(A[2]) && A[3]>=0.);
        using W=Lemuria::FFilterRun::EWork;
        const W Job=W(int(A[2]));
        const bool Moving=Job==W::Carry || Job==W::Return;
        const bool Far=Job==W::Return || Job==W::Unload || Job==W::Release;
        if(Moving)assert(A[3]<=Lemuria::FCarrierStep::Journey);
        const auto Step=Lemuria::FCarrierStep::Sample(Moving?A[3]:0.,Far);
        constexpr int O=14+64*7;
        assert(std::hypot(Step.X-A[O],Step.Y-A[O+1],Step.Z-A[O+2])<2.e-6);
        std::printf("%d %d %.17g %d %.17g\n",N++,int(Job),A[3],Step.Planted,A[0]);
    }
    assert(N>400 && std::feof(F) && !std::ferror(F));std::fclose(F);
}
