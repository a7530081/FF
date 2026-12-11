// E19 combat pacing (2026-12-07), implementation_choice rule original-front-monster-hp-v2.
// Owner requirement (MEASURED by the owner against references): an ordinary same-level field monster takes roughly 10-20 s to
// kill solo. Observed community max HP (data/original-client/spawns, tier observation_cluster: Lv1 44, Lv5 91, Lv10 192) and
// the old baseline field-level-baseline-v1 (95 x (1 + 0.45 (L - 1))) both died to one or two of the rules' potency-scaled hits.
// v2: max HP(L) = the table in data/original-client/monster-hp-v2.json, which is T (15 s) x the cumulative damage an at-level
// solo THM / CNJ / GLA deals in a fresh fight, MEASURED offline with the rules (tests/Reimagined.Server.Checks PacingChecks,
// `pacing` mode). Provenance (method, date, inputs, per-role curves) is in that file and work/e19/pacing/.
// Observed HP is kept in each placement's stat source text; it is no longer the max HP.
using System.Collections.Concurrent;
using System.Text.Json;

namespace Reimagined.Server;

/// <summary>Field monster max HP by level (rule <see cref="Rule"/>). Levels outside the table clamp to its ends.</summary>
public sealed class FieldMonsterHpTable
{
    public const string Rule = "original-front-monster-hp-v2";
    public const string RelativePath = "data/original-client/monster-hp-v2.json";
    private static readonly ConcurrentDictionary<string, FieldMonsterHpTable?> Cache = new(StringComparer.OrdinalIgnoreCase);

    private readonly int[] health;
    public string Source { get; }
    public int MaxLevel => health.Length;

    private FieldMonsterHpTable(int[] health, string source) { this.health = health; Source = source; }

    public int Health(int level) => health[Math.Clamp(level, 1, health.Length) - 1];

    /// <summary>The table of a project root, or null when the file is missing or unreadable (callers fall back to
    /// <see cref="FieldMonsterRules.Health"/> and record an issue). Read once per path.</summary>
    public static FieldMonsterHpTable? For(string projectRoot) => Cache.GetOrAdd(Path.GetFullPath(Path.Combine(projectRoot, RelativePath)), Read);

    private static FieldMonsterHpTable? Read(string path)
    {
        if (!File.Exists(path)) return null;
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            var root = document.RootElement;
            if (root.GetProperty("rule").GetString() != Rule) return null;
            var rows = root.GetProperty("maxHpByLevel").EnumerateArray().Select(row => (Level: row.GetProperty("level").GetInt32(),
                Hp: row.GetProperty("maxHp").GetInt32())).OrderBy(row => row.Level).ToArray();
            if (rows.Length == 0 || rows[0].Level != 1 || rows.Where((row, i) => row.Level != i + 1 || row.Hp <= 0).Any()) return null;
            return new FieldMonsterHpTable(rows.Select(row => row.Hp).ToArray(), $"{Rule} ({RelativePath})");
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException) { return null; }
    }
}

/// <summary>E20 rule original-front-monster-hp-v3 (implementation_choice, shape observation_cluster; work/lane-batch2-prep/out/hp-v3.md):
/// max HP(Lm, rank) = c x base(Lm) x kit(Lm) x rank and the attacker-level damage growth g(L) = base(L)/base(1)
/// (<see cref="Reimagined.Combat.MonsterLevelScale"/>), EXP per kill by monster level with a level-gap factor (rule original-front-exp-v3)
/// and the incoming strike cap (original-front-monster-damage-v2). Only the original-client route's dataset/quest field placements use it
/// (they carry EnemyDefinition.Level); OF_MONSTER_HP=v2 keeps the E19 table.</summary>
public sealed class FieldMonsterHpV3
{
    public const string Rule = "original-front-monster-hp-v5";   // E21: observed HP (F = 1, owner 2026-12-08), g = original damage per potency (work/e21/gen_original_scale.py)
    public const string ExpRule = "original-front-exp-v3";
    public const string DamageRule = "original-front-monster-damage-v2";
    public const string RelativePath = "data/original-client/monster-hp-v3.json";
    private static readonly ConcurrentDictionary<string, FieldMonsterHpV3?> Cache = new(StringComparer.OrdinalIgnoreCase);
    private readonly int[] health; private readonly int[] baseObserved; private readonly double[] growth; private readonly int[] exp;
    public IReadOnlyList<double> Growth => growth;

