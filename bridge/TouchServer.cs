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
sealed class TouchServer(bool simulator, Receiver live, DisplayStore display) : IAsyncDisposable
{
    public record StartRequest(string Address,bool Controls);
    public record PairRequest(string Code);
    private readonly SemaphoreSlim gate=new(1);
    private Session? active;
    private sealed record Host(IPAddress Address,IPAddress Mask,string Name);
    private static bool Private(IPAddress ip) => ip.GetAddressBytes() is
        [10,_,_,_] or [192,168,_,_] or [172,>=16 and <=31,_,_];
    private IEnumerable<Host> Hosts() {
        if(simulator) return [new(IPAddress.Loopback,IPAddress.Parse("255.0.0.0"),"Simulator")];
        return NetworkInterface.GetAllNetworkInterfaces()
            .Where(n=>n.OperationalStatus==OperationalStatus.Up && n.NetworkInterfaceType!=NetworkInterfaceType.Loopback)
            .SelectMany(n=>n.GetIPProperties().UnicastAddresses
                .Where(u=>u.Address.AddressFamily==AddressFamily.InterNetwork && Private(u.Address) && !u.IPv4Mask.Equals(IPAddress.Any))
                .Select(u=>new Host(u.Address,u.IPv4Mask,n.Name)));
    }
    public IResult Status() => Results.Json(new {
        hosts=Hosts().Select(h=>new {address=h.Address.ToString(),h.Name}),
        session=active?.Info()
    });
    public async Task<IResult> Start(StartRequest input) {
        await gate.WaitAsync();
        try {
            if(active!=null)return Results.Conflict();
            var host=Hosts().FirstOrDefault(h=>h.Address.ToString()==input.Address);
            if(host==null)return Results.BadRequest();
            var session=new Session(host,input.Controls,live,display,simulator);
            try { await session.Listen(); }
            catch(Exception e) when(e is IOException or SocketException or InvalidOperationException){
                await session.DisposeAsync();return Results.StatusCode(503);
            }
            active=session;
            _=Expire(session);
            return Status();
        } finally {gate.Release();}
    }
    private async Task Expire(Session session) {
        while(active==session && session.Valid)await Task.Delay(2000);
        await Close(session);
    }
    private async Task Close(Session? target=null) {
        await gate.WaitAsync();
        try {
            if(active!=null && (target==null || active==target)){
                var session=active;active=null;
                await session.DisposeAsync();
            }
        } finally {gate.Release();}
    }
    public async Task<IResult> Stop(){await Close();return Results.NoContent();}
    public async ValueTask DisposeAsync(){await Close();}

