#pragma once
#include "FilterRun.h"
#define LEMURIA_PORTAGE 1
#define LEMURIA_PORTAGE_SEAT 1

namespace Lemuria
{
// One clay screen, two supports. Age follows the hands, not the work
// clock. A hand leaving before the transfer undoes only its own stroke.
class FPortage
{
public:
    enum class EAct : std::uint8_t { None, Take, Return, Fit };
    struct FView
    {
        double X=0.,Y=0.,Z=0.,Yaw=0.,Dot=0.; // feet in plan, dry eye height, body yaw, sight
        bool Dry=false,Still=false,Clear=false,Free=false;
    };
    struct FFit {double Left=-1.,Right=-1.,Seat=-1.;}; // installed gaps in mm
    struct FEvent {bool Transferred=false,Fitted=false;};
    struct FGrip {int Shape=0;double Outside=84.;};
    struct FPose
    {
        double Reach=0.,Lift=0.,Travel=0.;
        FGrip Hand[2];
    };
    struct FPoint {double X,Y,Z;};
    static constexpr FPoint Shelf{105.68,.12,1.34},Hearth{106.,-8.86,-2.50};
    static constexpr double Arrive=.41,Contact=Arrive+.484,Clear=Contact+.32,End=Clear+.47;
    static bool Facing(const FView& V,bool Below)
    {
        const auto Seat=Below?Hearth:Shelf;
        const double Back=Seat.X-V.X;
        return V.Dry && V.Clear && V.Dot>.936 && V.Dot<=1.00001 &&
               Back>=.496 && Back<=.595 && std::abs(V.Y-Seat.Y)<=.091 &&
               std::abs(V.Z-Seat.Z-.6)<.066 && std::abs(V.Yaw)<15.;
    }
    static bool At(const FView& V,bool Below){return V.Still && V.Free && Facing(V,Below);}
    bool Full() const {return Loaded;}
    bool Busy() const {return Task!=EAct::None;}
    bool Occupied() const {return Busy() || Full();}
    // Both seats stay mounted. Looking at the empty cradle cannot reveal
    // the screen, its height or an old grip downstairs (and vice versa).
    bool Local(const FFilterRun& Run,const FView& V) const
    {
        return Occupied() || ((Run.Fitted() || Run.Offered()) && Facing(V,Run.Fitted()));
    }
    bool AtHearth() const {return Task==EAct::Fit;}
    EAct Action() const {return Task;}
    EAct Offer(const FFilterRun& Run,const FView& V) const
    {
        if(Busy() || Run.Fitted() || Run.InHand()!=Loaded)return EAct::None;
        if(Loaded && At(V,true))return EAct::Fit;
        if(!At(V,false))return EAct::None;
        return Loaded?EAct::Return:Run.Offered()?EAct::Take:EAct::None;
    }
    bool Begin(const FFilterRun& Run,const FView& V)
    {
        const EAct Next=Offer(Run,V);
        if(Next==EAct::None)return false;
        Task=Next;Age=Loaded?End:0.;Changed=Reversing=false;return true;
    }
    void Cancel(){if(Busy() && !Changed)Reversing=true;}
    static FGrip Grip(double Time)
    {
        // Sample the same right wrist curve as the articulated skins. The
        // thumb goes round the lip last. Mirror once at the left wrist.
        constexpr double T[]={0.,.145,.216,.290,.360,.460};
        constexpr double D[]={84.,28.,18.,5.,0.,0.};
        constexpr double S[]={0.,-220.,-166.,-112.,0.,0.};
        if(!(Time>0.))return {};
        if(Time>=T[4])return {4,0.};
        int I=0;while(Time>=T[I+1])++I;
        const double H=T[I+1]-T[I],U=(Time-T[I])/H;
        return {I,D[I]+(D[I+1]-D[I])*Ease(U)+H*U*(1.-U)*((1.-U)*S[I]-U*S[I+1])};
    }
    static FPose Sample(double T)
    {
        return {Ease(T/Arrive),Ease((T-Contact)/(Clear-Contact)),Ease((T-Clear)/(End-Clear)),
                {Grip(T-Arrive-.024),Grip(T-Arrive)}};
    }
    FPose Pose() const {return Sample(Busy()?Age:Loaded?End:0.);}
    FEvent Tick(FFilterRun& Run,double Dt,const FView& V,const FFit& Fit)
    {
        FEvent E;
        if(!Busy() || !std::isfinite(Dt) || !(Dt>0.))return E;
        const bool Taking=Task==EAct::Take;
        if(!Changed && !Reversing)
        {
            if(Dt>.10 || !At(V,AtHearth()) || (Taking?!Run.Offered():!Run.InHand()))Cancel();
            // Clamp at contact for a complete draw. Do not assume the
            // wrist, tray, or either rail got where the solver asked.
            else if(Age==Contact)
            {
                const bool Both=Fit.Left>=0. && Fit.Left<=.65 && Fit.Right>=0. && Fit.Right<=.65;
                if(Both && Fit.Seat>=0. && Fit.Seat<=.25 &&
                   (Taking?Run.Borrow():AtHearth()?Run.Fit():Run.GiveBack()))
                {
                    Loaded=Taking;Changed=E.Transferred=true;E.Fitted=AtHearth();
                }
                else Cancel();
            }
        }
        const double Step=std::min(Dt,.10);
        if(Taking!=Reversing)Age=std::min(Changed || Reversing?End:Contact,Age+Step);
        else Age=std::max(Changed || Reversing?0.:Contact,Age-Step);
        if(Age==0. || Age==End)Task=EAct::None;
        return E;
    }
private:
    static double Ease(double T){T=std::clamp(T,0.,1.);return T*T*(3.-2.*T);}
    EAct Task=EAct::None;
    bool Loaded=false,Changed=false,Reversing=false;
    double Age=0.;
};
}
