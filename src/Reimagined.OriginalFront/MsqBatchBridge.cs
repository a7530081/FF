using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>The interaction identifies a precompiled site. Only the host supplies
/// the character, location, equipment, quest journal and cleared duties.</summary>
internal sealed class MsqBatchBridge(MsqBatchCatalog catalog, Func<int,bool> served, Func<(int Zone, Vector3? Feet)> locate,
    Func<Career, MsqBatchLanding, MsqBatchLanding?> prepareTravel)
{
    private readonly HashSet<int> protectedIds = catalog.Routes.Values
        .SelectMany(r => r.Definition.Previous.Append(r.Definition.Id).Concat(r.Checks))
        .Concat([66726,66236,66237,66238,66031,68784,68808,68814,69164]).ToHashSet();
    private readonly HashSet<(int,int,int,int)> wildTargets = catalog.Routes.Values.SelectMany(r=>r.Steps)
        .SelectMany(s=>s.Objectives ?? []).SelectMany(t=>t.Levels.Select(l=>(t.Zone,t.BaseId,t.NameId,l))).ToHashSet();
    public bool WatchesWild(int zone,int basis,int name,int level) => wildTargets.Contains((zone,basis,name,level));
    public bool Contains(int id) => catalog.Routes.ContainsKey(id);
    public int SubdueItem(int id,int seq,int instance) =>
        MsqBatchCatalog.Enabled && catalog.Routes.TryGetValue(id,out var route)
        ? route.Steps.FirstOrDefault(s=>s.Seq==seq && s.Op=="kill" && s.Block=="")
            ?.Sites.FirstOrDefault(s=>s.Instance==instance)?.Enemy?.SubdueItem ?? 0 : 0;
    public bool Protects(int id) => protectedIds.Contains(id);

    private sealed record Pending(MsqWaitTicket Ticket, MsqBatchSite Site, Vector3 Origin);
    private Pending? pending;
    internal sealed record Travel(JsonObject Frame, Operation Actor, int Source, Vector3 Origin,
        MsqBatchLanding Landing, Func<bool>? Restore);
    private Travel? accepted;
    public void Reset() { pending = null; accepted = null; }

    // Only the synchronous Bridge.Handle call which supplied this frame can spend the move.
    internal Travel? TakeTravel(JsonObject frame)
    {
        var move = accepted;
        accepted = null;
        return move != null && ReferenceEquals(move.Frame,frame) ? move : null;
    }

    // Invalidate when movement, combat, death or a transfer interrupts the cast.
    // Returning to the same spot later cannot revive a previous challenge.
    public void CheckPending()
    {
        if (pending is not { } p) return;
        var (zone, feet) = locate();
        if (zone != p.Site.Territory || feet is not Vector3 v || !served(zone) ||
            !(Vector3.DistanceSquared(v,p.Origin) <= .99f * .99f) ||
            !(Vector3.DistanceSquared(v,p.Site.Position) <= 36f)) Reset();
    }

    public object BeginWait(RunService runs, Func<string,Operation> op, long ctx, int id, JsonObject m)
    {
        Reset();
        object No(string reason) => new { type="quest-result", ctx, op="wait-begin", questId=id, accepted=false, reason };
        if (m["ctx"] == null || m["type"]?.ToString() != "quest-op" ||
            m.Any(p => p.Key is not ("type" or "ctx" or "op" or "questId" or "seq" or "npc" or "eobj" or
                "instance" or "eventAction"))) return No("batch-invalid-frame");
        if (!MsqBatchCatalog.Enabled || !catalog.Routes.TryGetValue(id,out var route) ||
            Number(m["seq"]) is not int seq ||
            route.Steps.FirstOrDefault(s => s.Seq == seq) is not { Block:"" } step ||
            step.WaitTargets() is not {Count:>0} targets)
            return No("batch-stage-blocked");
        if (Number(m["instance"]) is not int instance ||
            targets.SingleOrDefault(s => s.Instance==instance) is not {} site ||
            (site.Kind=="npc" ? Number(m["npc"])!=site.Actor || m.ContainsKey("eobj") :
                Number(m["npc"]) != 0 || Number(m["eobj"]) != site.Actor) ||
            Number(m["eventAction"]) != site.EventAction)
            return No("batch-wrong-target");
        var (zone,feet) = locate();
        if (site.Territory != zone || !served(zone) || feet is not Vector3 here ||
            !(Vector3.DistanceSquared(site.Position,here) <= 36f)) return No("batch-wrong-site");
        var ticket = runs.BeginMsqWait(op("batch-wait-begin"),catalog,id,seq,instance,out var refusal);
        if (ticket == null) return No(refusal);
        pending = new(ticket,site,here);
        return new { type="quest-result", ctx, op="wait-begin", questId=id, accepted=true, waitNonce=ticket.Nonce };
    }

    internal object Report()
    {
        var offers = catalog.Routes.Values.Where(r => r.Steps[0] is { Op:"accept", Block:"", Sites.Count:1 })
            .ToDictionary(r => r.Definition.Id, r => r.Steps[0].Sites[0].Territory);
        var slots = offers.Where(kv => served(kv.Value)).Select(kv => kv.Key).Order().ToArray();
        return new { loaded = catalog.Routes.Count, served = slots.Length, slots,
            missingTerrain = offers.Keys.Except(slots).Order().ToArray(), held = new[] { 66726 } };
    }

    public QuestOutcome Dispatch(RunService runs, Func<string,Operation> op, int id, string action, JsonObject m)
    {
        QuestOutcome No(string reason) => new(action,id,false,reason,null,false,false,null,[]);
        CheckPending();
        var challenge = pending;
        Reset();
        if (action is "kill" or "wild") return No("batch-stage-blocked");
        if (action == "abandon") return runs.QuestAbandon(op("quest-abandon"),id);
        if (!MsqBatchCatalog.Enabled || !catalog.Routes.TryGetValue(id,out var route)) return No("batch-disabled");
        if (m["ctx"] == null || m["type"]?.ToString() != "quest-op" ||
            m.Any(p => p.Key is not ("type" or "ctx" or "op" or "questId" or "seq" or "npc" or "eobj" or
                "instance" or "scene" or "scenes" or "result" or "cutsceneDone" or "choice") &&
                !(action is "wait" or "interact" or "complete" && p.Key is "eventAction" or "waitNonce") &&
                !(action is "deliver" or "complete" && p.Key is "eventItem" or "tradeResult") &&
                !(action is "interact" or "talk" && p.Key is "snipeDone" or "selectedItem") &&
                !(action == "say" && p.Key is "sayText" or "sayBit" or "channel") &&
                !(action == "probe" && p.Key is "probe" or "probeItem") &&
                !(action == "arrival" && p.Key == "arrival")))
            return No("batch-invalid-frame");
        if (Number(m["seq"]) is not int seq || Number(m["result"]) != 1) return No("batch-cancelled");
        var step = route.Steps.FirstOrDefault(s => s.Seq == seq);
        bool depart = action == "depart";
        var targets=step?.ActionTargets(action);
        if (step is not { Block:"", Sites.Count:>0 } || (!depart && targets==null))
            return No("batch-stage-blocked");
        if (depart && (step.Sites is not [var arrival] ||
            step.Departure is not { Kind:"npc", Scenes.Length:1, Clips.Length:0, Move:{} destination } departure ||
            destination.Territory != arrival.Territory || destination.Territory == departure.Territory))
            return No("batch-stage-blocked");
        if (Number(m["instance"]) is not int instance ||
            (depart ? step.Departure : targets!.SingleOrDefault(s => s.Instance==instance)) is not {} site ||
            site.Instance != instance ||
            (site.Kind == "npc" ? Number(m["npc"]) != site.Actor || m.ContainsKey("eobj")
             : site.Kind == "arrival" ? Number(m["npc"]) != 0 || Number(m["arrival"]) != site.Actor || m.ContainsKey("eobj")
             : site.Kind == "probe" ? Number(m["npc"]) != 0 || Number(m["probe"]) != site.Actor || m.ContainsKey("eobj")
             : Number(m["npc"]) != 0 || Number(m["eobj"]) != site.Actor))
            return No("batch-wrong-target");
        // The front forwards just the matched phrase from the pinned catalog.
        // A hint click, a different chat channel or an ordinary item never grants credit.
        if (site.Signal is {Phrase:{} phrase} signal &&
            (Number(m["channel"])!=10 || Number(m["sayBit"])!=signal.Bit ||
             m["sayText"] is not JsonValue str || !str.TryGetValue<string>(out var word) ||
             !string.Equals(word,phrase,StringComparison.Ordinal))) return No("batch-invalid-speech");
        if (site.Signal is {ProbeItem:>0} instrument && Number(m["probeItem"])!=instrument.ProbeItem)
            return No("batch-wrong-item");
        // The local scene runs the aiming interaction. Only a successful
        // return from its declared scene can precede the closing movie.
        if (site.Picker is {} picker ? Number(m["selectedItem"])!=picker.Item : m.ContainsKey("selectedItem"))
            return No("batch-wrong-selection");
        if (site.SnipeScene == 0 ? m.ContainsKey("snipeDone") :
            site.SnipeAgain > 0 ? !Sequence(m["snipeDone"], [site.SnipeScene,site.SnipeAgain]) :
            Number(m["snipeDone"]) != site.SnipeScene)
            return No("batch-snipe-unconfirmed");
        if (Number(m["scene"]) != site.Scenes[^1] || !Sequence(m["scenes"],site.Scenes) ||
            (site.Clips.Length == 0 ? m.ContainsKey("cutsceneDone") : !Sequence(m["cutsceneDone"],site.Clips)))
            return No("batch-scene-incomplete");
        if (site.EventItem == 0 && (m.ContainsKey("eventItem") || m.ContainsKey("tradeResult")))
            return No("batch-invalid-frame");
        int choice = -1;
        if (action == "complete")
        {
            if (Number(m["choice"]) is not int pick) return No("bad-reward-choice");
            choice = pick;
        }
        else if (m.ContainsKey("choice")) return No("batch-invalid-frame");
        var (zone,feet) = locate();
        // EnterTerritory is scoped to the current map. The journal marker is not a proximity trigger.
        float radius=site.Signal?.Radius??6f;
        if (site.Territory != zone || !served(zone) || feet is not Vector3 here ||
            !float.IsFinite(here.LengthSquared()) ||
            (site.Kind != "arrival" && !(Vector3.DistanceSquared(site.Position,here) <= radius*radius)))
            return No("batch-wrong-site");
        MsqWaitTicket? ticket = null;
        if (site.EventAction == 0 && (m.ContainsKey("eventAction") || m.ContainsKey("waitNonce")))
            return No("batch-invalid-frame");
        if (site.EventAction > 0)
        {
            if (Number(m["eventAction"]) != site.EventAction) return No("batch-wrong-target");
            if (challenge != null && ReferenceEquals(site,challenge.Site) && m["waitNonce"] is JsonValue token &&
                token.TryGetValue<string>(out var value) && value == challenge.Ticket.Nonce) ticket = challenge.Ticket;
        }
        var operation = op("batch-"+action);
        bool complete = action == "complete", offer = action == "accept";
        MsqBatchLanding? landing = null;
        MsqStepCheckpoint? checkpoint = null;
        if (site.Move is {} target)
        {
            if (step.Counter != null || step.Sites.Count != 1 || (complete
                ? seq != 255 || (site.Kind != "npc" && !(site.Kind=="eobj" && site.EventAction>0 && target.Territory==zone)) || target.Territory != zone &&
                    !(!site.Fade && site.Scenes.Length == 2 && site.Clips is [var tail] && tail == site.Scenes[1]) &&
                    !(site.Fade && site.Scenes.Length == 3 && site.Clips is [var clip] &&
                        (clip == site.Scenes[1] || clip == site.Scenes[0] && step.Departure?.Territory == target.Territory))
                : offer ? seq != 0 || site.Kind != "npc"
                : seq <= 0 || (!depart && (seq >= 255 || action is not ("talk" or "interact" or "wait" or "arrival" or "deliver")))))
                return No("batch-stage-blocked");
            // Discard stale clicks before loading the destination's terrain.
            // ApplyMsqBatch rechecks the journal inside its own operation.
            var before = runs.GetCharacter(operation.OwnerId,operation.CharacterId).Career;
            var current = before.ClientQuests?.Active.GetValueOrDefault(id);
            if (offer && current != null) return No("already-active");
            if (!offer && (current is not { BatchVersion:1 } || current.Seq != seq ||
                           complete && before.RewardedQuestIds.Contains(id)))
                return No("batch-stage-invalid");
            landing = prepareTravel(before,target);
            if (landing == null) return No("batch-move-unavailable");
            if (!depart && !complete) checkpoint = new();
        }
        var result = runs.ApplyMsqBatch(operation,catalog,id,seq,action,choice,instance,ticket,
            Number(m["eventItem"]) ?? 0, Number(m["tradeResult"]) ?? 0, checkpoint);
        // A stored reply from an earlier transaction has no fresh checkpoint.
        // A departure has no journal mutation or checkpoint, even when returning to turn in.
        if (landing != null && result.Accepted && (depart || checkpoint is { Captured:true } ||
            complete && result is { Cleared:true, CompleteFlag:true, Reward:not null } &&
            runs.GetCharacter(operation.OwnerId,operation.CharacterId).Career.RewardedQuestIds.Contains(id)))
            accepted = new(m,operation,zone,here,landing,checkpoint == null ? null :
                () => runs.RestoreMsqMove(op("batch-move-undo"),catalog,checkpoint));
        return result;
    }

    private static int? Number(JsonNode? n) => n is JsonValue v && v.TryGetValue<int>(out int i) ? i : null;

    private static bool Sequence(JsonNode? n, int[] expected)
    {
        if (n is not JsonArray a || a.Count != expected.Length) return false;
        for (int i=0; i<expected.Length; ++i) if (Number(a[i]) != expected[i]) return false;
        return true;
    }
}
