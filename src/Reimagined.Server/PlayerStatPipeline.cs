using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>One food BaseParam bonus (TC ItemFood row through data/original-client/items/item-food.json, T1).</summary>
public sealed record FoodBonus(int Param, int Value, int Max, bool Relative);

/// <summary>Result of <see cref="PlayerStatPipeline.Compute"/>. Values use the PlayerStats names of work/original-client-run/level_packets.py
/// (STR, DEX, VIT, INT, MND, PIE, HP, MP, Tenacity, AttackPower, Defense, DirectHit, MagicDefense, CriticalHit, AttackMagicPotency,
/// HealingMagicPotency, Determination, SkillSpeed, SpellSpeed, Haste).</summary>
public sealed record PlayerStatsResult(string Job, int Level, int Tribe, IReadOnlyDictionary<string, int> Values, int MaxHp, int ReferenceHp,
    int WeaponDamage, double DamagePerPotency, double OutputScale, double PhysicalTaken, double MagicalTaken, double GcdFactor, string Key);

/// <summary>
/// E21 rule original-front-player-stats-v1 (owner 2026-12-08: "裝備加成什麼的記得也要確認"). One function from level, class, tribe,
/// equipped gear and food to the numbers the character window shows and the rules use:
/// <list type="bullet">
/// <item>Attributes: floor(MAIN(L) * ClassJob modifier / 100) + Tribe delta (T1 sheets, data/original-client/thm-progression.json) + gear
/// BaseParams (TC Item, HQ adds BaseParamSpecial) + food (relative: min(stat * value%, max), HQ columns for HQ food). Substats start at
/// SUB(L) (crit, DH, SkS, SpS, TEN) and MAIN(L) (DET); PIE from its ClassJob modifier. E24: the HQ extra is clamped to the per-piece cap (stat-caps.json,
/// ItemLevel x BaseParam slot percent / 1000; join and rounding INFERRED); the sheet's NQ value is never reduced.</item>
/// <item>Max HP: floor(LevelHP(L) * ClassJob.HP / 100) + floor((VIT - MAIN(L)) * K(L)) (T3 formula; Lv90 checked against the owner's
/// official-guide screenshot, data/original-client/level-health.json). Reference HP = the same with naked tribe-0 VIT: incoming damage keeps
/// its share of the reference bar, so gear/food VIT is real extra survivability.</item>
/// <item>Damage: k = fATK * fWD * fDET * E[crit, DH] (T3 Allagan structure: fATK = floor(75 (AP - MAIN)/MAIN) + 100, fWD = floor(MAIN * 115
/// / 1000) + weapon damage, fDET = floor(130 (DET - MAIN)/DIV + 1000)); output scale = k / k_ref(job, L) where k_ref is the at-level best
/// class weapon naked value the field growth g(L) is built from (gen_original_scale.py), times the damage trait (TC Trait 技能效果提高: +10% at
/// 20, +30% at 40 for THM/CNJ/ACN and their jobs; trait-damage.json). Physical classes have no row of that name (gap).</item>
/// <item>Damage taken: physical x (1 - floor(15 Defense / DIV) / 100), magical with Magic Defense (T3 formula).</item>
/// <item>GCD factor (1000 - floor(130 (speed - SUB) / DIV)) / 1000: reported and sent to the client; the rules' GCD does not read it (gap).</item>
/// </list>
/// </summary>
public sealed partial class PlayerStatPipeline
{
    public const string Rule = "original-front-player-stats-v1";
    private static readonly string[] Attrs = ["STR", "DEX", "VIT", "INT", "MND", "PIE"];
    private static readonly Dictionary<int, string> ParamName = new()
    {
        [1] = "STR", [2] = "DEX", [3] = "VIT", [4] = "INT", [5] = "MND", [6] = "PIE", [19] = "Tenacity", [21] = "Defense", [22] = "DirectHit",
        [24] = "MagicDefense", [27] = "CriticalHit", [44] = "Determination", [45] = "SkillSpeed", [46] = "SpellSpeed",
    };
    private readonly Dictionary<string, string> MainOf = new(StringComparer.Ordinal)
    {
        ["GLA"] = "STR", ["PGL"] = "STR", ["MRD"] = "STR", ["LNC"] = "STR", ["PLD"] = "STR", ["MNK"] = "STR", ["WAR"] = "STR", ["DRG"] = "STR",
        ["ARC"] = "DEX", ["BRD"] = "DEX", ["ROG"] = "DEX", ["NIN"] = "DEX", ["THM"] = "INT", ["BLM"] = "INT", ["ACN"] = "INT", ["SMN"] = "INT",
        ["CNJ"] = "MND", ["WHM"] = "MND", ["SCH"] = "MND",
    };
    private readonly Dictionary<int, (int Main, int Sub, int Div, int LevelHp, double KTank, double KOther)> levels = [];
    private readonly Dictionary<string, Dictionary<string, int>> mods = new(StringComparer.Ordinal);
    private readonly Dictionary<int, Dictionary<string, int>> tribes = [];
    private readonly Dictionary<string, double[]> kRef = new(StringComparer.Ordinal);
    private readonly HashSet<string> tanks = new(StringComparer.Ordinal);
    private int jobAttr = 115;
    private readonly Dictionary<string, List<(int Level, int Percent)>> traits = new(StringComparer.Ordinal);

