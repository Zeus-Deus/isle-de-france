"""Bound the sampling error along the actual emitter, including near-wall misses.
Compile the shader's scalar interval, compare its quadrature to a dense integral
of the entire ray. The native pass still needs a lit, moving receiver.
"""
from pathlib import Path
import sys,subprocess,re,tempfile
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
lens=(root/'Tools/expedition/shaders/wetplate.hlsl').read_text(encoding='ascii')
part=lens.split('float3 delta=LampStart.xyz-here;',1)[1].split('[unroll] for(int beamCell',1)[0].split('[branch]')[0]
cells=int(re.search(r'beamCell<(\d+)',lens)[1]);assert 3<=cells<=12
assert 'endR+extentR*(float(beamCell)+.5)/'+str(cells)+'.' in lens
assert 'float fogEdge=Optical.x-.0025219;' in lens and 'smoothstep(fogEdge,.9987,dot(pointOnBeam,beam)/alongBeam)' in lens,'scatter radius ignores the working aperture'
assert 'Optical.x+sedimentMass' not in lens and 'dot(lampDir,LampRay.xyz)-Optical.x' in lens
source='''
#include <cmath>
#include <cstdio>
#include <algorithm>
struct V { double x,y,z; };
double dot(V a,V b){ return a.x*b.x+a.y*b.y+a.z*b.z; }
V unit(V a){double t=1./sqrt(dot(a,a));return {a.x*t,a.y*t,a.z*t};}
double min(double x,double y){return std::min(x,y);}
double max(double x,double y){return std::max(x,y);}
int study(double fogEdge){
 double diff=0.,total=0.,peak=0.,maximum=0.; int missing=0,behind=0;
 const V delta{.35,.143,-.11},beam=unit({1.,-.08,.067});
 for(double pathLength:{.38,.54,.79,1.3,1.8,4.2,12.,24.})
 for(int x=-30;x<76;++x)for(int y=-44;y<38;++y){
    const V trace=unit({1.,.006*x,.006*y});
    const double lo=1./max(.47,min(pathLength,12.));
    auto sum=[&](double start,double width,int count){
        double result=0.;
        for(int i=0;i<count;++i){
            double t=1./(start+width*(i+.5)/count);
            V offset{trace.x*t-delta.x,trace.y*t-delta.y,trace.z*t-delta.z};
            double d=sqrt(dot(offset,offset));
            double s=std::clamp((dot(offset,beam)/max(.038,d)-fogEdge)/(.9987-fogEdge),0.,1.);
            result+=exp(-t*.10-d*.068)*t*t*width*s*s*(3.-2.*s)/max(.026,d*d);
        }
        return result/count;
    };
'''+part+f'''
    double actual=sum(endR,extentR,{cells});double expected=sum(lo,1./.47-lo,768);
    if(!std::isfinite(actual)||actual<0. || extentR<0.)return 2;
    if(actual<.001 && expected>.01)++missing;
    if(pathLength<=.47 && fabs(actual)>1.e-6)++behind;
    diff+=fabs(expected-actual);total+=expected;
    peak=max(peak,fabs(expected-actual));maximum=max(maximum,expected);
 }}
 std::printf("Cone %.5f: relative L1 %.5f, worst/peak %.5f, missed %d, behind %d\\n",fogEdge,diff/total,peak/maximum,missing,behind);
 return total>1. && diff/total<.008 && peak/maximum<.018 && !missing && !behind?0:1;
}}
int main(){{int failed=0;for(double a:{{.992,.98516644,.96562574}})failed+=study(a);return failed;}}
'''
with tempfile.TemporaryDirectory() as path:
    app=Path(path)/'measure'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Werror','-x','c++','-','-o',app],input=source,text=True,check=True)
    result=subprocess.run([app]);assert result.returncode==0,'light breaks into separate discs along the viewing ray'
