#pragma once
#include "WindRig.h"

namespace Lemuria
{
// Glass Row, 48 kHz. The flue stays in the wall; only the drawer goes east.
// Track on the shift clock, Next once per stereo frame (not once per ear).
class FWindAudio
{
public:
    struct FPair {float L,R;};
private:
    using W=FWindShift;
    using S=W::EStop;
    struct FGrain
    {
        std::uint32_t State;
        float Draw()
        {
            State=State*1664525u+1013904223u;
            return float(State>>8)*(1.f/8388608.f)-1.f;
        }
    } Eddy{38791u},Fibre{913732u};

    // Lossy spring driven by turbulent pressure or contact force. Frequency
    // coefficient = 2 sin(pi f / 48000); the velocity output rejects DC.
    struct FBody
    {
        float X=0.f,V=0.f;
        float Push(float Force,float Rate,float Loss)
        {
            X+=Rate*V;
            V+=Rate*(Force-X-Loss*V);
            if(std::abs(X)+std::abs(V)<1.e-15f)X=V=0.f;
            return V;
        }
    } Duct,Lip,Edge,Board,Hollow,Collar,Skim,Flue;

    struct FPoint
    {
        float Pan=0.f,Aim=0.f,Reach=0.f,Gain=0.f,Shade=0.f;
        float Path[32]={};
        int At=0;
        bool Present=false;
        FPair Last{},Fade{};
        int Left=0;
        void Leave()
        {
            if(!Present)return;
            // Bleed off just the last pressure, not a pending hit or delay line.
            const FPair End=Last;
            *this={};Fade=End;Left=96;
        }
        bool Locate(float D,float Side)
        {
            if(!(D>=0.f && D<16.f) || !std::isfinite(Side)){Leave();return false;}
            if(D<.00001f)D=0.f;
            Aim=std::abs(Side)<1.e-6f?0.f:std::clamp(Side,-1.f,1.f);
            if(!Present)Pan=Aim;
            Reach=std::min(1.f,(16.f-D)*.25f)/std::sqrt(1.f+.26f*D*D);
            Present=true;return true;
        }
        float Ear(float Side) const
        {
            const float Delay=12.f-11.f*Side;
            const int I=int(Delay);
            const float A=Path[(At+32-I)&31],B=Path[(At+31-I)&31];
            return (A+(Delay-I)*(B-A))*(1.f+.54f*Side);
        }
        FPair Place(float Value)
        {
            FPair P{};
            if(Present)
            {
                Pan+=.0015f*(Aim-Pan);Gain+=.0018f*(Reach-Gain);
                if(std::abs(Pan)<1.e-8f)Pan=0.f;
                // The long air path loses the burr first. Fractional ear
                // delays keep the leading edge on the side of the source.
                Shade+=.096f*(Value-Shade);
                if(std::abs(Shade)<1.e-15f)Shade=0.f;
                Path[At]=Gain*(Shade+Gain*(Value-Shade));
                P={Ear(-Pan),Ear(Pan)};At=(At+1)&31;
            }
            if(Left)
            {
                const float T=float(--Left)/96.f;
                P.L+=T*Fade.L;P.R+=T*Fade.R;
            }
            Last=P;return P;
        }
    } Fan,Load;

    struct FLevel
    {
        float To=0.f,Now=0.f;
        float Step()
        {
            Now+=.0016f*(To-Now);
            if(!To && Now<.00001f)Now=0.f;
            return Now;
        }
    } Flow,Leaf,Patch,Slide,Lift,Roll,Cold,Dry;
    W::FPosition From{};
    S Previous=S::Rack;
    double Dose=0.,Position=0.,Stride=0.,Unpainted=0.;
    int Steps=0,Contact=0,Life=0;
    float Stop=0.f,Grain=0.f,Tick=0.f;

    static float Seam(double Angle)
    {
        const float Tip=float(std::max(0.,1.-20.*(1.-std::cos(Angle))));
        return Tip*Tip*(1.f-.52f*float(std::cos(Angle*29.)));
    }
    void Sail(const FRindAir& Air,double Dt)
    {
        const double Speed=Air.Speed();
        if(Speed<.005 || !std::isfinite(Speed) || !std::isfinite(Air.Wheel()))
        {
            Flow.To=Leaf.To=Patch.To=0.f;return;
        }
        // Seven cambered leaves crossing the lip. The long yellow tip
        // trails its root by atan(.048/.203); its two edges brush the jet.
        const double A=Air.Wheel()-.83;
        const float B=float(.5+.5*std::cos(7.*A));
        Flow.To=float(std::sqrt(std::min(1.,Speed/(.86*FReturnHeat::Full))));
        Leaf.To=Flow.To*B*B;
        // Average over the arc swept in one picture. At low frame rates
        // the repaired edge can otherwise pass entirely between samples.
        const double Arc=Speed*Dt/3.;
        Patch.To=Flow.To*(Seam(A-Arc)+Seam(A)+Seam(A+Arc))/3.f;
    }
    float Breath()
    {
        const float F=Flow.Step(),B=Leaf.Step(),P=Patch.Step();
        if(!(F || B || P))return 0.f;
        const float Gust=Eddy.Draw(),Silk=Eddy.Draw();
        const float Low=Duct.Push(Gust,.020f,.68f);
        const float Air=Lip.Push(Gust,.071f,.74f);
        const float Fine=Edge.Push(Silk,.269f,.77f);
        return (.041f*F+.022f*B)*Low+(.011f*F+.018f*B)*Air+(.003f*B+.023f*P)*Fine;
    }