    /// <summary>Damage trait (TC Trait 技能效果提高 / II, data/original-client/trait-damage.json): 1 + percent/100 of the highest learned row.</summary>
    public double TraitMultiplier(string job, int level) =>
        traits.TryGetValue(job, out var rows) && rows.Where(r => r.Level <= level).Select(r => r.Percent).DefaultIfEmpty(0).Max() is var p ? 1 + p / 100.0 : 1;

    /// <summary>E22 fix (E21.4 OPEN "possible double count"): jobs whose rules already apply the same TC trait per ability (thm.damage_mastery
    /// sourceBonusByPermanentLevel +10 % at 20 / +30 % at 40, Casting.cs) must not get it again through the output scale. DamagePerPotency (the
    /// formula value) keeps the trait; OutputScale leaves it out for these jobs. Other classes have no rules-side trait, so the scale carries it.</summary>
    public static readonly IReadOnlySet<string> RulesApplyTrait = new HashSet<string>(StringComparer.Ordinal) { "THM", "BLM" };

    /// <summary>k_ref(job, L): the at-level reference damage per potency the output scale divides by (level-health.json).</summary>
    public double ReferenceK(string job, int level)
    {
        if (level < 1 || !WithinReviewedLevels(job, level) || !kRef.TryGetValue(job, out var kr)) return 0;
        // Above the last weapon reference keep the same denominator as field growth:
        // MonsterLevelScale.G also stops at Lv50. Do not silently reset all gear to x1.
        if (level > kr.Length && kr.Length == OriginalCap && level <= PlayableLevelCap) return kr[^1];
        return level <= kr.Length ? kr[level - 1] : 0;
    }

    /// <summary>E24: the ClassJob modifier of the job's main stat (TC ClassJob, thm-progression.json modifiers); jobAttr (old constant 115) only when unknown.</summary>
    public int JobModFor(string job) => mods.TryGetValue(job, out var m) && m.TryGetValue(MainOf.GetValueOrDefault(job, "STR"), out var v) ? v : jobAttr;

    /// <summary>E24 gear audit (a)5: data/original-client/items/stat-caps.json (T1 ItemLevel x BaseParam slot percent; join and rounding INFERRED).</summary>
    private readonly Dictionary<int, Dictionary<int, int>> capLevel = [];
    private readonly Dictionary<int, Dictionary<int, int>> capPercent = [];
    public bool HasCaps => capLevel.Count > 0;

    /// <summary>Per-piece cap of a base param, 0 when unknown (no cap applied).</summary>
    public int StatCap(int itemLevel, int param, int slotCat) =>
        capLevel.TryGetValue(itemLevel, out var lv) && lv.TryGetValue(param, out var raw) && capPercent.TryGetValue(param, out var pc) && pc.TryGetValue(slotCat, out var pct)
            ? (int)Math.Round(raw * pct / 1000.0, MidpointRounding.AwayFromZero) : 0;

