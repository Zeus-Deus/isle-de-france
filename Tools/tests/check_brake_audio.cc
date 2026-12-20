// The sound of the returning frame belongs to the brake, not to the
// player or the ledger. A listening post can miss events by arriving late.
#include "BrakeRun.h"
#include <cassert>
#include <cstdio>
#include <limits>
#if __has_include("BrakeAudio.h")
#include "BrakeAudio.h"
#endif

int main(int argc,char** argv)
{
#if !__has_include("BrakeAudio.h")
    (void)argc;(void)argv;assert(false && "the brake and heat shutter move in complete silence");
#else
    using namespace Lemuria;
    struct FRead
    {
        double Left=0.,Right=0.,Fall=0.,Rise=0.,AtBed=0.,AtTop=0.,Out=0.,Back=0.,Peak=0.,Jump=0.;
    };
    std::FILE* File=argc==2?std::fopen(argv[1],"wx"):nullptr;
    assert(argc==1 || File);
    auto Listen=[&](int Amount,int Hz,float Range,float Side,bool Save=false)
    {
        FBrakeRun B;FBrakeAudio S;FRead R;
        S.Track(B,1./Hz,Range,Side);
        if(Amount)assert(B.Send(Amount));
        double Last=0.;
        using E=FBrakeRun::EBeat;
        for(int I=0;I<25*Hz;++I)
        {
            B.Tick(1./Hz);S.Track(B,1./Hz,Range,Side);
            for(int J=0;J<48000/Hz;++J)
            {
                auto V=S.Next();
                assert(std::isfinite(V.L+V.R));
                R.Left+=V.L*V.L;R.Right+=V.R*V.R;
                R.Peak=std::max(R.Peak,std::abs(double(V.L)));
                R.Jump=std::max(R.Jump,std::abs(V.L-Last));Last=V.L;
                const double P=V.L*V.L+V.R*V.R;
                if(B.Beat()==E::Lower && B.Down()>.2 && B.Down()<.8)R.Fall+=P;
                if(B.Beat()==E::Return && B.Down()>.2 && B.Down()<.8)R.Rise+=P;
                if(B.Beat()==E::Set && B.Age()<.145)R.AtBed+=P;
                if(B.Beat()==E::Seat && B.Age()<.145)R.AtTop+=P;
                if(B.Beat()==E::Pass && B.Age()>1.4 && B.Age()<2.49)R.Out+=P;
                if(B.Beat()==E::Return && B.Age()>.9 && B.Age()<2.27)R.Back+=P;
                if(Save && File){const float Sample[]={V.L,V.R};assert(std::fwrite(Sample,sizeof(float),2,File)==2);}
            }
        }
        assert(B.Free() && B.Received()==unsigned(Amount));
        auto Tail=S.Next();assert(Tail.L==0.f && Tail.R==0.f);
        if(!Amount || !(Range>=0.f && Range<14.f))assert(!R.Left && !R.Right);
        else
        {
            std::printf("%d discs at %d Hz range %.1f: fall %.5f rise %.5f stop %.5f %.5f cabinet %.5f %.5f peak %.4f jump %.4f\n",Amount,Hz,Range,R.Fall,R.Rise,R.AtBed,R.AtTop,R.Out,R.Back,R.Peak,R.Jump);
            assert(R.Fall>.0003 && R.Rise>.0003 && R.AtBed>.0003 && R.AtTop>.0003 && R.Out>.0003 && R.Back>.0003);
            assert(R.Peak<.26 && R.Jump<.075);
        }
        return R;
    };
    Listen(0,30,1.f,0.f);Listen(2,30,18.f,.9f);Listen(1,60,-.1f,0.f);
    Listen(2,30,std::numeric_limits<float>::quiet_NaN(),0.f);
    for(int Rate:{15,30,60,120})
    {
        auto A=Listen(1,Rate,1.2f,-.78f),B=Listen(2,Rate,1.2f,.78f,Rate==60);
        assert(A.Left>A.Right*2.7 && B.Right>B.Left*2.7 && A.Peak>.018 && B.Peak>.009);
        assert(B.AtBed>A.AtBed*1.14 && B.Fall>A.Fall*1.02);
    }
    auto Near=Listen(1,60,1.f,0.f),Far=Listen(1,60,10.f,0.f);
    assert(Far.Left<Near.Left*.09 && Far.Left>0.);
    FBrakeRun B;FBrakeAudio Late;assert(B.Send(2));B.Tick(9.25);
    assert(B.Beat()==FBrakeRun::EBeat::Set);
    Late.Track(B,.05,.7f,0.f);
    for(int I=0;I<6400;++I){auto V=Late.Next();assert(!V.L && !V.R);}
    Late.Track(B,0.,.7f,0.f);B.Tick(49.);Late.Track(B,49.,.7f,0.f);
    for(int I=0;I<9600;++I){auto V=Late.Next();assert(!V.L && !V.R);}
    if(File)assert(!std::fclose(File));
#endif
}
