#include "Clamber.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <cmath>
#include <algorithm>
using namespace Lemuria;
int main(int argc,char** argv)
{
    assert(argc==4);
    for(int f=1;f<argc;f++)
    {
        std::vector<FNotch> P;FILE* h=fopen(argv[f],"r");char head[100];assert(h && fgets(head,sizeof(head),h));
        double x,y,z,a,b,c;
        while(fscanf(h,"%lf,%lf,%lf,%lf,%lf,%lf",&x,&y,&z,&a,&b,&c)==6)P.push_back({{x*100,y*100,z*100},{a*100,b*100,c*100}});
        fclose(h);assert(P.size()>20);
        double amin=999,amax=0,kmin=999,kmax=0,swing=0,slide=0,drift=0,eye=0,cross=999;
        auto A=SolveGrip(P.data(),int(P.size()),0.);
        for(int frame=1;frame<=(int(P.size())-2)*100;frame++)
        {
            auto B=SolveGrip(P.data(),int(P.size()),frame*.01);
            for(int i=0;i<2;++i)
            {
                const auto& l=B.Side[i];const auto& old=A.Side[i];
                double d=Distance(l.Clavicle,l.Palm);amin=std::min(d,amin);amax=std::max(d,amax);
                d=Distance(l.Hip,l.Ankle);kmin=std::min(kmin,d);kmax=std::max(kmax,d);
                double travel=Distance(l.Palm,old.Palm);swing=std::max(swing,travel);
                if(l.Lift==0 && old.Lift==0)slide=std::max(slide,Distance(l.Ankle,old.Ankle));
                if(l.Curl==0 && old.Curl==0)drift=std::max(drift,travel);
            }
            cross=std::min(cross,B.Side[1].Palm.Y-B.Side[0].Palm.Y);
            eye=std::max(eye,Distance(A.Head,B.Head));A=B;
        }
        printf("%d arm %.2f..%.2f leg %.2f..%.2f swing %.3f slide %.3f palm drift %.3f head %.3f lateral %.2f\n",f,amin,amax,kmin,kmax,swing,slide,drift,eye,cross);fflush(stdout);
        assert(amin>9 && amax<60.4 && kmin>31 && kmax<83.1);
        assert(slide<.02 && drift<.02 && eye<.79 && swing<1.6 && cross>15.);
    }
}
