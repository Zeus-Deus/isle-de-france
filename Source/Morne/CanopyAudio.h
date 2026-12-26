#pragma once
#include "PicPic.h"

namespace Lemuria
{
// Original dry contact calls. A clocked event belongs to a bird, not the
// listener. The two stands are well outside one another's audible radius.
class FCanopyAudio
{
public:
    struct FPair {float L=0,R=0;};
private:
    struct FNote
    {
        double Phase=0.,Colour=0.;
        int At=0,Length=0;
        float Bias=0,Pan=0,Aim=0,Level=0,Air=0;
        std::uint32_t Grain=1;
        bool Alert=false;
        void Start(PicPic::Voice V)
        {
            Alert=V.warning;Colour=V.colour;
            Phase=0.;Air=0.f;At=0;
            Grain=4171u+std::uint32_t(1000.*(Colour+1.));
            Length=int((Alert?4280.:6850.)+840.*std::sin(Colour));
            Pan=Bias;Level=Aim;
        }
        FPair Next()
        {
            const double T=double(At++)/Length;
            const double Pi=3.141592653589793;
            // Short air onset, tiny catch, then a soft downslur. The alarm is
            // shorter and brighter than the feeding call, not a louder loop.
            const double Flutter=std::sin(13.*T+Colour);
            const double Catch=std::exp(-365.*(T-.12)*(T-.12));
            const double Hz=(Alert?4510.:3730.)+260.*std::cos(Colour)-
                            (Alert?1730.:1260.)*T+132.*Flutter-580.*Catch;
            Phase+=2.*Pi*Hz/48000.;
            Grain=Grain*1664525u+1013904223u;
            const float Noise=float(Grain>>8)/8388608.f-1.f;
            Air+=.31f*(Noise-Air);
            const double Body=std::sin(Phase+.046*Flutter)+.095*std::sin(2.*Phase+.5);
            const double Bloom=std::sin(Pi*T);
            const double Gate=(.32*Catch+Bloom*Bloom*(1.-.32*T))*std::min(1.,T*25.);
            Pan+=.002f*(Bias-Pan);Level+=.002f*(Aim-Level);
            const float Value=Level*float(Gate*(Body+.13*Air));
            return {Value*(1.f-.54f*Pan),Value*(1.f+.54f*Pan)};
        }
    } Notes[6];
    double Heard[2][6]={};
    int Stand=-1,Remaining=0,Fade=0;
    FPair Last{},Tail{};
public:
    void Leave()
    {
        if(Remaining){Tail=Last;Fade=96;}
        Remaining=0;Stand=-1;
    }
    void Track(const PicPic::Flock& Group,PicPic::Vec Eye,double Yaw)
    {
        const int Site=Group.stand();
        const double Angle=Yaw*PicPic::Radians;
        if(!std::isfinite(Yaw) || !(PicPic::length(PicPic::Sites[Site].root-Eye)<1800.))return Leave();
        if(Stand!=Site)
        {
            Leave();Stand=Site;
            for(auto& N:Notes)N={};
        }
        const double X=-std::sin(Angle),Y=std::cos(Angle);
        for(int I=0;I<Group.count();++I)
        {
            auto& N=Notes[I];
            auto& Stamp=Heard[Site][I];
            const auto Call=Group.voice(I);
            const bool Fresh=Call.start>Stamp;
            if(Fresh)Stamp=Call.start;
            const bool Begin=Fresh && Group.seconds()-Call.start<.07;
            if(!Begin && N.At>=N.Length)continue;
            const auto Offset=Group.pose(I).at-Eye;
            const double D=PicPic::length(Offset);
            N.Bias=float((Offset.x*X+Offset.y*Y)/std::max(D,1.));
            N.Aim=float((Call.warning?.069:.056)*(1.-PicPic::ease(870.,1410.,D))/std::sqrt(1.+D*D*.000032));
            if(Begin && N.Aim>0.f && N.At>=N.Length)
            {
                N.Start(Call);Remaining=std::max(Remaining,N.Length);
            }
        }
    }
    FPair Next()
    {
        if(!Remaining && !Fade)return {};
        FPair V{};
        if(Remaining)
        {
            --Remaining;
            for(auto& N:Notes)if(N.At<N.Length)
            {
                const auto P=N.Next();V.L+=P.L;V.R+=P.R;
            }
        }
        if(Fade){const float T=float(--Fade)/96.f;V.L+=T*Tail.L;V.R+=T*Tail.R;}
        Last=V;return V;
    }
};
}
