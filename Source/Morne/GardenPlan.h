#pragma once
#define LEMURIA_MEASURING_STREET 1

namespace Lemuria
{
// In the local survey frame, NOT world metres. The three aisles share
// the existing .32 m paving datum and stay beneath the original vault.
struct FGardenPlan
{
    bool Available=false,LowWater=false,Street=false,Freight=false,Glass=false;
    bool OpenRow() const {return Available && Street && Freight && Glass;}
    static constexpr double Axis=98.25,DoorY=5.60,Upper=1.20,Lower=-4.85;
    static constexpr double DryCross=-6.32,WetCross=-2.,Gallery=101.41;
    static constexpr double GripX=97.70,GripZ=1.54;
    static constexpr double GripY(int Id){return (Id?Lower:Upper)+.23;}
    static constexpr double Walk=104.75,Register=-5.60;
    static constexpr double SouthEnd=-10.78,SouthBay=-8.21,NorthBay=7.48,NorthEnd=10.62;
    // Leave either wide bay through its middle, not along its end wall.
    static constexpr double TowpathY(double Y)
    {
        if(Y<=SouthBay)return (SouthEnd+SouthBay)*.5;
        if(Y>=NorthBay)return (NorthEnd+NorthBay)*.5;
        return Y;
    }
    static constexpr bool Beyond(double X,double Y){return X>97.5 && (Y<=4.58 || X>101.82);}
    bool InStreet(double X,double Y) const
    {
        if(!Street || !Available || X<101.40 || X>107.53 || Y<SouthEnd || Y>NorthEnd)return false;
        // Two portals shared with the gallery. The upper one is never
        // gated by the press, the receiver or the supply to the beds.
        if(X<103.69)return (Y>=-6.64 && Y<=-6.01) || (LowWater && Y>=-2.37 && Y<=-1.63);
        // A clear towpath runs between a high landing and a freight bay.
        // Keep the right-hand gauge, its staff walk and the race out of it.
        return X<=105.24 || Y<=SouthBay || Y>=NorthBay;
    }
    bool Contains(double X,double Y) const
    {
        if(!Available)return false;
        if(InStreet(X,Y))return true;
        // Clear of the arch cheeks, the open crops, both moving valves
        // and the weighted toe of the shutter. A dry way always exists.
        if(X>=97.78 && X<=98.78 && Y>=2.28 && Y<=4.58)return true;
        if(X>=98.10 && X<=99.22 && Y>=-6.78 && Y<=2.62)return true;
        if(X>=98.10 && X<=101.82 && Y>=-6.78 && Y<=-5.86)return true;
        if(X>=101.00 && X<=101.82 && Y>=-6.78 && Y<=-1.54)return true;
        return LowWater && X>=98.10 && X<=101.82 && Y>=-2.46 && Y<=-1.54;
    }
};
}
