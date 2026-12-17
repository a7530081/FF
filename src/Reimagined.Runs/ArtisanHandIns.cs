using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>An exact selection from an inventory snapshot. BeforeCount detects stale stack splits.</summary>
public sealed record ArtisanSelection(int Container, int Slot, int ItemId, int BeforeCount, int Quantity, bool Hq);

public sealed record ArtisanHandIn(ArtisanClass Class, QuestDef Quest, int ItemId, int Quantity, string QualityFilter,
    IReadOnlyDictionary<int, byte> RewardStains)
{
    // 66149 has two NpcTrade candidates and an additional gated NPC. Keep its source row
    // for review, but never reduce it to a single exchange with the issuer.
    public bool SupportsSingleExchange => Quest.Id != 66149;
    // The six reviewed equipment exchanges have three one-piece fields. All the other
    // supported scenes have one field. Do not merge partial selections across item grades.
    public int SelectionSlots => QualityFilter == "NUM_OF_ITEMS_FILTER_NQ_AND_HQ" ? 3 : 1;
}

public sealed partial class ArtisanCatalog
{
    private readonly Dictionary<int, ArtisanHandIn> handIns = [];
    public IReadOnlyCollection<ArtisanHandIn> HandIns => handIns.Values;
    internal ArtisanHandIn? HandIn(int quest) => handIns.GetValueOrDefault(quest);
    // An empty or malformed list authorizes no ordinary inventory exchange. In particular,
    // a feature boolean ("1") must not turn all item deliveries on.
    public static int[] RequestedHandIns()
    {
        if (!QuestCatalog.DohEnabled || Environment.GetEnvironmentVariable("OF_DOH_INTRO") != "1" ||
            Environment.GetEnvironmentVariable("OF_SCENES_NEW") != "1" ||
            Environment.GetEnvironmentVariable("OF_DOH_HANDIN") is not { Length: >= 5 and <= 191 } raw)
            return [];
        var parsed = new SortedSet<int>();
        foreach (var token in raw.Split(','))
        {
            if (token.Length != 5 || !token.All(char.IsAsciiDigit) || !int.TryParse(token, out var id) ||
                id < 10000 || id == 66149 || !parsed.Add(id)) return [];
        }
        return parsed.ToArray();
    }

    internal static bool HandInsEnabled => RequestedHandIns().Length != 0;

