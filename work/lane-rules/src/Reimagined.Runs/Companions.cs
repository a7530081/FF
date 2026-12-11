namespace Reimagined.Runs;

/// <summary>
/// Choice policy shared by the player's automatic picks and AI companions: options the recommended build prefers first,
/// then ability id (deterministic). The same rule the server already used for AI companions.
/// </summary>
public static class ChoicePolicy
{
    public static OfferOption Pick(SkillCatalog catalog, BuildDefinition build, OfferSet offer) =>
        offer.Options.OrderByDescending(option => build.Prefers(catalog.Ability(option.AbilityId)))
            .ThenBy(option => option.AbilityId, StringComparer.Ordinal).First();
}

/// <summary>A companion slot: job, build, the level it plays at and how its gear is set.</summary>
public sealed record CompanionPlan(string Role, string JobId, string BuildId, int Level, string GearRule);

/// <summary>
/// AI companion selection (single-player game, NPC party). Rules:
/// <list type="bullet">
/// <item>Roles complement the leader: one tank, one healer, the rest damage (party of <c>size</c>); the leader's role is not duplicated
/// unless the party is larger than the role set.</item>
/// <item>Jobs: any starter class with a build for the role, in catalogue order, skipping the leader's own progression track and
/// jobs already chosen; at or above the promotion level the class plays its advanced job when that job has a build (companions
/// need no job quest: no chores). Damage slots rotate across distinct jobs.</item>
/// <item>Level: the leader's permanent level for that job (level sync, never above the leader); skills follow the same
/// level rule as the player.</item>
/// <item>Gear: "mirror-leader" — the companion uses the leader's weapon multiplier, so there is no companion gear to manage.</item>
/// </list>
/// The planner only uses data (roles, builds, promotion levels); AI companions then use the same legal pools, rules and
/// data strategy as the player.
/// </summary>
public static class CompanionPlanner
{
    public static IReadOnlyList<CompanionPlan> Plan(SkillCatalog catalog, string leaderJobId, int leaderLevel, int size = 4)
    {
        var leader = catalog.Job(leaderJobId);
        var roles = new List<string>();
        foreach (var role in new[] { "tank", "healer" }) if (leader.PartyRole != role) roles.Add(role);
        while (roles.Count < size - 1) roles.Add("damage");
        return PlanRoles(catalog, leaderJobId, leaderLevel, roles);
    }

    /// <summary>
    /// Roster stability: before slots are filled, each plan takes an unused existing companion (from <paramref name="pool"/>) that
    /// already plays the planned job, so a companion keeps its job and progress when the leader's plan merely reorders. Returns
    /// the companion id per plan (null: no keeper; the caller's slot rule applies) and marks the ids in <paramref name="used"/>.
    /// </summary>
    public static string?[] KeepRosterJobs(IReadOnlyList<CompanionPlan> plans, IReadOnlyDictionary<string, Career> careers,
        IEnumerable<string> pool, ISet<string> used)
    {
        var ids = pool.Where(careers.ContainsKey).Distinct(StringComparer.Ordinal).ToArray();
        var kept = new string?[plans.Count];
        for (var index = 0; index < plans.Count; index++)
        {
            kept[index] = ids.FirstOrDefault(id => !used.Contains(id) && careers[id].SelectedJobId == plans[index].JobId);
            if (kept[index] is { } id) used.Add(id);
        }
        return kept;
    }

    /// <summary>Same rules for an explicit role list (e.g. the server's full-party roster with two tanks and healers).</summary>
    public static IReadOnlyList<CompanionPlan> PlanRoles(SkillCatalog catalog, string leaderJobId, int leaderLevel, IEnumerable<string> roles)
    {
        var taken = new HashSet<string>(StringComparer.Ordinal) { catalog.ProgressionTrack(leaderJobId) };
        var plans = new List<CompanionPlan>();
        foreach (var role in roles)
        {
            var level = Math.Clamp(leaderLevel, 1, 100);
            var job = Candidates(catalog, role, level).FirstOrDefault(j => !taken.Contains(j.Id))
                ?? Candidates(catalog, role, level).FirstOrDefault();
            if (job is null) continue;
            taken.Add(job.Id);
            // The advanced job must fit the slot: a healer slot filled from Arcanist plays Scholar, a damage slot Summoner.
            var advanced = catalog.Jobs.FirstOrDefault(j => j.BaseJobId == job.Id && j.PromotionLevel <= level && j.PartyRole == role &&
                catalog.Builds.Any(b => b.JobIds.Contains(j.Id)));
            var played = advanced ?? job;
            plans.Add(new(role, played.Id, catalog.Builds.First(b => b.JobIds.Contains(played.Id)).Id, level, "mirror-leader"));
        }
        return plans;
    }

    /// <summary>
    /// Starter classes of a role that have a build, in catalogue order. A class qualifies through a starting town or, for
    /// classes obtained by quest (Rogue), a <see cref="JobDefinition.CompanionWeaponId"/>. After those, a base class of another
    /// role is offered when its advanced job of this role is already available at <paramref name="level"/> (Arcanist for the
    /// healer slot, playing Scholar).
    /// </summary>
    public static IEnumerable<JobDefinition> Candidates(SkillCatalog catalog, string role, int level = 100)
    {
        var starters = catalog.Jobs.Where(j => j.BaseJobId is null && (j.StartingTownId is not null || j.CompanionWeaponId is not null) &&
            catalog.Builds.Any(b => b.JobIds.Contains(j.Id))).ToArray();
        return starters.Where(j => j.PartyRole == role).Concat(starters.Where(j => j.PartyRole != role &&
            catalog.Jobs.Any(a => a.BaseJobId == j.Id && a.PartyRole == role && a.PromotionLevel <= level &&
                catalog.Builds.Any(b => b.JobIds.Contains(a.Id)))));
    }
}
