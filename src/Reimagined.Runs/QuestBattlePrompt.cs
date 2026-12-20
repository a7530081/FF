using System.Security.Cryptography;
using System.Text;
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
    internal static bool TrialSelected(string id) =>
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains(id);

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

    // Archon has one reviewed solo scenario. Never permit an early prompt advance
    // or a measurement mode to turn the entry marker into a victory.
    public static bool ArchonTrial => On && !StrictBind && QuestVars.On && TrialSelected("70057") &&
        Environment.GetEnvironmentVariable("OF_QB5060")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        !ParseWire(Environment.GetEnvironmentVariable(WireSwitch)).Overlaps(["check=none","yes=ct823"]) &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["seq=early","noenemies","names=candidate"]);

    // A same-stage contest must never be made playable by a generic binding,
    // an early prompt advance, a candidate name or a no-enemy measurement.
    public static bool ContestEnabled => On && !StrictBind &&
        Environment.GetEnvironmentVariable("OF_QB59_CONTEST")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        !ParseWire(Environment.GetEnvironmentVariable(WireSwitch)).Overlaps(["check=none","yes=ct823"]) &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["seq=early","noenemies","names=candidate"]);

    // Both endpoints read the same reviewed UTF-8 binding. A missing or changed
    // sidecar closes only this route. The base catalog still loads normally.
    private static JsonElement? ContestBinding(string path) => PinnedBinding(path,"instance-qb59.json",
        "ed18945897a8eacd18780e12430515c7214f9e8632ca28704cb965938724a1e6");

    // Reviewed local trial: the last phase reuses the opening placement.
    // Neither the old layout nor its four reinforcements proves a live TC clear.
    private static JsonElement? ArchonBinding(string path) => PinnedBinding(path,"instance-qb5060.json",
        "2b05d85e6c0970a07962e51d45f69ae15fe66ad797a4cf19918faf3f876e3ded");

    private static JsonElement? PinnedBinding(string path,string basename,string digest)
    {
        try
        {
            var file=new FileInfo(Path.Combine(Path.GetDirectoryName(path)??"",basename));
            if (!file.Exists || file.Length is <=0 or >8192 || file.Attributes.HasFlag(FileAttributes.ReparsePoint)) return null;
            var bytes=File.ReadAllBytes(file.FullName);
            var content=Encoding.UTF8.GetString(bytes).Replace("\r\n","\n",StringComparison.Ordinal);
            if (!Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(content))).Equals(digest,StringComparison.OrdinalIgnoreCase))
                return null;
            using var doc=JsonDocument.Parse(content);
            return doc.RootElement.GetProperty("battles")[0].Clone();
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException) { return null; }
    }

    // The catalog and the instance host must load the same optional placements at startup.
    public static IEnumerable<JsonElement> Rows(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var rows = doc.RootElement.GetProperty("battles");
        bool reserved=false, archonConflict=false;
        foreach (var row in rows.EnumerateArray())
        {
            int q=row.TryGetProperty("questId",out var quest) && quest.ValueKind==JsonValueKind.Number ? quest.GetInt32() : 0;
            int b=row.TryGetProperty("questBattleId",out var battle) && battle.ValueKind==JsonValueKind.Number ? battle.GetInt32() : 0;
            // A corrupted cross-pair can collide with both reserved routes.
            bool isContest=q==66347 || b==59, isArchon=q==70057 || b==5060;
            reserved|=isContest;
            archonConflict|=isArchon;
            if (!isContest && !isArchon) yield return row;
        }
        if (Path.GetFileName(path) != "instance-bindings.json") yield break;
        if (!reserved && ContestEnabled && ContestBinding(path) is {} contest) yield return contest;
        if (!archonConflict && ArchonTrial && ArchonBinding(path) is {} archon) yield return archon;
        foreach (var (qb, quest) in new[] { (11,65981), (12,65983), (13,69398), (14,65697), (24,65950), (35,66079), (36,66080), (38,66087), (39,65872), (44,66196), (45,65879), (46,66216), (47,66218), (48,66217), (57,66260), (58,66318), (60,66448), (61,66477), (62,66519), (63,66540), (64,66541), (65,66057), (86,66503), (5061,70058) })
        {
            if (Environment.GetEnvironmentVariable($"OF_QB{qb}") != "1" ||
                (qb is 11 or 35 or 38 or 45 or 63 or 65 or 86 && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ") != "1") ||
                rows.EnumerateArray().Any(b => b.GetProperty("questId").GetInt32() == quest)) continue;
            var extra = Path.Combine(Path.GetDirectoryName(path) ?? "", $"instance-qb{qb}.json");
            if (!File.Exists(extra)) continue;
            using var trial = JsonDocument.Parse(File.ReadAllBytes(extra));
            var entries = trial.RootElement.GetProperty("battles");
            if (entries.GetArrayLength() == 1 && entries[0].GetProperty("questId").GetInt32() == quest &&
                entries[0].GetProperty("questBattleId").GetInt32() == qb && (qb!=45 || IfritData(entries[0])) &&
                (qb!=13 || PursuitTrial && PursuitData(entries[0])) &&
                (qb!=58 || WilredTrial && WilredData(entries[0])) &&
                (qb!=57 || ClaxioTrial && ClaxioData(entries[0])) &&
                (CompanyRescue.For(quest) is not {} route || route.Binding(entries[0])))
                yield return entries[0];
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

    public static bool ForestObjects => !StrictBind && Environment.GetEnvironmentVariable("OF_QB11")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    public static bool ShadowTrial => On && !StrictBind && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_QB38")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER")=="1" &&
        Environment.GetEnvironmentVariable("OF_ROOM_WARP")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66087") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    // QB13 also appears in a legacy quest. Restrict the adapted prompt
    // to this quest, this actor and two complete groups of bound enemies.
    public static bool PursuitTrial => On && !StrictBind && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_QB13")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES")=="1" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("69398") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    private static bool PursuitData(JsonElement b)
    {
        try
        {
            static int N(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
            static bool Placed(JsonElement e)=>double.IsFinite(e.GetProperty("yaw").GetDouble()) &&
                e.GetProperty("position").GetArrayLength()==3 &&
                e.GetProperty("position").EnumerateArray().All(n=>double.IsFinite(n.GetDouble()));
            var actor=b.GetProperty("promptActors").EnumerateArray().Single();
            var enemies=b.GetProperty("enemies").EnumerateArray().ToArray();
            var waves=b.GetProperty("scriptWaves").EnumerateArray().ToArray();
            var allies=b.GetProperty("scriptAllies").EnumerateArray().ToArray();
            // Role and timing are adapted. The three same-base reinforcements
            // need separate params or FieldWorld would collapse their identities.
            if (!allies.Select(a=>(N(a,"levelRow"),N(a,"bnpcBaseId"),N(a,"bnpcNameId"),N(a,"wave"),a.GetProperty("role").GetString()))
                .SequenceEqual([(4293097,1646,80,1,"tank"),(4293098,1640,122,1,"damage"),
                    (4293125,1641,139,2,"damage"),(4293126,1641,139,2,"damage"),(4293127,1641,139,2,"damage")]) ||
                !allies.All(a=>Placed(a) && !string.IsNullOrWhiteSpace(a.GetProperty("name").GetString()) &&
                    !string.IsNullOrWhiteSpace(a.GetProperty("param").GetString())) ||
                allies.Select(a=>a.GetProperty("param").GetString()).Distinct().Count()!=5) return false;
            return b.GetProperty("waive").GetBoolean() && Placed(b.GetProperty("start")) &&
                (N(b,"hostTerritoryId"),N(b,"territoryTypeId"),N(b,"cfc"),N(b,"levelSync"),N(b,"timeLimitMin"))==(153,232,311,27,30) &&
                (N(b,"promptSeq"),N(b,"battleSeq"),N(b,"promptScene"),N(b,"requestKind"),N(b,"resultSequence"))==(4,4,8,10,255) &&
                actor.GetProperty("kind").GetString()=="npc" && N(actor,"id")==1006203 && N(actor,"levelRow")==4250774 &&
                enemies.Select(e=>(N(e,"levelRow"),N(e,"bnpcBaseId"),N(e,"bnpcNameId")))
                    .SequenceEqual([(4293092,1642,546),(4293093,1642,546),(4293095,1642,546),(4293096,1639,2064),
                        (4293099,1645,57),(4293109,1642,546),(4293110,1643,2065),(4293111,1644,2066)]) &&
                enemies.All(e=>Placed(e) && e.GetProperty("status").GetString()=="bound" &&
                    !string.IsNullOrWhiteSpace(e.GetProperty("name").GetString())) &&
                enemies.Select(e=>e.GetProperty("param").GetString()).Distinct().Count()==8 &&
                waves.Select(w=>w.GetArrayLength()).SequenceEqual([4,4]) &&
                waves.SelectMany(w=>w.EnumerateArray()).Select(p=>p.GetString()).Order()
                    .SequenceEqual(enemies.Select(e=>e.GetProperty("param").GetString()).Order());
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or ArgumentException or FormatException)
        { return false; }
    }

    // Scope the single disputed name to this explicit trial. Do not enable
    // the global candidate token or promote the disputed placement to bound.
    public static bool WilredTrial => On && !StrictBind && QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        new[]{"OF_QB58","OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",TradeMulti.HandOverSwitch}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        Environment.GetEnvironmentVariable("OF_QB58_NAMES")=="candidate" &&
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66318") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    private static bool WilredData(JsonElement b)
    {
        try
        {
            static int N(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
            static bool Placed(JsonElement e)=>double.IsFinite(e.GetProperty("yaw").GetDouble()) &&
                e.GetProperty("position").GetArrayLength()==3 &&
                e.GetProperty("position").EnumerateArray().All(n=>double.IsFinite(n.GetDouble()));
            if (!b.GetProperty("waive").GetBoolean() || !Placed(b.GetProperty("start")) ||
                N(b.GetProperty("start"),"levelRow")!=4251826 || N(b,"protectedAllyLevelRow")!=4251863 ||
                (N(b,"hostTerritoryId"),N(b,"territoryTypeId"),N(b,"cfc"),N(b,"levelSync"),N(b,"timeLimitMin"))!=(146,306,353,31,30) ||
                (N(b,"promptSeq"),N(b,"battleSeq"),N(b,"promptScene"),N(b,"requestKind"),N(b,"resultSequence"))!=(3,3,13,10,255))
                return false;
            var actor=b.GetProperty("promptActors").EnumerateArray().Single();
            if (actor.GetProperty("kind").GetString()!="npc" || N(actor,"id")!=1006230 || N(actor,"levelRow")!=4253834)
                return false;
            var allies=b.GetProperty("scriptAllies").EnumerateArray().ToArray();
            var enemies=b.GetProperty("enemies").EnumerateArray().ToArray();
            var waves=b.GetProperty("scriptWaves").EnumerateArray().ToArray();
            return allies.Select(a=>(N(a,"levelRow"),N(a,"bnpcBaseId"),N(a,"bnpcNameId"),a.GetProperty("role").GetString()))
                    .SequenceEqual([(4251863,1984,2071,"damage"),(4251864,1985,2072,"damage"),(4251867,1986,2072,"damage"),
                        (4251873,1982,2069,"tank"),(4251874,1983,2070,"healer")]) &&
                allies.All(a=>Placed(a) && N(a,"wave")==1 && !string.IsNullOrWhiteSpace(a.GetProperty("name").GetString())) &&
                enemies.Select(e=>(N(e,"levelRow"),N(e,"bnpcBaseId"),N(e.GetProperty("candidate"),"bnpcNameId")))
                    .SequenceEqual([(4252035,1977,2067),(4252772,1978,253),(4252773,1978,253),(4252774,1978,253),
                        (4252775,1980,245),(4252776,1980,245),(4252781,1978,253),(4252782,1978,253),
                        (4252783,1980,245),(4252784,1980,245),(4252785,1981,1126),(4252786,1729,2068),
                        (4252787,1729,2068),(4252788,1730,2202),(4252789,1730,2202),(4252790,1979,249)]) &&
                enemies.All(e=>Placed(e) && !string.IsNullOrWhiteSpace(e.GetProperty("candidate").GetProperty("name").GetString())) &&
                enemies.Take(15).All(e=>e.GetProperty("status").GetString()=="bound" &&
                    N(e,"bnpcNameId")==N(e.GetProperty("candidate"),"bnpcNameId")) &&
                enemies[15].GetProperty("status").GetString()=="candidate" &&
                (!enemies[15].TryGetProperty("bnpcNameId",out var last) || last.ValueKind==JsonValueKind.Null) &&
                allies.Concat(enemies).Select(e=>e.GetProperty("param").GetString()).Where(p=>!string.IsNullOrWhiteSpace(p)).Distinct().Count()==21 &&
                waves.Select(w=>w.GetArrayLength()).SequenceEqual([6,5,5]) &&
                waves.SelectMany(w=>w.EnumerateArray()).Select(p=>p.GetString()).SequenceEqual(enemies.Select(e=>e.GetProperty("param").GetString()));
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or FormatException or OverflowException)
        { return false; }
    }

    public static bool ClaxioTrial => On && !StrictBind && Environment.GetEnvironmentVariable("OF_QB57")=="1" &&
        (Environment.GetEnvironmentVariable("OF_QB57_NAMES")??"").Trim().Equals("candidate",StringComparison.OrdinalIgnoreCase) &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66260") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    private static bool ClaxioData(JsonElement b)
    {
        try
        {
            static int N(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
            static bool Placed(JsonElement e)=>double.IsFinite(e.GetProperty("yaw").GetDouble()) &&
                e.GetProperty("position").GetArrayLength()==3 &&
                e.GetProperty("position").EnumerateArray().All(n=>double.IsFinite(n.GetDouble()));
            if (!b.GetProperty("waive").GetBoolean() || !Placed(b.GetProperty("start")) ||
                (N(b,"hostTerritoryId"),N(b,"territoryTypeId"),N(b,"cfc"),N(b,"levelSync"),N(b,"timeLimitMin"))!=(152,303,350,26,30) ||
                (N(b,"promptSeq"),N(b,"battleSeq"),N(b,"promptScene"),N(b,"requestKind"),N(b,"resultSequence"))!=(3,3,4,10,255))
                return false;
            var actor=b.GetProperty("promptActors").EnumerateArray().Single();
            if (actor.GetProperty("kind").GetString()!="npc" || N(actor,"id")!=1002998 || N(actor,"levelRow")!=3853930)
                return false;
            var allies=b.GetProperty("scriptAllies").EnumerateArray().ToArray();
            var enemies=b.GetProperty("enemies").EnumerateArray().ToArray();
            var waves=b.GetProperty("scriptWaves").EnumerateArray().ToArray();
            return allies.Select(a=>(N(a,"levelRow"),N(a,"bnpcBaseId"),N(a,"bnpcNameId"),a.GetProperty("role").GetString()))
                    .SequenceEqual([(4255892,1586,619,"tank"),(4255894,1587,620,"healer")]) &&
                allies.All(a=>Placed(a) && N(a,"wave")==1 && !string.IsNullOrWhiteSpace(a.GetProperty("name").GetString()) &&
                    !string.IsNullOrWhiteSpace(a.GetProperty("param").GetString())) &&
                enemies.Select(e=>(N(e,"levelRow"),N(e,"bnpcBaseId"),N(e.GetProperty("candidate"),"bnpcNameId")))
                    .SequenceEqual([(4255868,1582,583),(4255869,1584,69),(4255870,1584,69),(4255871,1584,69),
                        (4255896,1583,68),(4255897,1658,67),(4255898,1658,67),(4255903,1585,2063),(4255904,1585,2063),
                        (4261134,1585,2063),(4261155,1584,69)]) &&
                enemies.All(e=>Placed(e) && !string.IsNullOrWhiteSpace(e.GetProperty("candidate").GetProperty("name").GetString())) &&
                enemies.Take(10).All(e=>e.GetProperty("status").GetString()=="bound" &&
                    N(e,"bnpcNameId")==N(e.GetProperty("candidate"),"bnpcNameId")) &&
                enemies[10].GetProperty("status").GetString()=="candidate" &&
                (!enemies[10].TryGetProperty("bnpcNameId",out var disputed) || disputed.ValueKind==JsonValueKind.Null) &&
                enemies.Select(e=>e.GetProperty("param").GetString()).Distinct().Count()==11 &&
                waves.Select(w=>w.GetArrayLength()).SequenceEqual([3,5,2,1]) &&
                waves.SelectMany(w=>w.EnumerateArray()).Select(p=>p.GetString())
                    .SequenceEqual(enemies.Skip(1).Append(enemies[0]).Select(e=>e.GetProperty("param").GetString()));
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or ArgumentException or FormatException)
        { return false; }
    }

    public static bool IfritTrial => On && !StrictBind && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        new[]{"OF_QB45","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_SCENES_NEW","OF_QUEST_VARS","OF_ROOM_WARP"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        !ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    // QB45: the four script companions are part of the trial. A partial binding
    // must not silently fall back to the optional generic party or a solo battle.
    private static bool IfritData(JsonElement b)
    {
        try
        {
            static int N(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
            if ((N(b,"questBattleId"),N(b,"hostTerritoryId"),N(b,"territoryTypeId"),N(b,"cfc"),N(b,"levelSync"))!=(45,145,275,339,24) ||
                (N(b,"promptSeq"),N(b,"battleSeq"),N(b,"promptScene"),N(b,"requestKind"))!=(2,2,8,10) ||
                b.GetProperty("enemies").GetArrayLength()!=22) return false;
            var site=b.GetProperty("promptActors").EnumerateArray().Single();
            if (site.GetProperty("kind").GetString()!="eobj" || N(site,"id")!=2001592 || N(site,"levelRow")!=4092602) return false;
            var party=b.GetProperty("scriptAllies").EnumerateArray().ToArray();
            return party.Select(a=>(N(a,"levelRow"),N(a,"bnpcBaseId"),N(a,"bnpcNameId"),a.GetProperty("role").GetString()))
                .SequenceEqual([(4098743,964,994,"tank"),(4098744,965,1007,"damage"),(4098745,966,1005,"damage"),(4098749,963,993,"healer")]) &&
                party.All(a=>N(a,"wave")==1 && !string.IsNullOrWhiteSpace(a.GetProperty("name").GetString()) &&
                    !string.IsNullOrWhiteSpace(a.GetProperty("param").GetString()) && double.IsFinite(a.GetProperty("yaw").GetDouble()) &&
                    a.GetProperty("position").GetArrayLength()==3 && a.GetProperty("position").EnumerateArray().All(n=>double.IsFinite(n.GetDouble())));
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or ArgumentException or FormatException)
        { return false; }
    }

    private static bool ShadowData(JsonElement b)
    {
        try
        {
            int N(string key)=>b.GetProperty(key).GetInt32();
            var site=b.GetProperty("promptActors").EnumerateArray().Single();
            if ((N("questBattleId"),N("hostTerritoryId"),N("territoryTypeId"),N("cfc"),N("levelSync"))!=(38,141,271,336,18) ||
                (N("promptSeq"),N("battleSeq"),N("promptScene"),N("requestKind"),N("resultSequence"))!=(2,3,8,10,255) ||
                site.GetProperty("kind").GetString()!="eobj" || site.GetProperty("id").GetInt32()!=2001427 ||
                site.GetProperty("levelRow").GetInt32()!=3978247) return false;
            static (int,int,int,int) Row(JsonElement e)=>(e.GetProperty("levelRow").GetInt32(),
                e.GetProperty("bnpcBaseId").GetInt32(),e.GetProperty("bnpcNameId").GetInt32(),e.GetProperty("wave").GetInt32());
            if (!b.GetProperty("scriptAllies").EnumerateArray().Select(Row).SequenceEqual([
                (4087433,888,935,1),(4087434,887,936,1),(4087459,894,970,1),(4087460,895,970,1),(4087577,889,713,5)]))
                return false;
            var enemies=b.GetProperty("enemies").EnumerateArray().ToDictionary(e=>e.GetProperty("param").GetString()!);
            var waves=b.GetProperty("scriptWaves").EnumerateArray().Select(w=>w.EnumerateArray().Select(p=>p.GetString()!).ToArray()).ToArray();
            var order=waves.SelectMany(w=>w).ToArray();
            return waves.Select(w=>w.Length).SequenceEqual([6,6,1,1,2]) && waves[3][0]=="INIT_POP_1ST_BOSS" &&
                waves[4].SequenceEqual(["INIT_POP_2ND_01","INIT_POP_2ND_02"]) &&
                order.All(p=>p.StartsWith("INIT_POP_", StringComparison.Ordinal)) && order.Order().SequenceEqual(enemies.Keys.Order()) &&
                order.Select(p=>Row(enemies[p])).SequenceEqual([
                    (4087440,892,974,1),(4087443,892,974,1),(4087445,892,974,1),(4087449,893,973,1),(4087451,893,973,1),(4087452,893,973,1),
                    (4087493,896,972,2),(4087494,897,971,2),(4087498,892,974,2),(4087499,892,974,2),(4087502,893,973,2),(4087504,893,973,2),
                    (4087563,898,945,3),(4087437,891,949,4),(4087572,899,980,5),(4087573,900,617,5)]);
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or ArgumentException or FormatException)
        { return false; }
    }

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
            (questId==66347 ? ContestEnabled && g.QuestBattleId==59 && g.Waive && g.AllBound :
             questId==70057 ? ArchonTrial && g.QuestBattleId==5060 && g.Waive && g.AllBound :
             questId==65856 ? CookieReady && CookieTrial && g.QuestBattleId==18 && g.AllBound :
             CompanyRescue.For(questId) is {} route ? route.Enabled && g.Waive && g.QuestBattleId==route.Battle && g.AllBound :
             questId==69398 ? PursuitTrial && g.Waive && g.QuestBattleId==13 && g.AllBound :
             questId==66318 ? WilredTrial && g.Waive && g.QuestBattleId==58 && g.AllCandidate && !g.AllBound :
             questId==66260 ? ClaxioTrial && g.Waive && g.QuestBattleId==57 && g.AllCandidate && !g.AllBound :
             questId==65879 ? IfritTrial && g.Waive && g.QuestBattleId==45 && g.AllBound :
             questId==66087 ? ShadowTrial && g.Waive && g.QuestBattleId==38 && g.AllBound :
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
                if (N(b,"questId")==66087) bound &= ShadowData(b);
                if (N(b,"questId")==65872) bound &= CaptainData(b);
                d[N(b, "questId")] = new BattleGate(N(b, "questId"), N(b, "questBattleId"), waive, bound, strict, cand);
            }
            return new BattleTable(d) { CookieReady=CookieTrial && CookieData(path) };
        }
    }
}
