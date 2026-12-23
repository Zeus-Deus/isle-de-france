#include "BeachRecorder.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "Spur.h"
#include "Downwind.h"
#include "Skiff.h"
#include "ShoreLinear.h"
#include "ShoreSound.h"
#include "ShoreStand.h"
#include "AssetCompilingManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ContentStreaming.h"
#include "Engine/Engine.h"
#include "Engine/DirectionalLight.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "ImageUtils.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/EngineVersion.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "HAL/PlatformProperties.h"
#include "RenderUtils.h"
#include "RenderingThread.h"
#include "RHIGlobals.h"
#include "UnrealClient.h"

namespace
{
    int32 Pending()
    {
#if WITH_EDITOR
        return FAssetCompilingManager::Get().GetNumRemainingAssets();
#else
        return 0;
#endif
    }
    void Drain()
    {
#if WITH_EDITOR
        FAssetCompilingManager::Get().FinishAllCompilation();
#endif
    }
    int32 CVar(const TCHAR* Name)
    {
        if (auto* C=IConsoleManager::Get().FindConsoleVariable(Name)) return C->GetInt();
        return -1;
    }
    double Ease(double A,double B,double T)
    {
        const double U=FMath::Clamp((T-A)/(B-A),0.,1.);
        return U*U*(3.-2.*U);
    }
}

FBeachRecorder::FBeachRecorder(ABeachWalker* Player) : Walker(Player) {}
FBeachRecorder::~FBeachRecorder() { Close(); }

void FBeachRecorder::Prepare()
{
    const TCHAR* Cmd=FCommandLine::Get();
    FParse::Value(Cmd,TEXT("MorneTake="),Output);
    Route=TEXT("sun");
    FParse::Value(Cmd,TEXT("Route="),Route);
    FParse::Value(Cmd,TEXT("Shots="),Length);
    FParse::Value(Cmd,TEXT("Rate="),Rate);
    FParse::Value(Cmd,TEXT("Prewarm="),WarmTarget);
    WarmTarget=FMath::Max(WarmTarget,64);
    bInput=Route==TEXT("input") || Route==TEXT("relight") || Route==TEXT("switch") || Route==TEXT("guide") || Route==TEXT("handover") || Route==TEXT("exposure") || Route==TEXT("inspect");
    bInput|=Route==TEXT("archive") || Route==TEXT("notch") || Route==TEXT("clearing");
    const bool Offshore=Route==TEXT("reeftrip") || Route==TEXT("tideline");
    if(Route==TEXT("tideline"))Tide=TEXT("frame,x,y,z,inside,target,back,stand,load,first,last,head,phase,handle,contact,gap,mask,light,tilt,pressure,crank,left_sole,right_sole,loose_fins,fingers,stowage,sensor,sample_at,vane_deg,pivot_mm,ring_x,ring_y,ring_age,curl,roll_deg,slide_mm,side_mm,palm_error,stage\n");
    SoundingTools=Offshore && FParse::Param(Cmd,TEXT("SoundingTools"));
    if(Offshore)Gauge=TEXT("frame,wrist,read,torch,power,lumens,gas,metres,minute,short,palm_gap,mount,light_gap,bend,dialx,dialy,dialz,normalx,normaly,normalz,beamx,beamy,beamz,rayx,rayy,rayz,left_open,right_open,right_hold,long_hand,short_hand,beam_on,half_angle,core_angle\n");
    bCity=Route==TEXT("street") || Route==TEXT("glassrow") || Route==TEXT("market") || Route==TEXT("stall") || Route==TEXT("lane") || Route==TEXT("porter");
    if(Route==TEXT("firstswim") || Route==TEXT("shoalstudy") || Offshore || bCity)
    {
        bInput=true;WarmTarget=FMath::Max(WarmTarget,FSkiff::SettleAt+31);
        Dive=TEXT("frame,swim,wet,lens,audio,depth,clear,reserve,travel,stroke,surface,ground,hands,span,head,lflex,rflex,scull");
        for(const TCHAR* Part:{TEXT("lpalm"),TEXT("larm"),TEXT("lsleeve"),TEXT("lshoe"),TEXT("lshin"),TEXT("lthigh"),
                               TEXT("rpalm"),TEXT("rarm"),TEXT("rsleeve"),TEXT("rshoe"),TEXT("rshin"),TEXT("rthigh")})
            for(int32 I=0;I<12;++I)Dive+=FString::Printf(TEXT(",%s_%d"),Part,I);
        for(const TCHAR* Side:{TEXT("port"),TEXT("starboard")})
        {
            Dive+=FString::Printf(TEXT(",%sx,%sy,%sz"),Side,Side,Side);
            for(int32 I=0;I<9;++I)Dive+=FString::Printf(TEXT(",%s_%d"),Side,I);
        }
        Dive+=TEXT(",fins\n");
        if(Route==TEXT("shoalstudy") || Offshore)Life=TEXT("frame,id,kind,shown,x,y,z,pitch,yaw,roll,stroke\n");
    }
    if(Route==TEXT("fitting") || Offshore)
    {
        Outfit=TEXT("frame,time,equipped,loaded,motor,reach,head");
        for(const TCHAR* Part:{TEXT("bottle"),TEXT("reg"),TEXT("mask"),TEXT("grip")})
            for(int32 I=0;I<12;++I)Outfit+=FString::Printf(TEXT(",%s_%d"),Part,I);
        Outfit+=TEXT(",exhaust,shiftx,shifty,shiftz,cheek_l,cheek_r\n");
    }
    if(Route==TEXT("coasting") || Route==TEXT("fitting") || Offshore)
    {
        bInput=true;WarmTarget=FMath::Max(WarmTarget,FSkiff::SettleAt+31);
        Passage=TEXT("frame,phase,x,y,z,yaw,pitch,roll,speed,gas,revs,rudder,distance,tread,fold,rider,deck_x,deck_y,latch,lid,dial,bearing,auto,clear,wash,contact,grip,span,head,lx,ly,lz,rx,ry,rz,index_x,index_y,index_z,dial_n_x,dial_n_y,dial_n_z,reading,lens,fitted,grip_error,left_rail,right_rail,bar_gap,left_tab,right_tab,left_pad,right_pad");
        Passage+=TEXT(",left_flex,right_flex");
        for(const TCHAR* Part:{TEXT("lshin"),TEXT("lthigh"),TEXT("rshin"),TEXT("rthigh"),TEXT("lpalm"),TEXT("rpalm"),TEXT("ltongue"),TEXT("rtongue")})
            for(int32 I=0;I<12;++I)Passage+=FString::Printf(TEXT(",%s_%d"),Part,I);
        Passage+=TEXT("\n");
    }
    if(Route==TEXT("downwind"))
    {
        bInput=true;WarmTarget=FMath::Max(WarmTarget,136);
        Flight=TEXT("frame,phase,active,observations,run,time,distance,heading,roll,flare,sail,belt,assisted,error,reach,speed,sink,bag,pickup,saddle,pack_y,pack_z,occlusion,port,starboard,cuff_gap,head_gap");
        for(const TCHAR* Part:{TEXT("lower"),TEXT("upper")})
            for(int32 I=0;I<3;++I)for(int32 J=0;J<4;++J)
                Flight+=FString::Printf(TEXT(",%s%d%d"),Part,I,J);
        Flight+=TEXT("\n");
    }
    bBench=FParse::Param(Cmd,TEXT("MorneBenchmark"));
    bRaw=FParse::Param(Cmd,TEXT("MorneRaw"));
    if (!bBench && FParse::Param(Cmd,TEXT("MorneLinear"))) Linear=FSceneViewExtensions::NewExtension<FShoreLinear>();
    if (Length<1 || Rate<1 || Output.IsEmpty() || FPaths::DirectoryExists(Output) || !IFileManager::Get().MakeDirectory(*Output,true))
    { Fail(TEXT("bad capture args or take already exists"));return; }
    Client=Walker->GetWorld()->GetGameViewport();
    if (!Client.IsValid()) { Fail(TEXT("no native game viewport"));return; }
    if (!bBench)
    {
        FApp::SetFixedDeltaTime(1./Rate);
        FApp::SetUseFixedTimeStep(true);
    }
    for (TActorIterator<AStaticMeshActor> It(Walker->GetWorld());It;++It)
    {
        if (It->GetStaticMeshComponent()->GetStaticMesh()) ++NumMeshes;
    }
    Pose(Route);
    if (bFinished) return;
    if(Route==TEXT("firstswim") && !bBench && Walker->Field && !Walker->Field->AllowSave && FParse::Param(Cmd,TEXT("MorneTraceCrown")))
    {
        // Isolate only the hidden walking silhouette in a matched diagnostic.
        Walker->Body[7]->SetCastShadow(false);
        UE_LOG(LogTemp,Display,TEXT("TAKE crown reference: biped shadow-only bust excluded"));
    }
    if(Route==TEXT("clearing"))
    {
        Sighting=TEXT("frame,opening,count,aligned,lens,spread\n");
        // The wire and rubber sit behind the film plane. Suppress only the
        // eyepiece during this isolated, non-saving reprographic exposure.
        Walker->Field->FilmGate=!bBench && FParse::Param(Cmd,TEXT("MorneNegative"));
    }
    DrawHandle=Client->OnEndDraw().AddRaw(this,&FBeachRecorder::AfterDraw);
    Footing=TEXT("frame,leg,x,y,z,yaw,clearance,lift,span,swing,soft,seated,surface,damp,press_x,press_y,press_z\n");
    if(Route==TEXT("notch")) Scramble=TEXT("frame,face,belt,weight,leftx,lefty,leftz,leftspan,leftcurl,rightx,righty,rightz,rightspan,rightcurl\n");
    Rows=TEXT("frame,driver,key,x,y,z,height,eyex,eyey,eyez,yaw,pitch,roll,steps,sun,pending,world,real_ms,gi,tour,sun_lux,sun_kelvin,sky_scale,lighting,gather\n");
    UE_LOG(LogTemp,Display,TEXT("TAKE prewarm %s, %d fps, target %d images"),*Route,Rate,Length);
}

