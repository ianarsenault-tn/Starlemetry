using System.IO.Compression;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Reflection;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;

// Deliberately separate from the loopback dashboard. No proxy to arbitrary
// endpoints. Only one explicitly chosen IPv4 interface and one peer per session.
sealed class TouchServer(bool simulator, Receiver live, DisplayStore display, TouchAtlas atlas) : IAsyncDisposable
{
    public record StartRequest(string Address,bool Controls,bool Remember=false,bool Web=false);
    public record PairRequest(string Code);
    public record ControlsRequest(string Revision,bool Controls);
    private string revision=Guid.NewGuid().ToString("N");
    private readonly SemaphoreSlim gate=new(1);
    private volatile Session? active;
    private string? error;
    private sealed record Host(IPAddress Address,IPAddress Mask,string Name,string Adapter);
    private static bool Private(IPAddress ip) => ip.GetAddressBytes() is
        [10,_,_,_] or [192,168,_,_] or [172,>=16 and <=31,_,_];
    private IEnumerable<Host> Hosts() {
        if(simulator) return [new(IPAddress.Loopback,IPAddress.Parse("255.0.0.0"),"Simulator","loopback")];
        return NetworkInterface.GetAllNetworkInterfaces()
            .Where(n=>n.OperationalStatus==OperationalStatus.Up && n.NetworkInterfaceType!=NetworkInterfaceType.Loopback)
            .OrderByDescending(n=>n.GetIPProperties().GatewayAddresses.Any(g=>
                g.Address.AddressFamily==AddressFamily.InterNetwork && Private(g.Address)))
            .SelectMany(n=>n.GetIPProperties().UnicastAddresses
                .Where(u=>u.Address.AddressFamily==AddressFamily.InterNetwork && Private(u.Address) && !u.IPv4Mask.Equals(IPAddress.Any)
                    && (!OperatingSystem.IsWindows() || u.DuplicateAddressDetectionState==DuplicateAddressDetectionState.Preferred))
                .Select(u=>new Host(u.Address,u.IPv4Mask,n.Name,n.Id)));
    }
    private IResult Snapshot() {
        bool? allowed=active?.Controls;
        if(active==null && display.HasDevice){
            try {allowed=display.ReadDevice()?.Controls;}
            catch(Exception e) when(DisplayStore.PairingError(e)){ /* Keep Unpair available. */ }
        }
        return Results.Json(new {
            hosts=Hosts().Select(h=>new {address=h.Address.ToString(),h.Name}),
            session=active?.Info(),remembered=display.HasDevice,allowed,revision,error
        });
    }
    public async Task<IResult> Status(){
        await gate.WaitAsync();
        try {return Snapshot();} finally {gate.Release();}
    }
    // Loopback only. A stale dashboard must not grant access to a replacement device.
    public async Task<IResult> SetControls(ControlsRequest input){
        await gate.WaitAsync();
        try {
            if(input.Revision!=revision)return Results.Conflict();
            if(active!=null){
                if(!active.SetControls(input.Controls))return Results.Conflict();
            }else if(display.ReadDevice() is {} device){
                display.SaveDevice(device with {Controls=input.Controls});
            }else return Results.Conflict();
            revision=Guid.NewGuid().ToString("N");
            return Snapshot();
        }catch(Exception e) when(DisplayStore.PairingError(e)){return Results.StatusCode(503);}
        finally {gate.Release();}
    }
    public async Task<IResult> Start(StartRequest input) {
        await gate.WaitAsync();
        try {
            if(active!=null || display.HasDevice)return Results.Conflict();
            var host=Hosts().FirstOrDefault(h=>h.Address.ToString()==input.Address);
            if(host==null)return Results.BadRequest();
            await Open(host,input.Controls,input.Remember,input.Web);
            return Snapshot();
        } finally {gate.Release();}
    }
    public async Task Restore(bool resume=false){
        await gate.WaitAsync();
        try {
            if(active!=null || display.ReadDevice() is not {} device || (device.Paused&&!resume))return;
            var host=Hosts().FirstOrDefault(h=>h.Adapter==device.Adapter &&
                h.Address.ToString()==device.Address && h.Mask.ToString()==device.Mask);
            if(host==null){
                error="Reconnect to the original network and choose Resume. If the PC address changed, unpair and scan again.";
                return;
            }
            await Open(host,device.Controls,true,device.Web,device);
        } catch(Exception e) when(DisplayStore.PairingError(e) || e is NetworkInformationException){
            error="Could not restore this device. Try Resume or unpair and scan again.";
        } finally {gate.Release();}
    }
    private async Task Open(Host host,bool controls,bool remember,bool web,TouchPairing? device=null){
        var session=new Session(host,controls,live,display,atlas,simulator,remember,web,device);
        try {await session.Listen();}
        catch(Exception e) when(DisplayStore.PairingError(e) || e is SocketException){
            await session.DisposeAsync();
            error="Could not open the saved address. Check your PC network and try again.";
            return;
        }
        active=session;
        revision=Guid.NewGuid().ToString("N");
        error=null;
        _=Expire(session);
    }
    private async Task Expire(Session session) {
        while(active==session && session.Valid)await Task.Delay(2000);
        await Close(session);
    }
    private async Task Close(Session? target=null,bool pause=false,bool forget=false) {
        await gate.WaitAsync();
        try {
            if(active!=null && (target==null || active==target)){
                revision=Guid.NewGuid().ToString("N");
                var session=active;active=null;
                await session.DisposeAsync();
            }
            if(forget)display.SaveDevice(null);
            else if(pause && display.ReadDevice() is {} device)display.SaveDevice(device with {Paused=true});
            if(forget||pause)error=null;
        } finally {gate.Release();}
    }
    public async Task<IResult> Resume(){await Restore(true);return await Status();}
    public async Task<IResult> Stop(){await Close(pause:true);return Results.NoContent();}
    public async Task<IResult> Unpair(){await Close(forget:true);return Results.NoContent();}
    public Task<IResult> Link(HttpContext ctx)=>active?.Link(ctx) ??
        Task.FromResult(Results.StatusCode(403));
    public async ValueTask DisposeAsync(){await Close();}

