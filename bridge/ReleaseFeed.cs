using System.Net;
using System.Net.Http.Headers;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

sealed record ReleaseAsset(string Name,long Size,string Sha256);
sealed record UpdateRelease(string Tag,ReleaseAsset? Setup,ReleaseAsset? Patch);

sealed class ReleaseFeed(HttpClient http) {
    const string Repo="ianarsenault-tn/Starlemetry";
    const string Setup="Starlemetry-Setup-x64.exe";
    const long MaxBytes=2_000_000_000;
    internal static readonly string ModelId=Fingerprint();
    private static string Fingerprint(){
        using var reader=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("models.sha256")!);
        var text=reader.ReadToEnd().Replace("\r\n","\n");
        return Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    }
    // This is paid only for a requested patch, never during startup.
    internal static async Task<bool> HasModels(string home,CancellationToken ct){
        try{
            using var reader=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("models.sha256")!);
            int count=0;
            while(await reader.ReadLineAsync(ct) is {} line){
                ct.ThrowIfCancellationRequested();
                if(line.Length==0)continue;
                if(line.Length<=73||!line.AsSpan(64).StartsWith("  Models/"))return false;
                var path=Path.Combine(home,line[66..]);
                await using var input=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,131072,true);
                if(Convert.ToHexStringLower(await SHA256.HashDataAsync(input,ct))!=line[..64])return false;
                count++;
            }
            return count>0;
        }catch(Exception ex)when(ex is IOException or UnauthorizedAccessException){return false;}
    }
    internal static HttpClient Client()=>new(new HttpClientHandler{
        AllowAutoRedirect=false,UseCookies=false,UseDefaultCredentials=false
    }){Timeout=Timeout.InfiniteTimeSpan};
    static HttpRequestMessage Request(Uri uri,string accept) {
        var request=new HttpRequestMessage(HttpMethod.Get,uri);
        request.Headers.UserAgent.ParseAdd("Starlemetry-Update");
        request.Headers.Accept.Add(new MediaTypeWithQualityHeaderValue(accept));
        return request;
    }
    private static Version Number(string value){
        if(!Regex.IsMatch(value,@"\A(0|[1-9][0-9]{0,5})(\.(0|[1-9][0-9]{0,5})){1,3}\z")||
            !Version.TryParse(value,out var v))throw new InvalidDataException();
        return new Version(v.Major,v.Minor,Math.Max(0,v.Build),Math.Max(0,v.Revision));
    }
    internal static UpdateRelease? Parse(JsonElement release,string installed) {
        if(release.GetProperty("draft").GetBoolean()||release.GetProperty("prerelease").GetBoolean())
            throw new InvalidDataException();
        string tag=release.GetProperty("tag_name").GetString()??"";
        if(!tag.StartsWith('v'))throw new InvalidDataException();
        if(Number(tag[1..])<=Number(installed))return null;
        ReleaseAsset? Find(string name){
            var matches=release.GetProperty("assets").EnumerateArray()
                .Where(entry=>entry.GetProperty("name").GetString()==name).Take(2).ToArray();
            if(matches.Length!=1)return null;
            var asset=matches[0];
            if(!asset.TryGetProperty("state",out var state)||state.GetString()!="uploaded"||
                !asset.TryGetProperty("digest",out var digest)||digest.GetString() is not {} hash||
                !Regex.IsMatch(hash,@"\Asha256:[a-f0-9]{64}\z")||
                !asset.GetProperty("size").TryGetInt64(out var size)||size<=0||size>MaxBytes)return null;
            return new(name,size,hash[7..]);
        }
        // Never follow a URL or display markup supplied in the release description.
        return new(tag,Find(Setup),Find("Starlemetry-Patch-x64-"+ModelId+".exe"));
    }
    internal async Task<UpdateRelease?> Latest(string installed,CancellationToken ct) {
        using var limit=CancellationTokenSource.CreateLinkedTokenSource(ct);
        limit.CancelAfter(TimeSpan.FromSeconds(8));
        using var req=Request(new Uri("https://api.github.com/repos/"+Repo+"/releases/latest"),"application/vnd.github+json");
        using var res=await http.SendAsync(req,HttpCompletionOption.ResponseHeadersRead,limit.Token);
        if(res.StatusCode!=HttpStatusCode.OK)throw new HttpRequestException();
        await res.Content.LoadIntoBufferAsync(512*1024,limit.Token);
        using var doc=JsonDocument.Parse(await res.Content.ReadAsByteArrayAsync(limit.Token));
        return Parse(doc.RootElement,installed);
    }
    internal static bool Allowed(Uri url)=>url.Scheme=="https"&&url.IsDefaultPort&&url.UserInfo.Length==0&&
        url.Host is "github.com" or "release-assets.githubusercontent.com" or "objects.githubusercontent.com";
    private async Task<HttpResponseMessage> Fetch(Uri url,CancellationToken ct) {
        for(int i=0;i<5&&Allowed(url);i++){
            using var req=Request(url,"application/octet-stream");
            var response=await http.SendAsync(req,HttpCompletionOption.ResponseHeadersRead,ct);
            if(response.StatusCode==HttpStatusCode.OK)return response;
            using(response){
                if((int)response.StatusCode is not (301 or 302 or 303 or 307 or 308) ||
                    response.Headers.Location is not {} next)break;
                url=new Uri(url,next);
            }
        }
        throw new HttpRequestException();
    }
    internal async Task Download(UpdateRelease release,ReleaseAsset asset,string target,Action<long> report,CancellationToken ct) {
        using var limit=CancellationTokenSource.CreateLinkedTokenSource(ct);
        limit.CancelAfter(TimeSpan.FromMinutes(30));
        var uri=new Uri("https://github.com/"+Repo+"/releases/download/"+release.Tag+"/"+asset.Name);
        using var reply=await Fetch(uri,limit.Token);
        if(reply.Content.Headers.ContentLength is {} length&&length!=asset.Size)throw new InvalidDataException();
        var temp=target+".partial";
        try{
            await using(var input=await reply.Content.ReadAsStreamAsync(limit.Token))
            await using(var output=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None,131072,true)){
                using var digest=IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
                long total=0;
                var buffer=new byte[131072];
                int n;
                while((n=await input.ReadAsync(buffer,limit.Token))>0){
                    total+=n;
                    if(total>asset.Size)throw new InvalidDataException();
                    digest.AppendData(buffer,0,n);
                    await output.WriteAsync(buffer.AsMemory(0,n),limit.Token);
                    report(total);
                }
                if(total!=asset.Size||Convert.ToHexStringLower(digest.GetHashAndReset())!=asset.Sha256)
                    throw new InvalidDataException();
            }
            // Keep Windows' normal downloaded-file checks on launch.
            if(OperatingSystem.IsWindows())File.WriteAllText(temp+":Zone.Identifier","[ZoneTransfer]\r\nZoneId=3\r\n");
            File.Move(temp,target);
        }finally{File.Delete(temp);}
    }
}
