#include "ShoreSound.h"
#include "ContactDial.h"
#include "Components/AudioComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWaveProcedural.h"

bool FShoreSound::Start(UAudioComponent* Component,bool Offline,bool Expedition,float Gain)
{
    // The priming block must already respect a saved mute.
    Mix=AimMix=Gain;
    const TCHAR* Names[]={TEXT("Swash.pcm"),TEXT("Filao.pcm"),TEXT("Wade.pcm"),TEXT("Grit.pcm"),
        TEXT("Copse.pcm"),TEXT("Updraft.pcm"),TEXT("Litter.pcm"),TEXT("Ledge.pcm"),TEXT("Rig.pcm"),
        TEXT("Idle.pcm"),TEXT("Drive.pcm"),TEXT("Hull.pcm"),TEXT("Under.pcm"),TEXT("Regulator.pcm"),TEXT("WaterKit.pcm"),
        TEXT("Fall.pcm"),TEXT("Siphon.pcm"),TEXT("Court.pcm"),TEXT("Seal.pcm"),TEXT("Reply.pcm")};
    constexpr int32 Seconds[]={11,13,29,43,13,8,31,47,37,12,12};
    static_assert(UE_ARRAY_COUNT(Names)==TrackCount && UE_ARRAY_COUNT(Seconds)==TrackCount-IdleTrack);
    Upland=Expedition;
    for (int32 I=0;I<(Upland?TrackCount:4);I++)
    {
        if (!FFileHelper::LoadFileToArray(Samples[I],*(FPaths::ProjectContentDir()/TEXT("Field")/Names[I])) || Samples[I].Num()<4 || Samples[I].Num()%4!=0) return false;
        if(I>=IdleTrack && Samples[I].Num()!=Seconds[I-IdleTrack]*48000*4)return false;
    }
    if (Samples[2].Num()!=8*24000*4 || Samples[3].Num()!=8*24000*4) return false;
    if(Upland && (Samples[4].Num()!=71*48000*4 || Samples[5].Num()!=53*48000*4 ||
        Samples[6].Num()!=8*24000*4 || Samples[7].Num()!=8*24000*4 || Samples[8].Num()!=8*48000*4))return false;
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

void FShoreSound::Update(float Ground,float Pace,double Yaw,int32 Steps,float Gain,double Inland,bool Climbing,float Airspeed)
{
    AimMix=Gain;
    AimPan=FMath::Cos(FMath::DegreesToRadians(Yaw));
    AimDistance=.16f+.57f*FMath::Exp(-FMath::Max(0.f,Ground)*.026f);
    AimGust=.083f+.42f*FMath::Clamp((Ground-25.f)/70.f,0.f,1.f);
    if(Upland)
    {
        AimRange=FMath::SmoothStep(19.f,38.f,float(Inland));
        const float Air=Climbing?1.f:FMath::SmoothStep(4600.f,17800.f,Ground);
        const float Summit=Climbing?0.f:FMath::SmoothStep(20400.f,24200.f,Ground);
        AimWood=FMath::Lerp(FMath::Lerp(.43f,.17f,Air),.018f,Summit);
        AimWind=FMath::Lerp(FMath::Lerp(.035f,.45f,Air),.55f,Summit);
        AimSail=Airspeed>0.f?1.f:0.f;
        if(AimSail>0.f)
        {
            // Losing the trees should sound different from walking back
            // through them. Keep the surf in the distance until touchdown.
            AimRange=1.f;AimWood=0.f;
            AimWind=.36f+.30f*FMath::SmoothStep(3.2f,13.66f,Airspeed);
        }
    }
    // A rung or deck strike comes from Skiff. Consume the counter without
    // changing the slot or stereo bias of a shore contact still ringing.
    if(Afloat)StepIndex=Steps;
    if (Steps!=StepIndex)
    {
        StepIndex=Steps;
        Foot=Steps;
        if(Upland && Inland>24.)
        {
            const bool Stone=Climbing || Ground>16100.f;
            const int32 Pick=Stone?Steps%4:(Steps*5+Steps/5)%8;
            const float Level=Climbing?.284f:.335f*FMath::Clamp(.32f+Pace,.44f,1.26f);
            Cue(Stone?7:6,Pick,Level,(Steps&1)?-.105f:.105f);
        }
        else
        {
            Contact=Ground<3.f ? 2:3;
            Sample=0;
            Impact=(Contact==2 ? .54f : .335f)*FMath::Clamp(.32f+Pace,.44f,1.26f);
        }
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

void FShoreSound::Cue(int32 Track,int32 Slot,float Level,float Bias)
{
    if(!Upland || Slot<0 || Slot>7)return;
    const int32 Length=Track==8?48000:24000;
    Foley[Voice++%4]=FCue{Track,Slot*Length,Length,0,Level,Bias};
}

// Ramps run on the sample clock. Repeating an unchanged target must not
// restart its ramp. Snap the last frame for a true bypass at rest.
void FShoreSound::FFade::To(float Target,int32 Frames)
{
    if(Target==Aim)return;
    Aim=Target;Left=Frames;Delta=(Target-Value)/Frames;
}

void FShoreSound::FFade::Advance()
{
    if(Left>0)
    {
        --Left;
        Value=Aim-Left*Delta;
    }
}

void FShoreSound::FLoop::Tune(float Rate,bool Silent)
{
    Pitch.To(Rate,Silent?1:1920);
}

void FShoreSound::FLoop::Advance(int32 Length)
{
    Pitch.Advance();
    Frame+=Pitch.Value;
    if(Frame>=Length)Frame-=Length;
}

float FShoreSound::Loop(int32 Track,double Frame,int32 Channel) const
{
    const auto& T=Samples[Track];
    const auto Data=reinterpret_cast<const int16*>(T.GetData());
    const int32 A=int32(Frame),B=A+1==T.Num()/4?0:A+1;
    return FMath::Lerp(float(Data[2*A+Channel]),float(Data[2*B+Channel]),float(Frame-A))*(1.f/32768.f);
}

void FShoreSound::Ocean(float Metres,float Board,float Throttle,float Revs,float Speed,float Slam,float Side,float Under,bool Regulator)
{
    if(!Upland)return;
    Afloat=Board>0.f || Under>0.f;
    Wet.To(FMath::Clamp(Under,0.f,1.f),2880);
    if(Regulator && !Gas.Audible())BreathFrame=0;
    Gas.To(Regulator?.29f:0.f,Regulator?2400:4800);

    const float Deck=FMath::Clamp(Board,0.f,1.f);
    const float D=FMath::Max(0.f,Metres)*(1.f-Deck);
    const float Power=FMath::Clamp(FMath::Abs(Throttle),0.f,1.f);
    const float Way=FMath::Clamp(Speed/11.f,0.f,1.f);
    const float Reach=32.f+44.f*Power;
    const float Motor=Revs>0.f?(1.f-FMath::SmoothStep(.60f*Reach,Reach,D))/(1.f+.26f*D):0.f;
    const float Alongside=(1.f-FMath::SmoothStep(7.f,15.f,D))/(1.f+.24f*D);
    if(!Boat && Alongside==0.f && Motor==0.f)return;

    // Blend by propeller load, with a little flywheel carry on lift-off.
    // Compress the pitch range between the two recorded working points.
    const float Load=FMath::SmoothStep(.04f,.44f,.78f*Power+.22f*FMath::SmoothStep(950.f,2550.f,Revs));
    if(Motor>0.f)
    {
        constexpr float IdleRPM=146.f*60.f/11.f;
        const float Low=Revs<IdleRPM?Revs/IdleRPM:1.f+(Revs-IdleRPM)*.00035f;
        const float High=Revs<3000.f?.64f+(Revs-1200.f)*(.19333333f/1800.f):Revs/3600.f;
        Neutral.Tune(FMath::Clamp(Low,.88f,1.42f),!IdleGain.Audible());
        Loaded.Tune(FMath::Clamp(High,.64f,1.42f),!DriveGain.Audible());
    }
    IdleGain.To(.31f*Motor*FMath::Sqrt(1.f-Load),3840);
    DriveGain.To((.34f+.05f*Power)*Motor*FMath::Sqrt(Load),3840);
    const float Astern=Throttle<0.f?.055f*Power:0.f;
    Wash.To(Alongside*(.12f+.21f*Way+Astern),4800);
    Draft.To(Deck*Way*.145f,6240);
    Cover.To(Deck*(.84f+.04f*Way),6720);
    Bearing.To(FMath::Clamp(Side,-1.f,1.f)*(.59f-.38f*Deck),1200);
    Strike=FMath::Max(Strike,Alongside*FMath::Clamp(Slam,0.f,1.f));
    Boat=true;
}

void FShoreSound::Refuge(float Fall, float Pipes, float Inside, float Air, float Bias)
{
    if(!Upland)return;
    // Ocean resets the flag each draw. A dry tread in the buried chamber
    // rings on stone, not the beach gravel at the same world elevation.
    Afloat=Afloat || Inside>0.f;
    Debris.To(FMath::Clamp(Fall,0.f,1.f),4800);
    Draw.To(FMath::Clamp(Pipes,0.f,1.f),4800);
    Roof.To(FMath::Clamp(Inside,0.f,1.f),6720);
    ClearAir.To(FMath::Clamp(Air,0.f,1.f),2880);
    BankPan.To(.20f*FMath::Clamp(Bias,-1.f,1.f),1200);
}

void FShoreSound::AdvanceBoat()
{
    IdleGain.Advance();DriveGain.Advance();Wash.Advance();
    Draft.Advance();Cover.Advance();Bearing.Advance();
    Slap+=.005f*(Strike-Slap);
    Strike*=.9998f;
    if(Strike<.00001f)Strike=0.f;
    if(Slap<.00001f && Strike==0.f)Slap=0.f;
    Boat=IdleGain.Audible() || DriveGain.Audible() || Wash.Audible() || Cover.Audible() || Draft.Audible() || Slap>0.f;
}

void FShoreSound::Skiff(int32 Slot)
{
    if(!Upland || Slot<0 || Slot>7)return;
    constexpr float Gains[]={.34f,.31f,.29f,.36f,.36f,.32f,.38f,.35f};
    // Do not steal a ringing contact from the shore or cut a splash in half.
    for(auto& F:Kit)if(F.Track<0)
    {
        KitTail=48000;
        if(Slot==0 && IdleGain.Value==0.f && DriveGain.Value==0.f)Starter=31680;
        F=FCue{KitTrack,Slot*48000,48000,0,Gains[Slot],0.f};
        break;
    }
}

void FShoreSound::BeginResponse()
{
    if(Upland && ResponseAt<0)ResponseAt=0;
}

void FShoreSound::Seal(int32 Slot)
{
    if(!Upland || Slot<0 || Slot>5)return;
    constexpr float Gains[]={.23f,.245f,.16f,.21f,.285f,.27f};
    // Let repeated actions ring across the waterline without stealing a tail.
    for(auto& F:Hardware)if(F.Track<0)
    {
        SealTail=96000;
        F=FCue{SealTrack,Slot*96000,96000,0,Gains[Slot],0.f};
        break;
    }
}

void FShoreSound::Rig(int32 Slot)
{
    constexpr float Gains[]={.32f,.34f,.30f,.28f,.28f,.32f,.29f,.39f};
    if(Slot>=0 && Slot<8)Cue(8,Slot,Gains[Slot]);
}

void FShoreSound::Handle(int Action)
{
    if(Upland && (Action==6 || Action==7)){Cue(7,4+(HandIndex++%4),.334f,Action==6?.13f:-.13f);return;}
    Gesture=Action;GestureSample=0;Fibre=0;
}

float FShoreSound::Detail()
{
    if(!Gesture)return 0.f;
    const float T=GestureSample++/48000.f;
    if(T>.56f){Gesture=0;return 0.f;}
    Salt^=Salt<<13; Salt^=Salt>>17; Salt^=Salt<<5;
    const float Noise=float(Salt&0xffffu)/32768.f-1.f;
    const float Previous=Fibre;
    Fibre+=(Noise-Fibre)*(Gesture==1?.35f:.62f);
    const float Air=Fibre-Previous*.84f;
    const auto Pulse=[&](float Start,float Decay,float Note)
    {
        float U=T-Start;
        if(U<0)return 0.f;
        return FMath::Exp(-Decay*U)*FMath::Min(1.f,U*7000.f)*(.32f*FMath::Sin(2.f*PI*Note*U)+1.2f*Air);
    };
    if(Gesture==1)
    {
        const float Envelope=FMath::Sin(12.1f*FMath::Min(T,.259f));
        const float Fold=FMath::Sin(51.5f*T+.37f*FMath::Sin(118.f*T));
        return Envelope*Envelope*(.107f+.063f*Fold)*Air+.06f*Pulse(.232f,48.f,326.f);
    }
    if(Gesture==2)return .29f*Pulse(.002f,145.f,518.f)+.18f*Pulse(.041f,99.f,911.f)+.091f*Pulse(.111f,52.f,225.f);
    if(Gesture==3)return .081f*Pulse(0,167.f,845.f);
    if(Gesture==5)
    {
        // Tension the webbing, then let the catch hit the keeper.
        const float Tug=FMath::Sin(PI*FMath::Min(1.f,T/.215f));
        const float Ring=FMath::Max(0.f,T-.192f);
        return .129f*Tug*Tug*Fibre+.138f*Pulse(.143f,84.f,1296.f)+.34f*Pulse(.192f,98.f,2138.f)
             +.071f*FMath::Sin(PI*3974.f*Ring)*FMath::Exp(-28.f*Ring);
    }
    if(Gesture==6 || Gesture==7)
    {
        const float Drag=FMath::Sin(PI*FMath::Min(1.f,T/.17f));
        return .081f*Pulse(.013f,67.f,Gesture==6?163.f:194.f)+.054f*Fibre*Drag*Drag;
    }
    return .099f*Pulse(.034f,83.f,304.f)+.063f*Pulse(.162f,61.f,219.f);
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
        Range+=(AimRange-Range)*.000024f;
        Wood+=(AimWood-Wood)*.000026f;
        Wind+=(AimWind-Wind)*.000026f;
        Sail+=(AimSail-Sail)*.000028f;
        const float FarSwash=FMath::Lerp(FMath::Lerp(Distance,.063f+.086f*Wood,Range),.07f,Sail);
        const float FarTrees=FMath::Lerp(Gust,.021f+.148f*Wood,Range)*(1.f-Sail);
        const float Action=Detail();
        const auto Branch=Rill.Next();
        const auto Office=Intake.Next();
        const auto Freight=BrakeSound.Next();
        const auto Line=WindSound.Next();
        const auto Calls=CanopySound.Next();
        if(Boat)AdvanceBoat();
        const float Catch=Starter>0?FMath::Clamp(1.f-Starter/9600.f,0.f,1.f):1.f;
        const bool Water=Wet.Audible() || Gas.Audible();
        if(Water){Wet.Advance();Gas.Advance();}
        const bool Chamber=Debris.Audible() || Draw.Audible() || Roof.Audible() || ClearAir.Audible();
        BankPan.Advance();
        float Roar=.41f;
        if(Chamber)
        {
            Debris.Advance();Draw.Advance();Roof.Advance();ClearAir.Advance();
            // Trade the open reef for the local current, not two layered roars.
            Roar-=FMath::Max(.145f*Debris.Value,.20f*FMath::Max(Draw.Value,Roof.Value));
            Roar*=1.f-ClearAir.Value;
        }
        for (int32 C=0;C<2;++C)
        {
            const float Side=C==0 ? 1.f:-1.f;
            float L=Read(0,Cursor,C)*FarSwash*(1.f+.42f*Pan*Side);
            L+=Read(1,Cursor,C)*FarTrees*(1.f-.32f*Pan*Side);
            float Exterior=0.f;
            if(Upland)
            {
                L+=Range*(Read(4,Cursor,C)*Wood+Read(5,Cursor,C)*Wind);
                if(Boat)
                {
                    L*=1.f-Cover.Value;
                    L+=Draft.Value*Read(5,Cursor,C);
                    float Hull=(Wash.Value+.23f*Slap)*Read(HullTrack,Cursor,C);
                    if(IdleGain.Value>0.f)Hull+=Catch*IdleGain.Value*Loop(IdleTrack,Neutral.Frame,C);
                    if(DriveGain.Value>0.f)Hull+=Catch*DriveGain.Value*Loop(DriveTrack,Loaded.Frame,C);
                    L+=Hull*(1.f-Bearing.Value*Side);
                }
                Exterior=L;
                for(const FCue& F:Foley)if(F.Track>=0)L+=Read(F.Track,F.Start+F.At,C)*F.Gain*(1.f+F.Bias*Side);
            }
            L+=Action*(1.f-.071f*Side);
            L+=C==0?Branch.L:Branch.R;
            L+=C==0?Office.L:Office.R;
            L+=C==0?Freight.L:Freight.R;
            L+=C==0?Line.L:Line.R;
            L+=C==0?Calls.L:Calls.R;
            if (Contact>=0)
            {
                const int32 Offset=((Foot*5+Foot/5)%8)*24000;
                L+=Read(Contact,Offset+Sample,C)*Impact*(1.f+((Foot&1)?-.105f:.105f)*Side);
            }
            if(Water)
            {
                // The surface occludes air, not the demand valve, clicks
                // in the reef or the entry/breach recorded in the kit.
                Shade[C]+=.080f*(L-Shade[C]);
                Deep[C]+=.080f*(Shade[C]-Deep[C]);
                L+=Wet.Value*(.18f*Deep[C]-L+Roar*Read(UnderTrack,Cursor,C));
                if(Gas.Value>0.f)L+=Gas.Value*Read(GasTrack,BreathFrame,C);
                // Match the exterior path separately. Keep the original filter
                // history intact when surfacing under cover and diving again.
                OuterShade[C]+=.080f*(Exterior-OuterShade[C]);
                OuterDeep[C]+=.080f*(OuterShade[C]-OuterDeep[C]);
                Exterior+=Wet.Value*(.18f*OuterDeep[C]-Exterior);
            }
            if(Chamber)
            {
                L-=Roof.Value*Exterior;
                // Natural-rate loops keep their phase even during silent crossings.
                float Current=0.f;
                if(Debris.Value>0.f)Current+=Read(FallTrack,Cursor,C)*Debris.Value*(.23f-.155f*Draw.Value);
                if(Draw.Value>0.f)Current+=Read(SiphonTrack,Cursor,C)*Draw.Value*.19f;
                L+=Current*(1.f-BankPan.Value*Side)*(1.f-ClearAir.Value);
                if(ClearAir.Value>0.f)L+=Read(CourtTrack,Cursor,C)*ClearAir.Value*.31f;
            }
            if(KitTail>0)for(const auto& F:Kit)if(F.Track>=0)
            {
                // Crank, stop and deck strikes belong outside. Keep the
                // ladder, latch and waterline contacts at the listener.
                const int32 Event=F.Start/48000;
                const bool Outside=Event<2 || Event==3 || Event==4;
                L+=Read(F.Track,F.Start+F.At,C)*F.Gain*(Outside?1.f-Roof.Value:1.f);
            }
            if(SealTail>0)for(const auto& F:Hardware)if(F.Track>=0)L+=Read(F.Track,F.Start+F.At,C)*F.Gain;
            if(ResponseAt>=0)for(int32 Slot=0;Slot<3;++Slot)
            {
                const int32 At=Lemuria::FContactDial::Frame(ResponseAt,Slot);
                if(At>=0)L+=Read(ReplyTrack,At,C)*.215f;
            }
            // Preserve ordinary dynamics. Only coincident loud transients
            // on the marine mix approach this unity-slope knee (limit .90).
            if((Boat || Water || Chamber || KitTail>0 || SealTail>0) && FMath::Abs(L)>.72f)
            {
                const float Excess=FMath::Abs(L)-.72f;
                L=(L>0.f?1.f:-1.f)*(.72f+.18f*Excess/(.18f+Excess));
            }
            const float Ramp=FMath::Min(1.f,float(Cursor)/4000.f);
            Out[First+I*2+C]=int16(FMath::Clamp(L*Mix*Ramp,-.96f,.96f)*32767.f);
        }
        // Both channels read the same fractional frame before advancing.
        if(Boat)
        {
            if(IdleGain.Value>0.f)Neutral.Advance(Samples[IdleTrack].Num()/4);
            if(DriveGain.Value>0.f)Loaded.Advance(Samples[DriveTrack].Num()/4);
        }
        if(Starter>0)--Starter;
        if(ResponseAt>=0 && ++ResponseAt>=Lemuria::FContactDial::Length)ResponseAt=-1;
        if(Water && Gas.Value>0.f && ++BreathFrame==13*48000)BreathFrame=0;
        if(KitTail>0)
        {
            --KitTail;
            for(auto& F:Kit)if(F.Track>=0 && ++F.At>=F.Length)F.Track=-1;
        }
        if(SealTail>0)
        {
            --SealTail;
            for(auto& F:Hardware)if(F.Track>=0 && ++F.At>=F.Length)F.Track=-1;
        }
        if (Contact>=0 && ++Sample>=24000) Contact=-1;
        if(Upland)for(auto& F:Foley)if(F.Track>=0 && ++F.At>=F.Length)F.Track=-1;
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