    private sealed class Session(Host host,bool controls,Receiver live,DisplayStore display,TouchAtlas atlas,bool simulator,
        bool remember,bool web,TouchPairing? saved) : IAsyncDisposable
    {
        private readonly string linkId=Convert.ToHexString(RandomNumberGenerator.GetBytes(16));
        private readonly byte[] invitation=RandomNumberGenerator.GetBytes(32);
        private readonly string code=RandomNumberGenerator.GetInt32(10000000,100000000).ToString();
        private string? token;
        private readonly object sync=new();
        private Receiver.TouchAccess access=new();
        private int accessVersion;
        public bool Controls { get { lock(sync)return controls; } }
        private void Revoke(){
            live.RevokeTouch(access);
            access=new();
            accessVersion++;
        }
        public bool SetControls(bool allow){
            lock(sync){
                if(!Valid || (peer==null && saved==null))return false;
                if(allow==controls)return true;
                if(saved!=null){
                    var next=saved with {Controls=allow};
                    display.SaveDevice(next);
                    saved=next;
                }
                Revoke();
                controls=allow;
                return true;
            }
        }
        private IPAddress? peer;
        private int attempts;
        private long expires=Environment.TickCount64+300_000;
        private long lastContact;
        private readonly long deadline=Environment.TickCount64+12*60*60*1000L;
        private WebApplication? server;
        private X509Certificate2? certificate;
        private string url="";
        // The browser credential survives. A short-lived connection and its
        // game permissions never survive a restart, reload or idle timeout.
        public bool Valid {
            get {
                lock(sync){
                    if(expires==0)return false;
                    if(Environment.TickCount64<expires)return true;
                    if(saved==null)return false;
                    if(peer!=null)Disconnect();
                    return true;
                }
            }
        }
        private void Disconnect(){
            peer=null;token=null;
            Revoke();
        }
        public object Info(){
            lock(sync)return new {url,controls,remember,code=peer==null&&saved==null?code:null,
                link=web?new {id=linkId,address=host.Address.ToString(),
                    seed=Convert.ToHexString(saved?.Identity??invitation)}:null,
                device=Environment.TickCount64-lastContact<15_000 && peer!=null?
                    (web?"Direct Wi-Fi":peer.ToString()):null,
                fingerprint=certificate?.GetCertHashString(HashAlgorithmName.SHA256)};
        }
        private static string Resource(string name) {
            using var reader=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(name)!);
            return reader.ReadToEnd();
        }
        // Only send a small top-down scan for the current class. No model paths
        // or fleet downloads on the paired device.
        private static string? Preview(string? shipClass){
            if(string.IsNullOrEmpty(shipClass))return null;
            using var files=new ZipArchive(Assembly.GetExecutingAssembly().GetManifestResourceStream("touch-hulls.zip")!);
            using var index=files.GetEntry("classes.json")!.Open();
            using var classes=JsonDocument.Parse(index);
            var match=classes.RootElement.EnumerateObject().FirstOrDefault(
                row=>row.Name.Equals(shipClass,StringComparison.OrdinalIgnoreCase));
            if(match.Value.ValueKind!=JsonValueKind.String ||
                files.GetEntry(match.Value.GetString()+".webp") is not {} asset)return null;
            using var image=asset.Open();
            var bytes=new byte[asset.Length];
            image.ReadExactly(bytes);
            return "data:image/webp;base64,"+Convert.ToBase64String(bytes);
        }
        private IResult Hull(){
            using var doc=JsonDocument.Parse(live.Current);
            var shipClass=doc.RootElement.TryGetProperty("shipClass",out var id)?id.GetString():null;
            return Results.Json(new {shipClass,image=Preview(shipClass)});
        }
        private static X509Certificate2 Identity(IPAddress address) {
            using var key=ECDsa.Create(ECCurve.NamedCurves.nistP256);
            var request=new CertificateRequest("CN=Starlemetry MFD",key,HashAlgorithmName.SHA256);
            var san=new SubjectAlternativeNameBuilder();
            san.AddIpAddress(address);
            request.CertificateExtensions.Add(san.Build());
            request.CertificateExtensions.Add(new X509BasicConstraintsExtension(false,false,0,true));
            request.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature,true));
            request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(new OidCollection {new Oid("1.3.6.1.5.5.7.3.1")},false));
            var now=DateTimeOffset.UtcNow;
            using var cert=request.CreateSelfSigned(now.AddMinutes(-5),now.AddDays(365));
            return X509CertificateLoader.LoadPkcs12(cert.Export(X509ContentType.Pfx),null,X509KeyStorageFlags.Exportable);
        }
        private bool SameNetwork(IPAddress? address) {
            if(address==null || address.AddressFamily!=AddressFamily.InterNetwork ||
               !(simulator?IPAddress.IsLoopback(address):Private(address)))return false;
            var a=address.GetAddressBytes();var h=host.Address.GetAddressBytes();var m=host.Mask.GetAddressBytes();
            for(int i=0;i<4;i++)if((a[i]&m[i])!=(h[i]&m[i]))return false;
            return true;
        }
        private static string Cookie(HttpContext ctx)=>"__Host-Starlemetry-"+ctx.Connection.LocalPort;
        private static byte[] Digest(string value)=>SHA256.HashData(System.Text.Encoding.ASCII.GetBytes(value));
        private IResult Connect(HttpContext ctx,string? credential) {
            Disconnect();
            peer=ctx.Connection.RemoteIpAddress;
            token=Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            lastContact=Environment.TickCount64;
            expires=lastContact+120_000;
            if(web)return Results.Json(new {token,controls,simulator,remember,credential,navigation=true,workspaces=true,plans=true,
                seed=saved==null?null:Convert.ToHexString(saved.Identity)});
            if(credential!=null)ctx.Response.Cookies.Append(Cookie(ctx),credential,new CookieOptions{
                Path="/",HttpOnly=true,Secure=true,SameSite=SameSiteMode.Strict,MaxAge=TimeSpan.FromDays(365)
            });
            return Results.Json(new {token,controls,simulator,remember,navigation=true,workspaces=true,plans=true});
        }
        private IResult Pair(PairRequest input,HttpContext ctx) {
            lock(sync) {
                if(!Valid || saved!=null || peer!=null || ++attempts>5)return Results.StatusCode(403);
                if(input.Code!=code){
                    if(attempts==5)expires=0;
                    return Results.StatusCode(403);
                }
                if(!remember)return Connect(ctx,null);
                var secret=Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
                var device=new TouchPairing(host.Address.ToString(),host.Adapter,host.Mask.ToString(),
                    web?0:ctx.Connection.LocalPort,Convert.ToHexString(Digest(secret)),
                    web?RandomNumberGenerator.GetBytes(32):certificate!.Export(X509ContentType.Pfx),controls,Web:web);
                try {display.SaveDevice(device);}
                catch(Exception e) when(DisplayStore.PairingError(e)){
                    expires=0;
                    return Results.StatusCode(503);
                }
                saved=device;
                return Connect(ctx,secret);
            }
        }
        private IResult Reconnect(HttpContext ctx,string? webSecret=null) {
            lock(sync){
                var mode=web?"open":ctx.Request.Headers["X-Starlemetry-Resume"].ToString();
                if(!Valid || mode is not ("open" or "retry"))return Results.StatusCode(403);
                if(saved==null)return Results.NotFound();
                if((web?webSecret:ctx.Request.Cookies[Cookie(ctx)]) is not {Length:64} secret ||
                    !CryptographicOperations.FixedTimeEquals(Digest(secret),Convert.FromHexString(saved.Verifier)))
                    return Results.StatusCode(web?410:403);
                // Explicitly opening a tab takes over. Do not let a background
                // reconnect from a previous tab steal it back.
                if(mode=="retry" && peer!=null && ctx.Request.Headers["X-Starlemetry"]!=token)
                    return Results.Conflict();
                return Connect(ctx,secret);
            }
        }
        private bool Authorized(HttpContext ctx) {
            lock(sync) {
                if(!Valid || peer==null || !peer.Equals(ctx.Connection.RemoteIpAddress)
                   || ctx.Request.Headers[web?"X-Mfd-Session":"X-Starlemetry"]!=token)return false;
                lastContact=Environment.TickCount64;
                expires=Math.Min(saved!=null?long.MaxValue:deadline,lastContact+120_000);
                return true;
            }
        }
        // Send only the vehicle projection. Never expose the raw frame.
        private IResult Vehicle(bool navigating=false){
            using var doc=JsonDocument.Parse(live.Current);
            var root=doc.RootElement;
            object? Get(string name)=>root.TryGetProperty(name,out var node)?node.Clone():null;
            var hints=live.Suggestions;
            lock(sync)return Results.Json(new {hints.SuggestPages,hints.MiningHints,controls,accessVersion,layoutRevision=display.ChangedWorkspace,status=Get("status"),seq=Get("seq"),game=Get("game"),menuOpen=Get("menuOpen"),
                route=navigating?atlas.Route(root):null,
                role=Get("role"),locomotion=Get("locomotion"),seated=Get("seated"),shipClass=Get("shipClass"),
                ship=Get("ship"),vehicleType=Get("vehicleType"),flight=Get("flight"),systems=Get("systems")});
        }
        // The local dashboard passes data channel messages to this one loopback
        // endpoint. No remote URL, HTTP method or header can select a PC API.
        public async Task<IResult> Link(HttpContext ctx){
            var headers=ctx.Request.Headers;
            if(!web || headers["X-Mfd-Link"]!=linkId || !Valid)return Results.StatusCode(403);
            if(!ctx.Request.HasJsonContentType())return Results.StatusCode(415);
            var operation=headers["X-Mfd-Operation"].ToString();
            if(operation=="pair"){
                var (pair,error)=await TouchJson.Read<PairRequest>(ctx);
                return error ?? (pair?.Code==null ? Results.BadRequest() : Pair(pair,ctx));
            }
            if(operation=="resume")return Reconnect(ctx,headers["X-Mfd-Device"].ToString());
            if(!Authorized(ctx))return Results.StatusCode(403);
            switch(operation){
                case "vehicle":return Vehicle();
                case "navigation":return Vehicle(true);
                case "map/model":return await atlas.Model(ctx);
                case "hull":return Hull();
                case "mfd":return display.ReadMfd();
                case "plan":return display.ReadPlan();
                case "plan/save":return await display.SavePlan(ctx);
                case "workspace/read":return await display.ReadWorkspace(ctx);
                case "workspace/save":return await display.SaveWorkspace(ctx);
                case "save":return await display.SaveMfd(ctx);
                case "close":
                    lock(sync){
                        if(Authorized(ctx)){
                            Disconnect();
                            if(saved==null)expires=0;
                        }
                    }
                    return Results.NoContent();
            }
            return await Actions(operation,ctx);
        }
        private async Task<IResult> Actions(string operation,HttpContext ctx){
            Receiver.TouchAccess owner;
            lock(sync){
                if(!Authorized(ctx))return Results.StatusCode(403);
                if(!controls)return web?Results.StatusCode(403):Results.NotFound();
                owner=access;
            }
            var ct=ctx.RequestAborted;
            switch(operation){
                case "actions/catalog":return await live.DiscoverActions(false,ct,owner);
                case "actions/list":return await live.DiscoverActions(true,ct,owner);
                case "actions/lock":{
                    var (data,error)=await TouchJson.Read<ActionLock>(ctx);
                    return error ?? (data?.Ticket==null ? Results.BadRequest() : live.LockActions(data,owner));
                }
                case "actions/trigger":{
                    var (input,error)=await TouchJson.Read<ActionInput>(ctx);
                    if(error!=null)return error;
                    if(input?.Ticket==null || input.Name==null)return Results.BadRequest();
                    return await live.TriggerAction(input,ct,owner);
                }
                default:return Results.StatusCode(403);
            }
        }
        public async Task Listen(){
            if(web){
                url="https://mfd.starlemetry.com/";
                if(saved is {Paused:true}){
                    saved=saved with {Paused=false};
                    display.SaveDevice(saved);
                }
                return;
            }
            var builder=WebApplication.CreateSlimBuilder(new WebApplicationOptions{Args=[],EnvironmentName="Production"});
            builder.Logging.ClearProviders();
            if(saved==null)certificate=Identity(host.Address);
            else {
                certificate=X509CertificateLoader.LoadPkcs12(saved.Identity,null,
                    X509KeyStorageFlags.Exportable);
                if(certificate.NotAfter.ToUniversalTime()<=DateTime.UtcNow){
                    certificate.Dispose();
                    certificate=Identity(host.Address);
                    saved=saved with {Identity=certificate.Export(X509ContentType.Pfx),Paused=true};
                }
            }
            builder.WebHost.UseKestrelHttpsConfiguration().ConfigureKestrel(k=>{
                k.AddServerHeader=false;
                k.Limits.MaxRequestBodySize=1024;
                k.Limits.MaxConcurrentConnections=24;
                k.Listen(host.Address,saved?.Port??0,o=>o.UseHttps(certificate));
            });
            server=builder.Build();
            var html=Resource("touch.html").Replace("<!--MFD-->",Resource("mfd.html")+Resource("navigation.html")+Resource("mfd.adaptive.html"))
                .Replace("/*STYLE*/",Resource("mfd.css")+Resource("mfd.combat.css")+Resource("mfd.icons.css")+Resource("mfd.display.css")+Resource("mfd.workspace.css")+Resource("navigation.css")+Resource("switcher.css")+Resource("mfd.adaptive.css"))
                .Replace("/*JS*/",Resource("action-info.js")+Resource("mfd.icons.js")+Resource("mfd.combat.js")+Resource("switcher.js")+Resource("flight.js")+Resource("mfd.adaptive.js")+Resource("mfd.workspace.js")+Resource("mfd.js")+Resource("mfd.poll.js")+Resource("touch.js"));
            server.Use(async(ctx,next)=>{
                var req=ctx.Request;
                ctx.Response.Headers["Cache-Control"]="no-store";
                ctx.Response.Headers["Content-Security-Policy"]="default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";
                ctx.Response.Headers["Referrer-Policy"]="no-referrer";
                ctx.Response.Headers["X-Content-Type-Options"]="nosniff";
                if(!Valid || !SameNetwork(ctx.Connection.RemoteIpAddress) ||
                   req.Host.Value!=$"{host.Address}:{ctx.Connection.LocalPort}" ||
                   (req.Headers.TryGetValue("Origin",out var origin) && origin!="https://"+req.Host.Value) ||
                   (req.Path!="/" && (req.Headers["Sec-Fetch-Site"].ToString() is "cross-site" or "same-site" ||
                     (req.Path!="/pair" && req.Path!="/resume" && !Authorized(ctx))))) {
                    ctx.Response.StatusCode=403;return;
                }
                await next();
            });
            server.MapGet("/",()=>Results.Content(html,"text/html"));
            server.MapPost("/pair",Pair);
            server.MapPost("/resume",(HttpContext ctx)=>Reconnect(ctx));
            server.MapGet("/atlas.js",(HttpContext ctx)=>{
                Stream stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("atlas.js.gz")!;
                if(ctx.Request.GetTypedHeaders().AcceptEncoding?.Any(e=>
                    e.Value.Equals("gzip",StringComparison.OrdinalIgnoreCase) && (e.Quality??1)>0)==true)
                    ctx.Response.Headers.ContentEncoding="gzip";
                else stream=new System.IO.Compression.GZipStream(stream,System.IO.Compression.CompressionMode.Decompress);
                return Results.Stream(stream,"text/javascript");
            });
            server.MapGet("/api/vehicle",()=>Vehicle());
            server.MapGet("/api/navigation",()=>Vehicle(true));
            server.MapPost("/api/map/model",(Func<HttpContext,Task<IResult>>)atlas.Model);
            server.MapGet("/api/hull",Hull);
            server.MapGet("/api/mfd",display.ReadMfd);
            server.MapGet("/api/plan",display.ReadPlan);
            server.MapPost("/api/plan/save",(Func<HttpContext,Task<IResult>>)display.SavePlan);
            server.MapPost("/api/mfd",(Func<HttpContext,Task<IResult>>)display.SaveMfd);
            server.MapPost("/api/workspace/read",(Func<HttpContext,Task<IResult>>)display.ReadWorkspace);
            server.MapPost("/api/workspace/save",(Func<HttpContext,Task<IResult>>)display.SaveWorkspace);
            foreach(var op in new[]{"actions/catalog","actions/list","actions/lock","actions/trigger"}){
                server.MapPost("/api/"+op,(Func<HttpContext,Task<IResult>>)(ctx=>Actions(op,ctx)));
            }
            await server.StartAsync();
            url=server.Urls.Single()+"/";
            lock(sync){
                if(saved is {Paused:true}){
                    saved=saved with {Paused=false};
                    display.SaveDevice(saved);
                }
            }
        }
        public async ValueTask DisposeAsync(){
            lock(sync){expires=0;Disconnect();}
            if(server!=null){
                await server.StopAsync(TimeSpan.FromSeconds(2));
                await server.DisposeAsync();
            }
            certificate?.Dispose();
        }
    }
}
