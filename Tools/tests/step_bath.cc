#include "StepBath.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
int main(int argc,char** argv)
{
    assert(argc==2); const int rate=std::atoi(argv[1]);
    Shore::FStepBath water; water.Recenter(0,0);
    using F=Shore::FStepBath::FContact;
    auto sample=[&](double t,double dt)
    {
        double u=std::clamp((t-.3)*2.,0.,1.);
        F a{float(-.56+.76*u*u*(3.-2.*u)),.0f,.16f,1.f,0.f};
        water.Advance(dt,a,F{});
        assert(water.Clamps==0);
    };
    double previous=0;
    for(int k=0;k<21;++k)
    {
        double t=k==20?6.:.1*k;
        // Compare identical sample instants even at a non-integral number
        // of rendered frames per 100 ms. Never shift the camera clock.
        while (previous+1.e-10<t)
        {
            double next=std::min(previous+1./rate,t);
            sample(next,next-previous);previous=next;
        }
        std::fwrite(water.Field(),sizeof(float),128*128,stdout);
    }
    water.Reset();water.Recenter(-123,84);F a{ -122.96f,84.27f,.15f,0.f,1.f};
    for(int i=0;i<42;++i){water.Advance(.05,a,F{});a.X+=.008f;}
    float old[128*128];std::copy_n(water.Field(),128*128,old);
    assert(std::abs(*std::max_element(old,old+128*128))>.0001f);
    const int origin=water.X0;
    water.Recenter(-122.65f,84);int shift=water.X0-origin;assert(shift>0 && shift<32);
    for(int i=12;i<115;++i)for(int j=9;j<90;++j)assert(old[i*128+j+shift]==water.Field()[i*128+j]);
    water.Recenter(43,570);for(int i=0;i<128*128;++i)assert(water.Field()[i]==0.f);
    water.Reset();assert(water.Clamps==0 && water.Ticks==0);
}
