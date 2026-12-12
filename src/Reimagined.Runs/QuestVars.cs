using System.Text.Json;

namespace Reimagined.Runs;

// E28 quest-var-sync (work/e28/specs/quest-var-sync.md): per-target quest-variable nibbles, event-item nibble seeds and the per-target
// completion rule 8. Switch OF_QUEST_VARS=1 (read on every call, never cached), default off. Data: data/original-client/quests/quest-vars.json
// (generator tools/story/build_quest_vars.py). With the switch off nothing here changes a quest: every hook in ClientQuests.cs /
// QuestTradeMulti.cs returns before touching the progress, so the bytes are the ones of the code before (golden checks,
// tests/Reimagined.QuestVars.Checks). ENGINEERING CHECKS ONLY: nothing here was played in the client.
// Labels: the gates (which nibble a target's marker / event acceptance reads) are client-lua-static; "the server sets that nibble on credit",
// the item seeds, the repeat scenes and rule 8 are INFERRED.

public sealed record QvTarget(string Define, string Kind, int Id, string Var, int Threshold, int? RepeatScene, int TradeCount);
public sealed record QvTodo(int Index, string Var, int Max);
public sealed record QvItem(int EventItemId, string Var, int? Seed, int PerCredit);

/// <summary>One sequence of a quest's table row. Kind: per-target, mixed, shared, single, none. Status ok / refused (rule 3).</summary>
public sealed record QvSeq(int Seq, string Kind, string Status, IReadOnlyList<QvTarget> Targets, IReadOnlyList<QvTodo> Todo, IReadOnlyList<QvItem> Items)
{
    /// <summary>A sequence whose targets have their own nibbles (per-target / mixed) or share one counting nibble whose gate equals the number
    /// of targets (shared, hook 1 of work/e27/lanes/msq-b/FINAL/READY.md) and passed every collision check: the only rows that change credit
    /// and completion.</summary>
    public bool Actionable => Status == "ok" && Kind is "per-target" or "mixed" or "shared";
    public QvTarget? Target(long id) => Targets.FirstOrDefault(t => t.Id == id);
}

public sealed record QvQuest(int QuestId, bool IntroOwned, bool KeepSafe, IReadOnlyList<QvSeq> Seqs)
{
    public QvSeq? At(int seq) => Seqs.FirstOrDefault(s => s.Seq == seq);
}

/// <summary>data/original-client/quests/quest-vars.json, loaded by QuestCatalog.Load (rows attached to <see cref="QuestDef.Vars"/>).
/// Missing or unreadable file = empty table (then no quest has a row and every quest behaves as before).</summary>
public sealed class QuestVarTable(IReadOnlyDictionary<int, QvQuest> rows, string? path = null, string? issue = null)
{
    public const string FileName = "quest-vars.json";
    public const string RelativePath = "data/original-client/quests/quest-vars.json";
    public static readonly QuestVarTable Empty = new(new Dictionary<int, QvQuest>());
    public IReadOnlyDictionary<int, QvQuest> Rows { get; } = rows;
    public string? Path { get; } = path;
    public string? Issue { get; } = issue;
    public QvQuest? Find(int questId) => Rows.GetValueOrDefault(questId);

    /// <summary>Next to playable.json, else the project copy found by walking up (same rule as TradeTable.Discover, for trial copies).</summary>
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