    public bool Knows(string job, int level) => WithinReviewedLevels(job, level) && mods.ContainsKey(job) && levels.ContainsKey(level);

    public static PlayerStatPipeline? Load(string project)
    {
        var prog = Path.Combine(project, "data/original-client/thm-progression.json");
        var health = Path.Combine(project, "data/original-client/level-health.json");
        if (!File.Exists(prog) || !File.Exists(health)) return null;
        var p = new PlayerStatPipeline();
        using var hd = JsonDocument.Parse(File.ReadAllBytes(health));
        var h = hd.RootElement;
        if (!h.TryGetProperty("levelHp", out var levelHp)) return null;   // v3 table (gen_original_scale.py) required
        var main = h.GetProperty("levelMain"); var sub = h.GetProperty("levelSub"); var div = h.GetProperty("levelDiv");
        var kt = h.GetProperty("hpPerVit").GetProperty("tank"); var ko = h.GetProperty("hpPerVit").GetProperty("other");
        for (var i = 0; i < levelHp.GetArrayLength(); i++)
            p.levels[i + 1] = (main[i].GetInt32(), sub[i].GetInt32(), div[i].GetInt32(), levelHp[i].GetInt32(), kt[i].GetDouble(), ko[i].GetDouble());
        foreach (var r in h.GetProperty("referenceLevels").EnumerateObject())
            p.levels.TryAdd(int.Parse(r.Name), (r.Value.GetProperty("main").GetInt32(), r.Value.GetProperty("sub").GetInt32(), r.Value.GetProperty("div").GetInt32(),
                r.Value.GetProperty("levelHp").GetInt32(), r.Value.GetProperty("kTank").GetDouble(), r.Value.GetProperty("kOther").GetDouble()));
        foreach (var t in h.GetProperty("tanks").EnumerateArray()) p.tanks.Add(t.GetString()!);
        var dpp = h.GetProperty("originalDamagePerPotency");
        p.jobAttr = dpp.GetProperty("jobAttr").GetInt32();
        foreach (var j in dpp.GetProperty("k").EnumerateObject()) p.kRef[j.Name] = j.Value.EnumerateArray().Select(v => v.GetDouble()).ToArray();
        var traitPath = Path.Combine(project, "data/original-client/trait-damage.json");
        if (File.Exists(traitPath))
        {
            using var td = JsonDocument.Parse(File.ReadAllBytes(traitPath));
            foreach (var j in td.RootElement.GetProperty("jobs").EnumerateObject())
                p.traits[j.Name] = j.Value.EnumerateArray().Select(x => (x.GetProperty("level").GetInt32(), x.GetProperty("percent").GetInt32())).ToList();
        }
        var capsPath = Path.Combine(project, "data/original-client/items/stat-caps.json");
        if (File.Exists(capsPath))
        {
            using var cd = JsonDocument.Parse(File.ReadAllBytes(capsPath));
            foreach (var lv in cd.RootElement.GetProperty("itemLevel").EnumerateObject())
                p.capLevel[int.Parse(lv.Name)] = lv.Value.EnumerateObject().ToDictionary(x => int.Parse(x.Name), x => x.Value.GetInt32());
            foreach (var pr in cd.RootElement.GetProperty("percent").EnumerateObject())
                p.capPercent[int.Parse(pr.Name)] = pr.Value.EnumerateObject().ToDictionary(x => int.Parse(x.Name), x => x.Value.GetInt32());
        }
        using var pd = JsonDocument.Parse(File.ReadAllBytes(prog));
        foreach (var cj in pd.RootElement.GetProperty("classJobs").EnumerateObject())
            p.mods[cj.Value.GetProperty("abbreviation").GetString()!] = cj.Value.GetProperty("modifiers").EnumerateObject().ToDictionary(x => x.Name, x => x.Value.GetInt32());
        foreach (var t in pd.RootElement.GetProperty("tribes").EnumerateObject())
            p.tribes[int.Parse(t.Name)] = t.Value.EnumerateObject().ToDictionary(x => x.Name, x => x.Value.GetInt32());
        return p;
    }

