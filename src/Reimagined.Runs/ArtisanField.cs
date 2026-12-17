namespace Reimagined.Runs;

public static class ArtisanField
{
    // Marker for a passive field visit. No such build in SkillCatalog.Builds and never an instance.
    public const string VisitId = "artisan-field-visit";
    public static bool Supports(string id) => id is "MIN" or "BTN" or "FSH";
    public static bool IsVisit(RunState run) => run.BuildId == VisitId && run.Mode == RunMode.Field &&
        Supports(run.JobId) && run.Abilities.Count == 0 && run.LevelCap == 0 && !run.OriginalKit;
}

public sealed partial class RunService
{
    private bool EnrolledArtisan(Career c, ArtisanClass a) =>
        c.SelectedJobId == a.Job.Id && c.UnlockedJobs.Contains(a.Job.Id) &&
        c.Progress.GetValueOrDefault(a.Job.Id)?.Level >= 1 &&
        c.ClientQuests?.Completed.Contains(a.IntroQuest) == true && c.RewardedQuestIds.Contains(a.IntroQuest) &&
        c.ClientInventory?.Get(InvContainers.Equipped, 0) is { } tool && items?.Find(tool.ItemId) is { } row &&
        row.Slots.Contains(0) && items.UsableBy(row, a.Job.Id) && row.LevelEquip <= c.Progress[a.Job.Id].Level &&
        c.ClientInventory.Get(InvContainers.Equipped, 13) is null;

    /// <summary>Visible source action ids only. This is not a cast, a success roll or a reward.</summary>
    public IReadOnlyList<ArtisanAction> ArtisanActions(Operation op) => store.Read<IReadOnlyList<ArtisanAction>>(state =>
    {
        var c = Own(state, op);
        if (!QuestCatalog.DohEnabled || catalog.Artisans?.Find(c.SelectedJobId) is not { } a || !EnrolledArtisan(c, a)) return [];
        return a.Actions.Where(action => action.Level <= c.Progress[c.SelectedJobId].Level &&
            (action.QuestRequirement == 0 || c.ClientQuests?.Completed.Contains(action.QuestRequirement) == true)).ToArray();
    });

    /// <summary>Closing the feature must not strand a previously saved gathering character. Only
    /// the saved zone can be resumed when off. Travel back to town requires no combat class.</summary>
    public bool CanVisitArtisanField(Career career, int territory, bool resume = false)
    {
        if (!ArtisanField.Supports(career.SelectedJobId) || territory <= 0) return false;
        if (QuestCatalog.DohEnabled && Environment.GetEnvironmentVariable("OF_DOH_FIELD") == "1" &&
            catalog.Artisans?.Find(career.SelectedJobId) is { } a && EnrolledArtisan(career, a)) return true;
        return resume && career.TownLocation?.TerritoryId == territory && career.UnlockedJobs.Contains(career.SelectedJobId) &&
            career.Progress.GetValueOrDefault(career.SelectedJobId)?.Level >= 1;
    }

    private CharacterView StartArtisanVisit(SaveState state, Operation operation, Career career, string fieldId,
        string buildId, ulong seed, int levelCap)
    {
        if (buildId != ArtisanField.VisitId) throw Error("build-job-mismatch");
        if (!fieldId.StartsWith("field.", StringComparison.Ordinal) || !int.TryParse(fieldId[6..], out var territory) ||
            fieldId != $"field.{territory}" || levelCap != 0 || !CanVisitArtisanField(career, territory, resume: true))
            throw Error("artisan-field-unavailable");
        catalog.RememberPassiveVisitor(career.SelectedJobId);
        var visit = new RunState
        {
            Id = operation.CharacterId + ":" + operation.Id, CharacterId = operation.CharacterId,
            JobId = career.SelectedJobId, BuildId = ArtisanField.VisitId, DungeonId = fieldId,
            Mode = RunMode.Field, PermanentLevelAtEntry = Level(career, career.SelectedJobId),
            RandomState = seed == 0 ? 1 : seed, ActiveSlots = 0, PassiveSlots = 0, AutoLimitBreak = false
        };
        if (!state.Runs.TryAdd(visit.Id, visit)) throw Error("run-id-already-used");
        career.ActiveRunId = visit.Id;
        return View(state, career);
    }
}
