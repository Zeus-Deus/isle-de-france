#pragma once

namespace Lemuria
{
// Where the test map can put a visitor down. Shore places are in metres of
// the level, city places in the survey frame of the hall.
struct FPlace
{
    enum EKind { Shore,FirstCamera,Path,HighCamera,Wing,Launch,Reef,Dive,City };
    EKind Kind;
    const char* Name;
    double X,Y,Yaw,Eye;   // City only; Eye picks the floor
    double PinX,PinY;     // nudge on the map, where places crowd together
};
inline constexpr FPlace Places[]={
    {FPlace::Shore,"Beach, the start",0,0,0,0,-20,-13},
    {FPlace::FirstCamera,"First camera",0,0,0,0,8,-20},
    {FPlace::Path,"Mountain path",0,0,0,0,0,0},
    {FPlace::HighCamera,"High camera",0,0,0,0,-13,0},
    {FPlace::Wing,"Wing, before the flight",0,0,0,0,13,0},
    {FPlace::Launch,"Boat at the beach",0,0,0,0,22,12},
    {FPlace::Reef,"Boat at the reef",0,0,0,0,0,0},
    {FPlace::Dive,"Boat above the dive",0,0,0,0,0,0},
    {FPlace::City,"Drowned court",98.30,4.30,-90.,1.94,0,0},
    {FPlace::City,"Measuring Street",104.75,-7.50,90.,1.94,-4,6},
    {FPlace::City,"Washhouse",105.06,-2.22,90.,-1.90,24,-4},
    {FPlace::City,"Glass Row and bakery",101.16,-11.85,180.,1.94,0,0},
    {FPlace::City,"Market",58.60,-11.85,180.,1.94,0,0},
    {FPlace::City,"Fruit stall",47.40,-11.85,180.,1.94,0,0}};
inline constexpr int PlaceCount=sizeof(Places)/sizeof(Places[0]);
}
