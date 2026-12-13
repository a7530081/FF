using System.Text.Json;
using Reimagined.Runs;

var json = JsonDocument.Parse(File.ReadAllBytes(args[0]));
var options = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
var recipes = json.RootElement.GetProperty("rows").Deserialize<List<CraftRecipe>>(options)!.ToDictionary(r => r.Id);
var inventory = new InventoryRules(ItemCatalog.Load("data/original-client/items/items.json"));
var rules = new CraftingRules(recipes, inventory);
var recipe = recipes[1];
int count = 0;
void Check(bool ok, string name)
{
    if (!ok) throw new InvalidOperationException(name);
    Console.WriteLine("PASS " + name); count++;
}
ClientInventory Materials(int multiplier)
{
    var bag = new ClientInventory();
    foreach (var m in recipe.Materials)
        if (!inventory.Add(bag, m.Item, m.Quantity * multiplier).Accepted) throw new Exception("input " + m.Item);
    return bag;
}
var work = new CraftAttempt();
var bag = Materials(2);
Check(rules.Start(work, bag, 999999, 1, 1) == "unknown-recipe", "unknown recipe");
Check(rules.Start(work, bag, 1, 0, 1) == "profession-level", "wrong craft type");
Check(rules.Start(work, bag, 1, 1, 0) == "profession-level", "level");
Check(rules.Start(work, new(), 1, 1, 1) == "materials", "missing inputs");
Check(rules.Start(work, bag, 1, 1, 1) is null && bag.Count(5106) == 4, "begin preserves materials");
Check(rules.CompleteNormal(work, bag) is null && bag.Count(5056) == 1 && bag.Count(5106) == 2
    && bag.Count(5107) == 1 && bag.Count(2) == 1, "settle actual copper, tin, crystal and ingot");
Check(rules.CompleteNormal(work, bag) == "not-working" && bag.Count(5056) == 1, "repeat outcome");
var cancelled = new CraftAttempt();
Check(rules.Start(cancelled, bag, 1, 1, 1) is null && CraftingRules.Cancel(cancelled) is null &&
    rules.CompleteNormal(cancelled, bag) == "not-working" && bag.Count(2) == 1, "cancel");
var full = Materials(2);
foreach (var c in InvContainers.Bags)
    for (var i=0; i<InvContainers.Capacity(c); i++)
        if (full.Get(c,i) is null) full.Set(c,i,new ItemStack { ItemId=5106, Quantity=1 });
var blocked = new CraftAttempt();
var before = full.Count(5106);
Check(rules.Start(blocked, full, 1, 1, 1) is null && rules.CompleteNormal(blocked, full) is not null &&
    blocked.Phase=="working" && full.Count(5106)==before && full.Count(2)==2 && full.Count(5056)==0, "full restores every input");
Console.WriteLine($"CRAFTING CHECKS {count}/{count}");
