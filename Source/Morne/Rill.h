#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace Lemuria
{
// 48 kHz. A thin fall, the drowned street emptying, and the two partials of
// the stoneware stop. Independent of the footstep pool and its sample clock.
class FRill
{
    struct FVoice
    {
        float X=0.f,Y=0.f,A=0.f,B=0.f;
        void Start(float Hertz,float Level,float Decay)
        {
            const float T=.000130899694f*Hertz;
            A=Decay*std::cos(T);B=Decay*std::sin(T);X=0.f;Y=Level;
        }
        float Ring()
        {
            const float V=A*X+B*Y;
            Y=A*Y-B*X;X=V;return X;
        }
    } Body,Rim,Drop[3];
    std::uint32_t Seed=173423u;
    int NextDrop=0,Voice=0,Tail=0;
    float Flow=0.f,Drain=0.f,Pan=0.f,WantFlow=0.f,WantDrain=0.f,WantPan=0.f;
    float Spray=0.f,Low=0.f,Deep=0.f;
    float Random()
    {
        Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
        return float(Seed&65535u)*(1.f/65536.f);
    }
public:
    struct FStereo {float L,R;};
    void Aim(float Supply,float Emptying,float Bias)
    {
        WantFlow=std::clamp(Supply,0.f,1.f);
        WantDrain=std::clamp(Emptying,0.f,1.f);
        WantPan=std::clamp(Bias,-1.f,1.f);
    }
    void Trip()
    {
        Body.Start(543.f,.133f,.99924f);Rim.Start(1463.f,.064f,.99953f);Tail=33600;
    }
    FStereo Next()
    {
        if(!(WantFlow || WantDrain || Tail || Flow || Drain))return {};
        Flow+=.00048f*(WantFlow-Flow);Drain+=.00028f*(WantDrain-Drain);Pan+=.0012f*(WantPan-Pan);
        if(!WantFlow && Flow<.00001f)Flow=0.f;
        if(!WantDrain && Drain<.00001f)Drain=0.f;
        float V=0.f;
        if(Tail>0){V=Body.Ring()+Rim.Ring();--Tail;}
        if(Flow>0.f || Drain>0.f)
        {
            if(--NextDrop<=0)
            {
                // Irregular bubbles passing a lip, pitched by the size of
                // the pocket. Each decays before being struck again.
                const float R=Random();
                Drop[Voice].Start(617.f+2091.f*R*R,.071f+.073f*Random(),.9976f+.0013f*R);
                Voice=(Voice+1)%3;NextDrop=int((173.f+1471.f*Random())/(.125f+1.6f*Flow));
            }
            const float N=2.f*Random()-1.f;
            Spray+=.43f*(N-Spray);Low+=.107f*(Spray-Low);Deep+=.021f*(Low-Deep);
            V+=Flow*(.042f*(Spray-Low)+Drop[0].Ring()+Drop[1].Ring()+Drop[2].Ring());
            V+=Drain*(.166f*(Low-Deep)+.249f*Deep);
        }
        return {V*(1.f-.52f*Pan),V*(1.f+.52f*Pan)};
    }
};
}
