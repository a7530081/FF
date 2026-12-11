using System.Text.Json;

namespace Reimagined.Runs;

// Rules-side quest log of the original-client route (docs/original-client-event-packets.md section 5, work/lane-events/PATCH.md).
// Data: data/original-client/quests/playable.json (work/lane-events/tools/build_playable.py from docs/original-client-quests.md records).
// Everything here is an engineering model: no quest was played in the client. Evidence tiers: client-sheet = TC sheet, REFERENCE = emulator
// source, implementation_choice = no source (named IC-Qxxx-n).

/// <summary>One kill target of a step (BNpcName verbatim from the TC sheet; the binding is INFERRED in the quest data).</summary>
public sealed record QuestKillDef(int BNpcNameId, string Name, int Qty, string Counter);

/// <summary>One sequence of a quest (0 accept, N, 255 report).</summary>
public sealed record QuestStepDef(int Seq, string Type, IReadOnlyList<int> TargetNpcs, IReadOnlyList<QuestKillDef> Kills);

public sealed record QuestRewardItemDef(int ItemId, int Count);

public sealed record QuestRewardDef(long Gil, int ExpFactor, IReadOnlyList<QuestRewardItemDef> Items, IReadOnlyList<QuestRewardItemDef> OptionalItems);

public sealed record QuestDef(int Id, string Name, int Level, string CategoryName, int StartClassJobId, IReadOnlyList<int> Previous, string PreviousJoin,
    int IssuerNpc, int ReceiverNpc, IReadOnlyList<QuestStepDef> Steps, QuestRewardDef Rewards)
{
    public QuestStepDef? Step(int seq) => Steps.FirstOrDefault(s => s.Seq == seq);

    /// <summary>The sequence after <paramref name="seq"/> in the sheet order (255 last); null at the end.</summary>
    public int? NextSeq(int seq)
    {
        var i = Steps.ToList().FindIndex(s => s.Seq == seq);
        return i >= 0 && i + 1 < Steps.Count ? Steps[i + 1].Seq : null;
    }
}

public sealed class QuestCatalog
{
    private readonly Dictionary<int, QuestDef> quests;
    private readonly Dictionary<int, HashSet<int>> aliases;
    public IReadOnlyDictionary<int, QuestDef> Quests => quests;
    /// <summary>Sibling variants satisfy each other's prerequisites (implementation_choice IC-QUEST-ALIAS: same name and issuer, one is the start-class variant).</summary>
    public IReadOnlyDictionary<int, HashSet<int>> Aliases => aliases;
    /// <summary>ClassJob ids by abbreviation (standard numbering; THM 7 is sheet-checked in E1, the rest INFERRED for TC).</summary>
    public static readonly IReadOnlyDictionary<string, int> ClassJobIds = new Dictionary<string, int>
    { ["GLA"] = 1, ["PGL"] = 2, ["MRD"] = 3, ["LNC"] = 4, ["ARC"] = 5, ["CNJ"] = 6, ["THM"] = 7, ["PLD"] = 19, ["MNK"] = 20, ["WAR"] = 21, ["DRG"] = 22,
      ["BRD"] = 23, ["WHM"] = 24, ["BLM"] = 25, ["ACN"] = 26, ["SMN"] = 27, ["SCH"] = 28, ["ROG"] = 29, ["NIN"] = 30 };
    /// <summary>The 12 counter names of the six variable bytes, low nibble first (REFERENCE Sapphire Common.h QuestData.b).</summary>
    public static readonly string[] CounterNames = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"];

    public QuestCatalog(IEnumerable<QuestDef> defs, IDictionary<int, HashSet<int>> aliasMap)
    {
        quests = defs.ToDictionary(q => q.Id);
        aliases = new Dictionary<int, HashSet<int>>(aliasMap);
    }

    public QuestDef? Find(int id) => quests.GetValueOrDefault(id);

