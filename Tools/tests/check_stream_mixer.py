"""Exercise the complete game clock → Paint → SubmitAudio body without any bridge fork."""
from pathlib import Path
import sys,subprocess,tempfile
r=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
a=(r/'Source/Morne/SurveyRelay.cpp').read_text();s=(r/'Source/Morne/ShoreSound.cpp').read_text()
assert 'Out.AddUninitialized(Frames*2)'in s,'review the mixer append contract'
assert 'void AfterMix()' in a,'no human-independent audio producer'
member='void AfterMix()'+a.split('void AfterMix()',1)[1].split('virtual FSurveyInput Read',1)[0].replace(' override','')
source='''#include <vector>
#include <cassert>
#include <cmath>
#include <iostream>
using int32=int;using int16=short;
struct FPlatformTime {inline static double Now=8.;static double Seconds(){return Now;}};
struct FMath {static int FloorToInt(double A){return std::floor(A);}};
struct Samples:std::vector<int16>{void Reset(){clear();}};
struct Source {
 int Painted=0;
 void Paint(int n,Samples& s){for(int i=0;i<n;++i){s.push_back(int16(Painted%30000));s.push_back(-s.back());++Painted;}}
};
struct Receiver {
 bool Live=true;int Heard=0,Slots=0;bool IsConnected(){return Live;}
 bool SubmitAudio(const Samples& s,int rate){assert(rate==48000 && !s.empty() && s.size()<=12000 && !(s.size()%2));for(unsigned i=0;i<s.size();i+=2){assert(s[i]==Heard%30000 && s[i+1]==-s[i]);++Heard;}++Slots;return true;}
};
struct Game {
 Source Audio;struct Owner {Source* Sound;};Owner W{&Audio};Receiver Session;
 bool StreamAudio=true;double LastPacket=0;Samples Stereo;
'''+member+'''
};
int main(){for(double hz:{10.,21.,28.,35.,60.,90.}){
 Game g;g.StreamAudio=false;g.AfterMix();assert(!g.Audio.Painted);g.StreamAudio=true;g.Session.Live=false;g.AfterMix();assert(!g.Audio.Painted);g.Session.Live=true;
 g.AfterMix();const int prime=g.Session.Heard;assert(prime>0 && prime<=6000);
 for(int i=0;i<int(8*hz);++i){FPlatformTime::Now+=1./hz;g.AfterMix();}
 assert(std::abs(g.Session.Heard-prime-384000)<=1);
 const int previous=g.Session.Heard;FPlatformTime::Now+=2.;g.AfterMix();assert(g.Session.Heard-previous<=6000);
 assert(g.Session.Heard==g.Audio.Painted && g.Stereo.capacity()<=24000);
 std::cout << hz << " Hz: " << g.Session.Slots << " blocks, " << previous-prime << " new frames in eight seconds\\n";
}
// Occasional late frames must not turn a short 5 ms shortfall into an
// 80 ms hole. Never queue beyond the bridge's most recent 125 ms.
Game j;j.AfterMix();int first=j.Session.Heard;
for(int i=0;i<32;++i){FPlatformTime::Now+=i%2?.130:.070;j.AfterMix();}
int delivered=j.Session.Heard-first;
std::cout << "Jittered device clock: " << delivered << " fresh stereo frames" << std::endl;
assert(std::abs(delivered-16*(6000+3360))<=32);
}
'''
with tempfile.TemporaryDirectory() as d:
    app=Path(d)/'clock'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-O2','-','-o',app],input=source,text=True,check=True)
    subprocess.run([app],check=True)
