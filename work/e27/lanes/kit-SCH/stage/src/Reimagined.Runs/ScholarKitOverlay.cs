using System.Text.Json;
using System.Text.Json.Nodes;

namespace Reimagined.Runs;

/// <summary>
/// E28 kit lane SCH 學者 (work/e27/lanes/kit-SCH): merges data/jobs/e28-kits/SCH into an already loaded catalog. Inert unless the
/// environment switch OF_E28_KIT_SCH=1 is set (or a caller passes force, as tests/Reimagined.SchKit.Checks does). It
/// <list type="bullet">
/// <item>adds the abilities of abilities.json and replaces the SCH-only abilities listed in overlay.json replaceAbilities (same ids);</item>
/// <item>extends SCH allowedSkillIds / requiredRoleAbilityIds (and removes the listed role ids);</item>
/// <item>re-runs the catalog validation and the sheet quest lock (Action.UnlockLink -> RequiredQuestId);</item>
/// <item>replaces the SCH kit (kit.json) and spec rotation (spec-rotation.json), validated with the same rules JobData.Apply uses,
/// and binds the level tables from the generated TC records.</item>
/// </list>
/// Any error throws <see cref="JobDataException"/>: invalid overlay data never loads half-applied.
/// Hook (one line, work/e27/lanes/kit-SCH/HOOKS.md H0): JobData.LoadManifest after Apply(catalog, jobsDirectory).
/// </summary>
public static class ScholarKitOverlay
{
    public const string Switch = "OF_E28_KIT_SCH";
    public const string JobId = "SCH";

    public static bool Enabled => Environment.GetEnvironmentVariable(Switch) == "1";

    /// <summary>Applies the overlay when the switch is on. Returns true when applied.</summary>
    public static bool ApplyIfEnabled(SkillCatalog catalog, string jobsDirectory) => Enabled && Apply(catalog, jobsDirectory);

