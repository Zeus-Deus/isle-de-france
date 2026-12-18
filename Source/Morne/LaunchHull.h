#pragma once
#include <cmath>
#include <algorithm>
#define MORNE_LAUNCH_HELM 1

namespace Lemuria
{
// Reduced-order survey launch. Metres, seconds, radians; positive pitch raises
// the bow and positive heel raises starboard (negate for UE's roll angle).
// Not a real vessel specification. The water sampler is shared with the swimmer.
struct FLaunchHull
{
    // Half-chine widths and keel/chine elevations of the actual mould, at
    // 375 mm intervals. The stem above the waterline supplies no buoyancy.
    struct FSection { double Beam,Keel,Chine; };
    static constexpr FSection Section[]={{.82959,-.22143,-.03958},{.85470,-.22651,-.03999},
        {.87254,-.22791,-.03952},{.88504,-.22871,-.03773},{.88981,-.22900,-.03510},
        {.88627,-.22655,-.03036},{.87483,-.22032,-.02230},{.84971,-.21083,-.01064},
        {.79731,-.19289,.00863},{.72714,-.16642,.03623},{.62504,-.12277,.07747},{.49210,-.04883,.12977}};
    // Along the near bar, outside the wing's final glide and with the
    // board on the shore side. The skeg clears the shoal on a loaded turn.
    static constexpr double MoorX=41.,MoorY=-12.,MoorYaw=2.827433388230814;
    double X=MoorX,Y=MoorY,Z=0.,Yaw=MoorYaw;
    double Roll=0.,Pitch=0.,Heave=0.,RollRate=0.,PitchRate=0.;
    double Surge=0.,Sway=0.,YawRate=0.,Volume=0.,Slam=0.;
    double AtX=0.,AtY=0.,Rider=0.;
    static constexpr double Gravity=9.81,Density=1025.,Displacement=.742*Density;
    double Throttle=0.,Wheel=0.,Revs=0.,Prop=0.,Distance=0.;
    // Through-water velocities in hull space. Steering deflects the outboard
    // at the stern; at idle the hull coasts and the current still carries it.
    void Drive(double Dt,double Power,double Steer,double FlowX,double FlowY)
    {
        if(Dt<=0.)return;
        const int Steps=std::max(1,int(std::ceil(Dt*120.)));
        const double H=Dt/Steps,Mass=Displacement+Rider*82.;
        for(int I=0;I<Steps;++I)
        {
            auto Ease=[H](double& Value,double To,double Rate)
            {
                Value+=(To-Value)*(1.-std::exp(-Rate*H));
            };
            Ease(Wheel,std::clamp(Steer,-1.,1.),4.25);
            Ease(Throttle,std::clamp(Power,-1.,1.),3.8);
            const double RPM=Throttle>0.?4520.:1710.;
            Ease(Revs,780.+RPM*std::abs(Throttle),4.4);
            Prop=std::remainder(Prop+Revs*H*.05236*std::clamp(Throttle*7.,-1.,1.),6.28318530718);
            const double Thrust=Throttle*(Throttle>0.?4640.:1360.)*std::clamp(1.-.025*Surge,.55,1.08);
            const double Angle=.31*Wheel,SideForce=-std::sin(Angle)*Thrust;
            const double Way=std::abs(Surge);
            const double Drag=Surge*(224.+(Surge>=0.?17.8:156.)*Way+129.*std::abs(Sway));
            // In displacement mode the immersed foot still steers as a foil
            // with the prop unloaded. Fade that extra area out on the plane.
            const double WetLeg=std::clamp((6.4-Way)/3.3,0.,1.);
            const double Rudder=(81.+61.*WetLeg*Way)*Wheel*Surge;
            const double Torque=-2.024*SideForce+Rudder-(2680.+570.*Way-550.*WetLeg)*YawRate;
            YawRate+=H*Torque/2040.;
            const double Slip=(SideForce-(1170.+510.*Way)*Sway)/Mass-Surge*YawRate;
            Surge+=H*((Thrust*std::cos(Angle)-Drag)/Mass+Sway*YawRate);
            Sway+=H*Slip;
            Yaw+=H*YawRate;
            const double C=std::cos(Yaw),S=std::sin(Yaw);
            const double VX=C*Surge-S*Sway+FlowX,VY=S*Surge+C*Sway+FlowY;
            X+=H*VX;Y+=H*VY;Distance+=H*std::hypot(VX,VY);
        }
    }
    template<class TSea> void Float(const TSea& Sea,double Time,double Dt)
    {
        if(Dt<=0.)return;
        const int Steps=std::max(1,int(std::ceil(Dt*120.)));
        const double H=Dt/Steps,C=std::cos(Yaw),S=std::sin(Yaw);
        // Force and both righting moments come from the same set of wet
        // columns. There is no separate, animated bob or horizon stabilizer.
        const double Load=Rider*82.,G=Gravity*Density;
        const double Planing=std::clamp(Surge*Surge/104.,0.,1.);
        for(int I=1;I<=Steps;I++)
        {
            double Vertical=-(Displacement+Load)*Gravity;
            double Fore=(.0057*Displacement-AtX*Load)*Gravity;
            double Abeam=-AtY*Gravity*Load;
            Volume=0.;
            for(int J=0;J<12;++J)
            {
                const auto& R=Section[J];
                const double U=.375*J-1.5625,Area=.375*R.Beam*.5;
                for(int K=-3;K<=3;K+=2)
                {
                    const double Q=.25*std::abs(K),V=.25*K*R.Beam;
                    const double Floor=R.Keel+(R.Chine-R.Keel)*Q*(1.17-.17*Q);
                    const double Elevation=Sea(X+C*U-S*V,Y+S*U+C*V,Time+I*H);
                    const double Depth=std::clamp(Elevation-(Z+U*Pitch+V*Roll+Floor),0.,.66);
                    const double Vz=Heave+U*PitchRate+V*RollRate;
                    const double Wet=std::min(1.,Depth*24.);
                    // Short contact impulse on re-entry, bounded and only on
                    // the descending hull. Dynamic support is lost as it lifts.
                    const double Pressure=std::max(0.,-Vz)*std::abs(Vz)*283.;
                    const double Force=Area*(G*Depth+Wet*(Pressure+Planing*1110.));
                    Vertical+=Force;Fore+=Force*U;Abeam+=Force*V;Volume+=Area*Depth;
                }
            }
            // Thrust acts below the waterline; the centre of pressure falls
            // aft as the forefoot clears, opposing the bow-up moment.
            Fore+=Planing*3520.;Abeam+=Surge*YawRate*135.;
            const double Accel=(Vertical-10100.*Heave)/(Displacement+Load+525.);
            Slam=std::max(Slam*std::exp(-H*9.),std::clamp((Accel-2.0)*.19,0.,1.));
            Heave+=H*Accel;
            // Viscous damping and added mass account for the water carried
            // by each side. The suspended load reduces the righting lever.
            PitchRate+=H*(Fore-12700.*PitchRate)/2240.;
            RollRate+=H*(Abeam+1950.*Roll-2950.*RollRate)/560.;
            Z+=H*Heave;Pitch+=H*PitchRate;Roll+=H*RollRate;
        }
    }
};
}
