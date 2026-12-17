using System.Runtime.CompilerServices;
using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Source metadata only. The required level belongs to the qualification quest,
/// the starting level to the job. Neither is a grant or a character's current progress.</summary>
public sealed record OptionalJobSource(int ClassJobId, int QuestId, int RequiredLevel, int StartingLevel, int SoulCrystalItemId)
{
    public string Selection { get; init; } = "";
}

/// <summary>
/// Opt-in isolated kit catalogue for simulation. Never passes a pack into LoadManifest,
/// modifies a regular catalogue, activates a quest or registers a class. Declared paths
/// are relative to the installed job data. The environment setting is a list of codes,
/// never a path. Refuse the complete selection on any missing or contradictory source.
/// </summary>
public static class OptionalJobCatalog
{
    public const string Flag = "OF_OPTIONAL_JOBS";

    private sealed record Pack(int ClassId, int Abilities, string Catalog, string Curated, string Kit, string Strategy, string Spec);

    private static readonly Dictionary<string, Pack> Packs = new(StringComparer.Ordinal)
    {
        ["DRK"] = new(32, 41, "catalog.json", "curated.json", "kit.json", "strategy.json", "spec-rotation.json"),
        ["MCH"] = new(31, 40, "mch-catalog.json", "mch.curated.json", "mch.kit.json", "mch.strategy.json", "mch.spec-rotation.json"),
        ["AST"] = new(33, 47, "astrologian.json", "ast.json", "ast.kit.json", "strategy.json", "ast.spec.json"),
        ["SAM"] = new(34, 39, "catalog.sam.json", "curated/sam.json", "curated/sam.kit.json", "strategies/sam.json", "spec-rotations/sam.json"),
        ["GNB"] = new(37, 43, "gnb-catalog.json", "curated/gnb.json", "curated/gnb.kit.json", "strategies/gnb.json", "spec-rotations/gnb.json"),
        ["DNC"] = new(38, 46, "dnc-catalog.json", "curated/dnc.json", "curated/dnc.kit.json", "strategies/dnc.json", "spec-rotations/dnc.json"),
        ["PCT"] = new(42, 42, "pct-catalog.json", "pct.curated.json", "pct.kit.json", "pct.strategy.json", "pct.spec-rotation.json"),
        ["RPR"] = new(39, 45, "rpr-kit.json", "curated/rpr.json", "curated/rpr.kit.json", "strategies/rpr.json", "spec-rotations/rpr.json"),
        // Tier B is an explicit alternative. Reject any request for both variants of the same job.
        ["SGE-B"] = new(40, 39, "tier-b/sge-catalog.json", "tier-b/curated/sge.json", "tier-b/curated/sge.kit.json", "tier-b/strategies/sge.json", "tier-b/spec-rotations/sge.json"),
        ["VPR-B"] = new(41, 44, "vpr-starter.tierB.json", "curated.vpr.json", "curated.vpr.kit.json", "strategies.vpr.json", "spec-rotations.vpr.json"),
        ["SGE"] = new(40, 32, "sge-catalog.json", "curated/sge.json", "curated/sge.kit.json", "strategies/sge.json", "spec-rotations/sge.json"),
        ["VPR"] = new(41, 44, "vpr-starter.tierA.json", "curated.vpr.json", "curated.vpr.kit.json", "strategies.vpr.json", "spec-rotations.vpr.json"),
    };

    // A code or a JSON key alone is insufficient to authorize a handler. Only objects created
    // during this explicit load are tagged. Weak keys do not retain discarded simulation worlds.
    private static readonly ConditionalWeakTable<AbilityDefinition, Pack> Abilities = new();
    private static readonly ConditionalWeakTable<JobDefinition, Pack> Jobs = new();
    private static readonly ConditionalWeakTable<SkillCatalog, Dictionary<string, OptionalJobSource>> Sources = new();

    public static OptionalJobSource? Source(SkillCatalog catalog, string job) =>
        Sources.TryGetValue(catalog, out var selected) ? selected.GetValueOrDefault(job) : null;

