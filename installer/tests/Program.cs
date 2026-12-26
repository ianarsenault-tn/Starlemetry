using System.Net;
using System.Security.Cryptography;
using System.Text.Json;

void Check(bool ok){if(!ok)throw new Exception("Update check failed.");}
if(args.Contains("--check-public")){
    using var client=ReleaseFeed.Client();
    var latest=await new ReleaseFeed(client).Latest("0.0",CancellationToken.None);
    Console.WriteLine("GitHub latest stable "+latest?.Tag+" setup="+(latest?.Setup!=null)+" patch="+(latest?.Patch!=null));
    Check(latest!=null);
    return;
}
const string setup="Starlemetry-Setup-x64.exe";
var patch="Starlemetry-Patch-x64-"+ReleaseFeed.ModelId+".exe";
byte[] body="local fixture"u8.ToArray();
var hex=Convert.ToHexStringLower(SHA256.HashData(body));
object Asset(string name,string? digest=null,long? size=null)=>new {
    name,state="uploaded",digest=digest??"sha256:"+hex,size=size??body.Length,
    browser_download_url="https://example.org/ignored"
};
JsonElement Entry(string tag="v0.15",object[]? files=null,bool draft=false,bool prerelease=false)=>
    JsonSerializer.SerializeToElement(new {tag_name=tag,draft,prerelease,assets=files??[Asset(setup),Asset(patch)]});
Check(ReleaseFeed.Parse(Entry(),"0.15.0")==null);
Check(ReleaseFeed.Parse(Entry("v0.9"),"0.13.1")==null);
Check(ReleaseFeed.Parse(Entry("v0.10"),"0.9")?.Tag=="v0.10");
Check(ReleaseFeed.Parse(Entry("v1.0"),"0.999")?.Tag=="v1.0");
foreach(var data in new[]{Entry("v0.1/invalid"),Entry("v0.16-preview"),Entry(draft:true),Entry(prerelease:true)}){
    try{ReleaseFeed.Parse(data,"0.14");throw new Exception("Bad release accepted");}
    catch(InvalidDataException){}
}
Check(ReleaseFeed.Parse(Entry(files:[Asset(setup),Asset(patch+"x")]),"0.14") is {Setup:not null,Patch:null});
foreach(var f in new[]{Asset(setup,"invalid"),Asset(setup,size:long.MaxValue),Asset(setup,size:0),Asset("test.exe")})
    Check(ReleaseFeed.Parse(Entry(files:[f]),"0.14") is {Setup:null,Patch:null});
foreach(var target in new[]{"https://github.com.example.org","http://github.com","https://github.com:8080","https://attacker@github.com"})
    Check(!ReleaseFeed.Allowed(new Uri(target)));
var endpoint=new Stub();
using var http=new HttpClient(endpoint);
var feed=new ReleaseFeed(http);
var ct=CancellationToken.None;
endpoint.Handler=uri=>{
    Check(uri=="https://api.github.com/repos/ianarsenault-tn/Starlemetry/releases/latest");
    return new(HttpStatusCode.OK){Content=new StringContent(Entry().GetRawText())};
};
var release=await feed.Latest("0.14",ct)??throw new Exception("missing release");
Check(release.Patch?.Name==patch&&release.Setup?.Name==setup);
var temp=Directory.CreateTempSubdirectory("Starlemetry-feed-");
var targetFile=Path.Combine(temp.FullName,"fixture.bin");
var asset=release.Patch!;
try{
    var redirect="https://release-assets.githubusercontent.com/file";
    endpoint.Handler=uri=>{
        if(uri=="https://github.com/ianarsenault-tn/Starlemetry/releases/download/v0.15/"+patch)
            return new(HttpStatusCode.Redirect){Headers={Location=new Uri(redirect)}};
        Check(uri=="https://release-assets.githubusercontent.com/file");
        return new(HttpStatusCode.OK){Content=new ByteArrayContent(body)};
    };
    long bytes=0;
    await feed.Download(release,asset,targetFile,n=>bytes=n,ct);
    Check(bytes==body.Length&&File.ReadAllBytes(targetFile).SequenceEqual(body));
    if(OperatingSystem.IsWindows())Check(File.ReadAllText(targetFile+":Zone.Identifier").Contains("ZoneId=3"));
    File.Delete(targetFile);
    foreach(var bad in new[]{asset with{Sha256=new string('0',64)},asset with{Size=body.Length+1}}){
        try{await feed.Download(release,bad,targetFile,_=>{},ct);throw new Exception("bad asset accepted");}
        catch(InvalidDataException){}
        Check(!File.Exists(targetFile)&&!File.Exists(targetFile+".partial"));
    }
    redirect="https://example.org/file";
    try{await feed.Download(release,asset,targetFile,_=>{},ct);throw new Exception("bad redirect");}
    catch(HttpRequestException){}
    Check(!await ReleaseFeed.HasModels(temp.FullName,ct));
    if(args.Length>0)Check(await ReleaseFeed.HasModels(args[0],ct));
    Console.WriteLine("PASS stable release ordering, patch selection, fallback, redirect restrictions, streamed digests and Windows file zone");
}finally{
    File.Delete(targetFile);
    File.Delete(targetFile+".partial");
    temp.Delete();
}
sealed class Stub:HttpMessageHandler{
    public Func<string,HttpResponseMessage> Handler=uri=>throw new Exception();
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request,CancellationToken ct){
        CheckHeaders(request);
        return Task.FromResult(Handler(request.RequestUri!.AbsoluteUri));
    }
    static void CheckHeaders(HttpRequestMessage request){
        if(request.Headers.Authorization!=null||request.Headers.Contains("Cookie")||request.Content!=null||
           request.Headers.UserAgent.ToString()!="Starlemetry-Update")throw new Exception("Unexpected request data.");
    }
}