void FBeachRecorder::Pose(const FString& Name)
{
    if (Name==TEXT("walk")) Walker->Place(0,300,-14,-7);
    else if (Name==TEXT("back") || Name==TEXT("sundial") || Name==TEXT("exposure")) Walker->Place(0,300,83,8);
    else if (Name==TEXT("reverse")) Walker->Place(0,300,191,-7);
    else if (Name==TEXT("feet")) Walker->Place(0,300,-14,-83);
    else if (Name==TEXT("water")) Walker->Place(450,-65,-60,-27);
    else if (Name==TEXT("line")) Walker->Place(-345,126,-124,0);
    else if (Name==TEXT("wash")) Walker->Place(-30,168,-87,-42);
    else if (Name==TEXT("floor")) Walker->Place(-571,1143,-103,-57);
    else if (Name==TEXT("coral")) Walker->Place(-125,480,-15,-62);
    else if (Name==TEXT("south")) Walker->Place(-2640,321,177,-8);
    else if (Name==TEXT("north")) Walker->Place(2980,608,-19,-9);
    else if (Name==TEXT("roots")) Walker->Place(-635,762,128,-22);
    else if (Name==TEXT("crown")) Walker->Place(-495,894,153,47);
    else if (Name==TEXT("basalt")) Walker->Place(-755,210,-107,-37);
    else if (Name==TEXT("valley")) Walker->Place(1170,-60,87,11);
    else if (Name==TEXT("wade")) Walker->Place(-280,-282,12,-73);
    else if (Name==TEXT("emerge")) Walker->Place(-176,-278,84,-68);
    else if (Name==TEXT("promenade")) Walker->Place(175,256,-92,-10);
    else if (Name==TEXT("trail")) Walker->Place(-348,340,0,-12);
    else if (Name==TEXT("shade")) Walker->Place(-500,1040,-61,-6);
    else if (Name==TEXT("ramble") || Name==TEXT("guide") || Name==TEXT("handover") || Name==TEXT("archive")) Walker->Arrive(false);
    else if (Name==TEXT("detail")) Walker->Place(-160,443,8,-56);
    else if (Name==TEXT("shore")) Walker->Place(-355,263,-32,-11);
    else if (Name==TEXT("input") || Name==TEXT("relight")) Walker->Place(-490,660,-46,-6);
    else if (Name==TEXT("inspect")) Walker->Place(-366,498,-8,-11);
    else if(Name==TEXT("tideline") && Walker->Launch && Walker->Field && !Walker->Field->AllowSave && !bBench)
    {
        // A stopped launch, the same unfitted rack and the second bearing.
        // Never set the diver, a gate, the exposure or the air after frame 0.
        Walker->Field->Reset();Walker->Launch->Reset();
        if(Warm<FSkiff::SettleAt)Walker->Place(0.,-960.,-90.,-13.);
        else if(!Walker->Launch->RehearseCourt())Fail(TEXT("no room by the second bearing"));
    }
    else if(Name==TEXT("reeftrip") && Walker->Launch && Walker->Field && !Walker->Field->AllowSave && !bBench)
    {
        Walker->Field->Reset();Walker->Launch->Reset();
        if(Warm<FSkiff::SettleAt)Walker->Place(0.,-960.,-90.,-13.);
        else if(!Walker->Launch->RehearsePass())Fail(TEXT("no room by port ladder"));
    }
    else if(Name==TEXT("shoalstudy") && Walker->Launch && Walker->Field && !Walker->Field->AllowSave && !bBench)
    {
        Walker->Field->Reset();Walker->Launch->Reset();
        if(Warm<FSkiff::SettleAt)Walker->Place(0.,-960.,-90.,-13.);
        else if(!Walker->Launch->RehearseReef())Fail(TEXT("reef initial conditions"));
    }
    else if((Name==TEXT("street") || Name==TEXT("glassrow") || Name==TEXT("market") || Name==TEXT("stall") || Name==TEXT("lane") || Name==TEXT("porter")) && Walker->Launch && Walker->Field && !Walker->Field->AllowSave && !bBench)
    {
        Walker->Field->Reset();Walker->Launch->Reset();
        const bool Fruit=Name==TEXT("stall") || Name==TEXT("lane"),Market=Fruit || Name==TEXT("market") || Name==TEXT("porter"),Row=Market || Name==TEXT("glassrow");
        if(Warm<FSkiff::SettleAt)Walker->Place(0.,-960.,-90.,-13.);
        else if(!Walker->Launch->RehearseCity(Fruit?47.40:Market?58.60:Row?101.16:98.30,Row?-11.85:4.30,Row?180.:-90.))Fail(TEXT("the city is not open"));
    }
    else if(Name==TEXT("firstswim") && Walker->Launch && Walker->Field && !Walker->Field->AllowSave && !bBench)
    {
        // A locked start inside the wading strip. Real movement crosses
        // both boundaries; there is no corresponding public move or save.
        Walker->Field->Reset();Walker->Launch->Reset();Walker->Place(0.,-960.,-90.,-13.);
    }
    else if((Name==TEXT("coasting") || Name==TEXT("fitting")) && Walker->Launch && Walker->Field && !Walker->Field->AllowSave && !bBench)
    {
        // Isolated after-landing contact test. No live seat can restore a
        // vehicle or move to the deck. Use ordinary input for every transfer.
        auto& Field=*Walker->Field;
        Field.Notes.Restore(2);Field.Reset();Walker->Launch->Reset();
        Walker->Place(4365.8361,571.6357,-127.14,-8.);
        Walker->Launch->RehearseLanding();
    }
    else if(Name==TEXT("downwind") && Walker->Sail && Walker->Field && Walker->Field->Stations.Num()==2 && !Walker->Field->AllowSave)
    {
        // A non-saving fitting rehearsal, with the regular controls from
        // the first frame onward. Live play still requires both exposures.
        auto& Field=*Walker->Field;
        Walker->Sail->Reset();Field.Notes.Restore(2);Field.Reset();
        const auto Start=Field.Stations[1].StandHere();
        Walker->Place(Start.X,Start.Y,-4.6,-37.);
    }
    else if(Name==TEXT("clearing") && Walker->Field && Walker->Field->Stations.Num()==2 && !Walker->Field->AllowSave)
    {
        // Isolated, non-saving camera rehearsal. No live player or relay
        // operation can invoke it. Route proofs start at the actual beach.
        auto& Field=*Walker->Field;
        Field.Notes.Restore(1);Field.Reset();
        const auto& Rig=Field.Stations[1];const FVector Start=Rig.StandHere();
        Walker->Place(Start.X,Start.Y,Rig.Bearing.Yaw,Rig.Bearing.Pitch);
    }
    else if (Name==TEXT("notch") && Walker->Spur)
    {
        const FVector Rest=Walker->Spur->AtDistance(481.11);
        Walker->Place(Rest.X,Rest.Y,80.11,14.);
    }
    else if (Name==TEXT("switch")) Walker->Place(0,300,191,-7);
    else if (Name==TEXT("custom"))
    {
        double X=0,Y=300,A=-68,B=-5;
        FParse::Value(FCommandLine::Get(),TEXT("CamX="),X);
        FParse::Value(FCommandLine::Get(),TEXT("CamY="),Y);
        FParse::Value(FCommandLine::Get(),TEXT("CamYaw="),A);
        FParse::Value(FCommandLine::Get(),TEXT("CamPitch="),B);
        Walker->Place(X,Y,A,B);
    }
    else if (Name==TEXT("sun")) Walker->Place(0,300,-68,-5);
    else Fail(TEXT("unrecognized capture route"));
}

