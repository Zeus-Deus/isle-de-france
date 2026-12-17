#pragma once
#include <algorithm>
#include <array>
#include <cmath>

// A small perturbation on top of the incoming ocean, in metres. Only the
// source is attached to the feet. Its wake occupies fixed world cells. The
// open boundary follows the walker in whole texels, not sub-pixel resamples.
namespace Shore
{
class FStepBath
{
public:
    struct FContact { float X=0,Y=0,Depth=0,Hx=1,Hy=0; };
    static constexpr int N=128, Cells=N*N;
    static constexpr float Dx=.02f;
    static constexpr double Step=1./120.;
    int X0=0,Y0=0,Ticks=0,Clamps=0;
    float Peak=0;
    const float* Field() const { return Position.data(); }
    bool Active() const { return Life>0; }
    void Reset()
    {
        Position.fill(0); Rate.fill(0); Life=Ticks=Clamps=0;
        Peak=0; Accum=0; First=true; Ready=false;
    }
    void Recenter(float X,float Y)
    {
        const int U=int(std::round(X/Dx))-N/2,V=int(std::round(Y/Dx))-N/2;
        if (Ready && std::abs(U-X0)<8 && std::abs(V-Y0)<8) return;
        if (!Ready || std::abs(U-X0)>N/2 || std::abs(V-Y0)>N/2)
        {
            Position.fill(0); Rate.fill(0); Life=0; First=true;
        }
        else if (Life)
        {
            const int Du=U-X0,Dv=V-Y0;
            const auto Shift=[&](FPage& Data)
            {
                Work.fill(0);
                const int Lo=std::max(0,-Du),Hi=std::min(N,N-Du);
                for(int J=std::max(0,-Dv);J<std::min(N,N-Dv);++J)
                    std::copy_n(Data.begin()+(J+Dv)*N+Lo+Du,Hi-Lo,Work.begin()+J*N+Lo);
                Data=Work;
            };
            Shift(Position); Shift(Rate);
        }
        X0=U;Y0=V;Ready=true;
    }
    void Advance(double Elapsed,const FContact& Left,const FContact& Right)
    {
        if (Elapsed<=0. || !Ready) return;
        const FContact Now[]={Left,Right};
        if (First) { Last[0]=Left; Last[1]=Right; First=false; }
        // Sample trajectories between the actual transform updates. The
        // persistent residual keeps the same solver speed through FPS changes.
        const double Dt=std::min(Elapsed,.07);
        Accum+=Dt;
        while(Accum+1.e-10>=Step)
        {
            Accum-=Step;
            const float Mix=std::clamp(float(1.-(Accum+.5*Step)/Dt),0.f,1.f);
            for(int I=0;I<2;++I) Push(Last[I],Now[I],Mix,1.f/float(Dt));
            if(Life>0) Propagate();
        }
        Last[0]=Left;Last[1]=Right;
    }
private:
    using FPage=std::array<float,Cells>;
    FPage Position{},Rate{},Work{};
    FContact Last[2];
    int Life=0;
    double Accum=0.;
    bool First=true,Ready=false;
    void Push(const FContact& A,const FContact& B,float Mix,float InvDt)
    {
        const float Depth=A.Depth+Mix*(B.Depth-A.Depth);
        if(Depth<.001f || Depth>.63f)return;
        const float U=(B.X-A.X)*InvDt,V=(B.Y-A.Y)*InvDt;
        const float Speed=std::sqrt(U*U+V*V);
        if(Speed<.025f || Speed>7.f)return;
        const float Wet=std::clamp(Depth*34.f,0.f,1.f);
        // Dipole pressure: lift water on the entering side, leave a trough
        // behind. The longer toe is more influential as the ankle clears.
        const float Ankle=std::clamp((Depth-.025f)*11.f,0.f,1.f);
        const float X=A.X+Mix*(B.X-A.X),Y=A.Y+Mix*(B.Y-A.Y);
        Life=370;
        // Increment the height-rate, not the height, per 120 Hz step.
        const float Amplitude=Wet*std::min(Speed,2.9f)*.000227f/Speed;
        for(int K=0;K<2;++K)
        {
            const float Forward=K ? .123f:.009f;
            const float CX=(X+B.Hx*Forward)/Dx-float(X0)-.5f;
            const float CY=(Y+B.Hy*Forward)/Dx-float(Y0)-.5f;
            const float Gain=Amplitude*(K ? .86f-.59f*Ankle:1.f);
            const int L=int(CX),T=int(CY);
            for(int J=std::max(2,T-8);J<=std::min(N-3,T+9);++J)
            for(int I=std::max(2,L-8);I<=std::min(N-3,L+9);++I)
            {
                const float PX=I-CX,PY=J-CY;
                const float Bell=std::max(0.f,1.f-(PX*PX+PY*PY)/64.f);
                Rate[J*N+I]+=Gain*(PX*U+PY*V)*Bell*Bell*Bell;
            }
        }
    }
    void Propagate()
    {
        // Linear shallow-water wave speed around a 14 cm column, Courant
        // number ~.49. A lossy apron and a small viscous term suppress
        // boundary reflections and isolated one-texel chatter.
        ++Ticks;
        Work.fill(0.f);
        for(int J=1;J<N-1;++J)for(int I=1;I<N-1;++I)
        {
            const int K=J*N+I;
            const int Edge=std::min(std::min(I,N-1-I),std::min(J,N-1-J));
            const float Fade=std::max(0.f,1.f-Edge*(1.f/17.f));
            const float Lap=Position[K-1]+Position[K+1]+Position[K-N]+Position[K+N]-4.f*Position[K];
            const float Drag=Rate[K-1]+Rate[K+1]+Rate[K-N]+Rate[K+N]-4.f*Rate[K];
            Work[K]=(Rate[K]+.235f*Lap+.033f*Drag)*(.978f-.42f*Fade*Fade);
        }
        Rate=Work;
        for(int K=N;K<Cells-N;++K)
        {
            float Next=Position[K]+Rate[K];
            if(std::abs(Next)>.064f){Next=std::clamp(Next,-.064f,.064f);Rate[K]=0;++Clamps;}
            Peak=std::max(Peak,std::abs(Next));
            Position[K]=Next;
        }
        if(--Life==0){ Position.fill(0); Rate.fill(0); }
    }
};
}
