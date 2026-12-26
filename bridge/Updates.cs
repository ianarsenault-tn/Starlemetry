using System.Diagnostics;
using System.ComponentModel;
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
    Task<Process>? pendingShell;
    bool recovery;
    bool CanReveal=>asset!=offer?.Patch ||
        string.Equals(Path.GetDirectoryName(Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory)),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","Starlemetry"),
            StringComparison.OrdinalIgnoreCase);
    bool Pending=>pendingShell is {IsCompleted:false};
    string state="idle",error="";
    bool Busy=>state is "checking" or "models" or "downloading" or "verifying" or "launching" or "starting";
    internal TimeSpan LaunchTimeout {get;init;}=TimeSpan.FromSeconds(60);
    readonly CancellationTokenSource closing=CancellationTokenSource.CreateLinkedTokenSource(lifetime.ApplicationStopping);
    CancellationTokenSource? transfer;
    public void Start(){
        if(simulator)return;
        // Discard old setup downloads in our own cache only. Do not touch user ZIPs.
        _=Task.Run(()=>{
            try{
                string folder=display.UpdateFolder;
                if(!Directory.Exists(folder)||(File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0)return;
                foreach(var path in Directory.EnumerateFiles(folder)){
                    var name=Path.GetFileName(path);
                    if(System.Text.RegularExpressions.Regex.IsMatch(name,@"\A(?:setup|Starlemetry-[0-9]{1,6}(?:\.[0-9]{1,6}){1,3}-(?:Patch|Setup))-[0-9a-f]{32}\.exe(\.partial)?\z")&&
                       DateTime.UtcNow-File.GetLastWriteTimeUtc(path)>TimeSpan.FromDays(1))File.Delete(path);
                }
            }catch(Exception e)when(e is IOException or UnauthorizedAccessException){}
        });
        if(display.AutoUpdates())Check();
    }
    public IResult Status(){
        lock(gate)return Results.Json(new {state,error,installed=Program.AppVersion,enabled=display.AutoUpdates(),
            available=offer?.Tag[1..],kind=asset==null?null:asset==offer?.Patch?"patch":"setup",full=offer?.Setup!=null,
            size=asset?.Size,received,simulator,
            package=state is "ready" or "launching"?Path.GetFileName(file):null,
            canReveal=state=="ready"&&recovery&&CanReveal,waitingForShell=Pending});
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
            recovery=false;file=null;asset=pick;state=pick==release.Patch?"models":"downloading";error="";received=0;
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
                    var kind=pick==release.Patch?"Patch":"Setup";
                    var path=Path.Combine(display.UpdateFolder,$"Starlemetry-{release.Tag[1..]}-{kind}-{Guid.NewGuid():N}.exe");
                    await new ReleaseFeed(http).Download(release,pick,path,n=>{lock(gate)received=n;},cts.Token);
                    lock(gate){
                        if(cts.IsCancellationRequested){
                            File.Delete(path);
                            cts.Token.ThrowIfCancellationRequested();
                        }
                        file=path;state="ready";
                        if(Pending){recovery=true;error="Dismiss the previous Windows prompt before starting setup.";}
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
            if(state is not ("models" or "downloading" or "verifying" or "launching"))return Results.Conflict();
            transfer?.Cancel();return Results.NoContent();
        }
    }
    FileStream OpenDownload(string target){
        if(Path.GetDirectoryName(target)!=display.UpdateFolder ||
            ((File.GetAttributes(display.UpdateFolder)|File.GetAttributes(target))&FileAttributes.ReparsePoint)!=0)
            throw new InvalidDataException();
        return new FileStream(target,FileMode.Open,FileAccess.Read,FileShare.Read,131072,true);
    }

    // A scanner can briefly hold a new download exclusively. Retry only the
    // read, never a Windows launch or a user decision.
    async Task<FileStream> OpenWhenAvailable(string path,CancellationToken token){
        for(int retry=0;;retry++){
            token.ThrowIfCancellationRequested();
            try{return OpenDownload(path);}
            catch(IOException e) when((e.HResult&0xffff) is 32 or 33 && retry<8){
                await Task.Delay(250,token);
            }
        }
    }

    // Explorer selects the checked local file. No paths, arguments or executable
    // names are accepted from the browser. This never grants install permission.
    public Task<IResult> Reveal(HttpContext ctx)=>Prepare(ctx,true);
    public Task<IResult> Install(HttpContext ctx)=>Prepare(ctx,false);
    async Task<IResult> Prepare(HttpContext ctx,bool reveal){
        string target,expected;
        CancellationTokenSource request;
        lock(gate){
            if(simulator||state!="ready"||file==null||asset==null||
                (reveal ? !recovery||!CanReveal : Pending))return Results.Conflict();
            request=transfer=CancellationTokenSource.CreateLinkedTokenSource(closing.Token,ctx.RequestAborted);
            state="verifying";error="";target=file;expected=asset.Sha256;
        }
        bool reserved=false,started=false;
        FileStream? handle=null;
        Task<Process>? launch=null;
        var token=request.Token;
        try{
            handle=await OpenWhenAvailable(target,token);
            if(Convert.ToHexStringLower(await SHA256.HashDataAsync(handle,token))!=expected)
                throw new InvalidDataException();
            token.ThrowIfCancellationRequested();
            if(reveal){
                WindowsSetup.Reveal(target);
                lock(gate){
                    state="ready";
                    error="Exit Starlemetry, then open the selected file in File Explorer. Check the version before installing.";
                }
                return Results.NoContent();
            }
            if(!live.ReserveMaintenance()){
                lock(gate){state="ready";error="Finish any recording and disconnect from the game before restarting.";}
                return Results.Conflict();
            }
            reserved=true;
            var id=Guid.NewGuid().ToString("N");
            var name=@"Local\Starlemetry.Update."+id;
            using var arrived=new EventWaitHandle(false,EventResetMode.ManualReset,name+".ready");
            using var permit=new EventWaitHandle(false,EventResetMode.ManualReset,name+".go");
            using var deadline=CancellationTokenSource.CreateLinkedTokenSource(token);
            deadline.CancelAfter(LaunchTimeout);
            lock(gate){
                deadline.Token.ThrowIfCancellationRequested();
                state="launching";
                launch=pendingShell=WindowsSetup.Start(target,id,deadline.Token);
            }

            // Require both the Windows result and the actual setup window. An
            // early installer exit, cancellation or timeout keeps the app alive.
            try{
                var child=await launch.WaitAsync(deadline.Token);
                while(!arrived.WaitOne(0)){
                    if(child.HasExited)throw new IOException("Setup exited before confirmation.");
                    await Task.Delay(75,deadline.Token);
                }
                lock(gate){
                    deadline.Token.ThrowIfCancellationRequested();
                    if(child.HasExited)throw new IOException("Setup closed.");
                    permit.Set();
                    started=true;state="starting";
                }
            }catch(OperationCanceledException) when(deadline.IsCancellationRequested&&!token.IsCancellationRequested){
                return Recover(launch.IsCompletedSuccessfully
                    ?"Setup opened but did not confirm startup within a minute. Your current version is still running."
                    :"Windows did not start setup within a minute. Dismiss any old prompt before continuing.",504);
            }
            ctx.Response.OnCompleted(()=>{lifetime.StopApplication();return Task.CompletedTask;});
            return Results.NoContent();
        }catch(OperationCanceledException) when(token.IsCancellationRequested){
            return Recover("Update canceled. Starlemetry is still running.",409);
        }catch(Exception e) when(e is InvalidDataException or FileNotFoundException or DirectoryNotFoundException){
            lock(gate){state="failed";recovery=false;error="The saved update is missing or changed. Please download it again.";}
            return Results.BadRequest();
        }catch(IOException e) when((e.HResult&0xffff) is 32 or 33){
            return Recover("Another program is using the download. Wait a moment and try again.",409);
        }catch(Win32Exception e) when(e.NativeErrorCode==1223){
            return Recover("Windows canceled setup. Nothing was installed. Retry when ready.",409);
        }catch(Exception){
            return Recover(reveal?"Could not open File Explorer. Use Open release for Windows setup.":
                launch?.IsCompletedSuccessfully==true?"Setup closed before confirming startup. Starlemetry is still running.":
                "Windows could not start setup. Your current version is still running.",503);
        }finally{
            // Keep the verified bytes locked while Windows still owns the call,
            // even after a timeout. The expired ticket cannot authorize setup.
            if(launch==null)handle?.Dispose();
            else _=launch.ContinueWith(t=>{
                if(t.IsCompletedSuccessfully)t.Result.Dispose();
                else _=t.Exception;
                handle!.Dispose();
            },CancellationToken.None,TaskContinuationOptions.ExecuteSynchronously,TaskScheduler.Default);
            if(reserved&&!started)live.ReleaseMaintenance();
            lock(gate){
                if(transfer==request)transfer=null;
                request.Dispose();
            }
        }

        IResult Recover(string message,int status){
            lock(gate){
                recovery=File.Exists(target);
                state=recovery?"ready":"failed";
                error=message;
            }
            return Results.StatusCode(status);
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
