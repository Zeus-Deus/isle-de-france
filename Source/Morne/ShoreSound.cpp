#include "ShoreSound.h"
#include "Components/AudioComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWaveProcedural.h"

bool FShoreSound::Start(UAudioComponent* Component,bool Offline)
{
    const TCHAR* Names[]={TEXT("Swash.pcm"),TEXT("Filao.pcm"),TEXT("Wade.pcm"),TEXT("Grit.pcm")};
    for (int32 I=0;I<4;I++)
    {
        if (!FFileHelper::LoadFileToArray(Samples[I],*(FPaths::ProjectContentDir()/TEXT("Field")/Names[I])) || Samples[I].Num()<4 || Samples[I].Num()%4!=0) return false;
    }
    if (Samples[2].Num()!=8*24000*4 || Samples[3].Num()!=8*24000*4) return false;
    if (!Offline)
    {
        USoundWaveProcedural* Generator=NewObject<USoundWaveProcedural>(Component);
        Generator->SetSampleRate(48000);
        Generator->NumChannels=2;
        Generator->Duration=INDEFINITELY_LOOPING_DURATION;
        Generator->bLooping=false;
        Component->SetSound(Generator);
        Component->bAllowSpatialization=false;
        Component->SetUISound(false);
        Wave=Generator;
        Bus=Component;
        TArray<int16> Prime;
        Paint(6200,Prime);
        Generator->QueueAudio(reinterpret_cast<const uint8*>(Prime.GetData()),Prime.Num()*2);
        Component->Play();
    }
    UE_LOG(LogTemp,Display,TEXT("SHORE sound %s loaded stereo 48 kHz"),Offline?TEXT("offline"):TEXT("live"));
    return true;
}

void FShoreSound::Update(float Ground,float Pace,double Yaw,int32 Steps,bool Enabled)
{
    AimMix=Enabled ? 1.f:0.f;
    AimPan=FMath::Cos(FMath::DegreesToRadians(Yaw));
    AimDistance=.16f+.57f*FMath::Exp(-FMath::Max(0.f,Ground)*.026f);
    AimGust=.083f+.42f*FMath::Clamp((Ground-25.f)/70.f,0.f,1.f);
    if (Steps!=StepIndex)
    {
        StepIndex=Steps;
        Contact=Ground<3.f ? 2:3;
        Sample=0;
        Impact=(Contact==2 ? .54f : .335f)*FMath::Clamp(.32f+Pace,.44f,1.26f);
    }
    if (Wave.IsValid() && Bus.IsValid() && Bus->IsPlaying())
    {
        const int32 Needed=5800-Wave->GetAvailableAudioByteCount()/4;
        if (Needed>512)
        {
            TArray<int16> Block;
            Paint(Needed,Block);
            Wave->QueueAudio(reinterpret_cast<const uint8*>(Block.GetData()),Block.Num()*2);
        }
    }
}

float FShoreSound::Read(int32 Track,int64 Index,int32 Channel) const
{
    const auto& T=Samples[Track];
    const auto C=reinterpret_cast<const int16*>(T.GetData());
    return C[2*(Index%(T.Num()/4))+Channel]*(1.f/32768.f);
}

void FShoreSound::Paint(int32 Frames,TArray<int16>& Out)
{
    const int32 First=Out.AddUninitialized(Frames*2);
    for (int32 I=0; I<Frames; ++I,++Cursor)
    {
        Pan+=(AimPan-Pan)*.00072f;
        Distance+=(AimDistance-Distance)*.00035f;
        Gust+=(AimGust-Gust)*.00027f;
        Mix+=(AimMix-Mix)*.00096f;
        for (int32 C=0;C<2;++C)
        {
            const float Side=C==0 ? 1.f:-1.f;
            float L=Read(0,Cursor,C)*Distance*(1.f+.42f*Pan*Side);
            L+=Read(1,Cursor,C)*Gust*(1.f-.32f*Pan*Side);
            if (Contact>=0)
            {
                const int32 Offset=((StepIndex*5+StepIndex/5)%8)*24000;
                L+=Read(Contact,Offset+Sample,C)*Impact*(1.f+((StepIndex&1)?-.105f:.105f)*Side);
            }
            const float Ramp=FMath::Min(1.f,float(Cursor)/4000.f);
            Out[First+I*2+C]=int16(FMath::Clamp(L*Mix*Ramp,-.96f,.96f)*32767.f);
        }
        if (Contact>=0 && ++Sample>=24000) Contact=-1;
    }
}

bool FShoreSound::WriteWave(const FString& Path,const TArray<int16>& Track)
{
    TArray<uint8> Buffer;
    auto Text=[&](const ANSICHAR* Data){ Buffer.Append(reinterpret_cast<const uint8*>(Data),4); };
    auto UInt=[&](uint32 V,int32 N=4){for (int32 J=0;J<N;++J) Buffer.Add(uint8(V>>(J*8)));};
    Text("RIFF"); UInt(36+Track.Num()*2);Text("WAVE");Text("fmt "); UInt(16); UInt(1,2);UInt(2,2);
    UInt(48000);UInt(192000);UInt(4,2);UInt(16,2);Text("data");UInt(Track.Num()*2);
    Buffer.Append(reinterpret_cast<const uint8*>(Track.GetData()),Track.Num()*2);
    return FFileHelper::SaveArrayToFile(Buffer,*Path);
}
