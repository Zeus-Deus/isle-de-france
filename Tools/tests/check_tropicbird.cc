// Run from the project root. Optional trace for off-line terrain checks.
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <limits>

#include "TropicFlight.h"
using namespace Lemuria;
static bool cadence()
{
    FTropicFlight a,b;
    for(int f=0;f<400;++f)
    {
        a.Tick(.1);
        for(int k=0;k<6;++k)b.Tick(1./60.);
        for(int i=0;i<FTropicFlight::Count;++i)
            if(a.Birds[i].X!=b.Birds[i].X || a.Birds[i].Phase!=b.Birds[i].Phase)return false;
    }
    auto old=a.Sample(0);
    a.Tick(-1);a.Tick(std::numeric_limits<double>::infinity());
    if(a.Sample(0).X!=old.X)return false;
    a.Tick(.004);
    auto next=a.Sample(0);
    if(std::hypot(old.X-next.X,old.Y-next.Y)<.02)return false;
    FTropicFlight::FBird p;
    p.Drive=1.;p.Phase=.25;
    const auto up=p.Pose();p.Phase=.75;const auto down=p.Pose();
    p.Phase=0.;const auto rise=p.Pose();p.Phase=.5;const auto fall=p.Pose();
    p.Drive=0.;const auto sail=p.Pose();
    return up.Arm>.65 && down.Arm<-.42 && rise.Wrist<fall.Wrist-.42 &&
           rise.Twist<fall.Twist && std::abs(sail.Arm)<.24;
}

static bool inspect(const char* trace)
{
    FTropicFlight sky;
    std::ofstream out;
    if(trace){out.open(trace);if(!out)return false;out<<"id,time,x,y,z,yaw,roll,speed,drive,phase\n";}
    constexpr int n=FTropicFlight::Count;
    if(n<6 || n>20)return false;
    double slow=100,fast=0,turn=0,bank=0,rollRate=0,minGap=1e6,minWater=1e6,nearest=1e6;
    int seen[n]={},shore=0,brow=0,glide=0,power=0,wheel=0,low=0,duets=0;
    bool first=false;
    for(int f=0;f<1200*30;f++)
    {
        const auto before=sky.Birds;
        sky.Tick(1./30.);
        bool atSand=false,atBrow=false;
        for(int i=0;i<n;++i)
        {
            const auto& p=sky.Birds[i];const auto& a=before[i];
            if(!std::isfinite(p.X+p.Y+p.Z+p.Yaw+p.Roll+p.Speed+p.Vz+p.Drive+p.Phase))return false;
            double dx=30*(p.X-a.X),dy=30*(p.Y-a.Y),dz=30*(p.Z-a.Z);
            if(std::hypot(dx,dy)>20 || std::abs(dz)>8 || std::abs(p.X)>1600 ||
               p.Y>790 || p.Y< -1900 || p.Phase<0 || p.Phase>=1 || p.Drive<0 || p.Drive>1)return false;
            const double yawRate=30*std::remainder(p.Yaw-a.Yaw,6.28318530718);
            slow=std::min(slow,p.Speed);fast=std::max(fast,std::hypot(p.Speed,p.Vz));
            turn=std::max(turn,std::abs(yawRate));bank=std::max(bank,std::abs(p.Roll));
            rollRate=std::max(rollRate,30*std::abs(p.Roll-a.Roll));
            // Independent coarse roof over the procedural shoulder and the film gate.
            if(p.Y>0)minGap=std::min(minGap,p.Z-std::max({3.,.21*p.Y-26.,.48*p.Y-138.,.82*p.Y-408.}));
            else minWater=std::min(minWater,p.Z);
            for(int j=0;j<i;++j)
            {
                const auto& q=sky.Birds[j];
                nearest=std::min(nearest,std::hypot(p.X-q.X,p.Y-q.Y,p.Z-q.Z));
            }
            if(f<120 && p.Y< -10 && std::hypot(p.X+6,p.Y-11)<85 && p.Z>3 && p.Z<14 &&
               (-.407*(p.X+6)-.914*(p.Y-11))>.84*std::hypot(p.X+6,p.Y-11))first=true;
            if(std::hypot(p.X,p.Y,p.Z-2)<65 && p.Y<0){atSand=true;seen[i]|=1;}
            if(std::hypot(p.X+154.54,p.Y-796.41,p.Z-248)<75 && p.Y<787){atBrow=true;seen[i]|=2;}
            if(p.Y< -370)seen[i]|=4;
            glide+=p.Drive<.05;power+=p.Drive>.75;wheel+=std::abs(p.Roll)>.48;
            low+=p.Z<6;duets+=p.Paired;
            if(trace && f%6==0)out<<i<<','<<(f+1)/30.<<','<<p.X<<','<<p.Y<<','<<p.Z<<','<<p.Yaw<<','<<p.Roll<<','<<p.Speed<<','<<p.Drive<<','<<p.Phase<<'\n';
        }
        shore+=atSand;brow+=atBrow;
    }
    int all=0;for(int s:seen)all+=s==7;
    std::cout<<"speed "<<slow<<".."<<fast<<", max yaw/bank/roll rate "<<turn<<' '<<bank<<' '<<rollRate
             <<", land/water/other bird gaps "<<minGap<<' '<<minWater<<' '<<nearest
             <<", beach/brow seconds "<<shore/30.<<' '<<brow/30.<<", all three "<<all
             <<", glide/power/bank/low/pair bird-seconds "<<glide/30.<<' '<<power/30.<<' '<<wheel/30.<<' '<<low/30.<<' '<<duets/30.<<'\n';
    return cadence() && first && slow>=8 && fast<18 && turn<1.6 && bank<1.08 && rollRate<2.8 &&
           minGap>6 && minWater>2 && nearest>.9 && shore>12000 && brow>12000 && all>=2 &&
           glide>30000 && power>30000 && wheel>30000 && low>1200 && duets>900;
}

int main(int argc,char** argv)
{
    if(!inspect(argc>1?argv[1]:nullptr)){std::cerr<<"FAIL: missing or unhealthy continuous tropicbird flight\n";return 1;}
}
