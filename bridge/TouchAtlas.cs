using System.IO.Compression;
using System.Reflection;
using System.Text.Json;

// All private map traffic stays on the paired link. A client can select only
// a catalog ID. It cannot request a path, a fleet model or an SDK frame.
sealed class TouchAtlas(IReadOnlyDictionary<string,string> files)
{
    private sealed record DirectoryIndex(string?[] Files,string[] Names,string[] Destinations);
    private static Stream Resource(string name)=>Assembly.GetExecutingAssembly().GetManifestResourceStream(name)!;
    private static DirectoryIndex Load(){
        using var stream=Resource("touch-index.json");
        return JsonSerializer.Deserialize<DirectoryIndex>(stream,JsonSerializerOptions.Web)!;
    }
    private static readonly DirectoryIndex index=Load();
    private static readonly HashSet<string> destinations=new(index.Destinations,StringComparer.Ordinal);
    public static bool IsDestination(string id)=>destinations.Contains(id);
    private static readonly HashSet<string> names=new(index.Names,StringComparer.OrdinalIgnoreCase);
    private readonly SemaphoreSlim loading=new(1);
    private static string? Name(JsonElement node){
        if(node.ValueKind!=JsonValueKind.Object)return null;
        foreach(var key in new[]{"name","id"}){
            if(node.TryGetProperty(key,out var value) && value.ValueKind==JsonValueKind.String &&
               names.TryGetValue(value.GetString()!,out var known))return known;
        }
        return null;
    }
    public object? Route(JsonElement root){
        if(!root.TryGetProperty("game",out var g) || g.ValueKind!=JsonValueKind.Number || g.GetInt32()!=3)return null;
        var here=root.TryGetProperty("places",out var p) && p.ValueKind==JsonValueKind.Array
            ?p.EnumerateArray().Select(Name).OfType<string>().Take(16).ToArray():[];
        if(root.TryGetProperty("qt",out var q) && q.ValueKind==JsonValueKind.Object &&
            q.TryGetProperty("state",out var mode) && mode.GetInt32() is 3 or 4){
            // Unknown names may contain private text. The phase and instruments
            // are still useful to the mobile cockpit without a destination.
            var name=q.TryGetProperty("dest",out var dest)?Name(dest):null;
            return new {here,jump=new {name,state=mode.GetInt32(),eta=q.GetProperty("eta").Clone(),meters=q.GetProperty("meters").Clone()}};
        }
        return new {here};
    }
    public async Task<IResult> Model(HttpContext ctx){
        var ct=ctx.RequestAborted;
        var (document,error)=await TouchJson.Read<JsonDocument>(ctx);
        if(error!=null)return error;
        using var body=document!;
        var root=body.RootElement;
        if(root.ValueKind!=JsonValueKind.Object || !root.TryGetProperty("id",out var id) ||
           id.ValueKind!=JsonValueKind.Number || !id.TryGetInt32(out var number) ||
           number<0 || number>=index.Files.Length)return Results.BadRequest();
        if(!await loading.WaitAsync(0,ct))return Results.StatusCode(429);
        try{
            using var bytes=new MemoryStream();
            if(index.Files[number] is {} key){
                if(!files.TryGetValue(key,out var path))return Results.NotFound();
                await using var file=File.OpenRead(path);
                await using var zip=new GZipStream(bytes,new ZLibCompressionOptions{CompressionLevel=2},true);
                await file.CopyToAsync(zip,ct);
            }else{
                using var worlds=new ZipArchive(Resource("touch-map.zip"));
                using var globe=worlds.GetEntry(number.ToString())!.Open();
                await globe.CopyToAsync(bytes,ct);
            }
            // Leave headroom for base64 and framing under the 4 MiB RTC cap.
            if(bytes.Length>2_900_000)return Results.StatusCode(413);
            return Results.Json(new {data=bytes.ToArray()});
        }finally{loading.Release();}
    }
}
