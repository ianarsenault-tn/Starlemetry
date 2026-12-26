// Only this project supplies these bindings. It links the shipping feed and update coordinator.
using System.Diagnostics;
using System.Net;
using System.Text.Json;
using Microsoft.AspNetCore.Http.Features;

sealed partial class DisplayStore(string directory) {
    readonly object gate=new();
    IResult Local(Func<IResult> action){lock(gate)return action();}
    void WriteLocal(string name,bool value)=>File.WriteAllBytes(Path.Combine(directory,name),JsonSerializer.SerializeToUtf8Bytes(value));
}

sealed partial class Receiver {
    readonly object sync=new();
    internal object? active;
    internal readonly Recording recorder=new();
    internal sealed class Recording {internal bool Active,SaveFailed;}
    const string ExitNotice="exit";
    string json="idle";
}

namespace Fixture {
    static class Installation {
        internal static string BaseDirectory="";
    }

    sealed class Lifetime : IHostApplicationLifetime {
        public CancellationToken ApplicationStarted=>default;
        public CancellationToken ApplicationStopping=>default;
        public CancellationToken ApplicationStopped=>default;
        internal int Stops;
        public void StopApplication()=>Stops++;
    }

    sealed class Response : HttpResponseFeature {
        Func<Task>? completion;
        public override void OnCompleted(Func<object,Task> callback,object state)=>completion=()=>callback(state);
        public Task Finish()=>completion!();
    }

    sealed class Launch : IDisposable {
        public bool HasExited {get;init;}
        public void Dispose(){}
        internal static bool EarlyExit,WindowsCanceled,NoWindow;
        internal static string? Selected;
        internal static bool Sta;

        internal static int Calls;
        internal static bool Decline;
        internal static ManualResetEventSlim? Block;
        internal static Task<bool>? Confirmation;
        internal static ProcessStartInfo? Captured;
        public static Launch Start(ProcessStartInfo info){
            if(Path.GetFileName(info.FileName)=="explorer.exe"){
                Selected=info.Arguments;
                return new Launch();
            }
            Sta=Thread.CurrentThread.GetApartmentState()==ApartmentState.STA;
            Captured=info;
            Interlocked.Increment(ref Calls);
            if(EarlyExit||NoWindow)return new Launch{HasExited=EarlyExit};
            if(WindowsCanceled)throw new System.ComponentModel.Win32Exception(1223);
            if(Decline)throw new OperationCanceledException();
            var pause=Block;
            pause?.Wait(TimeSpan.FromSeconds(8));
            Confirmation=Task.Run(()=>SetupTicket.ConfirmLaunch(info.ArgumentList[3]));
            return new Launch();
        }
    }

    sealed class FeedClient : System.Net.Http.HttpClient {
        internal static readonly Feed Source=new();
        public FeedClient(HttpClientHandler unused):base(Source,false){unused.Dispose();}
    }

    sealed class Feed : HttpMessageHandler {
        internal Package[] Files=[];
        internal string Version="";
        internal int Checks,Transfers;
        internal TaskCompletionSource? Pause;
        internal sealed record Package(string FileName,string Name,long Bytes,string Hash);
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request,CancellationToken ct){
            var uri=request.RequestUri!.AbsoluteUri;
            if(request.Method!=HttpMethod.Get||request.Content!=null||request.Headers.Authorization!=null||
               request.Headers.Contains("Cookie"))throw new InvalidOperationException();
            if(uri=="https://api.github.com/repos/ianarsenault-tn/Starlemetry/releases/latest"){
                Checks++;
                var assets=Files.Select(x=>new{name=x.Name,state="uploaded",size=x.Bytes,digest="sha256:"+x.Hash});
                var json=JsonSerializer.Serialize(new{tag_name="v"+Version,draft=false,prerelease=false,assets});
                return new(HttpStatusCode.OK){Content=new StringContent(json)};
            }
            var asset=Files.Single(x=>uri=="https://github.com/ianarsenault-tn/Starlemetry/releases/download/v"+Version+"/"+x.Name);
            Transfers++;
            if(Pause is {} pause){
                pause.TrySetResult();
                await Task.Delay(Timeout.Infinite,ct);
            }
            return new(HttpStatusCode.OK){Content=new StreamContent(File.OpenRead(asset.FileName))};
        }
    }
}
