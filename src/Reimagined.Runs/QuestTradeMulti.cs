using System.Text.Json;

namespace Reimagined.Runs;

// E27-handover (WP-A of work/e26/specs/wp-handover-eobj.md): multi-NPC item hand-over. Switch OF_QUEST_TRADE_MULTI=1 (read on every call,
// never cached; also needs OF_QUEST_ALLOW_HANDOVER=1), default off. Data: data/original-client/quests/trade-multi.json (generator
// work/e26/tools/build_trade_multi.py). With the switch off nothing here changes a quest: QuestRules only branches when On is true, and the
// only off-state effect is the host's refusal "trade-multi-off" for the per-npc quests (66207, 65856), which exist only as trial files whose
// closed capability token hand-over-multi keeps them unreachable and unoffered. ENGINEERING CHECKS ONLY: nothing here was played in the client.
// Labels: event items are quest-variable nibbles (eventItemVars, client-lua-static); one item per NPC trade and every seed count are INFERRED.

/// <summary>One NPC of a trade step: the trade scene, the follow-up scene played on a confirmed trade, and the items it takes.</summary>
public sealed record TradeNpc(int Enpc, int TradeScene, int AfterScene, int PerTrade);

/// <summary>One trade step. Mode "per-npc": every listed NPC takes one trade, the step advances when <see cref="Need"/> NPCs are credited.
/// Mode "single": one report trade; it never advances (the reward scene's complete op ends the quest).</summary>
public sealed record TradeStep(int Seq, string Mode, string? Counter, int Need, string? ItemVar, IReadOnlyList<TradeNpc> Npcs)
{
    public bool PerNpc => Mode == "per-npc";
    public TradeNpc? Npc(long id) => Npcs.FirstOrDefault(n => n.Enpc == id);
}

/// <summary>An event-item nibble value written on entering <see cref="Seq"/> (an explicit count; a carry is written as its count).</summary>
public sealed record TradeSeed(int Seq, string Var, int Count);

public sealed record TradeRow(int QuestId, IReadOnlyList<TradeStep> Trades, IReadOnlyList<TradeSeed> Seeds)
{
    public TradeStep? At(int seq) => Trades.FirstOrDefault(t => t.Seq == seq);
    public bool HasPerNpc => Trades.Any(t => t.PerNpc);
    public bool Valid => QuestId>0 && Trades.Count>0 && Trades.DistinctBy(t=>t.Seq).Count()==Trades.Count &&
        Seeds.DistinctBy(s=>(s.Seq,s.Var)).Count()==Seeds.Count && Seeds.All(s=>s.Count is >=0 and <=15) &&
        Trades.All(t=>t.Need is >0 and <=15 && t.Need==t.Npcs.Count &&
            t.Npcs.DistinctBy(n=>n.Enpc).Count()==t.Need && t.Npcs.All(n=>n.Enpc>0 && n.PerTrade is >0 and <=15) &&
            (t.PerNpc ? t.Counter!=null && t.ItemVar!=null && t.Counter!=t.ItemVar &&
                Seeds.Any(s=>s.Seq==t.Seq && s.Var==t.ItemVar && s.Count==t.Npcs.Sum(n=>n.PerTrade))
                : t.Mode=="single" && t.Need==1));
}

/// <summary>data/original-client/quests/trade-multi.json, loaded by QuestCatalog.Load (the rows are attached to <see cref="QuestDef.Trade"/>).
/// File missing or unreadable = empty table (then no QuestDef has a row and every quest behaves as before).</summary>
public sealed class TradeTable(IReadOnlyDictionary<int, TradeRow> rows, string? path = null, string? issue = null)
{
    public const string FileName = "trade-multi.json";
    public const string RelativePath = "data/original-client/quests/trade-multi.json";
    public static readonly TradeTable Empty = new(new Dictionary<int, TradeRow>());
    public IReadOnlyDictionary<int, TradeRow> Rows { get; } = rows;
    public string? Path { get; } = path;
    public string? Issue { get; } = issue;
    public TradeRow? Find(int questId) => Rows.GetValueOrDefault(questId);

    /// <summary>The table file for a catalog loaded from <paramref name="playableJsonPath"/>: next to it, else the project copy found by walking
    /// up from that folder and then from the program folder. The E26-testplay host loads a merged copy under its state directory
    /// (QuestTrial.Resolve copies only quest-exp.json there), so the walk is what finds the project file in a trial run. Null when none exists.</summary>
    public static string? Discover(string playableJsonPath)
    {
        var dir = System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(playableJsonPath)) ?? ".";
        var next = System.IO.Path.Combine(dir, FileName);
        if (File.Exists(next)) return next;
        foreach (var start in new[] { dir, AppContext.BaseDirectory })
            for (var d = new DirectoryInfo(start); d is not null; d = d.Parent)
            {
                var p = System.IO.Path.Combine(d.FullName, RelativePath);
                if (File.Exists(p)) return p;
            }
        return null;
    }

    public static TradeTable Load(string? path)
    {
        if (path is null || !File.Exists(path)) return Empty;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var rows = new Dictionary<int, TradeRow>();
            static string? S(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;
            foreach (var q in doc.RootElement.GetProperty("quests").EnumerateArray())
            {
                var trades = q.GetProperty("trades").EnumerateArray().Select(t => new TradeStep(t.GetProperty("seq").GetInt32(), S(t, "mode") ?? "",
                    S(t, "counter"), t.GetProperty("need").GetInt32(), S(t, "itemVar"),
                    t.GetProperty("npcs").EnumerateArray().Select(n => new TradeNpc(n.GetProperty("enpc").GetInt32(), n.GetProperty("tradeScene").GetInt32(),
                        n.GetProperty("afterScene").GetInt32(), n.GetProperty("perTrade").GetInt32())).ToArray())).ToArray();
                var seeds = q.GetProperty("seeds").EnumerateArray().Select(s => new TradeSeed(s.GetProperty("seq").GetInt32(), S(s, "var") ?? "",
                    s.GetProperty("count").GetInt32())).ToArray();
                foreach (var name in trades.SelectMany(t => new[] { t.Counter, t.ItemVar }).Concat(seeds.Select(s => s.Var)))
                    if (name is not null && Array.IndexOf(QuestCatalog.CounterNames, name) < 0) throw new InvalidDataException("unknown counter " + name);
                var id = q.GetProperty("questId").GetInt32();
                var row = new TradeRow(id, trades, seeds);
                if (!row.Valid || !rows.TryAdd(id,row)) throw new InvalidDataException($"invalid or duplicate trade row {id}");
            }
            return new TradeTable(rows, path);
        }
        catch (Exception e) when (e is JsonException or InvalidDataException or InvalidOperationException or KeyNotFoundException or FormatException or IOException or UnauthorizedAccessException)
        {
            return new TradeTable(new Dictionary<int, TradeRow>(), path, e.GetType().Name + ": " + e.Message);
        }
    }
}

