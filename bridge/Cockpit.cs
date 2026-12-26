using Microsoft.AspNetCore.Http.Features;
using System.Text.Json;
using System.Text.Json.Serialization;

sealed partial class DisplayStore
{
    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    public record Keycap(string Name, string Label, string Color, int HoldMs, bool Directional = false);
    public record Layout(string Ship, Keycap?[]? Slots);
    static readonly JsonSerializerOptions web = new(JsonSerializerDefaults.Web);

    // Same-directory rename keeps the previous settings intact if a write fails.
    private IResult Local(Func<IResult> work) {
        lock(gate) {
            try { return work(); }
            catch(Exception e) when (e is IOException or UnauthorizedAccessException or JsonException) {
                return Results.StatusCode(503);
            }
        }
    }
    private void WriteLocal<T>(string name,T value) {
        Directory.CreateDirectory(directory);
        string temp=Path.Combine(directory,Path.GetRandomFileName());
        try {
            File.WriteAllBytes(temp,JsonSerializer.SerializeToUtf8Bytes(value,web));
            File.Move(temp,Path.Combine(directory,name),true);
        } finally { File.Delete(temp); }
    }

    private static bool Valid(Layout? layout) =>
        layout?.Ship is {Length:>0 and <=96} ship && char.IsAsciiLetterOrDigit(ship[0]) &&
        ship.All(c=>char.IsAsciiLetterOrDigit(c)||c is '_' or '-') &&
        (layout.Slots==null || (layout.Slots.Length==12 && layout.Slots.All(k=>k==null ||
            (k.Name is {Length:>0 and <=160} && !k.Name.Any(char.IsControl) &&
             k.Label is {Length:<=24} && !k.Label.Any(char.IsControl) &&
             k.Color is "cyan" or "gold" or "mint" or "violet" &&
             k.HoldMs is >=0 and <=10000 && k.HoldMs%100==0))));

    private Dictionary<string,Keycap?[]> Layouts() {
        var path=Path.Combine(directory,"mfd.json");
        if(!File.Exists(path)) return new();
        var saved=JsonSerializer.Deserialize<Dictionary<string,Keycap?[]>>(File.ReadAllBytes(path),web);
        if(saved==null || saved.Count>513 || saved.Any(p=>p.Value==null || !Valid(new Layout(p.Key,p.Value))))
            throw new JsonException();
        return saved;
    }
    // The old file is a rollback snapshot. Do not overwrite it on migration.
    // Only the requested vehicle and shared fallback travel to the display.
    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    public record MfdPage(string Title, Keycap?[] Slots);
    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    public record WorkspaceQuery(string Ship);
    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    public record WorkspaceChange(string Ship, string Revision, MfdPage[] Pages);
    private record WorkspaceStore(int Version, string Revision, Dictionary<string,MfdPage[]> Vehicles);
    private const string workspaceName="workspaces.json";
    private string? changedWorkspace;
    public string? ChangedWorkspace => Volatile.Read(ref changedWorkspace);

    private static bool ValidPages(string ship,MfdPage[]? pages) =>
        pages is {Length:>=1 and <=6} &&
        pages.All(p=>p!=null && p.Title is {Length:>0 and <=24} && !string.IsNullOrWhiteSpace(p.Title) &&
            p.Title.Trim()==p.Title && !p.Title.Any(char.IsControl) &&
            p.Slots!=null && Valid(new Layout(ship,p.Slots))) &&
        pages.Select(p=>p.Title).Distinct(StringComparer.OrdinalIgnoreCase).Count()==pages.Length;

    private WorkspaceStore Workspaces() {
        var path=Path.Combine(directory,workspaceName);
        if(!File.Exists(path))return new(1,"legacy",Layouts().ToDictionary(
            p=>p.Key,p=>new[]{new MfdPage("Main",p.Value)}));
        var data=JsonSerializer.Deserialize<WorkspaceStore>(File.ReadAllBytes(path),web);
        if(data is not {Version:1,Vehicles.Count:<=513} || !Guid.TryParseExact(data.Revision,"N",out _) ||
            data.Vehicles.Any(p=>!ValidPages(p.Key,p.Value)))throw new JsonException();
        return data;
    }

    public async Task<IResult> ReadWorkspace(HttpContext ctx) {
        var (query,error)=await TouchJson.Read<WorkspaceQuery>(ctx);
        if(error!=null)return error;
        if(query==null||!Valid(new Layout(query.Ship,null)))return Results.BadRequest();
        return Local(()=>{
            var data=Workspaces();
            return Results.Json(new {data.Revision,
                shared=data.Vehicles.GetValueOrDefault("shared"),
                vehicle=query.Ship=="shared"?null:data.Vehicles.GetValueOrDefault(query.Ship),
                presets=data.Vehicles.Keys.Where(k=>k!="shared").Order().ToArray()},web);
        });
    }

    private IResult ChangePages(string ship,MfdPage[] pages,string? expected,bool legacy) => Local(()=>{
        Directory.CreateDirectory(directory);
        // A portable copy and an installed copy can use the same profile.
        using var guard=new FileStream(Path.Combine(directory,"mfd-write.lock"),FileMode.OpenOrCreate,
            FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);
        var data=Workspaces();
        if(legacy){
            // An older phone cannot represent extra pages or a custom page title.
            if(data.Vehicles.TryGetValue(ship,out var current) &&
                (current.Length>1||current[0].Title!="Main"))return Results.Conflict();
        }else if(data.Revision!=expected)return Results.Conflict();
        if(pages.Length==0)data.Vehicles.Remove(ship);
        else data.Vehicles[ship]=pages;
        if(data.Vehicles.Count>513)return Results.BadRequest();
        var revision=Guid.NewGuid().ToString("N");
        WriteLocal(workspaceName,data with {Revision=revision});
        Volatile.Write(ref changedWorkspace,revision);
        if(legacy)return Results.NoContent();
        return Results.Json(new {revision});
    });

    public async Task<IResult> SaveWorkspace(HttpContext ctx) {
        if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
            limit.MaxRequestBodySize=48*1024;
        var (change,error)=await TouchJson.Read<WorkspaceChange>(ctx);
        if(error!=null)return error;
        if(change==null || !Valid(new Layout(change.Ship,null)) || string.IsNullOrEmpty(change.Revision) ||
            change.Pages==null || (change.Pages.Length>0&&!ValidPages(change.Ship,change.Pages)))
            return Results.BadRequest();
        return ChangePages(change.Ship,change.Pages,change.Revision,false);
    }

    public IResult ReadMfd() => Local(()=>Results.Json(
        Workspaces().Vehicles.ToDictionary(p=>p.Key,p=>p.Value[0].Slots),web));

    public async Task<IResult> SaveMfd(HttpContext ctx) {
        if(!ctx.Request.HasJsonContentType()) return Results.BadRequest();
        if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
            limit.MaxRequestBodySize=16*1024;
        var (layout,error)=await TouchJson.Read<Layout>(ctx);
        if(error!=null)return error;
        if(layout==null || !Valid(layout)) return Results.BadRequest();
        return ChangePages(layout.Ship,layout.Slots==null?[]:[new MfdPage("Main",layout.Slots)],null,true);
    }
}
