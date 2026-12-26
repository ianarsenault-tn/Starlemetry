using System.Diagnostics;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Grpc.Core;
using Grpc.Net.Client;
using Sc.Game.Telemetry.V1;

// Local, single-user display. Logging stays off. Flight capture is opt-in.
var test = args.Contains("--simulator");
var tabSession = args.Contains("--tab");
var interactive=OperatingSystem.IsWindows()&&!test&&!tabSession&&!args.Contains("--no-browser");
using var desktop=interactive?new DesktopLaunch("Starlemetry.Dashboard"):null;
if(desktop is {Primary:false})return;
void StartupError(string message){
    Console.Error.WriteLine(message);
    if(interactive)DesktopLaunch.Notice(message);
    Environment.ExitCode=1;
}
long lastViewer=Environment.TickCount64;
var home = AppContext.BaseDirectory;
var bundled = Directory.Exists(Path.Combine(home,"Resources"));
var root = bundled ? Path.Combine(home,"Resources") : home;
if (!File.Exists(Path.Combine(root, "Starlemetry.html")) || !Directory.Exists(Path.Combine(root,"Models"))) {
    StartupError("Starlemetry needs its display and models. Choose Extract All on the ZIP, then run Starlemetry.exe beside the Resources folder.");
    return;
}
var builder = WebApplication.CreateSlimBuilder(new WebApplicationOptions {
    Args = [], ContentRootPath = root, EnvironmentName = "Production"
});
builder.Logging.ClearProviders();
builder.WebHost.ConfigureKestrel(k => {
    k.AddServerHeader = false;
    k.Limits.MaxRequestBodySize = 1024;
    k.Listen(IPAddress.Loopback, 0);
});
var app = builder.Build();
var key = Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
var shell = File.ReadAllText(Path.Combine(root, "Starlemetry.html")).Replace("<!--BRIDGE-->",
    $"<meta name=\"starlemetry-key\" content=\"{key}\"><meta name=\"starlemetry-mode\" content=\"{(test ? "simulator" : "game")}\">");
var files = Directory.EnumerateFiles(Path.Combine(root, "Models"), "*.glb", SearchOption.AllDirectories)
    .ToDictionary(f => "/" + Path.GetRelativePath(root, f).Replace('\\','/'));
var recorder = new FlightRecorder(test);
var pins = new InstrumentPins(test);
var display = new DisplayStore(test);
recorder.Options=display.LoadAssists();
var live = new Receiver(test,recorder);
using var updates=new Updates(test,display,live,app.Lifetime);
await using var touch = new TouchServer(test,live,display,new TouchAtlas(files));
try{display.RecoverSettings(pins);}
catch(Exception ex) when(ex is IOException or UnauthorizedAccessException or JsonException){
    StartupError("Cannot finish settings recovery. Close other Starlemetry windows, check your profile folder and relaunch. Your recovery file was kept.");
    return;
}
app.Use(async (ctx, next) => {
    var req = ctx.Request;
    var origin = $"http://127.0.0.1:{ctx.Connection.LocalPort}";
    var response = ctx.Response;
    response.Headers["Cache-Control"] = "no-store";
    response.Headers["X-Content-Type-Options"] = "nosniff";
    response.Headers["Cross-Origin-Resource-Policy"] = "same-origin";
    response.Headers["Referrer-Policy"] = "no-referrer";
    response.Headers["Content-Security-Policy"] =
        "default-src 'none'; img-src 'self' blob: data:; connect-src 'self' wss://mfd.starlemetry.com; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";
    if (req.Host.Value != origin[7..] ||
        (req.Headers.TryGetValue("Origin",out var source) && source != origin) ||
        req.Headers["Sec-Fetch-Site"].ToString() is "cross-site" or "same-site" ||
        (req.Path.StartsWithSegments("/api") && req.Headers["X-Starlemetry"] != key)) {
        response.StatusCode=403; return;
    }
    await next();
});
app.MapGet("/", () => Results.Content(recorder.Options.Streamer?
    shell.Replace("<body data-mode=", "<body class=\"streamer\" data-mode="):shell, "text/html", Encoding.UTF8));
