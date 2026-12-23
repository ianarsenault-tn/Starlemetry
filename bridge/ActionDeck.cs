using Grpc.Core;
using Sc.Game.Telemetry.V1;
using System.Security.Cryptography;
using Client = Sc.Game.Telemetry.V1.GameTelemetryService.GameTelemetryServiceClient;

sealed record ActionInput(string Ticket, string Name, int HoldMs = 0, bool Confirmed = false);
sealed record ActionLock(string Ticket);

sealed partial class Receiver {
    // One manual control surface per active seat. Neither the ticket nor the
    // action list enters a telemetry sample, a recording or a preferences file.
    readonly record struct Seat(string? Ship, ActorCrewRole Role, ActorLocomotionState Position);
    sealed class ActionLink(Client client, Metadata metadata, Seat seat) {
        internal readonly Client Client = client;
        internal readonly Metadata Metadata = metadata;
        internal readonly Seat Seat = seat;
        internal readonly CancellationTokenSource Lifetime = new();
        internal readonly Dictionary<string,TriggerableAction> Allowed = new(StringComparer.Ordinal);
        internal string? Ticket;
        internal object? Owner;
        internal bool Busy;
        internal long NextCatalog, NextList, NextTrigger;
        internal readonly Dictionary<string,long> Holding = new(StringComparer.Ordinal);
        internal void Lock() {
            Ticket=null;
            Owner=null;
            Allowed.Clear();
        }
    }

    ActionLink? controls;

    void ResetActions() {
        var previous=controls;
        controls=null;
        if (previous==null) return;
        previous.Lifetime.Cancel();
        previous.Lifetime.Dispose();
    }

    void ObserveActions(TelemetryStreamResponse frame, Client client, Metadata metadata, bool restarted) {
        if (frame.Game is not { State:GameState.InGame, MenuOpen:false } || frame.Actor?.State is not {} actor) {
            ResetActions();
            return;
        }
        var seat=new Seat(frame.Vehicle?.State?.ClassName,actor.CrewRole,actor.Locomotion);
        if (restarted || controls?.Seat!=seat) ResetActions();
        controls??=new(client,metadata,seat);
    }

    bool Fresh(ActionLink? link) => link!=null && controls==link && streaming &&
        Environment.TickCount64-last<=2000 && active is { IsCancellationRequested:false };

    static bool Guarded(string name) {
        var id=name.ToLowerInvariant().Replace("_","").Replace("-","");
        return id.Contains("eject") || id.Contains("destruct") || id.Contains("jettison") ||
            id.Contains("suicide") || id.Contains("respawn") || id.Contains("exitseat") ||
            id.Contains("exitvehicle") || id.Contains("poweroff") ||
            (id.Contains("power") && (id.Contains("off") || id.Contains("toggle")));
    }

    static IResult ActionResult(string status) => Results.Json(new { status });
    static string Failure(RpcException e) => e.StatusCode switch {
        StatusCode.PermissionDenied or StatusCode.FailedPrecondition => "disabled",
        StatusCode.Unimplemented => "unsupported",
        StatusCode.Unauthenticated => "auth",
        StatusCode.ResourceExhausted => "limited",
        StatusCode.DeadlineExceeded or StatusCode.Cancelled => "timeout",
        _ => "unavailable"
    };

    public IResult LockActions(ActionLock input, TouchAccess? owner=null) {
        lock(sync) {
            if(controls is {} link && link.Owner==owner && link.Ticket==input.Ticket) link.Lock();
            return Results.NoContent();
        }
    }

    // Browsing the catalog must never grant control or replace another tab's ticket.
    public Task<IResult> ActionCatalog(CancellationToken cancel) => DiscoverActions(false,cancel);
    public Task<IResult> ListActions(CancellationToken cancel) => DiscoverActions(true,cancel);

