using System.Text.Json;
using System.Text.Json.Serialization;

namespace Reimagined.Runs;

public sealed class SkillCatalog
{
    [System.Text.Json.Serialization.JsonIgnore]
    public bool RoleActionsLoaded { get; internal set; }
    public int SchemaVersion { get; init; } = 1;
    public List<JobDefinition> Jobs { get; init; } = [];
    public List<AbilityDefinition> Abilities { get; init; } = [];
    public List<BuildDefinition> Builds { get; init; } = [];
    public List<JobQuestDefinition> JobQuests { get; init; } = [];
    public List<JobQuestSource> JobQuestIndex { get; init; } = [];
    public List<QuestReward> QuestRewards { get; init; } = [];
    public List<NativeItem> NativeItems { get; init; } = [];
    /// <summary>Curated engine data per job (resources, traits, bindings); filled by <see cref="JobData.Apply"/>.</summary>
    [JsonIgnore] public Dictionary<string, JobKit> Kits { get; } = new(StringComparer.Ordinal);
    /// <summary>(job, ability) -> gameplay key -> level -> value, from the generated TC brackets and curated adaptations.</summary>
    [JsonIgnore] public Dictionary<(string Job, string Ability), Dictionary<string, SortedList<int, double>>> LevelValueTables { get; } = [];

    public void SetLevelValues(string jobId, string abilityId, string key, SortedList<int, double> levels)
    {
        if (!LevelValueTables.TryGetValue((jobId, abilityId), out var keys))
            LevelValueTables[(jobId, abilityId)] = keys = new(StringComparer.Ordinal);
        keys[key] = levels;
    }

    /// <summary>The value of a bound gameplay key for a job at a level; the job's own table, then its base class table.</summary>
    public bool TryLevelValue(string jobId, string abilityId, string key, int level, out double value)
    {
        value = 0;
        foreach (var id in new[] { jobId, Jobs.FirstOrDefault(j => j.Id == jobId)?.BaseJobId })
            if (id is not null && LevelValueTables.TryGetValue((id, abilityId), out var keys) && keys.TryGetValue(key, out var levels) &&
                At(levels, level) is { } found) { value = found; return true; }
        return false;
    }

    public static double? At(SortedList<int, double> levels, int level)
    {
        double? result = null;
        foreach (var (from, value) in levels) { if (from > level) break; result = value; }
        return result;
    }

    public static SkillCatalog Load(string path, params string[] additionalPaths)
    {
        static SkillCatalog Read(string file) => JsonSerializer.Deserialize<SkillCatalog>(File.ReadAllText(file), Json.Options)
            ?? throw new InvalidDataException($"The skill catalog is empty: {file}");
        var catalog = Read(path);
        foreach (var file in additionalPaths)
        {
            var part = Read(file);
            if (part.SchemaVersion != catalog.SchemaVersion) throw new InvalidDataException($"Incompatible skill catalog: {file}");
            catalog.Jobs.AddRange(part.Jobs);
            catalog.Abilities.AddRange(part.Abilities);
            catalog.Builds.AddRange(part.Builds);
            catalog.JobQuests.AddRange(part.JobQuests);
            catalog.JobQuestIndex.AddRange(part.JobQuestIndex);
            catalog.QuestRewards.AddRange(part.QuestRewards);
            catalog.NativeItems.AddRange(part.NativeItems);
        }
        // A playable chain whose class file is not part of this load (for example GLA/PLD before the host loads
        // gladiator-starter.json) stays inactive instead of failing the whole catalogue.
        for (var i = 0; i < catalog.JobQuests.Count; i++)
            if (catalog.JobQuests[i] is { QualificationOnly: false, BaseJobId.Length: > 0 } q && !catalog.Jobs.Any(job => job.Id == q.BaseJobId))
                catalog.JobQuests[i] = q with { QualificationOnly = true, EnrollsJobId = null };
        for (var i = 0; i < catalog.JobQuestIndex.Count; i++)
            if (catalog.JobQuestIndex[i] is { Playable: true } row && !catalog.Jobs.Any(job => job.Id == row.JobId))
                catalog.JobQuestIndex[i] = row with { Playable = false };
        catalog.Validate();
        return catalog;
    }

    [JsonIgnore] public ArtisanCatalog? Artisans { get; private set; }

    public void AttachArtisans(string projectRoot, ItemCatalog items)
    {
        if (!QuestCatalog.DohEnabled) return;
        var production = ArtisanCatalog.Load(projectRoot, items);
        production.Validate(this);
        Artisans = production;
    }

