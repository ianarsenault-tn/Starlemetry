using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;

// Update state stays on the dashboard. The paired API has no update operations.
sealed partial class DisplayStore {
    internal string UpdateFolder=>Path.Combine(directory,"Updates");
    internal bool AutoUpdates(){
        lock(gate){
            var path=Path.Combine(directory,"updates.json");
            if(!File.Exists(path))return true;
            try{return JsonSerializer.Deserialize<bool>(File.ReadAllBytes(path));}
            catch(Exception e)when(e is JsonException or IOException or UnauthorizedAccessException){return false;}
        }
    }
    internal IResult AutoUpdates(bool enabled)=>Local(()=>{
        WriteLocal("updates.json",enabled);return Results.NoContent();
    });
}

sealed class Updates(bool simulator,DisplayStore display,Receiver live,IHostApplicationLifetime lifetime) : IDisposable {
    readonly HttpClient http=ReleaseFeed.Client();
    readonly object gate=new();
    UpdateRelease? offer;
    ReleaseAsset? asset;
    string? file;
    long received;
    string state="idle",error="";
    bool Busy=>state is "checking" or "models" or "downloading" or "verifying" or "starting";
    readonly CancellationTokenSource closing=CancellationTokenSource.CreateLinkedTokenSource(lifetime.ApplicationStopping);
    CancellationTokenSource? transfer;
    public void Start(){
        if(simulator)return;
        // Discard old setup downloads in our own cache only. Do not touch user ZIPs.
        _=Task.Run(()=>{
            try{
                string folder=display.UpdateFolder;
                if(!Directory.Exists(folder)||(File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0)return;
                foreach(var path in Directory.EnumerateFiles(folder,"setup-*")){
                    var name=Path.GetFileName(path);
                    if(System.Text.RegularExpressions.Regex.IsMatch(name,@"\Asetup-[0-9a-f]{32}\.exe(\.partial)?\z")&&
                       DateTime.UtcNow-File.GetLastWriteTimeUtc(path)>TimeSpan.FromDays(1))File.Delete(path);
                }
            }catch(Exception e)when(e is IOException or UnauthorizedAccessException){}
        });
        if(display.AutoUpdates())Check();
    }
    public IResult Status(){
        lock(gate)return Results.Json(new {state,error,installed=Program.AppVersion,enabled=display.AutoUpdates(),
            available=offer?.Tag[1..],kind=asset==null?null:asset==offer?.Patch?"patch":"setup",full=offer?.Setup!=null,
            size=asset?.Size,received,simulator});
    }
    public IResult Check(){
        lock(gate){
            if(simulator||Busy||state=="ready")return Results.Conflict();
            offer=null;asset=null;error="";received=0;state="checking";
            _=Task.Run(async()=>{
                try{
                    var next=await new ReleaseFeed(http).Latest(Program.AppVersion,closing.Token);
                    lock(gate){
                        offer=next;asset=next?.Patch??next?.Setup;
                        state=next==null?"current":asset==null?"manual":"available";
                    }
                }catch(Exception){
                    lock(gate){state="offline";error="Could not check GitHub. You can keep using this version and try again later.";}
                }
            });
            return Results.Accepted();
        }
    }
    public IResult Download(string choice){
        lock(gate){
            if(simulator||state is not ("available" or "failed" or "ready")||offer==null)return Results.Conflict();
            var pick=choice switch {"patch"=>offer.Patch,"setup"=>offer.Setup,_=>null};
            if(pick==null)return Results.BadRequest();
            var release=offer;
            asset=pick;state=pick==release.Patch?"models":"downloading";error="";received=0;
            var cts=transfer=CancellationTokenSource.CreateLinkedTokenSource(closing.Token);
            _=Task.Run(async()=>{
                try{
                    if(pick==release.Patch&&!await ReleaseFeed.HasModels(Path.Combine(AppContext.BaseDirectory,"Resources"),cts.Token)){
                        lock(gate){
                            offer=release with {Patch=null};
                            asset=offer.Setup;state=asset==null?"manual":"available";
                            error="Some 3D models are missing or changed. Use the full installer to restore them.";
                        }
                        return;
                    }
                    cts.Token.ThrowIfCancellationRequested();
                    lock(gate)state="downloading";
                    Directory.CreateDirectory(display.UpdateFolder);
                    if((File.GetAttributes(display.UpdateFolder)&FileAttributes.ReparsePoint)!=0)throw new IOException();
                    var path=Path.Combine(display.UpdateFolder,"setup-"+Guid.NewGuid().ToString("N")+".exe");
                    await new ReleaseFeed(http).Download(release,pick,path,n=>{lock(gate)received=n;},cts.Token);
                    lock(gate){
                        if(cts.IsCancellationRequested){
                            File.Delete(path);
                            cts.Token.ThrowIfCancellationRequested();
                        }
                        file=path;state="ready";
                    }
                }catch(Exception e){
                    lock(gate){
                        state=cts.IsCancellationRequested?"available":"failed";
                        error=cts.IsCancellationRequested?"":e is InvalidDataException?
                            "The download did not match the release. Nothing was installed.":
                            "Download failed. Check your connection and free disk space, then try again.";
                    }
                }finally{
                    lock(gate){
                        if(transfer==cts)transfer=null;
                        cts.Dispose();
                    }
                }
            });
            return Results.Accepted();
        }
    }
    public IResult Cancel(){
        lock(gate){
            if(state is not ("models" or "downloading"))return Results.Conflict();
            transfer?.Cancel();return Results.NoContent();
        }
    }
    public async Task<IResult> Install(HttpContext ctx){
        string target,expected;
        lock(gate){
            if(simulator||state!="ready"||file==null||asset==null)return Results.Conflict();
            state="verifying";target=file;expected=asset.Sha256;
        }
        try{
            await using var handle=new FileStream(target,FileMode.Open,FileAccess.Read,FileShare.Read,131072,true);
            if(Convert.ToHexStringLower(await SHA256.HashDataAsync(handle,ctx.RequestAborted))!=expected){
                lock(gate){state="failed";error="The saved update changed. Please download it again.";}
                return Results.BadRequest();
            }
            if(!live.ReserveMaintenance()){
                lock(gate){state="ready";error="Finish any recording and disconnect from the game before restarting.";}
                return Results.Conflict();
            }
            try{
                var start=new ProcessStartInfo(target){UseShellExecute=true,WorkingDirectory=display.UpdateFolder};
                start.ArgumentList.Add("--update");
                start.ArgumentList.Add(Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory));
                start.ArgumentList.Add(Environment.ProcessId.ToString());
                using var installer=Process.Start(start)??throw new IOException();
            }catch{live.ReleaseMaintenance();throw;}
            lock(gate){state="starting";error="";}
            ctx.Response.OnCompleted(()=>{lifetime.StopApplication();return Task.CompletedTask;});
            return Results.NoContent();
        }catch(Exception){
            lock(gate){
                state=File.Exists(target)?"ready":"failed";
                error="The installer did not start. Your current version is still running.";
            }
            return Results.StatusCode(503);
        }
    }
    public void Dispose(){closing.Cancel();http.Dispose();closing.Dispose();}
}

sealed partial class Receiver {
    bool updating;
    public bool ReserveMaintenance(){
        lock(sync){
            if(updating||active!=null||recorder.Active||recorder.SaveFailed||json==ExitNotice)return false;
            updating=true;return true;
        }
    }
    public void ReleaseMaintenance(){lock(sync)updating=false;}
}
