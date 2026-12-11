using System.Text.Json;

namespace Reimagined.Runs;

// E25-B (G3): rules-side state of a quest battle on the original-client route. Data: data/original-client/quest-battles/<id>.json
// (lane-scenes build_quest_battles.py: QuestBattle sheet = client-sheet; enemy layout = pack-reference Level rows; names = BNpcName read from the
// TC sheet by the reference candidate id; waves / win / lose = adaptedProposal, 改編). The E25-B gating table
// data/original-client/quest-battles/gating-class-quests.json binds the 22 skill-gating class/job quests to these files.
// Engineering model only: no quest battle has been played in the client (director 0x8006 not wired; see work/e25b/for-A.md).

/// <summary>One enemy placement (Level row param) of a quest battle.</summary>
public sealed record QuestBattleEnemy(string Param, int Wave, bool Boss, int BNpcBaseId, int BNpcNameId, string Name, float X, float Y, float Z, float Yaw);

public sealed record QuestBattleDef(int Id, int QuestId, int TerritoryTypeId, int TimeLimitSeconds, int LevelSync, IReadOnlyList<IReadOnlyList<QuestBattleEnemy>> Waves,
    IReadOnlyList<string> Unbound, float[]? Start)
{
    /// <summary>Playable on the rules side: at least one wave and every enemy bound to a BNpcName (AGENTS.md: displayed name verbatim from TC).</summary>
    public bool Complete => Waves.Count > 0 && Waves.All(w => w.Count > 0) && Unbound.Count == 0;

    /// <summary>Reads one quest-battle file. Waves follow adaptedProposal.waves (改編: next wave when the previous one is down, boss last); without
    /// a proposal the layout's wave numbers are used, boss last. Time limit: sheet value in minutes (unit INFERRED).</summary>
    public static QuestBattleDef Load(string path) => Load(path, null);

    /// <summary>E25-B: BNpcName bindings of gating-class-quests.json per battle (param -> id, TC name): the E24 binding research (Sapphire legacy
    /// layout and/or AkuTrack observation, tier kept in the file) fills enemies the battle file leaves without a name candidate.</summary>
    public static Dictionary<int, Dictionary<string, (int Id, string Name)>> GatingNames(string questBattleDir)
    {
        var res = new Dictionary<int, Dictionary<string, (int, string)>>();
        var path = Path.Combine(questBattleDir, "gating-class-quests.json");
        if (!File.Exists(path)) return res;
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        foreach (var q in doc.RootElement.GetProperty("quests").EnumerateArray())
            foreach (var b in q.GetProperty("questBattles").EnumerateArray())
            {
                if (!b.TryGetProperty("enemies", out var es) || es.ValueKind != JsonValueKind.Array) continue;
                var m = res[b.GetProperty("questBattleId").GetInt32()] = new Dictionary<string, (int, string)>(StringComparer.Ordinal);
                foreach (var e in es.EnumerateArray())
                    if (e.TryGetProperty("bnpcNameId", out var n) && n.ValueKind == JsonValueKind.Number && n.GetInt32() > 0)
                        m[e.GetProperty("param").GetString() ?? ""] = (n.GetInt32(), e.TryGetProperty("nameTC", out var t) && t.ValueKind == JsonValueKind.String ? t.GetString() ?? "" : "");
            }
        return res;
    }

    public static QuestBattleDef Load(string path, IReadOnlyDictionary<string, (int Id, string Name)>? names)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var r = doc.RootElement;
        var id = r.GetProperty("questBattleId").GetInt32();
        var questId = r.TryGetProperty("quest", out var qq) && qq.ValueKind == JsonValueKind.Object && qq.TryGetProperty("id", out var qi) ? qi.GetInt32() : 0;
        var sheet = r.GetProperty("sheet");
        int SheetInt(string n) => sheet.ValueKind == JsonValueKind.Object && sheet.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
        var terr = r.TryGetProperty("territory", out var t) && t.ValueKind == JsonValueKind.Object && t.TryGetProperty("territoryTypeIds", out var tt)
            && tt.ValueKind == JsonValueKind.Array && tt.GetArrayLength() > 0 ? tt[0].GetInt32() : 0;
        var byParam = new Dictionary<string, QuestBattleEnemy>(StringComparer.Ordinal);
        var unbound = new List<string>();
        foreach (var e in r.GetProperty("enemies").GetProperty("layout").EnumerateArray())
        {
            var param = e.GetProperty("param").GetString() ?? "";
            var nc = e.TryGetProperty("nameCandidate", out var n) && n.ValueKind == JsonValueKind.Object ? n : default;
            var nameId = nc.ValueKind == JsonValueKind.Object && nc.TryGetProperty("bnpcNameId", out var ni) && ni.ValueKind == JsonValueKind.Number ? ni.GetInt32() : 0;
            var name = nc.ValueKind == JsonValueKind.Object && nc.TryGetProperty("displayNameTC", out var dn) ? dn.GetString() ?? "" : "";
            if (nameId == 0 && names is not null && names.TryGetValue(param, out var bound)) (nameId, name) = bound;
            var wv = e.TryGetProperty("wave", out var w) ? w : default;
            var boss = wv.ValueKind == JsonValueKind.String && wv.GetString() == "boss";
            var pos = e.GetProperty("position");
            byParam[param] = new QuestBattleEnemy(param, wv.ValueKind == JsonValueKind.Number ? wv.GetInt32() : 0, boss, e.TryGetProperty("bnpcBaseId", out var b) && b.ValueKind == JsonValueKind.Number ? b.GetInt32() : 0,
                nameId, name, pos[0].GetSingle(), pos[1].GetSingle(), pos[2].GetSingle(), e.TryGetProperty("yaw", out var y) && y.ValueKind == JsonValueKind.Number ? y.GetSingle() : 0);
            if (nameId == 0) unbound.Add(param);
        }
        var waves = new List<IReadOnlyList<QuestBattleEnemy>>();
        var missingMembers = new HashSet<string>(StringComparer.Ordinal);
        float[]? start = null;
        if (r.TryGetProperty("adaptedProposal", out var ap) && ap.ValueKind == JsonValueKind.Object && ap.TryGetProperty("waves", out var aw) && aw.ValueKind == JsonValueKind.Array && aw.GetArrayLength() > 0)
        {
            foreach (var wave in aw.EnumerateArray())
            {
                var enemies = new List<QuestBattleEnemy>();
                foreach (var member in wave.GetProperty("members").EnumerateArray())
                {
                    var param = member.GetString() ?? "";
                    if (byParam.TryGetValue(param, out var enemy)) enemies.Add(enemy);
                    else missingMembers.Add(param);
                }
                waves.Add(enemies);
            }
            if (ap.TryGetProperty("start", out var st) && st.ValueKind == JsonValueKind.Object && st.TryGetProperty("position", out var sp) && sp.ValueKind == JsonValueKind.Array) start = sp.EnumerateArray().Select(x => x.GetSingle()).ToArray();
        }
        else
            waves.AddRange(byParam.Values.GroupBy(e => e.Boss ? int.MaxValue : e.Wave).OrderBy(g => g.Key).Select(g => (IReadOnlyList<QuestBattleEnemy>)g.ToList()));
        // only enemies that actually take part count as unbound
        var used = waves.SelectMany(w => w).Select(e => e.Param).ToHashSet();
        unbound.RemoveAll(p => !used.Contains(p));
        unbound.AddRange(missingMembers);
        return new QuestBattleDef(id, questId, terr, SheetInt("timeLimit") * 60, SheetInt("levelSync"), waves, unbound, start);
    }
}