void FBeachRecorder::VisitCity(APlayerController& PC,double T)
{
    // Places to stop, in the survey frame of the hall. Between them turn
    // the head with the mouse and hold W, as a visitor would. Walls, people
    // and the edge of the paving are still decided by the game.
    struct FStop {double X,Y,Yaw,Pitch,Hold;bool Use;};
    static constexpr FStop Street[]={
        {98.30,1.95,-150.,-28.,2.6,false},{98.60,-6.32,0.,-8.,0.,false},{101.41,-6.32,24.,-3.,1.2,false},
        {104.55,-6.32,48.,-5.,1.6,false},{104.58,-5.60,8.,-32.,7.5,false},{105.00,-4.00,0.,-37.,4.2,false},
        {104.65,-1.62,0.,-14.,5.5,false},{104.38,4.00,48.,-9.,5.,false},{104.38,4.10,-76.,-7.,6.,false}};
    static constexpr FStop Row[]={
        {97.74,-11.85,-90.,-6.,0.,false},{97.74,-14.20,21.,-14.,13.5,true},{97.74,-11.85,180.,-5.,0.,false},
        {81.92,-11.85,-96.,9.,5.,false},{62.00,-11.85,178.,3.,2.,false},{48.57,-11.80,90.,-28.,6.,false},
        {42.00,-11.85,172.,-2.,4.,false}};
    // Along the public side of the counters, over to the working side by the
    // second crossing, then look back the whole length of the hall.
    static constexpr FStop Hall[]={
        {54.20,-12.60,150.,-6.,3.5,false},{52.90,-12.30,65.,-16.,4.,false},{48.57,-11.80,90.,-28.,4.5,false},
        {42.20,-12.90,128.,-9.,4.5,false},{34.63,-12.60,90.,-6.,0.,false},{34.63,-10.10,-35.,-14.,5.,false},
        {34.63,-12.60,-90.,-5.,0.,false},{29.60,-12.90,10.,-4.,6.,false}};
    // Stand where a customer would, through one whole trip of the fruit.
    static constexpr FStop Fruit[]={
        {44.10,-12.30,150.,-7.,1.2,false},{42.05,-12.02,107.,-13.,16.,false},
        {41.05,-11.92,71.,-15.,14.,false},{40.40,-12.80,58.,-8.,4.,false}};
    // The staff side, from both ends. Keep pressing on towards the trader:
    // the floor has to stop us, not the wall or her back.
    static constexpr FStop Lane[]={
        {46.19,-11.90,90.,-6.,0.,false},{46.19,-10.10,180.,-8.,0.,false},{42.52,-10.10,180.,-10.,6.,true},
        {46.19,-10.10,-90.,-6.,0.,false},{46.19,-12.30,180.,-5.,0.,false},{42.05,-12.30,105.,-10.,3.,false},
        {34.63,-12.30,90.,-6.,0.,false},{34.63,-10.10,0.,-8.,0.,false},{40.58,-10.10,0.,-10.,6.,true}};
    // See the jar taken up, get ahead of it, stand in the way, then let it by.
    static constexpr FStop Water[]={
        {54.60,-13.10,141.,-7.,7.5,false},{45.70,-13.10,20.,-5.,0.,false},{45.50,-11.78,4.,-7.,6.,false},
        {45.10,-13.20,118.,-7.,13.,false},{47.60,-13.40,160.,-5.,20.,false}};
    const bool Behind=Route==TEXT("lane"),Stand=Route==TEXT("stall"),Glass=Route==TEXT("glassrow"),Market=Route==TEXT("market");
    const bool Carrier=Route==TEXT("porter");
    const FStop* List=Carrier?Water:Behind?Lane:Stand?Fruit:Market?Hall:Glass?Row:Street;
    const int32 Count=Carrier?int32(UE_ARRAY_COUNT(Water)):Behind?int32(UE_ARRAY_COUNT(Lane)):Stand?int32(UE_ARRAY_COUNT(Fruit)):Market?int32(UE_ARRAY_COUNT(Hall)):Glass?int32(UE_ARRAY_COUNT(Row)):int32(UE_ARRAY_COUNT(Street));
    const auto P=Walker->GetActorLocation()*.01;
    const auto At=Lemuria::FWeir::Local(P.X,P.Y);
    const auto& S=List[FMath::Min(CityStop,Count-1)];
    const double DX=S.X-At.X,DY=S.Y-At.Y;
    if(CityStop<Count && !CityHeld && FMath::Sqrt(DX*DX+DY*DY)<.19){CityHeld=true;CityAt=T;}
    const bool Walking=CityStop<Count && !CityHeld;
    if(Walking && T-CityLeg>45.){Fail(FString::Printf(TEXT("visitor stopped short of %d at %.2f %.2f"),CityStop,At.X,At.Y));return;}
    const double Course=Lemuria::FWeir::Heading+(Walking?FMath::RadiansToDegrees(FMath::Atan2(DY,DX)):S.Yaw);
    const double Turn=FMath::FindDeltaAngleDegrees(double(Walker->Aim.Yaw),Course);
    const double Tip=(Walking?-6.:S.Pitch)-Walker->Aim.Pitch;
    const double Ease=1.-FMath::Exp(-7./Rate);
    CityTurn+=(FMath::Clamp(2.5*Turn,-68.,68.)-CityTurn)*Ease;
    CityTip+=(FMath::Clamp(2.2*Tip,-38.,38.)-CityTip)*Ease;
    const auto Mouse=[&](FKey K,double Degrees,double PerCount)
    {
        const float Units=float(Degrees/(Rate*PerCount*FMath::Max(.1,double(Walker->Preferences.Look()))));
        PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,Units,1.f/Rate,1,FPlatformTime::Cycles64()));
    };
    Mouse(EKeys::MouseX,CityTurn,.105);Mouse(EKeys::MouseY,CityTip,.102);
    const auto Hold=[&](FKey K,bool Held)
    {
        if(PC.IsInputKeyDown(K)!=Held)
            PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,Held?IE_Pressed:IE_Released,Held?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    const bool Go=Walking && FMath::Abs(Turn)<26.;
    const bool Press=CityHeld && S.Use && Behind && T-CityAt>1.8 && T-CityAt<4.2;
    const bool Use=CityHeld && S.Use && !Behind && T-CityAt>2.6 && T-CityAt<2.8;
    Hold(EKeys::W,Go || Press);Hold(EKeys::E,Use);
    Key=Use?TEXT("E"):Go?TEXT("W"):TEXT("Look");
    if(CityHeld && CityStop<Count && T-CityAt>=S.Hold)
    {
        UE_LOG(LogTemp,Display,TEXT("TAKE city stop %d at %.2f %.2f, frame %d"),CityStop,At.X,At.Y,Frame);
        ++CityStop;CityHeld=false;CityLeg=T;
    }
}

