using System.Net;
using Grpc.Core;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Sc.Game.Telemetry.V1;

// Test-only local service using the unmodified SDK. No interaction with a game.
var builder=WebApplication.CreateSlimBuilder();
builder.Logging.ClearProviders();
builder.WebHost.ConfigureKestrel(o=>o.Listen(IPAddress.Loopback,12942,l=>l.Protocols=HttpProtocols.Http2));
builder.Services.AddGrpc();
var app=builder.Build();
app.MapGrpcService<Fixture>();
await app.StartAsync();
Console.WriteLine("Fixture ready");
while(Console.ReadLine() is string line && line!="quit") Fixture.Phase=line;
await app.StopAsync();

sealed class Fixture:GameTelemetryService.GameTelemetryServiceBase {
    internal static volatile string Phase="menu";
    static void CheckCaller(ServerCallContext ctx) {
        if(ctx.RequestHeaders.GetValue("authorization")!="Bearer starlemetry-test-fixture")
            throw new RpcException(new Status(StatusCode.Unauthenticated,""));
        if(Phase=="denied")throw new RpcException(new Status(StatusCode.PermissionDenied,""));
    }
    public override async Task<ListTriggerableActionsResponse> ListTriggerableActions(
        ListTriggerableActionsRequest request, ServerCallContext ctx) {
        CheckCaller(ctx);
        var response=new ListTriggerableActionsResponse();
        if(Phase=="empty")return response;
        if(Phase=="slow")await Task.Delay(900,ctx.CancellationToken);
        foreach(var (id,group) in new[]{
            ("v_invoke_ping","Sensors"),("v_lights","Vehicle"),("v_deploy_landing_system","Flight"),
            ("v_toggle_landing_system","Flight"),("v_retract_landing_system","Flight"),
            ("v_eject","Flight"),("v_lock_all_doors","Vehicle"),("v_ifcs_speed_limiter_toggle","Flight"),
            ("v_power_set_off","Power"),("v_close_all_doors","Vehicle"),("v_target_hail","Comms"),
            ("newAction<test>","Other <SDK>")
        })if(Phase!="directional" || id!="v_toggle_landing_system")
            response.Actions.Add(new TriggerableAction{ActionName=id,Category=group,Holdable=id=="v_invoke_ping"});
        return response;
    }
    public override Task<TriggerGameActionResponse> TriggerGameAction(
        TriggerGameActionRequest request, ServerCallContext ctx) {
        CheckCaller(ctx);
        Console.WriteLine($"action {request.ActionName} {(request.HasHoldMs?request.HoldMs.ToString():"tap")}");
        return Task.FromResult(new TriggerGameActionResponse{Status=Phase switch {
            "limited"=>TriggerGameActionStatus.RateLimited, "inactive"=>TriggerGameActionStatus.MapInactive,
            "filtered"=>TriggerGameActionStatus.Filtered, "failed"=>TriggerGameActionStatus.Failed,
            "unknown"=>TriggerGameActionStatus.UnknownAction,"hold"=>TriggerGameActionStatus.HoldNotAllowed,
            _=>TriggerGameActionStatus.Ok
        }});
    }
    public override async Task TelemetryStream(TelemetryStreamRequest request,
        IServerStreamWriter<TelemetryStreamResponse> responseStream,ServerCallContext ctx){
        if(ctx.RequestHeaders.GetValue("authorization")!="Bearer starlemetry-test-fixture")
            throw new RpcException(new Status(StatusCode.Unauthenticated,""));
        ulong sequence=0;
        string? previous=null;
        while(!ctx.CancellationToken.IsCancellationRequested){
            var phase=Phase;
            if(phase=="auth")throw new RpcException(new Status(StatusCode.Unauthenticated,""));
            if(phase=="version")throw new RpcException(new Status(StatusCode.Unimplemented,""));
            if(phase=="offline")throw new RpcException(new Status(StatusCode.Unavailable,""));
            // A healthy SDK stream can advance several sequence IDs in 50 ms.
            if(phase=="stride")sequence+=2;
            if(phase=="gap"&&previous!="gap")await Task.Delay(300,ctx.CancellationToken);
            if(phase!="frozen")sequence++;
            await responseStream.WriteAsync(Frame(phase,sequence,phase!=previous));
            previous=phase;
            await Task.Delay(50,ctx.CancellationToken);
        }
    }
    private static LocationName Place(string name)=>new(){DisplayName=name,Id=name.Replace(" ","_")};
    private static TelemetryStreamResponse Frame(string phase,ulong seq,bool first){
        var frame=new TelemetryStreamResponse {
            Header=new(){Sequence=seq,GameTimeUnixMs=1800000000000+(long)seq*50},
            Game=new(){State=(GameState)(phase=="menu"?1:3),MenuOpen=phase=="overlay",GameMode="NOT_PART_OF_FLIGHT_DATA"}
        };
        if(phase=="menu")return frame;
        var actor=new ActorState{
            PlayerName="FixturePilot",
            Locomotion=(ActorLocomotionState)(phase=="foot"?1:3),
            CrewRole=(ActorCrewRole)(phase=="foot"?0:phase=="other"?2:1),Location=new()
        };
        actor.Location.Hierarchy.Add(Place(phase=="nyx"?"Nyx":"Stanton"));
        actor.Location.Hierarchy.Add(Place(phase is "gear" or "arrived"?"Port Tressler":phase=="nyx"?"Delamar":"microTech"));
        frame.Actor=new(){State=actor};
        if(phase is "metrics" or "revision" or "late"){
            actor.TrackedContract=new(){Revision=phase=="metrics"?1u:2u};
            if(first&&phase!="revision")actor.TrackedContract.Details=new(){
                Title="Priority <cargo>",CurrentObjective=new(){Text="Deliver to Port Tressler"},
                ObjectivesCompleted=2,ObjectivesTotal=3,EndsAtUnixMs=phase=="metrics"?1800000680000:1800000060000};
            frame.Game.Debug=new(){Fps=85,Server=new(){Fps=27.5f},GpuMs=9.35f,
                Network=new(){PingMs=35,PacketLossPercent=.15f},Vram=new(){UsedMb=6144,BudgetMb=8192},
                ShardId="NOT_PART_OF_FLIGHT_DATA"};
        }
        if(phase=="foot"){
            frame.Actor.Environment=new(){ExternalTemperature=-12.5f,BreathableAtmosphere=false,AmbientRadiationRate=.015f};
            frame.Actor.Vitals=new(){Pressure=.27f,Gravity=.75f,Health=new(){Current=150,Max=200},
                Oxygen=new(){Current=96,Max=100},HeartRate=92,BodyTemperature=new(){Current=37.1f},
                Hunger=new(){Current=30,Max=60},Thirst=new(){Current=17,Max=20}};
            return frame;
        }
        var i=new VehicleFlightInstruments {
            Speed=91,Heading=276.5f,HydrogenFuel=.8f,QuantumFuel=.72f,
            VerticalSpeedIndicator=-.1f,RadarAltitude=1e9f,Boost=new(){Reserves=.86f},GMeter=new(){Current=3.4f,Max=6.1f}
        };
        var s=new VehicleFlightState{Gear=(VehicleComponentDeploymentState)1,Vtol=(VehicleComponentDeploymentState)1};
        var q=new VehicleQuantumTravel{State=(QuantumTravelState)2};
        frame.Vehicle=new(){State=new(){
            Name="Fixture • Light freighter",ClassName="Fixture_Light",Type=(VehicleType)(phase=="rover"?2:1),
            Flight=new(){State=s,Instruments=i,Settings=new(){IfcsCoupled=new(){Active=true},
              IfcsSpeedLimiter=new(){Active=true},IfcsCruiseMode=new(){Active=false},IfcsGSafe=new(){Active=true}}},QuantumTravel=q
        }};
        if(phase is "rover" or "mine" or "bike" or "salvage"){
            var vehicle=frame.Vehicle.State;
            vehicle.ClassName=phase switch {"bike"=>"XIAN_Nox","salvage"=>"DRAK_Vulture",_=>"GRIN_ROC"};
            vehicle.Name=phase switch {"bike"=>"Nox","salvage"=>"Vulture",_=>"Greycat ROC"};
            vehicle.Type=(VehicleType)(phase=="bike"?3:phase=="salvage"?1:2);
            actor.OperatorMode=(ActorOperatorMode)(phase=="mine"?7:phase=="salvage"?11:2);
            if(phase=="salvage")actor.CrewRole=(ActorCrewRole)3;
            vehicle.LightsEnabled=true;
            vehicle.Doors=new(){OpenState=(VehicleDoorState.Types.DoorOpenState)2,LockState=(VehicleDoorState.Types.DoorLockState)1};
            i.Speed=5;i.ClearQuantumFuel();s.IsLanded=true;
            if(phase=="salvage")vehicle.Flight=null;
        }else if(phase is "parked" or "illuminated" or "defense" or "bubble" or "split" or "missile"){
            var vehicle=frame.Vehicle.State;
            if(phase is "defense" or "illuminated"){vehicle.ClassName="ANVL_Carrack";vehicle.Name="Anvil Carrack";}
            if(phase=="missile"){vehicle.ClassName="RSI_Aurora_MR";vehicle.Name="RSI Aurora Mk I MR";}
            vehicle.Shields=new(){Level=.72f};vehicle.Health=.89f;
            if(phase=="bubble")vehicle.Shields.Faces.Add(.72f);
            else if(phase=="split")vehicle.Shields.Faces.Add(new float[]{.83f,.61f});
            else vehicle.Shields.Faces.Add(new float[]{.35f,.63f,.9f,1});
            vehicle.MasterMode=new(){Mode=(VehicleMasterMode)2,Spooled=true};
            actor.OperatorMode=(ActorOperatorMode)(phase=="defense"?3:2);
            vehicle.Power=new(){Powerplants=true,Engines=true,ShieldGenerators=true,ShieldEmitters=true,
                Weapons=true,Sensors=true,LifeSupport=true,GravityGenerators=true,Coolers=false};
            if(phase=="missile")vehicle.Annunciators=new(){Misl=(VehicleAnnunciator.Types.AnnunciatorState)6};
            frame.Weapons=new(){PresetName="Primary"};
            if(phase=="defense")frame.Weapons.Settings=new(){UseLagPips=true,UseSinglePips=false,UseFadingPips=true,GimbalsLocked=true};
            if(phase=="split")vehicle.Annunciators=new(){Prox=(VehicleAnnunciator.Types.AnnunciatorState)3,
                Wpn=(VehicleAnnunciator.Types.AnnunciatorState)5};
            frame.Weapons.Weapons.Add(new WeaponState{Name="Laser repeater",IsPowered=true,ReadyToFire=true,ContainedInPreset=true});
            frame.Weapons.Weapons.Add(new WeaponState{Name="Ballistic <gun>",ReadyToFire=false,ContainedInPreset=true});
            frame.Weapons.Weapons.Add(new WeaponState{Name="Cannon",IsPowered=true,ReadyToFire=true,ContainedInPreset=false});
            if(phase=="missile"){
                i.Boost.Critical=true;i.Boost.Reserves=.03f;
                frame.Weapons.Countermeasures.Add(new Countermeasures{Type=(Countermeasures.Types.CountermeasureType)2,Amount=0});
            }
            frame.Weapons.Countermeasures.Add(new Countermeasures{Type=(Countermeasures.Types.CountermeasureType)1,Amount=10});
            frame.Weapons.Countermeasures.Add(new Countermeasures{Type=(Countermeasures.Types.CountermeasureType)1,Amount=6});
            if(phase=="illuminated"){
                vehicle.LightsEnabled=true;
                s.Gear=(VehicleComponentDeploymentState)3;
                i.Speed=12;
            }
            if(phase=="parked"){s.IsLanded=true;s.Gear=(VehicleComponentDeploymentState)3;i.Speed=0;}
        }else if(phase=="minor"){
            frame.Vehicle.State.Annunciators=new(){Cool=(VehicleAnnunciator.Types.AnnunciatorState)4};
        }else if(phase=="no-instruments"){
            frame.Vehicle.State.Flight.Instruments=null;
            s.Gear=(VehicleComponentDeploymentState)3;
        }else if(phase is "gear" or "descent" or "landed" or "climb" or "low" or "incoming"){
            if(phase=="incoming")frame.Vehicle.State.Annunciators=new(){
                Misl=(VehicleAnnunciator.Types.AnnunciatorState)3,
                Wpn=(VehicleAnnunciator.Types.AnnunciatorState)6};
            if(phase!="gear"){i.Altitude=450;i.RadarAltitude=phase=="landed"?0:phase=="climb"?2700:126;i.AtmosphericDensity=.84f;}
            i.VerticalSpeedIndicator=phase=="landed"?0:phase=="climb"?42:-6.5f;
            i.Speed=phase=="landed"?0:46;s.IsLanded=phase=="landed";
            s.Gear=(VehicleComponentDeploymentState)(phase=="gear"?2:phase is "landed" or "low"?3:1);
            s.Vtol=(VehicleComponentDeploymentState)3;
        }else if(phase is "aborted" or "arrived")q.State=(QuantumTravelState)5;
        else if(phase is not ("cruise" or "other" or "rover" or "frozen" or "gap" or "stride")){
            q.State=(QuantumTravelState)(phase=="align"?3:4);
            q.Destination=phase switch {
                "station" or "metrics" or "revision" or "late"=>Place("Port Tressler"),"nyx"=>Place("Pyro Gateway"),
                "unknown"=>Place("<img src=x> Prospect 77"),"null"=>null,"city"=>Place("New Babbage"),
                "wiley"=>Place("Wiley Flats"),"pyro"=>Place("Monox"), "lagrange"=>Place("HUR-L1"), "hidden"=>Place("Azure Station"),
                _=>Place("microTech")
            };
            q.CalibrationRatio=.77f;q.SpoolRatio=.92f;
            if(phase is not ("align" or "early")){q.EtaSeconds=93.3f;q.RemainingDistanceM=1540039000;}
        }
        return frame;
    }
}