    // A saved crafter in town or gatherer in the field may resume without reopening enrollment or action access.
    private readonly System.Collections.Concurrent.ConcurrentDictionary<string, JobDefinition> passiveVisitors = new(StringComparer.Ordinal);
    internal void RememberPassiveVisitor(string id)
    {
        if (Artisans != null || !ArtisanCatalog.IsClass(id) || passiveVisitors.ContainsKey(id)) return;
        var c = QuestCatalog.DohClasses.Single(j => j.Abbr == id);
        passiveVisitors[id] = new JobDefinition { Id = id, Name = c.Name, SourceClassJobId = c.Id,
            ProgressionTrackId = id, IsArtisan = true, PartyRole = c.Id < 16 ? "crafter" : "gatherer",
            RequiredUnlocks = ["artisan-enrollment"] };
    }

    public JobDefinition Job(string id) => Jobs.SingleOrDefault(job => job.Id == id)
        ?? Artisans?.Find(id)?.Job
        ?? passiveVisitors.GetValueOrDefault(id)
        ?? throw new RuleException("unknown-job", id);
    public AbilityDefinition Ability(string id) => Abilities.SingleOrDefault(ability => ability.Id == id)
        ?? throw new RuleException("unknown-ability", id);
    public BuildDefinition Build(string id) => Builds.SingleOrDefault(build => build.Id == id)
        ?? throw new RuleException("unknown-build", id);

    public string ProgressionTrack(string jobId)
    {
        // Persisted artisan levels remain readable when the opt-in catalogue is disabled.
        if (Artisans is null && ArtisanCatalog.IsClass(jobId)) return jobId;
        var job = Job(jobId);
        return job.ProgressionTrackId ?? job.BaseJobId ?? job.Id;
    }

