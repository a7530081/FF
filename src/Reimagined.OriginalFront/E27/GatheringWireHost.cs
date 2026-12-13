using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

/// <summary>An authoritative gathering outcome for one attempt (quantity delivered, uses left on the node after it).</summary>
public sealed record GatherYield(int Quantity, int Remaining);

/// <summary>
/// E27 wire-gathering (採集), rules-side entry point. NEW file (work/e27/lanes/wire-gathering); needs the sys-gathering patch
/// (work/e27/lanes/sys-gathering: GatheringRules, GatheringGate, data/original-client/systems/gathering/points.json) applied first.
/// ENGINEERING CHECK ONLY: nothing here was accepted by a running client.
///
/// Switch: OF_GATHER=1 (GatheringGate.EnvName, default off). TryAttach returns null when it is off; Handle(null, m) answers every
/// message with reason "gathering-disabled" and changes nothing.
///
/// Message contract (front work/original-client-run/e27_gathering_wire.py):
///   front -> rules {"type":"gather-op","op":"open","ctx","target":u64,"handler":u32,"point":GatheringPoint row,"objectType"}
///   front -> rules {"type":"gather-op","op":"select","ctx","instance":u64,"slot":GatheringPointBase slot,"gatherRow":GatheringItem row}
///   front -> rules {"type":"gather-op","op":"retry","ctx","instance","attempt"}    re-delivers a resolved attempt the bag refused
///   front -> rules {"type":"gather-op","op":"close","ctx","instance","reason"}
///   rules -> front {"type":"gather-result","ctx","op","accepted","reason","point","instance","handler","attempt","remaining","phase",
///                   "members":[{slot,gatherRow,item,name}] (open), "item","qty", "loot": inv-loot message (select/retry, may be null)}
/// "loot" has exactly the InventoryHost inv-loot shape (source "gather"), so the front hands it to its existing r_inv_loot.
///
/// Values with no local source stay OPEN and keep the content closed:
///   RemainingSource (uses per node) and YieldSource (quantity per attempt, success) are null = every open is refused
///   "remaining-unverified" and every select "yield-unverified". Only the offline checks set fixtures.
///   GatheringJournal is kept in memory (SaveStore slot OPEN, sys-gathering hook 4). Respawn is OPEN: a depleted instance stays
///   depleted for the host's lifetime.
/// The instance id is the 766 target (u64) exactly as the client sent it; the GatheringPoint row is the handler's low 16 bits
/// (INFERRED from the handler = (type &lt;&lt; 16) | row rule, docs/original-client-event-packets.md section 4; the type is OPEN).
/// </summary>
public sealed class GatheringWireHost
{
    public const string MessageType = "gather-op";
    public const string ResultType = "gather-result";
    public const string DataPath = "data/original-client/systems/gathering/points.json";
    public const string ItemsPath = "data/original-client/items/items.json";

    /// <summary>INFERRED: TC ClassJob 16 採掘師 MIN / 17 園藝師 BTN and GatheringType 0 採掘, 1 碎石, 2 採伐, 3 割草 (names MEASURED from the
    /// local sheets); no local sheet links GatheringType to ClassJob. FSH (漁師) is not covered by this pack.</summary>
    public static readonly IReadOnlyDictionary<string, int[]> JobGatheringTypes =
        new Dictionary<string, int[]>(StringComparer.Ordinal) { ["MIN"] = [0, 1], ["BTN"] = [2, 3] };

    private readonly RunService runs;
    private readonly Func<string, Operation> op;
    private readonly Action<string> say;
    private readonly Func<int> territory;
    private readonly Func<string> jobId;
    private readonly Func<string, string?>? env;
    private readonly GatheringRules rules;
    private readonly IReadOnlyDictionary<int, GatherPoint> points;
    private readonly Dictionary<(int Point, int Slot), string> names = [];
    private readonly HashSet<long> depleted = [];
    private GatherVisit? visit;
    private long visitHandler;
    private GatherYield? pending;

    public GatheringJournal Journal { get; } = new();
    /// <summary>OPEN: no local source for the uses of a node. Null = opens are refused.</summary>
    public Func<GatherPoint, int?>? RemainingSource { get; set; }
    /// <summary>OPEN: no local source for success rate or yield. Null = selects are refused. Args: node, member, attempt number.</summary>
    public Func<GatherPoint, GatherMember, int, GatherYield?>? YieldSource { get; set; }
    public int PointCount => points.Count;