    public static bool TryGameplayKey(AbilityDefinition ability, string key, out GameplayKeys.Kind kind)
    {
        if (GameplayKeys.All.TryGetValue(key, out kind)) return true;
        return Abilities.TryGetValue(ability, out var pack) && PackKey(pack, key, out kind);
    }

    public static bool Known(JobDefinition job, string key) =>
        GameplayKeys.Known(key) || Jobs.TryGetValue(job, out var pack) && PackKey(pack, key, out _);

    private static bool PackKey(Pack pack, string key, out GameplayKeys.Kind kind)
    {
        GameplayKeys.Kind? resolved = (pack.ClassId, key) switch
        {
            (32, "gaugeCostWaivedByStatus" or "statusStackCost") => GameplayKeys.Kind.Parameter,
            (32, "shieldBreakStatus") => GameplayKeys.Kind.Behaviour,
            (31, "consumesStatusStack" or "overheatedGcdSeconds" or "cooldownReduction" or "freeWithStatus"
                or "summonFromGauge" or "endsSummon" or "petPotencyScalesWithGauge" or "startsWildfire"
                or "wildfirePotencyPerHit" or "wildfireMaxHits" or "levelStatus") => GameplayKeys.Kind.Parameter,
            (31, "detonates") => GameplayKeys.Kind.Behaviour,
            (34, "samGaugeByLevel" or "samComboGaugeByLevel" or "iaijutsuSen" or "forbidsStatus" or "levelStatuses"
                or "meikyoApplyStatus" or "startsGcd" or "samStatusPotency" or "comboPositionalPotency" or "castSecondsByLevel") => GameplayKeys.Kind.Parameter,
            (34, "senToKenki") => GameplayKeys.Kind.Behaviour,
            (34, "guaranteedCrit" or "morph") => GameplayKeys.Kind.Metadata,
            (39, "statusPotencyBonus" or "gaugePotencyScale" or "transitionStatus" or "removesStatuses" or "boundGauges" or "fillGauges")
                => GameplayKeys.Kind.Parameter,
            (41, "vprRequiresCombo" or "vprBoostStatus" or "vprBoostBonus" or "vprAlsoConsumes" or "vprCostWaiver")
                when pack == Packs["VPR-B"] => GameplayKeys.Kind.Parameter,
            (38, "dancer") => GameplayKeys.Kind.Behaviour,
            (40, "dotOnly") when pack == Packs["SGE-B"] => GameplayKeys.Kind.Parameter,
            (40, "preludeActionIds") when pack == Packs["SGE-B"] => GameplayKeys.Kind.Metadata,
            (42, "pctForbidsStatus" or "pctRequiresStatuses" or "pctRequiresGauge" or "pctRequiresStacks" or "pctPaletteCost"
                or "pctSpendsStack" or "pctClearsStatuses" or "pctSetsGauge" or "pctLevelStatuses" or "pctHyperphantasia"
                or "pctInstantOutOfCombat" or "pctInstantWithStatus" or "pctPartyHeal") => GameplayKeys.Kind.Parameter,
            (42, "pctCastUtility" or "pctDashMeters") => GameplayKeys.Kind.Behaviour,
            _ => null
        };
        kind = resolved.GetValueOrDefault();
        return resolved.HasValue;
    }

