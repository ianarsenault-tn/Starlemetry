using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Http.Features;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
sealed record AssistOptions(bool AutoRecord=false,int BudgetMiB=1024,bool Fuel=false,bool Shields=false,
    bool Gear=false,bool Hull=false,bool Streamer=false,bool SuggestPages=true,bool MiningHints=true) {
    public bool Valid()=>BudgetMiB is 256 or 512 or 1024 or 2048 or 4096 or 8192;
}

sealed partial class DisplayStore {
    const string AssistFile="companion.json", JournalFile="journal.json";
    public AssistOptions LoadAssists(){
        try {
            var path=Path.Combine(directory,AssistFile);
            if(File.Exists(path)&&new FileInfo(path).Length<=2048&&
               JsonSerializer.Deserialize<AssistOptions>(File.ReadAllBytes(path),web) is {} o&&o.Valid())return o;
        } catch(Exception ex) when(ex is IOException or UnauthorizedAccessException or JsonException){}
        return new();
    }
    public IResult SaveAssists(AssistOptions value,FlightRecorder recorder)=>Local(()=>{
        if(!value.Valid())return Results.BadRequest();
        WriteLocal(AssistFile,value);
        recorder.Options=value;
        return Results.Json(value,web);
    });

    // Notes are PC-only. Never add free text to the paired route protocol.
    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    sealed record Entry(string Id,string Note,DateTimeOffset Updated);
    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    sealed record Change(string Id,string Note,DateTimeOffset? Expected);
    static bool ValidNote(string? note)=>note!=null&&note.Length<=1200&&
        note.All(c=>!char.IsControl(c)||c is '\n' or '\r' or '\t');
    List<Entry> Notes(){
        var path=Path.Combine(directory,JournalFile);
        if(!File.Exists(path))return [];
        if(new FileInfo(path).Length>3*1024*1024)throw new JsonException();
        var rows=JsonSerializer.Deserialize<List<Entry>>(File.ReadAllBytes(path),web);
        if(rows==null||rows.Count>256||rows.Any(e=>e==null||e.Id==null||!ValidNote(e.Note))||
            rows.Select(e=>e.Id).Distinct().Count()!=rows.Count)throw new JsonException();
        return rows;
    }
    public IResult ReadNotes()=>Local(()=>Results.Json(Notes(),web));
    public async Task<IResult> SaveNote(HttpContext ctx){
        if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
            limit.MaxRequestBodySize=12*1024;
        var (draft,error)=await TouchJson.Read<Change>(ctx);
        if(error!=null)return error;
        if(draft?.Id==null||!TouchAtlas.IsDestination(draft.Id)||!ValidNote(draft.Note))return Results.BadRequest();
        return Local(()=>{
            Directory.CreateDirectory(directory);
            using var guard=new FileStream(Path.Combine(directory,"journal-write.lock"),FileMode.OpenOrCreate,
                FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);
            var rows=Notes();
            var previous=rows.Find(e=>e.Id==draft.Id);
            if(previous?.Updated!=draft.Expected)return Results.Conflict();
            if(previous!=null)rows.Remove(previous);
            if(draft.Note.Trim().Length>0){
                if(rows.Count>=256)return Results.StatusCode(422);
                rows.Insert(0,new(draft.Id,draft.Note.Trim(),DateTimeOffset.UtcNow));
            }
            WriteLocal(JournalFile,rows);
            return Results.Json(rows,web);
        });
    }
}

// Receiver owns all transitions. The directory scan runs outside its lock,
// once on seat entry. The automatic budget never deletes existing flights.
sealed partial class FlightRecorder {
    public volatile AssistOptions Options=new();
    bool automatic,handled,piloting,enabled;
    long since,allowance,existing;
    public IResult Storage(){
        long? free=null;
        try {free=new DriveInfo(Path.GetPathRoot(folder)!).AvailableFreeSpace;}
        catch(Exception ex) when(FileError(ex)){}
        return Results.Json(new {used=StoredBytes(),free});
    }

