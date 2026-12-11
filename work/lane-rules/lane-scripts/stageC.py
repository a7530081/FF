import sys; sys.path.insert(0,'lane-scripts')
from edit import sub
C='src/Reimagined.Runs/Companions.cs'
sub(C,'''            var job = Candidates(catalog, role).FirstOrDefault(j => !taken.Contains(j.Id))
                ?? Candidates(catalog, role).FirstOrDefault();
            if (job is null) continue;
            taken.Add(job.Id);
            var level = Math.Clamp(leaderLevel, 1, 100);
            var advanced = catalog.Jobs.FirstOrDefault(j => j.BaseJobId == job.Id && j.PromotionLevel <= level &&
                catalog.Builds.Any(b => b.JobIds.Contains(j.Id)));''','''            var level = Math.Clamp(leaderLevel, 1, 100);
            var job = Candidates(catalog, role, level).FirstOrDefault(j => !taken.Contains(j.Id))
                ?? Candidates(catalog, role, level).FirstOrDefault();
            if (job is null) continue;
            taken.Add(job.Id);
            // The advanced job must fit the slot: a healer slot filled from Arcanist plays Scholar, a damage slot Summoner.
            var advanced = catalog.Jobs.FirstOrDefault(j => j.BaseJobId == job.Id && j.PromotionLevel <= level && j.PartyRole == role &&
                catalog.Builds.Any(b => b.JobIds.Contains(j.Id)));''')
sub(C,'''    /// <summary>Starter classes of a role that have a build, in catalogue order.</summary>
    public static IEnumerable<JobDefinition> Candidates(SkillCatalog catalog, string role) =>
        catalog.Jobs.Where(j => j.PartyRole == role && j.BaseJobId is null && j.StartingTownId is not null &&
            catalog.Builds.Any(b => b.JobIds.Contains(j.Id)));''','''    /// <summary>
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
    }''')
R='src/Reimagined.Runs/Catalog.cs'
sub(R,'''    public string? StarterEquipmentId { get; init; }
''','''    public string? StarterEquipmentId { get; init; }
    /// <summary>Visible weapon of an AI companion for a class that has no starter weapon (it is obtained by quest, not at the start).</summary>
    public string? CompanionWeaponId { get; init; }
    public string? CompanionWeapon => StarterEquipmentId ?? CompanionWeaponId;
''')
V='src/Reimagined.Runs/RunService.cs'
sub(V,'catalog.Job(catalog.ProgressionTrack(career.SelectedJobId)).StarterEquipmentId is { } companionWeapon','catalog.Job(catalog.ProgressionTrack(career.SelectedJobId)).CompanionWeapon is { } companionWeapon')
sub(V,'if (catalog.Job(track).StarterEquipmentId is { } starter) career.OwnedEquipment.Add(starter);','if (catalog.Job(track).CompanionWeapon is { } starter) career.OwnedEquipment.Add(starter);')
J='data/jobs/rogue-starter.json'
sub(J,'''   "progressionTrackId": "ROG",
''','''   "progressionTrackId": "ROG",
   "companionWeaponId": "item.7952",
''')
