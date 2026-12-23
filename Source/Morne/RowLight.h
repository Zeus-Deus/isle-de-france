#pragma once
#define LEMURIA_ROW_LIGHT 1

namespace Lemuria
{
// In hall metres. The three lights in the stair are set on the dressed
// reveals; their returns are just forward of the convex glass. In the high
// bays light falls in pools, with warmer returns at the working doors.
struct FRowLight
{
    struct FPoint { double X,Y,Z; };
    struct FSeat
    {
        double X,Y,Z;
        bool Quarter;
        double Range,Candle;
        constexpr FPoint Throw() const
        {
            return Quarter?FPoint{X-.046,Y-.021,Z+.245}:FPoint{X-.021,Y+.046,Z+.245};
        }
    };
    static constexpr FSeat Seats[]={
        {104.590,-13.244,-2.240,false,4.52,415.},
        {110.444,-13.365,-.840,true,4.83,524.},
        {101.370,-14.824,1.570,false,4.78,396.}
    };
    // A lamp standing on the counter, below the eyes of whoever works there.
    struct FStall {double X,Y,Z,Range,Candle;};
    static constexpr FStall Stalls[]={{41.54,-11.17,1.50,3.3,430.},{42.58,-11.17,1.48,3.3,300.},{49.56,-11.13,1.47,3.3,360.},{52.295,-11.17,1.57,3.3,330.}};
    struct FBay {double X,Y,Z,Range,Candle;bool Warm;};
    static constexpr FBay Bays[]={
        {100.18,-11.72,2.64,4.70,819.,false},
        {97.72,-14.66,2.65,4.15,1280.,true},
        {92.78,-11.95,2.67,5.84,1360.,false},
        {85.44,-11.76,2.62,5.13,860.,false},
        // Put the warm return on the centre opening. The east jamb cuts
        // off the far edge of the footway when the turn is set behind it.
        {79.70,-14.07,2.81,5.30,1480.,true},
        // Graze the basket from the lee side; don't run the full drawer
        // through a source while it passes the weighing window.
        {76.81,-15.58,2.79,4.90,1090.,false},
        {73.91,-11.84,2.66,5.50,1210.,true},
        {66.04,-11.91,2.66,5.81,1060.,false},
        {58.75,-11.58,2.62,5.76,1370.,false},
        {54.38,-13.65,2.56,6.12,1810.,true},
        // Whoever carries water past the paper counter has a face.
        {50.40,-13.00,2.55,5.40,1700.,true},
        {48.57,-10.65,2.57,5.86,2250.,false},
        {43.67,-13.28,2.54,5.94,2030.,false},
        {38.56,-10.16,2.54,5.84,1160.,true},
        {33.20,-13.38,2.58,6.11,1900.,false},
        {28.52,-10.91,2.58,5.31,1470.,true},
        {23.95,-11.84,2.63,4.98,762.,false}
    };
};
}
