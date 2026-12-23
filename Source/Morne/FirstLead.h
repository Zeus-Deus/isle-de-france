#pragma once

namespace Lemuria
{
// Until Ada's first photograph has been repeated, the trail key leads to the
// tripod the packet asks for. The trail inland starts beside it and goes the
// other way, and the second camera won't open without the first print.
struct FFirstLead
{
    enum class EWay {Trail,Straight,Back};
    static constexpr double Near=1600.,There=40.;
    static constexpr EWay Choose(int Prints,bool Returning,double Distance)
    {
        if(Prints>0 || Returning)return EWay::Trail;
        return Distance<Near?EWay::Straight:EWay::Back;
    }
    // The path ends a step short of the camera. Finish the walk only if it
    // really ended there, not where somebody took over.
    static constexpr bool Finish(bool Leading,bool Guiding,double Distance)
    {
        return Leading && !Guiding && Distance>There*.33 && Distance<500.;
    }
};

// The second bearing needs both photographs laid on the dial. Without it the
// marked course ends at the cut, and following it again there goes nowhere.
// Lead to whatever is missing instead.
struct FLaunchLead
{
    enum class ENext {Out,Home,Stop,Case,Wheel,Rail,Kit};
    int Prints=0;
    bool Charted=false,DialSeen=false;
    bool AtCut=false,AtBerth=false;
    bool Sent=false; // turned back at the cut for a photograph
    bool AtDive=false;  // lying at the second mark
    bool InReach=false; // a dive that can be followed from where she lies
    bool Worn=false;
    constexpr bool Short() const {return Sent && Prints<2;}
    constexpr ENext Helm() const
    {
        if(Charted)return AtDive?ENext::Stop:ENext::Out;
        // An interrupted trip home is still a trip home.
        if(Short())return AtBerth?ENext::Stop:ENext::Home;
        if(AtCut)return Prints<2?ENext::Home:ENext::Stop;
        return ENext::Out;
    }
    constexpr ENext Deck() const
    {
        // Dressed too early, over the rail there is nothing to follow. The kit
        // comes off again, and the wheel is free.
        if(Worn)return InReach?ENext::Rail:ENext::Kit;
        if(Charted && AtDive)return ENext::Kit;
        if(!Charted && Prints>=2)return ENext::Case;
        if(Short())return AtBerth?ENext::Rail:ENext::Wheel;
        return DialSeen?ENext::Wheel:ENext::Case;
    }
    // In the water: down the line, or back to the ladder for what is missing.
    constexpr bool Dive() const {return Worn && InReach;}
};

// From the ladder to the first tripod, in centimetres. The straight line runs
// through water too deep to wade. Go up the beach in line with the ladder, then
// along the berm: the walk to the boat, the other way round.
struct FStrandWalk
{
    static constexpr double Berm=286.,Dry=190.,Clear=255.;
    struct FTo {double X,Y;};
    static constexpr FTo Next(double X,double Y,double Ladder,FTo Tripod)
    {
        const double Along=Tripod.X>X?Tripod.X-X:X-Tripod.X;
        if(Along<Clear)return Tripod;
        const double Off=X>Ladder?X-Ladder:Ladder-X;
        if(Y<Dry)return {Off<Clear?Ladder:X,Berm};
        if(Along>900.)return {Tripod.X,Berm};
        // The camera is worked from the landward side. Come round to it, or
        // the last step is into the legs.
        return {Tripod.X+(X>Tripod.X?200.:-200.),Tripod.Y};
    }
};

// A frame may stand for this much of the game's time. Past it the world slows
// down rather than leap. Lifting the screen gives up above a tenth of a second,
// so stay under that in double precision too.
struct FFrameTime
{
    static constexpr float Longest=.0999f;
    static constexpr float Of(float Seconds){return Seconds<Longest?Seconds:Longest;}
};
}
