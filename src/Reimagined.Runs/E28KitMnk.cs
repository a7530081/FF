using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E27 lane kit-MNK (E28 kits): optional per-job kit overlay from data/jobs/e28-kits/&lt;JOB&gt;/. Inert unless the environment variable
/// <c>OF_E28_KITS</c> (comma list of job ids, for example "MNK") names the job, or <see cref="Apply(SkillCatalog,string,IEnumerable{string})"/>
/// is called with it. For a named job it
/// <list type="number">
/// <item>adds the abilities of <c>abilities.json</c> whose id is not in the catalog yet (an id another file already defines is kept as it is)
/// and appends <c>allowedSkillIdsAdd</c> to the job's allowed list, then re-runs the catalog validation and the quest locks
/// (Action.UnlockLink, <see cref="JobData.ApplyQuestLocks"/>);</item>
/// <item>replaces the job kit with <c>kit.json</c> (same schema as data/jobs/curated/&lt;job&gt;.kit.json) and its spec rotation with
/// <c>spec-rotation.json</c>, validated by the same <see cref="JobData.Validate"/> / <see cref="StrategyConditions.ValidateSpec"/> as the
/// curated files; the curated override file and the strategy file of the job are kept;</item>
/// <item>rebuilds the job's level tables from the kit's level bindings and re-checks the flat catalog values against them.</item>
/// </list>
/// Invalid overlay data refuses to load (<see cref="JobDataException"/>), as the curated files do. Hook: one line in JobData.LoadManifest.
/// </summary>
public static class E28KitMnk
{
    public const string Directory = "e28-kits";
    public const string Switch = "OF_E28_KITS";

    /// <summary>The jobs named by OF_E28_KITS (empty when unset).</summary>
    public static IReadOnlyList<string> Enabled() =>
        (Environment.GetEnvironmentVariable(Switch) ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Select(j => j.ToUpperInvariant()).Distinct().ToArray();

    public static void Apply(SkillCatalog catalog, string jobsDirectory) => Apply(catalog, jobsDirectory, Enabled());

    public static void Apply(SkillCatalog catalog, string jobsDirectory, IEnumerable<string> jobIds)
    {
        var errors = new List<string>();
        foreach (var jobId in jobIds)
        {
            var dir = Path.Combine(jobsDirectory, Directory, jobId);
            if (!System.IO.Directory.Exists(dir)) { errors.Add($"E28-kit {jobId}: no folder {dir}"); continue; }
            var job = catalog.Jobs.FirstOrDefault(j => j.Id == jobId);
            if (job is null) { errors.Add($"E28-kit {jobId}: unknown job"); continue; }
            foreach (var name in new[] { "abilities.json", "kit.json", "spec-rotation.json" })
                if (!File.Exists(Path.Combine(dir, name))) throw new JobDataException([$"E28-kit {jobId}: missing {name}"]);
            var part = JsonSerializer.Deserialize<E28KitAbilities>(File.ReadAllText(Path.Combine(dir, "abilities.json")), Json.Options)
                ?? throw new InvalidDataException("empty " + dir);
            if (part.Job != jobId) { errors.Add($"E28-kit {jobId}: abilities.json job {part.Job}"); continue; }
            foreach (var ability in part.Abilities)
                if (!catalog.Abilities.Any(a => a.Id == ability.Id)) catalog.Abilities.Add(ability);
            foreach (var id in part.AllowedSkillIdsAdd)
                if (!job.AllowedSkillIds.Contains(id)) job.AllowedSkillIds.Add(id);
        }
        if (errors.Count > 0) throw new JobDataException(errors);
        catalog.Validate();
        errors.AddRange(JobData.ApplyQuestLocks(catalog, jobsDirectory));
        foreach (var jobId in jobIds)
        {
            var job = catalog.Job(jobId);
            var dir = Path.Combine(jobsDirectory, Directory, jobId);
            var abbr = jobId.ToLowerInvariant();
            if (!catalog.Kits.TryGetValue(jobId, out var previous) || previous.Curated is null || previous.Generated is null)
            { errors.Add($"E28-kit {jobId}: the curated kit did not load"); continue; }
            var kit = JsonSerializer.Deserialize<JobKit>(File.ReadAllText(Path.Combine(dir, "kit.json")), Json.Options)!;
            var jobErrors = JobData.Validate(catalog, job, previous.Generated, previous.Curated, kit);
            kit.Strategy = previous.Strategy;
            var specPath = Path.Combine(dir, "spec-rotation.json");
            if (File.Exists(specPath))
            {
                kit.Spec = StrategyConditions.ReadSpec(specPath);
                jobErrors.AddRange(StrategyConditions.ValidateSpec(catalog, job, kit.Spec));
            }
            errors.AddRange(jobErrors.Select(e => $"E28-kit {jobId}: {e}"));
            if (jobErrors.Count > 0) continue;
            kit.Generated = previous.Generated;
            kit.Curated = previous.Curated;
            catalog.Kits[jobId] = kit;
            foreach (var binding in kit.LevelBindings)
            {
                var table = JobData.LevelTable(previous.Generated.Actions[binding.ActionId], binding, previous.Curated);
                foreach (var (key, levels) in table) catalog.SetLevelValues(jobId, binding.AbilityId, key, levels);
                var ability = catalog.Ability(binding.AbilityId);
                foreach (var (key, levels) in table)
                {
                    if (ability.Gameplay.ValueKind != JsonValueKind.Object || !ability.Gameplay.TryGetProperty(key, out var flat) || flat.ValueKind != JsonValueKind.Number)
                    { errors.Add($"E28-kit {jobId}: E-value-missing {ability.Id}.{key}"); continue; }
                    if (SkillCatalog.At(levels, ability.MinPermanentLevel) is { } value && Math.Abs(value - flat.GetDouble()) > 0.001)
                        errors.Add($"E28-kit {jobId}: E-value {ability.Id}.{key} catalog {flat.GetDouble()} != TC {value} at grant Lv{ability.MinPermanentLevel}");
                }
            }
        }
        if (errors.Count > 0) throw new JobDataException(errors);
    }
}

public sealed class E28KitAbilities
{
    public int SchemaVersion { get; init; } = 1;
    public string Job { get; init; } = "";
    public string? Note { get; init; }
    public List<string> AllowedSkillIdsAdd { get; init; } = [];
    public List<AbilityDefinition> Abilities { get; init; } = [];
}