    public static SkillCatalog? Load(string jobsDirectory)
    {
        var selection = Environment.GetEnvironmentVariable(Flag)?.Trim();
        if (string.IsNullOrEmpty(selection) || selection == "0") return null;
        var names = selection.Split(',', StringSplitOptions.TrimEntries);
        if (names.Any(id => !Packs.ContainsKey(id)) || names.Select(name => Packs[name].ClassId).Distinct().Count() != names.Length)
            throw new InvalidDataException($"{Flag} requires a comma-separated list of distinct supported job codes.");

        var catalog = new SkillCatalog();
        var quests = Read<SkillCatalog>(Path.Combine(jobsDirectory, "job-quests.json"));
        var sources = new Dictionary<string, OptionalJobSource>(StringComparer.Ordinal);
        var kits = new List<(JobDefinition Job, GeneratedJob Generated, CuratedJob Curated, JobKit Kit)>();
        foreach (var name in names)
        {
            var pack = Packs[name];
            var id = name.EndsWith("-B", StringComparison.Ordinal) ? name[..^2] : name;
            var root = Path.Combine(jobsDirectory, "e28-kits", id);
            var part = Read<SkillCatalog>(Path.Combine(root, pack.Catalog));
            if (part.SchemaVersion != 1 || part.Jobs.Count != 1 || part.Jobs[0].Id != id ||
                part.Builds.Count != 1 || part.Abilities.Count != pack.Abilities || part.JobQuests.Count != 0 ||
                part.JobQuestIndex.Count != 0 || part.NativeItems.Count != 0 || part.QuestRewards.Count != 0)
                throw new InvalidDataException($"{id}: incompatible or incomplete optional skill catalogue.");
            var job = part.Jobs[0];
            var prefix = id.ToLowerInvariant() + ".";
            if (job.SourceClassJobId != pack.ClassId || job.BaseJobId != null || job.StartingTownId != null ||
                job.CompanionWeapon != null || job.ProgressionTrackId != null && job.ProgressionTrackId != id ||
                part.Abilities.Any(a => !a.Id.StartsWith(prefix, StringComparison.Ordinal) || a.JobIds is not [var owner] || owner != id) ||
                part.Builds.Any(b => !b.Id.StartsWith(prefix, StringComparison.Ordinal) || b.JobIds is not [var owner] || owner != id))
                throw new InvalidDataException($"{id}: foreign job binding or unexpected starter.");
            var actions = Path.Combine(jobsDirectory, "generated", id.ToLowerInvariant(), "actions.json");
            sources.Add(id, VerifySource(job, quests, actions) with { Selection = name });
            var generated = GeneratedJob.Read(actions);
            var kit = Read<JobKit>(Path.Combine(root, pack.Kit));
            if (name == "SGE-B") ResolveSageDotBinding(part, kit, generated);
            if (id == "SAM") ImportSamuraiRoleReferences(jobsDirectory, part, generated);
            if (generated.Job != id || part.Abilities.Any(a => a.SourceActionIds is not [var action] ||
                !generated.Actions.TryGetValue(action, out var row) || row.Name != a.Name || Math.Max(1, row.UnlockLevel) != a.MinPermanentLevel ||
                row.UnlockLink < 0 || row.UnlockLink > 0 && row.UnlockQuestStatus != "ok"))
                throw new InvalidDataException($"{id}: ability source, level, name or quest evidence is missing or inconsistent.");
            Jobs.Add(job, pack);
            foreach (var ability in part.Abilities) Abilities.Add(ability, pack);
            // Validate individually first. A dependency on another selected package must not make an invalid pack pass.
            part.Validate();
            catalog.Jobs.Add(job);
            catalog.Builds.AddRange(part.Builds);
            catalog.Abilities.AddRange(part.Abilities);
            kit.Strategy = StrategyConditions.Read(Path.Combine(root, pack.Strategy));
            kit.Spec = StrategyConditions.ReadSpec(Path.Combine(root, pack.Spec));
            kits.Add((job, generated, Read<CuratedJob>(Path.Combine(root, pack.Curated)), kit));
        }
        catalog.Validate();
        var errors = JobData.ApplyQuestLocks(catalog, jobsDirectory);
        foreach (var (job, generated, curated, kit) in kits)
            JobData.ApplyOptionalJob(catalog, job, generated, curated, kit, errors);
        if (errors.Count == 0) errors.AddRange(JobData.CheckOptionalJobValues(catalog));
        if (errors.Count != 0) throw new JobDataException(errors);
        Sources.Add(catalog, sources);
        return catalog;
    }

