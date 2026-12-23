#pragma once
#include <cmath>
#include <cstring>
#include <cstddef>
#include <cstdint>
#include <algorithm>
#include "Inlet.h"

namespace Lemuria
{
// SHO2: X fastest. Coordinates and depth in metres, positive below mean
// water. The owner's array holds the bytes for the lifetime of this view.
class FPilotChart
{
    static constexpr int Width=2753,Height=2913;
    static constexpr double Step=.375,West=-789.,South=-1044.;
    const unsigned char* Map=nullptr;
    static constexpr double Scale=.004;
    FInlet Rocks;
public:
    bool BindRocks(const unsigned char* Bytes,std::size_t Length)
    {
        return Map && Rocks.Bind(Bytes,Length);
    }
    bool Bind(const unsigned char* Bytes,std::size_t Length)
    {
        Map=nullptr;Rocks=FInlet();
        if(!Bytes || Length!=32+2*Width*Height)return false;
        const float Metric[]={float(Step),float(West),float(South),float(Scale)};
        const std::uint32_t Dims[]={Width,Height},Cells=Width*Height;
        if(std::memcmp(Bytes,"SHO2",4) || std::memcmp(Bytes+4,Dims,8) ||
            std::memcmp(Bytes+12,Metric,16) || std::memcmp(Bytes+28,&Cells,4))return false;
        Map=Bytes+32;return true;
    }
    double Sand(double X,double Y) const
    {
        const double U=(X-West)/Step,V=(Y-South)/Step;
        if(!Map || !(U>=0. && V>=0. && U<Width-1 && V<Height-1))return -16.;
        const int I=int(U),J=int(V);
        const auto* P=Map+2*(J*Width+I);
        const auto Pair=[U,I](const unsigned char* Row)
        {
            const int A=Row[0]+256*Row[1],B=Row[2]+256*Row[3];
            return A+(B-A)*(U-I);
        };
        const double A=Pair(P),B=Pair(P+2*Width);
        return (A+(B-A)*(V-J))*Scale-16.;
    }
    double Depth(double X,double Y) const {return std::min(Sand(X,Y),Rocks.Depth(X,Y,false));}
    double RadiusDepth(double X,double Y) const {return std::min(Sand(X,Y),Rocks.Depth(X,Y,true));}
    // A diver keeps room to turn. Somebody afloat passes over the rock and needs
    // none: held to that margin they could be penned between it and the launch.
    // Whoever goes under among the rocks may leave until there is room again.
    double SwimDepth(double FromX,double FromY,double X,double Y,bool Under) const
    {
        if(!Under)return Depth(X,Y);
        const double Wide=RadiusDepth(X,Y);
        return Wide>.55 || RadiusDepth(FromX,FromY)>.55?Wide:Depth(X,Y);
    }
};
}
