// Day clock and alarm regression; optionally dump poses for the mesh readback.
#include <cassert>
#include <cstdio>
#include <cmath>
#include <ctime>
#if __has_include("PicPic.h")
#include "PicPic.h"
using namespace PicPic;

void exercise(int index, int fps, std::FILE* out)
{
    Flock flock(index);
    const Site& tree=Sites[index];
    const Vec approach=tree.world({323,0,162});
    const Vec far=tree.world({2100,1800,120});
    const Vec near=tree.world({260,-85,158});
    assert(flock.count()>=5 && flock.count()<=15);
    double first=1e6,last=0, gap=1e5;
    int hops=0, flights=0, eats=0, relays=0, returns=0, settle=0;
    bool fed[15]={}, climbed[15]={};
    Pose old[15]={};
    flock.advance(1,near,240,true);
    assert(flock.seconds()==0);
    for(int frame=0;frame<100*fps;++frame)
    {
        double t=double(frame)/fps;
        bool pass=t>=30 && t<40;
        flock.advance(1./fps,pass ? near : t<8 ? approach : far,pass ? 190 : 0,false);
        for(int i=0;i<flock.count();++i)
        {
            Pose p=flock.pose(i);
            if(frame)assert(length(p.at-old[i].at)<850./fps+.05);
            if(p.action==Action::Flight && old[i].action!=Action::Flight)++flights;
            if(p.action==Action::Hop && old[i].action!=Action::Hop)++hops;
            if(p.action==Action::Settle && old[i].action!=Action::Settle)++settle;
            if(p.feed>.96 && !fed[i]){++eats;fed[i]=true;}
            if(p.alarm && !old[i].alarm)
            {
                assert(t>=30 && t<33);
                first=std::min(first,t);last=std::max(last,t);
                if(p.relay)++relays;
            }
            if(t>33 && t<40){assert(p.high && p.alarm);climbed[i]=true;}
            if(t>40 && !p.high && climbed[i]){++returns;climbed[i]=false;}
            if(p.action!=Action::Hop && p.action!=Action::Flight)
                assert(length(p.at-tree.world(foot(p.node)))<.0001);
            for(int j=0;j<i;++j)gap=std::min(gap,length(p.at-old[j].at));
            old[i]=p;
            if(out)std::fprintf(out,"%d %.6f %d %d %d %.5f %.5f %.5f %.4f %.4f %.4f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f\n",
                index,t,i,p.node,int(p.action),p.at.x,p.at.y,p.at.z,p.yaw,p.pitch,p.roll,
                p.spread,p.stroke,p.flex,p.look,p.dip,p.lean,p.tail,p.tuck,p.feed);
        }
    }
    std::printf("site %d hz %d alarm %.3f..%.3f propagated %d returns %d | hop %d flight %d settle %d fed %d closest %.2f cm\n",
        index,fps,first,last,relays,returns,hops,flights,settle,eats,gap);
    assert(std::abs(flock.seconds()-100)<.00001 && first>=30 && last-first>.09 && relays>0);
    assert(returns==flock.count() && eats==flock.count() && hops>=20 && flights>=20 && gap>24 && settle>=flights);
}

// Actual tread samples, both directions, staggered arrivals. Never condition
// clock advancement on proximity or rendering. Time a no-draw hour as well.
void walks(int index)
{
    std::FILE* trail=std::fopen("Content/Field/Spur.trail","rb");assert(trail);
    std::uint32_t header[6]={};
    assert(std::fread(header,sizeof(header),1,trail)==1 && header[0]==0x32524d4c);
    int mid=index ? 860 : 149;
    assert(std::fseek(trail,(mid-25)*12,SEEK_CUR)==0);
    Vec path[51];
    for(auto& x:path)
    {
        float c[3];assert(std::fread(c,sizeof(c),1,trail)==1);
        x={c[0],c[1],c[2]+162};
    }
    std::fclose(trail);
    const Site& tree=Sites[index];
    Flock group(index);
    double minGap=1.e6,pairGap=1.e6;
    int watches=0,stale=0,late=0,quiet=0;
    for(int pass=0;pass<72;++pass)
    {
        group.advance(11.+.117*(pass%17),path[0],0.);
        const bool rush=pass%3!=2;
        const int steps=rush ? 4 : 15;
        bool heard[6]={};
        for(int k=0;k<50;++k)
        {
            int a=pass%2 ? 50-k : k,b=pass%2 ? a-1 : a+1;
            Vec step=(path[b]-path[a])*(1./steps);
            for(int j=0;j<steps;++j)
            {
                Vec eye=path[a]+step*double(j);
                group.advance(1./60,eye,60*length(step));
                Pose sample[6];
                for(int i=0;i<group.count();++i)
                {
                    auto& p=sample[i];p=group.pose(i);
                    heard[i]|=p.alarm;
                    minGap=std::min(minGap,length(eye-p.at));
                    for(int h=0;h<i;++h)pairGap=std::min(pairGap,length(p.at-sample[h].at));
                }
            }
        }
        if(heard[0])++watches;
        if(!rush && !heard[0])++quiet;
        for(int i=1;i<group.count();++i)stale+=heard[i]!=heard[0];
        // Step off the tread and stay. Even if the flock has split into two
        // neighbourhoods, no bird should keep feeding next to this visitor.
        group.advance(3.,tree.world({230,20,155}),180.);
        for(int i=0;i<group.count();++i)
        {
            auto p=group.pose(i);
            if(!p.alarm || !p.high)++late;
        }
    }
    std::fprintf(stderr,"site %d: alarm passes %d/72; quiet %d/24; split %d; late %d; closest eye %.2f cm, pair %.2f cm\n",
                 index,watches,quiet,stale,late,minGap,pairGap);
    assert(minGap>75 && pairGap>24 && watches>25 && quiet>=22 && stale==0 && late==0);
    std::clock_t start=std::clock();
    group.advance(3600.,path[0],0.);
    std::printf("site %d no-draw hour %.3f CPU ms (node %d)\n",index,
                1000.*(std::clock()-start)/CLOCKS_PER_SEC,group.pose(0).node);
}
#endif
int main(int argc,char** argv)
{
#if __has_include("PicPic.h")
    walks(0);walks(1);
    auto* out=argc==2 ? std::fopen(argv[1],"w") : nullptr;
    assert(argc==1 || out);
    for(int hz:{24,60,144})for(int j=0;j<2;++j)exercise(j,hz,hz==60 ? out : nullptr);
    if(out)std::fclose(out);
#else
    (void)argc;(void)argv;assert(false && "no PicPic flock or day clock yet");
#endif
}
