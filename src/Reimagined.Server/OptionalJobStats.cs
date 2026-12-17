using System.Collections.ObjectModel;
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>
/// Explicit offline estimates for the three reviewed independent jobs. No host registration,
/// changes to PlayerStatPipeline, save access, unlocks or side effects. Use Verify with the
/// project sources before consuming a proposal. Levels outside the reviewed band are absent.
/// </summary>
public sealed class OptionalJobStats
{
    public const int FirstLevel = 30, LastLevel = 50;
    public const string Schema = "optional-job-stats/1";
    public sealed record Row(string Job, int ClassJobId, int Level, string MainAttribute, bool Tank,
        int ReferenceHp, double ReferenceK, int WeaponDamage, int ReferenceWeaponId,
        IReadOnlyDictionary<string, int> ClassJobModifiers);

    public sealed record Sources(JsonElement ClassJobs, JsonElement Progression, JsonElement Health,
        JsonElement LevelMods, JsonElement JobQuests, JsonElement QuestRewards, ItemCatalog Items)
    {
        public static Sources Read(string project)
        {
            var data = Path.Combine(project, "data");
            JsonElement Table(string name) => JsonSerializer.Deserialize<JsonElement>(File.ReadAllBytes(Path.Combine(data, name)));
            return new(Table("original-client/e27-level-cap/classjob.json"), Table("original-client/thm-progression.json"),
                Table("original-client/level-health.json"), Table("original-client/e27-level-cap/level-mods.json"),
                Table("jobs/job-quests.json"), Table("jobs/quest-rewards.json"),
                ItemCatalog.Load(Path.Combine(data, "original-client/items/items.json")));
        }
    }

    private sealed record Profile(string Job, int Id, string Main, string Role, int Quest, int Stone, int Weapon, int ExpIndex, int Category);
    private static readonly Profile[] Profiles =
    [
        new("MCH", 31, "DEX", "ranged", 67232, 8574, 10462, 20, 30),
        new("DRK", 32, "STR", "tank", 67589, 8839, 10400, 21, 30),
        new("AST", 33, "MND", "healer", 67548, 8840, 10524, 22, 31)
    ];
    private static readonly string[] Attributes = ["HP", "MP", "STR", "VIT", "DEX", "INT", "MND", "PIE"];
    private static readonly string[] Baseline =
        ["GLA","PGL","MRD","LNC","ARC","CNJ","THM","PLD","MNK","WAR","DRG","BRD","WHM","BLM","ACN","SMN","SCH","ROG","NIN"];
    private readonly Dictionary<(string Job, int Level), Row> rows;
    private readonly byte[] proposal;
    public int CalibrationCount { get; }

    private OptionalJobStats(Dictionary<(string Job, int Level), Row> rows, int count, byte[] proposal)
    {
        this.rows = rows;
        CalibrationCount = count;
        this.proposal = proposal;
    }

    public Row? Find(string job, int classJobId, int level) =>
        level is >= FirstLevel and <= LastLevel && rows.TryGetValue((job, level), out var row) &&
        row.ClassJobId == classJobId ? row : null;

    public byte[] Export() => (byte[])proposal.Clone();

    // A reviewed file is a witness, never a source of runtime numbers. Return the recalculated object only.
    public static OptionalJobStats Verify(string project, ReadOnlyMemory<byte> candidate)
    {
        var calculated = Estimate(Sources.Read(project));
        calculated.CheckProposal(candidate);
        return calculated;
    }

    public void CheckProposal(ReadOnlyMemory<byte> candidate)
    {
        using var parsed = JsonDocument.Parse(candidate);
        RejectDuplicates(parsed.RootElement);
        Require(JsonNode.DeepEquals(JsonNode.Parse(candidate.Span), JsonNode.Parse(proposal)), "proposal disagrees with sources");
    }

    private static void RejectDuplicates(JsonElement value)
    {
        if (value.ValueKind == JsonValueKind.Array)
            foreach (var item in value.EnumerateArray()) RejectDuplicates(item);
        if (value.ValueKind != JsonValueKind.Object) return;
        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (var member in value.EnumerateObject())
        {
            Require(names.Add(member.Name), "duplicate " + member.Name);
            RejectDuplicates(member.Value);
        }
    }

