namespace Reimagined.Runs;

public sealed partial class QuestRules
{
    // The starting class stays fixed when changing equipment or equipping a soul crystal.
    public static bool ClassAllows(QuestDef quest, string selected, int startingClass) =>
        (quest.StartClassJobId == 0 || quest.StartClassJobId == startingClass) &&
        (!CategoryJobs.TryGetValue(quest.CategoryName, out var jobs) || jobs.Contains(selected));
}

public sealed partial class RunService
{
    /// <summary>Display filter only. No caller supplies an allowed quest list to the transaction.
    /// Journal capacity and prerequisites change with every step and are checked separately.</summary>
    public int[] QuestClassBlocks(Operation operation, QuestSnapshot snapshot) => store.Read(state =>
    {
        var career = Own(state, operation);
        var selected = career.SelectedJobId;
        var original = OriginalClassJobId(career);
        var all = QRules().Catalog.Quests.Values;
        // A gear change between the two reads invalidates the display. The zone refresh will retry.
        var stale = selected != snapshot.Job || snapshot.JobId <= 0 ||
            QuestCatalog.ClassJobIds.GetValueOrDefault(selected) != snapshot.JobId;
        return all.Where(q => stale || !QuestRules.ClassAllows(q, selected, original) ||
            (OriginalSoulCrystals && !IsGuildJoin(q) && IsOriginalJobQuest(q) &&
                OriginalJobQuestBlock(career, q, SoulPromotion(q.Id)) is not (null or "level")))
            .Select(q => q.Id).Order().ToArray();
    });
}
