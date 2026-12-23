#pragma once
#include <algorithm>
#include <cmath>

namespace Lemuria
{
// One traversal, sampled from elapsed work time. Hold either endpoint as
// long as needed. Root in survey metres; yaw and local rotation vectors in
// right-handed degrees. Index 0 is left. Keep the sole rigid through roll.
struct FCarrierStep
{
    struct FAngle { double X=0., Y=0., Z=0.; };
    double X=106.92, Y=-3.12, Z=.32, Yaw=180.;
    FAngle Pelvis, Thigh[2], Calf[2], Foot[2], Ball[2];
    double Swing=0.; // Positive: left arm forward, opposite the advancing right leg.
    int Planted=3;   // Left=1, right=2. A rolling heel or toe is still planted.
    static constexpr double Journey=14.295;

    static FCarrierStep Sample(double Seconds, bool Returning)
    {
        const double Time=std::isnan(Seconds) ? 0. : std::clamp(Seconds,0.,Journey);
        FCarrierStep Pose;
        // Use the identical bind-space computation at both ends, even when
        // the calling simulation holds the pose or swaps direction.
        if (Time==0. || Time==Journey)
        {
            Pose.Solve(0.,false);
            Pose.Y=Returning!=(Time==Journey) ? 5.98 : -3.12;
        }
        else
        {
            Pose.Solve(Returning ? Time-Late(Time) : Time,Returning);
        }
        return Pose;
    }
    // The next moment with both soles down on the straight, or zero once the
    // closing turn has begun. The return keeps its own, later clock.
    static double Settled(double After, bool Returning)
    {
        for (int I=0; I<Last-3; ++I)
        {
            double Time=Path[I].Time;
            if (Returning) for (int K=0; K<24; ++K) Time=Path[I].Time+Late(Time);
            if (Time>=After) return Time;
        }
        return 0.;
    }

private:
    static constexpr double Degree=.017453292519943295;
    // Work in a right-handed local frame: A along the outbound lane, B
    // towards the intake, C up. The reflected solve swaps feet and negates
    // the axial vector's A and C components, not its B component.
    // Take a moment longer to leave the far bay. Recover the time on the
    // open straight, easing back before the final turn.
    static double Late(double Time)
    {
        return .14*Ease(Time/3.)-.23*Ease((Time-3.)/7.)+.09*Ease((Time-10.)/(Journey-10.));
    }
    struct V
    {
        double A,B,C;
        V operator+(V R) const { return {A+R.A,B+R.B,C+R.C}; }
        V operator-(V R) const { return {A-R.A,B-R.B,C-R.C}; }
        V operator*(double S) const { return {A*S,B*S,C*S}; }
        double Dot(V R) const { return A*R.A+B*R.B+C*R.C; }
        V Cross(V R) const { return {B*R.C-C*R.B,C*R.A-A*R.C,A*R.B-B*R.A}; }
        V Unit() const { return *this*(1./std::sqrt(Dot(*this))); }
    };
    struct Q
    {
        double W;
        V Axis;
        Q Inv() const { return {W,Axis*(-1.)}; }
        Q operator*(Q R) const
        {
            return {W*R.W-Axis.Dot(R.Axis), R.Axis*W+Axis*R.W+Axis.Cross(R.Axis)};
        }
        V Apply(V P) const { return P+Axis.Cross(P*W+Axis.Cross(P))*2.; }
        FAngle Local(double Mirror) const
        {
            const double S=std::sqrt(Axis.Dot(Axis));
            if (S<1.e-12) return {};
            const V D=Axis*(2.*std::atan2(S,W)/(S*Degree));
            return {Mirror*D.A,D.B,Mirror*D.C};
        }
    };
    static Q Rotate(V Axis, double Angle)
    {
        const double Half=.5*Degree*Angle;
        return {std::cos(Half),Axis*std::sin(Half)};
    }
    static Q Turn(double Angle) { return Rotate({0.,0.,1.},Angle); }
    static Q Aim(V Bind, V Direction, double Twist)
    {
        const Q Base=Turn(Twist);
        const V From=Base.Apply(Bind.Unit()), To=Direction.Unit();
        const double W=std::sqrt(.5*(1.+From.Dot(To)));
        return Q{W,From.Cross(To)*(.5/W)}*Base;
    }
    static double Ease(double U)
    {
        U=std::clamp(U,0.,1.);
        return U*U*(3.-2.*U);
    }