void FBeachRecorder::Drive(APlayerController& PC)
{
    // Feed the same event path as a keyboard. Game code reads only controller key state.
    const double T=double(Frame)/Rate;
    auto Input=[&](FKey K,bool Held)
    {
        if (PC.IsInputKeyDown(K)!=Held)
            PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,Held?IE_Pressed:IE_Released,Held?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    if(bCity){VisitCity(PC,T);return;}
    if(Route==TEXT("tideline"))
    {
        const auto Tap=[T](double When){return T>=When && T<When+.145;};
        const auto& Boat=*Walker->Launch;
        const bool Moving=!Boat.Route().IsEmpty();
        bool Bottle=Tap(.54) || Tap(27.5),Use=Tap(2.07) || Tap(15.96);
        bool Go=Tap(13.45) || Tap(23.05),Home=false,Read=false;
        if(T>=23.37)
        {
            if(Moving)TideAt=T;
            const double Pause=T-TideAt;
            // Observe actual arrival; a nudge on the return line is not a
            // seek. Do not write a goal or skip a pause for the recorder.
            if(!Moving)
            {
                const double Hold[]={4.36,2.77,2.02,2.54,2.15,4.14,4.33,4.67,12.36,2.04,7.44,2.11};
                if(TideStage<int32(UE_ARRAY_COUNT(Hold)) && Pause>Hold[TideStage])
                {
                    Use=TideStage==1 || TideStage==3 || TideStage==9 || TideStage==11;
                    if(TideStage==3)TideReadEnd=T+5.88;
                    Home=TideStage==8;Bottle=TideStage==10;Go=!Use && !Bottle;
                    ++TideStage;TideAt=T;
                }
            }
            // Read at the lip, then again across the bypass. Do not spend
            // the inspection pressing the same hand against the crank.
            Read=(TideStage==0 && !Moving && Pause>.68 && Pause<3.33) ||
                 (T>TideReadEnd-4.10 && T<TideReadEnd) || (TideStage==6 && Pause>1.17 && Pause<3.41);
            // Tip the ordinary stick far enough to see both planted toes,
            // not just the next tread. Reverse the same movement before J.
            Input(EKeys::Down,TideStage==7 && Pause>.83 && Pause<1.77);
            Input(EKeys::Up,TideStage==7 && Pause>2.79 && Pause<3.75);
        }
        Input(EKeys::Q,Read);Input(EKeys::N,Bottle);Input(EKeys::E,Use);
        Input(EKeys::LeftShift,Home);Input(EKeys::J,Go);
        Key=Go?(Home?TEXT("ShiftJ"):TEXT("J")):Use?TEXT("E"):Bottle?TEXT("N"):Read?TEXT("Q"):TEXT("Idle");return;
    }
    if(Route==TEXT("shoalstudy"))
    {
        // A non-saving lighting study. Turn from the solitary swimmer to
        // the school, then swim up to the branching head to the southeast.
        const auto Stroke=[&](FKey K,double From,double To,int32 Counts)
        {
            const int32 Units=FMath::RoundToInt(Counts*Ease(From,To,T+1./Rate))-FMath::RoundToInt(Counts*Ease(From,To,T));
            if(Units)PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Stroke(EKeys::MouseX,.31,5.55,-293);Stroke(EKeys::MouseX,6.35,10.06,-1024);
        Stroke(EKeys::MouseX,10.41,16.76,1190);Stroke(EKeys::MouseX,17.,21.65,1030);
        Stroke(EKeys::MouseY,1.08,4.14,61);Stroke(EKeys::MouseY,14.4,17.41,-223);
        Stroke(EKeys::MouseY,23.21,26.24,-209);Stroke(EKeys::MouseY,27.23,30.23,295);
        const bool Go=T>21.8 && T<25.38;Input(EKeys::W,Go);
        Key=Go?TEXT("W"):TEXT("Idle");return;
    }
    if(Route==TEXT("firstswim"))
    {
        const bool Forward=(T>.55 && T<17.15) || (T>24. && T<39.);
        const bool Duck=T>=11.4 && T<21.4;
        Input(EKeys::W,Forward);Input(EKeys::C,Duck);Input(EKeys::SpaceBar,T>=21.4 && T<23.2);
        const auto Stroke=[&](FKey K,double From,double To,int32 Counts)
        {
            const int32 Units=FMath::RoundToInt(Counts*Ease(From,To,T+1./Rate))-FMath::RoundToInt(Counts*Ease(From,To,T));
            if(Units)PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Stroke(EKeys::MouseY,1.08,2.38,-540);Stroke(EKeys::MouseY,3.37,5.55,521);
        Stroke(EKeys::MouseY,10.22,12.88,-312);Stroke(EKeys::MouseY,14.61,18.02,1145);
        Stroke(EKeys::MouseX,18.3,22.07,1714);Stroke(EKeys::MouseY,19.24,21.21,-790);
        Stroke(EKeys::MouseY,26.34,28.61,-421);Stroke(EKeys::MouseY,29.24,31.12,406);
        Key=Duck?TEXT("C"):Forward?TEXT("W"):TEXT("Idle");return;
    }
    if (Route==TEXT("reeftrip"))
    {
        auto Tap=[T](double When){return T>=When && T<When+.145;};
        const bool Bottle=Tap(.54)||Tap(64.85)||(SoundingTools && (Tap(37.72)||Tap(46.04)));
        const bool ReadDepth=SoundingTools && ((T>28.22 && T<31.18)||(T>41.04 && T<43.57));
        Input(EKeys::Q,ReadDepth);
        const bool Use=Tap(2.07)||Tap(15.96)||Tap(58.25)||Tap(66.3);
        const bool Home=Tap(44.7),Go=Tap(13.45)||Tap(23.05)||Home;
        const bool Descend=T>=24.74 && T<26.92;
        Input(EKeys::N,Bottle);Input(EKeys::E,Use);Input(EKeys::LeftShift,T>44.54 && T<45.12);
        Input(EKeys::J,Go);Input(EKeys::C,Descend);
        Input(EKeys::Left,T>34.24 && T<35.12);Input(EKeys::Right,T>38.4 && T<39.74);
        Input(EKeys::Down,T>40.23 && T<41.08);Input(EKeys::Up,T>42.48 && T<43.29);
        Key=Go?TEXT("J"):Use?TEXT("E"):Bottle?TEXT("N"):Descend?TEXT("C"):ReadDepth?TEXT("Q"):TEXT("Idle");return;
    }
    if (Route==TEXT("fitting"))
    {
        // Same start and approach as the earlier mechanical passage. No
        // direct actor commands on the clock, including taking off the kit.
        auto Tap=[T](double When){return T>=When && T<When+.13;};
        const bool Follow=Tap(.65),Bottle=Tap(23.47)||Tap(39.94);
        const bool Use=Tap(17.)||Tap(25.21)||Tap(41.38);
        Input(EKeys::E,Use);Input(EKeys::N,Bottle);Input(EKeys::J,Follow);
        Input(EKeys::Right,T>36.45 && T<37.13);Input(EKeys::Down,T>36.46 && T<37.32);
        Input(EKeys::Left,T>38.4 && T<39.17);
        Key=Follow?TEXT("J"):Bottle?TEXT("N"):Use?TEXT("E"):TEXT("Idle");return;
    }
    if (Route==TEXT("coasting"))
    {
        auto Tap=[T](double When){return T>=When && T<When+.13;};
        const bool Follow=Tap(.65)||Tap(23.4)||Tap(35.05)||Tap(41.8);
        const bool Use=Tap(17.)||Tap(26.65)||Tap(29.48)||Tap(32.4)||Tap(38.45);
        Input(EKeys::E,Use);Input(EKeys::J,Follow);
        const auto Stroke=[&](FKey K,double From,double To,int32 Counts)
        {
            const int32 Units=FMath::RoundToInt(Counts*Ease(From,To,T+1./Rate))-FMath::RoundToInt(Counts*Ease(From,To,T));
            if(Units)PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Stroke(EKeys::MouseY,17.89,18.86,-405);
        Stroke(EKeys::MouseY,19.65,21.82,379);
        Stroke(EKeys::MouseY,22.15,22.89,-375);
        Stroke(EKeys::MouseY,31.9,32.66,-81);
        Stroke(EKeys::MouseY,42.5,44.3,109);
        Stroke(EKeys::MouseX,48.,51.5,-1460);Stroke(EKeys::MouseY,49.,51.6,-135);
        Stroke(EKeys::MouseX,56.2,59.9,1460);Stroke(EKeys::MouseY,56.7,59.7,135);
        Stroke(EKeys::MouseX,91.,94.5,1450);Stroke(EKeys::MouseY,91.,94.4,-59);
        Stroke(EKeys::MouseX,100.,104.,-1450);Stroke(EKeys::MouseY,100.,104.,59);
        Key=Use?TEXT("E"):Follow?TEXT("J"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("downwind"))
    {
        const bool Clip=T>=1.13 && T<1.26;
        // Keep the original camera study aligned to liftoff. Fitting now
        // includes taking the handle and carrying the pack off the rock.
        const double Air=T-(Lemuria::FDeparture::FitSeconds-2.35);
        const bool Run=Air>=3.9 && Air<5.19;
        const bool LeanRight=Air>=21.6 && Air<22.6;
        const bool Assist=Air>=23.67 && Air<23.82;
        Input(EKeys::E,Clip);Input(EKeys::W,Run);
        Input(EKeys::D,LeanRight);Input(EKeys::J,Assist);
        const auto Track=[&](FKey K,double From,double To,int32 Counts)
        {
            const int32 Units=FMath::RoundToInt(Counts*Ease(From,To,Air+1./Rate))-FMath::RoundToInt(Counts*Ease(From,To,Air));
            if(Units)PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Track(EKeys::MouseY,4.43,6.65,-658);
        Track(EKeys::MouseX,6.02,8.35,410);
        Track(EKeys::MouseY,7.20,9.43,707);
        Track(EKeys::MouseY,9.80,12.16,810);
        Track(EKeys::MouseX,11.67,14.01,-675);
        Track(EKeys::MouseY,13.34,16.57,-954);
        Track(EKeys::MouseX,17.1,19.5,265);
        Track(EKeys::MouseX,30.,34.,-1155);
        Track(EKeys::MouseY,31.,34.,-210);
        Track(EKeys::MouseX,39.,44.,1155);
        Track(EKeys::MouseY,39.,44.,210);
        Track(EKeys::MouseY,74.,79.,-514);
        Track(EKeys::MouseY,81.,85.,514);
        Track(EKeys::MouseX,118.,121.,484);
        Track(EKeys::MouseX,133.,136.,-484);
        Track(EKeys::MouseY,193.,195.,-510);
        // Check the trail of impressions, then look back over the lagoon.
        Track(EKeys::MouseX,196.8,199.5,1600);
        Track(EKeys::MouseY,197.9,199.9,184);
        Track(EKeys::MouseY,201.1,203.5,465);
        Key=Clip?TEXT("E"):Run?TEXT("W"):LeanRight?TEXT("D"):Assist?TEXT("J"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("notch"))
    {
        const bool Clip=T>=.74 && T<.85;
        const bool Up=(T>=2.36 && T<6.36) || (T>=10.26 && T<30.67);
        const bool Down=T>=7.74 && T<9.43;
        Input(EKeys::E,Clip);Input(EKeys::W,Up);Input(EKeys::S,Down);
        const auto Stroke=[&](FKey K,double From,double To,int32 Counts)
        {
            int32 Units=FMath::RoundToInt(Counts*Ease(From,To,T+1./Rate))-FMath::RoundToInt(Counts*Ease(From,To,T));
            if(Units) PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Stroke(EKeys::MouseY,.81,1.56,-410);
        Stroke(EKeys::MouseY,1.63,2.9,525);
        Stroke(EKeys::MouseY,5.08,6.83,-941);
        Stroke(EKeys::MouseX,5.32,7.23,419);
        Stroke(EKeys::MouseY,8.52,10.81,679);
        Stroke(EKeys::MouseX,8.4,10.93,-542);
        Stroke(EKeys::MouseY,12.55,14.13,357);
        Stroke(EKeys::MouseX,14.71,17.14,298);
        Stroke(EKeys::MouseY,16.86,18.79,-704);
        Stroke(EKeys::MouseY,19.09,21.26,682);
        Stroke(EKeys::MouseX,20.06,22.69,-221);
        Stroke(EKeys::MouseY,24.45,27.39,-431);
        Stroke(EKeys::MouseX,30.74,33.78,1545);
        Stroke(EKeys::MouseY,31.25,34.17,-214);
        Key=Clip?TEXT("E"):Up?TEXT("W"):Down?TEXT("S"):TEXT("Idle");
        return;
    }
    if(Route==TEXT("clearing"))
    {
        const auto Tap=[&](double Start){return T>=Start && T<Start+.115;};
        const bool E=Tap(1.34)||Tap(4.05)||Tap(12.04);
        Input(EKeys::E,E);Key=E?TEXT("E"):TEXT("Idle");return;
    }
    if (Route==TEXT("archive"))
    {
        const auto Tap=[&](double Start){return T>=Start && T<Start+.115;};
        const auto Swipe=[&](FKey K,double From,double To,int32 Counts)
        {
            int32 Units=FMath::RoundToInt(Counts*Ease(From,To,T+1./Rate))-FMath::RoundToInt(Counts*Ease(From,To,T));
            if(Units) PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        const bool N=Tap(.8)||Tap(9.9)||Tap(23.4);
        const bool E=Tap(5.43)||Tap(16.68)||Tap(19.03);
        const bool Walk=T>=11.63 && T<15.63;
        Input(EKeys::N,N); Input(EKeys::E,E); Input(EKeys::W,Walk);
        Swipe(EKeys::MouseX,10.06,11.86,364);
        Swipe(EKeys::MouseY,14.31,16.25,-109);
        Swipe(EKeys::MouseX,23.79,27.28,1517);
        Swipe(EKeys::MouseY,23.84,27.1,117);
        Key=N?TEXT("N"):E?TEXT("E"):Walk?TEXT("W"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("inspect"))
    {
        // With the ordinary mouse and key paths: approach a stranded branch,
        // look down, kneel, then rise and turn toward the reflection. The
        // chosen deltas are integral device counts, not camera keyframes.
        const bool W=T>=.32 && T<1.98;
        const bool C=T>=2.63 && T<6.82;
        Input(EKeys::W,W);
        Input(EKeys::C,C);
        const auto Stroke=[&](double Start,double End,int32 Counts)
        {
            const int32 Current=FMath::RoundToInt(Counts*Ease(Start,End,T));
            const int32 Last=FMath::RoundToInt(Counts*Ease(Start,End,T-1./Rate));
            return Current-Last;
        };
        const int32 X=Stroke(7.06,9.20,-686);
        const int32 Y=Stroke(.62,2.38,-201)+Stroke(2.23,3.98,-309)+Stroke(6.72,8.82,510);
        const auto Motion=[&](const FKey& K,int32 Units)
        {
            PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),
                K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Motion(EKeys::MouseX,X);
        Motion(EKeys::MouseY,Y);
        Key=W?TEXT("W"):C?TEXT("C"):(X||Y)?TEXT("Mouse"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("guide") || Route==TEXT("handover"))
    {
        const bool Start=Route==TEXT("guide") && Frame==0;
        const bool TakeOver=Route==TEXT("handover") && Frame==4*Rate;
        const bool Forward=Route==TEXT("handover") && T>=4.3 && T<5.8;
        if (Frame==0 && Route==TEXT("handover")) Walker->Arrive(true);
        Input(EKeys::P,Start || TakeOver);
        Input(EKeys::W,Forward);
        Key=Start || TakeOver ? TEXT("P") : Forward ? TEXT("W") : TEXT("Idle");
        return;
    }
    if (Route==TEXT("exposure"))
    {
        const bool Down=T>=.25 && T<1.88;
        const bool Up=T>=2.3 && T<4.64;
        const bool Toggle=Frame==6*Rate;
        Input(EKeys::LeftBracket,Down);Input(EKeys::RightBracket,Up);Input(EKeys::T,Toggle);
        Key=Down?TEXT("["):Up?TEXT("]"):Toggle?TEXT("T"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("relight"))
    {
        const bool Toggle=Frame==Length/4 || Frame==Length*3/4;
        const bool Step=T<1.88;
        Input(EKeys::W,Step); Input(EKeys::Right,T>1.91 && T<3.09); Input(EKeys::L,Toggle);
        Key=Toggle?TEXT("L"):Step?TEXT("W"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("switch"))
    {
        const bool Toggle=Frame==Length/4 || Frame==Length*3/4;
        Input(EKeys::G,Toggle);
        const bool Save=!bBench && FParse::Param(FCommandLine::Get(),TEXT("MorneKeepFrames")) &&
            (Frame==Length/5 || Frame==Length/2 || Frame==Length*9/10);
        Input(EKeys::K,Save);
        Key=Toggle?TEXT("G"):Save?TEXT("K"):TEXT("Idle");
        return;
    }
    const bool W=T<2.8,A=T>=2.8&&T<3.6,S=T>=3.6&&T<4.2,D=T>=4.2&&T<5.0,C=T>=5&&T<6.2;
    Input(EKeys::W,W);Input(EKeys::A,A);Input(EKeys::S,S);Input(EKeys::D,D);Input(EKeys::C,C);
    Input(EKeys::Down,T>3.7&&T<5.2);Input(EKeys::Up,T>=6.15&&T<7.53);Input(EKeys::Right,T>5.85&&T<8.05);
    Key=W?TEXT("W"):A?TEXT("A"):S?TEXT("S"):D?TEXT("D"):C?TEXT("C"):TEXT("Idle");
}

bool FBeachRecorder::Camera(float Dt,APlayerController& PC)
{
    if (bFinished) return true;
    if (!bRecord)
    {
        if (Walker->Field) Walker->Field->Prewarm(Warm);
        if (Warm==0) Pose(TEXT("back"));
        if (Warm==6) Pose(TEXT("shade"));
        if (Warm==12) Pose(TEXT("feet"));
        if (Warm==18) Pose(TEXT("water"));
        if (Warm==24) Pose(TEXT("reverse"));
        if (Walker->Spur) Walker->Spur->PreviewStrand(Warm);
        if (Walker->Spur) Walker->Spur->PreviewRail(Warm);
        if (Warm==30) Pose(Route);
        if((!Passage.IsEmpty() || !Dive.IsEmpty()) && Walker->Launch)
        {
            Walker->Launch->Prewarm(Warm);
            if(Warm==FSkiff::SettleAt)Pose(Route);
        }
        if(!Flight.IsEmpty() && Walker->Sail)
        {
            Walker->Sail->Prewarm(Warm);
            if(Warm==111)Pose(Route);
        }
        if (Route==TEXT("notch") && Walker->Spur) Walker->Spur->Prewarm(Warm);
        if(Route==TEXT("clearing") && Walker->Field && Walker->Field->Stations.Num()==2 && !Walker->Field->AllowSave)
        {
            if(Warm==36){Walker->Field->Current=1;Walker->Field->Lean=1.;}
            if(Warm==44){Walker->Field->Notes.Open=true;Walker->Field->Raise=1.;}
            if(Warm==53)Pose(Route);
        }
        return true;
    }
    if (Linear) Linear->Arm(Frame);
    if (bInput) {Drive(PC);return false;}
    if (Route==TEXT("emerge"))
    {
        // Wet-to-dry contact probe. Use normal acceleration, ground casts and
        // landings, not a camera animation or a wetting timeline.
        const double T=double(Frame)/Rate;
        Walker->Move(Dt,FVector(.093,.874,0)*Ease(.35,.91,T)*(1.-Ease(5.62,6.42,T)));
        Walker->Aim.Pitch=-68.-14.*Ease(2.71,5.92,T);
    }
    if (Route==TEXT("wade"))
    {
        const double T=double(Frame)/Rate;
        Walker->Move(Dt,FVector(.94,.2068,0)*Ease(.27,.97,T)*(1.-Ease(5.5,6.43,T)));
        Walker->Aim.Pitch=-73.-11.*Ease(1.7,3.8,T)+13.*Ease(5.2,6.98,T);
    }
    if (Route==TEXT("promenade"))
    {
        // A tight loop on the berm. The ordinary pawn actually walks it; no
        // animated transform, rail, flying camera or viewpoint-dependent scenery.
        const double U=double(Frame)/FMath::Max(Length-1,1);
        const double Turn=Ease(.035,.96,U);
        const double Theta=2.*PI*Turn;
        Walker->Aim.Yaw=-92.+360.*Turn;
        Walker->Aim.Pitch=-10.+23.*Ease(.26,.46,Turn)-23.*Ease(.50,.70,Turn)
                           -8.*Ease(.04,.16,Turn)+8.*Ease(.16,.27,Turn);
        const double T=FMath::Clamp((U-.035)/.925,0.,1.);
        const double Omega=2.*PI*6.*T*(1.-T)/(.925*double(FMath::Max(1,Length-1))/Rate);
        // Slight crab angle so a step forward brings the high-water line past
        // the eye. Drifting inland, the palm canopy clears the cliff silhouette.
        const double Yaw=Theta-PI*.48;
        Walker->Move(Dt,FVector(FMath::Cos(Yaw),FMath::Sin(Yaw),0)*(1.56*Omega/1.33));
    }
    if (Route==TEXT("trail"))
    {
        const double T=double(Frame)/Rate;
        Walker->Aim.Yaw=-180.*Ease(4.05,7.55,T);
        Walker->Aim.Pitch=-12.-49.*Ease(4.6,7.45,T);
        Walker->Move(Dt,FVector(.87*Ease(.0,.68,T)*(1.-Ease(3.14,3.98,T)),0,0));
    }
    if (Route==TEXT("ramble"))
    {
        Walker->FollowShore(Dt,bBench ? Walker->GetWorld()->GetTimeSeconds()-BenchStart : double(Frame)/Rate);
    }
    if (Route==TEXT("sundial"))
    {
        // Move the real directional light and sky disk, not a grade over an image.
        const double Phase=double(Frame)/FMath::Max(Length-1,1);
        Walker->DayAngle=16.-12.5*Ease(.08,.89,Phase);
        Walker->UpdateSun();
    }
    if (Route==TEXT("shore"))
    {
        const double T=double(Frame)/Rate;
        Walker->Aim.Yaw=-32-42*Ease(1,5.6,T)+44*Ease(6.6,10.4,T);
        Walker->Aim.Pitch=-11+7*Ease(1,5.,T)-25*Ease(5.,8.5,T);
        Walker->Move(Dt,FVector(.82,-.39,0)*(.62*Ease(0.,.55,T)*(1.-Ease(5.5,6.6,T))));
    }
    return true;
}

void FBeachRecorder::AfterDraw()
{
    if (bFinished || !Client.IsValid() || !Client->Viewport) return;
    if (!bRecord)
    {
        // The viewport can draw loading frames before the pawn receives a world tick.
        // Ignore them, and never admit more than one draw for a simulation instant.
        const double World=Walker->GetWorld()->GetTimeSeconds();
        if (!bBench && (World < .5/Rate || World<=LastWarmTime)) return;
        LastWarmTime=World;
        ++Warm;
        if (Warm==32 || Warm==WarmTarget-12)
        {
            Drain();
            IStreamingManager::Get().StreamAllResources(4.f);
            Drain();
        }
        if (Warm==WarmTarget-19 && FParse::Param(FCommandLine::Get(),TEXT("MorneProfile")))
        {
            // Never mix this high-overhead scope capture into an uncapped timing run.
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.ShowUI 0"));
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.ThresholdPercent 0"));
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.UnicodeOutput 0"));
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.ShowLeafEvents 1"));
            const bool Requested=GEngine->Exec(Walker->GetWorld(),TEXT("ProfileGPU"));
            UE_LOG(LogTemp,Display,TEXT("SHORE profile requested=%d"),Requested);
        }
        if (Pending()==0) ++Steady; else Steady=0;
        if (Warm>WarmTarget+1800) {Fail(TEXT("compilation did not settle")); return;}
        if (Warm>=WarmTarget && Steady>=12)
        {
            Size=Client->Viewport->GetSizeXY();
            UE_LOG(LogTemp,Display,TEXT("TAKE start warm=%d pending=%d %dx%d"),Warm,Pending(),Size.X,Size.Y);
            LastTime=FPlatformTime::Seconds();
            BenchStart=Walker->GetWorld()->GetTimeSeconds();
            bRecord=true;
        }
        return;
    }
    const double Now=FPlatformTime::Seconds();
    const double Millis=1000.*(Now-LastTime);
    LastTime=Now;
    if (Pending()!=0) { Walker->MonitorStream();Fail(TEXT("late compilation")); return; }
    if (Size!=Client->Viewport->GetSizeXY()) { Fail(TEXT("viewport resized"));return; }
    if (!bBench)
    {
        TArray<FColor> Pixels;
        if (!Client->Viewport->ReadPixels(Pixels) || Pixels.Num()!=Size.X*Size.Y) { Fail(TEXT("pixel read"));return; }
        if (Linear && !Linear->Save(Output,Frame,Size)) { Fail(TEXT("linear read"));return; }
        if (Walker->Sound && Length>3)
        {
            const int32 Target=FMath::RoundToInt(48000.*(Frame+1)/Rate);
            Walker->Sound->Paint(Target-Mix.Num()/2,Mix);
        }
        for (auto& PX:Pixels) PX.A=255;
        if (bRaw)
        {
            const auto Filename=Output/FString::Printf(TEXT("view_%05d.bgra"),Frame);
            const auto Bytes=MakeArrayView(reinterpret_cast<const uint8*>(Pixels.GetData()),Pixels.Num()*4);
            if (!FFileHelper::SaveArrayToFile(Bytes,*Filename)) {Fail(TEXT("raw image write"));return;}
        }
        else
        {
            TArray64<uint8> Encoded;
            FImageUtils::PNGCompressImageArray(Size.X,Size.Y,Pixels,Encoded);
            const auto Filename=Output/FString::Printf(TEXT("view_%05d.png"),Frame);
            if (Encoded.IsEmpty() || !FFileHelper::SaveArrayToFile(Encoded,*Filename)) { Fail(TEXT("image write"));return; }
        }
    }
    const auto P=Walker->GetActorLocation();
    const auto E=Walker->Eye;
    const auto R=Walker->View;
    if (Walker->BodyLoaded)
    {
        for (int32 I=0;I<2;++I)
        {
            const auto& F=Walker->Feet[I];
            Footing+=FString::Printf(TEXT("%d,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.6f,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n"),Frame,I,F.Down.X,F.Down.Y,F.Down.Z,F.Yaw,F.Clearance,F.Lift,F.Span,F.Swing,int(F.Soft),F.Seated,F.Surface,F.Damp,F.Press.X,F.Press.Y,F.Press.Z);
        }
    }
    const auto* West=Walker->Sun ? Walker->Sun->FindComponentByClass<UDirectionalLightComponent>() : nullptr;
    // EndDraw may precede the render thread submitting the first view of
    // a new material. Recheck after the synchronous pixel read, too.
    const int32 Outstanding=Pending();
    if(Outstanding){Walker->MonitorStream();Fail(TEXT("late compilation during readback"));return;}
    Rows+=FString::Printf(TEXT("%d,%s,%s,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.5f,%.5f,%.5f,%d,%.4f,%d,%.6f,%.4f,%d,%d,%.3f,%.3f,%.6f,%d,%.3f\n"),Frame,bInput?TEXT("input"):TEXT("director"),*Key,P.X,P.Y,P.Z,Walker->Height,E.X,E.Y,E.Z,R.Yaw,R.Pitch,R.Roll,Walker->Steps,Walker->DayAngle,Outstanding,Walker->GetWorld()->GetTimeSeconds(),Millis,Linear?Linear->GI:-1,int(Walker->Touring),West?West->Intensity:0.f,West?West->Temperature:0.f,Walker->Fill?Walker->Fill->Intensity:0.f,Linear?Linear->HitMode:-1,Linear?Linear->FinalGather:0.f);
    if (!Scramble.IsEmpty() && Walker->Spur)Walker->Spur->Record(Scramble,Frame);
    if (!Flight.IsEmpty() && Walker->Sail)Walker->Sail->Record(Flight,Frame);
    if (!Passage.IsEmpty() && Walker->Launch)Walker->Launch->Record(Passage,Frame);
    if (!Outfit.IsEmpty() && Walker->Launch)Walker->Launch->RecordKit(Outfit,Frame);
    if (!Dive.IsEmpty() && Walker->Launch)Walker->Launch->Sounding(Dive,Frame);
    if (!Gauge.IsEmpty() && Walker->Launch)Walker->Launch->RecordGauge(Gauge,Frame);
    if (!Tide.IsEmpty() && Walker->Launch)
    {
        Walker->Launch->RecordCourt(Tide,Frame);Tide+=FString::Printf(TEXT(",%d\n"),TideStage);
    }
    if (!Life.IsEmpty() && Walker->Launch)Walker->Launch->School(Life,Frame);
    if(!Sighting.IsEmpty() && Walker->Field)
    {
        const auto& Log=Walker->Field->Log();
        Sighting+=FString::Printf(TEXT("%d,%.7f,%d,%d,%d,%d\n"),Frame,Walker->Field->Gap,Log.Count(),int32(Log.Stable()),Log.Station(),Log.Spread());
    }
    if (++Frame==Length) Finish();
}

void FBeachRecorder::Finish()
{
    if (!Tide.IsEmpty() && !FFileHelper::SaveStringToFile(Tide,*(Output/TEXT("gate.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("gate trace write"));return;}
    if (!Outfit.IsEmpty() && !FFileHelper::SaveStringToFile(Outfit,*(Output/TEXT("outfit.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("outfit trace write"));return;}
    if (!Life.IsEmpty() && !FFileHelper::SaveStringToFile(Life,*(Output/TEXT("life.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("reef trace write"));return;}
    if (!Dive.IsEmpty() && !FFileHelper::SaveStringToFile(Dive,*(Output/TEXT("dive.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("swim trace write"));return;}
    if (!Gauge.IsEmpty() && !FFileHelper::SaveStringToFile(Gauge,*(Output/TEXT("gauge.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("instrument trace write"));return;}
    if (!Passage.IsEmpty() && !FFileHelper::SaveStringToFile(Passage,*(Output/TEXT("launch.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("launch trace write"));return;}
    if (!Flight.IsEmpty() && !FFileHelper::SaveStringToFile(Flight,*(Output/TEXT("wing.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("flight trace write"));return;}
    if (!Sighting.IsEmpty() && !FFileHelper::SaveStringToFile(Sighting,*(Output/TEXT("sighting.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("survey trace write"));return;}
    if (!Scramble.IsEmpty() && !FFileHelper::SaveStringToFile(Scramble,*(Output/TEXT("scramble.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    {Fail(TEXT("contact write"));return;}
    if (Walker->BodyLoaded && !FFileHelper::SaveStringToFile(Footing,*(Output/TEXT("footing.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    {Fail(TEXT("footing write"));return;}
    if (Mix.Num()>0)
    {
        for (int32 I=0;I<FMath::Min(4000,Mix.Num());++I) Mix.Last(I)=int16(Mix.Last(I)*(float(I)/4000.f));
        if (!FShoreSound::WriteWave(Output/TEXT("shore.wav"),Mix)) {Fail(TEXT("sound output"));return;}
    }
    int32 Stands=0,Instances=0;
    float SkyLight=0;
    for (TActorIterator<AShoreStand> S(Walker->GetWorld());S;++S)
    {
        if (!S->Plants || !S->Plants->GetStaticMesh()) continue;
        ++Stands;
        Instances+=S->Plants->GetInstanceCount();
    }
    for (TActorIterator<ASkyLight> S(Walker->GetWorld());S;++S)
        if (auto* C=S->FindComponentByClass<USkyLightComponent>(); C && C->IsVisible()) SkyLight+=C->Intensity;
    FString Report=FString::Printf(TEXT("{\"engine\":\"%s\",\"map\":\"%s\",\"route\":\"%s\",\"global_illumination\":%d,\"reflection\":%d,\"format\":%d,\"ray_tracing\":%d,\"hw_lumen\":%d,\"mesh_count\":%d,\"pending\":%d,\"w\":%d,\"h\":%d,\"frames\":%d,\"rate\":%d,\"warm\":%d,\"bench\":%d,\"screen\":%d,\"exposure_offset\":%d,\"body\":%d"),
        *FEngineVersion::Current().ToString(),*Walker->GetWorld()->GetMapName(),*Route,CVar(TEXT("r.DynamicGlobalIlluminationMethod")),CVar(TEXT("r.ReflectionMethod")),CVar(TEXT("r.SceneColorFormat")),int(IsRayTracingEnabled()),CVar(TEXT("r.Lumen.HardwareRayTracing")),NumMeshes,Pending(),Size.X,Size.Y,Frame,Rate,Warm,int(bBench),CVar(TEXT("r.ScreenPercentage")),CVar(TEXT("r.EyeAdaptation.CachedLightingPreExposure")),int(Walker->BodyLoaded));
    Report+=FString::Printf(TEXT(",\"stands\":%d,\"instances\":%d,\"surface_shadows\":%d,\"sky_capture\":%.5g,\"working_hdr\":%d"),Stands,Instances,CVar(TEXT("r.Shadow.Virtual.Enable")),SkyLight,int(Linear.IsValid()));
    Report+=FString::Printf(TEXT(",\"wash_rocks\":%d"),int(Walker->RinseStones));
    if(!Sighting.IsEmpty())Report+=FString::Printf(TEXT(",\"film_gate\":%d"),int(Walker->Field->FilmGate));
    const bool LiveSky=Walker->Fill && Walker->Fill->IsRealTimeCaptureEnabled();
    const bool MeasureSky=Walker->Fill && !LiveSky && Linear.IsValid();
    Report+=FString::Printf(TEXT(",\"live_sky\":%d,\"sky_measured\":%d,\"sky_updates\":%d"),int(LiveSky),int(MeasureSky),Walker->SkyUpdates);
    if (MeasureSky)
    {
        // Never block a normal frame or a benchmark, nor read the CPU copy
        // in GPU-only sky capture mode. This is the DC term, not final GI.
        FlushRenderingCommands();
        const auto SkySH=Walker->Fill->GetIrradianceEnvironmentMap();
        Report+=FString::Printf(TEXT(",\"sky_sh0\":[%.8g,%.8g,%.8g]"),SkySH.R.V[0],SkySH.G.V[0],SkySH.B.V[0]);
    }
    Report+=FString::Printf(TEXT(",\"crossflow\":%d,\"immersed\":%d,\"wicking\":%d"),int(Walker->Crossflow),int(Walker->Immerse),int(Walker->Wicking));
    Report+=FString::Printf(TEXT(",\"live_waves\":%d,\"wave_ticks\":%d,\"wave_uploads\":%d,\"wave_peak_cm\":%.6g,\"wave_clamps\":%d"),int(Walker->WakeGrid.IsValid()),Walker->WakeTicks,Walker->WakeUploads,Walker->WakePeak,Walker->WakeClamps);
    Report+=FString::Printf(TEXT(",\"cloud_light\":%d"),Walker->Bank ? 1:0);
    Report+=FString::Printf(TEXT(",\"step_light\":%d"),int(Walker->StepLight));
    Report+=FString::Printf(TEXT(",\"visible_arms\":%d"),int(Walker->VisibleArms));
    Report+=FString::Printf(TEXT(",\"beach_foam\":%d"),int(Walker->BeachFoam));
    Report+=FString::Printf(TEXT(",\"refract\":%d"),int(Walker->Refract));
    Report+=FString::Printf(TEXT(",\"plant\":%d,\"banks\":%d"),int(Walker->PlantSoles),int(Walker->RaisedSand));
    Report+=FString::Printf(TEXT(",\"bar_kb\":%d,\"sea_mist\":%.7g"),CVar(TEXT("r.Vulkan.TempBlockSizeKB")),Walker->SeaMist);
    Report+=FString::Printf(TEXT(",\"rt_resident_pool_mb\":%d,\"rt_resident_lods\":%d,\"rt_resident_warning_percent\":%d"),
        CVar(TEXT("r.RayTracing.ResidentGeometryMemoryPoolSizeInMB")),CVar(TEXT("r.RayTracing.NumAlwaysResidentLODs")),
        CVar(TEXT("r.RayTracing.Debug.GeometryMemoryPool.AlwaysResidentWarningPercentage")));
    Report+=FString::Printf(TEXT(",\"omit_crown\":%d,\"study\":%d"),Walker->OmitCrown,int(Walker->Study));
    if (Linear)
    {
        const bool ScreenAO=CVar(TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"))==1 && CVar(TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.HardwareRayTracing"))==0;
        Report+=FString::Printf(TEXT(",\"hit_mode\":%d,\"screen_ao\":%d,\"reflect_bounces\":%d,\"reflect_quality\":%.5g"),Linear->HitMode,int(ScreenAO),Linear->ReflectBounces,Linear->ReflectQuality);
        const bool GIActive=Linear->Game && !Linear->Capture && Linear->GI==1 && Linear->LumenShow && CVar(TEXT("r.Lumen.DiffuseIndirect.Allow"))==1;
        const bool RT=GIActive && Linear->RayView && IsRayTracingEnabled() && GRHISupportsRayTracing && (GRHISupportsRayTracingShaders || GRHISupportsInlineRayTracing) && CVar(TEXT("r.Lumen.HardwareRayTracing"))==1;
        Report+=FString::Printf(TEXT(",\"film_toe\":%.5g,\"local_shadow\":%.5g,\"indirect\":%.5g,\"final_gather\":%.5g,\"scene_quality\":%.5g"),Linear->Toe,Linear->LocalShadow,Linear->Indirect,Linear->FinalGather,Linear->SceneQuality);
        Report+=FString::Printf(TEXT(",\"scene_capture\":%d,\"postprocess_gi\":%d,\"postprocess_reflections\":%d,\"gi_active\":%d,\"rt_lumen_active\":%d,\"inline_binding\":%d"),int(Linear->Capture),Linear->GI,Linear->Reflection,int(GIActive),int(RT),int(Linear->Binding));
    }
    Report+=FString::Printf(TEXT(",\"spectral\":%d,\"bore\":%d,\"wet_memory\":%d,\"ripples\":%d,\"focus_light\":%d,\"prints\":%d,\"packaged\":%d}"),int(Walker->Spectrum),int(Walker->Shoaling),int(Walker->WetHistory),Walker->RippleCount,int(Walker->FocusLight),Walker->PrintCount,int(FPlatformProperties::RequiresCookedData() && !GIsEditor));
    if (!FFileHelper::SaveStringToFile(Rows,*(Output/TEXT("route.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) || !FFileHelper::SaveStringToFile(Report,*(Output/TEXT("take.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    { Fail(TEXT("telemetry write"));return; }
    bFinished=true;
    UE_LOG(LogTemp,Display,TEXT("TAKE complete %s"),*Report);
    FPlatformMisc::RequestExit(false);
}

void FBeachRecorder::Fail(const FString& Why)
{
    bFinished=true;
    UE_LOG(LogTemp,Error,TEXT("TAKE rejected at %d: %s"),Frame,*Why);
    FPlatformMisc::RequestExitWithStatus(false,3);
}

void FBeachRecorder::Close()
{
    if (DrawHandle.IsValid() && Client.IsValid()) Client->OnEndDraw().Remove(DrawHandle);
    DrawHandle.Reset();
    if (Linear) { FlushRenderingCommands(); Linear.Reset(); }
}