    private void LoadHandIns(JsonElement[] rows, ItemCatalog items)
    {
        foreach (var entry in Classes)
        {
            var job = entry.Job;
            var previous = entry.IntroQuest;
            var chain = rows.Where(q => q.GetProperty("kind").GetString() == "item-hand-over" &&
                q.GetProperty("class").GetString() == job.Id).OrderBy(q => q.GetProperty("level").GetInt32()).ToArray();
            if (!chain.Select(q => q.GetProperty("level").GetInt32()).SequenceEqual([1, 5, 10]))
                throw new InvalidDataException("Unexpected artisan hand-in chain.");
            foreach (var row in chain)
            {
                int I(string key) => row.GetProperty(key).GetInt32();
                var questId = I("quest");
                var requirement = row.GetProperty("requirements").EnumerateArray().Single();
                var requiredItem = requirement.GetProperty("item").GetInt32();
                var count = requirement.GetProperty("count").GetInt32();
                var filter = requirement.GetProperty("filter").GetString();
                if (row.GetProperty("previous").EnumerateArray().Single().GetInt32() != previous ||
                    row.GetProperty("classJobCategory").GetProperty("name").GetString() != job.Name ||
                    row.GetProperty("classJobRequired").ValueKind != JsonValueKind.Null && I("classJobRequired") != job.SourceClassJobId ||
                    row.GetProperty("requirementIssue").ValueKind != JsonValueKind.Null || I("issuer") <= 0 || I("target") <= 0 ||
                    requirement.GetProperty("ritem").GetString() != "RITEM0" || count <= 0 || items.Find(requiredItem) is null ||
                    filter is not ("NUM_OF_ITEMS_FILTER_NQ_OR_HQ" or "NUM_OF_ITEMS_FILTER_NQ_AND_HQ"))
                    throw new InvalidDataException($"Unverified artisan requirement {questId}.");
                if (filter == "NUM_OF_ITEMS_FILTER_NQ_AND_HQ"
                        ? count != 3 || items.Find(requiredItem) is not { Stack: 1, IsEquipment: true }
                        : items.Find(requiredItem)!.Stack < count)
                    throw new InvalidDataException($"Unverified artisan trade fields {questId}.");
                var reward = row.GetProperty("reward");
                var stains = new Dictionary<int, byte>();
                if (reward.GetProperty("action").ValueKind != JsonValueKind.Null)
                    throw new InvalidDataException($"Unverified action award {questId}.");
                QuestRewardItemDef ReadGrant(JsonElement r)
                {
                    var item = r.GetProperty("itemId").GetInt32();
                    var amount = r.GetProperty("count").GetInt32();
                    var hq = r.TryGetProperty("hq", out var h) && h.GetBoolean();
                    if (amount <= 0 || items.Find(item) is not { } source || hq && !source.CanHq)
                        throw new InvalidDataException($"Unverified artisan reward {questId}.");
                    if (r.TryGetProperty("stain", out var dye) && dye.GetByte() is > 0 and var stain)
                    {
                        if (amount != 1 || !source.IsEquipment || source.Stack != 1)
                            throw new InvalidDataException($"Ambiguous artisan stain {questId}.");
                        stains.Add(item, stain);
                    }
                    return new QuestRewardItemDef(item, amount) { Hq = hq };
                }
                var grants = new QuestRewardDef(reward.GetProperty("gil").GetInt32(), reward.GetProperty("expFactor").GetInt32(),
                    reward.GetProperty("items").EnumerateArray().Select(ReadGrant).ToArray(),
                    reward.GetProperty("optionalItems").EnumerateArray().Select(ReadGrant).ToArray());
                var q = new QuestDef(questId, row.GetProperty("name").GetString()!, I("level"), job.Name, 0, [previous], "all",
                    I("issuer"), I("target"), [new QuestStepDef(0, "accept", [I("issuer")], []),
                    new QuestStepDef(255, "report", [I("target")], [])], grants) { IsTrial = true, Capabilities = ["hand-over"] };
                handIns.Add(q.Id, new ArtisanHandIn(entry, q, requiredItem, count, filter, stains.AsReadOnly()));
                previous = q.Id;
            }
        }
    }

    // Deliberately separate from WithIntroductions. No live route until the confirmation and
    // selected slots can be bound to the same NPC interaction for every requested quest.
    public QuestCatalog WithHandIns(QuestCatalog source, IReadOnlyCollection<int> approved)
    {
        if (!HandInsEnabled || handIns.Count == 0) throw new InvalidOperationException("artisan-hand-in-disabled");
        var ids = approved.ToHashSet();
        if (ids.Count != approved.Count || !ids.SetEquals(RequestedHandIns()) || !ids.IsSubsetOf(handIns.Keys))
            throw new ArgumentException("Hand-in list is not explicitly approved.");
        if (ids.Any(id => !handIns[id].SupportsSingleExchange)) throw new ArgumentException("Unverified hand-in sequence.");
        var result = source;
        foreach (var entry in handIns.Values.Where(h => ids.Contains(h.Quest.Id)).OrderBy(h => h.Quest.Level))
        {
            if (result.Find(entry.Quest.Previous.Single()) is not { } prior ||
                !ReferenceEquals(prior, HandIn(prior.Id)?.Quest ?? Introduction(prior.Id)?.Quest))
                throw new ArgumentException("Missing signed prerequisite.");
            result = result.WithIsolatedTrial(entry.Quest);
        }
        return result;
    }
}
