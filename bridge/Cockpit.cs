using Microsoft.AspNetCore.Http.Features;
using System.Text.Json;

sealed partial class DisplayStore
{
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
    public IResult ReadMfd() => Local(()=>Results.Json(Layouts(),web));

    public async Task<IResult> SaveMfd(HttpContext ctx) {
        if(!ctx.Request.HasJsonContentType()) return Results.BadRequest();
        if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
            limit.MaxRequestBodySize=16*1024;
        Layout? layout;
        try { layout=await ctx.Request.ReadFromJsonAsync<Layout>(ctx.RequestAborted); }
        catch(JsonException){ return Results.BadRequest(); }
        catch(BadHttpRequestException e){ return Results.StatusCode(e.StatusCode); }
        if(layout==null || !Valid(layout)) return Results.BadRequest();
        return Local(()=>{
            var data=Layouts();
            if(layout.Slots==null) data.Remove(layout.Ship);
            else data[layout.Ship]=layout.Slots;
            if(data.Count>513) return Results.BadRequest();
            WriteLocal("mfd.json",data);
            return Results.NoContent();
        });
    }
}