    void Drawer(const W& Basket,double Dt,bool Here)
    {
        const auto To=Basket.Pose();
        const double DX=To.X-From.X,DZ=To.Z-From.Z;
        const S Job=Basket.Stop();
        Dry.To=float(std::min(1.,Basket.Dose()/W::Need));
        Slide.To=Lift.To=Roll.To=Cold.To=0.f;
        // No derivative across an arrival, teleport or skipped stroke.
        const bool Joined=Here && std::abs(DX)+std::abs(DZ)<=1.6*Dt+1.e-8;
        if(Joined)
        {
            const float Along=float(std::sqrt(std::abs(DX)/Dt));
            if(To.Z<W::High-.01)Slide.To=Along*(DX<0.?1.1f:1.32f);
            else Roll.To=Along;
            Lift.To=float(std::sqrt(std::abs(DZ)/Dt))*(DZ>0.?1.f:.83f);
            if(Job==S::Draught && Basket.Dose()>Dose)
                Cold.To=.76f+.24f*Dry.To;
            // Only a witnessed transfer of weight excites the seat. The
            // second jaw meets the first a little later on the soft frame.
            if(Job!=Previous && Basket.Age()<=Dt+.0001)
            {
                float Force=0.f;
                if(Previous==S::Pull && Job==S::Raise)Force=.52f;
                if(Previous==S::Raise && Job==S::Out)Force=.71f;
                if(Previous==S::Out && Job==S::Draught)Force=.63f;
                if((Previous==S::Out || Previous==S::Back) && Job==S::Table)Force=.84f;
                if(Previous==S::Homeward && Job==S::Lower)Force=.48f;
                if(Previous==S::Lower && Job==S::Push)Force=.68f;
                if(Previous==S::Push && Job==S::Change)Force=1.f;
                if(Force>0.f){Stop=Force;Contact=1;}
            }
        }
        // Move over the surface between observations rather than testing
        // a wheel notch per game tick (which aliases badly on long frames).
        if(!Joined)Position=To.X;
        Steps=std::max(1,int(Dt*48000.+.5));Stride=(To.X-Position)/Steps;
        Previous=Job;From=To;Dose=Basket.Dose();
    }
    float Timber()
    {
        const float R=Roll.Step(),L=Lift.Step(),Shoe=Slide.Step(),C=Cold.Step();
        if(Steps){--Steps;Position+=Stride;}
        if(!(R || L || Shoe || C || Contact))return 0.f;
        const float Rough=Fibre.Draw(),Husk=Fibre.Draw();
        // One worn quadrant of a small wheel. Over the runners it is
        // instead the split cane spacing that works against the wood.
        const double Travel=(Position-W::Home)/(Shoe>0.?.030:6.283185307179586*FWindRig::Radius);
        const float U=float(Travel-std::floor(Travel));
        const float Ridge=std::max(0.f,1.f-6.f*std::abs(U-.38f));
        Grain+=.0011f*(Rough-Grain);
        const float Rub=(R+.7f*Shoe)*(.71f+.77f*Ridge*Ridge);
        // A short, irregular compression rather than a pitched bell.
        float Knock=0.f;
        if(Contact)
        {
            if(Contact==1 || Contact==1073)Tick=Stop*(Contact==1?1.f:-.39f);
            Knock=Tick*(1.f+.6f*Rough);Tick*=.933f;
            if(std::abs(Tick)<.00001f)Tick=0.f;
            if(++Contact>7000)Contact=0;
        }
        const float Wood=Board.Push(Rough*(Rub+.28f*L+.44f*Shoe)+4.8f*Knock,.022f,.21f);
        const float Cup=Hollow.Push(Husk*(.53f*Rub+L+.86f*Shoe)+2.5f*Knock,.058f,.34f);
        const float Metal=Collar.Push(Rough*(.52f*Rub+L)+1.4f*Knock,.208f,.22f);
        const float Peel=Skim.Push(Husk,.368f,.94f);
        // The second vent blows through a stationary cane bed. Low air
        // gives way to a little more crackle as the exposed curls dry.
        const float Air=Flue.Push(Rough,.041f,.75f);
        const float Crackle=Peel*(.51f+26.f*std::abs(Grain))*(.21f+.79f*Dry.Step());
        return .035f*Wood+.016f*Cup+.006f*Metal+.005f*(R+L+Shoe)*Crackle
            +C*(.021f*Air+.005f*C*Crackle);
    }
public:
    void Leave(){Fan.Leave();Load.Leave();Life=0;}
    void Track(const FRindAir& Air,double Dt,float FanMetres,float FanSide,float LoadMetres,float LoadSide)
    {
        if(!(Dt>=1.e-6 && Dt<=.125)){Leave();return;}
        // A disconnected listener can miss a whole delivery while the
        // game thread keeps ticking. Never bank the last stop for them.
        if(Unpainted>.125)Fan=Load={};
        Unpainted+=Dt;
        const bool HadFan=Fan.Present,HadLoad=Load.Present;
        if(Fan.Locate(FanMetres,FanSide))
        {
            if(!HadFan){Flow=Leaf=Patch={};Duct=Lip=Edge={};}
            Sail(Air,Dt);
        }
        if(Load.Locate(LoadMetres,LoadSide))
        {
            if(!HadLoad)
            {
                Board=Hollow=Collar=Skim=Flue={};Slide=Lift=Roll=Cold=Dry={};
                Contact=0;Tick=Grain=0.f;
            }
            Drawer(Air.Basket,Dt,HadLoad);
        }
        Life=9600; // Conversely, never sustain a stale pose beyond 200 ms.
    }
    FPair Next()
    {
        Unpainted=0.;
        if(Life && !--Life)Leave();
        if(!(Fan.Present || Load.Present || Fan.Left || Load.Left))return {};
        const auto A=Fan.Place(Fan.Present?Breath():0.f);
        const auto B=Load.Place(Load.Present?Timber():0.f);
        return {A.L+B.L,A.R+B.R};
    }
};
}