app.MapGet("/START HERE.html", () => Results.File(Path.Combine(home,"START HERE.html"),"text/html; charset=utf-8"));
app.MapGet("/Models/{**file}", (HttpContext c) =>
    files.TryGetValue(c.Request.Path.Value!,out var path)
        ? Results.File(path, "model/gltf-binary") : Results.NotFound());
app.MapGet("/terms", () => Results.File(Path.Combine(root,"sdk","LICENSE"),"text/plain; charset=utf-8"));
app.MapPost("/api/connect", async (HttpContext c) => {
    if (!string.Equals(c.Request.ContentType?.Split(';')[0].Trim(),"text/plain",StringComparison.OrdinalIgnoreCase)) return Results.BadRequest();
    using var reader = new StreamReader(c.Request.Body,Encoding.UTF8);
    var phrase=(await reader.ReadToEndAsync(c.RequestAborted)).Trim();
    if (test) phrase="starlemetry-test-fixture";
    if (phrase.Length is 0 or >128 || phrase.Any(ch => ch<' '|| ch>'~'))return Results.BadRequest();
    live.Connect(phrase);
    return Results.NoContent();
});
app.MapPost("/api/disconnect", () => { live.Stop();return Results.NoContent(); });
app.MapPost("/api/exit", (HttpContext c) => {
    // A tab can be out of date. Recheck the recorder under the receiver lock.
    var confirmation=c.Request.Query["confirm"].ToString();
    if(confirmation is not ("exit" or "save" or "acknowledge"))return Results.BadRequest();
    var status=live.Stop("exit",confirmation);
    if(status!=StatusCodes.Status204NoContent)return Results.StatusCode(status);
    // Let the browser receive the response before stopping the HTTP server.
    c.Response.OnCompleted(()=>{
        app.Lifetime.StopApplication();
        return Task.CompletedTask;
    });
    return Results.NoContent();
});
app.MapGet("/api/updates",updates.Status);
app.MapPost("/api/updates/automatic",(bool enabled)=>display.AutoUpdates(enabled));
app.MapPost("/api/updates/check",updates.Check);
app.MapPost("/api/updates/download",(string choice)=>updates.Download(choice));
app.MapPost("/api/updates/cancel",updates.Cancel);
app.MapPost("/api/updates/reveal",(Func<HttpContext,Task<IResult>>)updates.Reveal);
app.MapPost("/api/updates/install",(Func<HttpContext,Task<IResult>>)updates.Install);
app.MapGet("/api/diagnostics", () => Results.Json(live.Diagnostics()));
app.MapPost("/api/actions/catalog", live.ActionCatalog);
app.MapPost("/api/actions/list", live.ListActions);
app.MapGet("/api/action-pins", (Func<IResult>)display.ActionPins);
app.MapPost("/api/action-pins", (string[] pins) => display.ActionPins(pins));
app.MapGet("/api/mfd", display.ReadMfd);
app.MapGet("/api/companion",()=>Results.Json(recorder.Options));
app.MapPost("/api/companion",(AssistOptions value)=>display.SaveAssists(value,recorder));
app.MapGet("/api/journal",display.ReadNotes);
app.MapPost("/api/journal",(Func<HttpContext,Task<IResult>>)display.SaveNote);
app.MapGet("/api/plan",display.ReadPlan);
app.MapPost("/api/plan/save",(Func<HttpContext,Task<IResult>>)display.SavePlan);
app.MapPost("/api/mfd", (Func<HttpContext,Task<IResult>>)display.SaveMfd);
app.MapGet("/api/workspace/version",()=>Results.Json(new {revision=display.ChangedWorkspace}));
app.MapPost("/api/workspace/read",(Func<HttpContext,Task<IResult>>)display.ReadWorkspace);
app.MapPost("/api/workspace/save",(Func<HttpContext,Task<IResult>>)display.SaveWorkspace);
app.MapGet("/api/pilot", display.ReadPilot);
app.MapGet("/api/pilot/current", live.CurrentHandle);
app.MapPost("/api/pilot", display.LoadPilot);
app.MapDelete("/api/pilot", display.RemovePilot);
app.MapGet("/api/touch", touch.Status);
app.MapPost("/api/touch", touch.Start);
app.MapDelete("/api/touch", touch.Stop);
app.MapDelete("/api/touch/pairing", touch.Unpair);
app.MapPost("/api/touch/resume", touch.Resume);
app.MapPost("/api/touch/controls", touch.SetControls);
app.MapPost("/api/touch/link", (Func<HttpContext,Task<IResult>>)touch.Link);
app.MapPost("/api/actions/trigger", (ActionInput input, HttpContext c) => live.TriggerAction(input,c.RequestAborted));
app.MapPost("/api/actions/lock", (ActionLock input) => live.LockActions(input));
app.MapGet("/api/instruments", pins.Read);
app.MapPost("/api/instruments", pins.Save);
app.MapDelete("/api/instruments", pins.Remove);
app.MapGet("/api/settings",display.SettingsStatus);
app.MapPost("/api/settings/started",display.FinishSetup);
app.MapGet("/api/settings/export",()=>display.ExportSettings(pins));
app.MapPost("/api/settings/preview",(Func<HttpContext,Task<IResult>>)(ctx=>display.ImportSettings(ctx,pins,live,false)));
app.MapPost("/api/settings/restore",(Func<HttpContext,Task<IResult>>)(ctx=>display.ImportSettings(ctx,pins,live,true)));
app.MapGet("/api/flight-settings", display.FlightSettings);
app.MapPost("/api/flight-settings", display.SaveFlightSettings);
app.MapGet("/api/display", display.Read);
app.MapPost("/api/display", (Func<HttpContext,Task<IResult>>)display.Save);
app.MapPost("/api/record/start", live.StartRecording);
app.MapPost("/api/record/stop", live.StopRecording);
app.MapPost("/api/record/bookmark", live.MarkRecording);
app.MapGet("/api/record/storage",recorder.Storage);
app.MapPost("/api/flights/remove",(Func<HttpContext,Task<IResult>>)recorder.Remove);
app.MapGet("/api/flights", recorder.Library);
app.MapGet("/api/flights/{id}", (string id) => recorder.Read(id));
app.MapGet("/api/stream", async (HttpContext c) => {
    c.Response.ContentType = "application/x-ndjson";
    var cancel=c.RequestAborted;
    string? prev=null;
    var last=Environment.TickCount64-1000;
    while(!cancel.IsCancellationRequested){
        if(tabSession)Volatile.Write(ref lastViewer,Environment.TickCount64);
        var line=live.Current;
        if (prev!=line || Environment.TickCount64-last>=1000) {
            await c.Response.WriteAsync(line+"\n",cancel);
            await c.Response.Body.FlushAsync(cancel);
            if(line==Receiver.ExitNotice)break;
            prev=line;last=Environment.TickCount64;
        }
        await Task.Delay(20,cancel);
    }
});
app.Lifetime.ApplicationStopping.Register(()=>live.Stop("exit"));
using var recorderTimer=new Timer(_=>live.Tick(),null,100,100);
await app.StartAsync();
updates.Start();
await touch.Restore();
var url=app.Urls.Single()+"/";
Console.WriteLine($"Starlemetry {Program.AppVersion} {(test?"test simulator":"for Star Citizen")}  |  Actions locked at startup  |  SDK sc-5.0.4");
Console.WriteLine(url);
Console.WriteLine(tabSession ? "Closes after 60 seconds without a viewer." :
    "Use Exit in the dashboard to close Starlemetry.");