    // Choreograph the marks, not the pose. Mid-transfer time, ankle along
    // the walk, across it (+ towards the intake), and toe heading. Odd
    // marks take the left shoe going out. Mirror the whole solve coming back.
    struct Mark { double Time, Along, Across, Heading; };
    static constexpr double Spread=.113700293, AnkleHeight=.10450206;
    static constexpr Mark Path[]={
        {.37, -Spread, -.046, 90.}, {.95, .160, -.233, 35.}, {1.52, .375, .084, 10.},
        {2.039, .775, -.183, -2.7}, {2.562, 1.208, .014, 3.9},
        {3.102, 1.628, -.199, -4.1}, {3.633, 2.039, .012, 2.9},
        {4.142, 2.461, -.186, -2.3}, {4.651, 2.896, .034, 3.2},
        {5.182, 3.327, -.166, -4.2}, {5.722, 3.744, .044, 3.7},
        {6.245, 4.156, -.170, -2.4}, {6.750, 4.581, .028, 2.5},
        {7.267, 5.016, -.190, -3.8}, {7.804, 5.446, .013, 4.2},
        {8.340, 5.861, -.194, -3.1}, {8.854, 6.274, .020, 2.3},
        {9.361, 6.701, -.181, -3.0}, {9.885, 7.137, .033, 4.1},
        {10.425, 7.564, -.172, -3.9}, {10.954, 7.977, .037, 2.6},
        {11.463, 8.402, -.218, -2.}, {12.035, 8.797, .037, 26.},
        {12.625, 9.109, -.176, 46.}, {13.185, 9.10-Spread, -.046, 90.},
        {13.755, 9.10+Spread, -.046, 90.}
    };

    static constexpr int Last=sizeof(Path)/sizeof(Path[0])-1;
    static_assert(Last%2==1, "The closing step must collect the leading foot");

    // Root at each transfer; C holds heading here. Lean onto the far
    // support before taking the first step; collect over the last shoe.
    static V Transfer(int I)
    {
        switch (I)
        {
        case -1: return {0.,0.,90.};
        case 0: return {-.065,-.015,83.};
        case 1: return {.045,-.112,59.};
        case 2: return {.313,-.048,15.};
        case 3: return {.622,-.059,2.};
        case 21: return {8.242,-.092,2.};
        case 22: return {8.642,-.056,11.};
        case 23: return {9.014,-.072,42.};
        case 24: return {9.052,-.066,70.};
        case 25: return {9.075,-.010,88.};
        case 26: return {9.10,0.,90.};
        default: return {.5*(Path[I-1].Along+Path[I].Along)+.055,
                         .5*(Path[I-1].Across+Path[I].Across),0.};
        }
    }
    static double When(int I) { return I<0 ? 0. : (I>Last ? Journey : Path[I].Time); }
    static V Tangent(int I)
    {
        if (I<0 || I>Last) return {};
        return (Transfer(I+1)-Transfer(I-1))*(1./(When(I+1)-When(I-1)));
    }
    static V Travel(int I, double U)
    {
        const double Dt=When(I+1)-When(I);
        return Transfer(I)+(Transfer(I+1)-Transfer(I))*Ease(U)
             +(Tangent(I)*(1.-U)-Tangent(I+1)*U)*(Dt*U*(1.-U));
    }

