using System.Text.Json;
using Microsoft.AspNetCore.Http.Features;

// A local display preference. Never passed to the receiver or the recorder.
sealed partial class DisplayStore(bool simulator)
{
    public record Settings(string Quality, bool FinalApproach, bool ShowPortrait, byte[]? Portrait,
        bool NightMode = false, int DayBrightness = 100, int NightBrightness = 65);
    static readonly Settings Defaults = new("balanced", true, false, null);
    readonly string directory = simulator
        ? Path.Combine(Path.GetTempPath(), "Starlemetry-simulator")
        : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData,
            Environment.SpecialFolderOption.DoNotVerify), "Starlemetry");
    string FilePath => Path.Combine(directory, "display.json");
    readonly object gate = new();

    // Store only action names. The ability to send a command is never saved.
    public IResult ActionPins() => ActionPins(null);
    public IResult ActionPins(string[]? pins)
    {
        var file=Path.Combine(directory,"action-pins.json");
        try {
            lock(gate) {
                if(pins==null) {
                    if(!File.Exists(file) || new FileInfo(file).Length>1024) return Results.Json(Array.Empty<string>());
                    return Results.Json(JsonSerializer.Deserialize<string[]>(File.ReadAllBytes(file)) ?? []);
                }
                if(pins.Length>9 || pins.Distinct().Count()!=pins.Length ||
                   pins.Any(s=>string.IsNullOrWhiteSpace(s) || s.Length>160 || s.Any(char.IsControl)))
                    return Results.BadRequest();
                var bytes=JsonSerializer.SerializeToUtf8Bytes(pins);
                if(bytes.Length>1024) return Results.BadRequest();
                Directory.CreateDirectory(directory);
                var temp=Path.Combine(directory,Path.GetRandomFileName());
                try {
                    File.WriteAllBytes(temp,bytes);
                    File.Move(temp,file,true);
                } finally { File.Delete(temp); }
                return Results.NoContent();
            }
        } catch(JsonException) { return Results.Json(Array.Empty<string>()); }
        catch(Exception ex) when(ex is IOException or UnauthorizedAccessException) { return Results.StatusCode(503); }
    }

    static bool Valid(Settings value) =>
        value.Quality is "eco" or "balanced" or "high" &&
        value.DayBrightness is >= 40 and <= 100 && value.NightBrightness is >= 40 and <= 100 &&
        (value.Portrait is null || value.Portrait is { Length: <= 192 * 1024 } and [255, 216, 255, .., 255, 217]);

    Settings Load()
    {
        if (!File.Exists(FilePath)) return Defaults;
        try {
            if (new FileInfo(FilePath).Length <= 270 * 1024 &&
                JsonSerializer.Deserialize<Settings>(File.ReadAllBytes(FilePath)) is {} prefs && Valid(prefs))
                return prefs;
        } catch (JsonException) { }
        return Defaults;
    }

    public IResult Read()
    {
        try { lock (gate) return Results.Json(Load()); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) {
            return Results.StatusCode(503);
        }
    }

    public async Task<IResult> Save(HttpContext ctx)
    {
        if (!ctx.Request.HasJsonContentType()) return Results.BadRequest();
        var action = ctx.Request.Query["picture"].ToString();
        if (action is not ("" or "replace" or "remove")) return Results.BadRequest();
        // Keep the 1 KiB body limit everywhere except explicit portrait updates.
        if (action == "replace" && ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is { IsReadOnly: false } limit)
            limit.MaxRequestBodySize = 270 * 1024;
        try {
            var change = await ctx.Request.ReadFromJsonAsync<Settings>(ctx.RequestAborted);
            if (change == null || !Valid(change) || (action == "replace") != (change.Portrait != null))
                return Results.BadRequest();
            lock (gate) {
                var picture = action == "" ? Load().Portrait : change.Portrait;
                var next = change with { Portrait = picture, ShowPortrait = picture != null && change.ShowPortrait };
                Directory.CreateDirectory(directory);
                var temp = Path.Combine(directory, Path.GetRandomFileName());
                try {
                    File.WriteAllBytes(temp, JsonSerializer.SerializeToUtf8Bytes(next));
                    File.Move(temp, FilePath, true);
                } finally { File.Delete(temp); }
                return Results.Json(next);
            }
        } catch (JsonException) { return Results.BadRequest(); }
        catch (BadHttpRequestException ex) { return Results.StatusCode(ex.StatusCode); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) {
            return Results.StatusCode(503);
        }
    }
}
