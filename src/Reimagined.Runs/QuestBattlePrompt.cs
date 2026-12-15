using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E28 qb-entry-ct9003 (work/e28/specs/qb-entry-ct9003.md; switch OF_QB_PROMPT=1, default off): the rules-host half of the capability token
/// "quest-battle". The front answers the prompt's ClientTrigger 9003 (work/original-client-run/qb_prompt.py); after Yes the solo instanced battle
/// is the instance host's (OF_QUEST_BATTLE=instance, OF_DUTY=1). The token counts as served only while all three switches are on
/// (<see cref="On"/>), and per quest only when its battle in data/original-client/quest-battles/instance-bindings.json passes the instance host's
/// enemy gate and is not marked <c>waive: false</c> (<see cref="BattleTable.Served"/>). The front applies the same rule to the same file
/// (qb_prompt.quest_served); the parity is checked by tests/Reimagined.StationTrial.Checks. ENGINEERING CHECK ONLY.
/// </summary>
public static class QuestBattlePrompt
{
    public static IReadOnlySet<string> ParseWire(string? wire) =>
        (wire ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).Select(t => t.ToLowerInvariant()).ToHashSet(StringComparer.Ordinal);

    public const string Capability = "quest-battle";
    public const string Switch = "OF_QB_PROMPT";
    public const string WireSwitch = "OF_QB_PROMPT_WIRE";

    /// <summary>OF_QB_PROMPT=1 and OF_QUEST_BATTLE=instance and OF_DUTY=1 (read on every call, never cached).</summary>
    public static bool On => Environment.GetEnvironmentVariable(Switch) == "1"
        && (Environment.GetEnvironmentVariable("OF_QUEST_BATTLE") ?? "").Trim().ToLowerInvariant() == "instance"
        && Environment.GetEnvironmentVariable("OF_DUTY") == "1";

    /// <summary>OF_QB_BIND=strict: a data-level bound enemy row (bindingLevel "data", client nameplate check OPEN) counts as unbound (E28 build-2).</summary>
    public static bool StrictBind => (Environment.GetEnvironmentVariable("OF_QB_BIND") ?? "").Trim().Equals("strict", StringComparison.OrdinalIgnoreCase);

    /// <summary>The test token names=candidate of OF_QB_WIRE (the same variable the instance host reads).</summary>
    public static bool CandidateNames => (Environment.GetEnvironmentVariable("OF_QB_WIRE") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
        .Any(t => t.Equals("names=candidate", StringComparison.OrdinalIgnoreCase));

    /// <summary>instance-bindings.json next to the quests folder of a playable.json (null when absent).</summary>
    public static string? Discover(string playableJsonPath)
    {
        var dir = Path.GetDirectoryName(Path.GetFullPath(playableJsonPath));
        if (dir is null) return null;
        var p = Path.GetFullPath(Path.Combine(dir, "..", "quest-battles", "instance-bindings.json"));
        return File.Exists(p) ? p : null;
    }

    // The catalog and the instance host must load the same optional placements at startup.
    public static IEnumerable<JsonElement> Rows(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var rows = doc.RootElement.GetProperty("battles");
        foreach (var row in rows.EnumerateArray()) yield return row;
        if (Path.GetFileName(path) != "instance-bindings.json") yield break;
        foreach (var (qb, quest) in new[] { (11,65981), (12,65983), (14,65697), (24,65950), (35,66079), (36,66080), (39,65872), (44,66196), (60,66448), (61,66477), (62,66519), (63,66540), (64,66541), (65,66057), (86,66503), (5061,70058) })
        {
            if (Environment.GetEnvironmentVariable($"OF_QB{qb}") != "1" ||
                (qb is 11 or 35 or 63 or 65 or 86 && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ") != "1") ||
                rows.EnumerateArray().Any(b => b.GetProperty("questId").GetInt32() == quest)) continue;
            var extra = Path.Combine(Path.GetDirectoryName(path) ?? "", $"instance-qb{qb}.json");
            if (!File.Exists(extra)) continue;
            using var trial = JsonDocument.Parse(File.ReadAllBytes(extra));
            var entries = trial.RootElement.GetProperty("battles");
            if (entries.GetArrayLength() == 1 && entries[0].GetProperty("questId").GetInt32() == quest &&
                entries[0].GetProperty("questBattleId").GetInt32() == qb) yield return entries[0];
        }
    }

    /// <summary>One battle's gate facts: waive flag, every enemy bound, every enemy with a candidate id and name.</summary>
    public sealed record BattleGate(int QuestId, int QuestBattleId, bool Waive, bool AllBoundAnyLevel, bool AllBoundStrict, bool AllCandidate)
    {
        /// <summary>Every enemy bound for the gate now (OF_QB_BIND=strict: data-level rows do not count).</summary>
        public bool AllBound => StrictBind ? AllBoundStrict : AllBoundAnyLevel;
    }

    public sealed class BattleTable(IReadOnlyDictionary<int, BattleGate> byQuest)
    {
        public static readonly BattleTable Empty = new(new Dictionary<int, BattleGate>());
        public IReadOnlyDictionary<int, BattleGate> ByQuest => byQuest;

        /// <summary>The quest's battle can be served now: <see cref="On"/>, listed, not waive:false, every enemy bound (or names=candidate and every
        /// enemy a candidate). The measurement token noenemies never makes a quest playable.</summary>
        public bool Served(int questId) => On && byQuest.TryGetValue(questId, out var g) && g.Waive && (g.AllBound || (CandidateNames && g.AllCandidate));

        public IReadOnlyList<int> ServedQuests() => byQuest.Keys.Where(Served).Order().ToArray();

        public static BattleTable Load(string? path)
        {
            if (path is null || !File.Exists(path)) return Empty;
            var d = new Dictionary<int, BattleGate>();
            foreach (var b in Rows(path))
            {
                static int N(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
                var enemies = b.TryGetProperty("enemies", out var en) && en.ValueKind == JsonValueKind.Array ? en.EnumerateArray().ToArray() : [];
                var bound = enemies.Length > 0 && enemies.All(e => e.TryGetProperty("status", out var s) && s.GetString() == "bound" && N(e, "bnpcNameId") > 0);
                var strict = bound && enemies.All(e => !(e.TryGetProperty("bindingLevel", out var bl) && bl.ValueKind == JsonValueKind.String && bl.GetString() == "data"));
                var cand = enemies.Length > 0 && enemies.All(e => e.TryGetProperty("candidate", out var c) && c.ValueKind == JsonValueKind.Object && N(c, "bnpcNameId") > 0
                    && c.TryGetProperty("name", out var nm) && nm.ValueKind == JsonValueKind.String && !string.IsNullOrEmpty(nm.GetString()));
                var waive = !(b.TryGetProperty("waive", out var w) && w.ValueKind == JsonValueKind.False);
                d[N(b, "questId")] = new BattleGate(N(b, "questId"), N(b, "questBattleId"), waive, bound, strict, cand);
            }
            return new BattleTable(d);
        }
    }
}
