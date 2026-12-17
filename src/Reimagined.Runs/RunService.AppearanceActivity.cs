namespace Reimagined.Runs;

// Return only evidence for the two stylist quests. Do not call StoreSync or QuestSync:
// neither inventory initialization nor a new journal is needed for a read.
public sealed record AppearanceQuestState(int Quest, bool Registered, bool Active, bool Completed, bool Rewarded, bool PrerequisiteMet);

public sealed record AppearanceFacts(int Level, bool KnownClass, bool CombatClass, bool JournalSpace,
    AppearanceQuestState Introduction, AppearanceQuestState FollowUp, int Tickets, int[] UnlockLinks);

public sealed partial class QuestRules
{
    internal bool AppearancePrerequisite(ClientQuestLog log, int quest) => Done(log, quest);
}

public sealed partial class RunService
{
    public AppearanceFacts ReadAppearance(Operation request) => store.Read(state =>
    {
        var career = Own(state, request);
        var log = career.ClientQuests ?? new ClientQuestLog();
        var job = career.SelectedJobId;
        var known = QuestCatalog.ClassJobIds.ContainsKey(job);
        bool Done(int quest) => questRules?.AppearancePrerequisite(log, quest) ?? log.Completed.Contains(quest);
        AppearanceQuestState Status(int id, bool prerequisite) => new(id, questRules?.Catalog.Find(id) is not null,
            log.Active.ContainsKey(id), log.Completed.Contains(id), career.RewardedQuestIds.Contains(id), prerequisite);
        var tickets = career.ClientInventory?.All()
            .Where(s => InvContainers.IsBag(s.Container) && s.Slot is >= 0 and < InvContainers.BagSize &&
                s.Stack.ItemId == 7005 && s.Stack.Quantity > 0).Sum(s => s.Stack.Quantity) ?? 0;
        return new AppearanceFacts(Level(career, job), known, known && !QuestCatalog.DohClasses.Any(c => c.Abbr == job),
            log.FreeSlot() >= 0, Status(66746, Done(66209) || Done(66210)), Status(67109, Done(66746)),
            tickets, career.ClientStore?.UnlockLinks.ToArray() ?? []);
    });
}
