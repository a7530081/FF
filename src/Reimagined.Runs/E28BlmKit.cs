using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E28 kit-BLM lane (inert until registered): completes the Black Mage 黑魔道士 kit on top of the loaded catalog from data/jobs/e28-kits/BLM/.
/// (1) Re-issues the 天語 / 通曉 core passives with the Quest gate of their TC Trait rows (Trait 460 天語 Quest 67217, Trait 174 天語效果提高
/// Quest 68128; data/jobs/generated/blm/traits.json), which the catalog left ungated; (2) replaces the BLM spec brackets of Lv30-100 by
/// spec-rotations.json (level brackets 30-34, 35-39, 40-49, 50-51, 52-57, 58-59, 60-69, 70-71, 72-79, 80-81, 82-85, 86-89, 90-91, 92-95,
/// 96-99, 100). Everything is validated with the existing validators (Catalog.Validate, StrategyConditions.ValidateSpec) and refused as a
/// whole on any error. Register with one line after JobData.LoadManifest: <c>E28BlmKit.Apply(catalog, jobsDirectory);</c>
/// </summary>
public static class E28BlmKit
{
    public const string RuleTag = "e28-kit-BLM-v1";

    public sealed class Fragment
    {
        public List<AbilityDefinition> ReplaceAbilities { get; init; } = [];
    }
    public sealed class SpecOverlay
    {
        public List<int> OverlayRange { get; init; } = [];
        public List<SpecBracket> Brackets { get; init; } = [];
    }

    /// <summary>True when applied; false when the data folder or the BLM job is absent. Throws <see cref="JobDataException"/> on invalid data
    /// or on a second application (the merged spec already carries <see cref="RuleTag"/>).</summary>
    public static bool Apply(SkillCatalog catalog, string jobsDirectory)
    {
        var dir = Path.Combine(jobsDirectory, "e28-kits", "BLM");
        if (!Directory.Exists(dir) || !catalog.Kits.TryGetValue("BLM", out var kit)) return false;
        if (kit.Spec?.Rule?.Contains(RuleTag, StringComparison.Ordinal) == true) throw new JobDataException(["E-e28-blm-twice: already applied"]);
        var fragment = JsonSerializer.Deserialize<Fragment>(File.ReadAllText(Path.Combine(dir, "abilities.json")), Json.Options)!;
        var overlay = JsonSerializer.Deserialize<SpecOverlay>(File.ReadAllText(Path.Combine(dir, "spec-rotations.json")), Json.Options)!;
        var errors = new List<string>();
        var job = catalog.Job("BLM");
        var replacements = new List<(int Index, AbilityDefinition Ability)>();
        foreach (var a in fragment.ReplaceAbilities)
        {
            var i = catalog.Abilities.FindIndex(x => x.Id == a.Id);
            if (i < 0) errors.Add("E-e28-blm-replace unknown " + a.Id);
            else if (catalog.Abilities[i].Category != a.Category || catalog.Abilities[i].MinPermanentLevel != a.MinPermanentLevel)
                errors.Add("E-e28-blm-replace " + a.Id + " changes category or level");
            else replacements.Add((i, a));
        }
        SpecRotationFile? merged = null;
        if (overlay.OverlayRange is not [30, 100]) errors.Add("E-e28-blm-range");
        else
        {
            var (from, to) = (overlay.OverlayRange[0], overlay.OverlayRange[1]);
            var expect = from;
            foreach (var b in overlay.Brackets.OrderBy(b => b.FromLevel))
            {
                if (b.FromLevel != expect || b.ToLevel < b.FromLevel) errors.Add($"E-e28-blm-bracket {b.FromLevel}-{b.ToLevel} does not continue from Lv{expect}");
                expect = b.ToLevel + 1;
            }
            if (expect != to + 1) errors.Add("E-e28-blm-bracket does not reach Lv" + to);
            var kept = (kit.Spec?.Brackets ?? []).Where(b => b.ToLevel < from || b.FromLevel > to).ToList();
            if (kit.Spec?.Brackets.Any(b => b.FromLevel < from && b.ToLevel >= from || b.FromLevel <= to && b.ToLevel > to) == true)
                errors.Add("E-e28-blm-range splits an existing bracket");
            // ValidateSpec stores parsed expressions. Detach retained entries before checking.
            kept = JsonSerializer.SerializeToElement(kept, Json.Options).Deserialize<List<SpecBracket>>(Json.Options)!;
            kept.AddRange(overlay.Brackets);
            merged = new SpecRotationFile { SchemaVersion = 1, Job = "BLM", Rule = (kit.Spec?.Rule is { } r ? r + " + " : "") + RuleTag,
                Note = kit.Spec?.Note, Brackets = kept.OrderBy(b => b.FromLevel).ToList() };
        }
        if (errors.Count > 0) throw new JobDataException(errors);   // never half-apply
        var staged = new SkillCatalog
        {
            SchemaVersion = catalog.SchemaVersion,
            Jobs = catalog.Jobs, Abilities = [.. catalog.Abilities],
            Builds = catalog.Builds, JobQuests = catalog.JobQuests, JobQuestIndex = catalog.JobQuestIndex,
            QuestRewards = catalog.QuestRewards, NativeItems = catalog.NativeItems
        };
        foreach (var (index, ability) in replacements) staged.Abilities[index] = ability;
        try { staged.Validate(); }
        catch (Exception e) when (e is InvalidDataException or RuleException)
        { throw new JobDataException(["E-e28-blm-catalog " + e.Message]); }
        errors.AddRange(StrategyConditions.ValidateSpec(staged, job, merged!).Select(e => "BLM e28: " + e));
        if (errors.Count > 0) throw new JobDataException(errors);
        foreach (var (index, ability) in replacements) catalog.Abilities[index] = ability;
        kit.Spec = merged;
        return true;
    }
}
