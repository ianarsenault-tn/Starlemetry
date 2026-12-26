using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

// All writer methods are serialized by Receiver. Only its filtered, public frame
// representation reaches this class. No request metadata or raw protobufs.
sealed partial class FlightRecorder(bool simulator) {
    const int FrameLimit=180_000;
    const long BytesLimit=128L*1024*1024;
    const long DurationLimit=4*60*60*1000L;
    const int LineLimit=32*1024;
    const string Format="starlemetry-flight";
    static readonly Regex ValidName=new(@"\Aflight-[0-9]{8}T[0-9]{9}Z-[a-f0-9]{8}\.ndjson\z",RegexOptions.CultureInvariant);
    readonly string folder=FlightFolder(simulator,"Starlemetry");
    readonly string archive=FlightFolder(simulator,"Downlink");
    StreamWriter? writer;
    long started, lastFlush, elapsed, bytes;
    int frames, bookmarks;
    long? pendingMark;
    string? name, result, previousStatus;
    public bool Active=>writer!=null;
    public bool SaveFailed=>result=="storage";
    public object Snapshot(long now)=>new {
        active=Active,automatic=Active&&automatic,autoIssue,file=name,reason=result,frames,bytes,bookmarks,
        durationMs=Active?now-started:elapsed,
        limit=Math.Min(100,Math.Round(100*Math.Max((double)bytes/BytesLimit,
            Math.Max((double)frames/FrameLimit,(double)(Active?now-started:elapsed)/DurationLimit)),1))
    };
    static bool FileError(Exception ex)=>ex is IOException or UnauthorizedAccessException or System.Security.SecurityException;
    public bool Start(long now,string initial,bool auto=false) {
        if(Active)return false;
        automatic=auto;handled=true;autoIssue=null;
        var utc=DateTime.UtcNow;
        var id=$"flight-{utc:yyyyMMdd'T'HHmmssfff'Z'}-{Guid.NewGuid().ToString("N")[..8]}.ndjson";
        result=null;name=null;previousStatus=null;
        started=lastFlush=now;elapsed=bytes=frames=bookmarks=0;pendingMark=null;
        try {
            Directory.CreateDirectory(folder);
            var stream=new FileStream(Path.Combine(folder,id),FileMode.CreateNew,FileAccess.Write,FileShare.Read);
            writer=new StreamWriter(stream,new UTF8Encoding(false),16*1024){NewLine="\n"};
            name=id;
            Write(JsonSerializer.Serialize(new {format=Format,version=1,sdk="sc-5.0.4",
                source=simulator?"simulator":"game",startedUtc=utc}));
            Sample(now,initial,true);
            writer?.Flush();
        }catch(Exception ex) when(FileError(ex)){Fail();}
        return Active;
    }
    // Attach a local timestamp to the next row, including a closing row if the
    // pilot stops immediately. Version 1 readers ignore the optional field.
    public bool Bookmark(long now) {
        if(!Active||pendingMark!=null||bookmarks>=64||now-started>=DurationLimit)return false;
        pendingMark=now-started;
        bookmarks++;
        return true;
    }
    void Write(string line) {
        if(pendingMark is long mark){
            line=line[..^1]+",\"bookmark\":"+mark+"}";
            pendingMark=null;
        }
        writer!.WriteLine(line);
        bytes+=Encoding.UTF8.GetByteCount(line)+1;
    }
    public void Sample(long now,string json,bool frame) {
        if(!Active||(!frame && json==previousStatus))return;
        if(automatic&&bytes+LineLimit+256>=allowance){Stop(now,"budget");return;}
        if(now-started>=DurationLimit || frames>=FrameLimit || bytes+LineLimit+256>=BytesLimit) {
            Stop(now,"limit");return;
        }
        if(Encoding.UTF8.GetByteCount(json)>LineLimit-128){Stop(now,"oversize");return;}
        try {
            // Use the monotonic arrival time. The game's wall clock can jump.
            Write("{\"t\":"+(now-started)+",\"sample\":"+json+"}");
            if(frame)frames++;
            previousStatus=frame?null:json;
        }catch(Exception ex) when(FileError(ex)){Fail();}
    }
    public void Tick(long now) {
        if(!Active)return;
        if(now-started>=DurationLimit){Stop(now,"limit");return;}
        if(now-lastFlush<1000)return;
        try {writer!.Flush();lastFlush=now;}
        catch(Exception ex) when(FileError(ex)){Fail();}
    }
    public void Stop(long now,string reason) {
        if(!Active)return;
        elapsed=now-started;
        if(reason=="budget")autoIssue="budget";
        try {
            Write(JsonSerializer.Serialize(new {finish=reason,t=elapsed,frames}));
            writer!.Dispose();writer=null;result=reason;
        }catch(Exception ex) when(FileError(ex)){Fail();}
    }
    void Fail() {
        if(automatic)autoIssue="storage";
        result="storage";elapsed=Environment.TickCount64-started;
        try {writer?.Dispose();}catch(Exception ex) when(FileError(ex)){}
        writer=null;
    }
    // Only these two application folders are readable. Legacy flights stay in
    // place, including when both folders happen to hold the same filename.
    static string FlightFolder(bool simulator,string app)=>simulator
        ? Path.Combine(Path.GetTempPath(),app+"-simulator","Flights")
        : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData,
            Environment.SpecialFolderOption.DoNotVerify),app,"Flights");

    FileStream? Open(string id,bool legacy) {
        if(!ValidName.IsMatch(id))return null;
        var dir=legacy?archive:folder;
        if((File.GetAttributes(dir)&FileAttributes.ReparsePoint)!=0)return null;
        var path=Path.Combine(dir,id);
        if((File.GetAttributes(path)&(FileAttributes.Directory|FileAttributes.ReparsePoint))!=0)return null;
        var stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read);
        if(stream.Length is >0 and <=BytesLimit)return stream;
        stream.Dispose();return null;
    }
    public IResult Read(string id) {
        const string prefix="legacy-";
        bool legacy=id.StartsWith(prefix,StringComparison.Ordinal);
        try {
            var stream=Open(legacy?id[prefix.Length..]:id,legacy);
            if(stream!=null)return Results.Stream(stream,"application/x-ndjson");
        }catch(Exception ex) when(FileError(ex)){}
        return Results.NotFound();
    }
    // The filename is the UTC start time. Read only the trailer for length and count.
    public IResult Library() {
        var files=new List<(string id,bool legacy)>();
        foreach(var (dir,legacy) in new[]{(folder,false),(archive,true)}){
            try {
                if(!Directory.Exists(dir)||(File.GetAttributes(dir)&FileAttributes.ReparsePoint)!=0)continue;
                foreach(var path in Directory.EnumerateFiles(dir,"flight-*.ndjson"))
                    files.Add((Path.GetFileName(path),legacy));
            }catch(Exception ex) when(FileError(ex)){
                if(!legacy)return Results.StatusCode(503);
            }
        }
        var flights=new List<object>();
        foreach(var (id,legacy) in files.OrderByDescending(f=>f.id,StringComparer.Ordinal)){
            try {
                using var file=Open(id,legacy);
                if(file==null)continue;
                var tail=new byte[Math.Min(512,file.Length)];
                file.Seek(-tail.Length,SeekOrigin.End);
                file.ReadExactly(tail);
                string? finish=null;
                long? durationMs=null, count=null;
                try {
                    var line=Encoding.UTF8.GetString(tail).TrimEnd().Split('\n')[^1];
                    using var doc=JsonDocument.Parse(line);
                    var last=doc.RootElement;
                    if(last.ValueKind==JsonValueKind.Object&&last.TryGetProperty("finish",out var end)&&
                       end.ValueKind==JsonValueKind.String&&last.TryGetProperty("t",out var time)&&
                       time.ValueKind==JsonValueKind.Number&&time.TryGetInt64(out var ms)&&
                       last.TryGetProperty("frames",out var number)&&number.ValueKind==JsonValueKind.Number&&number.TryGetInt64(out var n)){
                        finish=end.GetString();durationMs=ms;count=n;
                    }
                }catch(JsonException){} // Interrupted files are replayable up to the last complete sample.
                flights.Add(new {file=id,legacy,bytes=file.Length,revision=File.GetLastWriteTimeUtc(file.SafeFileHandle).Ticks.ToString(),active=!legacy&&Active&&name==id,finish,durationMs,frames=count});
            }catch(Exception ex) when(FileError(ex)){} // In use, moved or inaccessible.
        }
        return Results.Json(new {flights});
    }
}
