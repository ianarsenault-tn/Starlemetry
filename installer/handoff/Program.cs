using System.Diagnostics;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using Fixture;
using Microsoft.AspNetCore.Http.Features;

class Program {
    internal static string AppVersion="";
    static void Check(bool valid,string message){
        if(!valid)throw new InvalidOperationException(message);
    }
    static void Status(IResult result,int expected){
        var status=((IStatusCodeHttpResult)result).StatusCode;
        Check(status==expected,$"Expected HTTP {expected}, got {status}");
    }
    static Feed.Package Package(string path){
        var name=Path.GetFileName(path);
        using var stream=File.OpenRead(path);
        var digest=Convert.ToHexStringLower(SHA256.HashData(stream));
        Check(File.ReadAllText(path+".sha256").Trim()==digest+"  "+name,"Check the digest for "+name);
        return new(path,name,stream.Length,digest);
    }
    static async Task CheckHandoff(Updates updates,DisplayStore display,Lifetime lifetime,string home,Feed.Package expected){
        var response=new Response();
        var ctx=new DefaultHttpContext();
        ctx.Features.Set<IHttpResponseFeature>(response);
        var before=Launch.Calls;
        Status(await updates.Install(ctx),204);
        var start=Launch.Captured!;
        Check(Launch.Sta&&start.UseShellExecute&&start.WorkingDirectory==display.UpdateFolder&&
              Path.GetDirectoryName(start.FileName)==display.UpdateFolder&&
              start.ErrorDialog&&start.WindowStyle==ProcessWindowStyle.Normal&&
              start.ArgumentList.Count==4&&Guid.TryParseExact(start.ArgumentList[3],"N",out _)&&
              start.ArgumentList.Take(3).SequenceEqual(new[]{"--update",home,Environment.ProcessId.ToString()}),"Wrong setup arguments");
        Check(await Launch.Confirmation!,"Installer was not authorized to proceed");
        using(var file=File.OpenRead(start.FileName)){
            Check(Convert.ToHexStringLower(SHA256.HashData(file))==expected.Hash,"Unexpected package selected");
        }
        Status(await updates.Install(ctx),409);
        Check(Launch.Calls==before+1&&lifetime.Stops==0,"Double launch or early stop");
        await response.Finish();
        Check(lifetime.Stops==1,"App should stop after the response");
    }
    static async Task Main(string[] args){
        if(args.Length!=2)throw new ArgumentException("Supply the previous trusted Windows ZIP and candidate release folder.");
        string instanceName="Starlemetry.Test."+Guid.NewGuid().ToString("N");
        using(var first=new DesktopLaunch(instanceName)){
            using var opened=new AutoResetEvent(false);
            first.Listen(()=>opened.Set());
            Check(first.Primary&&opened.WaitOne(3000),"Initial dashboard missing");
            using var next=new DesktopLaunch(instanceName);
            Check(!next.Primary&&opened.WaitOne(3000),"Second launch did not reopen the original session");
        }
        using(var again=new DesktopLaunch(instanceName))Check(again.Primary,"Signal leaked after exit");
        Console.WriteLine("PASS single dashboard, reopen on second launch and fresh session after exit");
        var origin=Package(Path.GetFullPath(args[0]));
        var candidate=new DirectoryInfo(args[1]);
        var setup=Package(Path.Combine(candidate.FullName,"Starlemetry-Setup-x64.exe"));
        var patch=Package(candidate.GetFiles("Starlemetry-Patch-x64-*.exe").Single().FullName);
        var work=Directory.CreateTempSubdirectory("Starlemetry-handoff-");
        try{
            ZipFile.ExtractToDirectory(origin.FileName,work.FullName);
            var home=Path.Combine(work.FullName,"Starlemetry");
            Installation.BaseDirectory=home+Path.DirectorySeparatorChar;
            AppVersion=FileVersionInfo.GetVersionInfo(Path.Combine(home,"Starlemetry.exe")).ProductVersion!.Split('+')[0];
            var feed=FeedClient.Source;
            feed.Version=candidate.Name;
            feed.Files=[setup,patch];
            var profile=work.CreateSubdirectory("pilot");
            var display=new DisplayStore(profile.FullName);
            var live=new Receiver();
            var lifetime=new Lifetime();
            var ctx=new DefaultHttpContext();
            using var updates=new Updates(false,display,live,lifetime);
            static JsonElement Info(Updates source)=>JsonSerializer.SerializeToElement(((IValueHttpResult)source.Status()).Value);
            static async Task<JsonElement> Wait(Updates source,string expected){
                var clock=Stopwatch.StartNew();
                while(true){
                    var info=Info(source);
                    var state=info.GetProperty("state").GetString();
                    if(state==expected)return info;
                    if(clock.Elapsed.TotalSeconds>90||state=="failed"||state=="offline")
                        throw new Exception($"Expected {expected}, got {info}");
                    await Task.Delay(30);
                }
            }
            Status(display.AutoUpdates(false),204);
            updates.Start();
            Check(feed.Checks==0&&Info(updates).GetProperty("state").GetString()=="idle","Startup opt-out ignored");
            Status(display.AutoUpdates(true),204);
            updates.Start();
            var offer=await Wait(updates,"available");
            Check(feed.Checks==1&&feed.Transfers==0&&offer.GetProperty("kind").GetString()=="patch"&&
                  offer.GetProperty("available").GetString()==candidate.Name,"Unexpected startup offer or automatic download");
            Status(await updates.Install(ctx),409);
            Console.WriteLine($"PASS {AppVersion} to {candidate.Name}, startup opt-out, offer and no unattended installation");
            feed.Pause=new(TaskCreationOptions.RunContinuationsAsynchronously);
            Status(updates.Download("setup"),202);
            await feed.Pause.Task.WaitAsync(TimeSpan.FromSeconds(15));
            Status(updates.Download("setup"),409);
            Status(updates.Cancel(),204);
            await Wait(updates,"available");
            feed.Pause=null;
            Check(!Directory.EnumerateFiles(display.UpdateFolder).Any(),"Canceled download left a file");
            Status(updates.Download("patch"),202);
            var ready=await Wait(updates,"ready");
            Check(ready.GetProperty("received").GetInt64()==patch.Bytes,"Wrong patch size");
            var file=Directory.EnumerateFiles(display.UpdateFolder,"*.exe").Single();
            if(OperatingSystem.IsWindows())Check(File.ReadAllText(file+":Zone.Identifier").Contains("ZoneId=3"),"Missing file zone");
            live.active=new object();
            Status(await updates.Install(ctx),409);
            live.active=null;
            live.recorder.Active=true;
            Status(await updates.Install(ctx),409);
            live.recorder.Active=false;
            live.recorder.SaveFailed=true;
            Status(await updates.Install(ctx),409);
            live.recorder.SaveFailed=false;
            Check(Launch.Calls==0&&lifetime.Stops==0,"Restart while flying or recording");
            using(var held=File.Open(file,FileMode.Open,FileAccess.ReadWrite,FileShare.None)){
                Status(await updates.Install(ctx),409);
                Check(Info(updates).GetProperty("error").GetString()!.Contains("using the download")&&Launch.Calls==0,
                    "An exclusive lock must stop before launching");
                var aborted=updates.Install(ctx);
                Status(updates.Cancel(),204);
                Status(await aborted,409);
            }
            Launch.Decline=true;
            Task<IResult> resuming;
            using(var held=File.Open(file,FileMode.Open,FileAccess.ReadWrite,FileShare.None)){
                resuming=updates.Install(ctx);
                await Task.Delay(100);
                Check(!resuming.IsCompleted,"Temporary lock failed immediately");
            }
            Status(await resuming,503);
            Console.WriteLine("PASS exclusive file lock, cancellation, bounded wait and verified retry");
            Check(Launch.Calls==1&&lifetime.Stops==0&&live.ReserveMaintenance(),"Declined setup left the app locked");
            live.ReleaseMaintenance();
            Launch.Decline=false;
            Status(await updates.Reveal(ctx),409); // A portable app has no managed model source.
            Launch.WindowsCanceled=true;
            Status(await updates.Install(ctx),409);
            Launch.WindowsCanceled=false;
            Check(Info(updates).GetProperty("error").GetString()!.Contains("Windows canceled"),"Windows refusal was hidden");
            Launch.EarlyExit=true;
            Status(await updates.Install(ctx).WaitAsync(TimeSpan.FromSeconds(4)),503);
            Launch.EarlyExit=false;
            Check(lifetime.Stops==0&&live.ReserveMaintenance(),"Early exit left app locked");
            live.ReleaseMaintenance();
            Check(Path.GetFileName(file).StartsWith("Starlemetry-"+candidate.Name+"-Patch-"),"Update file must identify the release");
            Console.WriteLine("PASS OS cancellation, early process exit, recognizable filename and no automatic retry");
            foreach(bool cancel in new[]{false,true}){
                var idle=new Receiver();
                using var stalled=new Updates(false,display,idle,lifetime){LaunchTimeout=TimeSpan.FromMilliseconds(cancel?5000:400)};
                stalled.Start();
                await Wait(stalled,"available");
                Status(stalled.Download("patch"),202);
                await Wait(stalled,"ready");
                if(!cancel){
                    Launch.NoWindow=true;
                    Status(await stalled.Install(ctx).WaitAsync(TimeSpan.FromSeconds(4)),504);
                    Launch.NoWindow=false;
                    Check(Info(stalled).GetProperty("error").GetString()!.Contains("did not confirm")&&
                          !Info(stalled).GetProperty("waitingForShell").GetBoolean()&&idle.ReserveMaintenance(),
                          "A running process alone must not stop the app");
                    idle.ReleaseMaintenance();
                    Console.WriteLine("PASS process started without setup readiness, timeout and retry");
                }
                using var block=Launch.Block=new ManualResetEventSlim(false);
                Launch.Confirmation=null;
                int count=Launch.Calls;
                var pending=stalled.Install(ctx);
                await Wait(stalled,"launching");
                Check(SpinWait.SpinUntil(()=>Launch.Calls>count,2000),"Missing shell launch");
                Status(await stalled.Install(ctx),409);
                Status(stalled.Download("setup"),409);
                Check(!idle.ReserveMaintenance(),"Lost maintenance reservation");
                if(cancel)Status(stalled.Cancel(),204);
                Status(await pending.WaitAsync(TimeSpan.FromSeconds(6)),cancel?409:504);
                Check(Info(stalled).GetProperty("state").GetString()=="ready"&&idle.ReserveMaintenance(),"Stalled setup locked app");
                idle.ReleaseMaintenance();
                Status(await stalled.Install(ctx),409);
                Check(Info(stalled).GetProperty("waitingForShell").GetBoolean()&&Launch.Calls==count+1,"Duplicate Windows prompt");
                block.Set();
                Check(SpinWait.SpinUntil(()=>Launch.Confirmation!=null,3000),"Simulated late launch did not return");
                Check(!await Launch.Confirmation!&&lifetime.Stops==0,"Late setup got permission");
                Launch.Block=null;
            }
            Console.WriteLine("PASS stalled shell timeout, cancel, no duplicate start, late installer refused, session usable");
            var beforeTamper=Launch.Calls;
            File.AppendAllText(file,"modified in test");
            Status(await updates.Install(ctx),400);
            Check(Launch.Calls==beforeTamper&&lifetime.Stops==0,"Changed installer reached launch");
            Console.WriteLine("PASS download cancellation, patch, connected flight, active and unsaved recordings, declined launch and changed file");
            // A separate session takes the normal patch path to completion.
            var second=new Lifetime();
            using(var clean=new Updates(false,display,new Receiver(),second)){
                clean.Start();
                await Wait(clean,"available");
                Status(clean.Download("patch"),202);
                await Wait(clean,"ready");
                await CheckHandoff(clean,display,second,home,patch);
                Console.WriteLine("PASS verified patch, exact installer arguments, single launch and orderly exit");
            }
            var transfers=feed.Transfers;
            // Only the disposable extracted copy is changed. A mismatched model must require full setup.
            File.AppendAllText(Directory.EnumerateFiles(Path.Combine(home,"Resources","Models"),"*.glb",SearchOption.AllDirectories).First(),"fixture");
            Status(updates.Download("patch"),202);
            var fallback=await Wait(updates,"available");
            Check(fallback.GetProperty("kind").GetString()=="setup"&&feed.Transfers==transfers,"Wrong model fallback");
            Status(updates.Download("setup"),202);
            var full=await Wait(updates,"ready");
            Check(full.GetProperty("received").GetInt64()==setup.Bytes,"Incomplete setup");
            Status(await updates.Reveal(ctx),409);
            Launch.WindowsCanceled=true;
            Status(await updates.Install(ctx),409);
            Launch.WindowsCanceled=false;
            Check(Info(updates).GetProperty("canReveal").GetBoolean(),"Manual setup recovery unavailable");
            var target=Launch.Captured!.FileName;
            var calls=Launch.Calls;
            Status(await updates.Reveal(ctx),204);
            Check(Launch.Selected=="/select,\""+target+"\""&&calls==Launch.Calls&&lifetime.Stops==0,"Invalid or automatic recovery");
            Console.WriteLine("PASS verified setup selected in Explorer without starting it");
            Launch.Selected=null;
            File.AppendAllText(target,"modified in test");
            Status(await updates.Reveal(ctx),400);
            Check(Launch.Selected==null&&Info(updates).GetProperty("state").GetString()=="failed","Changed file was selected");
            Status(updates.Download("setup"),202);
            await Wait(updates,"ready");
            Launch.WindowsCanceled=true;
            Status(await updates.Install(ctx),409);
            Launch.WindowsCanceled=false;
            File.Delete(Launch.Captured!.FileName);
            Status(await updates.Reveal(ctx),400);
            Check(Launch.Selected==null&&Info(updates).GetProperty("state").GetString()=="failed","Missing file was selected");
            Console.WriteLine("PASS Explorer recovery rejects changed or missing downloads");
            Status(updates.Download("setup"),202);
            await Wait(updates,"ready");
            await CheckHandoff(updates,display,lifetime,home,setup);
            Console.WriteLine("PASS model mismatch, full installer, launch arguments, single handoff and shutdown after response");
            AppVersion=feed.Version;
            using var current=new Updates(false,display,new Receiver(),new Lifetime());
            current.Start();
            await Wait(current,"current");
            Check(feed.Transfers==transfers+3,"Unnecessary download on current version");
            Console.WriteLine("PASS already up to date, no additional download");
        }finally{work.Delete(true);}
    }
}
