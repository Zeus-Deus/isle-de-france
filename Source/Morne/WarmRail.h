#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_HUNT_CONTACT 1

namespace Lemuria
{
// One warm timber between two folds of a repair strap. Distances along the
// board are cm. Approach stimuli are metres and m/s. No quest, camera or
// guide state enters this clock. Rates are authored, not field measurements.
struct FRailMoment
{
    static constexpr double Pi=3.141592653589793,Step=1./120.,Nest=39.,Lip=29.;
    double Age=0.,At=-16.4,Stride=0.,Breath=.18,Cycle=0.,Lookout=.2,Alarm=0.,Ant=33.,Turn=0.;
    double Track=0.,Strike=0.;
    int Sign=1,Meals=0,BugSign=1,Misses=0;
    bool Bug=true,Hiding=false;
    bool Hunting() const
    {
        const double Gap=(Ant-At)*Sign;
        return Bug && Alarm==0. && !Hiding && Gap>=2.6 && Gap<16. && std::abs(Ant)<Lip-.5;
    }
    bool Concealed() const {return std::abs(At)>Lip+8.1;}
    double Line() const {return .64*std::sin(.093*At+.82)+.19*std::sin(.267*At);}
    double Lateral() const {return Line()+Track;}
    double AntY() const {return .61*std::sin(Ant*.42+.28)+.18*std::sin(.97*Ant);}
    double Heading() const
    {
        const double U=1.-Turn;
        const double Yaw=Turn>0.?Pi*U*U*(3.-2.*U):0.;
        return (Sign<0?Pi:0.)+Yaw+.06*std::cos(.093*At+.82)+.05*std::cos(.267*At);
    }
};

class FRailAnimal : public FRailMoment
{
    std::uint32_t Seed=234319u;
    double Wait=1.84,Pause=0.,Swallow=0.,Hesitate=.24;
    double Scan=.4,Look=.18,Tempo=4.8,AntPause=0.,Scatter=0.;
    int Snap=0;
    double Random()
    {
        Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
        return double(Seed&0xffffu)/65536.;
    }
    void Move(double Distance,double Hz)
    {
        // 12 mm of advance for every revolution at full gait. Stride
        // changes the same toe excursion in the material. Change speed
        // mostly by cadence, keeping full toe travel between starts/stops.
        const double Free=std::max(0.,Nest-At*Sign);
        const double Desired=Distance>0.?std::min(1.,std::min(Distance,Free)*1.6):0.;
        Stride+=std::clamp(Desired-Stride,-Step*14.,Step*11.);
        if(Stride<=0.)return;
        const double Advance=std::min(Free,Hz*Step*1.2*Stride);
        At+=Sign*Advance;
        // Change course only by stepping. Once the forefeet brace, the
        // head can still turn but the whole animal cannot slide sideways.
        const double Want=Hunting()?std::clamp(.65*(AntY()-Line()),-.60,.60):0.;
        Track+=std::clamp(Want-Track,-Advance*.135,Advance*.135);
        Cycle=std::fmod(Cycle+2.*Pi*Advance/(1.2*Stride),2.*Pi);
    }
    void Bite()
    {
        // Close, hold for a few frames, then unweight the chin. Prey can
        // move out from under the jaws after the head has committed.
        Move(0.,13.4);
        const double U=std::clamp(std::min(Snap/13.,(43-Snap)/23.),0.,1.);
        Strike=U*U*(3.-2.*U);
        if(Snap==13 && Bug)
        {
            const double Body=Heading(),Aim=Body+.255*Lookout;
            const double X=At+1.5*std::cos(Body)+1.50*std::cos(Aim);
            const double Y=Lateral()+1.5*std::sin(Body)+1.50*std::sin(Aim);
            // Same scale and neck pivot as the muzzle in the material.
            if(std::hypot(Ant-X,AntY()-Y)<.245)
            {
                Bug=false;++Meals;Swallow=1.;Wait=1.64+2.27*Random();
            }
            else
            {
                ++Misses;Scatter=.42;AntPause=0.;Wait=.59+Random();
            }
        }
        if(++Snap>43)Snap=0;
    }
public:
    void StepOnce(double Range,double Speed,bool Low)
    {
        Age+=Step;
        const bool Startle=Range<.61 || (Range<(Low?1.09:1.76) && Speed>(Low?.62:.31)) ||
            (Range<2.53 && Speed>2.12);
        Alarm=Startle?1.:std::max(0.,Alarm-Step*.21);
        Breath=std::fmod(Breath+Step*(5.72+3.26*Alarm+1.6*Swallow+.83*std::sin(.934*Age)),4.*Pi);
        Swallow=std::max(0.,Swallow-Step*2.7);
        if(Bug)
        {
            AntPause-=Step;
            if(Scatter>0.)
            {
                Ant-=BugSign*Step*(3.52+8.*Scatter/.42);
                Scatter=std::max(0.,Scatter-Step);
            }
            else if(AntPause<=0.)
            {
                Ant-=BugSign*Step*(2.58+.94*std::sin(7.7*Age));
                if(Random()<.003)AntPause=.09+Random()*.62;
            }
            if(Ant*BugSign< -37.)Bug=false;
        }
        if((Scan-=Step)<=0.){Scan=.28+Random()*1.45;Look=Random()*1.93-.965;}
        const double Across=Sign*(AntY()-Lateral()-3.*std::sin(Heading()));
        const double Facing=Hunting()?std::clamp(Across/.383,-1.,1.):Look;
        if(!Snap || Snap>24)Lookout+=std::clamp(Facing-Lookout,-Step*8.6,Step*8.6);
        if(Hiding)
        {
            if(Turn>0.)
            {
                Turn=std::max(0.,Turn-Step/.53);
                if(Turn==0.)Sign=-Sign;
            }
            if(Alarm>0. || Range<.72)return;
            Wait-=Step;
            if(Wait>0. || Turn>0.)return;
            Hiding=false;Tempo=4.7+Random()*2.2;
            Hesitate=.15+Random()*.51;
            Pause=1.82+2.52*Random();
            if(!Bug && Random()<.86){Bug=true;BugSign=Sign;Ant=36.*Sign;}
        }
        if(Alarm>0.)
        {
            Snap=0;Strike=std::max(0.,Strike-Step*10.);
            Move(100.,16.8);
        }
        else if(Snap)Bite();
        else if(Hunting() && !Scatter)
        {
            Hesitate-=Step;
            if((Ant-At)*Sign<3.83 && std::abs(At)<Lip-1.)
            {
                Snap=1;Bite();
            }
            else Move(Hesitate>0.?0.:100.,13.4);
        }
        else if(Wait>0.){Wait-=Step;Move(0.,Tempo);}
        else
        {
            if((Pause-=Step)<=0.)
            {
                Wait=.51+Random()*4.99;Pause=.91+Random()*2.34;
                Tempo=3.95+Random()*3.24;
            }
            Move(100.,Tempo);
        }
        if(At*Sign>Nest-.012)
        {
            Hiding=true;Stride=0.;Turn=1.;Wait=2.+5.*Random();
        }
    }
};

// Render one decision behind. A 90 Hz display must not advance the body
// two whole 120 Hz decisions in one frame and leave it still in the next.
class FWarmRail : public FRailMoment
{
    FRailAnimal Now;
    FRailMoment Previous;
    double Grain=0.;
public:
    void Tick(double Seconds,double Range,double Speed,bool Low)
    {
        if(!std::isfinite(Seconds+Range+Speed) || Seconds<=0. || Range<0. || Speed<0.)return;
        Grain+=std::min(Seconds,.25);
        while(Grain+1.e-10>=Step){Previous=Now;Now.StepOnce(Range,Speed,Low);Grain-=Step;}
        const double T=std::clamp(Grain/Step,0.,1.);
        const auto Mix=[T](double A,double B){return A+(B-A)*T;};
        const auto Phase=[T](double A,double B,double Wrap)
        {
            return std::fmod(A+std::remainder(B-A,Wrap)*T+Wrap,Wrap);
        };
        static_cast<FRailMoment&>(*this)=Previous;
        At=Mix(Previous.At,Now.At);Age=Mix(Previous.Age,Now.Age);
        Track=Mix(Previous.Track,Now.Track);Strike=Mix(Previous.Strike,Now.Strike);
        Stride=Mix(Previous.Stride,Now.Stride);Lookout=Mix(Previous.Lookout,Now.Lookout);
        Breath=Phase(Previous.Breath,Now.Breath,4.*Pi);Cycle=Phase(Previous.Cycle,Now.Cycle,2.*Pi);
        if(Bug && Now.Bug && BugSign==Now.BugSign)Ant=Mix(Previous.Ant,Now.Ant);
        if(Sign==Now.Sign && Turn>0.)Turn=Mix(Previous.Turn,Now.Turn);
    }
};
}