/// <summary>What one event of a running quest battle did.</summary>
public sealed record QuestBattleStep(string Phase, int Wave, IReadOnlyList<QuestBattleEnemy> Spawn, string? Reason);

/// <summary>
/// One quest battle in progress (single player + its allies). Phases: running, won, lost. Rules (改編, data adaptedProposal.winLose): the first wave
/// appears at the start; each later wave when every enemy of the previous wave is down; the battle is won when the last (boss) wave is down;
/// lost when the player is KO (allies do not count) or the time limit passes. On a loss the quest stays at its sequence (QuestRules.BattleResult).
/// </summary>
public sealed class QuestBattleRun(QuestBattleDef def, double startSeconds)
{
    public QuestBattleDef Def { get; } = def;
    public string Phase { get; private set; } = def.Complete ? "running" : "unavailable";
    public int Wave { get; private set; }
    private readonly HashSet<string> down = new(StringComparer.Ordinal);

    public QuestBattleStep Start() => Phase == "running"
        ? new(Phase, Wave, Def.Waves[Wave], null)
        : new(Phase, Wave, [], Phase == "unavailable" ? "incomplete-data" : "not-running");

    /// <summary>An enemy (by layout param) was defeated. Returns the next wave's spawns when the current wave is cleared.</summary>
    public QuestBattleStep Defeated(string param)
    {
        if (Phase != "running") return new(Phase, Wave, [], "not-running");
        if (!Def.Waves[Wave].Any(e => e.Param == param)) return new(Phase, Wave, [], "not-in-current-wave");
        down.Add(param);
        if (!Def.Waves[Wave].All(e => down.Contains(e.Param))) return new(Phase, Wave, [], null);
        if (Wave + 1 >= Def.Waves.Count) { Phase = "won"; return new(Phase, Wave, [], null); }
        Wave++;
        return new(Phase, Wave, Def.Waves[Wave], null);
    }

    public QuestBattleStep PlayerDown() { if (Phase == "running") Phase = "lost"; return new(Phase, Wave, [], "player-ko"); }

    public QuestBattleStep Tick(double nowSeconds)
    {
        if (Phase == "running" && Def.TimeLimitSeconds > 0 && nowSeconds - startSeconds >= Def.TimeLimitSeconds) { Phase = "lost"; return new(Phase, Wave, [], "time-limit"); }
        return new(Phase, Wave, [], null);
    }
}
