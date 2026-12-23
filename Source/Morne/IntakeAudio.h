#pragma once
#include <cmath>
#include <algorithm>
#include <cstdint>
#define LEMURIA_PROOF_SOUNDS 1

namespace Lemuria
{
// In-world sources only. A hammered tongue and its sympathetic modes, a
// small wet baffle, air entrained at the landing and the ratchet rollers.
// Game-thread mix, stereo at 48 kHz. Leave the surf untouched at distance.
class FIntakeAudio
{
    struct FMode
    {
        double X=0.,Y=0.,A=0.,B=0.;
        int Tail=0;
        void Excite(double Hz,double Time,double Level)
        {
            const double W=Hz*.0001308996938995747,R=std::exp(-1./(48000.*Time));
            A=R*std::cos(W);B=R*std::sin(W);Y+=Level;Tail=int(Time*480000.);
        }
        float Ring()
        {
            if(!Tail)return 0.f;
            const double Next=A*X+B*Y;
            Y=A*Y-B*X;X=Next;
            if(!--Tail)X=Y=0.;
            return float(X);
        }
    } Shell,Upper,Reed,Seat,Bubbles[3];
    struct FRoller
    {
        FMode Pawl,Wood;
        int Frame=-1,Pin=0;
        float Pan=0.f,Gain=0.f,Drive=0.f;
    } Rollers[4];
    FMode Brass,Block;
    float CatchSide=0.f;
    std::uint32_t Seed=902543u;
    int Voice=0,Gap=0,Wait=-1;
    float Flow=0.f,Target=0.f,Noise=0.f,Deep=0.f,Bias=0.f,Pan=0.f,Reach=0.f,Strength=0.f;
    float Jet=0.f;
    bool Cut=false,Arrived=false;
    float Sample()
    {
        Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
        return float(Seed&65535u)*(1.f/65536.f);
    }
    static float DistanceGain(float Metres)
    {
        if(!std::isfinite(Metres) || Metres<0. || Metres>=16.)return 0.f;
        return std::min(1.f,(16.f-Metres)*.22f)/std::sqrt(1.f+.29f*Metres*Metres);
    }
    void Feed(int Id,float Range,float Side)
    {
        if(!std::isfinite(Side))return;
        auto& R=Rollers[Id];R.Gain=DistanceGain(Range);
        R.Pan=std::clamp(Side,-1.f,1.f);R.Frame=R.Gain>0.f?0:-1;R.Pin=0;
    }
public:
    struct FStereo {float L,R;};
    void Aim(float Range,float Side,float Supply,bool Diverted)
    {
        Reach=DistanceGain(Range);
        if(!std::isfinite(Side+Supply)){Reach=0.f;Side=Supply=0.f;}
        Bias=std::clamp(Side,-1.f,1.f);Target=Reach*std::clamp(Supply,0.f,1.f);Cut=Diverted;
    }
    void Land(bool Diverted)
    {
        if(!(Reach>0.f))return;
        Strength=Reach;Arrived=Diverted;Wait=Diverted?2170:1150;
        // Wet body first. The fork variant gives a second, shorter reed
        // at the far shoulder, never a UI cue at the listener's head.
        Shell.Excite(Diverted?638.:437.,.148,.057*Reach);
        Upper.Excite(Diverted?1641.:1203.,.091,.022*Reach);
        Seat.Excite(207.,.019,.044*Reach);
    }
    void Roll(int Id,float Range,float Side)
    {
        if(Id>=0 && Id<3)Feed(Id,Range,Side);
    }
    void Counterfoil(float Range,float Side){Feed(3,Range,Side);}
    void Catch(bool Landed,float Range,float Side)
    {
        const auto Gain=DistanceGain(Range);
        if(!(Gain>0.f) || !std::isfinite(Side))return;
        // The tooth releases first. Only the returning edge at the stop
        // excites the oak block and the longer, lower ring of the frame.
        CatchSide=std::clamp(Side,-1.f,1.f);
        Brass.Excite(Landed?1432.:3153.,Landed?.043:.015,Gain*(Landed?.039:.032));
        Block.Excite(Landed?319.:713.,Landed?.023:.007,Gain*(Landed?.061:.027));
    }
    FStereo Next()
    {
        if(!(Target || Flow || Shell.Tail || Upper.Tail || Reed.Tail || Seat.Tail ||
             Wait>=0 || Rollers[0].Frame>=0 || Rollers[1].Frame>=0 || Rollers[2].Frame>=0 ||
             Rollers[3].Frame>=0 || Brass.Tail || Block.Tail))return {};
        Pan+=.0023f*(Bias-Pan);Flow+=.0011f*(Target-Flow);
        if(!Target && Flow<.00001f)Flow=0.f;
        if(Wait>=0 && Wait--==0)Reed.Excite(Arrived?882.:531.,.108,.019*Strength);
        float V=Shell.Ring()+Upper.Ring()+Reed.Ring()+Seat.Ring();
        if(Flow>0.f)
        {
            if(--Gap<=0)
            {
                const float R=Sample();Gap=int(112.+Sample()*353.);
                Bubbles[Voice].Excite((Cut?868.:648.)+1830.*R*R,.0017+.0022*R,.037*Sample());
                Voice=(Voice+1)%3;
            }
            const float Dust=2.f*Sample()-1.f;
            Noise+=.49f*(Dust-Noise);Deep+=.157f*(Noise-Deep);Jet+=.033f*(Deep-Jet);
            V+=Flow*(.026f*(Noise-Deep)+(Cut?.055f:.031f)*(Deep-Jet)+
                     Bubbles[0].Ring()+Bubbles[1].Ring()+Bubbles[2].Ring());
        }
        FStereo Stereo{V*(1.f-.54f*Pan),V*(1.f+.54f*Pan)};
        const float Wood=Brass.Ring()+Block.Ring();
        Stereo.L+=Wood*(1.f-.55f*CatchSide);Stereo.R+=Wood*(1.f+.55f*CatchSide);
        for(int I=0;I<4;++I)
        {
            auto& R=Rollers[I];if(R.Frame<0)continue;
            constexpr int Teeth[]={0,2237,3973,5429,6844,8175,9477,10868,12296,13811,15560,17470,18931};
            if(R.Pin<13 && R.Frame==Teeth[R.Pin])
            {
                const double Lift=R.Pin==0 || R.Pin==12?1.:.53;
                // The lower roll stands on two iron feet and one short,
                // cracked rail. Its first knock dies on a lower note.
                constexpr double Click[]={1921.,2238.,1644.,2481.},Body[]={281.,366.,207.,419.};
                R.Pawl.Excite(Click[I]+Sample()*48.,.005,.034*Lift);
                R.Wood.Excite(Body[I],I==2?.017:.011,.036*Lift);++R.Pin;
            }
            R.Drive+=.143f*(2.f*Sample()-1.f-R.Drive);
            const float Rub=std::clamp(std::min(R.Frame,19000-R.Frame)/1700.f,0.f,1.f);
            const float Dry=(R.Pawl.Ring()+R.Wood.Ring()+.031f*Rub*R.Drive)*R.Gain;
            Stereo.L+=Dry*(1.f-.52f*R.Pan);Stereo.R+=Dry*(1.f+.52f*R.Pan);
            if(++R.Frame>19000 && !R.Wood.Tail && !R.Pawl.Tail)R.Frame=-1;
        }
        return Stereo;
    }
};
}
