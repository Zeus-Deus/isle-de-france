// Exercise the real voices and the 40 Hz decision clock, without a sound device.
#include "PicPic.h"
#include <cassert>
#include <cstdio>
#include <limits>
#if !__has_include("CanopyAudio.h")
int main(){assert(false && "the Pic-Pic flocks are silent");}
#else
#include "CanopyAudio.h"
using namespace PicPic;
using Speaker=Lemuria::FCanopyAudio;
constexpr int Hz=48000;

struct Meter
{
    double left=0,right=0,peak=0,jump=0;
    int voiced=0;
    float previous=0;
    void paint(Speaker& s,int n,std::FILE* out=nullptr)
    {
        for(int i=0;i<n;++i)
        {
            auto v=s.Next();
            assert(std::isfinite(v.L) && std::isfinite(v.R));
            left+=v.L*v.L;right+=v.R*v.R;
            peak=std::max(peak,double(std::max(std::abs(v.L),std::abs(v.R))));
            jump=std::max(jump,double(std::abs(v.L-previous)));previous=v.L;
            voiced+=std::abs(v.L)+std::abs(v.R)>.0001f;
            if(out){float pair[]={v.L,v.R};assert(std::fwrite(pair,sizeof(pair),1,out)==1);}
        }
    }
};

static int walk(int site,int fps,std::FILE* out)
{
    Flock group(site);Speaker right,left,distant;
    const auto& tree=Sites[site];
    const auto still=tree.world({490,0,158});
    const auto near=tree.world({226,3,155});
    const auto far=tree.world({2400,0,155});
    double stamp[6]={};int contacts=0,alarms=0;
    Meter r,l,quiet,burst;
    for(int f=0;f<21*fps;++f)
    {
        const bool rush=f>=12*fps && f<14*fps;
        auto eye=rush?near:still;
        group.advance(1./fps,eye,rush?245.:0.);
        for(int i=0;i<group.count();++i)
        {
            const auto v=group.voice(i);
            if(v.start<=stamp[i])continue;
            stamp[i]=v.start;
            assert(v.start<=group.seconds()+1.e-8 && group.seconds()-v.start<1./fps+.0001);
            if(v.warning){assert(rush && group.pose(i).alarm);++alarms;}
            else {assert(!group.pose(i).alarm);++contacts;}
        }
        right.Track(group,eye,tree.yaw+90.);
        left.Track(group,eye,tree.yaw-90.);
        distant.Track(group,far,tree.yaw);
        int n=(f+1)*Hz/fps-f*Hz/fps;
        if(f>=12*fps && f<13*fps)burst.paint(right,n,out);else r.paint(right,n,out);
        l.paint(left,n);quiet.paint(distant,n);
    }
    assert(contacts>=5 && contacts<=22 && alarms>=1 && alarms<=group.count());
    assert(quiet.peak==0 && r.voiced>Hz/4 && r.voiced<Hz*5 && r.right>r.left*2.);
    assert(l.left>l.right && burst.voiced>1200 && burst.peak>.01);
    assert(std::max(l.peak,burst.peak)<.29 && l.jump<.14);
    std::printf("stand %d %d Hz contact %d warning %d samples %d peak %.3f step %.3f\n",site,fps,contacts,alarms,l.voiced,l.peak,l.jump);
    return contacts*10+alarms;
}

int main(int argc,char** argv)
{
    std::FILE* out=argc==2?std::fopen(argv[1],"wb"):nullptr;
    assert(argc==1 || out);
    for(int site=0;site<2;++site)
    {
        int n=walk(site,60,out);
        assert(n==walk(site,24,nullptr) && n==walk(site,144,nullptr));
    }
    if(out)std::fclose(out);
    Flock g;Speaker s;Meter m;
    const auto here=Sites[0].world({221,3,159});
    g.advance(8.,here,300.,true);s.Track(g,here,30.);m.paint(s,Hz);assert(!m.voiced);
    for(int i=0;i<120 && !m.voiced;++i)
    {
        g.advance(1./120.,here,300.);s.Track(g,here,30.);m.paint(s,400);
    }
    assert(m.voiced);
    // Losing the listener must never replay a pending call on re-entry.
    s.Leave();m.paint(s,512);m={};s.Track(g,here,30.);m.paint(s,Hz/2);assert(!m.voiced);
    g.advance(8.,here,0.);s.Track(g,here,std::numeric_limits<double>::quiet_NaN());m.paint(s,Hz);assert(!m.voiced);
    std::puts("No rehearsal, distant, repeated or invalid listener sound.");
}
#endif
