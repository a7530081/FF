using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E27 lane data-role-actions: role actions (職能技能, Action rows whose ClassJobCategory is a role category) that the hand catalogs
/// do not carry yet. Reads data/jobs/role-actions/catalog-extension.json and, before <see cref="JobData.Apply"/> validates the
/// catalog against the generated TC action records, (1) adds the new abilities, (2) widens the job list of existing role abilities
/// (for example caster.swiftcast for ACN/SMN) and (3) appends the role abilities to each present job's RequiredRoleAbilityIds, the
/// list <c>RunService.ReconcileGrantedAbilities</c> grants by level. Jobs absent from the loaded catalog are skipped (DRK, GNB, ...).
/// Switch: Only OF_ROLE_ACTIONS=1 opts in. A missing extension file also leaves it unchanged.
/// Values are checked afterwards by JobData.Apply (E-grant-level, E-cast, E-recast against data/jobs/generated) and by
/// tools/job_audit/check_role_actions.py.
/// </summary>
public static class RoleActionCatalog
{
    public const string ExtensionFile = "role-actions/catalog-extension.json";
    public const string SwitchVariable = "OF_ROLE_ACTIONS";

    public static bool Enabled => Environment.GetEnvironmentVariable(SwitchVariable) == "1";

    /// <summary>Applies the extension; returns the number of (job, ability) grants added (0 when off or absent).</summary>
    public static int Extend(SkillCatalog catalog, string jobsDirectory)
    {
        if (!Enabled) return 0;
        var path = Path.Combine(jobsDirectory, ExtensionFile);
        if (!File.Exists(path)) return 0;
        var extension = JsonSerializer.Deserialize<RoleActionExtension>(File.ReadAllText(path), Json.Options)
            ?? throw new InvalidDataException("Empty role-action extension: " + path);
        var grants = Apply(catalog, extension);
        catalog.RoleActionsLoaded = true;
        return grants;
    }

    /// <summary>Entries skipped by the last <see cref="Apply"/> because the catalog already covers them (printed as ROLE-ACTIONS skip).</summary>
    public static List<string> LastSkipped { get; } = [];

    /// <summary>
    /// Overlap with abilities that other work adds to the hand catalogs later is not an error: an ability id that already exists, or
    /// a job that already owns the same TC action through another ability, is skipped and reported, so the host still starts.
    /// Only a malformed extension (version, an entry with no single source action) refuses to load.
    /// </summary>
    public static int Apply(SkillCatalog catalog, RoleActionExtension extension)
    {
        if (extension.SchemaVersion != 1) throw new InvalidDataException("Unsupported role-action extension version.");
        LastSkipped.Clear();
        void Skip(string note) { LastSkipped.Add(note); Console.Error.WriteLine("ROLE-ACTIONS skip " + note); }
        var errors = new List<string>();
        foreach (var ability in extension.Abilities)
        {
            if (ability.SourceActionIds.Count != 1) { errors.Add($"E-role-source {ability.Id}: exactly one TC action expected"); continue; }
            if (catalog.Abilities.Any(a => a.Id == ability.Id)) { Skip($"{ability.Id}: already in the catalog (kept the catalog's)"); continue; }
            catalog.Abilities.Add(ability);
        }
        if (errors.Count > 0) throw new JobDataException(errors);
        foreach (var widen in extension.JobIdAdditions)
        {
            var ability = catalog.Abilities.FirstOrDefault(a => a.Id == widen.AbilityId);
            if (ability is null) { Skip($"{widen.AbilityId}: unknown ability, jobIds not widened"); continue; }
            foreach (var job in widen.JobIds.Where(j => !ability.JobIds.Contains(j))) ability.JobIds.Add(job);
        }
        var added = 0;
        foreach (var grant in extension.Grants)
        {
            var job = catalog.Jobs.FirstOrDefault(j => j.Id == grant.Job);
            if (job is null) continue;                       // job not loaded on this route (for example DRK)
            foreach (var id in grant.AbilityIds)
            {
                var ability = catalog.Abilities.FirstOrDefault(a => a.Id == id);
                if (ability is null) { Skip($"{grant.Job}: unknown ability {id}"); continue; }
                if (!job.CanUseClassSkill(ability)) { Skip($"{grant.Job}: {id} jobIds do not include the job"); continue; }
                if (job.RequiredRoleAbilityIds.Contains(id)) continue;
                // One TC action per job: a job that already owns another ability for the same action keeps it (no duplicate grant).
                var owned = job.CoreAbilityIds.Concat(job.RequiredRoleAbilityIds).Concat(job.AllowedSkillIds)
                    .Select(o => catalog.Abilities.FirstOrDefault(a => a.Id == o)).Where(a => a is not null && a.Id != id);
                if (owned.Any(o => o!.SourceActionIds.Intersect(ability.SourceActionIds).Any()))
                { Skip($"{grant.Job}: action {ability.SourceActionIds[0]} already owned through another ability"); continue; }
                job.RequiredRoleAbilityIds.Add(id);
                added++;
            }
        }
        catalog.Validate();
        return added;
    }
}

public sealed class RoleActionExtension
{
    public int SchemaVersion { get; init; } = 1;
    public List<AbilityDefinition> Abilities { get; init; } = [];
    public List<RoleJobIdAddition> JobIdAdditions { get; init; } = [];
    public List<RoleGrant> Grants { get; init; } = [];
    [System.Text.Json.Serialization.JsonExtensionData] public Dictionary<string, JsonElement>? AdditionalData { get; init; }
}

public sealed class RoleJobIdAddition
{
    public string AbilityId { get; init; } = "";
    public List<string> JobIds { get; init; } = [];
    [System.Text.Json.Serialization.JsonExtensionData] public Dictionary<string, JsonElement>? AdditionalData { get; init; }
}

public sealed class RoleGrant
{
    public string Job { get; init; } = "";
    public List<string> AbilityIds { get; init; } = [];
    [System.Text.Json.Serialization.JsonExtensionData] public Dictionary<string, JsonElement>? AdditionalData { get; init; }
}
