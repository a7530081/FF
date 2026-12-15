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

    // Keep the shared waiver closed. Both a named trial and the paired scene/quest data are required.
    public static bool CookieTrial => On && !StrictBind && TradeMulti.On && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_QB18_TRIAL")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("65856") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    private static bool CaptainTrial => !StrictBind && Environment.GetEnvironmentVariable("OF_QB39")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("65872") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    private static bool CaptainData(JsonElement b)
    {
        try
        {
            int N(string key)=>b.GetProperty(key).GetInt32();
            if ((N("questBattleId"),N("hostTerritoryId"),N("territoryTypeId"),N("cfc"),N("levelSync"))!=(39,140,273,337,18) ||
                (N("promptSeq"),N("battleSeq"),N("promptScene"),N("requestKind"))!=(1,1,2,10) ||
                b.GetProperty("promptActors").GetArrayLength()!=1 ||
                b.GetProperty("promptActors")[0].GetProperty("kind").GetString()!="npc" ||
                b.GetProperty("promptActors")[0].GetProperty("id").GetInt32()!=1003816) return false;
            var ally=b.GetProperty("scriptAllies").EnumerateArray().Single();
            if (ally.GetProperty("param").GetString()!="INIT_P_POP_01" || ally.GetProperty("levelRow").GetInt32()!=4093947 || ally.GetProperty("bnpcBaseId").GetInt32()!=953 ||
                ally.GetProperty("bnpcNameId").GetInt32()!=1378 || ally.GetProperty("wave").GetInt32()!=1) return false;
            string[] order=["INIT_POP_01","INIT_POP_02","INIT_POP_03","INIT_POP_04"];
            var actors=b.GetProperty("enemies").EnumerateArray().ToDictionary(e=>e.GetProperty("param").GetString()!);
            return actors.Keys.SequenceEqual(order) && b.GetProperty("scriptWaves").EnumerateArray()
                .Select(w=>w.EnumerateArray().Single().GetString()).SequenceEqual(order) &&
                order.Select(k=>actors[k]).Select(e=>(e.GetProperty("levelRow").GetInt32(),
                    e.GetProperty("bnpcBaseId").GetInt32(),e.GetProperty("bnpcNameId").GetInt32()))
                    .SequenceEqual([(4093955,954,1381),(4093957,955,1380),(4093961,956,1277),(4093962,956,1277)]);
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or ArgumentException or FormatException)
        { return false; }
    }

    private static bool CookieData(string path)
    {
        var folder=Path.Combine(Path.GetDirectoryName(path)??"", "..","quests","trial");
        try
        {
            using var quest=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder,"65856.json")));
            using var scenes=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder,"scenes","65856.json")));
            var q=quest.RootElement;
            var s=scenes.RootElement;
            if (q.GetProperty("questId").GetInt32()!=65856 || s.GetProperty("questId").GetInt32()!=65856 ||
                q.GetProperty("trial").GetProperty("cookieBattle").GetInt32()!=18 ||
                s.GetProperty("override").GetProperty("cookieBattle").GetInt32()!=18 ||
                !q.GetProperty("requirements").GetProperty("previous").EnumerateArray().Select(v=>v.GetInt32()).SequenceEqual([65843]) ||
                !q.GetProperty("capabilities").EnumerateArray().Select(v=>v.GetString()).SequenceEqual(["hand-over","quest-battle","hand-over-multi"])) return false;
            var steps=q.GetProperty("steps").EnumerateArray().ToDictionary(x=>x.GetProperty("seq").GetInt32());
            if (!steps.Keys.SequenceEqual([0,1,2,3,4,5,6,255]) || steps[5].GetProperty("questBattleId").GetInt32()!=18) return false;
            foreach (var (seq,npc,scene) in new[]{(0,1001578,0),(1,1002947,2),(2,1002948,3),(2,1002949,6),(2,1002950,9),
                (2,1002951,12),(3,1002947,16),(4,1002955,17),(6,1002947,27),(255,1001353,28)})
            {
                var rule=steps[seq].GetProperty("interactions").EnumerateArray().Single(t=>t.GetProperty("actorId").GetInt32()==npc);
                var it=s.GetProperty("interactions").EnumerateArray().Single(t=>t.GetProperty("sequence").GetInt32()==seq &&
                    t.GetProperty("actor").GetProperty("id").GetInt32()==npc);
                int[] expected=seq is 0 or 2 ? [scene,scene+1] : [scene];
                if (!steps[seq].GetProperty("targetEnpc").EnumerateArray().Any(t=>t.GetProperty("enpcBaseId").GetInt32()==npc) ||
                    rule.GetProperty("headScene").GetInt32()!=scene || it.GetProperty("headScene").GetInt32()!=scene ||
                    !it.GetProperty("playPlan").EnumerateArray().Select(p=>p.GetProperty("scene").GetInt32()).SequenceEqual(expected) ||
                    !it.GetProperty("scenes").EnumerateArray().Select(p=>p.GetProperty("scene").GetInt32()).SequenceEqual(expected))
                    return false;
                var qb=it.GetProperty("scenes")[0].TryGetProperty("startsQuestBattle",out var start) &&
                    start.ValueKind==JsonValueKind.Object ? start.GetProperty("questBattleId").GetInt32() : 0;
                if (qb!=(seq==4?18:0)) return false;
                if (seq==2)
                {
                    var item=it.GetProperty("tradeItems").EnumerateArray().Single();
                    if (item.GetProperty("eventItemId").GetInt32()!=2000239 ||
                        item.TryGetProperty("count",out var count) && count.GetInt32()!=1) return false;
                }
            }
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or InvalidOperationException
            or KeyNotFoundException or FormatException or ArgumentException) { return false; }
    }

    public sealed class BattleTable(IReadOnlyDictionary<int, BattleGate> byQuest)
    {
        public static readonly BattleTable Empty = new(new Dictionary<int, BattleGate>());
        public IReadOnlyDictionary<int, BattleGate> ByQuest => byQuest;

        /// <summary>The quest's battle can be served now: <see cref="On"/>, listed, not waive:false, every enemy bound (or names=candidate and every
        /// enemy a candidate). The measurement token noenemies never makes a quest playable.</summary>
        private bool CookieReady { get; init; }
        public bool Served(int questId) => On && byQuest.TryGetValue(questId, out var g) &&
            (questId==65856 ? CookieReady && CookieTrial && g.QuestBattleId==18 && g.AllBound :
             questId==65872 ? CaptainTrial && g.Waive && g.QuestBattleId==39 && g.AllBound :
             g.Waive && (g.AllBound || (CandidateNames && g.AllCandidate)));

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
                if (N(b,"questId")==65872) bound &= CaptainData(b);
                d[N(b, "questId")] = new BattleGate(N(b, "questId"), N(b, "questBattleId"), waive, bound, strict, cand);
            }
            return new BattleTable(d) { CookieReady=CookieTrial && CookieData(path) };
        }
    }
}
