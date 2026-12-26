using Microsoft.AspNetCore.Http.Features;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;

// Only the authenticated PC dashboard can transfer settings. Each section is
// typed and validated. No filenames, image data, pairing keys or permissions.
sealed partial class DisplayStore
{
    const string Previous = "previous-settings.json", Pending = "restore-pending.json";
    const int TransferLimit = 64 * 1024 * 1024;
    static readonly JsonSerializerOptions transfer = new() {
        PropertyNamingPolicy=JsonNamingPolicy.CamelCase, MaxDepth=14,
        RespectRequiredConstructorParameters=true, AllowDuplicateProperties=false,
        UnmappedMemberHandling=JsonUnmappedMemberHandling.Disallow
    };
    sealed record Screen(string Quality,bool FinalApproach,bool NightMode,int DayBrightness,int NightBrightness) {
        public Settings Apply(Settings original) => new(Quality,FinalApproach,original.ShowPortrait,original.Portrait,
            NightMode,DayBrightness,NightBrightness);
    }
    sealed record Places(string[] Saved,string[] Favorites,string[] Stops) {
        public NavigationPlan ToPlan(string revision)=>new(1,revision,Saved,Favorites,Stops);
    }
    sealed record Profile(string Format,int Version,Screen Screen,FlightChoices Flight,
        InstrumentPins.Layouts Instruments,string[] Actions,Dictionary<string,MfdPage[]> Pages,Places Places)
    {
        public bool IsValid() => Format=="starlemetry-settings" && Version==1 && Screen!=null &&
            Valid(Screen.Apply(Defaults)) && Flight!=null && Valid(Flight) && InstrumentPins.Valid(Instruments) &&
            ValidPins(Actions) && Pages is {Count:<=513} && Pages.All(p=>ValidPages(p.Key,p.Value)) &&
            Places!=null && Places.ToPlan("empty").Valid();
        public IEnumerable<string> ChangesFrom(Profile prior) {
            static bool Same<T>(T a,T b)=>JsonElement.DeepEquals(JsonSerializer.SerializeToElement(a,transfer),
                JsonSerializer.SerializeToElement(b,transfer));
            if(Screen!=prior.Screen)yield return "display";
            if(Flight!=prior.Flight)yield return "flight";
            if(!Same(Instruments,prior.Instruments))yield return "instruments";
            if(!Actions.SequenceEqual(prior.Actions))yield return "action pins";
            if(!Same(Pages,prior.Pages))yield return "MFD pages";
            if(!Same(Places,prior.Places))yield return "navigation";
        }
        public object Summary()=>new {
            layouts=Instruments.Ships.Count, shared=Instruments.Shared.Length, buttons=Actions.Length,
            pages=Pages.Values.Sum(p=>p.Length), vehicles=Pages.Count, saved=Places.Saved.Length,
            favorites=Places.Favorites.Length, stops=Places.Stops.Length, quality=Screen.Quality, motion=Flight.Motion
        };
    }
    bool Has(string name)=>File.Exists(Path.Combine(directory,name));
    public IResult SettingsStatus()=>Local(()=>Results.Json(new {
        first=!Has("setup-complete.json")&&!Has("display.json")&&!Has(FlightFile)&&!Has("instruments.json")&&
            !Has(workspaceName)&&!Has("mfd.json")&&!Has(planFile)&&!HasDevice,
        undo=Has(Previous)
    }));
    public IResult FinishSetup()=>Local(()=>{WriteLocal("setup-complete.json",true);return Results.NoContent();});

    T ReadExisting<T>(string name,T fallback,JsonSerializerOptions? options=null) where T:class {
        string path=Path.Combine(directory,name);
        if(!File.Exists(path))return fallback;
        if(new FileInfo(path).Length>TransferLimit)throw new JsonException();
        return JsonSerializer.Deserialize<T>(File.ReadAllBytes(path),options)??throw new JsonException();
    }
    Settings CurrentScreen(){
        var value=ReadExisting("display.json",Defaults);
        return Valid(value)?value:throw new JsonException();
    }
    Profile Capture(InstrumentPins pins){
        var s=CurrentScreen();
        var plan=LoadPlan();
        var data=new Profile("starlemetry-settings",1,
            new(s.Quality,s.FinalApproach,s.NightMode,s.DayBrightness,s.NightBrightness),
            ReadExisting(FlightFile,new FlightChoices(4,false,"speech",true,"immersive",false),web),
            pins.Load(),ReadExisting<string[]>("action-pins.json",[]),Workspaces().Vehicles,
            new(plan.Saved,plan.Favorites,plan.Stops));
        return data.IsValid()?data:throw new JsonException();
    }
    static byte[] Pack(Profile data){
        var bytes=JsonSerializer.SerializeToUtf8Bytes(data,transfer);
        return bytes.Length<=TransferLimit?bytes:throw new JsonException();
    }
    public IResult ExportSettings(InstrumentPins pins)=>Local(()=>{
        lock(pins.Gate){
            if(Has(Pending))return Results.Conflict();
            return Results.File(Pack(Capture(pins)),"application/json","Starlemetry-settings.json");
        }
    });