    private sealed class Session(Host host,bool controls,Receiver live,DisplayStore display,bool simulator) : IAsyncDisposable
    {
        private readonly string code=RandomNumberGenerator.GetInt32(10000000,100000000).ToString();
        private readonly string token=Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
        private readonly object sync=new();
        private IPAddress? peer;
        private int attempts;
        private long expires=Environment.TickCount64+300_000;
        private readonly long deadline=Environment.TickCount64+12*60*60*1000L;
        private WebApplication? server;
        private X509Certificate2? certificate;
        private string url="";
        public bool Valid { get {lock(sync)return Environment.TickCount64<expires;} }
        public object Info(){
            lock(sync)return new {url,controls,code=peer==null?code:null,device=peer?.ToString(),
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
            using var cert=request.CreateSelfSigned(now.AddMinutes(-5),now.AddDays(1));
            return X509CertificateLoader.LoadPkcs12(cert.Export(X509ContentType.Pfx),null,X509KeyStorageFlags.Exportable);
        }
        private bool SameNetwork(IPAddress? address) {
            if(address==null || address.AddressFamily!=AddressFamily.InterNetwork ||
               !(simulator?IPAddress.IsLoopback(address):Private(address)))return false;
            var a=address.GetAddressBytes();var h=host.Address.GetAddressBytes();var m=host.Mask.GetAddressBytes();
            for(int i=0;i<4;i++)if((a[i]&m[i])!=(h[i]&m[i]))return false;
            return true;
        }
        private IResult Pair(PairRequest input,HttpContext ctx) {
            lock(sync) {
                if(!Valid || peer!=null || ++attempts>5)return Results.StatusCode(403);
                if(input.Code!=code){
                    if(attempts==5)expires=0;
                    return Results.StatusCode(403);
                }
                peer=ctx.Connection.RemoteIpAddress;
                expires=Environment.TickCount64+120_000;
                return Results.Json(new {token,controls,simulator});
            }
        }
        private bool Authorized(HttpContext ctx) {
            lock(sync) {
                if(!Valid || peer==null || !peer.Equals(ctx.Connection.RemoteIpAddress)
                   || ctx.Request.Headers["X-Starlemetry"]!=token)return false;
                expires=Math.Min(deadline,Environment.TickCount64+120_000);
                return true;
            }
        }
        // Send only the vehicle projection. Never expose the raw frame.
        private IResult Vehicle(){
            using var doc=JsonDocument.Parse(live.Current);
            var root=doc.RootElement;
            object? Get(string name)=>root.TryGetProperty(name,out var node)?node.Clone():null;
            return Results.Json(new {status=Get("status"),seq=Get("seq"),game=Get("game"),menuOpen=Get("menuOpen"),
                role=Get("role"),locomotion=Get("locomotion"),seated=Get("seated"),shipClass=Get("shipClass"),
                ship=Get("ship"),vehicleType=Get("vehicleType"),flight=Get("flight"),systems=Get("systems")});
        }
        public async Task Listen(){
            var builder=WebApplication.CreateSlimBuilder(new WebApplicationOptions{Args=[],EnvironmentName="Production"});
            builder.Logging.ClearProviders();
            certificate=Identity(host.Address);
            builder.WebHost.UseKestrelHttpsConfiguration().ConfigureKestrel(k=>{
                k.AddServerHeader=false;
                k.Limits.MaxRequestBodySize=1024;
                k.Limits.MaxConcurrentConnections=24;
                k.Listen(host.Address,0,o=>o.UseHttps(certificate));
            });
            server=builder.Build();
            var html=Resource("touch.html").Replace("<!--MFD-->",Resource("mfd.html"))
                .Replace("/*STYLE*/",Resource("mfd.css")+Resource("mfd.combat.css")+Resource("mfd.display.css"))
                .Replace("/*JS*/",Resource("action-info.js")+Resource("mfd.combat.js")+Resource("mfd.js")+Resource("touch.js"));
            server.Use(async(ctx,next)=>{
                var req=ctx.Request;
                ctx.Response.Headers["Cache-Control"]="no-store";
                ctx.Response.Headers["Content-Security-Policy"]="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";
                ctx.Response.Headers["Referrer-Policy"]="no-referrer";
                ctx.Response.Headers["X-Content-Type-Options"]="nosniff";
                if(!Valid || !SameNetwork(ctx.Connection.RemoteIpAddress) ||
                   req.Host.Value!=$"{host.Address}:{ctx.Connection.LocalPort}" ||
                   (req.Headers.TryGetValue("Origin",out var origin) && origin!="https://"+req.Host.Value) ||
                   (req.Path!="/" && (req.Headers["Sec-Fetch-Site"].ToString() is "cross-site" or "same-site" ||
                     (req.Path!="/pair" && !Authorized(ctx))))) {
                    ctx.Response.StatusCode=403;return;
                }
                await next();
            });
            server.MapGet("/",()=>Results.Content(html,"text/html"));
            server.MapPost("/pair",Pair);
            server.MapGet("/api/vehicle",Vehicle);
            server.MapGet("/api/hull",Hull);
            server.MapGet("/api/mfd",display.ReadMfd);
            server.MapPost("/api/mfd",(Func<HttpContext,Task<IResult>>)display.SaveMfd);
            if(controls){
                server.MapPost("/api/actions/catalog",live.ActionCatalog);
                server.MapPost("/api/actions/list",(CancellationToken ct)=>live.DiscoverActions(true,ct,this));
                server.MapPost("/api/actions/lock",live.LockActions);
                server.MapPost("/api/actions/trigger",(ActionInput input,HttpContext c)=>live.TriggerAction(input,c.RequestAborted));
            }
            await server.StartAsync();
            url=server.Urls.Single()+"/";
        }
        public async ValueTask DisposeAsync(){
            lock(sync)expires=0;
            live.RevokeTouch(this);
            if(server!=null){
                await server.StopAsync(TimeSpan.FromSeconds(2));
                await server.DisposeAsync();
            }
            live.RevokeTouch(this);
            certificate?.Dispose();
        }
    }
}
