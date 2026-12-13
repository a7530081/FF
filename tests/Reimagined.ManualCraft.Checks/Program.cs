using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

// No SaveStore and no Bridge. Exercise actual command handling and rules against an in-memory character.
var passed = 0;
void Check(bool value, string message)
{
    if (!value) throw new InvalidOperationException(message);
    passed++;
}
CraftingWireChecks.Run(Check);
Console.WriteLine($"Existing wire checks: {passed}");
var root = Path.GetFullPath(args[0]);
var recipes = new ManualCrafting(Path.Combine(root, CraftingRunsPort.DataPath));
var rules = new InventoryRules(ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json")));
var who = new Career { SelectedJobId = "BSM", ClientInventory = new() };
var bag = who.ClientInventory;
who.Progress["BSM"] = new JobProgress { Level = 1 };
who.UnlockedJobs.Add("BSM");
void Supply(int id, int count) => Check(rules.Add(bag, id, count).Accepted, $"input {id}");
var owner = "A";
var key = "";
var commits = 0;
var port = new CraftingRunsPort((op,id,k) => {
    var result = recipes.Check(who, rules, id, k != null);
    if (k != null) { key = k; commits++; }
    return result;
});
var host = new CraftingWireHost(true, port, s => new(s, owner, "C"), _ => {});
JsonElement Send(string op, int id = 0, int attempt = 0) =>
    JsonSerializer.SerializeToElement(host.Handle(JsonNode.Parse(JsonSerializer.Serialize(new {
        type="craft-op", op, attempt, recipeId=id, level=99, craftType=1, item=9999, success=true, qty=999, hq=true
    }))!.AsObject()));
string? Why(JsonElement r) => r.GetProperty("reason").GetString();
bool Ok(JsonElement r) => r.GetProperty("accepted").GetBoolean();
Environment.SetEnvironmentVariable("OF_CRAFT", null);
Environment.SetEnvironmentVariable("OF_CRAFT_MANUAL","1");
Check(CraftingRunsPort.TryAttach(null!,root,_=>{}) == null, "outer switch");
Environment.SetEnvironmentVariable("OF_CRAFT","1");
Environment.SetEnvironmentVariable("OF_CRAFT_MANUAL",null);
Check(CraftingRunsPort.TryAttach(null!,root,_=>{}) == null, "manual switch");
Environment.SetEnvironmentVariable("OF_CRAFT_MANUAL","1");
Check(CraftingRunsPort.TryAttach(null!,Path.Combine(root,"missing"),_=>{}) == null,"missing table");
Check(CraftingRunsPort.TryAttach(null!,root,_=>{}) != null, "attach");
Check(Why(Send("start",4))=="unknown-recipe","recipe allowlist");
Check(Why(Send("start",3))=="profession-level","level from host");
Check(Why(Send("start",1))=="materials","missing material");
Supply(5106,4); Supply(5107,2); Supply(2,2);
Check(Ok(Send("start",1)) && bag.Count(5106)==4, "manual start");
Check(Why(Send("start",1))=="attempt-in-progress","cannot replace active attempt");
owner="B";
Check(Why(Send("complete",0,1))=="unknown-attempt","owner mismatch");
owner="A";
who.SelectedJobId="GLA";
Check(Why(Send("complete",0,1))=="profession-level" && bag.Count(5106)==4,"job changed");
who.SelectedJobId="BSM";
var shard = bag.Get(InvContainers.Crystals,0)!;
bag.Set(InvContainers.Crystals,0,null);
Check(Why(Send("complete",0,1))=="materials" && bag.Count(5106)==4,"lost shard");
bag.Set(InvContainers.Crystals,0,shard);
var result = Send("complete",3,1);
Check(Ok(result) && result.GetProperty("item").GetInt32()==5056 && !result.GetProperty("hq").GetBoolean() &&
    result.GetProperty("qty").GetInt32()==1 && result.GetProperty("changed").GetArrayLength()==4,
    "server-derived output and exact changed slots");
Check(key==host.AttemptKey(1) && commits==1 && bag.Count(5056)==1 && bag.Count(5106)==2,"one handoff");
Check(!Ok(Send("complete",0,1)) && commits==1,"no repeat");
Check(Ok(Send("start",1)) && Ok(Send("cancel",0,2)) && !Ok(Send("complete",0,2)) && commits==1 && bag.Count(5106)==2, "cancel consumes nothing");
var tin = bag.All().Single(x => x.Stack.ItemId==5107).Stack;
tin.Hq=true;
Check(Why(Send("start",1))=="materials" && tin.Quantity==1,"HQ excluded");
Console.WriteLine($"Manual & wire checks passed: {passed}");