    public void Validate()
    {
        if (SchemaVersion != 1) throw new InvalidDataException("Unsupported skill catalog version.");
        RequireUnique(Jobs.Select(job => job.Id), "job");
        Artisans?.Validate(this);
        RequireUnique(Abilities.Select(ability => ability.Id), "ability");
        RequireUnique(Builds.Select(build => build.Id), "build");
        RequireUnique(NativeItems.Select(item => item.Id),"native item");
        if (QuestRewards.GroupBy(q=>q.QuestId).Any(g=>g.Count()!=1) || QuestRewards.Any(q=>q.Gil<0 ||
            q.Fixed.Concat(q.Options).Any(g=>g.Quantity<1 || !NativeItems.Any(i=>i.Id==g.ItemKey))))
            throw new InvalidDataException("Invalid quest reward.");
        if (JobQuests.GroupBy(q => q.QuestId).Any(group => group.Count()!=1) ||
            JobQuests.Any(q => q.QuestId<=0 || q.Issuer.Id<=0 || q.Receiver.Id<=0 ||
                q.RequiredClassQuestId!=0 && !JobQuests.Any(previous => previous.QuestId==q.RequiredClassQuestId) ||
                !q.QualificationOnly && (!Jobs.Any(job=>job.Id==q.BaseJobId) ||
                    q.Kind=="promotion" && !Jobs.Any(job=>job.Id==q.TargetJobId))))
            throw new InvalidDataException("Invalid native job quest chain.");
        foreach (var q in JobQuests.Where(q=>q.ObjectiveSteps is {Count:>0}))
        {
            var steps = q.ObjectiveSteps!;
            RequireUnique(steps.Select(s=>s.Id),"job quest step");
            if (q.RequiredActions!=0 || steps.Any(s=>string.IsNullOrWhiteSpace(s.Label) ||
                s.ObjectId<=0 || s.TerritoryId<=0 || s.LevelRow<=0 || s.Position is not {Length:3} || s.Position.Any(v=>!double.IsFinite(v))) ||
                q.TurnInEventItemId>0 && !steps.Any(s=>s.GrantsEventItemId==q.TurnInEventItemId))
                throw new InvalidDataException($"Invalid native objectives for quest {q.QuestId}.");
        }
        foreach (var job in Jobs)
        {
            if (job.PromotionLevel < 1) throw new InvalidDataException($"Invalid promotion level for {job.Id}.");
            if (job.ManaPerThreeSeconds is < 0 or > 10000 ||
                (job.StartingTownId is null) != (job.StarterEquipmentId is null))
                throw new InvalidDataException($"Invalid starter or resource settings for {job.Id}.");
            if (job.BaseJobId is not null) Job(job.BaseJobId);
            if (job.ProgressionTrackId is not null) Job(job.ProgressionTrackId);
            foreach (var required in job.RequiredJobLevels)
            {
                Job(required.Key);
                if (required.Value < 1) throw new InvalidDataException($"Invalid job unlock level for {job.Id}.");
            }
            foreach (var id in job.CoreAbilityIds.Concat(job.RequiredRoleAbilityIds).Concat(job.AllowedSkillIds)) Ability(id);
            if (job.AllowedSkillIds.Count == 0)
                throw new InvalidDataException($"E-pool-empty: {job.Id} allows no skills; an empty list never means 'allow all'.");
        }
        foreach (var ability in Abilities)
        {
            if (ability.MinPermanentLevel < 1 || ability.Rank < 1 || ability.MaxRank < 1 ||
                ability.Weight <= 0 || ability.EffectiveSlotCost < 0 || ability.EffectiveSlotCost > 6)
                throw new InvalidDataException($"Invalid ability bounds for {ability.Id}.");
            foreach (var id in ability.JobIds) Job(id);
            foreach (var id in ability.RequiresAll.Concat(ability.RequiresAny).Concat(ability.RequiredRanks.Keys).Concat(ability.Replaces)) Ability(id);
            if (ability.Enhances is not null) Ability(ability.Enhances);
            if (ability.Category == AbilityCategory.Evolution && ability.Replaces.Count == 0)
                throw new InvalidDataException($"Evolution {ability.Id} requires an explicit replacement.");
            if (ability.Replaces.Contains(ability.Id) || ability.RequiresAll.Contains(ability.Id) || ability.RequiresAny.Contains(ability.Id))
                throw new InvalidDataException($"Self dependency on {ability.Id}.");
            if (ability.RequiredRanks.Any(pair => pair.Value < 1))
                throw new InvalidDataException($"Invalid required rank for {ability.Id}.");
            if (ability.Gameplay.ValueKind == JsonValueKind.Object &&
                ability.Gameplay.EnumerateObject().Select(p => p.Name).FirstOrDefault(name => !OptionalJobCatalog.TryGameplayKey(ability, name, out _)) is { } unknown)
                throw new InvalidDataException($"E-handler: gameplay key {unknown} of {ability.Id} has no engine handler.");
        }
        foreach (var ability in Abilities) CheckDependencyCycle(ability.Id, [], []);
        foreach (var build in Builds)
        {
            if (!double.IsFinite(build.ApproachDistance) || build.ApproachDistance is < 0 or > 25)
                throw new InvalidDataException($"Invalid approach distance for {build.Id}.");
            if (build.JobIds.Count == 0) throw new InvalidDataException($"Build {build.Id} has no jobs.");
            if (!double.IsFinite(build.HealBelowHealthFraction) || build.HealBelowHealthFraction is < 0 or > 1)
                throw new InvalidDataException($"Invalid healing threshold for {build.Id}.");
            foreach (var id in build.JobIds) Job(id);
            foreach (var id in build.StartingAbilityIds.Concat(build.AbilityPriority)) Ability(id);
        }
    }

    private void CheckDependencyCycle(string id, HashSet<string> path, HashSet<string> visited)
    {
        if (visited.Contains(id)) return;
        if (!path.Add(id)) throw new InvalidDataException($"Ability dependency cycle at {id}.");
        var ability = Ability(id);
        foreach (var required in ability.RequiresAll.Concat(ability.RequiresAny).Concat(ability.RequiredRanks.Keys).Concat(ability.Replaces))
            CheckDependencyCycle(required, path, visited);
        path.Remove(id);
        visited.Add(id);
    }

    private static void RequireUnique(IEnumerable<string> ids, string kind)
    {
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var id in ids)
            if (string.IsNullOrWhiteSpace(id) || !seen.Add(id))
                throw new InvalidDataException($"Empty or duplicate {kind} ID.");
    }
}