    struct Shoe { V Ankle; double Heading, Pitch; };
    // Heel and toe rocker on the exported sole, measured relative to ankle.
    static double Rock(double Gap)
    {
        // Round the envelope at each change of contact edge. The lift above
        // the adjacent planes is at most 0.125 mm per transition.
        constexpr double Band=.0005;
        if (Gap<=-Band) return 0.;
        if (Gap>=Band) return Gap;
        return (Gap+Band)*(Gap+Band)/(4.*Band);
    }
    static Shoe Contact(Mark M, double Pitch)
    {
        const double S=std::sin(Pitch*Degree), C=std::cos(Pitch*Degree);
        const double Radius=Pitch>=0. ? .136 : -.08096;
        const double Rise=Pitch<0. ? Radius*S :
            .126272*S+Rock(.016615*S-.001905*C)+Rock(.013051*S-.003195*C)
            +Rock(.017022*S-.004602*C);
        const double Advance=Radius*(1.-C)+AnkleHeight*S;
        const V Base={M.Along,M.Across,AnkleHeight*C+Rise};
        return {Base+Turn(M.Heading).Apply({Advance,0.,0.}),M.Heading,Pitch};
    }
    static double Push(int I)
    {
        if (I<1 || I>Last-2) return 0.;
        if (I==1 || I==Last-2) return 4.;
        if (I==2) return 10.;
        if (I<=3 || I>=Last-4) return 15.;
        return 14.5+30.*(Path[I+1].Along-Path[I-1].Along-.85);
    }
    static double Catch(int I)
    {
        if (I<2 || I>Last-3) return 0.;
        return I==2 || I==Last-3 ? -5. : -8.;
    }
    // Phase zero is the centre of double support. This ankle stays on
    // its mark from heel strike until the opposite leg takes the weight.
    static constexpr double Overlap=.13;
    static Shoe Support(int I, double U)
    {
        if (I<0) return Contact({0.,Spread,-.046,90.},0.);
        const double Heel=Catch(I)*(1.-Ease((U+Overlap)/(2.*Overlap)));
        const double Toe=Push(I+1)*Ease((U-.85)/(.15+Overlap));
        return Contact(Path[I],Heel+Toe);
    }
    static Shoe Stride(int I, double U)
    {
        if (U<=Overlap) return Support(I-1,1.+U);
        if (U>=1.-Overlap) return Support(I+1,U-1.);
        const double Phase=(U-Overlap)/(1.-2.*Overlap);
        const double Arc=16.*Phase*Phase*(1.-Phase)*(1.-Phase);
        const double F=Ease(Phase)+.14*Arc*(Phase-.5);
        const Shoe A=Support(I-1,1.+Overlap), B=Support(I+1,-Overlap);
        const double Tilt=Ease((Phase-.10)/.69);
        const double Pitch=A.Pitch*(1.-Tilt)+B.Pitch*Tilt+3.*Arc*(1.-Tilt);
        const double Heading=A.Heading+(B.Heading-A.Heading)*F;
        V P=A.Ankle+(B.Ankle-A.Ankle)*F;
        const double Side=I%2 ? 1. : -1.;
        P=P+Turn(Heading).Apply({0.,Side*Arc*(I==1 ? .021 : -.005),0.});
        // Lift more on the longer strides. During turns make room for
        // the other shoe even when the new mark is nearby.
        const double Carry=std::clamp(.10*(B.Ankle.A-A.Ankle.A-.81),-.003,.001);
        const double Lift=I<2 || I>=Last-3 ? .023 : .001+Carry+.019*(1.-Phase);
        if (I==Last-4) P.C+=.004*Arc;
        P.C+=Arc*(Lift+.005*(1.-Arc));
        return {P,Heading,Pitch};
    }

