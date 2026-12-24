#pragma once
#include "PilotChart.h"
#include "Fetch.h"

namespace Lemuria
{
// In metres. Z is the eye, not the keel, the feet or a depth under the
// last sampled crest. Keep control of depth separate from looking around.
struct FSwimmer
{
    double X=0.,Y=0.,Z=0.,U=0.,V=0.,Rise=0.,Surface=0.,Ground=0.,Time=0.;
    double Reserve=1.,Stroke=0.,Effort=0.,Distance=0.,Trim=0.,Clear=0.;
    bool Active=false,Wet=false,Recover=false,Equipped=false,ShoreFooting=true;
    bool Enter(double PX,double PY,double Eye,double Depth,bool Kit,double Level=0.)
    {
        if(Active || Depth<.96 || Depth>206. || !std::isfinite(PX+PY+Eye+Depth+Level))return false;
        *this=FSwimmer();X=PX;Y=PY;Z=Eye;Ground=-Depth;Clear=Z-Ground;
        Surface=Level;Active=true;Equipped=Kit;Wet=Level-Eye>.024;return true;
    }
    void Rest(){U=V=Rise=Effort=0.;}
    static double Ease(double A,double B,double Q){return FFetch::Ease(A,B,Q);}
    static double Advance(double Value,double Target,double Speed,double Dt)
    {
        return Value+(Target-Value)*(1.-std::exp(-Speed*Dt));
    }
    // Geometry belongs to the world, not to the swim controller. A column
    // returns surveyed free height, or a negative depth for an obstruction.
    template<class TColumn> void Move(const TColumn& Column,const FFetch& Wave,double Start,double Dt,
                                    double East,double North,double Down,double Up,bool Here)
    {
        if(!Here || !Active || !(Dt>0.))return;
        const int Steps=std::max(1,int(std::ceil(Dt*120.)));
        const double H=Dt/Steps;
        const double Force=std::hypot(East,North);
        const double Right=East/std::max(1.,Force),Ahead=North/std::max(1.,Force);
        for(int I=1;I<=Steps && Active;++I)
        {
            const double T=Start+H*I;Time+=H;
            // Pitch the same fin thrust into the dive. A diagonal kick
            // should not add a vertical sprint to a full horizontal one.
            const double Glide=std::sqrt(std::max(.18,1.-Rise*Rise/(1.45*1.45)));
            const double Speed=Equipped?1.31*Glide:1.04;
            // Oblique, low-amplitude set. No controller, no accumulating
            // drift, lost air or stroke animation. Do keep a live sea clock.
            const double Set=Ease(1.47,6.,-Ground)*Ease(.18,.92,Time);
            const double FlowX=Set*(.034*std::sin(T*.163+Y*.077)+.014*std::cos(T*.319-X*.054));
            const double FlowY=Set*(-.022+.022*std::cos(.079*X+.177*T));
            Effort=Advance(Effort,std::min(1.,Force),3.7,H);
            const double Beat=1.+.093*std::sin(Stroke*2.)*Effort;
            U=Advance(U,Right*Speed*Beat+FlowX,3.8,H);V=Advance(V,Ahead*Speed*Beat+FlowY,3.8,H);
            const auto Free=[&](double A,double B)
            {
                const double Depth=Column(X+A,Y+B,Z);
                return Depth>.55 && Z+Depth>=.314?Depth:-1.;
            };
            const auto Try=[&](double A,double B)
            {
                const double Depth=Free(A,B);
                if(Depth<0.)return false;
                X+=A;Y+=B;Ground=-Depth;Distance+=std::hypot(A,B);return true;
            };
            if(!Try(U*H,V*H))
            {
                // Slip along a hull or a ledge, whichever way it lies. Find
                // the least turn that is clear, and lose only the part of
                // the stroke that goes into it.
                const auto Turned=[&](double Turn,double& A,double& B)
                {
                    const double C=std::cos(Turn),S=std::sin(Turn);
                    A=C*(C*U-S*V);B=C*(S*U+C*V);
                };
                double A=0.,B=0.,Way=0.;
                for(double Turn=.15;Turn<1.51 && Way==0.;Turn+=.15)
                    for(const double Side:{1.,-1.})
                    {
                        Turned(Side*Turn,A,B);
                        if(Free(A*H,B*H)>=0.){Way=Side*Turn;break;}
                    }
                if(Way!=0.)
                {
                    double Shut=Way-(Way>0.?.15:-.15);
                    for(int K=0;K<6;++K)
                    {
                        const double Mid=.5*(Shut+Way);Turned(Mid,A,B);
                        (Free(A*H,B*H)>=0.?Way:Shut)=Mid;
                    }
                    Turned(Way,A,B);
                }
                if(Way!=0. && Try(A*H,B*H)){U=A;V=B;}
                else U=V=0.;
            }
            Surface=Wave(X,Y,T);
            const double Depth=Surface-Z;
            if(Depth>.024)Wet=true;
            if(Depth<-.038)Wet=false;
            // A comfort reserve for gameplay, not a medical model. Respect
            // the limit with a recovery stroke, not a blackout or a reset.
            if(Wet)
            {
                const double Load=1.+.18*Effort;
                Reserve=std::max(0.,Reserve-H*Load*(Equipped?(1.+std::max(0.,Depth)*.071)/1380.:1./28.));
                if(Reserve<.12)Recover=true;
            }
            else if(!Equipped)Reserve=std::min(1.,Reserve+.26*H);
            if(Recover && Reserve>.75 && Down<.2)Recover=false;
            const double FloatAt=Surface+.162+.013*std::sin(T*1.76)+.016*Effort*std::cos(Stroke*2.);
            const double Limit=Equipped?21.:4.8;
            const double Protect=Ease(Limit-.67,Limit,Depth);
            const double Dive=Recover?0.:std::clamp(Down,0.,1.);
            const double Ascend=Recover?1.:std::clamp(Up,0.,1.);
            double Target=FloatAt;
            if(Dive>.04 && Ascend<.2)
                Target=Z-(Equipped?.24:.205)*Dive*(1.-Protect);
            else if(Equipped && Wet && Depth>.28 && Ascend<.05 && !Recover)
                Target=Z+.002*std::sin(T*1.56);
            Target=std::max(Target,std::max(Ground+.452,Surface-Limit));
            const double Kick=std::clamp(5.5*(Target-Z),Equipped?-1.27:-1.04,Equipped?.92:1.31);
            Rise=Advance(Rise,Kick,9.,H);
            Z=std::max(Ground+.312,Z+H*Rise);
            Clear=Z-Ground;
            // Unload the feet only after the torso has tipped into the
            // water. Ease back to an upright pose as the sand comes up.
            Trim=Advance(Trim,std::max(.32,Ease(.98,1.43,-Ground)+.21*Effort),5.5,H);
            Trim=std::min(1.,Trim);
            Stroke+=H*(2.06+Effort*2.05+.29*std::abs(Rise));
            // A second, isolated sand bar lies across the bay. Don't stand
            // up on a sounding outside the walkable contact strip.
            if(ShoreFooting && !Equipped && Y> -26. && std::abs(X)<54.5 && -Ground<.90 && Time>.45 && !Wet && Force>.09)Active=false;
        }
    }
    void Step(const FPilotChart& Chart,const FFetch& Wave,double Start,double Dt,
              double East,double North,double Down,double Up,bool Here)
    {
        ShoreFooting=Chart.Sand(X,Y)<.92;
        Move([&](double A,double B,double){return Chart.SwimDepth(X,Y,A,B,Wet);},Wave,Start,Dt,East,North,Down,Up,Here);
    }
};
}