    private FieldMonsterHpV3(int[] health, int[] baseObserved, double[] growth, int[] exp)
    { this.health = health; this.baseObserved = baseObserved; this.growth = growth; this.exp = exp; }

    private static int At(int[] a, int level) => a[Math.Clamp(level, 1, a.Length) - 1];
    public int Health(int level, int rank = 1) => (int)(Math.Round(At(health, level) * (double)Math.Max(1, rank) / 10.0) * 10);
    public int BaseObserved(int level) => At(baseObserved, level);

    /// <summary>Rank by observation: observed max HP / base(level), snapped to 1, 2, 5 or 9 (observation clusters); 1 without an observation.</summary>
    public int Rank(int level, int? observed)
    {
        if (observed is not { } o || o <= 0) return 1;
        var ratio = o / (double)BaseObserved(level);
        return new[] { 1, 2, 5, 9 }.MinBy(r => Math.Abs(Math.Log(ratio / r)));
    }

    /// <summary>Career EXP for one kill: table by monster level x clamp(1 + 0.1 (monster - member level), 0, 1.3).</summary>
    public int CareerExperience(int monsterLevel, int memberLevel) =>
        (int)Math.Round(At(exp, monsterLevel) * MobExpFactor * Math.Clamp(1 + 0.1 * (monsterLevel - memberLevel), 0, 1.3));

    /// <summary>E21 rule original-front-mob-exp-factor-v1 (改編, owner target 2026-12-08: the 2.0 MSQ ends at about Lv50, not below). Quest EXP
    /// (original formula) + the twelve required duty clears (InstanceClearExp) + the MSQ's own 54-60 kills end at Lv46 (work/e21/msq-exp/gap.py);
    /// about 925k original EXP short = about 660 at-level kills at factor 1. With x3: 1 incidental kill per quest -> Lv48, 2 -> Lv50, 3 -> Lv51,
    /// 4 -> Lv53 (gap.py 3 N). OF_MOB_EXP_FACTOR overrides (1 = the E20 table). The duty clear EXP itself is not paid by DutyHost yet (gap).</summary>
    public static double MobExpFactor { get; set; } =
        double.TryParse(Environment.GetEnvironmentVariable("OF_MOB_EXP_FACTOR"), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var f) && f > 0 ? f : 3.0;

    /// <summary>Incoming strike: min(0.6 x Damage(L), 0.04 x max(1000, 10 x Damage(L))).</summary>
    public static int StrikeDamage(int level)
    {
        var d = FieldMonsterRules.Damage(level);
        return (int)Math.Round(Math.Min(0.6 * d, 0.04 * Math.Max(1000, 10 * d)));
    }

    public static bool Enabled => !string.Equals(Environment.GetEnvironmentVariable("OF_MONSTER_HP"), "v2", StringComparison.OrdinalIgnoreCase);

    public static FieldMonsterHpV3? For(string projectRoot) =>
        Enabled ? Cache.GetOrAdd(Path.GetFullPath(Path.Combine(projectRoot, RelativePath)), Read) : null;

    private static FieldMonsterHpV3? Read(string path)
    {
        if (!File.Exists(path)) return null;
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            var root = document.RootElement;
            if (root.GetProperty("rule").GetString() != Rule) return null;
            var rows = root.GetProperty("maxHpByLevel").EnumerateArray().OrderBy(r => r.GetProperty("level").GetInt32()).ToArray();
            if (rows.Length == 0 || rows.Where((r, i) => r.GetProperty("level").GetInt32() != i + 1).Any()) return null;
            var expTable = root.GetProperty("expPerKillAtLevel");
            var table = new FieldMonsterHpV3(rows.Select(r => r.GetProperty("maxHp").GetInt32()).ToArray(),
                rows.Select(r => r.GetProperty("baseObserved").GetInt32()).ToArray(), rows.Select(r => r.GetProperty("g").GetDouble()).ToArray(),
                rows.Select(r => expTable.TryGetProperty(r.GetProperty("level").GetInt32().ToString(), out var e) ? e.GetInt32() : FieldMonsterRules.CareerExperience).ToArray());
            Reimagined.Combat.MonsterLevelScale.Growth = table.growth;     // the attacker side of the same rule
            return table;
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException) { return null; }
    }
}