    // Identity bind orientations. Joint positions below are absolute in
    // bind space; the pelvis is the only parent shared between the legs.
    static constexpr V Pivot={-.033677895,0.,.994501829};
    static V Hip(double Side) { return {-.039041221,Side*.102361336,.971099198}; }
    static V Knee(double Side) { return {-.017102193,Side*.108232006,.524366915}; }
    static V Ankle(double Side) { return {-.046,Side*Spread,AnkleHeight}; }
    static constexpr double Upper=.447309197, Lower=.420893671;
    static double Ceiling(V Delta)
    {
        constexpr double Reach=Upper+Lower-.003;
        return std::sqrt(Reach*Reach-Delta.A*Delta.A-Delta.B*Delta.B)+Delta.C;
    }
    void Leg(int I, double Mirror, Q Hips, double Heading, double Bias, V Delta, Shoe Boot)
    {
        const double Side=I ? 1. : -1.;
        const int J=Mirror<0. ? 1-I : I;
        const double Distance=std::sqrt(Delta.Dot(Delta));
        const V Line=Delta*(1./Distance);
        // Intersect the two bone spheres. Project a knee pole tracking the
        // toe onto the intersection plane, staying on the forward branch.
        const double Along=(Upper*Upper-Lower*Lower+Distance*Distance)/(2.*Distance);
        const double Bend=std::sqrt(Upper*Upper-Along*Along);
        const double Twist=Boot.Heading-Heading;
        const V Forward=Turn(Heading+.65*Twist).Apply({1.,0.,0.});
        const V ToKnee=Line*Along+(Forward-Line*Forward.Dot(Line)).Unit()*Bend;
        // Distribute twist through the leg. Ease the femur inward as the
        // thigh rises so the trousers stay inside the fitted smock.
        const double Lead=Turn(-Heading).Apply(ToKnee).A;
        const double Roll=4.-10.*Ease((Lead+.075)/.243);
        const Q Femur=Aim(Knee(Side)-Hip(Side),ToKnee,Heading+.27*Twist+Bias+Side*Roll);
        const Q Shin=Aim(Ankle(Side)-Knee(Side),Delta-ToKnee,Heading+.64*Twist+.43*Bias);
        const Q Sole=Turn(Boot.Heading)*Rotate({0.,1.,0.},Boot.Pitch);
        Thigh[J]=(Hips.Inv()*Femur).Local(Mirror);
        Calf[J]=(Femur.Inv()*Shin).Local(Mirror);
        Foot[J]=(Shin.Inv()*Sole).Local(Mirror);
    }
    void Solve(double Time, bool Returning)
    {
        int I=-1;
        while (I<Last && Time>=When(I+1)) ++I;
        // Smooth the rate across unequal transfer intervals. A is clock
        // fraction, U is pressure phase. The centre has its own spline.
        const double Dt=When(I+1)-When(I);
        const double A=(Time-When(I))/Dt;
        const double Start=I<0 ? 1. : 2.*Dt/(When(I+1)-When(I-1));
        const double End=I==Last ? 1. : 2.*Dt/(When(I+2)-When(I));
        const double U=Ease(A)+A*(1.-A)*((1.-A)*Start-A*End);
        const double Mirror=Returning ? -1. : 1.;
        const double Side=I%2 ? -1. : 1.;
        const double Phase=I+U;
        const double Walk=Ease((Phase-.4)/2.8)*Ease((Last-.4-Phase)/3.2);
        const double Live=Ease(Phase+1.)*Ease(Last+1.-Phase);
        const double Load=Side*std::sin(U*180.*Degree)*Ease(Phase/.60)*Ease((Last-Phase)/.61);
        const double Beat=Side*std::cos(U*180.*Degree)*Live;
        Swing=Mirror*Beat*(.28+.67*Walk)*Ease(Phase)*Ease(Last-Phase);
        V Center=Travel(I,A);
        const double Heading=Center.C;
        Center.C=0.;
        Center=Center+Turn(Heading).Apply({0.,Load*(.047-.011*Walk),0.});
        X-=Center.B;
        Y=(Returning ? 5.98 : -3.12)+Mirror*Center.A;
        Yaw=180.+Mirror*(Heading-90.);
        const Q Hips=Turn(Heading-7.*Beat*Walk)*Rotate({1.,0.,0.},Load*1.35)
                    *Rotate({0.,1.,0.},(-4.4-.8*Walk)*Live);
        Pelvis=(Turn(-Heading)*Hips).Local(Mirror);
        Shoe Boots[2];
        if (I<0 || I==Last)
        {
            Boots[0]=Support(I,0.);
            Boots[1]=Support(I<0 ? 0 : Last-1,0.);
        }
        else
        {
            Boots[I%2]=Stride(I,U);
            Boots[1-I%2]=Support(I,U);
            if (U>Overlap && U<1.-Overlap) Planted=Side*Mirror>0. ? 2 : 1;
        }
        V Delta[2];
        // Drop just before double support. Soft-min the hip height with
        // both reach limits rather than pulling a planted boot off its mark.
        const double Dip=std::cos((U+.067)*180.*Degree);
        double Height=-.002-.006*Live-Walk*(-.002+.021*Dip*Dip);
        const V Waist=Center+Turn(Heading).Apply(Pivot);
        for (int J=0; J<2; ++J)
        {
            Delta[J]=Boots[J].Ankle-(Waist+Hips.Apply(Hip(J ? 1. : -1.)-Pivot));
            const double Limit=Ceiling(Delta[J]);
            Height=.5*(Height+Limit-std::hypot(Height-Limit,.006));
        }
        Z+=Height;
        for (int J=0; J<2; ++J)
            Leg(J,Mirror,Hips,Heading,-5.*Beat*Walk,Delta[J]-V{0.,0.,Height},Boots[J]);
    }
};
}