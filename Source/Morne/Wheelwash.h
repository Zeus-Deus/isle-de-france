#pragma once
#include <cmath>
#include <algorithm>
#include <vector>

namespace Lemuria
{
// Inertial 60 m patch. Changing course moves the pressure source, not the
// waves already radiating from it. World metres, independent of eye angle.
struct FWheelwash
{
    static constexpr int N=320,Cells=N*N;
    static constexpr double Dx=.1875,Tick=1./36.;
    struct FSample {float Height=0,Velocity=0,Foam=0;};
    std::vector<FSample> Water,Temp;
    int X0=0,Y0=0;
    double Quiet=0.,Remainder=0.,LastX=0.,LastY=0.,LastYaw=0.;
    bool Touched=false;
    bool Alive() const {return Touched;}
    void Reset()
    {
        Touched=false;Quiet=Remainder=0.;
        std::fill(Water.begin(),Water.end(),FSample{});
    }
    FSample At(double X,double Y) const
    {
        const int I=int(std::floor(X/Dx))-X0,J=int(std::floor(Y/Dx))-Y0;
        return Touched && I>=0 && J>=0 && I<N && J<N?Water[I+J*N]:FSample{};
    }
    void Wave(double X,double Y,double Yaw,double Speed,double Gas,double Impact)
    {
        const int U=int(std::floor(X/Dx))-N/2,V=int(std::floor(Y/Dx))-N/2;
        const int DI=U-X0,DJ=V-Y0;
        const int Start=std::max(1,1-DI),End=std::min(N-1,N-1-DI);
        const int Base=std::max(1,1-DJ),Top=std::min(N-1,N-1-DJ);
        // Centred damped height equation. Propagation speed 2.67 m/s,
        // Courant number .395; cap high-frequency energy at the boundary.
        std::fill(Temp.begin(),Temp.end(),FSample{});
        for(int J=Base;J<Top;++J)
        {
            const int Offset=J*N,Old=Offset+DJ*N+DI;
            const int Edge=std::min(J,N-1-J);
            for(int I=Start;I<End;++I)
            {
                const auto* A=Water.data()+Old+I;
                const float Lap=A[-1].Height+A[1].Height+A[-N].Height+A[N].Height-4.f*A->Height;
                const float Air=A[-1].Foam+A[1].Foam+A[-N].Foam+A[N].Foam-4.f*A->Foam;
                const float Rim=std::min(1.f,.06667f*std::min(Edge,std::min(I,N-1-I)));
                auto& B=Temp[Offset+I];
                B.Velocity=(.968f*A->Velocity+.15625f*Lap)*Rim;
                B.Height=(A->Height+B.Velocity)*.997f*Rim;
                B.Foam=(A->Foam+.044f*Air)*.983f*Rim;
            }
        }
        X0=U;Y0=V;Water.swap(Temp);
        const double C=std::cos(Yaw),S=std::sin(Yaw);
        const double Power=std::min(1.,std::abs(Speed)/8.6),Shaft=std::min(1.,std::abs(Gas));
        // A loaded fine entry forces water outward; its lower-pressure
        // shoulder and transom take it back. No continuing DC volume source.
        auto Stamp=[&](double Xs,double Ys,double Ax,double Ay,double Kick,double Air)
        {
            const double M=(X+C*Xs-S*Ys)/Dx-X0-.5,L=(Y+S*Xs+C*Ys)/Dx-Y0-.5;
            const int Radius=int(std::ceil(2.85*std::max(Ax,Ay)/Dx));
            for(int J=int(L)-Radius;J<=int(L)+Radius;++J)for(int I=int(M)-Radius;I<=int(M)+Radius;++I)
            {
                const double A=((I-M)*C+(J-L)*S)*Dx/Ax,B=((J-L)*C-(I-M)*S)*Dx/Ay,Q=A*A+B*B;
                if(Q>8.)continue;
                auto& H=Water[J*N+I];
                const double Envelope=std::exp(-Q);
                H.Velocity+=float(Kick*(1.-Q)*Envelope);
                H.Foam+=float((1.-H.Foam)*Air*Envelope);
            }
        };
        const double Load=Power*Power;
        for(int Side:{-1,1})
        {
            Stamp(1.71,.676*Side,.68,.39,.0205*Load+.007*Impact*Power,.218*Load+.16*Impact*Power);
            Stamp(.42,.855*Side,.61,.42,-.010*Load,.086*Load);
            Stamp(-1.65,.751*Side,.47,.33,.017*Load,.322*Load);
        }
        Stamp(-2.66,0.,.577,.35,-.0073*Shaft,.58*Shaft);
    }
    void Step(double X,double Y,double Yaw,double Speed,double Gas,double Impact,double Dt)
    {
        if(Dt<=0.)return;
        if(std::abs(Speed)<.16 && std::abs(Gas)<.025)
        {
            if(!Touched)return;
            Quiet+=Dt;
            if(Quiet>12.){Reset();return;}
        }
        else Quiet=0.;
        if(Touched && std::hypot(X-LastX,Y-LastY)>8.)Reset();
        if(!Touched)
        {
            Touched=true;LastX=X;LastY=Y;LastYaw=Yaw;
            X0=int(std::floor(X/Dx))-N/2;Y0=int(std::floor(Y/Dx))-N/2;
            Water.resize(Cells);Temp.resize(Cells);
        }
        Remainder+=Dt;
        while(Remainder>=Tick)
        {
            Remainder-=Tick;
            const double T=1.-Remainder/Dt;
            Wave(LastX+(X-LastX)*T,LastY+(Y-LastY)*T,LastYaw+std::remainder(Yaw-LastYaw,6.28318530718)*T,Speed,Gas,Impact);
        }
        LastX=X;LastY=Y;LastYaw=Yaw;
    }
};
}