    // Only delete an explicit snapshot of saved Starlemetry flights. Never
    // accept directories, wildcards, archive paths or a server-side "all".
    public sealed record Removal(string File,long Bytes,string Revision);
    public async Task<IResult> Remove(HttpContext ctx){
        if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
            limit.MaxRequestBodySize=32*1024;
        var (batch,error)=await TouchJson.Read<Removal[]>(ctx);
        if(error!=null)return error;
        if(batch==null||batch.Length is <1 or >128||
           batch.Any(f=>f?.File==null||!ValidName.IsMatch(f.File)||f.Bytes is <=0 or >BytesLimit||string.IsNullOrEmpty(f.Revision))||
           batch.DistinctBy(f=>f.File).Count()!=batch.Length)return Results.BadRequest();
        int removed=0;
        foreach(var item in batch){
            try {
                if((File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0)break;
                var path=Path.Combine(folder,item.File);
                var info=new FileInfo(path);
                if((info.Attributes&(FileAttributes.ReparsePoint|FileAttributes.Directory))!=0)continue;
                // On Windows this fails while any writer or replay holds the file.
                using var check=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Delete);
                if(check.Length!=item.Bytes||File.GetLastWriteTimeUtc(check.SafeFileHandle).Ticks.ToString()!=item.Revision)continue;
                File.Delete(path);
                removed++;
            }catch(Exception ex) when(FileError(ex)){} // Missing, busy or protected. Report remaining count.
        }
        if(removed>0)Interlocked.Increment(ref libraryChange);
        return Results.Json(new {removed});
    }
    int libraryChange,seenChange,budget;

    Task<long>? usage;
    string? autoIssue;
    long StoredBytes(){
        try {
            var dir=new DirectoryInfo(folder);
            if(!dir.Exists)return 0;
            if(dir.Attributes.HasFlag(FileAttributes.ReparsePoint))return -1;
            return dir.EnumerateFiles("flight-*.ndjson").Where(f=>ValidName.IsMatch(f.Name)).Sum(f=>f.Length);
        } catch(Exception ex) when(FileError(ex)){return -1;}
    }
    public void Seat(long now,bool pilot){
        if(piloting==pilot)return;
        piloting=pilot;since=now;usage=null;
    }
    public void ResetSeat(){
        usage=null;enabled=piloting=handled=false;since=0;autoIssue=null;
    }
    public void Manage(long now,bool fresh,string json){
        var opts=Options;
        if(!opts.AutoRecord){
            if(automatic&&Active)Stop(now,"stopped");
            usage=null;enabled=handled=false;autoIssue=null;
            return;
        }
        if(!enabled){enabled=true;since=now;handled=Active;}
        int change=Volatile.Read(ref libraryChange);
        if(seenChange!=change||budget!=opts.BudgetMiB){
            seenChange=change;budget=opts.BudgetMiB;usage=null;
            if(autoIssue=="budget"){handled=false;autoIssue=null;}
            if(automatic&&Active)allowance=budget*1024L*1024-existing;
        }
        if(!fresh||!piloting){
            if(now-since>=4000){
                if(automatic&&Active)Stop(now,"stopped");
                handled=false;autoIssue=null;
            }
            return;
        }
        if(Active){
            handled=true;
            if(automatic&&bytes+LineLimit+256>=allowance)Stop(now,"budget");
            return;
        }
        if(handled||now-since<750)return;
        if(usage==null){usage=Task.Run(StoredBytes);return;}
        if(!usage.IsCompleted)return;
        var used=usage.IsCompletedSuccessfully?usage.Result:-1;
        usage=null;handled=true;
        existing=used;allowance=opts.BudgetMiB*1024L*1024-existing;
        if(used<0){autoIssue="storage";return;}
        if(allowance<LineLimit+512){autoIssue="budget";return;}
        Start(now,json,true);
    }
}