    public static bool Apply(SkillCatalog catalog, string jobsDirectory)
    {
        var dir = Path.Combine(jobsDirectory, "e28-kits", JobId);
        var overlayPath = Path.Combine(dir, "overlay.json");
        if (!File.Exists(overlayPath)) throw new JobDataException([$"E28-SCH: {overlayPath} missing"]);
        if (!catalog.Jobs.Any(j => j.Id == JobId)) return false;   // a catalog without SCH (for example a test subset) stays unchanged
        var overlay = JsonNode.Parse(File.ReadAllText(overlayPath))!.AsObject();
        var errors = new List<string>();
        var job = catalog.Job(JobId);

        // 1. abilities: replacements keep their id; new ones must not exist yet
        foreach (var node in overlay["replaceAbilities"]!.AsArray())
        {
            var ability = node.Deserialize<AbilityDefinition>(Json.Options)!;
            var index = catalog.Abilities.FindIndex(a => a.Id == ability.Id);
            if (index < 0) { errors.Add($"E28-SCH replace: unknown ability {ability.Id}"); continue; }
            if (!catalog.Abilities[index].JobIds.SequenceEqual(ability.JobIds) || !ability.JobIds.SequenceEqual([JobId]))
                errors.Add($"E28-SCH replace: {ability.Id} is not an SCH-only ability");
            catalog.Abilities[index] = ability;
        }
        var part = JsonSerializer.Deserialize<SkillCatalog>(File.ReadAllText(Path.Combine(dir, (string)overlay["abilities"]!)), Json.Options)!;
        foreach (var ability in part.Abilities)
        {
            if (catalog.Abilities.Any(a => a.Id == ability.Id)) { errors.Add($"E28-SCH add: {ability.Id} already exists"); continue; }
            if (!ability.JobIds.SequenceEqual([JobId])) errors.Add($"E28-SCH add: {ability.Id} must be SCH-only");
            catalog.Abilities.Add(ability);
        }
        if (part.Jobs.Count > 0 || part.Builds.Count > 0) errors.Add("E28-SCH: abilities.json may hold abilities only");

        // 2. job lists
        static IEnumerable<string> Ids(JsonNode? n) => n?.AsArray().Select(x => (string)x!) ?? [];
        foreach (var id in Ids(overlay["addAllowedSkillIds"])) if (!job.AllowedSkillIds.Contains(id)) job.AllowedSkillIds.Add(id);
        foreach (var id in Ids(overlay["addRequiredRoleAbilityIds"])) if (!job.RequiredRoleAbilityIds.Contains(id)) job.RequiredRoleAbilityIds.Add(id);
        foreach (var id in Ids(overlay["removeRequiredRoleAbilityIds"])) job.RequiredRoleAbilityIds.Remove(id);
        if (errors.Count > 0) throw new JobDataException(errors);

        // 3. catalog rules (unknown gameplay keys, references, cycles) and the sheet quest lock
        try { catalog.Validate(); }
        catch (InvalidDataException e) { throw new JobDataException([$"E28-SCH catalog: {e.Message}"]); }
        errors.AddRange(JobData.ApplyQuestLocks(catalog, jobsDirectory));

        // 4. kit and spec, validated like JobData.Apply
        if (!catalog.Kits.TryGetValue(JobId, out var current) || current.Generated is null || current.Curated is null)
            throw new JobDataException(["E28-SCH: the SCH kit was not applied by JobData.Apply"]);
        var kit = JsonSerializer.Deserialize<JobKit>(File.ReadAllText(Path.Combine(dir, (string)overlay["kit"]!)), Json.Options)!;
        errors.AddRange(JobData.Validate(catalog, job, current.Generated, current.Curated, kit).Select(e => "E28-SCH kit: " + e));
        var spec = StrategyConditions.ReadSpec(Path.Combine(dir, (string)overlay["spec"]!));
        errors.AddRange(StrategyConditions.ValidateSpec(catalog, job, spec).Select(e => "E28-SCH spec: " + e));
        foreach (var bracket in spec.Brackets)
            foreach (var (list, entries) in bracket.Lists())
                foreach (var entry in entries.Where(e => catalog.Abilities.Any(a => a.Id == e.Do)))
                    if (catalog.Ability(entry.Do).MinPermanentLevel > bracket.ToLevel)
                        errors.Add($"E28-SCH spec: {bracket.FromLevel}.{list} {entry.Do} unlocks at Lv{catalog.Ability(entry.Do).MinPermanentLevel} > Lv{bracket.ToLevel}");
        if (errors.Count > 0) throw new JobDataException(errors);
        kit.Generated = current.Generated;
        kit.Curated = current.Curated;
        kit.Strategy = current.Strategy;
        kit.Spec = spec;
        catalog.Kits[JobId] = kit;
        foreach (var binding in kit.LevelBindings)
        {
            var table = JobData.LevelTable(current.Generated.Actions[binding.ActionId], binding, current.Curated);
            foreach (var (key, levels) in table) catalog.SetLevelValues(JobId, binding.AbilityId, key, levels);
        }
        // the flat catalog value must equal the TC table at the grant level (JobData.CheckValues rule, for this job's bindings)
        foreach (var binding in kit.LevelBindings)
        {
            var ability = catalog.Ability(binding.AbilityId);
            foreach (var key in binding.Keys.Keys)
                if (catalog.LevelValueTables.TryGetValue((JobId, ability.Id), out var keys) && keys.TryGetValue(key, out var levels) &&
                    SkillCatalog.At(levels, ability.MinPermanentLevel) is { } expected &&
                    (!ability.Gameplay.TryGetProperty(key, out var flat) || flat.ValueKind != JsonValueKind.Number || Math.Abs(flat.GetDouble() - expected) > 0.001))
                    errors.Add($"E28-SCH value: {ability.Id}.{key} catalog value differs from TC {expected} at Lv{ability.MinPermanentLevel}");
        }
        if (errors.Count > 0) throw new JobDataException(errors);
        return true;
    }
}
