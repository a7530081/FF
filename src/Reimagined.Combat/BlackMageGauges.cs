using System.Text.Json;

namespace Reimagined.Combat;

/// <summary>
/// E28 kit-BLM: the THM/BLM gauge rules of the TC sheets as data (data/jobs/e28-kits/BLM/kit.json "gaugeRules"), checked against an
/// <see cref="ActorSnapshot"/>. The engine itself keeps its own BLM fields (State.cs AstralFire/UmbralIce/UmbralHearts/Polyglot/AstralSoul/
/// Paradox, JobResources.cs maxima, Casting.cs transitions); this class is the independent oracle the kit checks (and, optionally, a host
/// debug assertion) use. Every number comes from the kit file, which cites its Trait / Action rows; no value is defined here.
/// </summary>
public sealed class BlackMageGauges
{
    public sealed record Rule(string Id, SortedList<int, int> MaximumByLevel, int Quest, bool OnlyInAstralFire, string Source);

    public IReadOnlyDictionary<string, Rule> Rules { get; }
    public int ManaMaximum { get; }

    private BlackMageGauges(Dictionary<string, Rule> rules, int manaMaximum) { Rules = rules; ManaMaximum = manaMaximum; }

    public static BlackMageGauges Load(string kitJsonPath)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(kitJsonPath));
        var root = doc.RootElement.GetProperty("gaugeRules");
        var rules = new Dictionary<string, Rule>(StringComparer.Ordinal);
        var mana = 0;
        foreach (var p in root.EnumerateObject())
        {
            if (p.Name == "mana") { mana = p.Value.GetProperty("maximum").GetInt32(); continue; }
            var levels = new SortedList<int, int>();
            if (p.Value.TryGetProperty("maximumByLevel", out var byLevel))
                foreach (var l in byLevel.EnumerateObject()) levels[int.Parse(l.Name)] = l.Value.GetInt32();
            var quest = p.Value.TryGetProperty("quest", out var q) && q.ValueKind == JsonValueKind.Number ? q.GetInt32() : 0;
            var onlyFire = p.Value.TryGetProperty("onlyInAstralFire", out var f) && f.ValueKind == JsonValueKind.True;
            var source = p.Value.TryGetProperty("source", out var s) ? s.ToString() : "";
            rules[p.Name] = new Rule(p.Name, levels, quest, onlyFire, source);
        }
        if (mana <= 0) throw new InvalidDataException("gaugeRules.mana.maximum missing in " + kitJsonPath);
        return new BlackMageGauges(rules, mana);
    }

    /// <summary>The sheet maximum of a gauge at a level with the given completed gate quests (0 = not owned yet).</summary>
    public int Maximum(string id, int level, IReadOnlySet<int> quests)
    {
        if (!Rules.TryGetValue(id, out var rule)) return 0;
        if (rule.Quest > 0 && !quests.Contains(rule.Quest)) return 0;
        var value = 0;
        foreach (var (from, max) in rule.MaximumByLevel) if (from <= level) value = max;
        return value;
    }

    /// <summary>Every gauge rule the snapshot breaks (empty when legal).</summary>
    public IEnumerable<string> Violations(ActorSnapshot s, int level, IReadOnlySet<int> quests)
    {
        int Max(string id) => Maximum(id, level, quests);
        if (s.Mana < 0 || s.Mana > Math.Min(s.MaxMana, ManaMaximum)) yield return $"mana {s.Mana}/{s.MaxMana} (sheet maximum {ManaMaximum})";
        if (s.AstralFire < 0 || s.AstralFire > Max("elements")) yield return $"astralFire {s.AstralFire} > {Max("elements")} at Lv{level}";
        if (s.UmbralIce < 0 || s.UmbralIce > Max("elements")) yield return $"umbralIce {s.UmbralIce} > {Max("elements")} at Lv{level}";
        if (s.AstralFire > 0 && s.UmbralIce > 0) yield return $"astralFire {s.AstralFire} and umbralIce {s.UmbralIce} both active";
        if (s.UmbralHearts < 0 || s.UmbralHearts > Max("umbralHearts")) yield return $"umbralHearts {s.UmbralHearts} > {Max("umbralHearts")} at Lv{level}";
        if (s.Polyglot < 0 || s.Polyglot > Max("polyglot")) yield return $"polyglot {s.Polyglot} > {Max("polyglot")} at Lv{level}";
        if (s.AstralSoul < 0 || s.AstralSoul > Max("astralSoul")) yield return $"astralSoul {s.AstralSoul} > {Max("astralSoul")} at Lv{level}";
        if (s.AstralSoul > 0 && Rules.TryGetValue("astralSoul", out var soul) && soul.OnlyInAstralFire && s.AstralFire == 0)
            yield return $"astralSoul {s.AstralSoul} outside Astral Fire";
        if (s.Paradox && Max("paradox") < 1) yield return $"paradox marker at Lv{level}";
        if (s.Firestarter && Max("firestarter") < 1) yield return $"firestarter at Lv{level}";
        if (s.EnochianActive && Max("enochian") < 1) yield return $"enochian active at Lv{level} without its trait/quest";
    }
}