    // A fresh grant for each connection / permission change. Check even after
    // the async SDK call so a late reply cannot re-arm a revoked display.
    public sealed class TouchAccess { internal bool Revoked; }
    public void RevokeTouch(TouchAccess owner) {
        lock(sync) {
            owner.Revoked=true;
            if(controls is {} link && link.Owner==owner) link.Lock();
        }
    }
    public async Task<IResult> DiscoverActions(bool unlock, CancellationToken cancel, TouchAccess? owner=null) {
        ActionLink link;
        CancellationTokenSource timeout;
        AsyncUnaryCall<ListTriggerableActionsResponse> call;
        lock(sync) {
            if(owner?.Revoked==true || controls is not {} current || !Fresh(current)) return ActionResult("offline");
            link=current;
            var now=Environment.TickCount64;
            if(link.Busy || now<(unlock?link.NextList:link.NextCatalog)) return ActionResult("limited");
            if(unlock) link.NextList=now+750;
            else link.NextCatalog=now+750;
            timeout=CancellationTokenSource.CreateLinkedTokenSource(cancel,link.Lifetime.Token);
            timeout.CancelAfter(3500);
            call=link.Client.ListTriggerableActionsAsync(new(),link.Metadata,cancellationToken:timeout.Token);
            link.Busy=true;
        }
        using(timeout) using(call) {
            try {
                var reply=await call.ResponseAsync;
                lock(sync) {
                    if(owner?.Revoked==true || !Fresh(link) || timeout.IsCancellationRequested) return ActionResult("offline");
                    var allowed=new Dictionary<string,TriggerableAction>(StringComparer.Ordinal);
                    foreach(var item in reply.Actions) {
                        if(item.ActionName.Length is <1 or >160 || item.ActionName.Any(char.IsControl)) continue;
                        allowed.TryAdd(item.ActionName,item);
                    }
                    if(allowed.Count==0) {
                        link.Lock();
                        return ActionResult("empty");
                    }
                    var actions=allowed.Values.Select(a=>new {
                        name=a.ActionName,category=Label(a.Category,80),holdable=a.Holdable,guarded=Guarded(a.ActionName)
                    }).ToArray();
                    if(!unlock) return Results.Json(new { status="ready",actions });
                    link.Lock();
                    foreach(var pair in allowed) link.Allowed.Add(pair.Key,pair.Value);
                    link.Ticket=Convert.ToHexString(RandomNumberGenerator.GetBytes(16));
                    link.Owner=owner;
                    return Results.Json(new { status="ready",ticket=link.Ticket,actions });
                }
            } catch(RpcException e) {
                var error=Failure(e);
                if(error is "disabled" or "auth" or "unsupported") lock(sync) link.Lock();
                return ActionResult(error);
            }
              catch(OperationCanceledException) { return ActionResult("timeout"); }
            finally { lock(sync) link.Busy=false; }
        }
    }

    public async Task<IResult> TriggerAction(ActionInput input, CancellationToken cancel, TouchAccess? owner=null) {
        ActionLink link;
        CancellationTokenSource timeout;
        AsyncUnaryCall<TriggerGameActionResponse> call;
        lock(sync) {
            if(controls is not {} current || !Fresh(current) || current.Ticket==null ||
                current.Owner!=owner || input.Ticket!=current.Ticket) return ActionResult("locked");
            link=current;
            if(input.Name==null || !link.Allowed.TryGetValue(input.Name,out var item))
                return ActionResult("unknown");
            if(input.HoldMs is <0 or >10000 || (input.HoldMs!=0 && !item.Holdable))
                return ActionResult("hold");
            if(Guarded(input.Name) && !input.Confirmed) return ActionResult("confirm");
            var now=Environment.TickCount64;
            if(link.Busy || now<link.NextTrigger || now<link.Holding.GetValueOrDefault(input.Name))
                return ActionResult("limited");
            var request=new TriggerGameActionRequest { ActionName=item.ActionName };
            if(input.HoldMs>0) request.HoldMs=(uint)input.HoldMs;
            timeout=CancellationTokenSource.CreateLinkedTokenSource(cancel,link.Lifetime.Token);
            timeout.CancelAfter(3500+input.HoldMs);
            // One explicit press, no queue, repeat or retry. CIG handles the release.
            call=link.Client.TriggerGameActionAsync(request,link.Metadata,cancellationToken:timeout.Token);
            link.Busy=true;
            link.NextTrigger=now+250;
            if(input.HoldMs>0) link.Holding[input.Name]=now+input.HoldMs;
        }
        using(timeout) using(call) {
            try {
                var reply=await call.ResponseAsync;
                lock(sync) {
                    if(!Fresh(link) || link.Ticket!=input.Ticket) return ActionResult("locked");
                    if(reply.Status!=TriggerGameActionStatus.Ok) link.Holding.Remove(input.Name);
                    return ActionResult(reply.Status switch {
                        TriggerGameActionStatus.Ok => "accepted",
                        TriggerGameActionStatus.UnknownAction => "unknown",
                        TriggerGameActionStatus.MapInactive => "inactive",
                        TriggerGameActionStatus.RateLimited => "limited",
                        TriggerGameActionStatus.HoldNotAllowed => "hold",
                        TriggerGameActionStatus.Filtered => "filtered",
                        TriggerGameActionStatus.Failed => "failed",
                        _ => "unconfirmed"
                    });
                }
            } catch(RpcException e) {
                var error=Failure(e);
                if(error is "disabled" or "auth" or "unsupported") lock(sync) link.Lock();
                return ActionResult(error);
            } catch(OperationCanceledException) { return ActionResult("timeout"); }
            finally { lock(sync) link.Busy=false; }
        }
    }
}
