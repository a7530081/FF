namespace Reimagined.Runs;

public sealed partial class RunService
{
    // Some combat follow-ups (e.g. 67636) have a real category but no legacy quest row.
    // Only accept categories belonging to the loaded base-class / job pairs. This excludes
    // gatherers, crafting and unrestricted guild enrollment, even if a legacy row says "class".
    private bool IsCombatJobPairMember(string jobId) =>
        catalog.JobQuests.Any(q => q.Kind == "promotion" && !string.IsNullOrEmpty(q.BaseJobId) &&
            (q.BaseJobId == jobId || q.TargetJobId == jobId));

    private bool IsCombatJobCategory(QuestDef quest) =>
        QuestRules.CategoryJobs.TryGetValue(quest.CategoryName, out var jobs) && jobs.Any(IsCombatJobPairMember);

    private bool IsOriginalJobQuest(QuestDef quest) => IsCombatJobCategory(quest) ||
        catalog.JobQuests.Any(q => q.QuestId == quest.Id && q.Kind is "class" or "job" or "promotion");

    private string? OriginalJobQuestBlock(Career career, QuestDef quest, JobQuestDefinition? promotion)
    {
        if (promotion != null)
            return career.SelectedJobId == promotion.BaseJobId && SoulRequirements(career, promotion)
                ? null : "promotion-requirements";

        if (!IsCombatJobCategory(quest)) return null;

        var selected = career.SelectedJobId;
        if (!QuestRules.CategoryJobs[quest.CategoryName].Contains(selected) || !career.UnlockedJobs.Contains(selected))
            return "class";
        if (Level(career, selected) < quest.Level) return "level";

        // A job-specific quest cannot be settled as the base class after taking off the stone.
        // A base-class quest still allows the related job(s) listed in CategoryJobs.
        var source = PromotionForJob(selected);
        if (source != null && (career.ClientInventory?.Get(InvContainers.Equipped, 13)?.ItemId != source.SoulCrystalItemId ||
            !career.QualifiedJobs.Contains(selected) || career.ClientQuests?.Completed.Contains(source.QuestId) != true ||
            !SoulRequirements(career, source)))
            return "soul-crystal-required";
        return null;
    }

    private JobQuestDefinition? PromotionForJob(string jobId)
    {
        var row = catalog.JobQuests.FirstOrDefault(q => q.Kind == "promotion" && q.TargetJobId == jobId);
        return row == null ? null : SoulPromotion(row.QuestId);
    }

    // Direct job-select is also used for changes of main-hand weapon. Keep those available
    // between unlocked classes while preventing a second, virtual path around slot 13.
    private bool MustChangeSoulFirst(Career career, string target) =>
        OriginalSoulCrystals && target != career.SelectedJobId &&
        (career.ClientInventory?.Get(InvContainers.Equipped, 13) != null || PromotionForJob(target) != null);

    // Keep held quests such as 66103 closed as well. Otherwise the old rules route could
    // complete their placeholder objectives or auto-equip a virtual stone when no live row exists.
    private bool OriginalOwnsJobQuest(JobQuestDefinition quest) =>
        GuardedEntryJob(quest.TargetJobId) || GuardedEntryJob(quest.BaseJobId) ||
        OriginalSoulCrystals && quest.Kind is "class" or "job" or "promotion" &&
        IsCombatJobPairMember(quest.BaseJobId);

    private static void RecordOriginalJobQuest(Career career, int questId, JobQuestDefinition? promotion)
    {
        career.JobQuests[questId] = new JobQuestProgress { Status = "completed" };
        career.UnlockFlags.Add("jobquest." + questId);
        if (promotion == null) return;
        career.QualifiedJobs.Add(promotion.TargetJobId);
        career.UnlockedJobs.Add(promotion.TargetJobId);
    }
}
