using System.Text.Json;
using Reimagined.Runs;

internal static partial class Probe
{
    // Isolate each menu choice. No Session, quest transitions, claims or character storage.
    static int RewardGear(string stage, Row[] catalog)
    {
        var data = Path.Combine(Root, "data/original-client");
        var path = Path.Combine(data, "items/items.json");
        var itemsHash = Hash(File.ReadAllBytes(path));
        var items = ItemCatalog.Load(path);
        var rules = new InventoryRules(items);
        // These expected jobs are independent of the item category being tested.
        var jobs = new Dictionary<int,string[]>
        {
            [67773] = ["PLD","WAR","DRK","SAM",""],
            [67774] = ["MNK","DRG","NIN","PLD",""],
            [67775] = ["BRD","MCH","BLM","SMN",""],
            [67776] = ["WHM","SCH","AST","RDM",""],
            [70282] = ["PLD","DRG","BRD","WHM","BLM"]
        };
        var evidence = new List<object>();
        var gear = new HashSet<int>();
        int coins = 0, lowRejected = 0, jobRejected = 0, roundTrips = 0;
        const int equipped = InvContainers.Equipped;
        foreach (var (id, expected) in jobs)
        {
            var q = catalog.Single(r => r.Id == id);
            var lane = id == 70282 ? "ew-4" : "hw-4";
            using var doc = JsonDocument.Parse(CanonicalBytes(
                Path.Combine(data, "quests", "e28-xdef-" + lane, id + ".json")));
            var source = doc.RootElement;
            var choices = source.GetProperty("items").GetProperty("rewards").GetProperty("optionalItems");
            Require(source.GetProperty("questId").GetInt32() == id &&
                source.GetProperty("level").GetInt32() == q.Level && q.Level == (id == 70282 ? 90 : 60) &&
                choices.GetArrayLength() == expected.Length && q.Rewards.Block == "" &&
                q.Rewards.Optional.Length == expected.Length, $"reward menu {id}: {q.Rewards.Block}");

            for (int i = 0; i < expected.Length; i++)
            {
                var raw = choices[i];
                var prize = q.Rewards.Optional[i];
                var job = expected[i];
                var item = items.Find(prize.Id) ?? throw new InvalidDataException($"missing {prize.Id}");
                string key = $"{id}/{i} item {item.Id}";
                Require(raw.GetProperty("itemId").GetInt32() == item.Id &&
                    raw.GetProperty("name").GetString() == item.Name &&
                    raw.GetProperty("count").GetInt32() == prize.Count &&
                    raw.GetProperty("hq").GetBoolean() == prize.Hq && !prize.Hq, key + " menu mismatch");

                var inv = new ClientInventory();
                var added = rules.Add(inv, item.Id, prize.Count, prize.Hq);
                var (container, slot, stack) = inv.All().Single();
                var initial = stack.Copy();
                bool At(int c, int s) => inv.Gil == 0 && inv.All().Count() == 1 &&
                    inv.Get(c,s)?.Same(initial) == true;
                Require(added.Accepted && !added.EquippedChanged && added.Changed.Count == 1 &&
                    stack.ItemId == item.Id && stack.Quantity == prize.Count && stack.Hq == prize.Hq &&
                    At(container, slot), key + " inventory add");

                if (job == "")
                {
                    Require(item.Id == 5825 && prize.Count == 4 && !item.IsEquipment &&
                        InvContainers.IsBag(container), key + " coin stack");
                    coins++;
                    evidence.Add(new { quest=id, index=i, item.Id, prize.Count, container, slot });
                    continue;
                }
                int[] slots = id == 70282 ? [11,12] : [item.Id == 14401 ? 1 : 0];
                Require(gear.Add(item.Id) && prize.Count == 1 && item.LevelEquip == q.Level &&
                    item.ItemLevel == (id == 70282 ? 630 : 240) && item.Slots.SequenceEqual(slots) &&
                    container == InvContainers.ArmouryForSlot(slots[0]), key + " incorrect gear");
                var wearer = new EquipContext(job, q.Level, 1, 0);
                string other = job == "PLD" ? "WHM" : "PLD";
                InventoryRequest Equip(int target) => new("move", container, slot, 1, item.Id, equipped, target);
                void Reject(EquipContext ctx, string reason)
                {
                    var result = rules.Apply(inv, Equip(slots[0]), ctx);
                    Require(!result.Accepted && result.Reason == reason && !result.EquippedChanged &&
                        result.Changed.Count == 0 && At(container,slot), $"{key} expected {reason}, got {result.Reason}");
                }
                Reject(wearer with { Level = q.Level - 1 }, "level-too-low");
                lowRejected++;
                Reject(wearer with { Job = other }, "job-mismatch");
                jobRejected++;
                foreach (var target in slots)
                {
                    var putOn = rules.Apply(inv, Equip(target), wearer);
                    Require(putOn.Accepted && putOn.EquippedChanged && putOn.Changed.Count == 2 &&
                        At(equipped,target), $"{key} equip {target}: {putOn.Reason}");
                    var takeOff = rules.Apply(inv, new("move", equipped, target, 1, item.Id, container, slot), wearer);
                    Require(takeOff.Accepted && takeOff.EquippedChanged && takeOff.Changed.Count == 2 &&
                        At(container,slot), $"{key} unequip {target}: {takeOff.Reason}");
                    roundTrips++;
                }
                evidence.Add(new { quest=id, index=i, item.Id, prize.Count, container, slot, job,
                    item.LevelEquip, item.ItemLevel, slots, rejectedLevel=q.Level-1, rejectedJob=other });
            }
        }
        Require(evidence.Count == 25 && gear.Count == 21 && coins == 4 && roundTrips == 26 &&
            lowRejected == 21 && jobRejected == 21, "incomplete reward gear coverage");
        Require(Hash(File.ReadAllBytes(path)) == itemsHash, "item catalog changed");
        CheckModules(stage);
        var totals = new { options=evidence.Count, equipment=gear.Count, coins, roundTrips, lowRejected, jobRejected };
        WriteNew("reward-gear.json", new { schema=1, mode="reward-gear", stage, release, modules, profileHash,
            catalogHash, itemsHash, synthetic=true, liveClient=false, questsExecuted=0, claims=0, totals, evidence });
        Progress.WriteLine($"REWARD-GEAR {release} {JsonSerializer.Serialize(totals, Wire)}");
        return 0;
    }
}