    /// <summary>Food bonuses of one ItemFood row (item-food.json), NQ or HQ columns.</summary>
    public static IReadOnlyList<FoodBonus> FoodOf(JsonElement foodRow, bool hq) =>
        foodRow.GetProperty("params").EnumerateArray().Select(x => new FoodBonus(x.GetProperty("baseParam").GetInt32(),
            x.GetProperty(hq ? "valueHq" : "value").GetInt32(), x.GetProperty(hq ? "maxHq" : "max").GetInt32(), x.GetProperty("relative").GetBoolean())).ToList();

    /// <summary>Max HP from a VIT value (the formula alone; used by the Lv90 screenshot test vector).</summary>
    public int HpFor(string job, int level, int vit)
    {
        if (!WithinReviewedLevels(job, level)) throw new ArgumentOutOfRangeException(nameof(level));
        var l = levels[level];
        return (int)Math.Floor(l.LevelHp * mods[job]["HP"] / 100.0) + (int)Math.Floor((vit - l.Main) * (tanks.Contains(job) ? l.KTank : l.KOther));
    }

    /// <summary>Naked attributes (level x ClassJob modifier + tribe delta). tribe 0 = no delta.</summary>
    public Dictionary<string, int> BaseAttributes(string job, int level, int tribe)
    {
        if (!WithinReviewedLevels(job, level)) throw new ArgumentOutOfRangeException(nameof(level));
        var l = levels[level]; var m = mods[job];
        var delta = tribes.GetValueOrDefault(tribe);
        return Attrs.ToDictionary(a => a, a => (int)Math.Floor(l.Main * m[a] / 100.0) + (delta?.GetValueOrDefault(a) ?? 0), StringComparer.Ordinal);
    }

    public PlayerStatsResult Compute(string job, int level, int tribe, IEnumerable<(ItemRow Row, bool Hq)> gear, IReadOnlyList<FoodBonus>? food = null) =>
        Compute(job, level, tribe, gear, food, null);