    private static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException("Optional job estimates: " + reason);
    }

    private static JsonElement Get(JsonElement source, string name) =>
        source.ValueKind == JsonValueKind.Object && source.TryGetProperty(name, out var field) && field.ValueKind != JsonValueKind.Null ? field :
            throw new InvalidDataException("Optional job estimates: missing " + name);
    private static string Text(JsonElement source, string name) =>
        Get(source, name).GetString() ?? throw new InvalidDataException("Null " + name);
    private static int Num(JsonElement source, string name) => Get(source, name).GetInt32();
    private static JsonElement One(JsonElement source, string key, int id)
    {
        var matches = source.EnumerateArray().Where(r => Num(r, key) == id).Take(2).ToArray();
        Require(matches.Length == 1, $"expected exactly one {key}={id}");
        return matches[0];
    }

    private static void VerifyProfile(Sources src, Profile profile, JsonElement row)
    {
        var job = profile.Job;
        Require(Text(row, "abbr") == job && Text(row, "role") == profile.Role && Num(row, "parentId") == profile.Id &&
            Num(row, "unlockQuest") == profile.Quest && Num(row, "startingLevel") == FirstLevel &&
            Num(row, "expArrayIndex") == profile.ExpIndex && Num(row, "classJobCategory") == profile.Category &&
            !Get(row, "isLimitedJob").GetBoolean() &&
            !Get(row, "inThmProgression").GetBoolean() && !Get(row, "inLevelHealth").GetBoolean(),
            job + " ClassJob identity or coverage");
        var quest = One(Get(src.JobQuests, "jobQuests"), "questId", profile.Quest);
        Require(Text(quest, "kind") == "promotion" && Text(quest, "targetJobId") == job && Text(quest, "baseJobId") == "" &&
            Num(quest, "requiredLevel") == 50 && Num(quest, "soulCrystalItemId") == profile.Stone &&
            Get(quest, "qualificationOnly").GetBoolean() && Get(quest, "anyCombatClass").GetBoolean(), job + " quest identity");
        var payment = One(Get(src.QuestRewards, "questRewards"), "questId", profile.Quest);
        foreach (var (id, slot, key) in new[] { (profile.Weapon, 0, "item."), (profile.Stone, 13, "soul.") })
        {
            var item = src.Items.Find(id);
            Require(item != null && item.Slots.SequenceEqual([slot]) && item.LevelEquip == FirstLevel &&
                src.Items.UsableBy(item, job) && Profiles.Where(p => p.Job != job).All(p => !src.Items.UsableBy(item, p.Job)),
                job + " item binding " + id);
            Require(Get(payment, "fixed").EnumerateArray().Count(r =>
                Text(r, "itemKey") == key + id && Num(r, "quantity") == 1) == 1, job + " reward " + id);
            var native = One(Get(src.QuestRewards, "nativeItems"), "sourceItemId", id);
            Require(Text(native, "id") == key + id && Get(native, "allowedJobs").EnumerateArray()
                .Select(j => j.GetString()).SequenceEqual([job]), job + " matching native item");
            if (slot == 0)
                Require(Num(native, "weaponPower") == (profile.Main == "MND" ? item!.Mag : item!.Phys) &&
                    Num(native, "weaponPower") > 0 && item!.TwoHanded, job + " reward weapon power");
        }
    }

    private readonly record struct Level(int Main, int Hp, double Tank, double Other);
    private static Level[] ReadLevels(Sources src)
    {
        var h = src.Health;
        var origin = Get(src.LevelMods, "levels");
        var levels = new Level[LastLevel];
        var perVit = Get(h, "hpPerVit");
        foreach (var name in new[] { "levelMain", "levelHp", "levelSub", "levelDiv" })
            Require(Get(h, name).GetArrayLength() == LastLevel, "wrong health range " + name);
        Require(Get(perVit, "tank").GetArrayLength() == LastLevel && Get(perVit, "other").GetArrayLength() == LastLevel &&
            origin.GetArrayLength() >= LastLevel, "wrong level modifiers range");
        for (int i = 0; i < levels.Length; i++)
        {
            var r = origin[i];
            var l = new Level(Num(r, "main"), Num(r, "levelHp"), Get(r, "kTank").GetDouble(), Get(r, "kOther").GetDouble());
            Require(Num(r, "level") == i + 1 && l.Main == Get(h, "levelMain")[i].GetInt32() &&
                l.Hp == Get(h, "levelHp")[i].GetInt32() && Num(r, "sub") == Get(h, "levelSub")[i].GetInt32() &&
                Num(r, "div") == Get(h, "levelDiv")[i].GetInt32() && l.Tank == Get(perVit, "tank")[i].GetDouble() &&
                l.Other == Get(perVit, "other")[i].GetDouble() && l.Main > 0 && l.Hp > 0 && l.Tank > 0 && l.Other > 0,
                $"level {i + 1} source mismatch");
            levels[i] = l;
        }
        Require(Num(origin[49], "atkSlopeTank") == 56 && Num(origin[49], "atkSlopeOther") == 75, "reference slopes");
        return levels;
    }

    /// <summary>Replay work/e21/gen_original_scale.py:72-110 using local tables only.</summary>
    public static OptionalJobStats Estimate(Sources src)
    {
        Require(Text(src.ClassJobs, "schema") == "e27-level-cap-classjob/1" &&
            Text(src.Progression, "schema") == "thm-progression/1" &&
            Text(src.LevelMods, "schema") == "e27-level-cap-level-mods/1" &&
            Text(src.Health, "schema") == "original-client-level-health-v3" && Text(src.Health, "levels") == "1..50",
            "unreviewed input schema");
        var levels = ReadLevels(src);
        var jobs = Get(src.ClassJobs, "jobs");
        var legacy = Get(src.Progression, "classJobs");
        var kTable = Get(src.Health, "originalDamagePerPotency");
        Require(Text(kTable, "jobAttrBy") == "classjob-main-modifier", "incompatible damage model");
        var oldJobs = legacy.EnumerateObject().ToDictionary(r => Text(r.Value, "abbreviation"),
            r => int.Parse(r.Name, CultureInfo.InvariantCulture), StringComparer.Ordinal);
        Require(oldJobs.Keys.ToHashSet().SetEquals(Baseline), "expected the 19 original jobs");
        foreach (var table in new[] { Get(kTable, "k"), Get(kTable, "weaponDamage"), Get(src.Health, "maxHp") })
            Require(table.EnumerateObject().Select(x => x.Name).ToHashSet().SetEquals(Baseline) &&
                table.EnumerateObject().All(r => r.Value.GetArrayLength() == LastLevel), "baseline mixed or incomplete");
        var tanks = Get(src.Health, "tanks").EnumerateArray().Select(t => t.GetString()).ToHashSet();
        Require(tanks.SetEquals(["GLA", "MRD", "PLD", "WAR"]), "unexpected tank set");
        var weapons = src.Items.Rows.Values.Where(w => w.Slots is [0] && w.Cjc > 0 && w.LevelEquip <= LastLevel &&
            (w.Phys > 0 || w.Mag > 0)).ToArray();
        var rows = new Dictionary<(string, int), Row>();
        var classJobs = new Dictionary<string, object>();
        var hpMod = new Dictionary<string, int>();
        var vitMod = new Dictionary<string, int>();
        var count = 0;
        foreach (string job in Baseline.Concat(Profiles.Select(p => p.Job)))
        {
            var profile = Profiles.SingleOrDefault(p => p.Job == job);
            int id = profile?.Id ?? oldJobs[job];
            string key = id.ToString(CultureInfo.InvariantCulture);
            var data = One(jobs, "id", id);
            Require(Text(data, "abbr") == job && jobs.EnumerateArray().Count(r => Text(r, "abbr") == job) == 1,
                job + " duplicate or mismatched job");
            var mods = Get(data, "modifiers");
            RejectDuplicates(mods);
            var modifiers = Attributes.ToDictionary(name => name, name => Num(mods, name));
            Require(modifiers.Values.All(v => v > 0), job + " missing attribute");
            var readOnlyMods = new ReadOnlyDictionary<string, int>(modifiers);
            string main = profile?.Main ?? job switch
            {
                "ARC" or "BRD" or "ROG" or "NIN" => "DEX",
                "THM" or "BLM" or "ACN" or "SMN" => "INT",
                "CNJ" or "WHM" or "SCH" => "MND",
                _ => "STR"
            };
            bool tank = Text(data, "role") == "tank";
            if (profile == null)
            {
                var old = Get(Get(legacy, key), "modifiers");
                Require(tanks.Contains(job) == tank && Attributes.All(name => Num(old, name) == modifiers[name]) &&
                    Num(Get(src.Health, "classJobHpModifier"), job) == modifiers["HP"] &&
                    Num(Get(src.Health, "classJobVitModifier"), job) == modifiers["VIT"], job + " baseline ClassJob");
            }
            else
            {
                VerifyProfile(src, profile, data);
                classJobs.Add(key, new { abbreviation = job, modifiers, classJobCategory = Num(data, "classJobCategory"),
                    startingLevel = FirstLevel, expArrayIndex = profile.ExpIndex });
                hpMod.Add(job, modifiers["HP"]);
                vitMod.Add(job, modifiers["VIT"]);
            }
            var allowed = weapons.Where(w => src.Items.UsableBy(w, job)).ToArray();
            int Damage(ItemRow w) => main is "INT" or "MND" ? w.Mag : w.Phys;
            var param = main switch { "STR" => 1, "DEX" => 2, "INT" => 4, "MND" => 5, _ => throw new InvalidDataException(main) };
            double k = 0;
            // Only baseline calibration sees 1..29. Optional jobs start a new running maximum at 30.
            for (int level = profile == null ? 1 : FirstLevel; level <= LastLevel; level++)
            {
                var l = levels[level - 1];
                var weapon = allowed.Where(w => w.LevelEquip <= level).MaxBy(Damage)
                    ?? throw new InvalidDataException($"{job} no reference weapon at {level}");
                int wd = Damage(weapon);
                var bonus = weapon.Params.Where(p => p.Param == param).Sum(p => p.Value);
                Require(wd > 0 && (profile == null || weapon.LevelEquip >= FirstLevel && bonus > 0 &&
                    weapon.Cjc == src.Items.Find(profile.Weapon)!.Cjc && weapon.TwoHanded),
                    $"{job} incomplete weapon at {level}");
                int vit = checked(l.Main * modifiers["VIT"]) / 100;
                int hp = checked(l.Hp * modifiers["HP"]) / 100 + (int)Math.Floor((vit - l.Main) * (tank ? l.Tank : l.Other));
                int ap = checked(l.Main * modifiers[main]) / 100 + bonus;
                int fwd = checked(l.Main * modifiers[main]) / 1000 + wd;
                double atk = Math.Floor((tank && level == 50 ? 56d : 75d) * (ap - l.Main) / l.Main) + 100;
                k = Math.Max(k, Math.Round(atk * fwd / 10000d, 4));
                Require(hp > 0 && k > 0, job + " invalid computed reference");
                if (profile == null)
                {
                    Require(Get(Get(kTable, "k"), job)[level - 1].GetDouble() == k &&
                        Get(Get(kTable, "weaponDamage"), job)[level - 1].GetInt32() == wd &&
                        Get(Get(src.Health, "maxHp"), job)[level - 1].GetInt32() == hp,
                        $"baseline {job} level {level} failed HP, weapon damage or K calibration");
                    count++;
                }
                else rows.Add((job, level), new Row(job, id, level, main, tank, hp, k, wd, weapon.Id, readOnlyMods));
            }
        }
        Require(count == 950 && rows.Count == 63, "incomplete estimates");
        // Preserve [level - 1] indexing. Nulls make an accidental unguarded import fail rather than
        // silently interpreting the level-30 value as a level-1 stat, or fabricating a zero curve.
        Dictionary<string, T?[]> Series<T>(Func<Row, T> select) where T : struct =>
            Profiles.ToDictionary(p => p.Job, p => Enumerable.Range(1, LastLevel)
                .Select(i => i < FirstLevel ? (T?)null : select(rows[(p.Job, i)])).ToArray());
        var delta = new
        {
            schema = Schema, model = "local-estimate", enabled = false, minLevel = FirstLevel, maxLevel = LastLevel,
            calibrationRows = count, mainAttributes = Profiles.ToDictionary(p => p.Job, p => p.Main),
            referenceWeaponIds = Series(r => r.ReferenceWeaponId),
            thmProgression = new { classJobs },
            levelHealth = new
            {
                classJobHpModifier = hpMod, classJobVitModifier = vitMod,
                tanks = Profiles.Where(p => p.Role == "tank").Select(p => p.Job).ToArray(),
                maxHp = Series(r => r.ReferenceHp),
                originalDamagePerPotency = new { jobAttrBy = "classjob-main-modifier",
                    k = Series(r => r.ReferenceK), weaponDamage = Series(r => r.WeaponDamage) }
            }
        };
        return new(rows, count, JsonSerializer.SerializeToUtf8Bytes(delta, new JsonSerializerOptions { WriteIndented = true }));
    }
}
