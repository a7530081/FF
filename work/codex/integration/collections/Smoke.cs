using System.Text.Json;
using Reimagined.OriginalFront;
using Reimagined.Runs;

if (args.Length != 2) throw new ArgumentException("Expected project root and private output directory.");
int total = 0, failed = 0;
void Check(bool ok, string detail)
{
    total++;
    if (!ok) { failed++; Console.Error.WriteLine("FAIL " + detail); }
}
CollectionActivity.SelfTest(args[0], args[1], Check);

// Verify the checked-in quest-to-emote links independently of the host fixture.
// These sheet rewards alone cannot register or advance any real quest.
var root = Path.Combine(args[0], "data/original-client");
using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, "e27-sys-emotes/emotes.json")));
var emotes = source.RootElement.GetProperty("emotes");
(int Quest, string Source)[] sources =
[
    (66038, "e27-side-thanalan/66038.json"),
    (66538, "msq-arr.json"),
    (66846, "e27-side-north/66846.json"),
    (66852, "e27-side-thanalan/66852.json"),
    (66961, "e27-side-shroud/66961.json"),
    (66962, "e27-side-lanoscea/66962.json"),
    (66963, "e27-side-thanalan/66963.json"),
    (67015, "e27-hw-optional/67015.json"),
    (67079, "e27-side-lanoscea/67079.json"),
    (67082, "e27-side-lanoscea/67082.json"),
    (67775, "e28-xdef-hw-4/67775.json"),
    (67777, "e28-xdef-hw-4/67777.json"),
    (67899, "e27-hw-optional/67899.json"),
    (67921, "e27-hw-optional/67921.json"),
    (68016, "e28-xdef-sb-1/68016.json"),
    (68498, "e28-xdef-sb-4/68498.json"),
    (68558, "e28-xdef-sb-4/68558.json"),
    (68612, "e28-xdef-sb-4/68612.json"),
    (68671, "e27-side-lanoscea/68671.json"),
    (68684, "e28-xdef-sb-4/68684.json"),
    (68688, "e27-sb-optional/inventory.json"),
    (68700, "e27-sb-optional/inventory.json"),
    (68704, "e27-sb-optional/inventory.json"),
    (69095, "e27-shb-optional/inventory.json"),
    (69502, "e27-side-lanoscea/69502.json"),
    (69602, "e28-xdef-shb-4/69602.json"),
    (70718, "e27-side-lanoscea/70718.json"),
    (70725, "e27-dt-jobs/70725.json"),
    (70729, "e27-dt-optional/definitions/70729.json"),
];
var expected = new Dictionary<int, (int Emote, int Link)>();
static int Quest(JsonElement row) => (row.TryGetProperty("questId", out var id) ? id : row.GetProperty("id")).GetInt32();
foreach (var group in sources.GroupBy(x => x.Source))
{
    using var file = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, "quests", group.Key)));
    foreach (var item in group)
    {
        var q = file.RootElement.TryGetProperty("quests", out var quests)
            ? quests.EnumerateArray().Single(q => Quest(q) == item.Quest) : file.RootElement;
        JsonElement Reward()
        {
            if (q.TryGetProperty("pendingEffects", out var effects))
                return effects.EnumerateArray().Single(e => e.GetProperty("kind").GetString() == "emote" &&
                    e.GetProperty("label").GetString() == "MEASURED (Quest reward column)").GetProperty("detail");
            if (q.TryGetProperty("e27SideLanoscea", out var sheet))
                return sheet.GetProperty("sheetColumnsNonZero").GetProperty("EmoteReward");
            var reward = q.TryGetProperty("rewardFeatures", out var features) ? features :
                q.TryGetProperty("rewards", out var direct) ? direct : q.GetProperty("items").GetProperty("rewards");
            if (reward.TryGetProperty("sheetRewards", out var named)) reward = named;
            return reward.GetProperty("emote");
        }
        var e = Reward();
        var numbered = e.ValueKind == JsonValueKind.Number;
        var id = numbered ? e.GetInt32() : e.GetProperty("id").GetInt32();
        var action = emotes.GetProperty(id.ToString(System.Globalization.CultureInfo.InvariantCulture));
        var link = action.GetProperty("unlockLink").GetInt32();
        Check(Quest(q) == item.Quest && link > 0 && action.GetProperty("timeline0").GetInt32() > 0 &&
            (numbered || e.GetProperty("name").GetString() == action.GetProperty("name").GetString()), $"Sheet reward source {item.Quest}");
        expected.Add(item.Quest, (id, link));
    }
}

var dir = Path.Combine(args[1], Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(dir);
using var runs = new RunService(JobData.LoadManifest(Path.Combine(args[0], "data/jobs")), Path.Combine(dir, "reward-check.json"));
runs.AttachItems(ItemCatalog.Load(Path.Combine(root, "items/items.json")), StarterData.Load(args[0]));
var n = 0;
Operation Op() => new($"op-{++n}", "collection-offline", "reward-check");
runs.CreateCharacter(Op(), "THM");
runs.GetInventorySnapshot(Op());
foreach (var (id, reward) in expected)
{
    // Explicitly synthetic settlement only. A live objective must still pass its own full flow.
    var synthetic = new QuestDef(id, "Collection proof", 1, "", 0, [], "all", 1, 2,
        [new(0, "accept", [1], []), new(1, "talk", [2], []), new(255, "report", [2], [])],
        new QuestRewardDef(0, 0, [], [])) { IsTrial = id == 66538 };
    runs.AttachQuests(new QuestCatalog([synthetic], new Dictionary<int, HashSet<int>>()));
    Check(runs.ReadCollection(Op()).RewardEmotes.Count == 0 && runs.QuestAccept(Op(), id, 1).Accepted &&
        runs.QuestTalk(Op(), id, 2).Accepted && runs.QuestComplete(Op(), id, 2, -1).Accepted &&
        runs.ReadCollection(Op()).RewardEmotes is { Count: 1 } result &&
        result.GetValueOrDefault(reward.Emote) == reward.Link, $"Only loaded, paid emote {id}");
}

Console.WriteLine($"Collections: {total - failed}/{total} passed");
return failed == 0 && total > 0 ? 0 : 1;
