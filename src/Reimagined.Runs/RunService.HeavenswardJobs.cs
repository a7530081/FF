using System.Collections.Frozen;

namespace Reimagined.Runs;

// Only OptionalQualification can pay the job quest. Only OptionalJobEntry can
// exchange the weapon and soul crystal. This projection has no player state.
public sealed class HeavenswardJobs
{
    public const string Switch = "OF_HW_JOBS";
    internal static readonly FrozenDictionary<string, int> Ids =
        new Dictionary<string, int>(StringComparer.Ordinal) { ["MCH"] = 31, ["DRK"] = 32, ["AST"] = 33 }
            .ToFrozenDictionary(StringComparer.Ordinal);
    public static bool Requested => Environment.GetEnvironmentVariable(Switch) == "1";
    internal static bool Configured
    {
        get
        {
            static string? Flag(string name) => Environment.GetEnvironmentVariable(name);
            if (!Requested || Flag(RunService.EntryFlag) != "1" || Flag("OF_HW_QUALIFICATION") != "1" ||
                Flag("OF_SOUL_CRYSTALS") != "1" || Flag("OF_CLASS_CHANGE") == "0" ||
                Flag("OF_FIELD_DRAFT") == "1" || Flag("OF_QUEST_LOCK_INTERIM") != "0" ||
                Flag("OF_NO_QUESTS") == "1" || Flag("OF_QUEST_EXP_V0") == "1" || Flag("OF_PLAYER_STATS") == "0")
                return false;
            var names = Flag(OptionalJobCatalog.Flag)?.Split(',', StringSplitOptions.TrimEntries);
            return names is { Length: 3 } && Ids.Keys.All(id => names.Contains(id, StringComparer.Ordinal));
        }
    }

    // Role actions can reuse an Action row under distinct ability IDs. Both the
    // immediate and the confirmed cast must resolve against the selected job.
    private readonly FrozenDictionary<(string Job, int Action), string> jobActions;
    private readonly FrozenSet<string> projectedAbilities;
    public string? PlayerAction(string selected, int action, IReadOnlyDictionary<int, string> defaults)
    {
        if (Ids.ContainsKey(selected))
            return Configured ? jobActions.GetValueOrDefault((selected, action)) : null;
        return defaults.TryGetValue(action, out var legacy) && !projectedAbilities.Contains(legacy) ? legacy : null;
    }

    public SkillCatalog Catalog { get; }
    internal SkillCatalog Reviewed { get; }
    internal Func<string, int, int, bool> VerifiedStats { get; }

    public HeavenswardJobs(SkillCatalog baseline, SkillCatalog? reviewed, Func<string, int, int, bool> hasStats)
    {
        if (!Configured || reviewed is null || reviewed.Jobs.Count != Ids.Count)
            throw new InvalidDataException("Incomplete OF_HW_JOBS configuration.");
        foreach (var (job, id) in Ids)
        {
            if (reviewed.Jobs.SingleOrDefault(j => j.Id == job)?.SourceClassJobId != id ||
                baseline.Jobs.Any(j => j.SourceClassJobId == id) ||
                !Enumerable.Range(30, 21).All(level => hasStats(job, id, level)))
                throw new InvalidDataException($"Unverified job profile {job}.");
        }
        jobActions = reviewed.Abilities.ToFrozenDictionary(a => (a.JobIds.Single(), a.SourceActionIds.Single()), a => a.Id);
        projectedAbilities = reviewed.Abilities.Select(a => a.Id).ToFrozenSet(StringComparer.Ordinal);
        Reviewed = reviewed;
        VerifiedStats = hasStats;
        Catalog = RunService.EntryProjection(baseline, reviewed);
    }
}

public sealed partial class QuestCatalog
{
    private static class HeavenswardClasses
    {
        internal static readonly FrozenDictionary<string, int> Combat =
            CombatClassIds.Concat(HeavenswardJobs.Ids).ToFrozenDictionary(StringComparer.Ordinal);
        internal static readonly FrozenDictionary<string, int> All =
            AllClassIds.Concat(HeavenswardJobs.Ids).ToFrozenDictionary(StringComparer.Ordinal);
    }

    private static IReadOnlyDictionary<string, int> ActiveClassIds() => HeavenswardJobs.Configured
        ? DohEnabled ? HeavenswardClasses.All : HeavenswardClasses.Combat
        : DohEnabled ? AllClassIds : CombatClassIds;
}

public sealed partial class RunService
{
    private readonly bool hwProjected;
    public HeavenswardJobs? HeavenswardProfile
    {
        init
        {
            if (value is null) return;
            if (!ReferenceEquals(catalog, value.Catalog) || !HeavenswardJobs.Configured)
                throw Error("hw-entry-catalogue");
            EntryReviewed = value.Reviewed;
            EntryHasStats = (job, id, level) => HeavenswardJobs.Configured && value.VerifiedStats(job, id, level);
            hwProjected = true;
        }
    }

    // Ordinary class and artisan operations fall through. ApplyEntry verifies the
    // actual stack, character-bound receipt, stone, both slots and level.
    public InventoryOutcome? PreviewHeavenswardWeapon(Operation operation, InventoryRequest request, bool allowed)
    {
        if (!hwProjected || !TouchesMainHand(request)) return null;
        var from = MainHandSource(request);
        if (from?.Item % 1_000_000 is not (10462 or 10400 or 10524) &&
            !store.Read(state => EntryJob(Own(state, operation).SelectedJobId))) return null;
        return PreviewEntry(operation, request, allowed);
    }

    public InventoryOutcome ChangeHeavenswardWeapon(Operation operation, InventoryRequest request, bool allowed)
    {
        if (!hwProjected) throw Error("hw-entry-blocked");
        return ChangeEntry(operation, request, allowed);
    }
}