    public static QuestCatalog Load(string playableJsonPath)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(playableJsonPath));
        var root = doc.RootElement;
        var defs = new List<QuestDef>();
        foreach (var q in root.GetProperty("quests").EnumerateArray())
        {
            var req = q.GetProperty("requirements");
            var steps = new List<QuestStepDef>();
            foreach (var s in q.GetProperty("steps").EnumerateArray())
            {
                var targets = s.GetProperty("targetEnpc").EnumerateArray().Select(t => t.GetProperty("enpcBaseId").GetInt32()).ToList();
                var kills = s.GetProperty("kills").EnumerateArray().Select(k =>
                    new QuestKillDef(k.GetProperty("bnpcNameId").GetInt32(), k.GetProperty("name").GetString() ?? "", k.GetProperty("qty").GetInt32(),
                        k.GetProperty("counter").GetString() ?? throw new InvalidDataException("kill without counter"))).ToList();
                foreach (var k in kills)
                    if (Array.IndexOf(CounterNames, k.Counter) < 0) throw new InvalidDataException($"quest {q.GetProperty("questId").GetInt32()}: unmapped counter {k.Counter}");
                steps.Add(new QuestStepDef(s.GetProperty("seq").GetInt32(), s.GetProperty("type").GetString() ?? "", targets, kills));
            }
            var rw = q.GetProperty("rewards");
            QuestRewardItemDef[] Items(string n) => rw.GetProperty(n).EnumerateArray().Select(i => new QuestRewardItemDef(i.GetProperty("itemId").GetInt32(), i.GetProperty("count").GetInt32())).ToArray();
            defs.Add(new QuestDef(q.GetProperty("questId").GetInt32(), q.GetProperty("name").GetString() ?? "", q.GetProperty("level").GetInt32(),
                req.GetProperty("categoryName").GetString() ?? "", req.TryGetProperty("startClassJobId", out var sc) && sc.ValueKind == JsonValueKind.Number ? sc.GetInt32() : 0,
                req.GetProperty("previous").EnumerateArray().Select(p => p.GetInt32()).ToArray(), req.GetProperty("previousJoin").GetString() ?? "all",
                q.GetProperty("issuer").GetProperty("enpcBaseId").GetInt32(), q.GetProperty("receiver").GetProperty("enpcBaseId").GetInt32(), steps,
                new QuestRewardDef(rw.GetProperty("gil").GetInt64(), rw.GetProperty("expFactor").GetInt32(), Items("items"), Items("optionalItems"))));
        }
        var alias = new Dictionary<int, HashSet<int>>();
        if (root.TryGetProperty("aliases", out var a))
            foreach (var p in a.EnumerateObject()) alias[int.Parse(p.Name)] = p.Value.EnumerateArray().Select(x => x.GetInt32()).ToHashSet();
        return new QuestCatalog(defs, alias);
    }
}

/// <summary>An accepted quest: slot in the client's 30-entry work area, sequence and the counters by nibble name.</summary>
public sealed class QuestProgress
{
    public int Slot { get; set; }
    public int Seq { get; set; }
    public int Flags { get; set; }
    public int AcceptJob { get; set; }
    public SortedDictionary<string, int> Counters { get; set; } = new(StringComparer.Ordinal);

    /// <summary>The six variable bytes (+0xa..+0xf of the QuestWork entry): twelve 4-bit counters, low nibble first.</summary>
    public int[] VarBytes()
    {
        var b = new int[6];
        foreach (var (name, v) in Counters)
        {
            var i = Array.IndexOf(QuestCatalog.CounterNames, name);
            if (i < 0 || v is < 0 or > 15) throw new InvalidDataException($"counter {name}={v}");
            b[i / 2] |= (v & 0xF) << (4 * (i % 2));
        }
        return b;
    }
}

/// <summary>Per character quest state of the original-client route. Persisted on the career (State.cs hunk in PATCH.md).</summary>
public sealed class ClientQuestLog
{
    public const int Slots = 30;
    public SortedDictionary<int, QuestProgress> Active { get; set; } = new();
    public SortedSet<int> Completed { get; set; } = [];
    /// <summary>Attuned aetheryte ids (Aetheryte sheet rows).</summary>
    public SortedSet<int> Attuned { get; set; } = [];

    public int FreeSlot()
    {
        var used = Active.Values.Select(a => a.Slot).ToHashSet();
        for (var i = 0; i < Slots; i++) if (!used.Contains(i)) return i;
        return -1;
    }
}

/// <summary>JSON-safe views (the save store round-trips operation results through JSON).</summary>
public sealed record QuestEntry(int Slot, int Quest, int Seq, int Flags, int AcceptJob, int[] Vars, SortedDictionary<string, int> Counters);
public sealed record QuestRewardOutcome(long Exp, long Gil, List<QuestRewardItemDef> Items, List<SlotChange> Changed, long GilAfter, List<string> Notes);
public sealed record QuestOutcome(string Op, int QuestId, bool Accepted, string? Reason, QuestEntry? Entry, bool Cleared, bool CompleteFlag,
    QuestRewardOutcome? Reward, List<QuestEntry> Updated, int Slot = -1);
public sealed record QuestSnapshot(List<QuestEntry> Active, List<int> Completed, List<int> Attuned, int Level, string Job, int JobId);

/// <summary>Pure rules over the log (no persistence): availability, accept, talk, kill credit, completion checks.</summary>
public sealed class QuestRules(QuestCatalog catalog)
{
    public QuestCatalog Catalog { get; } = catalog;