    public PlayerStatsResult Compute(string job, int level, int tribe, IEnumerable<(ItemRow Row, bool Hq)> gear,
        IReadOnlyList<FoodBonus>? food, ItemLevelSync? sync)
    {
        var l = levels[level];
        var v = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var (attr, x) in BaseAttributes(job, level, tribe)) v[attr] = x;
        foreach (var s in new[] { "CriticalHit", "DirectHit", "SkillSpeed", "SpellSpeed", "Tenacity" }) v[s] = l.Sub;
        v["Determination"] = l.Main; v["Defense"] = 0; v["MagicDefense"] = 0;
        var magical = MainOf.GetValueOrDefault(job) is "INT" or "MND";
        int wd = 0; var keyParts = new List<string> { job, level.ToString(), tribe.ToString() };
        if (sync != null) keyParts.Add($"item-sync-{sync.Limit}");
        foreach (var (row, hq) in gear)
        {
            keyParts.Add($"{row.Id}{(hq ? "h" : "")}");
            if (sync != null && row.ItemLevel > sync.Limit)
            {
                wd = Math.Max(wd, ApplySyncedItem(sync, row, hq, magical, v));
                continue;
            }
            v["Defense"] += row.DefPhys; v["MagicDefense"] += row.DefMag;
            if (row.Slots.Contains(0)) wd = Math.Max(wd, magical ? row.Mag : row.Phys);
            foreach (var (prm, val) in row.Params) if (ParamName.TryGetValue(prm, out var n)) v[n] += val;
            if (!hq) continue;
            foreach (var (prm, val) in row.HqParams)
            {
                // E24 gear audit (a)5: the HQ extra never lifts a param above the piece's cap (ItemLevel x slot percent); the sheet's NQ value is
                // never reduced (a few NQ values exceed the derived cap by rounding: the sheet wins). Unknown cap = no limit.
                var nq = row.Params.Where(x => x.Param == prm).Sum(x => x.Value);
                var cap = StatCap(row.ItemLevel, prm, row.SlotCat);
                var add = cap > 0 ? Math.Clamp(Math.Max(nq, cap) - nq, 0, val) : val;
                if (ParamName.TryGetValue(prm, out var n)) v[n] += add;
                else if (row.Slots.Contains(0) && prm == (magical ? 13 : 12)) wd += val;   // 12 physical / 13 magic damage
            }
        }
        foreach (var f in food ?? [])
        {
            keyParts.Add($"f{f.Param}:{f.Value}:{f.Max}:{f.Relative}");
            if (!ParamName.TryGetValue(f.Param, out var n)) continue;
            v[n] += f.Relative ? Math.Min(v[n] * f.Value / 100, f.Max > 0 ? f.Max : int.MaxValue) : f.Value;
        }
        var maxHp = Math.Max(1, HpFor(job, level, v["VIT"]));
        var nakedVit = (int)Math.Floor(l.Main * mods[job]["VIT"] / 100.0);
        var referenceHp = Math.Max(1, HpFor(job, level, nakedVit));
        v["HP"] = maxHp; v["MP"] = 10000;
        // damage per potency (original structure, T3)
        var mainName = MainOf.GetValueOrDefault(job, "STR");
        // E24 (coordinator, Lv70 SCH screenshot: attack and healing magic potency both = MND): a caster's or healer's attack magic potency is its main
        // stat (THM/BLM/ACN/SMN INT, CNJ/WHM/SCH MND); physical jobs keep INT (INFERRED). AttackPower stays STR for every job: whether 7.x shows DEX for
        // ARC/ROG is OPEN (research). The damage path below always uses the job's main stat.
        v["AttackPower"] = v["STR"]; v["AttackMagicPotency"] = magical ? v[mainName] : v["INT"]; v["HealingMagicPotency"] = v["MND"]; v["Haste"] = 100;
        var ap = v[mainName];
        // E24 (coordinator after work/lane-dmg-research/findings.txt; checked against xiv-gear-planner xivmath.ts / xivconstants.ts, T3):
        // fATK slope 75, tanks 56 at Lv50 (planner LEVEL_STATS 50 mainStatPowerMod); tank slope below 50 has no source: 75 kept (INFERRED).
        // fWD = floor(MAIN x ClassJob modifier of the job's main stat / 1000) + WD (planner wdMulti; modifier T1 TC ClassJob, THM 105, BLM 115).
        // fDET 140 (planner detMulti, 7.x; was 130 from the 5.x Akh Morning text).
        var slope = AttackSlope(job, level);
        var fAtk = Math.Floor(slope * (ap - l.Main) / l.Main) + 100;
        var fWd = Math.Floor(l.Main * JobModFor(job) / 1000.0) + wd;
        var fDet = Math.Floor(140.0 * (v["Determination"] - l.Main) / l.Div + 1000);
        double CritDh(int crit, int dh)
        {
            var p = Math.Floor(200.0 * (crit - l.Sub) / l.Div + 50) / 1000; var m = Math.Floor(200.0 * (crit - l.Sub) / l.Div + 1400) / 1000;
            var d = Math.Floor(550.0 * (dh - l.Sub) / l.Div) / 1000;
            return (1 + p * (m - 1)) * (1 + 0.25 * d);
        }
        var k = fAtk / 100 * fWd / 100 * fDet / 1000 * CritDh(v["CriticalHit"], v["DirectHit"]) / CritDh(l.Sub, l.Sub) * TraitMultiplier(job, level);
        var reference = ReferenceK(job, level);
        var scaleK = RulesApplyTrait.Contains(job) ? k / TraitMultiplier(job, level) : k;
        var scale = reference > 0 ? Math.Clamp(scaleK / reference, 0.2, 5) : 1;
        double Taken(int def) => Math.Clamp(1 - Math.Floor(15.0 * def / l.Div) / 100, 0.1, 1);
        var speed = magical ? v["SpellSpeed"] : v["SkillSpeed"];
        var gcd = (1000 - Math.Floor(130.0 * (speed - l.Sub) / l.Div)) / 1000;
        return new PlayerStatsResult(job, level, tribe, v, maxHp, referenceHp, wd, Math.Round(k, 4), Math.Round(scale, 4),
            Taken(v["Defense"]), Taken(v["MagicDefense"]), gcd, string.Join("/", keyParts));
    }
}