    // Job 40, action 37032 is a periodic-only area effect. The supplied B kit spells the source key
    // "dotPotency", but both TC brackets (82-84, 85-100) expose it as "potency". Correct only the
    // detached in-memory copy when the source still exhibits precisely this mismatch.
    private static void ResolveSageDotBinding(SkillCatalog part, JobKit kit, GeneratedJob generated)
    {
        const int action = 37032;
        var index = part.Abilities.FindIndex(a => a.SourceActionIds is [action]);
        var binding = kit.LevelBindings.SingleOrDefault(b => b.ActionId == action);
        if (index < 0 || binding == null || !generated.Actions.TryGetValue(action, out var row) ||
            binding.AbilityId != part.Abilities[index].Id)
            throw new InvalidDataException("SGE-B: missing area effect data.");
        var current = part.Abilities[index];
        var gameplay = current.Gameplay;
        if (!gameplay.GetProperty("dotOnly").GetBoolean() || gameplay.GetProperty("dotSeconds").GetDouble() != 30 ||
            gameplay.GetProperty("dotPotency").GetDouble() != 0 || binding.Keys.GetValueOrDefault("dotPotency") != "dotPotency" ||
            row.Brackets is not [{ FromLevel: 82, ToLevel: 84 }, { FromLevel: 85, ToLevel: 100 }] ||
            row.Brackets.Any(bracket => bracket.Values.ContainsKey("dotPotency") || bracket.Values.GetValueOrDefault("potency") <= 0))
            throw new InvalidDataException("SGE-B: area effect source changed; review the binding.");
        var data = JsonSerializer.SerializeToNode(current, Json.Options)!;
        data["gameplay"]!["dotPotency"] = row.Brackets[0].Values["potency"];
        part.Abilities[index] = data.Deserialize<AbilityDefinition>(Json.Options)!;
        binding.Keys["dotPotency"] = "potency";
    }

    // These two role abilities already have explicitly selected source rows, requiredRoleAbilityIds,
    // allowedSkillIds and curated entries for SAM. Use an isolated copy of their supplied definitions.
    // Never widen the main catalogue's job list, or grant another role just because ids happen to match.
    private static void ImportSamuraiRoleReferences(string jobsDirectory, SkillCatalog part, GeneratedJob generated)
    {
        var job = part.Jobs[0];
        var source = Read<SkillCatalog>(Path.Combine(jobsDirectory, "pugilist-starter.json"));
        foreach (var (id, action) in new[] { ("melee.second_wind", 7541), ("melee.leg_sweep", 7863) })
        {
            var role = source.Abilities.SingleOrDefault(a => a.Id == id);
            if (role == null || role.SourceActionIds is not [var key] || key != action ||
                !job.RequiredRoleAbilityIds.Contains(id) || !job.AllowedSkillIds.Contains(id) ||
                !generated.Actions.TryGetValue(action, out var row) || !row.RoleAction || role.Name != row.Name ||
                row.UnlockLevel != role.MinPermanentLevel || role.Category != AbilityCategory.Tactical)
                throw new InvalidDataException($"SAM: missing or contradictory shared role entry {id}.");
            role.JobIds.Clear();
            role.JobIds.Add(job.Id);
            part.Abilities.Add(role);
        }
    }

    private static T Read<T>(string path) where T : class =>
        JsonSerializer.Deserialize<T>(File.ReadAllText(path), Json.Options) ??
            throw new InvalidDataException("Empty optional job file: " + Path.GetFileName(path));

