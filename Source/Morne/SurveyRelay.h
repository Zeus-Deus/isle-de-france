#pragma once
#include "CoreMinimal.h"

class ABeachWalker;
class APlayerController;

// Read once by the pawn. The native keyboard, remote human and semantic
// controller all end up following the same input, movement and contact path.
struct FSurveyInput
{
    enum : uint32
    {
        Forward=1, Back=2, West=4, East=8, Use=16, Notes=32, Home=64,
        Brisk=128, Low=256, Focus=512, Guide=1024, Bounce=2048, Hold=4096,
        Earlier=8192, Later=16384, Left=32768, Right=65536, Up=131072,
        Down=262144, Secondary=524288, HitLight=1048576, Snapshot=2097152, Resume=4194304
    };
    uint32 Held=0, Pressed=0;
    float X=0,Y=0;
    bool Awake=false;
    bool Is(uint32 K) const { return (Held&K)!=0; }
    bool Tap(uint32 K) const { return (Pressed&K)!=0; }
    // Bits 0–4 are the stock human controls. The other eleven belong to
    // the field station, not the adapter or a separate player controller.
    static constexpr uint32 FromAux(uint16 A)
    {
        return (A&1?Low:0u)|(A&2?Secondary:0u)|(A&4?Brisk:0u)|(A&8?Use:0u)|(A&16?Focus:0u)|
            (uint32(A&0x3fe0)<<5)|(A&16384?HitLight:0u)|(A&32768?Resume:0u);
    }
};

class ISurveyRelay
{
public:
    virtual ~ISurveyRelay()=default;
    static TSharedPtr<ISurveyRelay> Open(ABeachWalker& Walker);
    virtual FSurveyInput Read(float Dt,APlayerController& PC)=0;
    virtual void AfterMix()=0;
};