/// <summary>
/// E25-B (F6): the IC-GEAR-2 recommended set of data/original-client/items/starter-and-progression.json for a job at a level, for AI companions
/// (look and stats) and the pacing matrix. Tiers: "recommended" (gil shop + quest reward + starter + dungeon drops; dungeon sources are community
/// data LuminaSupplemental, coordinator decision: ordinary at-level gear) and "recommendedShopQuest" (no dungeon drops; E25-B). The set used is the
/// highest listed level &lt;= the asked level (1, 5, 10 ... 50). Jobs read their class track (PLD -> GLA ...); from Lv30 the track's set is already
/// chosen for the job (equipAs). implementation_choice IC-GEAR-COMP-1: companions wear the same set a player of that job and level would.
/// </summary>
public sealed class RecommendedGear
{
    private readonly JsonDocument doc;
    private RecommendedGear(JsonDocument d) { doc = d; }

    public static readonly IReadOnlyDictionary<string, string> TrackOf = new Dictionary<string, string>(StringComparer.Ordinal)
    {
        ["GLA"] = "GLA", ["PLD"] = "GLA", ["PGL"] = "PGL", ["MNK"] = "PGL", ["MRD"] = "MRD", ["WAR"] = "MRD", ["LNC"] = "LNC", ["DRG"] = "LNC",
        ["ARC"] = "ARC", ["BRD"] = "ARC", ["CNJ"] = "CNJ", ["WHM"] = "CNJ", ["THM"] = "THM", ["BLM"] = "THM", ["ACN"] = "ACN", ["SMN"] = "ACN",
        ["SCH"] = "ACN", ["ROG"] = "ROG", ["NIN"] = "ROG"
    };

    public static RecommendedGear? Load(string project)
    {
        var path = Path.Combine(project, "data/original-client/items/starter-and-progression.json");
        return File.Exists(path) ? new RecommendedGear(JsonDocument.Parse(File.ReadAllBytes(path))) : null;
    }

    /// <summary>(set level, equipAs, slot -> item id) or null when the job has no track / the tier is missing.</summary>
    public (int SetLevel, string EquipAs, IReadOnlyDictionary<string, int> Slots)? For(string job, int level, bool shopQuestOnly = false)
    {
        if (!TrackOf.TryGetValue(job, out var track) || !doc.RootElement.GetProperty("classes").TryGetProperty(track, out var cls)
            || !cls.TryGetProperty(shopQuestOnly ? "recommendedShopQuest" : "recommended", out var rec)) return null;
        var keys = rec.EnumerateObject().Select(p => int.Parse(p.Name)).Where(x => x <= Math.Max(1, level)).ToList();
        if (keys.Count == 0) return null;
        var set = rec.GetProperty(keys.Max().ToString());
        var slots = set.GetProperty("slots").EnumerateObject().ToDictionary(s => s.Name, s => s.Value.GetProperty("item").GetInt32(), StringComparer.Ordinal);
        return (keys.Max(), set.TryGetProperty("equipAs", out var ea) ? ea.GetString() ?? track : track, slots);
    }

    /// <summary>The set's item rows (NQ) for <see cref="PlayerStatPipeline.Compute"/>; unknown ids are skipped.</summary>
    public List<(ItemRow Row, bool Hq)> Rows(string job, int level, Func<int, ItemRow?> find, bool shopQuestOnly = false) =>
        For(job, level, shopQuestOnly) is { } s ? s.Slots.Values.Select(find).Where(r => r is not null).Select(r => (r!, false)).ToList() : [];

    /// <summary>A companion's (or a matrix probe's) stats: the job's recommended set at its level, tribe 0 (no racial delta, INFERRED: the
    /// companions' race is presentation only).</summary>
    public PlayerStatsResult? Stats(PlayerStatPipeline pipeline, string job, int level, Func<int, ItemRow?> find, bool shopQuestOnly = false) =>
        Stats(pipeline, job, level, find, null, shopQuestOnly);

    public PlayerStatsResult? Stats(PlayerStatPipeline pipeline, string job, int level, Func<int, ItemRow?> find,
        ItemLevelSync? sync, bool shopQuestOnly = false) =>
        For(job, level, shopQuestOnly) is null ? null : pipeline.Compute(job, level, 0, Rows(job, level, find, shopQuestOnly), null, sync);
}
