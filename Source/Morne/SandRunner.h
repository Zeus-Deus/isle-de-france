#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "SandFooting.h"

namespace Lemuria
{
// One resident, local +X travel, +Y face. World metres, radians, seconds.
class FSandRunner
{
public:
    static constexpr double HomeX=-4.81, HomeY=1.96, Step=1./240.;
    double X=HomeX,Y=HomeY,Yaw=0.,Age=0.;
    double Breath=0.,Alert=0.,Rake=0.,Grip=0.;
    // Toe deltas in primitive-space mm; Contact in world metres. Body heave
    // is in the rig, never in the root. Anchor is the centre of the vault.
    struct FPoint { double X,Y,Z; };
    FPoint Toe[8]{},Contact[8]{},Anchor{};
    double Z=0.,Pitch=0.,Roll=0.,Cycle=0.,Heave=0.;
    static double Height(double U,double V) { return StrandHeight(U,V); }
    FSandRunner() { Support(0.,0.,0.); }
    // Mouth zone only, not a visibility/culling instruction. Keep the
    // component present, including at the back under the arch.
    bool Covered() const { return X<HomeX+.161; }

    void Tick(double Dt,double WalkerX,double WalkerY)
    {
        // A draw can span zero or several solver steps. Even a rejected
        // tick must invalidate the previous draw rather than replay it.
        ++TickSerial;
        TickDt=0.;
        if(!std::isfinite(Dt) || Dt<=0. || !std::isfinite(WalkerX) || !std::isfinite(WalkerY)) return;
        TickStartAge=Age;
        Dt=std::min(.15,Dt);
        const double Px=std::clamp(WalkerX,-100.,100.),Py=std::clamp(WalkerY,-100.,100.);
        if(!History || std::hypot(Px-LastX,Py-LastY)>Dt*4.)
        {
            History=true;LastX=Px;LastY=Py;VX=0.;VY=0.;
        }
        Accum+=Dt;
        while(Accum+1.e-11>=Step)
        {
            Accum-=Step;
            const double Mix=std::clamp(1.-Accum/Dt,0.,1.);
            VX+=.09*((Px-LastX)/Dt-VX);VY+=.09*((Py-LastY)/Dt-VY);
            Sense(LastX+(Px-LastX)*Mix,LastY+(Py-LastY)*Mix);
            const double U=X,V=Y,A=Yaw;
            Advance();
            Support(X-U,Y-V,Yaw-A);
        }
        LastX=Px;LastY=Py;
        TickEndAge=Age;TickDt=Dt;
    }

private:
    friend struct FSandWatch;
    std::uint64_t TickSerial=0;
    double TickDt=0.,TickStartAge=0.,TickEndAge=0.;

    enum class EMode { Den,Peek,Search,Sift,Return,Enter };
    EMode Mode=EMode::Den;
    double Accum=0.,Timer=1.48,GoalX=HomeX,GoalY=HomeY,Speed=0.,Tempo=0.,Work=0.;
    std::uint32_t Seed=17391;
    int Stops=0,Leading=1;
    static constexpr double Tau=6.283185307179586, Lip=HomeX+.254;

