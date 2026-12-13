using System.Text.Json;
using Reimagined.Runs;

var data = args.Length > 0 ? args[0] : "data/original-client/systems/gathering/points.json";
using var j = JsonDocument.Parse(File.ReadAllBytes(data));
var nodes = j.RootElement.GetProperty("rows").Deserialize<List<GatherPoint>>(
    new JsonSerializerOptions { PropertyNameCaseInsensitive=true })!.ToDictionary(n=>n.Id);
var inventory = new InventoryRules(ItemCatalog.Load("data/original-client/items/items.json"));
var rules = new GatheringRules(nodes, inventory);
var bag = new ClientInventory();
var journal = new GatheringJournal();
var visit = new GatherVisit();
int count = 0;
void Check(bool ok, string name) {
    if (!ok) throw new InvalidOperationException(name);
    Console.WriteLine("PASS " + name); count++;
}
Check(rules.Open(visit, 1, 100,148,2,2)=="unknown-point","unknown point");
Check(rules.Open(visit, 30013,100,134,2,2)=="wrong-node-context","territory");
Check(rules.Open(visit,30013,100,148,0,2)=="wrong-node-context","tool type");
Check(rules.Open(visit,30012,100,148,2,2)=="special-node-unverified","same base with bonus stays closed");
Check(rules.Open(visit,30013,100,148,2,2) is null,"ordinary TC point");
Check(rules.Select(visit,101,0,137)=="inactive-or-wrong-instance","other placement");
Check(rules.Select(visit,100,1,137)=="unavailable-member" && rules.Select(visit,100,0,5509)=="unavailable-member","slot and gathering row required");
Check(rules.Select(visit,100,0,137) is null && rules.Select(visit,100,0,137)=="attempt-pending","one attempt");
Check(rules.Resolve(visit,journal,bag,100,1,1,1) is null && bag.Count(5509)==1 && journal.DiscoveredGatherRows.SetEquals([137]),"latex delivered and recorded");
Check(rules.Resolve(visit,journal,bag,100,1,1,1)=="stale-result" && bag.Count(5509)==1,"replayed success refused");
Check(rules.Select(visit,100,1,133) is null && rules.Resolve(visit,journal,bag,100,2,0,0) is null &&
    !journal.DiscoveredGatherRows.Contains(133) && bag.Count(5380)==0 && visit.Phase=="depleted","verified zero yield and depleted");
var next = new GatherVisit();
Check(rules.Open(next,30013,200,148,2,1) is null && rules.Select(next,200,1,133) is null,"another session");
var full = new ClientInventory();
foreach (var c in InvContainers.Bags)
    for (int i=0;i<InvContainers.Capacity(c);i++) full.Set(c,i,new ItemStack {ItemId=5106,Quantity=1});
Check(rules.Resolve(next,journal,full,200,1,1,0) is not null && next.PendingSlot==1 &&
    next.Remaining==1 && full.Count(5380)==0 && !journal.DiscoveredGatherRows.Contains(133),"bag full preserves attempt and journal");
GatheringRules.Close(next);
Check(rules.Resolve(next,journal,bag,200,1,1,0)=="stale-result" && journal.DiscoveredGatherRows.SetEquals([137]),"closed visit and persistent discovery");
var off = new GatherVisit();
Check(GatheringGate.Open(rules, off, 30013, 300, 148, 2, 2, _ => null) == GatheringGate.Disabled && off.Phase == "new", "switch unset: refused, visit untouched");
Check(GatheringGate.Open(rules, off, 30013, 300, 148, 2, 2, _ => "0") == GatheringGate.Disabled && off.Phase == "new", "switch 0: refused");
Check(GatheringGate.Open(rules, off, 30013, 300, 148, 2, 2, _ => "1") is null && off.Phase == "open", "switch 1: delegates to Open");
Console.WriteLine($"GATHERING CHECKS {count}/{count}");
