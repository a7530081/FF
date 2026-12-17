namespace Reimagined.Runs;

public sealed record CollectionView(int Level, HashSet<int> UnlockLinks, IReadOnlyList<int> SongRows,
    IReadOnlyDictionary<int, int> RewardEmotes);

public sealed partial class RunService
{
    // Verified by work/codex/integration/collections against the quest reward fields and emotes.json.
    // Some links are shared by several animations. Grant only the explicitly rewarded emote.
    private static readonly (int Quest, int Emote, int Link)[] CollectionQuestEmotes =
    [
        (66038, 114, 244),
        (66538, 59, 23),
        (66846, 85, 24),
        (66852, 104, 30),
        (66961, 102, 28),
        (66962, 101, 27),
        (66963, 103, 29),
        (67015, 127, 318),
        (67079, 109, 98),
        (67082, 110, 225),
        (67775, 122, 306),
        (67777, 121, 305),
        (67899, 148, 334),
        (67921, 145, 332),
        (68016, 154, 68016),
        (68498, 166, 68498),
        (68558, 172, 68558),
        (68612, 183, 68612),
        (68671, 178, 270),
        (68684, 190, 68684),
        (68688, 187, 68688),
        (68700, 194, 68700),
        (68704, 198, 68704),
        (69095, 199, 69095),
        (69502, 212, 273),
        (69602, 231, 69602),
        (70718, 278, 484),
        (70725, 282, 70725),
        (70729, 285, 70729),
    ];

    // Owned item unlocks and paid quests come from one snapshot. Never create a ledger or a reward here.
    public CollectionView ReadCollection(Operation operation) => store.Read(state =>
    {
        var career = Own(state, operation);
        return new CollectionView(Level(career, career.SelectedJobId),
            career.ClientStore?.UnlockLinks.ToHashSet() ?? [], career.ClientStore?.Orchestrion.ToArray() ?? [], QuestEmotes(career));
    });

    private Dictionary<int, int> QuestEmotes(Career career)
    {
        var rewards = new Dictionary<int, int>();
        if (career.ClientQuests is { } log && questRules is { } rules)
        {
            foreach (var (quest, emote, link) in CollectionQuestEmotes)
            {
                if (!log.Completed.Contains(quest) || !career.RewardedQuestIds.Contains(quest) ||
                    rules.Catalog.Find(quest) is not { } loaded) continue;
                // This one is also gated by its active trial in bridge_front.py.
                if (quest == 66538 && !loaded.IsTrial) continue;
                rewards.Add(emote, link);
            }
        }
        return rewards;
    }
}
