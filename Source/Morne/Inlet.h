#pragma once
#include <cmath>
#include <cstring>
#include <cstddef>
#include <cstdint>

namespace Lemuria
{
// Interleaved rock and body-sized turning envelope in signed 2 mm units.
// This optional local insert is independent of the continuous sand chart.
struct FInlet
{
    static constexpr int Width=3585,Height=1153;
    static constexpr double Step=.125,West=-216.,South=-128.;
    const unsigned char* Map=nullptr;
    bool Bind(const unsigned char* Bytes,std::size_t Length)
    {
        Map=nullptr;
        if(!Bytes || Length!=32+4*Width*Height)return false;
        const float Metric[]={float(Step),float(West),float(South),.002f};
        const std::uint32_t Dims[]={Width,Height},Cells=Width*Height;
        if(std::memcmp(Bytes,"ROC1",4) || std::memcmp(Bytes+4,Dims,8) ||
           std::memcmp(Bytes+12,Metric,16) || std::memcmp(Bytes+28,&Cells,4))return false;
        Map=Bytes+32;return true;
    }
    double Depth(double X,double Y,bool Sweep) const
    {
        const double U=(X-West)/Step,V=(Y-South)/Step;
        if(!Map || !(U>=0. && V>=0. && U<Width-1 && V<Height-1))return 256.;
        const int I=int(U),J=int(V);
        const auto* P=Map+4*(J*Width+I)+(Sweep?2:0);
        const auto Pair=[U,I](const unsigned char* Row)
        {
            std::int16_t A,B;
            std::memcpy(&A,Row,2);std::memcpy(&B,Row+4,2);
            return A+(B-A)*(U-I);
        };
        const double A=Pair(P),B=Pair(P+Width*4);
        return -.002*(A+(B-A)*(V-J));
    }
};
}