    private static OptionalJobSource VerifySource(JobDefinition job, SkillCatalog quests, string path)
    {
        using var sheet = JsonDocument.Parse(File.ReadAllBytes(path));
        var row = sheet.RootElement.GetProperty("job");
        var actions = sheet.RootElement.GetProperty("actions");
        if (actions.EnumerateArray().Select(a => a.GetProperty("id").GetInt32()).Distinct().Count() != actions.GetArrayLength())
            throw new InvalidDataException($"{job.Id}: duplicate generated action id.");
        if (job.Id == "DNC")
        {
            // The staged dash helper only acknowledged success. The supplied sheet records a ten-metre move
            // in all three brackets. Do not assume a distance for any future unreviewed revision.
            var dash = actions.EnumerateArray().Single(a => a.GetProperty("id").GetInt32() == 16010);
            var levels = dash.GetProperty("parsed").GetProperty("levelBrackets");
            if (levels.GetArrayLength() != 3 || levels.EnumerateArray().Any(b => !b.GetProperty("items").EnumerateArray().Any(i =>
                    i.GetProperty("kind").GetString() == "movement" && i.GetProperty("meters").GetDouble() == 10)))
                throw new InvalidDataException("DNC: unresolved movement distance.");
        }
        var index = quests.JobQuestIndex.SingleOrDefault(q => q.JobId == job.Id);
        var promotion = quests.JobQuests.SingleOrDefault(q => q.Kind == "promotion" && q.TargetJobId == job.Id);
        if (index is null || promotion is null || index.Playable || !promotion.QualificationOnly || !promotion.AnyCombatClass ||
            index.ClassJobId != job.SourceClassJobId || index.QuestId != promotion.QuestId || index.RequiredLevel != promotion.RequiredLevel ||
            index.SoulCrystalItemId <= 0 || index.SoulCrystalItemId != promotion.SoulCrystalItemId ||
            row.GetProperty("id").GetInt32() != index.ClassJobId || row.GetProperty("isLimitedJob").GetBoolean() ||
            row.GetProperty("isBaseClass").GetBoolean() || row.GetProperty("startingLevel").GetInt32() != index.StartingLevel ||
            row.GetProperty("unlockQuestId").GetInt32() != index.QuestId || row.GetProperty("soulCrystalItemId").GetInt32() != index.SoulCrystalItemId ||
            job.PromotionLevel != index.StartingLevel || job.RequiredUnlocks is not [var required] || required != $"jobquest.{index.QuestId}")
            throw new InvalidDataException($"{job.Id}: qualification, source job or unlock mismatch.");
        return new(index.ClassJobId, index.QuestId, index.RequiredLevel, index.StartingLevel, index.SoulCrystalItemId);
    }
}

public static partial class JobData
{
    internal static IEnumerable<string> CheckOptionalJobValues(SkillCatalog catalog) => CheckValues(catalog);

    internal static void ApplyOptionalJob(SkillCatalog catalog, JobDefinition job, GeneratedJob generated,
        CuratedJob curated, JobKit kit, List<string> errors)
    {
        var invalid = Validate(catalog, job, generated, curated, kit);
        invalid.AddRange(StrategyConditions.Validate(catalog, job, kit.Strategy!));
        invalid.AddRange(StrategyConditions.ValidateSpec(catalog, job, kit.Spec!));
        foreach (var ability in catalog.Abilities.Where(a => a.JobIds.Contains(job.Id)))
            if (ability.RequiredQuestId != generated.Actions[ability.SourceActionIds[0]].UnlockLink)
                invalid.Add($"E-quest-lock {ability.Id} does not match its generated row.");
        if (invalid.Count > 0)
        {
            errors.AddRange(invalid.Select(error => job.Id + ": " + error));
            return;
        }
        job.DraftPoolIds = DraftPool(catalog, job, generated, curated, kit);
        if (job.DraftPoolIds.Count == 0) errors.Add($"{job.Id}: empty draft pool.");
        kit.Generated = generated;
        kit.Curated = curated;
        catalog.Kits.Add(job.Id, kit);
        foreach (var binding in kit.LevelBindings)
        {
            var tables = LevelTable(generated.Actions[binding.ActionId], binding, curated);
            foreach (var missing in binding.Keys.Keys.Except(tables.Keys))
                errors.Add($"{job.Id}: missing generated level value for {binding.AbilityId}.{missing}");
            foreach (var (key, levels) in tables)
                catalog.SetLevelValues(job.Id, binding.AbilityId, key, levels);
        }
    }
}
