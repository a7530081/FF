using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using static Reimagined.Runs.StationObjectives;

namespace Reimagined.OriginalFront;

// The bridge owns the location and pending event. A client can return the
// handle and scene observations, never an actor identity or station receipt.
internal sealed class HwJobBridge
{
    private sealed record Pending(string Nonce,string Owner,string Character,int Quest,HwJobStep Step,
        HwJobSite Site,HwJobWindow Window,long Started);
    private readonly HwJobRoutes routes;
    private readonly RunService runs;
    private readonly Func<string,Operation> op;
    private readonly Func<int,bool> served;
    private readonly Func<(int Zone,Vector3? Feet)> locate;
    private readonly TimeProvider clock;
    private Pending? pending;
    private (Operation Op,int Quest,RunService.StationReceipt Receipt)? current;
    private readonly long session=Random.Shared.NextInt64(1,long.MaxValue);

    internal HwJobBridge(HwJobRoutes routes,RunService runs,Func<string,Operation> op,Func<int,bool> served,
        Func<(int Zone,Vector3? Feet)> locate,TimeProvider? clock=null)
    {
        this.routes=routes; this.runs=runs; this.op=op; this.served=served; this.locate=locate;
        this.clock=clock??TimeProvider.System;
        runs.AttachHwJobRoutes(routes,(operation,id)=>current is {} live && operation==live.Op && id==live.Quest
            ? live.Receipt : null);
    }

    public void Reset() => Interlocked.Exchange(ref pending,null);

    private bool Here(HwJobSite site)
    {
        var (zone,feet)=locate();
        return site.Territory==zone && served(zone) && feet is Vector3 position &&
            Vector3.DistanceSquared(position,site.Position)<=36f;
    }
    private static int? Number(JsonNode? n)=>n is JsonValue v && v.TryGetValue<int>(out var x) ? x : null;
    private static string? Text(JsonNode? n)=>n is JsonValue v && v.TryGetValue<string>(out var x) ? x : null;
    private static bool Values(JsonNode? n,IReadOnlyList<int> expected) =>
        n is JsonArray a && a.Count==expected.Count && Enumerable.Range(0,a.Count).All(i=>Number(a[i])==expected[i]);

    public object Begin(long ctx,int quest,JsonObject m)
    {
        Reset();
        object No(string reason) => new {type="quest-result",ctx,op="hw-begin",questId=quest,accepted=false,reason};
        if (!HwJobRoutes.Enabled || !routes.Routes.TryGetValue(quest,out var route) || ctx<=0 ||
            Text(m["type"])!="quest-op" || Text(m["op"])!="hw-begin" || Number(m["questId"])!=quest ||
            m.Any(k=>k.Key is not ("type" or "ctx" or "op" or "questId" or "seq" or "npc" or "instance")) ||
            Number(m["seq"]) is not int seq || route.Steps.SingleOrDefault(s=>s.Seq==seq) is not {} step ||
            step.Sites.SingleOrDefault(n=>n.Actor==Number(m["npc"]) && n.Instance==Number(m["instance"])) is not {} site)
            return No("hw-site-required");
        if (!Here(site)) return No("hw-wrong-site");
        var actor=op("hw-begin");
        if (runs.PreviewHwJob(actor,quest,seq,site.Actor) is not {} window) return No("hw-not-eligible");
        var nonce=Guid.NewGuid().ToString("N");
        pending=new(nonce,actor.OwnerId,actor.CharacterId,quest,step,site,window,clock.GetTimestamp());
        return new {type="quest-result",ctx,op="hw-begin",questId=quest,accepted=true,nonce};
    }

    public QuestOutcome Dispatch(int quest,string action,JsonObject m)
    {
        var ticket=Interlocked.Exchange(ref pending,null);
        QuestOutcome No(string reason) => new(action,quest,false,reason,null,false,false,null,[]);
        if (!routes.Routes.TryGetValue(quest,out var route)) return No("hw-unregistered");
        if (action=="abandon" && !route.Lead) return runs.QuestAbandon(op("quest-abandon"),quest);
        if (!HwJobRoutes.Enabled || ticket==null || ticket.Quest!=quest || action!=ticket.Step.Op ||
            clock.GetElapsedTime(ticket.Started)>=TimeSpan.FromMinutes(20) || Text(m["nonce"])!=ticket.Nonce)
            return No("hw-stale-event");
        var step=ticket.Step;
        var site=ticket.Site;
        if (m["ctx"]==null || Text(m["type"])!="quest-op" || Text(m["op"])!=action ||
            Number(m["questId"])!=quest || Number(m["seq"])!=step.Seq || Number(m["npc"])!=site.Actor ||
            Number(m["instance"])!=site.Instance || m.Any(k=>k.Key is not ("type" or "ctx" or "op" or
                "questId" or "seq" or "npc" or "instance" or "nonce" or "scene" or "scenes" or "result" or
                "args" or "cutsceneDone" or "choice"))) return No("hw-bad-frame");
        if (Number(m["result"])!=1 || Number(m["scene"])!=site.Scenes[^1] || !Values(m["scenes"],site.Scenes) ||
            (site.Clips.Count==0 ? m.ContainsKey("cutsceneDone") : !Values(m["cutsceneDone"],site.Clips)) ||
            (step.Seq==255 ? Number(m["choice"])!=-1 : m.ContainsKey("choice")) ||
            (action=="talk" ? m.ContainsKey("args") : !Values(m["args"],action=="accept" ? [1] : [1,0])))
            return No("hw-scene-incomplete");
        var operation=op("hw-"+action);
        if (operation.OwnerId!=ticket.Owner || operation.CharacterId!=ticket.Character || !Here(site) ||
            runs.PreviewHwJob(operation,quest,step.Seq,site.Actor)!=ticket.Window)
            return No("hw-event-changed");
        var w=ticket.Window;
        var stage=step.Seq==0 ? w.Context with {Owner=session,Attempt=Random.Shared.NextInt64(1,long.MaxValue)} : w.Context;
        int ordinal=step.Seq==0 ? route.Lead?1:2 : step.Seq==255 ? 3 : w.Count+1;
        var proof=new Proof(stage,ordinal,true,ActionKind.SceneFinished,site.Scenes[^1],site.Actor,site.Instance);
        current=(operation,quest,new(ticket.Owner,ticket.Character,step.Seq==0 ? operation.Id : w.Acceptance,proof));
        try { return runs.ApplyHwJob(operation,quest,step.Seq,site.Actor); }
        finally { current=null; }
    }
}
