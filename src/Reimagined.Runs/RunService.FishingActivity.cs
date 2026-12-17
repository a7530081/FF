using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed record FishingSite(int Spot, int Territory, string Name, int[] Candidates);
public sealed record FisherAction(int Action, string Name, int Level);
public sealed record FishingRequestGuide(int Quest, int Previous, int Level, int Fish, int Count, int Sequence,
    int Bait, int[] Mooch, int[] JournalSpots, int[] ListedSpots);

// Only the requests in fsh-data have documented item hints. A name in a spot's list is not a catch rule.
public sealed class FishingBook
{
    const string SpotsHash = "32E0557285C31B42F4021E7E804DE67A3FA6E0019F124670687D96B0A195790A";
    const string GuideHash = "2B9A4FC05F0028BC7BC0FBCEFBB9D538621689CF7070AAE62285C99FE040BD5C";
    public IReadOnlyDictionary<int, FishingSite> Sites { get; }
    public IReadOnlyDictionary<int, FishingRequestGuide> Guides { get; }
    public IReadOnlyDictionary<int, string> Fish { get; }
    public IReadOnlyDictionary<int, string> Baits { get; }
    public IReadOnlyList<FisherAction> Actions { get; }

    private static JsonDocument Read(string path, string hash)
    {
        var text = File.ReadAllText(path).ReplaceLineEndings("\n");
        if (Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))) != hash)
            throw new InvalidDataException("Fishing reference changed. Recheck the cross-table links.");
        return JsonDocument.Parse(text);
    }

    internal FishingBook(string project, ItemCatalog items)
    {
        var dir = Path.Combine(project, "data/original-client");
        using var doc = Read(Path.Combine(dir, "e27-sys-fishing/spots.json"), SpotsHash);
        using var jobs = Read(Path.Combine(dir, "quests/e27-doh-FSH/fsh-data.json"), GuideHash);
        var data = doc.RootElement;
        var log = jobs.RootElement;
        static void Require(bool ok)
        {
            if (!ok) throw new InvalidDataException("Invalid fishing reference.");
        }
        static int[] Ids(JsonElement array) => array.EnumerateArray().Select(x => x.GetInt32()).ToArray();
        void ValidateItem(int item, string name)
        {
            Require(item > 0 && !string.IsNullOrWhiteSpace(name) && items.Find(item)?.Name == name);
        }
        Require(data.GetProperty("schema").GetString() == "e27-sys-fishing/spots/1" &&
            data.GetProperty("classJob")[0].GetInt32() == 18 &&
            log.GetProperty("classJob").GetProperty("Abbreviation").GetString() == "FSH");
        var fish = new Dictionary<int, string>();
        var sites = new Dictionary<int, FishingSite>();
        foreach (var row in data.GetProperty("spots").EnumerateArray())
        {
            var id = row.GetProperty("spot").GetInt32();
            var zone = row.GetProperty("territory").GetInt32();
            var choices = row.GetProperty("candidates").EnumerateArray().Select(it =>
            {
                var item = it[0].GetInt32();
                var name = it[1].GetString()!;
                ValidateItem(item, name);
                fish[item] = name;
                return item;
            }).ToArray();
            Require(id > 0 && zone > 0 && choices.Length > 0);
            sites.Add(id, new(id, zone, row.GetProperty("placeNameText").GetString()!, choices));
        }
        var baits = data.GetProperty("baits").EnumerateArray().ToDictionary(
            b => b[1].GetInt32(), b => b[2].GetString()!);
        foreach (var (id, name) in baits) ValidateItem(id, name);
        var actions = data.GetProperty("fshPlayerActions").EnumerateArray()
            .Select(a => new FisherAction(a[0].GetInt32(), a[1].GetString()!, a[2].GetInt32())).ToArray();

        var guides = new Dictionary<int, FishingRequestGuide>();
        foreach (var row in data.GetProperty("questFish").EnumerateArray())
        {
            var quest = row.GetProperty("quest").GetInt32();
            var item = row.GetProperty("item").GetInt32();
            var definition = log.GetProperty("quests").GetProperty(quest.ToString());
            var source = log.GetProperty("itemSources").GetProperty(item.ToString());
            var trade = definition.GetProperty("trades").EnumerateArray().Single();
            var listed = Ids(row.GetProperty("spots"));
            Require(listed.SequenceEqual(source.GetProperty("fishingSpotRows").EnumerateArray()
                .Select(s => s.GetProperty("spot").GetInt32())) &&
                listed.SequenceEqual(sites.Values.Where(s => s.Candidates.Contains(item)).Select(s => s.Spot).Order()) &&
                item == trade.GetProperty("item").GetInt32() && trade.GetProperty("hqFlag").GetString() == "false");
            // The supplied quest journal refers to a specific site, or both city decks, never every candidate.
            int[] clues = quest switch
            {
                66644 or 66645 => [35, 36], 66646 => [39], 66647 => [64], 66648 => [66], 66649 => [19],
                66650 => [52], 66651 => [87], 66652 => [90], 66653 => [34], 66654 => [53], _ => []
            };
            var journal = Ids(definition.GetProperty("journalItems"));
            var chain = journal.Skip(2).TakeWhile(id => id != item).ToArray();
            Require(journal[0] == item && baits.ContainsKey(journal[1]) &&
                clues.Length > 0 && clues.All(listed.Contains) &&
                chain.All(id => fish.ContainsKey(id) && clues.All(spot => sites[spot].Candidates.Contains(id))));
            guides.Add(quest, new(quest, Ids(definition.GetProperty("previous")).Single(),
                definition.GetProperty("level").GetInt32(), item, trade.GetProperty("count").GetInt32(),
                trade.GetProperty("seq").GetInt32(), journal[1], chain, clues, listed));
        }
        Require(sites.Count == 329 && fish.Count == 1455 && baits.Count == 232 && guides.Count == 11 &&
            actions.Length == 41 && actions.All(a => a.Level > 0) && actions.Select(a => a.Action).Distinct().Count() == 41);
        Sites = sites;
        Guides = guides;
        Fish = fish;
        Baits = baits;
        Actions = actions;
    }
}

