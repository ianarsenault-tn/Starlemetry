using System.Text.Json;

// The launcher uses a new loopback port each time, so browser storage alone
// cannot restore a layout. Each small write changes just one ship or the
// shared baseline, even when two tabs have opened different editors.
sealed class InstrumentPins(bool simulator) {
    internal sealed record Layouts(string[] Shared,Dictionary<string,string[]> Ships,int Version=2);
    private static readonly JsonSerializerOptions json=new(JsonSerializerDefaults.Web);
    internal readonly object Gate=new();
    private readonly string path=Path.Combine(simulator
        ? Path.Combine(Path.GetTempPath(),"Starlemetry-simulator")
        : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData,
            Environment.SpecialFolderOption.DoNotVerify),"Starlemetry"),"instruments.json");
    private static bool IsLayout(string[]? list)=>list is {Length:<=6} &&
        list.All(x=>x is {Length:>0 and <=32} && x.All(char.IsAsciiLetterOrDigit)) &&
        list.Distinct().Count()==list.Length;
    private static bool IsShip(string? id)=>id is {Length:>0 and <=96} && char.IsAsciiLetterOrDigit(id[0]) &&
        id.All(c=>char.IsAsciiLetterOrDigit(c)||c is '_' or '-');
    private static bool FileError(Exception ex)=>ex is IOException or UnauthorizedAccessException or System.Security.SecurityException or JsonException;
    internal static bool Valid(Layouts? data) => data is {Version:2,Ships.Count:<=512} && IsLayout(data.Shared) &&
        data.Ships.All(pair=>IsShip(pair.Key)&&IsLayout(pair.Value));
    internal Layouts Load(){
        if(!File.Exists(path))return new([],new());
        var raw=File.ReadAllText(path);
        // Original installations store a bare list of shared pins.
        var data=raw.TrimStart().StartsWith('[')
            ? new Layouts(JsonSerializer.Deserialize<string[]>(raw)!,new())
            : JsonSerializer.Deserialize<Layouts>(raw,json);
        if(!Valid(data))throw new JsonException();
        return data!;
    }
    public IResult Read(){
        lock(Gate){
            try{return Results.Json(Load(),json);}
            catch(Exception ex) when(FileError(ex)){return Results.StatusCode(503);}
        }
    }
    public IResult Save(string[] list,string? ship){
        if(!IsLayout(list)||(ship!=null&&!IsShip(ship)))return Results.BadRequest();
        lock(Gate)return Write(ship,list);
    }
    public IResult Remove(string ship){
        if(!IsShip(ship))return Results.BadRequest();
        lock(Gate)return Write(ship,null);
    }
    private IResult Write(string? ship,string[]? list){
        var temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        try {
            var data=Load();
            if(ship==null)data=data with {Shared=list!};
            else if(list==null)data.Ships.Remove(ship);
            else data.Ships[ship]=list;
            if(data.Ships.Count>512)return Results.BadRequest();
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllText(temp,data.Ships.Count==0?JsonSerializer.Serialize(data.Shared):JsonSerializer.Serialize(data,json));
            File.Move(temp,path,true);
            return Results.NoContent();
        } catch(Exception ex) when(FileError(ex)){
            try{File.Delete(temp);}catch(Exception e) when(FileError(e)){}
            return Results.StatusCode(507);
        }
    }
}