    private GatheringWireHost(RunService runs, Func<string, Operation> op, Action<string> say, Func<int> territory, Func<string> jobId,
        string projectRoot, Func<string, string?>? env)
    {
        (this.runs, this.op, this.say, this.territory, this.jobId, this.env) = (runs, op, say, territory, jobId, env);
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(projectRoot, DataPath)));
        var rows = doc.RootElement.GetProperty("rows");
        points = rows.Deserialize<List<GatherPoint>>(new JsonSerializerOptions { PropertyNameCaseInsensitive = true })!.ToDictionary(p => p.Id);
        foreach (var r in rows.EnumerateArray())
            foreach (var mem in r.GetProperty("members").EnumerateArray())
                names[(r.GetProperty("id").GetInt32(), mem.GetProperty("slot").GetInt32())] = mem.GetProperty("name").GetString() ?? "";
        rules = new GatheringRules(points, new InventoryRules(ItemCatalog.Load(Path.Combine(projectRoot, ItemsPath))));
    }

    /// <summary>Null unless OF_GATHER=1 and the sys-gathering data file exists.</summary>
    public static GatheringWireHost? TryAttach(RunService runs, Func<string, Operation> op, Action<string> say, Func<int> territory,
        Func<string> jobId, string projectRoot, Func<string, string?>? env = null)
    {
        if (!GatheringGate.Enabled(env)) return null;
        if (!File.Exists(Path.Combine(projectRoot, DataPath)))
        {
            Console.WriteLine($"GATHER not attached: {DataPath} missing (apply work/e27/lanes/sys-gathering first)");
            return null;
        }
        var host = new GatheringWireHost(runs, op, say, territory, jobId, projectRoot, env);
        Console.WriteLine($"GATHER attached ({GatheringGate.EnvName}=1): {host.PointCount} points; remaining/yield sources OPEN (every open is refused); code only, never run live");
        return host;
    }

    /// <summary>The Program.cs dispatch target. A null host (switch off) answers with "gathering-disabled".</summary>
    public static object Handle(GatheringWireHost? host, JsonObject m)
    {
        if (host is not null) return host.Handle(m);
        return new { type = ResultType, ctx = L(m["ctx"]), op = (string?)m["op"] ?? "", accepted = false, reason = GatheringGate.Disabled };
    }

    public object Handle(JsonObject m)
    {
        var ctx = L(m["ctx"]);
        var name = (string?)m["op"] ?? "";
        try
        {
            return name switch
            {
                "open" => Open(ctx, L(m["target"]), L(m["handler"]), (int)L(m["point"])),
                "select" => Select(ctx, L(m["instance"]), (int)L(m["slot"], -1), (int)L(m["gatherRow"])),
                "retry" => Retry(ctx, L(m["instance"]), (int)L(m["attempt"])),
                "close" => Close(ctx, L(m["instance"]), (string?)m["reason"]),
                _ => Refused(ctx, name, "unknown-op"),
            };
        }
        catch (RuleException e) { say("gather: " + name + " failed: " + e.Code); return Refused(ctx, name, e.Code); }
    }

    /// <summary>A JSON integer of any CLR backing (parsed text or an in-process int/long node); anything else = <paramref name="none"/>.</summary>
    private static long L(JsonNode? n, long none = 0) => n is JsonValue v && long.TryParse(v.ToJsonString(), out var x) ? x : none;

    private object Refused(long ctx, string name, string reason, GatherVisit? v = null, object? loot = null) => new
    {
        type = ResultType, ctx, op = name, accepted = false, reason, point = v?.Point ?? 0, instance = v?.Instance ?? 0, handler = v is null ? 0 : visitHandler,
        attempt = v?.Attempt ?? 0, remaining = v?.Remaining ?? 0, phase = v?.Phase, loot
    };

    private object Open(long ctx, long target, long handler, int point)
    {
        if (visit is { Phase: "open" }) return Refused(ctx, "open", "visit-active", visit);
        if (target <= 0) return Refused(ctx, "open", "no-instance");
        if (depleted.Contains(target)) return Refused(ctx, "open", "depleted");
        var job = jobId();
        if (!JobGatheringTypes.TryGetValue(job, out var types)) return Refused(ctx, "open", "job-not-gatherer");
        var tool = points.TryGetValue(point, out var node) && types.Contains(node.Type) ? node.Type : -1;
        // the context checks run first (unknown point, territory, tool, special node); the 1 below only lets Open reach them and is
        // discarded with the probe visit: the real uses come from RemainingSource or the open is refused.
        var probe = new GatherVisit();
        var why = GatheringGate.Open(rules, probe, point, target, territory(), tool, 1, env);
        if (why is not null) return Refused(ctx, "open", why);
        if (RemainingSource?.Invoke(node!) is not int remaining) return Refused(ctx, "open", "remaining-unverified");
        var v = new GatherVisit();
        why = rules.Open(v, point, target, territory(), tool, remaining);
        if (why is not null) return Refused(ctx, "open", why);
        visit = v; visitHandler = handler; pending = null;
        say($"gather: open point {point} instance {target:x} ({job}, {remaining} uses)");
        return new
        {
            type = ResultType, ctx, op = "open", accepted = true, reason = (string?)null, point, instance = target, handler, attempt = 0, remaining, phase = v.Phase,
            members = node!.Members.Where(x => !x.Hidden).Select(x => new { slot = x.Slot, gatherRow = x.GatherRow, item = x.Item, name = names.GetValueOrDefault((point, x.Slot), "") }).ToArray()
        };
    }

    private object Select(long ctx, long instance, int slot, int gatherRow)
    {
        if (visit is null) return Refused(ctx, "select", "no-visit");
        if (pending is not null) return Refused(ctx, "select", "attempt-pending", visit);
        var node = points[visit.Point];
        var member = node.Members.SingleOrDefault(x => x.Slot == slot);
        GatherYield? y = null;
        if (member is not null && visit.Phase == "open" && visit.Instance == instance)
        {
            if (YieldSource is null) return Refused(ctx, "select", "yield-unverified", visit);
            y = YieldSource(node, member, visit.Attempt + 1);
            if (y is null) return Refused(ctx, "select", "yield-unverified", visit);
            if (y.Quantity < 0 || y.Remaining < 0 || y.Remaining > visit.Remaining) return Refused(ctx, "select", "invalid-result", visit);
        }
        var why = rules.Select(visit, instance, slot, gatherRow);
        if (why is not null) return Refused(ctx, "select", why, visit);
        return Deliver(ctx, "select", member!, y!);
    }

    private object Retry(long ctx, long instance, int attempt)
    {
        if (visit is null || pending is null || visit.Instance != instance || visit.Attempt != attempt || visit.PendingSlot is not int slot)
            return Refused(ctx, "retry", "stale-result", visit);
        return Deliver(ctx, "retry", points[visit.Point].Members.Single(x => x.Slot == slot), pending);
    }

    private object Deliver(long ctx, string name, GatherMember member, GatherYield y)
    {
        var v = visit!;
        object? loot = null;
        if (y.Quantity > 0)
        {
            // persisted delivery through the existing inventory operation (store.Mutate), so the item survives a restart
            var o = runs.GrantItem(op("gather-" + v.Instance.ToString("x") + "-" + v.Attempt), member.Item, y.Quantity);
            loot = Loot(o, member.Item, y.Quantity);
            if (!o.Result.Accepted)
            {
                pending = y;      // the attempt stays pending: retry the same result or close (sys-gathering rule)
                say($"gather: attempt {v.Attempt} item {member.Item} x{y.Quantity} refused: {o.Result.Reason}");
                return Refused(ctx, name, o.Result.Reason ?? "delivery-refused", v, loot);
            }
        }
        // the item is already in the saved bag; Resolve only advances the visit and the journal (its bag argument is a scratch one)
        var why = rules.Resolve(v, Journal, new ClientInventory(), v.Instance, v.Attempt, y.Quantity, y.Remaining);
        if (why is not null) { say("gather: resolve after delivery refused: " + why); return Refused(ctx, name, why, v, loot); }
        pending = null;
        if (v.Phase == "depleted") depleted.Add(v.Instance);
        say($"gather: attempt {v.Attempt} item {member.Item} x{y.Quantity}, {v.Remaining} uses left");
        return new
        {
            type = ResultType, ctx, op = name, accepted = true, reason = (string?)null, point = v.Point, instance = v.Instance, handler = visitHandler,
            attempt = v.Attempt, remaining = v.Remaining, phase = v.Phase, item = member.Item, qty = y.Quantity, loot
        };
    }

    private object Close(long ctx, long instance, string? reason)
    {
        if (visit is null) return new { type = ResultType, ctx, op = "close", accepted = true, reason = (string?)null, phase = "none" };
        if (instance != 0 && visit.Instance != instance) return Refused(ctx, "close", "wrong-instance", visit);
        GatheringRules.Close(visit);
        var v = visit; visit = null; pending = null;
        if (reason is not null) say("gather: closed (" + reason + ")");
        return new { type = ResultType, ctx, op = "close", accepted = true, reason = (string?)null, point = v.Point, instance = v.Instance, phase = v.Phase };
    }

    private static object Loot(InventoryOutcome o, int item, int qty) => new
    {
        type = "inv-loot", source = "gather", bnpcName = 0, accepted = o.Result.Accepted, reason = o.Result.Reason,
        drops = o.Result.Accepted ? new[] { new { item, qty } } : [],
        changed = o.Result.Changed.Select(c => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary }).ToArray(),
        itemLevel = o.Result.ItemLevel, gil = o.Gil
    };
}
