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
///   WorldSource must also confirm the same reachable instance, visible node and equipped tool at open and settlement.
///   Journal discoveries, remaining uses and drops share one save transaction. Respawn is OPEN: no automatic reset.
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
    private readonly bool expanded;
    private long lastContext;
    private Operation? openedBy;
    private Operation? currentAttempt;
    private string openedJob = string.Empty;
    private GatherVisit? visit;
    private long visitHandler;
    private GatherYield? pending;

    public GatheringJournal Journal { get; private set; } = new();
    /// <summary>Must be supplied by the authoritative world, never a client flag or radius from a map export.</summary>
    public Func<Operation, GatherPoint, long, bool>? WorldSource { get; set; }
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
        var source = rows.Deserialize<List<GatherPoint>>(new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
        if (source is not { Count: > 0 } || source.Any(p => p is null || p.Members is null || p.Bonus is null))
            throw new InvalidDataException("Missing gathering data.");
        var loaded = source.ToDictionary(p => p.Id);
        foreach (var r in rows.EnumerateArray())
            foreach (var mem in r.GetProperty("members").EnumerateArray())
                names[(r.GetProperty("id").GetInt32(), mem.GetProperty("slot").GetInt32())] = mem.GetProperty("name").GetString() ?? "";
        expanded = (env ?? Environment.GetEnvironmentVariable)(CraftingGatheringCatalog.Switch) == "1";
        rules = runs.PrepareGathering(loaded, names, expanded ? Path.Combine(projectRoot, CraftingGatheringCatalog.RelativePath) : null);
        points = loaded;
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
        GatheringWireHost host;
        try { host = new GatheringWireHost(runs, op, say, territory, jobId, projectRoot, env); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or
            ArgumentException or JsonException or InvalidOperationException or KeyNotFoundException or FormatException or OverflowException or RuleException)
        {
            say("Gathering unavailable: missing or inconsistent point table.");
            return null;
        }
        Console.WriteLine($"GATHER attached ({GatheringGate.EnvName}=1): {host.PointCount} points; remaining/yield sources OPEN (every open is refused); code only, never run live");
        return host;
    }

    /// <summary>The Program.cs dispatch target. A null host (switch off) answers with "gathering-disabled".</summary>
    public static object Handle(GatheringWireHost? host, JsonObject m)
    {
        if (host is not null) return host.Handle(m);
        return new { type = ResultType, ctx = L(m["ctx"]), op = Text(m["op"]), accepted = false, reason = GatheringGate.Disabled };
    }

    public object Handle(JsonObject m)
    {
        var ctx = L(m["ctx"]);
        var name = Text(m["op"]);
        if (!GatheringGate.Enabled(env) || (expanded && (env ?? Environment.GetEnvironmentVariable)(CraftingGatheringCatalog.Switch) != "1"))
            return Refused(ctx, name, GatheringGate.Disabled);
        // GatherFront._next_ctx is strictly increasing over this bridge, including opens and closes.
        if (ctx <= lastContext) return Refused(ctx, name, "stale-context");
        lastContext = ctx;
        try
        {
            return name switch
            {
                "open" => Open(ctx, L(m["target"]), L(m["handler"]), I(m["point"])),
                "select" => Select(ctx, L(m["instance"]), I(m["slot"], -1), I(m["gatherRow"])),
                "retry" => Retry(ctx, L(m["instance"]), I(m["attempt"])),
                "close" => Close(ctx, L(m["instance"]), Text(m["reason"])),
                _ => Refused(ctx, name, "unknown-op"),
            };
        }
        catch (RuleException e) { say("gather: " + name + " failed: " + e.Code); return Refused(ctx, name, e.Code, visit); }
    }

    /// <summary>A JSON integer of any CLR backing (parsed text or an in-process int/long node); anything else = <paramref name="none"/>.</summary>
    private static long L(JsonNode? n, long none = 0) => n is JsonValue v && long.TryParse(v.ToJsonString(), out var x) ? x : none;

    private static string Text(JsonNode? value) => value is JsonValue v && v.TryGetValue<string>(out var s) ? s : "";
    private static int I(JsonNode? node, int none = 0)
    {
        var n = L(node, none);
        return n is >= int.MinValue and <= int.MaxValue ? (int)n : none;
    }

    private object Refused(long ctx, string name, string reason, GatherVisit? v = null, object? loot = null) => new
    {
        type = ResultType, ctx, op = name, accepted = false, reason, point = v?.Point ?? 0, instance = v?.Instance ?? 0, handler = v is null ? 0 : visitHandler,
        attempt = v?.Attempt ?? 0, remaining = v?.Remaining ?? 0, phase = v?.Phase, loot
    };

    private object Open(long ctx, long target, long handler, int point)
    {
        if (visit is { Phase: "open" }) return Refused(ctx, "open", "visit-active", visit);
        if (target <= 0) return Refused(ctx, "open", "no-instance");
        if (handler is <= 0 or > uint.MaxValue || (handler & ushort.MaxValue) != point) return Refused(ctx, "open", "wrong-handler");
        var job = jobId();
        if (!JobGatheringTypes.ContainsKey(job)) return Refused(ctx, "open", "job-not-gatherer");
        var tool = rules.ToolFor(job, point);
        // the context checks run first (unknown point, territory, tool, special node); the 1 below only lets Open reach them and is
        // discarded with the probe visit: the real uses come from RemainingSource or the open is refused.
        var probe = new GatherVisit();
        var why = GatheringGate.Open(rules, probe, point, target, territory(), tool, 1, env);
        if (why is not null) return Refused(ctx, "open", why);
        var node = points[point];
        if (RemainingSource?.Invoke(node) is not int remaining) return Refused(ctx, "open", "remaining-unverified");
        var current = op("gather-open");
        if (WorldSource?.Invoke(current, node, target) != true) return Refused(ctx, "open", "world-unverified");
        var snapshot = runs.ReadGathering(current, job, target, node.Territory);
        if (snapshot.Node is { } saved)
        {
            if (saved.Point != point || saved.Remaining > remaining) return Refused(ctx, "open", "node-conflict");
            remaining = saved.Remaining;
        }
        var v = new GatherVisit { Attempt = snapshot.Node?.Attempt ?? 0 };
        why = rules.Open(v, point, target, territory(), tool, remaining);
        if (why is not null) return Refused(ctx, "open", why);
        visit = v; visitHandler = handler; pending = null; currentAttempt = null;
        openedBy = current; openedJob = job; Journal = snapshot.Journal;
        say($"gather: open point {point} instance {target:x} ({job}, {remaining} uses)");
        return new
        {
            type = ResultType, ctx, op = "open", accepted = true, reason = (string?)null, point, instance = target, handler, attempt = v.Attempt, remaining, phase = v.Phase,
            members = node.Members.Where(x => !x.Hidden).Select(x => new { slot = x.Slot, gatherRow = x.GatherRow, item = x.Item, name = names.GetValueOrDefault((point, x.Slot), "") }).ToArray()
        };
    }

    private object Select(long ctx, long instance, int slot, int gatherRow)
    {
        if (visit is null) return Refused(ctx, "select", "no-visit");
        if (pending is not null) return Refused(ctx, "select", "attempt-pending", visit);
        var node = points[visit.Point];
        if (visit.Phase != "open" || visit.Instance != instance) return Refused(ctx, "select", "inactive-or-wrong-instance", visit);
        var member = node.Members.SingleOrDefault(x => x.Slot == slot);
        if (member is null || member.Hidden || member.GatherRow != gatherRow) return Refused(ctx, "select", "unavailable-member", visit);
        if (visit.Attempt == int.MaxValue) return Refused(ctx, "select", "attempt-limit", visit);
        var current = op("gather-select");
        if (Context(current, node, instance) is { } whyContext) return Refused(ctx, "select", whyContext, visit);
        var y = YieldSource?.Invoke(node, member, visit.Attempt + 1);
        if (y is null) return Refused(ctx, "select", "yield-unverified", visit);
        if (y.Quantity < 0 || y.Remaining < 0 || y.Remaining > visit.Remaining) return Refused(ctx, "select", "invalid-result", visit);
        var why = rules.Select(visit, instance, slot, gatherRow);
        if (why is not null) return Refused(ctx, "select", why, visit);
        currentAttempt = current;
        return Deliver(ctx, "select", member, y);
    }

    private object Retry(long ctx, long instance, int attempt)
    {
        if (visit is null || pending is null || visit.Instance != instance || visit.Attempt != attempt || visit.PendingSlot is not int slot)
            return Refused(ctx, "retry", "stale-result", visit);
        var node = points[visit.Point];
        if (Context(op("gather-retry"), node, instance) is { } why) return Refused(ctx, "retry", why, visit);
        return Deliver(ctx, "retry", node.Members.Single(x => x.Slot == slot), pending);
    }

    private string? Context(Operation current, GatherPoint point, long instance)
    {
        if (openedBy is null || current.OwnerId != openedBy.OwnerId || current.CharacterId != openedBy.CharacterId) return "character-changed";
        if (territory() != point.Territory || jobId() != openedJob) return "wrong-node-context";
        return WorldSource?.Invoke(current, point, instance) == true ? null : "world-unverified";
    }

    private object Deliver(long ctx, string name, GatherMember member, GatherYield y)
    {
        var v = visit!;
        // Resolve against the saved inventory under one lock. Retry retains the same operation and outcome.
        pending = y;
        var settlement = runs.SettleGathering(currentAttempt!, rules, new GatherSettlementRequest(openedJob, points[v.Point].Territory,
            v.Point, v.Instance, v.Attempt, v.Remaining, member.Slot, member.GatherRow, y.Quantity, y.Remaining));
        v.Remaining = settlement.Node.Remaining;
        v.PendingSlot = null;
        if (v.Remaining == 0) v.Phase = "depleted";
        if (settlement.Delivery != null) Journal.DiscoveredGatherRows.Add(member.GatherRow);
        var loot = settlement.Delivery is { } delivery ? Loot(delivery, settlement.Gil, member.Item, y.Quantity) : null;
        pending = null; currentAttempt = null;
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
        var v = visit; visit = null; pending = null; openedBy = null; currentAttempt = null;
        if (!string.IsNullOrWhiteSpace(reason)) say("gather: closed");
        return new { type = ResultType, ctx, op = "close", accepted = true, reason = (string?)null, point = v.Point, instance = v.Instance, phase = v.Phase };
    }

    private static object Loot(InventoryResult result, long gil, int item, int qty) => new
    {
        type = "inv-loot", source = "gather", bnpcName = 0, accepted = result.Accepted, reason = result.Reason,
        drops = result.Accepted ? new[] { new { item, qty } } : [],
        changed = result.Changed.Select(c => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary }).ToArray(),
        itemLevel = result.ItemLevel, gil
    };
}
