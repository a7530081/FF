using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>Two opt-in job-event routes. Service state, placements and confirmed field deaths remain authoritative.</summary>
public sealed partial class JobEventBridge : IJobEventRoute
{
    private readonly Dictionary<int, JobEventTrial> selected;
    private readonly RunService runs;
    private readonly Func<Career> current;
    private readonly Func<int> zone;
    private readonly Func<Vector3?> feet;
    private readonly Func<bool> fieldReady, inCombat;
    private readonly Func<string,bool> dead;
    private readonly bool guard;
    private Observation? pending;
    internal QuestCatalog Catalog { get; }

    private JobEventBridge(QuestCatalog catalog, IEnumerable<JobEventTrial> trials, bool requested,
        RunService service, Func<Career> readCareer, Func<int> territory, Func<Vector3?> position,
        Func<bool> available, Func<bool> combat, Func<string,bool> isDead)
    {
        selected = trials.ToDictionary(t=>t.Entry.Id);
        Catalog = catalog;
        guard = requested || catalog.Find(66622)?.IsTrial == true || catalog.Find(66623)?.IsTrial == true;
        (runs,current,zone,feet,fieldReady,inCombat,dead) = (service,readCareer,territory,position,available,combat,isDead);
    }

    internal static JobEventBridge Attach(QuestCatalog original, string project, Func<int,bool> served, Action<string> say,
        ItemCatalog items, RunService service, Func<Career> readCareer, Func<int> territory, Func<Vector3?> position,
        Func<bool> available, Func<bool> combat, Func<string,bool> isDead)
    {
        var requested = Environment.GetEnvironmentVariable("OF_JOB_EVENT_TRIAL") is not (null or "" or "0");
        var catalog = original;
        List<JobEventTrial> trials = [];
        try
        {
            trials = JobEventTrial.Load(project,served,items);
            if (requested && trials.Count == 0) say("job events disabled: selection or prerequisite switches");
            foreach (var trial in trials) catalog = catalog.WithIsolatedTrial(trial.Entry);
        }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException
            or System.Text.Json.JsonException or ArgumentException or InvalidOperationException or KeyNotFoundException
            or FormatException or OverflowException)
        {
            say("job events disabled: invalid data (" + error.GetType().Name + ")");
            catalog = original;
            trials = [];
        }
        return new(catalog,trials,requested,service,readCareer,territory,position,available,combat,isDead);
    }

    public bool Handles(int id) => guard && id is 66622 or 66623;
    public bool BlocksGrant(int id) => guard && id is 65612 or 66049 or 66621 or 66622 or 66623;

    private static QuestOutcome Refuse(int id, string op, string why) =>
        new(op,id,false,why,null,false,false,null,[]);

    private static bool Integer(JsonNode? node, int expected) =>
        node is JsonValue v && v.TryGetValue<int>(out var i) && i == expected;

    private static bool Scenes(JsonObject message, params int[] expected) =>
        message["scenes"] is JsonArray a && a.Count == expected.Length &&
        a.Select((n,i)=>Integer(n,expected[i])).All(b=>b) && Integer(message["scene"],expected[^1]);

    private bool At(JobEventTrial.Site site, JsonObject m, string actor) =>
        zone()==site.Zone && feet() is {} pos && Vector3.DistanceSquared(pos,site.Feet)<=36 &&
        Integer(m[actor],site.Actor) && Integer(m["instance"],site.Instance);

    private static bool Same(Career c, Operation op) => c.CharacterId==op.CharacterId && c.OwnerId==op.OwnerId;

    public QuestOutcome Handle(Func<string,Operation> next, int id, string op, JsonObject m)
    {
        QuestOutcome No(string why) => Refuse(id,op,why);
        if (!selected.TryGetValue(id,out var trial) || !JobEventTrial.Selected(id)) return No("job-event-disabled");
        if (!Integer(m["questId"],id) || op is not ("accept" or "interact" or "complete" or "abandon") ||
            m.Any(k=>k.Key is not ("type" or "ctx" or "questId" or "op" or "seq" or "instance" or "scene"
                or "scenes" or "result" or "cancelled" or "npc" or "eobj" or "action" or "choice")))
            return No("job-event-invalid");
        var actor = current();
        var operation = next("job-event-"+op);
        if (!Same(actor,operation) || !fieldReady() || inCombat()) return No("job-event-unavailable");
        var progress = actor.ClientQuests?.Active.GetValueOrDefault(id);
        if (op=="abandon")
            return progress!=null && m.All(k=>k.Key is "type" or "ctx" or "questId" or "op")
                ? runs.QuestAbandon(operation,id) : No("job-event-not-active");
        if (!runs.JobEventEligible(actor,trial)) return No("job-event-ineligible");
        if (!Integer(m["result"],1) || m["cancelled"] is {} cancel &&
            (cancel is not JsonValue flag || !flag.TryGetValue<bool>(out bool b) || b)) return No("job-event-unconfirmed");
        if (op=="interact")
        {
            if (progress is not { Seq:1, AcceptJob:23 } || !Integer(m["seq"],1) || !Scenes(m,3) ||
                !At(trial.Wait,m,"eobj") || !Integer(m["action"],trial.WaitAction) ||
                m.ContainsKey("npc") || m.ContainsKey("choice")) return No("job-event-wait");
            return runs.StartJobEvent(operation,trial,trial.Wait.Zone,trial.Wait.Actor,trial.Wait.Instance,trial.WaitAction);
        }
        if (!At(trial.Npc,m,"npc") || m.ContainsKey("eobj") || m.ContainsKey("action")) return No("job-event-giver");
        if (op=="accept")
            return progress==null && Integer(m["seq"],0) && Scenes(m,0,1) && !m.ContainsKey("choice")
                ? runs.QuestAccept(operation,id,trial.Npc.Actor) : No("job-event-accept");
        if (progress is not { Seq:255, AcceptJob:23, Credited:{} credits } || !Integer(m["seq"],255) ||
            !Integer(m["choice"],-1) || !Scenes(m,4) ||
            !credits.SetEquals(trial.Enemies.Select(e=>(long)e.Row).Append(trial.Wait.Instance)))
            return No("job-event-report");
        return runs.QuestComplete(operation,id,trial.Npc.Actor,-1);
    }

    private bool Deployed(Career actor, JobEventTrial trial, int row) =>
        fieldReady() && zone()==trial.Wait.Zone && runs.JobEventEligible(actor,trial) &&
        actor.ClientQuests?.Active.GetValueOrDefault(trial.Entry.Id) is { Seq:1, AcceptJob:23, Credited:{} credits } &&
        credits.Contains(trial.Wait.Instance) && !credits.Contains(row);

    public IReadOnlyList<StoryQuestSpawn> Filter(IReadOnlyList<StoryQuestSpawn> source)
    {
        if (!guard) return source;
        var result = source.Where(s=>!Handles(s.QuestId)).ToList();
        if (selected.Count == 0) return result;
        var c = current();
        foreach (var trial in selected.Values)
        foreach (var e in trial.Enemies)
        {
            if (!Deployed(c,trial,e.Row)) continue;
            var p = e.Location;
            result.Add(new(trial.Entry.Id,1,e.Row,e.Name,e.Label,e.Base,e.Level,p.TerritoryId,p.X,p.Y,p.Z,p.Yaw,null,
                "Job trial: class listener, Level and same-instance legacyQuest row; presentation pending"));
        }
        return result;
    }

    private sealed class Observation(JobEventBridge owner, string character, string account, FieldKillView kill,
        FieldSpawn spawn) : IDisposable
    {
        internal string Character => character;
        internal string Account => account;
        internal FieldKillView Kill => kill;
        internal FieldSpawn Spawn => spawn;
        public void Dispose() { if (ReferenceEquals(owner.pending,this)) owner.pending = null; }
    }

    // Match FieldTerritory.Stand(home, 1.5f, 6f), which may move the ground point
    // by six 0.5-unit rings. Validate the spawn home, never the final chase position.
    private static bool Home(Vector3 point, QuestEnemyPlacement source)
    {
        var dx = point.X - source.X;
        var dz = point.Z - source.Z;
        return dx*dx + dz*dz <= 9.01 && point.Y - source.Y is >= -6.001 and <= 1.501;
    }

    // Only Bridge.Diff's already matched FieldWorld death may be consumed, in the same dispatch.
    // An ordinary quest-op has no access to this non-serializable, single-use scope.
    internal IDisposable? Observe(FieldKillView kill, FieldSpawn spawn, string character, int? duty)
    {
        pending = null;
        if (duty.HasValue || !QuestHost.TryEventIdentity(kill.MonsterId,out int q,out int seq,out int row) ||
            !selected.TryGetValue(q,out var trial) || seq!=1 || kill.TerritoryId!=zone() ||
            kill.Generation<0 || spawn.Id!=kill.MonsterId || spawn.InstanceId!=row || spawn.GroupId!="quest."+q ||
            !long.TryParse(spawn.Id.AsSpan(spawn.Id.LastIndexOf('.')+1),out var life) || life<=0 ||
            spawn.Id!=$"qq{q}.1.{row}.{life}" || !dead(spawn.Id)) return null;
        var target = trial.Enemies.SingleOrDefault(e=>e.Row==row);
        if (target==null || !Home(spawn.Home,target.Location) || kill.BNpcNameId!=target.Name || spawn.BNpcNameId!=target.Name ||
            spawn.BNpcBaseId!=target.Base || spawn.Level!=target.Level || kill.Level!=target.Level ||
            kill.Name!=target.Label || spawn.Name!=target.Label) return null;
        var actor = current();
        if (actor.CharacterId!=character || !Deployed(actor,trial,row)) return null;
        return pending = new(this,character,actor.OwnerId,kill,spawn);
    }

    public QuestOutcome Defeat(Func<string,Operation> next, int id, int seq, int row, int name, string? actor, string receipt)
    {
        var witness = pending;
        pending = null;
        QuestOutcome Denied() => Refuse(id,"event-enemy-kill","job-event-no-witness");
        if (witness == null || !selected.TryGetValue(id,out var trial) || actor==null || seq!=1 ||
            witness.Spawn.InstanceId!=row || witness.Spawn.GroupId!="quest."+id ||
            witness.Kill.MonsterId!=actor || witness.Kill.BNpcNameId!=name ||
            receipt!=Bridge.KillReceiptKey(actor,witness.Kill.Generation,null) || !dead(actor)) return Denied();
        var c = current();
        var operation = next("job-event-defeat");
        if (!Same(c,operation) || c.CharacterId!=witness.Character || c.OwnerId!=witness.Account ||
            !Deployed(c,trial,row)) return Denied();
        return runs.ConfirmJobEventDefeat(operation,trial,witness.Kill.TerritoryId,row,witness.Spawn.BNpcBaseId,name,actor,receipt);
    }
}
