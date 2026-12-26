using System.Net;
using System.Text.RegularExpressions;
using System.Text.Json;

sealed partial class DisplayStore
{
    public record PilotRequest(string Handle);
    record Pilot(string Handle,string Display,string Record,string Title,string Enlisted,string Organization);
    private string PilotFile => Path.Combine(directory,"pilot.json");
    private static readonly HttpClient dossier = new(new SocketsHttpHandler {
        AllowAutoRedirect=false, UseCookies=false, AutomaticDecompression=DecompressionMethods.All
    }) { Timeout=TimeSpan.FromSeconds(10), MaxResponseContentBufferSize=512*1024 };
    private long nextLookup;
    private int pilotRevision;
    private static bool IsHandle(string? text) => text!=null &&
        Regex.IsMatch(text,@"\A[A-Za-z0-9][A-Za-z0-9_-]{1,58}[A-Za-z0-9]\z");

    public IResult ReadPilot() => Local(()=>File.Exists(PilotFile)
        ? Results.Json(JsonSerializer.Deserialize<Pilot>(File.ReadAllBytes(PilotFile),web))
        : Results.NoContent());
    public IResult RemovePilot() => Local(()=>{
        pilotRevision++;
        File.Delete(PilotFile);
        return Results.NoContent();
    });

    // Read only the public English dossier's labelled fields. If its structure
    // changes, fail closed on identity and keep the last successful import.
    static Pilot? ParseDossier(string html, string requested) {
        int start=html.IndexOf("profile-content overview-content",StringComparison.Ordinal);
        if(start<0)return null;
        string block=html.Substring(start,Math.Min(16000,html.Length-start));
        var timeout=TimeSpan.FromMilliseconds(150);
        const RegexOptions opts=RegexOptions.Singleline | RegexOptions.IgnoreCase | RegexOptions.CultureInvariant;
        string Text(string value) {
            var plain=WebUtility.HtmlDecode(Regex.Replace(value,"<[^>]*>","",opts,timeout));
            plain=Regex.Replace(plain,@"\s+"," ",opts,timeout).Trim();
            return plain.Length>96 ? "" : plain;
        }
        string Field(string label) {
            var m=Regex.Match(block,@"<span class=""label"">\s*"+label+@"\s*</span>\s*<strong class=""value"">([^<]*)</strong>",opts,timeout);
            return Text(m.Groups[1].Value);
        }
        var handle=Field("Handle name");
        if(!handle.Equals(requested,StringComparison.OrdinalIgnoreCase))return null;
        var identity=block.Split("main-org right-col",2)[0];
        var info=identity.Split(@"class=""info""",2).Last();
        var display=Text(Regex.Match(info,@"<strong class=""value"">([^<]+)</strong>",opts,timeout).Groups[1].Value);
        var title=Text(Regex.Match(info,@"<span class=""value"">([^<]+)</span>",opts,timeout).Groups[1].Value);
        var org=Text(Regex.Match(block,@"<a [^>]*href=""(?:/en)?/orgs/[A-Za-z0-9_-]+""[^>]*>([^<]+)</a>",opts,timeout).Groups[1].Value);
        return new(handle,display.Length>0?display:handle,Field("UEE Citizen Record"),title,Field("Enlisted"),org);
    }

    public async Task<IResult> LoadPilot(PilotRequest input,CancellationToken cancel) {
        if(!IsHandle(input.Handle))return Results.BadRequest();
        int revision;
        lock(gate) {
            var now=Environment.TickCount64;
            if(now<nextLookup)return Results.StatusCode(429);
            nextLookup=now+4000;
            revision=++pilotRevision;
        }
        try {
            using var request=new HttpRequestMessage(HttpMethod.Get,
                "https://robertsspaceindustries.com/en/citizens/"+input.Handle);
            request.Headers.UserAgent.ParseAdd($"Starlemetry/{Program.AppVersion}");
            using var reply=await dossier.SendAsync(request,cancel);
            if(reply.StatusCode==HttpStatusCode.NotFound)return Results.NotFound();
            if(!reply.IsSuccessStatusCode)return Results.StatusCode(502);
            var pilot=ParseDossier(await reply.Content.ReadAsStringAsync(cancel),input.Handle);
            if(pilot==null)return Results.UnprocessableEntity();
            return Local(()=>{
                if(revision!=pilotRevision || cancel.IsCancellationRequested)return Results.Conflict();
                WriteLocal("pilot.json",pilot);
                return Results.Json(pilot);
            });
        } catch(Exception e) when (e is HttpRequestException or OperationCanceledException or RegexMatchTimeoutException) {
            return Results.StatusCode(502);
        }
    }
}