/// <summary>The rules of the trade trial (QuestRules calls these only when <see cref="On"/>).</summary>
public static class TradeMulti
{
    public const string Switch = "OF_QUEST_TRADE_MULTI";
    public const string HandOverSwitch = "OF_QUEST_ALLOW_HANDOVER";
    /// <summary>Closed capability token of the per-npc trial quests (in neither capability list; the front removes it in memory when on).</summary>
    public const string Capability = "hand-over-multi";

    /// <summary>Read on every call, never cached: both switches exactly "1".</summary>
    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1" && Environment.GetEnvironmentVariable(HandOverSwitch) == "1";

    /// <summary>A quest the legacy (early-completing) HandOver must never serve: it has a per-npc trade row.</summary>
    public static bool Handles(QuestDef q) => q.Capabilities.Contains(Capability) || q.Trade?.HasPerNpc == true;

    /// <summary>Per-NPC delivery (spec A-3.3). Refusals change nothing: not-a-hand-over-step, wrong-npc, already-credited, no-item.
    /// Accepted: the NPC is credited once (QuestProgress.Credited, key = ENpcBase id, never an EObj (base&lt;&lt;32)|instance key), the ToDo
    /// counter shows the NPCs credited, the item nibble goes down by the trade's count; a per-npc step advances only at the last NPC.</summary>
    internal static (bool Ok, string? Reason, QuestEntry? Entry) HandOverMulti(QuestDef q, QuestProgress p, int npc)
    {
        if (q.Trade?.At(p.Seq) is not { } row) return (false, "not-a-hand-over-step", null);
        if (Handles(q) && (q.Trade is not { Valid:true } table || table.QuestId!=q.Id ||
            table.At(p.Seq) is not { PerNpc:true } trade || q.Step(p.Seq) is not { Type:"deliver-item" } step ||
            step.TargetNpcs.Count!=trade.Need || !step.TargetNpcs.ToHashSet().SetEquals(trade.Npcs.Select(n=>n.Enpc))))
            return (false,"invalid-multi-trade",null);
        if (row.Npc(npc) is not { } n) return (false, "wrong-npc", null);
        if (p.Credited?.Contains(npc) == true) return (false, "already-credited", null);
        var have = row.ItemVar is { } iv ? p.Counters.GetValueOrDefault(iv) : n.PerTrade;
        if (have < n.PerTrade) return (false, "no-item", null);
        p.Credited ??= [];
        p.Credited.Add(npc);
        var credited = p.Credited.Count(k => row.Npc(k) is not null);
        if (row.Counter is { } c) p.Counters[c] = Math.Min(15, credited);
        if (row.ItemVar is { } v) p.Counters[v] = have - n.PerTrade;
        QuestVars.MarkTarget(q, p, npc);   // E28 quest-var-sync: the NPC's own nibble (OF_QUEST_VARS=1 only; no-op otherwise)
        if (row.PerNpc && credited >= row.Need) QuestRules.Advance(q, p);
        return (true, null, QuestRules.View(q.Id, p));
    }

    /// <summary>After InitCounters for the sequence just entered: the trade step's ToDo counter from 0 and the event-item seeds of that sequence.</summary>
    internal static void Seed(QuestDef q, QuestProgress p)
    {
        if (q.Trade is not { } t) return;
        if (t.At(p.Seq) is { Counter: { } c }) p.Counters[c] = 0;
        foreach (var s in t.Seeds.Where(s => s.Seq == p.Seq)) p.Counters[s.Var] = Math.Clamp(s.Count, 0, 15);
    }

    /// <summary>A single report trade that was not made yet blocks the complete op ("trade-first").</summary>
    internal static string? CompleteBlock(QuestDef q, QuestProgress p) =>
        q.Trade?.At(p.Seq) is { PerNpc: false } row && !(p.Credited?.Any(k => row.Npc(k) is not null) ?? false) ? "trade-first" : null;

    /// <summary>The trade NPCs credited on the quest's current step (front: tradeDone); empty when none or not active.</summary>
    public static int[] Done(QuestDef q, QuestProgress? p) =>
        p?.Credited?.Where(k => k is > 0 and <= int.MaxValue && q.Trade?.At(p.Seq)?.Npc(k) is not null).Select(k => (int)k).ToArray() ?? [];
}