    FileStream Guard(string name)=>new(Path.Combine(directory,name+"-write.lock"),FileMode.OpenOrCreate,
        FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);

    // The rollback file contains only the validated portable profile. It is
    // renamed to the undo slot as the commit point. A stopped process leaves
    // it in place for the next launch, before sharing or telemetry can start.
    void ReplaceFile(string dest,byte[] bytes) {
        var temp=Path.Combine(directory,Path.GetRandomFileName());
        try{
            File.WriteAllBytes(temp,bytes);
            File.Move(temp,dest,true);
        }finally{File.Delete(temp);}
    }
    void ApplyProfile(Profile data,Stack<Action>? rollback=null){
        var revision=Guid.NewGuid().ToString("N");
        var screen=data.Screen.Apply(CurrentScreen());
        var files=new Dictionary<string,byte[]>{
            ["display.json"]=JsonSerializer.SerializeToUtf8Bytes(screen),
            [FlightFile]=JsonSerializer.SerializeToUtf8Bytes(data.Flight,web),
            ["action-pins.json"]=JsonSerializer.SerializeToUtf8Bytes(data.Actions),
            ["instruments.json"]=JsonSerializer.SerializeToUtf8Bytes(data.Instruments,web),
            [workspaceName]=JsonSerializer.SerializeToUtf8Bytes(new WorkspaceStore(1,revision,data.Pages),web),
            [planFile]=JsonSerializer.SerializeToUtf8Bytes(data.Places.ToPlan(revision),web)
        };
        foreach(var (name,bytes) in files){
            var dest=Path.Combine(directory,name);
            var original=File.Exists(dest)?File.ReadAllBytes(dest):null;
            if(original!=null&&original.AsSpan().SequenceEqual(bytes))continue;
            ReplaceFile(dest,bytes);
            rollback?.Push(()=>{if(original==null)File.Delete(dest);else ReplaceFile(dest,original);});
        }
        Volatile.Write(ref changedWorkspace,revision);
    }
    Profile LoadSnapshot(string name){
        if(!Has(name))throw new JsonException();
        var data=ReadExisting<Profile>(name,null!,transfer);
        return data!=null&&data.IsValid()?data:throw new JsonException();
    }
    public void RecoverSettings(InstrumentPins pins){
        lock(gate)lock(pins.Gate){
            if(!Has(Pending))return;
            using var mfd=Guard("mfd");
            using var nav=Guard("plan");
            if(!Has(Pending))return;
            ApplyProfile(LoadSnapshot(Pending));
            File.Delete(Path.Combine(directory,Pending));
        }
    }

    public async Task<IResult> ImportSettings(HttpContext ctx,InstrumentPins pins,Receiver live,bool apply){
        var undo=ctx.Request.Query["source"]=="previous";
        Profile? upload=null;
        if(!undo){
            if(!ctx.Request.HasJsonContentType())return Results.StatusCode(415);
            if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
                limit.MaxRequestBodySize=TransferLimit;
            try {
                upload=await JsonSerializer.DeserializeAsync<Profile>(ctx.Request.Body,transfer,ctx.RequestAborted);
                if(upload==null||!upload.IsValid())return Results.BadRequest();
                Pack(upload);
            }catch(JsonException){return Results.BadRequest();}
            catch(BadHttpRequestException e){return Results.StatusCode(e.StatusCode);}
        }
        if(apply&&!live.ReserveMaintenance())return Results.StatusCode(423);
        try{
            return Local(()=>{
                lock(pins.Gate){
                    Directory.CreateDirectory(directory);
                    using var mfd=Guard("mfd");
                    using var nav=Guard("plan");
                    if(Has(Pending))return Results.Conflict();
                    var incoming=undo?LoadSnapshot(Previous):upload!;
                    var before=Capture(pins);
                    // Reject confirmation after any edit on a phone or another tab,
                    // or if the selected file has changed since the preview.
                    var current=Pack(before);
                    var token=Convert.ToHexString(SHA256.HashData(current))+Convert.ToHexString(SHA256.HashData(Pack(incoming)));
                    if(!apply)return Results.Json(new {token,before=before.Summary(),after=incoming.Summary(),changes=incoming.ChangesFrom(before).ToArray()});
                    if(ctx.Request.Query["preview"]!=token)return Results.Conflict();
                    var rollback=new Stack<Action>();
                    var oldRevision=ChangedWorkspace;
                    WriteLocal(Pending,before);
                    try{
                        ApplyProfile(incoming,rollback);
                        File.Move(Path.Combine(directory,Pending),Path.Combine(directory,Previous),true);
                    }catch{
                        while(rollback.TryPop(out var revert))revert();
                        Volatile.Write(ref changedWorkspace,oldRevision);
                        File.Delete(Path.Combine(directory,Pending));
                        throw;
                    }
                    return Results.NoContent();
                }
            });
        }finally{if(apply)live.ReleaseMaintenance();}
    }
}
