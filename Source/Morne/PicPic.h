#pragma once
// Small gleaners under the spur's split crowns. All translations are cm.
// A site is a rigid branch transform, not a path-relative player trigger.
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace PicPic
{
constexpr double Radians=0.017453292519943295;
struct Vec
{
    double x=0,y=0,z=0;
    Vec operator+(Vec b) const {return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b) const {return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(double k) const {return {x*k,y*k,z*k};}
};
inline double length(Vec a){return std::sqrt(a.x*a.x+a.y*a.y+a.z*a.z);}
struct Site
{
    Vec root;
    double yaw;
    Vec world(Vec p) const
    {
        double c=std::cos(yaw*Radians),s=std::sin(yaw*Radians);
        return root+Vec{p.x*c-p.y*s,p.y*c+p.x*s,p.z};
    }
};
// Spur.trail SM_Copse3Wood instances 35 and 74, oriented toward the tread.
inline constexpr Site Sites[]={
    {{108.957718,3631.27710,175.448486},-175.304621},
    {{-4010.29712,16056.5508,1185.06506},-114.043449}
};
// Recipe also reads these twig midpoints. Lower fork followed by shelter.
inline constexpr Vec Forks[]={
    {165,-129,158},{132,-124,207},
    {192,-85,136},{157,-79,221},
    {178,-43,171},{139,-41,216},
    {200,2,149},{158,-2,201},
    {181,44,124},{131,39,223},
    {176,86,159},{148,81,208},
    {155,128,141},{123,125,218}
};
// Individual twig axes, rigid at each grasp. Slightly open toward the light.
inline constexpr int Twist[]={31,-7,-19,42,18,-34,-48,19,29,-17,-32,37,8,-39};
inline Vec foot(int node)
{
    const double a=Twist[node/2]*Radians, r=node%2 ? 8. : -8.;
    return Forks[node/2]+Vec{-r*std::sin(a),r*std::cos(a),0};
}
inline double ease(double a,double b,double v)
{
    const double t=std::clamp((v-a)/(b-a),0.,1.);
    return t*t*(3.-2.*t);
}
enum class Action {Search,Glean,Hop,Flight,Settle,Watch};
struct Voice
{
    double start=-1.,colour=0.;
    bool warning=false;
};
struct Pose
{
    Vec at; // grip axis; unit scale. UE FRotator(pitch,yaw,roll), degrees.
    double yaw=0,pitch=0,roll=0;
    double spread=0,stroke=0,flex=0; // Wing vector; angular values in radians
    double look=0,dip=0,lean=0;    // Neck
    double tail=0,tuck=0,feed=0;   // Fan
    Action action=Action::Search;
    int node=0;
    bool high=false,alarm=false,relay=false;
};

class Flock
{
    // Reserve a column (both feeding twigs plus the refuge above them).
    // A neighbouring transfer holds both columns until its feet land.
    struct Bird
    {
        int node=0,to=0;
        Action act=Action::Search;
        double start=0,end=0,shy=0,phase=0,gaze=0,previous=0,call=0,relax=0;
        Voice last;
        double contact=0.;
        bool alarm=false,relay=false;
    } birds[6];
    int site,n;
    std::uint32_t seed;
    double clock=0,next=0;
    double random()
    {
        seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;
        return seed/4294967296.;
    }
    static bool moving(const Bird& b){return b.act==Action::Flight || b.act==Action::Hop;}
    static bool upper(int node){return (node&2)!=0;}
    bool freeColumn(int col) const
    {
        if(col<0 || col>=7)return false;
        for(int i=0;i<n;++i)if(birds[i].node/4==col || birds[i].to/4==col)return false;
        return true;
    }
    void begin(Bird& b,Action a,double duration,int to)
    {
        b.act=a;b.start=next;b.end=next+duration;b.to=to;
        b.previous=b.gaze;b.gaze=(random()-.5)*1.5;
    }
    void fly(Bird& b,int to)
    {
        const double d=length(foot(b.node)-foot(to));
        begin(b,Action::Flight,.192+d/(b.alarm ? 423. : 337.),to);
    }
    void startled(Bird& b,bool relay)
    {
        b.alarm=true;b.relay=relay;b.call=next+.064+.073*random();
        b.relax=next+3.+random()*3.;
    }
    void think(Vec visitor,double speed)
    {
        // Take the first observer, not every bird inside a sphere. Sight of a
        // flushed neighbour carries the alarm out past direct flight distance.
        int sentinel=-1;
        double closest=1.;
        bool alert=false,near=false,calling=false;
        for(int i=0;i<n;++i)
        {
            Bird& b=birds[i];
            double d=length(visitor-Sites[site].world(foot(b.node)));
            const double pressure=d/(b.shy+.39*std::clamp(speed-70.,0.,370.));
            if(pressure<closest){sentinel=i;closest=pressure;}
            if(d<212)near=true;
            alert|=b.alarm;
            calling|=b.alarm && next<b.call+.18;
        }
        // A second approach can interrupt the staggered return. Let the
        // nearest bird renew a spent call, but never restart an active wave.
        if(!calling && sentinel>=0)
        {
            for(int i=0;i<n;++i)if(!birds[i].alarm)
            {startled(birds[sentinel],false);break;}
        }
        for(int i=0;i<n;++i)
        {
            Bird& b=birds[i];
            if(!b.alarm && alert)
                for(int j=0;j<n;++j)
                {
                    const Bird& other=birds[j];
                    if(other.alarm && next>=other.call && next<other.call+.18 && length(foot(b.node)-foot(other.node))<181.)
                    {startled(b,true);break;}
                }
            if(b.alarm && (near || sentinel>=0))b.relax=next+3.+.24*i;
            if(b.alarm && next>=b.relax && !near)b.alarm=false;
            // The first witness calls as its alarm spreads. Only occasional
            // neighbours answer; the rest watch or flush without a sound.
            if(b.alarm && next>=b.call && b.call>b.last.start && (!b.relay || i%3==1))
            {
                b.last={next,b.phase,true};
                b.contact=next+4.+b.phase;
            }
            else if(!b.alarm && b.act==Action::Search && next>=b.contact && b.end-next>.19)
            {
                // Gleaners keep their bills shut. Vary the gap without a draw
                // from the physical solver's random sequence.
                b.last={next,b.phase+.3*b.gaze,false};
                b.contact=next+7.5+.81*b.phase+2.7*b.gaze;
            }
            if(moving(b))
            {
                if(next<b.end)continue;
                b.node=b.to;begin(b,Action::Settle,.148+.065*random(),b.node);continue;
            }
            if(b.alarm && !upper(b.node) && next>=b.call && (b.act!=Action::Glean || next>=b.end))
            {
                fly(b,b.node+2);continue;
            }
            if(next<b.end)continue;
            const int node=b.node;
            if(b.alarm)begin(b,Action::Watch,.23+.54*random(),node);
            else if(b.act==Action::Settle || b.act==Action::Glean || b.act==Action::Watch)
                begin(b,Action::Search,.41+1.23*random(),node);
            else
            {
                double r=random();
                int adjacent=node/4+(random()<.5 ? -1 : 1);
                if(r<.288)begin(b,Action::Glean,.39+.15*random(),node);
                else if(r<.486)begin(b,Action::Hop,.149+.035*random(),node^1);
                else if(r<.69 && freeColumn(adjacent))fly(b,adjacent*4+(node&2)+(node%2));
                else if(r<.78 && (upper(node) || r>.65))fly(b,node^2);
                else begin(b,Action::Search,.35+1.04*random(),node);
            }
        }
    }
public:
    explicit Flock(int index=0):site(index==1 ? 1 : 0),n(site ? 5 : 6),seed(0xa6c71b39u+site)
    {
        for(int i=0;i<n;++i)
        {
            Bird& b=birds[i];
            b.shy=87.+23.*random();b.phase=random()*6.28;b.gaze=.62*std::sin(b.phase);
            b.contact=.65+1.23*b.phase;
            b.node=(i+(i>2 ? 1 : 0))*4+(i%2)+(i==4 ? 2 : 0);
            begin(b,Action::Search,.15+1.9*random(),b.node);
        }
    }
    int count() const {return n;}
    int stand() const {return site;}
    Voice voice(int i) const {return birds[i].last;}
    double seconds() const {return clock;}
    // Run even when not drawn. Supply actual eye point and ground speed (cm/s).
    // Decisions at 40 Hz, sample motion at render time. No frame-rate-dependent RNG.
    void advance(double dt,Vec visitor,double speed,bool rehearsal=false)
    {
        if(rehearsal || !(dt>0) || !std::isfinite(dt))return;
        clock+=dt;
        while(next<=clock+1.e-9){think(visitor,speed);next+=.025;}
    }
    Pose pose(int i) const
    {
        const Bird& b=birds[i];
        const double t=std::clamp((clock-b.start)/(b.end-b.start),0.,1.);
        const double u=clock-b.start;
        const double wave=std::sin(t*3.14159265);
        const double s=ease(0.,1.,t);
        Pose p;
        p.node=b.node;p.high=upper(b.node);p.action=b.act;p.alarm=b.alarm;p.relay=b.relay;
        const Vec a=foot(b.node),d=foot(b.to)-a;
        Vec here=a;
        p.yaw=Sites[site].yaw+180.+Twist[b.node/2]*(1.-s)+Twist[b.to/2]*s;
        double focus=b.previous+(b.gaze-b.previous)*ease(0.,.083,u);
        p.look=focus;
        p.dip=.065+.084*std::sin(clock*5.2+b.phase);
        p.tail=.073*std::sin(7.*clock+b.phase);
        p.lean=.019*std::sin(9.4*clock+b.phase);
        if(b.act==Action::Glean)
        {
            p.feed=ease(.09,.43,t)*(1.-ease(.52,.9,t));
            p.look*=1.-p.feed;
            p.dip+=(.62-p.dip)*p.feed;
            p.lean+=(.47-p.lean)*p.feed;
            p.tail+=.24*p.feed;
        }
        if(b.act==Action::Watch)p.dip-=.22*wave;
        if(b.act==Action::Settle)
        {
            p.lean+=wave*.139;p.tail-=wave*.18;
        }
        if(moving(b))
        {
            here=here+d*s;
            p.tuck=ease(0.,.22,t)*(1.-ease(.69,1.,t));
            const double side=d.y>0 ? 1. : -1.;
            if(b.act==Action::Hop)
            {
                here.z+=5.*wave;
                p.yaw-=side*32.*wave;p.pitch=8.*wave*std::cos(t*3.14159265);
            }
            else
            {
                bool cross=b.node/4!=b.to/4;
                // Clear the bark before extending; fold again before the grasp.
                here.z+=(cross ? 15. : 10.)*wave;
                here.x+=(cross ? 19. : 7.)*wave;
                p.yaw-=side*wave*(cross ? 116. : d.x>0 ? 164. : 18.);
                p.roll=side*wave*(cross ? 21. : 7.);
                p.pitch=(d.z>0 ? 14. : -29.)*wave+11.*std::sin(6.2831853*t)*wave;
                p.spread=ease(.049,.245,t)*(1.-ease(.75,.966,t));
                double phase=u*(74.+b.phase*2.7);
                here.z-=.73*std::sin(phase-.61)*p.spread;
                p.stroke=.19+.99*std::sin(phase);p.flex=.48*std::cos(phase);
                p.look*=1.-p.spread;p.dip+=.19*wave;p.tail+=.16*wave;
            }
        }
        p.at=Sites[site].world(here);
        return p;
    }
};
}