    double Draw()
    {
        Seed=1664525u*Seed+1013904223u;
        return double(Seed>>8)*(1./16777216.);
    }
    static double Ease(double V)
    {
        const double U=std::clamp(V,0.,1.);
        return U*U*(3.-2.*U);
    }
    void Seek(EMode Next,double Tx,double Ty,double Pace)
    {
        Mode=Next;GoalX=Tx;GoalY=Ty;Tempo=Pace;
    }
    void Forage()
    {
        // Sample a new patch, not a patrol spline. Avoid a backwards shuffle
        // for the first sortie and very short hops between successive rakes.
        double Tx=Lip+.07+.95*Draw();
        if(std::abs(Tx-X)<.175) Tx=X+(X<Lip+.54?.26:-.26);
        const double Span=std::min(.238,.68*std::abs(Tx-X));
        const double Ty=std::clamp(Y+Span*(2.*Draw()-1.)+.2*(1.835-Y),1.585,2.073);
        Seek(EMode::Search,Tx,std::min(Ty,HomeY+.49*(Tx-Lip)),.121+.127*Draw());
    }
    bool Travel()
    {
        const double Dx=GoalX-X,Dy=GoalY-Y,Distance=std::hypot(Dx,Dy);
        const double Heading=Distance<1.e-7?Yaw:std::atan2(Dy*(Dx<0.?-1.:1.),std::abs(Dx));
        const double Turn=std::clamp(Heading-Yaw,-Step*3.1,Step*3.1);
        // If a planted fan still points along the old escape vector, wait
        // for its recovery rather than projecting the toes past full reach.
        const auto& Fan=Base[1-Free];
        if(std::hypot(X-Fan.X,Y-Fan.Y)+.056*std::abs(Yaw-Fan.A)>.022 &&
           (Dx*(X-Fan.X)+Dy*(Y-Fan.Y)>0. || Turn*(Yaw-Fan.A)>0.)) return false;
        Yaw+=Turn;
        // Brake on a change of leading side before loading the old trailing
        // feet. An instant velocity reversal can wrench a planted knee apart.
        const int Side=Dx<0.?-1:1;
        if(Side!=Leading) { Speed=0.;Leading=Side; }
        const double Desired=std::min(Tempo,std::sqrt(4.*Distance))*Ease(1.-std::abs(Heading-Yaw)/.62);
        Speed+=std::clamp(Desired-Speed,-3.*Step,2.6*Step);
        if(Distance<=Speed*Step+1.e-7)
        {
            X=GoalX;Y=GoalY;Speed=0.;return true;
        }
        X+=Dx*(Speed*Step/Distance);Y+=Dy*(Speed*Step/Distance);
        return false;
    }
    // Alternate tetrapods. Capture actual world footprints including during
    // pivots, not a velocity multiplied by the current animation phase.
    struct FFan { double X=HomeX,Y=HomeY,A=0.; };
    FFan Base[2],From[2];
    double Swing=0.,Settle=0.,Lift=0.,DX=0.,DY=0.,DA=0.;
    int Free=0;
    void Support(double Tx,double Ty,double Turn)
    {
        const double Path=std::hypot(Tx,Ty)+.056*std::abs(Turn);
        const auto& Planted=Base[1-Free];
        const double Lag=std::hypot(X-Planted.X,Y-Planted.Y)+.056*std::abs(Yaw-Planted.A);
        // Open out the stride before increasing frequency. Only rush the
        // recovery if an acceleration/pivot is stretching the stance fan.
        const double Stride=.055+.026*Ease((Path/Step-.25)/.29);
        const double Hertz=std::max(3.,Path/(Step*Stride));
        const double Cadence=Hertz*(1.+1.2*Ease((Lag-.017)/.006));
        const double Q=.264/(Step*Hertz);
        DX+=.31*(Tx*Q-DX);DY+=.31*(Ty*Q-DY);DA+=.31*(Turn*Q-DA);
        if(Path>0. && Settle<=0. && Swing==0.)
        {
            // Launch with a short gathering half-step, not a fully extended trailing leg.
            Swing=.36;From[Free]=Base[Free];Lift=0.;
        }
        if(Path>0.) Settle=.39;
        if(Settle>0. || Swing>0.)
        {
            if(Swing==0.)
            {
                From[Free]=Base[Free];
                Lift=std::clamp(Path/Step*17.,1.4,6.);
            }
            if(Path>0.) Lift+=.24*(std::clamp(Path/Step*17.,1.4,6.)-Lift);
            Settle-=Step;
            Swing=std::min(1.,Swing+2.*Step*Cadence);
            const auto& R=From[Free];
            const double S=Ease(Swing),Ahead=Settle>.16?1.:0.;
            Base[Free]={R.X+S*(X+Ahead*DX-R.X),R.Y+S*(Y+Ahead*DY-R.Y),R.A+S*(Yaw+Ahead*DA-R.A)};
            if(Swing==1.) { Swing=0.;Free^=1; }
        }
        Cycle=.5*(Free+Swing);
        const double Bounce=std::sin(3.141592653589793*Swing);
        Heave=.18*std::sin(Breath)-.6*Rake+.83*Alert+Lift*.178*Bounce*Bounce;
        Z=Height(X,Y);
        const double Gx=(Height(X+.032,Y)-Height(X-.032,Y))/.064;
        const double Gy=(Height(X,Y+.032)-Height(X,Y-.032))/.064;
        const double C=std::cos(Yaw),S=std::sin(Yaw);
        Pitch=std::atan(Gx*C+Gy*S);
        const double Cp=std::cos(Pitch),Sp=std::sin(Pitch);
        Roll=std::atan((Gx*S-Gy*C)*Cp);
        const double Cr=std::cos(Roll),Sr=std::sin(Roll);
        const double D=.001*(22.+Heave);
        Anchor={X-D*(C*Sp*Cr+S*Sr),Y+D*(C*Sr-S*Sp*Cr),Z+D*Cp*Cr};
        constexpr double Width[]={41.,53.,50.,35.},Row[]={25.,6.,-16.,-34.};
        for(int J=0;J<8;++J)
        {
            const int Group=(J%2)^(J/4);
            const auto& F=Base[Group];
            const double U=Width[J%4]*(J<4?-1.:1.),V=Row[J%4];
            const double A=F.X+.001*(std::cos(F.A)*U-std::sin(F.A)*V);
            const double B=F.Y+.001*(std::sin(F.A)*U+std::cos(F.A)*V);
            const double H=Height(A,B)+(Group==Free?.001*Lift*Bounce*Bounce:0.);
            Contact[J]={A,B,H};
            const double Along=1000.*((A-X)*C+(B-Y)*S),Side=1000.*((B-Y)*C-(A-X)*S);
            const double Up=1000.*(H-Z),Normal=Up*Cp-Along*Sp;
            Toe[J]={Along*Cp+Up*Sp-U,Side*Cr-Normal*Sr-V,Normal*Cr+Side*Sr};
        }
    }
    bool History=false,Blocked=false;
    double LastX=0.,LastY=0.,VX=0.,VY=0.,Alarm=0.,Watch=0.;
    void Sense(double Px,double Py)
    {
        const double Dx=X-Px,Dy=Y-Py,Range=std::hypot(Dx,Dy);
        const double Closing=(VX*Dx+VY*Dy)/std::max(.01,Range);
        const double SpeedCue=std::hypot(VX,VY);
        const bool Startle=Range<.57 || (SpeedCue>.18 && Range<.85+.9*std::max(0.,Closing)+.13*SpeedCue);
        const bool AtDen=std::hypot(Px-HomeX,Py-HomeY)<.65;
        Watch=Startle?1.:std::max(0.,Watch-Step*.4);
        Alarm=Startle || (Covered() && AtDen)?3.15:std::max(0.,Alarm-Step);
        Alert+=std::clamp(Watch-Alert,-Step,Step*9.);
        Blocked=false;
        if(Mode==EMode::Den)
        {
            if(Alarm>0. || std::hypot(Px-Lip,Py-HomeY)<.68) Timer=std::max(Timer,.38);
            return;
        }
        if(Alarm>0. && Mode!=EMode::Enter && Mode!=EMode::Return)
        {
            Replan=0.;
            if(X<=Lip) Seek(EMode::Enter,HomeX,HomeY,.51);
            else Seek(EMode::Return,Lip,HomeY,.56);
        }
        if(Mode==EMode::Enter || Mode==EMode::Return)
        {
            Rake=std::max(0.,Rake-Step*10.);Grip=std::max(0.,Grip-Step*8.);
            if(Mode==EMode::Enter) return;
            if(Alarm>0.) Tempo=.56;
            Replan-=Step;
            if(Replan<=0.)
            {
                Replan=.107;
                Avoid(Px,Py);
            }
            Blocked=GoalX!=Lip && std::hypot(GoalX-X,GoalY-Y)<.00001;
            if(Blocked) Speed=0.;
        }
    }
    double Replan=0.;
    void Avoid(double Px,double Py)
    {
        // A faster walker can cut across the short way home. Estimate closest
        // approach on the next few strides, including the cost of a pivot.
        const auto Margin=[&](double U,double V)
        {
            const double Dx=U-X,Dy=V-Y,D=std::hypot(Dx,Dy);
            const double A=std::atan2(Dx<0.?-Dy:Dy,std::abs(Dx));
            const double Delay=std::max(0.,std::abs(A-Yaw)-.28)/3.1+.5*std::max(0.,Tempo-Speed)/2.6;
            double Best=.43;
            for(int J=1;J<=26;++J)
            {
                const double T=J*.084;
                const double F=std::clamp((T-Delay)*Tempo/std::max(.0001,D),0.,1.);
                Best=std::min(Best,std::hypot(X+Dx*F-Px-T*VX,Y+Dy*F-Py-T*VY));
            }
            return Best;
        };
        double Best=Margin(Lip,HomeY);
        if(Best>.362) { GoalX=Lip;GoalY=HomeY;return; }
        double U=Lip,V=HomeY;
        const auto Consider=[&](double Tx,double Ty,double Bias)
        {
            const double Score=Margin(Tx,Ty)+Bias;
            if(Score>Best) { U=Tx;V=Ty;Best=Score; }
        };
        if(GoalX!=Lip) Consider(GoalX,GoalY,.023);
        Consider(X,Y,.008);
        for(int I=-4;I<=4;++I)
        {
            const double Tx=std::clamp(X+.135*I,Lip+.029,HomeX+1.315);
            Consider(Tx,1.56,-.012);
            // The stranded fork lies inland of the mouth. The whole allowed
            // patch is convex, including the oblique clearance line past it.
            Consider(Tx,std::min(2.095,HomeY+.49*(Tx-Lip)),-.012);
        }
        GoalX=U;GoalY=V;
    }
    void Advance()
    {
        Age+=Step;
        Breath=std::fmod(Breath+Step*(3.28+.57*std::sin(Breath*.5)),Tau*2.);
        Timer-=Step;
        switch(Mode)
        {
        case EMode::Den:
            if(Timer<=0.) { Seek(EMode::Peek,Lip,HomeY,.16);Timer=2.1+.94*Draw(); }
            break;
        case EMode::Peek:
            if(Travel() && Timer<=0.) { Stops=2+int(4.*Draw());Forage(); }
            break;
        case EMode::Search:
            if(Travel())
            {
                Mode=EMode::Sift;Timer=1.38+2.06*Draw();Work=-.24-.55*Draw();
            }
            break;
        case EMode::Sift:
        {
            Work+=Step;
            const double U=std::fmod(std::max(Work,0.),.91);
            Rake=Ease(U/.31)*Ease((.63-U)/.21)*Ease(Timer/.23);
            Grip=Ease((U-.31)/.11)*Ease((.86-U)/.1)*Ease(Timer/.23);
            if(Timer<=0.)
            {
                Replan=0.;
                if(--Stops>0) Forage(); else Seek(EMode::Return,Lip,HomeY,.31);
            }
            break;
        }
        case EMode::Return:
            if(!Blocked && Travel() && GoalX==Lip && GoalY==HomeY) Seek(EMode::Enter,HomeX,HomeY,Alarm>0.?.48:.24);
            break;
        case EMode::Enter:
            if(Travel()) { Mode=EMode::Den;Timer=2.4+4.3*Draw(); }
            break;
        }
    }
};
}