public sealed class JobDefinition
{
    public string PartyRole { get; init; } = "damage";
    public string Id { get; init; } = "";
    public string Name { get; init; } = "";
    public int SourceClassJobId { get; init; }
    public string? StartingTownId { get; init; }
    public string? StarterEquipmentId { get; init; }
    /// <summary>Visible weapon of an AI companion for a class that has no starter weapon (it is obtained by quest, not at the start).</summary>
    public string? CompanionWeaponId { get; init; }
    public string? CompanionWeapon => StarterEquipmentId ?? CompanionWeaponId;
    public int ManaPerThreeSeconds { get; init; }
    public string? BaseJobId { get; init; }
    public string? ProgressionTrackId { get; init; }
    public int PromotionLevel { get; init; } = 1;
    public List<string> RequiredUnlocks { get; init; } = [];
    public Dictionary<string, int> RequiredJobLevels { get; init; } = [];
    public List<string> CoreAbilityIds { get; init; } = [];
    public List<string> RequiredRoleAbilityIds { get; init; } = [];
    public List<string> AllowedSkillIds { get; init; } = [];
    /// <summary>The curated draft pool (allowed pool abilities that the reviewed curated file offers). Null until job data is applied.</summary>
    public List<string>? DraftPoolIds { get; set; }
    [JsonIgnore] public bool IsArtisan { get; internal init; }
    public bool CanUseClassSkill(AbilityDefinition ability) =>
        !IsArtisan && (ability.JobIds.Count == 0 || ability.JobIds.Contains(Id) ||
        BaseJobId is { } parent && ability.JobIds.Contains(parent) && AllowedSkillIds.Contains(ability.Id));
    [JsonExtensionData]
    public Dictionary<string, JsonElement>? AdditionalData { get; init; }
}

public enum AbilityCategory { Active, Passive, Evolution, Innate, Tactical, Limit, Relic, Enhancement }

public sealed class AbilityDefinition
{
    public string Id { get; init; } = "";
    public string Name { get; init; } = "";
    public List<int> SourceActionIds { get; init; } = [];
    public AbilityCategory Category { get; init; }
    public List<string> JobIds { get; init; } = [];
    public int MinPermanentLevel { get; init; } = 1;
    /// <summary>The quest that teaches the action (Action.UnlockLink -> Quest). Hand data may set it; JobData.ApplyQuestLocks fills it from the
    /// installed TC Action sheet for every ability whose primary source action has an UnlockLink (E22 original-quest-lock-v1).</summary>
    public int RequiredQuestId { get; set; }
    public string? FamilyId { get; init; }
    public int Rank { get; init; } = 1;
    public int MaxRank { get; init; } = 1;
    public List<string> RequiresAll { get; init; } = [];
    public List<string> RequiresAny { get; init; } = [];
    public Dictionary<string, int> RequiredRanks { get; init; } = [];
    public List<string> Replaces { get; init; } = [];
    public string? Enhances { get; init; }
    public int? SlotCost { get; init; }
    public List<string> Tags { get; init; } = [];
    public double Weight { get; init; } = 1;
    public JsonElement Gameplay { get; init; } = JsonSerializer.SerializeToElement(new Dictionary<string, object>());
    [JsonExtensionData]
    public Dictionary<string, JsonElement>? AdditionalData { get; init; }
    public string Family => FamilyId ?? Id;
    public bool UsesActiveSlot => Category is AbilityCategory.Active or AbilityCategory.Evolution;
    public bool UsesPassiveSlot => Category is AbilityCategory.Passive or AbilityCategory.Relic;
    public bool IsPoolAbility => Category is AbilityCategory.Active or AbilityCategory.Passive or
        AbilityCategory.Evolution or AbilityCategory.Relic or AbilityCategory.Enhancement;
    public int EffectiveSlotCost => SlotCost ?? (UsesActiveSlot || UsesPassiveSlot ? 1 : 0);
}

public sealed class BuildDefinition
{
    public double ApproachDistance { get; init; } = 18;
    public string Id { get; init; } = "";
    public List<string> JobIds { get; init; } = [];
    public List<string> StartingAbilityIds { get; init; } = [];
    public List<string> PreferredTags { get; init; } = [];
    public List<string> PreferredFamilyIds { get; init; } = [];
    public List<string> AbilityPriority { get; init; } = [];
    public string BurstPolicy { get; init; } = "contextual";
    public double HealBelowHealthFraction { get; init; }
    public JsonElement ResourcePolicy { get; init; } = JsonSerializer.SerializeToElement(new Dictionary<string, object>());
    public List<string> EvolutionRoute { get; init; } = [];
    [JsonExtensionData]
    public Dictionary<string, JsonElement>? AdditionalData { get; init; }
    public bool Prefers(AbilityDefinition ability) => PreferredFamilyIds.Contains(ability.Family) ||
        ability.Tags.Any(PreferredTags.Contains);
}

internal static class Json
{
    public static readonly JsonSerializerOptions Options = Create();
    private static JsonSerializerOptions Create()
    {
        var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
            PropertyNameCaseInsensitive = true, WriteIndented = true };
        options.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        return options;
    }
}

public sealed class RuleException(string code, string message) : Exception(message)
{
    public string Code { get; } = code;
}