    public static QuestVarTable Load(string? path)
    {
        if (path is null || !File.Exists(path)) return Empty;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var rows = new Dictionary<int, QvQuest>();
            static string S(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";
            static int I(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
            static int? N(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : null;
            static IEnumerable<JsonElement> A(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Array ? v.EnumerateArray() : [];
            static string Var(string name) => Array.IndexOf(QuestCatalog.CounterNames, name) >= 0 ? name : throw new InvalidDataException("unknown counter " + name);
            foreach (var q in doc.RootElement.GetProperty("quests").EnumerateArray())
            {
                var seqs = A(q, "seqs").Select(s => new QvSeq(I(s, "seq"), S(s, "kind"), S(s, "status"),
                    A(s, "targets").Select(t => new QvTarget(S(t, "define"), S(t, "kind"), I(t, "id"), Var(S(t, "var")), I(t, "threshold"), N(t, "repeatScene"), I(t, "tradeCount"))).ToArray(),
                    A(s, "todo").Select(t => new QvTodo(I(t, "index"), Var(S(t, "var")), I(t, "max"))).ToArray(),
                    A(s, "items").Select(t => new QvItem(I(t, "eventItemId"), Var(S(t, "var")), N(t, "seed"), I(t, "perCredit"))).ToArray())).ToArray();
                var id = I(q, "questId");
                rows[id] = new QvQuest(id, q.TryGetProperty("introOwned", out var io) && io.ValueKind == JsonValueKind.True,
                    q.TryGetProperty("keepSafe", out var ks) && ks.ValueKind == JsonValueKind.True, seqs);
            }
            return new QuestVarTable(rows, path);
        }
        catch (Exception e) when (e is JsonException or InvalidDataException or InvalidOperationException or KeyNotFoundException or FormatException)
        {
            return new QuestVarTable(new Dictionary<int, QvQuest>(), path, e.GetType().Name + ": " + e.Message);
        }
    }
}

/// <summary>The rules of the capability (ClientQuests.cs / QuestTradeMulti.cs call these; each returns at once while <see cref="On"/> is false).</summary>
public static class QuestVars
{
    public const string Switch = "OF_QUEST_VARS";
    /// <summary>all (default) = rule 8: a per-target sequence advances when every gate is set; first = the earlier rule (advance as before).</summary>
    public const string CompleteSwitch = "OF_QUEST_VARS_COMPLETE";
    /// <summary>table (default) = write the table's event-item seeds; off = only trade-multi / intro seeds (as before).</summary>
    public const string SeedSwitch = "OF_QUEST_VARS_SEED";
    /// <summary>clear (default) = every nibble cleared on a sequence change (as before); keep = REFERENCE Sapphire-style carry, only for keepSafe quests.</summary>
    public const string AdvanceSwitch = "OF_QUEST_VARS_ADVANCE";
    /// <summary>Front only (read here for the start line): scene (default) = repeat scene on a credited target; silent = finish at once.</summary>
    public const string RetalkSwitch = "OF_QUEST_VARS_RETALK";
    public const string Capability = "quest-var-sync";
    public static readonly string[] Switches = [Switch, CompleteSwitch, SeedSwitch, AdvanceSwitch, RetalkSwitch];

    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1";
    public static bool CompleteAll => Environment.GetEnvironmentVariable(CompleteSwitch) != "first";
    public static bool SeedOn => Environment.GetEnvironmentVariable(SeedSwitch) != "off";
    public static bool Keep => Environment.GetEnvironmentVariable(AdvanceSwitch) == "keep";

    /// <summary>The quest's row while the switch is on; null for intro-owned quests while OF_QUEST_INTRO=1 (IntroTour writes those nibbles).</summary>
    public static QvQuest? Row(QuestDef q) => On && q.Vars is { } v && !(v.IntroOwned && Environment.GetEnvironmentVariable("OF_QUEST_INTRO") == "1") ? v : null;

    /// <summary>The actionable row of <paramref name="seq"/> (per-target / mixed, collision checks passed), else null.</summary>
    public static QvSeq? Actionable(QuestDef q, int seq) => Row(q)?.At(seq) is { Actionable: true } s && Collision(q, s) is null ? s : null;

    /// <summary>Rule 3 again at run time (the generator already refused these; a hand-edited or synthetic row is caught here): a target gate that
    /// is also a kill counter, the sheet ToDo counter of a qty &gt; 1 step, an event-item nibble or a ToDo counter of the same sequence, two
    /// targets of a per-target row on one nibble, or a target that is not one of the step's targets. Null = no collision.</summary>
    public static string? Collision(QuestDef q, QvSeq row)
    {
        var st = q.Step(row.Seq);
        if (st is null) return "no-step";
        var owned = st.Kills.Where(k => k.Counter != "").Select(k => k.Counter).ToHashSet();
        if (st.Qty > 1 && st.TodoCounter is { } tc) owned.Add(tc);
        var gates = row.Targets.Select(t => t.Var).ToArray();
        foreach (var t in row.Targets)
        {
            if (owned.Contains(t.Var)) return $"gate {t.Var} of {t.Id} is a kill / sheet ToDo counter";
            if (row.Items.Any(i => i.Var == t.Var)) return $"gate {t.Var} of {t.Id} is an event-item nibble";
            if (row.Todo.Any(d => d.Max > 0 && d.Var == t.Var && !(row.Kind == "shared" && d.Max == t.Threshold))) return $"gate {t.Var} of {t.Id} is a ToDo counter";
            if (!st.TargetNpcs.Contains(t.Id) && !st.TargetEobjs.Contains(t.Id)) return $"target {t.Id} is not a target of seq {row.Seq}";
        }
        if (row.Kind == "per-target" && gates.Distinct().Count() != gates.Length) return "two targets share a nibble in a per-target row";
        if (row.Kind == "shared" && (gates.Distinct().Count() != 1 || row.Targets.Any(t => t.Threshold != row.Targets.Count))) return "a shared row needs one nibble whose gate is the number of targets";
        return null;
    }

    /// <summary>Rule 8 applies: the switch is on, completion is "all" and the sequence has an actionable row.</summary>
    public static QvSeq? Rule8(QuestDef q, int seq) => CompleteAll ? Actionable(q, seq) : null;

    /// <summary>The target id of a credit key: an EObj key (base &lt;&lt; 32) | instance gives the base, anything else is the id itself.</summary>
    public static long IdOf(long key) => key > uint.MaxValue ? key >> 32 : key;

    /// <summary>After an accepted, distinct credit of <paramref name="key"/>: the target's nibble rises by one up to its gate threshold, every Lua
    /// ToDo counter (max &gt; 0, not a gate) shows the distinct targets credited (capped at max), rule 5b items rise by their perCredit.</summary>
    internal static void MarkTarget(QuestDef q, QuestProgress p, long key)
    {
        if (Actionable(q, p.Seq) is not { } row || row.Target(IdOf(key)) is not { } t) return;
        p.Counters[t.Var] = Math.Min(Math.Min(15, t.Threshold), p.Counters.GetValueOrDefault(t.Var) + 1);
        var credited = p.Credited?.Count(k => row.Target(IdOf(k)) is not null) ?? 1;
        var gates = row.Targets.Select(x => x.Var).ToHashSet();
        foreach (var td in row.Todo.Where(td => td.Max > 0 && !gates.Contains(td.Var)))
            p.Counters[td.Var] = Math.Min(Math.Min(15, td.Max), Math.Max(p.Counters.GetValueOrDefault(td.Var), credited));
        foreach (var it in row.Items.Where(i => i.PerCredit > 0))
            p.Counters[it.Var] = Math.Min(15, p.Counters.GetValueOrDefault(it.Var) + it.PerCredit);
    }

    /// <summary>A legacy hand-over credited <paramref name="npc"/> on a rule-8 sequence: its trade count leaves the only seeded item nibble.</summary>
    internal static void TakeItems(QvSeq row, QuestProgress p, long npc)
    {
        if (row.Target(npc) is not { TradeCount: > 0 } t) return;
        var seeded = row.Items.Where(i => i.Seed is not null).ToArray();
        if (seeded.Length == 1 && p.Counters.ContainsKey(seeded[0].Var)) p.Counters[seeded[0].Var] = Math.Max(0, p.Counters[seeded[0].Var] - t.TradeCount);
    }

    /// <summary>Rule 8: every gate of the sequence is satisfied and every Lua ToDo counter with a maximum is full.</summary>
    public static bool StepDone(QvSeq row, QuestProgress p) =>
        row.Targets.All(t => p.Counters.GetValueOrDefault(t.Var) >= t.Threshold) && row.Todo.Where(t => t.Max > 0).All(t => p.Counters.GetValueOrDefault(t.Var) >= t.Max);

    /// <summary>After InitCounters (and TradeMulti.Seed) for the sequence just entered: the Lua ToDo counters of an actionable row from 0
    /// (rule 7) and the table's event-item seeds (rule 5) that nothing else wrote. Quests with a trade-multi row keep that row's seeds only.</summary>
    internal static void Seed(QuestDef q, QuestProgress p)
    {
        if (Row(q)?.At(p.Seq) is not { } row) return;
        if (row.Actionable)
        {
            var gates = row.Targets.Select(x => x.Var).ToHashSet();
            foreach (var td in row.Todo.Where(td => td.Max > 0 && !gates.Contains(td.Var))) p.Counters.TryAdd(td.Var, 0);
        }
        if (!SeedOn || q.Trade is not null) return;
        foreach (var it in row.Items.Where(i => i.Seed is not null)) p.Counters.TryAdd(it.Var, Math.Clamp(it.Seed!.Value, 0, 15));
    }

    /// <summary>OF_QUEST_VARS_ADVANCE=keep (REFERENCE Sapphire setSeq without a clear): the previous nibbles the new sequence did not write are
    /// put back, only for quests whose nibbles never change meaning across sequences (keepSafe); every other quest keeps the clear.</summary>
    internal static void KeepAfterAdvance(QuestDef q, QuestProgress p, IReadOnlyDictionary<string, int> before)
    {
        if (!Keep || Row(q) is not { KeepSafe: true }) return;
        foreach (var (k, v) in before) p.Counters.TryAdd(k, v);
    }
}