if(tabSession){
    // A hosted preview has no user-facing console. Stop when its last viewer goes away.
    _=Task.Run(async ()=>{
        var ending=app.Lifetime.ApplicationStopping;
        try {
            while(!ending.IsCancellationRequested){
                await Task.Delay(TimeSpan.FromSeconds(4),ending);
                if(Environment.TickCount64-Volatile.Read(ref lastViewer)>60_000){
                    app.Lifetime.StopApplication();return;
                }
            }
        }catch(OperationCanceledException){}
    });
}
if(desktop!=null)desktop.Listen(()=>DesktopLaunch.Browser(url));
else if(!args.Contains("--no-browser"))DesktopLaunch.Browser(url);
await app.WaitForShutdownAsync();

sealed partial class Receiver(bool test,FlightRecorder recorder) {
    public AssistOptions Suggestions=>recorder.Options;
    private readonly object sync = new();
    private CancellationTokenSource? active;
    private string json = "{\"status\":\"off\"}";
    private long last,received,repeats,gaps,interruptions;
    private ulong? sequence;
    private uint? contractRevision;
    private object? contract;
    private readonly Queue<long> arrivals=new();
    private bool streaming;
    private static readonly string stale = "{\"status\":\"stale\"}";
    public string Current {
        get { lock(sync) return json; }
    }
    // User-initiated lookup only. Keep identity out of frames, diagnostics and flight recordings.
    private string? currentHandle;
    public IResult CurrentHandle() {
        lock(sync) return Results.Json(new {
            handle=streaming && Environment.TickCount64-last<=2000 ? currentHandle : null
        });
    }
    private void ResetMeter() {
        recorder.ResetSeat();
        currentHandle=null;
        streaming=false;last=received=repeats=gaps=interruptions=0;
        arrivals.Clear();sequence=null;ForgetContract();
    }
    private void Trim(long now) {
        while(arrivals.Count>0&&arrivals.Peek()<now-2000)arrivals.Dequeue();
    }
    public object Diagnostics() {
        lock(sync) {
            long now=Environment.TickCount64;
            Trim(now);
            return new {received,repeats,gaps,interruptions,seq=sequence?.ToString(),
                hz=streaming && arrivals.Count>1 && now>arrivals.Peek()
                    ? Math.Round(1000.0*(arrivals.Count-1)/(now-arrivals.Peek()),1) : 0,
                ageMs=received>0?(long?)(now-last):null, recording=recorder.Snapshot(now)};
        }
    }
    public IResult StartRecording() {
        lock(sync) {
            var now=Environment.TickCount64;
            if(!streaming||now-last>2000||recorder.Active)return Results.Conflict();
            return recorder.Start(now,json)?Results.NoContent():Results.StatusCode(507);
        }
    }
    public IResult MarkRecording() {
        lock(sync) {
            var now=Environment.TickCount64;
            if(!streaming||now-last>2000||!recorder.Bookmark(now))return Results.Conflict();
            return Results.NoContent();
        }
    }
    public IResult StopRecording() {
        lock(sync) {
            recorder.Stop(Environment.TickCount64,"stopped");
            return Results.NoContent();
        }
    }
    private void CheckStale(long now) {
        if(!streaming||now-last<=2000)return;
        ResetActions();
        streaming=false;interruptions++;json=stale;
        recorder.Sample(last+2001,stale,false);
    }
    public void Tick() {
        lock(sync) {
            long now=Environment.TickCount64;
            CheckStale(now);
            if(!streaming)recorder.Seat(now,false);
            recorder.Manage(now,streaming,json);
            recorder.Tick(now);
        }
    }
    public const string ExitNotice="{\"status\":\"exited\"}";
    public int Stop(string reason="disconnect",string? confirmation=null) {
        CancellationTokenSource? old;
        lock(sync){
            if(json==ExitNotice)return StatusCodes.Status204NoContent;
            if(confirmation!=null&&recorder.Active&&confirmation!="save")return StatusCodes.Status409Conflict;
            recorder.Stop(Environment.TickCount64,reason);
            if(confirmation!=null&&recorder.SaveFailed&&confirmation!="acknowledge")
                return StatusCodes.Status507InsufficientStorage;
            ResetActions();
            old=active;active=null;ResetMeter();
            json=reason=="exit"?ExitNotice:"{\"status\":\"off\"}";
        }
        old?.Cancel();
        return StatusCodes.Status204NoContent;
    }
    public void Connect(string phrase) {
        CancellationTokenSource cts;
        CancellationTokenSource? old;
        lock(sync){
            if(json==ExitNotice||updating)return;
            cts=new CancellationTokenSource();
            recorder.Stop(Environment.TickCount64,"reconnect");
            ResetActions();
            old=active;active=cts;ResetMeter();json="{\"status\":\"connecting\"}";
        }
        old?.Cancel();
        _=Task.Run(()=>Read(phrase,cts));
    }
    private void Status(CancellationTokenSource session,string status) {
        lock(sync) {
            if (active!=session)return;
            ResetActions();
            if(streaming)interruptions++;
            streaming=false;arrivals.Clear();ForgetContract();
            json=JsonSerializer.Serialize(new {status});
            var now=Environment.TickCount64;
            recorder.Sample(now,json,false);
            if(status!="waiting")recorder.Stop(now,status);
        }
    }
    private bool Frame(CancellationTokenSource session,TelemetryStreamResponse frame,
                       GameTelemetryService.GameTelemetryServiceClient client,Metadata metadata) {
        lock(sync) {
            if(active!=session)return false;
            var seq=frame.Header.Sequence;
            if(sequence==seq){repeats++;return false;}
            var now=Environment.TickCount64;
            CheckStale(now);
            // The game builds frames faster than it streams them. Measure time
            // between fresh deliveries, not jumps in the SDK sequence number.
            // CheckStale and Status have already counted any signal loss.
            var restarted=sequence>seq;
            long? intervalMs=streaming&&!restarted?now-last:null;
            if(intervalMs>=250)gaps++;
            if(restarted)ForgetContract();
            ObserveActions(frame,client,metadata,restarted);
            currentHandle=frame.Actor?.State?.PlayerName;
            sequence=seq;received++;last=now;streaming=true;
            arrivals.Enqueue(now);Trim(now);
            json=JsonSerializer.Serialize(Extract(frame,intervalMs));
            var actor=frame.Actor?.State;
            recorder.Seat(now,(int?)frame.Game?.State==3&&actor?.Locomotion==ActorLocomotionState.Seated&&
                (int)actor.CrewRole==1&&(int?)frame.Vehicle?.State?.Type is 1 or 2 or 3);
            recorder.Sample(now,json,true);
            return true;
        }
    }
    private async Task Read(string phrase, CancellationTokenSource session) {
        var cancel=session.Token;
        var backoff=1000;
        try {
            using var channel=GrpcChannel.ForAddress(test ? "http://127.0.0.1:12942":"http://127.0.0.1:2942",
                new GrpcChannelOptions { HttpHandler = new SocketsHttpHandler {
                    UseProxy=false,AllowAutoRedirect=false,ConnectTimeout=TimeSpan.FromSeconds(4)
                }});
            var client=new GameTelemetryService.GameTelemetryServiceClient(channel);
            var metadata=new Metadata {{"authorization","Bearer "+phrase}};
            while(!cancel.IsCancellationRequested) {
                try {
                    using var timeout=CancellationTokenSource.CreateLinkedTokenSource(cancel);
                    timeout.CancelAfter(8000);
                    using var rpc=client.TelemetryStream(new TelemetryStreamRequest(),metadata,cancellationToken:timeout.Token);
                    while(await rpc.ResponseStream.MoveNext(timeout.Token)) {
                        var frame=rpc.ResponseStream.Current;
                        if(frame.Header is null || !Frame(session,frame,client,metadata))continue;
                        timeout.CancelAfter(8000);
                        backoff=1000;
                    }
                }
                catch(RpcException e) when (e.StatusCode==StatusCode.Unauthenticated) {
                    Status(session,"auth"); return;
                }
                catch(RpcException e) when (e.StatusCode==StatusCode.Unimplemented) {
                    Status(session,"version"); return;
                }
                catch(RpcException) { }
                catch(OperationCanceledException) when(!cancel.IsCancellationRequested) { }
                if(cancel.IsCancellationRequested)return;
                Status(session,"waiting");
                await Task.Delay(backoff,cancel);
                backoff=Math.Min(backoff*2,8000);
            }
        } catch(OperationCanceledException) { }
        catch(Exception) { Status(session,"error"); }
    }
    private static double? Valid(double value) => double.IsFinite(value)?value:null;
    private static double? Positive(double value) => value>=0?Valid(value):null;
    private static object? Location(LocationName? place) => place==null?null:new {id=place.Id,name=place.DisplayName};
    private static double? Ratio(float value)=>value is >=0 and <=1?value:null;
    private static double? Fraction(Gauge? gauge)=>gauge?.Max>0&&float.IsFinite(gauge.Max)?Ratio(gauge.Current/gauge.Max):null;
    private static string? Label(string? text,int limit)=>text?.Length>limit?text[..limit]:text;
    private void ForgetContract(){contractRevision=null;contract=null;}
    private object? Tracked(ActorContract? current){
        // CIG sends the body once per revision, sometimes several frames late.
        // Snapshot only the displayed fields so a recording can start mid-contract.
        if(current==null){ForgetContract();return null;}
        if(current.Revision!=contractRevision){
            contractRevision=current.Revision;contract=null;
        }
        if(current.Details is { } d)contract=new {
            title=Label(d.Title,256),objective=Label(d.CurrentObjective?.Text,512),
            done=d.ObjectivesCompleted,total=d.ObjectivesTotal,ends=d.HasEndsAtUnixMs?(long?)d.EndsAtUnixMs:null
        };
        return contract;
    }
    private static object? Performance(GameDebugInfo? debug)=>debug==null?null:new {
        fps=Positive(debug.Fps),server=debug.Server==null?null:Positive(debug.Server.Fps),
        gpu=debug.HasGpuMs?Positive(debug.GpuMs):null,
        ping=debug.Network==null?null:Positive(debug.Network.PingMs),
        loss=debug.Network==null?null:Positive(debug.Network.PacketLossPercent),
        used=debug.Vram?.UsedMb,budget=debug.Vram?.BudgetMb
    };
    private static object? Systems(VehicleState? ship,WeaponsFrame? weapons,ActorState? actor) {
        if(ship==null)return null;
        var p=ship.Power;var a=ship.Annunciators;
        var group=weapons?.Weapons.Where(w=>w.ContainedInPreset).ToArray();
        long? Charges(int type) {
            var pods=weapons?.Countermeasures.Where(c=>(int)c.Type==type).ToArray();
            return pods is {Length:>0}?pods.Sum(c=>(long)c.Amount):null;
        }
        return new {
            seat=actor?.HasOperatorMode==true?(int?)actor.OperatorMode:null,
            lights=ship.LightsEnabled,doors=(int?)ship.Doors?.OpenState,locks=(int?)ship.Doors?.LockState,
            master=(int?)ship.MasterMode?.Mode,spooled=ship.MasterMode?.Spooled,
            health=ship.HasHealth?Ratio(ship.Health):null,
            shield=ship.Shields==null?null:Ratio(ship.Shields.Level),
            faces=ship.Shields?.Faces.Select(Ratio).ToArray(),
            power=p==null?null:new {
                plant=p.Powerplants,engines=p.Engines,shields=p.ShieldGenerators,emitters=p.ShieldEmitters,
                weapons=p.Weapons,cooling=p.Coolers,sensors=p.Sensors,life=p.LifeSupport,gravity=p.GravityGenerators
            },
            alerts=a==null?null:new {
                plant=(int)a.Pwr,engines=(int)a.Thr,shields=(int)a.Shld,weapons=(int)a.Wpn,
                cooling=(int)a.Cool,sensors=(int)a.Radr,drive=(int)a.Qdrv,
                proximity=(int)a.Prox,hit=(int)a.Hit,missile=(int)a.Misl
            },
            weapons=weapons==null||group==null?null:new {
                preset=weapons.PresetName,ready=group.Count(w=>w.ReadyToFire),total=group.Length,
                aim=weapons.Settings is { } settings ? new {
                    lag=settings.UseLagPips,single=settings.UseSinglePips,fading=settings.UseFadingPips,
                    locked=settings.GimbalsLocked
                } : null,
                decoys=Charges(1),noise=Charges(2),
                mounts=weapons.Weapons.Select(w=>new {
                    name=Label(w.Name,96),powered=w.IsPowered,ready=w.ReadyToFire,selected=w.ContainedInPreset
                }).ToArray()
            }
        };
    }
    private object Extract(TelemetryStreamResponse f,long? intervalMs) {
        var ship=f.Vehicle?.State;var drive=ship?.QuantumTravel;var flight=ship?.Flight;
        var s=flight?.State;var i=flight?.Instruments;var actor=f.Actor?.State;
        var env=f.Actor?.Environment;var vitals=f.Actor?.Vitals;
        var settings=flight?.Settings;
        return new {
            status="online",seq=f.Header.Sequence.ToString(),game=(int?)f.Game?.State,menuOpen=f.Game?.MenuOpen,
            streamFrame=received,intervalMs,
            gameTimeMs=f.Header.GameTimeUnixMs,shipClass=ship?.ClassName,
            role=(int?)actor?.CrewRole, locomotion=(int?)actor?.Locomotion, seated=actor?.Locomotion==ActorLocomotionState.Seated,
            operatorMode=actor?.HasOperatorMode==true?(int?)actor.OperatorMode:null,
            places=actor?.Location?.Hierarchy.Select(Location).ToArray(),
            mission=Tracked(actor?.TrackedContract),performance=Performance(f.Game?.Debug),
            vitals=vitals==null&&env==null?null:new {
                health=Fraction(vitals?.Health),oxygen=Fraction(vitals?.Oxygen),
                food=Fraction(vitals?.Hunger),water=Fraction(vitals?.Thirst),
                core=vitals?.BodyTemperature==null?null:Valid(vitals.BodyTemperature.Current),
                pulse=vitals==null?null:Positive(vitals.HeartRate),
                radiation=env==null?null:Positive(env.AmbientRadiationRate)
            },
            surroundings=actor?.Locomotion is ActorLocomotionState.OnFoot or ActorLocomotionState.Eva?new {
                eva=actor.Locomotion==ActorLocomotionState.Eva,
                temp=env==null?null:Valid(env.ExternalTemperature),air=env?.BreathableAtmosphere,
                gravity=vitals==null?null:Positive(vitals.Gravity),pressure=vitals==null?null:Positive(vitals.Pressure)
            }:null,
            systems=Systems(ship,f.Weapons,actor),
            ship=ship?.Name,vehicleType=(int?)ship?.Type,
            qt=drive is null?null:new {
                state=(int)drive.State,dest=Location(drive.Destination),
                eta=drive.HasEtaSeconds?Positive(drive.EtaSeconds):null,
                meters=drive.HasRemainingDistanceM?Positive(drive.RemainingDistanceM):null,
                spool=Valid(drive.SpoolRatio),calibration=Valid(drive.CalibrationRatio)
            },
            // Mechanical state and instruments are independent SDK messages.
            flight=i==null&&s==null&&settings==null?null:new {
                radar=i!=null&&Math.Abs(i.RadarAltitude)<1_000_000?Valid(i.RadarAltitude):null,
                msl=i?.HasAltitude==true&&Math.Abs(i.Altitude)<1_000_000?Valid(i.Altitude):null,
                vsi=i==null?null:Valid(i.VerticalSpeedIndicator),speed=i==null?null:Positive(i.Speed),
                heading=i==null?null:Valid(i.Heading),density=i==null?null:Positive(i.AtmosphericDensity),
                gear=s?.HasGear==true?(int?)s.Gear:null,vtol=s?.HasVtol==true?(int?)s.Vtol:null,
                landed=s?.IsLanded,coupled=settings?.IfcsCoupled?.Active,
                g=i?.GMeter==null?null:Valid(i.GMeter.Current),peak=i?.GMeter==null?null:Valid(i.GMeter.Max),
                cruise=settings?.IfcsCruiseMode?.Active,limiter=settings?.IfcsSpeedLimiter?.Active,
                safe=settings?.IfcsGSafe?.Active,safeOverride=settings?.IfcsGSafeDisabledByBoost,
                boosting=i?.Boost?.Engaged,critical=i?.Boost?.Critical,
                boost=i?.Boost==null?null:Ratio(i.Boost.Reserves),h2=i==null?null:Ratio(i.HydrogenFuel),
                qfuel=i?.HasQuantumFuel==true?Ratio(i.QuantumFuel):null
            }
        };
    }
}

partial class Program
{
    internal static readonly string AppVersion = Assembly.GetExecutingAssembly().GetCustomAttribute<AssemblyInformationalVersionAttribute>()!.InformationalVersion.Split('+')[0];
}
