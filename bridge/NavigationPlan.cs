using Microsoft.AspNetCore.Http.Features;
using System.Text.Json;
using System.Text.Json.Serialization;

// Only directory identifiers. No game position, free text, SDK commands or pairing credentials.
sealed partial class DisplayStore
{
    private const string planFile="navigation.json";

    [JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
    private sealed record NavigationPlan(int Version,string Revision,string[] Saved,string[] Favorites,string[] Stops)
    {
        public bool Valid(){
            static bool List(string[]? ids,int max)=>ids!=null && ids.Length<=max &&
                ids.All(id=>id!=null && TouchAtlas.IsDestination(id)) && ids.Distinct().Count()==ids.Length;
            return Version==1 && (Revision=="empty"||Guid.TryParseExact(Revision,"N",out _)) &&
                List(Saved,64) && List(Favorites,64) && List(Stops,12) && !Favorites.Except(Saved).Any();
        }
    }

    private NavigationPlan LoadPlan(){
        var path=Path.Combine(directory,planFile);
        if(!File.Exists(path))return new(1,"empty",[],[],[]);
        var plan=JsonSerializer.Deserialize<NavigationPlan>(File.ReadAllBytes(path),web);
        if(plan==null||plan.Revision=="empty"||!plan.Valid())throw new JsonException();
        return plan;
    }

    public IResult ReadPlan()=>Local(()=>Results.Json(LoadPlan(),web));

    public async Task<IResult> SavePlan(HttpContext ctx){
        // A full saved list and its favorites can exceed the default 1 KiB command limit.
        if(ctx.Features.Get<IHttpMaxRequestBodySizeFeature>() is {IsReadOnly:false} limit)
            limit.MaxRequestBodySize=16*1024;
        var (draft,error)=await TouchJson.Read<NavigationPlan>(ctx);
        if(error!=null)return error;
        if(draft==null||!draft.Valid())return Results.BadRequest();
        return Local(()=>{
            Directory.CreateDirectory(directory);
            using var guard=new FileStream(Path.Combine(directory,"plan-write.lock"),FileMode.OpenOrCreate,
                FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);
            if(draft.Revision!=LoadPlan().Revision)return Results.Conflict();
            var saved=draft with {Revision=Guid.NewGuid().ToString("N")};
            WriteLocal(planFile,saved);
            return Results.Json(saved,web);
        });
    }
}