    public static QuestEntry View(int questId, QuestProgress p) => new(p.Slot, questId, p.Seq, p.Flags, p.AcceptJob, p.VarBytes(), new(p.Counters));

    private bool Done(ClientQuestLog log, int id) =>
        log.Completed.Contains(id) || (Catalog.Aliases.TryGetValue(id, out var al) && al.Any(log.Completed.Contains));

    /// <summary>Why the quest cannot be accepted now (null: it can). Level and class use the selected job; categories are the TC ClassJobCategory names.</summary>
    public string? AcceptBlock(ClientQuestLog log, QuestDef q, string jobAbbr, int level, int originalClassJobId)
    {
        if (log.Completed.Contains(q.Id)) return "already-completed";
        if (log.Active.ContainsKey(q.Id)) return "already-active";
        if (level < q.Level) return "level";
        if (q.Previous.Count > 0)
        {
            var met = q.Previous.Select(p => Done(log, p)).ToList();
            if (q.PreviousJoin == "any" ? !met.Any(x => x) : !met.All(x => x)) return "prerequisite";
        }
        if (q.StartClassJobId != 0 && q.StartClassJobId != originalClassJobId) return "class";    // a start-class variant belongs to that start class
        if (q.CategoryName == "咒術士" && jobAbbr is not ("THM" or "BLM")) return "class";
        if (log.FreeSlot() < 0) return "quest-log-full";
        return null;
    }

    public (QuestProgress Progress, QuestEntry Entry) Accept(ClientQuestLog log, QuestDef q, int acceptJob)
    {
        var next = q.NextSeq(0) ?? 255;
        var p = new QuestProgress { Slot = log.FreeSlot(), Seq = next, AcceptJob = acceptJob };
        InitCounters(q, p);
        log.Active[q.Id] = p;
        return (p, View(q.Id, p));
    }

    private static void InitCounters(QuestDef q, QuestProgress p)
    {
        p.Counters.Clear();
        if (q.Step(p.Seq) is { } st) foreach (var k in st.Kills) p.Counters[k.Counter] = 0;
    }

    private static bool KillStepDone(QuestStepDef st, QuestProgress p) => st.Kills.Count > 0 && st.Kills.All(k => p.Counters.GetValueOrDefault(k.Counter) >= k.Qty);

    /// <summary>Talk objective: the NPC must be a target of the current talk step. Advances to the next sequence.</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) Talk(ClientQuestLog log, QuestDef q, int npc)
    {
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        var st = q.Step(p.Seq);
        if (st is null || st.Type != "talk") return (false, "not-a-talk-step", null);
        if (!st.TargetNpcs.Contains(npc)) return (false, "wrong-npc", null);
        p.Seq = q.NextSeq(p.Seq) ?? 255;
        InitCounters(q, p);
        return (true, null, View(q.Id, p));
    }

    /// <summary>Credit one defeat of BNpcName <paramref name="bnpcNameId"/> to every active quest whose current step lists it. Counters stop at the
    /// step's quantity; when every target of the step is full the sequence advances. IC-Q-KILL-1 (implementation_choice): every defeat the
    /// player takes part in counts; the sheet only gives quantities.</summary>
    public List<(int QuestId, QuestEntry Entry, bool Advanced)> Kill(ClientQuestLog log, int bnpcNameId)
    {
        var res = new List<(int, QuestEntry, bool)>();
        foreach (var (qid, p) in log.Active)
        {
            if (Catalog.Find(qid) is not { } q || q.Step(p.Seq) is not { } st) continue;
            var changed = false;
            foreach (var k in st.Kills.Where(k => k.BNpcNameId == bnpcNameId))
            {
                var cur = p.Counters.GetValueOrDefault(k.Counter);
                if (cur >= k.Qty) continue;
                p.Counters[k.Counter] = cur + 1;
                changed = true;
            }
            if (!changed) continue;
            var advanced = false;
            if (KillStepDone(st, p)) { p.Seq = q.NextSeq(p.Seq) ?? 255; InitCounters(q, p); advanced = true; }
            res.Add((qid, View(qid, p), advanced));
        }
        return res;
    }

    /// <summary>Turn-in check: the quest is at its report sequence and the NPC is a target of that step.</summary>
    public string? CompleteBlock(ClientQuestLog log, QuestDef q, int npc)
    {
        if (!log.Active.TryGetValue(q.Id, out var p)) return "not-active";
        var st = q.Step(p.Seq);
        if (st is null || st.Type != "report") return "not-ready";
        if (!st.TargetNpcs.Contains(npc)) return "wrong-npc";
        return null;
    }
}