// A query uses one owned snapshot. No starter gear, receipts, catch-log rows or completion flags are created here.
// Deferred reads clone the snapshot with System.Text.Json. IReadOnlySet cannot be reconstructed
// by that serializer. Both sets here are detached from the character and safe to clone.
public sealed record FisherView(string? Blocked, int Level, IReadOnlyDictionary<int, int> Bags,
    HashSet<int> Paid, IReadOnlyDictionary<int, int> Active, HashSet<int> Registered);

public sealed partial class RunService
{
    public FishingBook LoadFishingBook(string project) =>
        new(project, items ?? throw Error("items-unavailable"));

    public FisherView ReadFisher(Operation op) => store.Read(state =>
    {
        var player = Own(state, op);
        var fsh = catalog.Artisans?.Find("FSH");
        var equipped = player.ClientInventory?.Get(InvContainers.Equipped, 0);
        var reason = !QuestCatalog.DohEnabled || fsh is null ? "fishing-classes-disabled"
            : player.SelectedJobId != "FSH" ? "fishing-fisher-required"
            : !EnrolledArtisan(player, fsh) ? "fishing-enrollment-or-tool"
            : equipped is not { Quantity: 1, Condition: > 0 } ? "fishing-tool-condition" : null;
        var bags = player.ClientInventory?.All()
            .Where(slot => InvContainers.IsBag(slot.Container) && slot.Slot >= 0 &&
                   slot.Slot < InvContainers.Capacity(slot.Container) && slot.Stack.Quantity > 0)
            .GroupBy(slot => slot.Stack.ItemId).ToDictionary(g => g.Key, g => g.Sum(s => s.Stack.Quantity)) ?? [];
        return new FisherView(reason, player.Progress.GetValueOrDefault("FSH")?.Level ?? 0, bags,
            player.ClientQuests?.Completed.Where(player.RewardedQuestIds.Contains).ToHashSet() ?? [],
            player.ClientQuests?.Active.ToDictionary(a => a.Key, a => a.Value.Seq) ?? [],
            Enumerable.Range(66644, 11).Where(id => questRules?.Catalog.Find(id) != null).ToHashSet());
    });
}
