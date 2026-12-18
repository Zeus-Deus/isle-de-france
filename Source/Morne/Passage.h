#pragma once
#include "PilotChart.h"
#include "LaunchHull.h"
#include "Cleaning.h"
#include "Weir.h"

namespace Lemuria
{
// In-world run card. Optional steering uses throttle and tiller, never a
// transform. Leave the line anywhere; on resuming, reacquire the nearest leg.
struct FPassage
{
    static constexpr double CutX=-445.,CutY=-761.,HomeX=FLaunchHull::MoorX,HomeY=FLaunchHull::MoorY;
    struct FMark {double X,Y,Speed;};
    // Enter the notch from its western side, not across the high coral head.
    static constexpr FMark Out[]={{HomeX,HomeY,0.},{36.,-24.,3.0},{34.,-33.,3.2},{16.,-66.,4.0},
        {7.,-112.,6.3},{-23.,-132.,7.6},{-185.,-360.,9.2},{-321.,-514.,9.2},{-422.,-580.,6.9},
        {-454.,-627.,4.8},{-462.,-686.,7.8},{CutX,CutY,0.}};
    static constexpr FMark Back[]={{CutX,CutY,0.},{-454.,-680.,6.6},{-459.,-633.,8.1},
        {-430.,-575.,6.3},{-325.,-516.,8.5},{-169.,-346.,9.2},{-14.,-145.,8.8},
        {34.,-76.,5.6},{53.,-52.,4.8},{57.,-34.,3.6},{49.,-18.,2.2},{HomeX,HomeY,0.}};
    bool Guided=false,Outbound=true,Struck=false,Shallow=false,Cleaning=false,Sounding=false;
    int Leg=1;
    double CurrentX=0.,CurrentY=0.,Bearing=0.,TargetSpeed=0.,Depth=0.;
    static double Unit(double X){return std::clamp(X,0.,1.);}
    static double Turn(double A){return std::remainder(A,6.283185307179586);}
    int Last() const
    {
        if(Sounding)return 1;
        if(Cleaning)return Outbound?8:3;
        return int(Outbound?sizeof(Out)/sizeof(FMark):sizeof(Back)/sizeof(FMark))-1;
    }
    const FMark* Marks() const {return Outbound?Out:Back;}
    FMark Mark(int I) const
    {
        if(Sounding)return I==0?FMark{CutX,CutY,4.35}:FMark{FWeir::Berth().X,FWeir::Berth().Y,0.};
        return Cleaning && I==Last()?FMark{FCleaning::MoorX,FCleaning::MoorY,0.}:Marks()[I];
    }
    static double Range(const FLaunchHull& H,const FMark& M){return std::hypot(H.X-M.X,H.Y-M.Y);}
    int Nearest(const FLaunchHull& H) const
    {
        double Best=1.e10;
        int Goal=1;
        for(int I=1;I<=Last();++I)
        {
            const auto A=Mark(I-1),B=Mark(I);
            const double X=B.X-A.X,Y=B.Y-A.Y;
            const double T=Unit(((H.X-A.X)*X+(H.Y-A.Y)*Y)/(X*X+Y*Y));
            const double Gap=std::hypot(A.X+T*X-H.X,A.Y+T*Y-H.Y);
            if(Gap<Best){Best=Gap;Goal=I;}
        }
        return Goal;
    }
    void Follow(const FLaunchHull& H,bool Seaward,bool StopAtReef=false)
    {
        Sounding=false;Cleaning=StopAtReef;Outbound=Seaward;Guided=true;Leg=Nearest(H);
        Review=Ordered=Rudder=0.;BankPilot=Seaward && H.Y> -47.;
    }
    void Station(const FLaunchHull& H){Follow(H,H.Y>FCleaning::ReefY,true);}
    // Deliberate second leg along the return, not a detour in the marked
    // channel. Permit an interrupted crossing to be picked up mid-water.
    bool Sound(const FLaunchHull& H)
    {
        const auto B=FWeir::Berth();
        const double X=B.X-CutX,Y=B.Y-CutY;
        const double T=Unit(((H.X-CutX)*X+(H.Y-CutY)*Y)/(X*X+Y*Y));
        if(std::hypot(H.X-CutX-T*X,H.Y-CutY-T*Y)>17. || std::hypot(H.X-B.X,H.Y-B.Y)<3.)return false;
        Follow(H,true);Sounding=true;Leg=1;return true;
    }
    void Cancel(){Guided=false;BankPilot=false;Cleaning=Sounding=false;}
    // Project the whole chine, stem and the turning leg onto the chart;
    // the centre sounder alone misses the skeg on cross-slope approaches.
    static double Clearance(const FLaunchHull& H,const FPilotChart& C)
    {
        const double A=std::cos(H.Yaw),B=std::sin(H.Yaw);
        const auto Gap=[&](double X,double Y,double Z)
        {
            return C.Depth(H.X+A*X-B*Y,H.Y+B*X+A*Y)+Z+H.Z+H.Pitch*X+H.Roll*Y;
        };
        const double Steer=-.31*H.Wheel;
        // The reef boat has the short unit. The skeg is 127 mm higher
        // than on the long survey leg; the kingpin remains in its bearing.
        double Bottom=Gap(-1.903-.396*std::cos(Steer),-.396*std::sin(Steer),-.504);
        for(int J=0;J<12;J+=2)
        {
            const auto& R=FLaunchHull::Section[J];
            const double X=.375*J-1.5625;
            Bottom=std::min(Bottom,Gap(X,0.,R.Keel));
            for(int Side:{-1,1})Bottom=std::min(Bottom,Gap(X,Side*.75*R.Beam,R.Chine-.05));
        }
        return Bottom;
    }
    void Pilot(const FLaunchHull& H,double& Power,double& Helm)
    {
        const int End=Last();
        while(Leg<End)
        {
            const auto B=Mark(Leg),A=Mark(Leg-1);
            if(Range(H,B)>std::max(2.1,1.58*H.Surge) && (B.X-H.X)*(B.X-A.X)+(B.Y-H.Y)*(B.Y-A.Y)>0.)break;
            ++Leg;
        }
        const auto To=Mark(Leg);const double D=Range(H,To);
        const double Err=Turn(std::atan2(To.Y-H.Y,To.X-H.X)-H.Yaw);
        const double Slip=std::atan2(H.Sway+CurrentY*std::cos(H.Yaw)-CurrentX*std::sin(H.Yaw),std::max(1.7,H.Surge));
        Bearing=Turn(Err-Slip);
        const double Limit=Leg!=End?To.Speed:std::min(Mark(End-1).Speed,std::sqrt(std::max(0.,2.1*(D-.65))));
        TargetSpeed=std::min(Limit,2.2+7.25*Unit(1.-std::abs(Err)*.85));
        if(Leg==End && D<(Outbound?2.45:1.55))
        {
            TargetSpeed=0.;if(std::abs(H.Surge)<.35){Cancel();Power=0.;Helm=0.;return;}
        }
        const double V=TargetSpeed;
        const double Cruise=V*(224.+17.8*V)/(4640.*(1.-.025*V));
        Power=std::clamp(Cruise+(V-H.Surge)*(V<H.Surge?.72:.24),-1.,1.);
        Helm=std::clamp((Bearing-H.YawRate*.83)*2.65,-1.,1.);
        if(Power<0.)Helm*=.18;
    }
    // A tiller cannot spin a skiff about the sounder. Near the coast, when
    // resuming off course, evaluate short helm and reverse manoeuvres with
    // the same force model. Score the skeg's turning circle as well as range.
    double Review=0.,Ordered=0.,Rudder=0.;
    bool BankPilot=false;
    static double Margin(const FLaunchHull& H,const FPilotChart& Chart)
    {
        const double A=std::cos(H.Yaw),B=std::sin(H.Yaw);
        const double Skeg=Chart.Depth(H.X-2.299*A,H.Y-2.299*B)-.504;
        return std::min(Skeg,std::min(Chart.Depth(H.X,H.Y)-.229,Chart.Depth(H.X+1.81*A,H.Y+1.81*B)-.146));
    }
    // Aim down the fairway, not at a point the prediction can overshoot.
    // Come west of the bank and keep the stern west of the outer ledge.
    static double Progress(const FLaunchHull& Boat)
    {
        const double South=-Boat.Y;
        const double Middle=26.-7.*Unit((South-25.)/18.);
        const double Offset=Boat.X-Middle;
        const double Heading=std::atan2(-6.-std::max(0.,14.-South),-Offset);
        // Do not run out of turning room against the western shoal.
        const double West=std::max(0.,-Offset-3.);
        // Keep turning room behind the transom until the leg leaves
        // the inshore fringe. A bow turn alone can undo that headway.
        const double Stern=South+2.299*std::sin(Boat.Yaw);
        return South-2.*std::max(0.,11.-Stern)-1.4*std::hypot(4.,Offset)
            +8.*std::cos(Heading-Boat.Yaw-.5*Boat.YawRate)-2.*West;
    }
    static double Demand(double Speed,double Surge)
    {
        return std::clamp(.069*Speed+.62*(Speed-Surge),-1.,.51);
    }
    // Forecast against mean water, not a single wave held for the whole
    // manoeuvre. These are copies; the live clearance still uses wave pose.
    static double Room(const FLaunchHull& Boat,const FPilotChart& Chart)
    {
        return std::min(Margin(Boat,Chart),Clearance(Boat,Chart));
    }
    void Steer(const FLaunchHull& H,const FPilotChart& Chart,double Dt,double& Power,double& Helm)
    {
        // End bank speed control at the inner edge. Keep steering until
        // the stern too has passed the ledge, under the normal depth cap.
        if(H.Y< -47.)BankPilot=false;
        if(!Guided || !Outbound || H.Y< -56.)return;
        Review-=Dt;
        if(Review<=0.)
        {
            // Score 2 s of the proposed order, then 2.5 s of possible
            // exits. Sample the first, committed part more densely.
            constexpr double Reserve=.195;
            struct FRun {double Cost,Room;};
            const auto Advance=[&](FLaunchHull& Boat,double V,double Wheel,int Steps,double Interval)
            {
                double Cost=0.,Minimum=1.;
                for(int I=0;I<Steps;++I)
                {
                    Boat.Drive(Interval,Demand(V,Boat.Surge),Wheel,CurrentX,CurrentY);
                    // Reserve for troughs and trim at each clearance probe and
                    // at the actual steered skeg as well as the fixed stop probe.
                    const double Gap=Room(Boat,Chart);
                    Minimum=std::min(Minimum,Gap);
                    Cost+=Interval*(std::max(0.,.27-Gap)*10.+std::max(0.,Reserve-Gap)*200.);
                    if(Gap<.17)Cost+=(.18-Gap)*250.;
                }
                return FRun{Cost+std::max(0.,.23-Minimum)*145.,std::min(Reserve,Minimum)};
            };
            // Rank available room up to the reserve before scoring
            // progress. A promising exit cannot justify hitting the bank
            // on the way in. If boxed in, prefer the least loss.
            double Best=-1.e6,BestRoom=-1.e6;
            const double LastHelm=Rudder,LastOrder=Ordered;
            for(double Speed:{-2.,1.4,3.8})for(double Wheel:{-1.,-.5,0.,.5,1.})
            {
                FLaunchHull Pivot=H;
                Pivot.Roll=Pivot.Pitch=Pivot.Z=0.;
                const FRun First=Advance(Pivot,Speed,Wheel,40,.05);
                if(First.Room<BestRoom)continue;
                // On changing gear, the outboard's steering torque reverses.
                // Prefer a counterhelm so repeated shunts add up to a turn.
                const double Match=Speed*LastOrder<0.?-LastHelm:LastHelm;
                const double Early=.35*Progress(Pivot)-First.Cost
                    -.65*std::abs(Wheel-Match)-.15*std::abs(Speed-LastOrder);
                for(double ExitHelm:{-1.,0.,1.})
                {
                    FLaunchHull Try=Pivot;
                    const double Cost=Advance(Try,3.8,ExitHelm,25,.1).Cost;
                    const double Score=Early+Progress(Try)-.8*Cost;
                    if(First.Room>BestRoom || Score>Best)
                    {
                        BestRoom=First.Room;Best=Score;Rudder=Wheel;Ordered=Speed;
                    }
                }
            }
            // A change of gear spends much of the first second arresting
            // way. Let the thrust take effect before reversing it again.
            Review=Ordered<0.?1.4:(H.Surge<2.?1.:.65);
        }
        Power=Demand(Ordered,H.Surge);Helm=Rudder;
    }
    // A handover can start with the wheel hard over and the leg already
    // trapped. On a powered approach, test the braking run *before* that
    // happens. Leave the helm, coasting and backing off to the driver.
    void CheckApproach(const FLaunchHull& H,const FPilotChart& Chart,double& Power,double Helm) const
    {
        if(Power<=0. || H.Surge<-.15 || H.Y< -56.)return;
        FLaunchHull Coast=H;
        Coast.Roll=Coast.Pitch=Coast.Z=0.;
        const double Here=Room(Coast,Chart);
        // Include the tail of the turn: even after cutting thrust a
        // loaded bow takes another two seconds to lose its headway.
        constexpr int Samples=40;
        for(int I=0;I<Samples;++I)
        {
            Coast.Drive(.06,I<5?std::min(.4,Power):-Unit(Coast.Surge*.8),Helm,CurrentX,CurrentY);
            // Below the quarter-metre reserve, allow a slow departure
            // that gains 5 mm without first losing more than 2 mm.
            const double Gap=Room(Coast,Chart);
            if(Gap<std::min(.25,Here+(I+1==Samples?.005:-.002)))
            {
                Power=-Unit(H.Surge*.8);
                return;
            }
        }
    }
    void Step(FLaunchHull& H,const FPilotChart& Chart,double Dt,double Time,double Power,double Helm)
    {
        if(Dt<=0.)return;
        Depth=Chart.Depth(H.X,H.Y);Struck=false;
        const double Stream=Unit((Depth-.82)/2.7);
        CurrentX=Stream*(.102+.067*std::sin(.003*H.Y+Time*.019));
        CurrentY=Stream*(-.065+.053*std::sin(.018*H.X+.013*Time));
        if(Guided){Pilot(H,Power,Helm);Steer(H,Chart,Dt,Power,Helm);}
        else Bearing=Turn(std::atan2((Outbound?CutY:HomeY)-H.Y,(Outbound?CutX:HomeX)-H.X)-H.Yaw);
        if(!Guided)CheckApproach(H,Chart,Power,Helm);
        // Anticipate the braking run in the current direction of travel.
        // In shallow water enter displacement speed before the skeg arrives.
        const double A=std::cos(H.Yaw),B=std::sin(H.Yaw),Speed=std::abs(H.Surge);
        const double Sign=H.Surge<-.14 || (Speed<.14 && Power<0.)?-1.:1.;
        double Safe=10.4;
        for(int I=0;I<=18;++I)
        {
            const double Travel=(.8+Speed*Speed*.26)*I/18.;
            const double X=-2.299+Sign*Travel;
            const double Water=Chart.Depth(H.X+A*X,H.Y+B*X);
            const double Cap=std::clamp((Water-.668)*13.7,0.,10.4);
            Safe=std::min(Safe,std::sqrt(Cap*Cap+2.5*Travel));
        }
        // A depth cap based only on the present column would also kill
        // reverse when nosed against a shoal. Allow idle thrust *away*
        // from the bar, still subject to the swept clearance check below.
        if(Safe<1.1 && Sign*Power>0.)
        {
            const auto Beneath=[&](double X){return Chart.Depth(H.X+A*X,H.Y+B*X);};
            if(Beneath(-2.299+.60*Sign)>Beneath(-2.299)+.008)Safe=1.1;
        }
        if(!Guided)
        {
            for(int I=0;I<18;++I)
            {
                const double Travel=(1.03+Speed*Speed*.435)*I/17.;
                const double D=Travel*Sign;
                const double Well=std::min(Chart.Depth(H.X+A*D,H.Y+B*D)-.49,Chart.Depth(H.X+A*(D-2.299),H.Y+B*(D-2.299))-.698);
                const double Cap=std::clamp(Well*17.,0.,8.);
                Safe=std::min(Safe,std::sqrt(Cap*Cap+1.64*Travel));
            }
            if(Safe<1.6 && Sign*Power>0.)
            {
                auto Escape=H;Escape.X+=.48*A*Sign;Escape.Y+=.48*B*Sign;
                if(Margin(Escape,Chart)>Margin(H,Chart)+.001)Safe=1.6;
            }
        }
        if(BankPilot)Safe=4.1;
        else if(!Guided && H.Y> -53.)Safe=std::min(Safe,2.1+.055*std::max(0.,-H.Y-11.));
        Shallow=Safe<4.;
        if(Sign*Power>=0.)Power=Sign*std::min(Sign*Power,std::max(0.,Safe*.074+(Safe-Speed)*.25));
        if(Speed>Safe+.24)Power=-Sign*std::min(1.,(Speed-Safe)*.71);
        FLaunchHull Trial=H;Trial.Drive(Dt,Power,Helm,CurrentX,CurrentY);
        if(H.Y> -63. && Margin(Trial,Chart)<.155 && Margin(Trial,Chart)<Margin(H,Chart))
        {
            H.Surge=H.Sway=H.YawRate=H.Throttle=0.;Shallow=true;
        }
        else if(Clearance(Trial,Chart)>.022 || Clearance(Trial,Chart)>Clearance(H,Chart))H=Trial;
        else
        {
            H.Surge=H.Sway=H.YawRate=H.Throttle=0.;Struck=true;
        }
    }
};
}
