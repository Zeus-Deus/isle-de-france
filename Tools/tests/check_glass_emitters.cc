// Positions of the real fittings, not one light attached to the eye.
#include "GlassRow.h"
#if __has_include("RowLight.h")
#include "RowLight.h"
#endif
#include <cassert>
#include <cstdio>
using namespace Lemuria;

int main()
{
#ifndef LEMURIA_ROW_LIGHT
    assert(false && "nothing lights the turning square or the inhabited side of the race");
#else
    using R=FRowLight;
    int N=0;
    for(auto Lamp:R::Seats)
    {
        const auto Mouth=Lamp.Throw();
        if(N==0)assert(std::abs(Mouth.X-104.569)<.00001 && std::abs(Mouth.Y+13.198)<.00001 && std::abs(Mouth.Z+1.995)<.00001);
        if(N==1)assert(std::abs(Mouth.X-110.398)<.00001 && std::abs(Mouth.Y+13.386)<.00001 && std::abs(Mouth.Z+.595)<.00001);
        if(N==2)assert(std::abs(Mouth.X-101.349)<.00001 && std::abs(Mouth.Y+14.778)<.00001 && std::abs(Mouth.Z-1.815)<.00001);
        assert(Lamp.Candle>90. && Lamp.Candle<=850. && Lamp.Range<=5.2);
        ++N;
    }
    assert(N==3);
    int Tests=0;
    for(auto Room:FGlassRow::Strips)for(int I=0;I<=60;++I)for(int J=0;J<=8;++J)
    {
        const double X=Room.Left+(Room.Right-Room.Left)*I/60.,Y=Room.Low+(Room.High-Room.Low)*J/8.;
        const double Z=FGlassRow::EyeAt(X,Y);
        // A reach check, not an irradiance measurement. Check blockers
        // against the authored fabric separately, and inspect a live return.
        int Live=0;double Reach=-100.;
        for(const auto& Lamp:R::Bays)
        {
            assert(Lamp.Range<=7. && Lamp.Candle>=140. && Lamp.Candle<=4800.);
            assert(Lamp.Z>2.42 && Lamp.Z<3.12);
            const double Gain=Lamp.Range-std::hypot(Lamp.X-X,Lamp.Y-Y,Lamp.Z-Z);
            if(Gain>0.)++Live;
            Reach=std::max(Reach,Gain);
        }
        for(const auto& Seat:R::Seats)
        {
            const auto Mouth=Seat.Throw();
            const double Gain=Seat.Range-std::hypot(Mouth.X-X,Mouth.Y-Y,Mouth.Z-Z);
            if(Gain>0.)++Live;
            Reach=std::max(Reach,Gain);
        }
        assert(Live>0 && Live<=6 && Reach>.31);
        ++Tests;
    }
    std::printf("%d seated lamps and %d standing positions within a real source radius\n",N,Tests);
    for(auto P:R::Bays)std::printf("bay %.5f %.5f %.5f %.4f %.2f\n",P.X,P.Y,P.Z,P.Range,P.Candle);
#endif
}
