// scratch repro (outside the repo): does a refused coffer grant consume the coffer?
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
var project = args.Length > 0 ? args[0] : Environment.GetEnvironmentVariable("E27_COFFER_ROOT") ?? throw new InvalidOperationException("pass the repo root as the first argument or set E27_COFFER_ROOT");
var tmp = Path.Combine(AppContext.BaseDirectory, "tmp-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(tmp);
var duties = DutyCatalog.Load(Path.Combine(project, "data/original-client/duties"));
var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
var starters = StarterData.Load(project);
var seq = 0; Operation Op() => new("r-" + ++seq, "owner", "character");
RunService Fresh() { var d = Path.Combine(tmp, Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d);
  var s = new RunService(JobData.LoadManifest(Path.Combine(project, "data/jobs")), Path.Combine(d, "careers.json")); s.AttachItems(items, starters); s.CreateCharacter(Op(), "THM"); return s; }
JsonObject J(string s) => JsonNode.Parse(s)!.AsObject();
string S(object? o) => System.Text.Json.JsonSerializer.Serialize(o);
(DutyHost, InventoryHost) Host(RunService runs) {
  var inv = new InventoryHost(runs, _ => Op(), m => Console.WriteLine("  inv: " + m));
  var h = new DutyHost(duties, runs, _ => Op(), m => Console.WriteLine("  duty: " + m), () => ("THM", "damage", 20, new List<int> { 65781 }, (141, 0.0, 0.0, 0.0, 0.0)));
  h.CofferGrant = (item, key) => { var (ok, why, msg) = inv.OnCofferItem(item, key); Console.WriteLine($"  grant {item} key {key} -> {ok} {why} msg={(msg is null ? "null" : S(msg))}"); return (ok, why); };
  return (h, inv); }
void Run(DutyHost h) { h.Handle(J("{\"type\":\"duty-op\",\"ctx\":1,\"op\":\"register\",\"cfc\":4}"), 0); h.Handle(J("{\"type\":\"duty-op\",\"ctx\":2,\"op\":\"commence\"}"), 1);
  Console.WriteLine("  clear: " + S(h.Handle(J("{\"type\":\"duty-op\",\"ctx\":3,\"op\":\"event\",\"kind\":\"boss-down\",\"bnpcName\":1206}"), 2))); }
string Coffer(DutyHost h, int ctx, string extra = "") => S(h.Handle(J("{\"type\":\"duty-op\",\"ctx\":" + ctx + ",\"op\":\"coffer\"" + extra + "}"), 10 + ctx));
int Count(RunService r, int item) { var c = r.GetCharacter("owner", "character").Career; return S(c).Split("\"ItemId\":" + item + ",").Length - 1; }

Console.WriteLine("CASE A: full bag + full main-hand armoury, open the coffer of the clear (index -1 like op 383), free space, open again");
{ var runs = Fresh(); var (h, _) = Host(runs);
  Console.WriteLine("  fill bags 1479 x140: " + runs.GrantItem(Op(), 1479, 140).Result.Reason); var nArm = 0; while (runs.GrantItem(Op(), 100, 1).Result.Accepted) nArm++; Console.WriteLine("  armoury main-hand filled with 100 x" + nArm);
  Console.WriteLine("  extra 1479 -> " + runs.GrantItem(Op(), 1479, 1).Result.Reason + " ; extra 100 -> " + runs.GrantItem(Op(), 100, 1).Result.Reason);
  Run(h);
  Console.WriteLine("  first coffer: " + Coffer(h, 4));
  var r = runs.InventoryOperate(Op(), new InventoryRequest("discard", 0, 0, 1, 1479)); Console.WriteLine("  discard bag 0/0 -> " + r.Result.Accepted + " " + r.Result.Reason);
  Console.WriteLine("  retry (index -1): " + Coffer(h, 5));
  Console.WriteLine("  retry (index 0):  " + Coffer(h, 6, ",\"index\":0"));
  Console.WriteLine("  31423 owned count after: " + Count(runs, 31423)); }

Console.WriteLine("CASE B: second Sastasha run while owning 31423 (first id of pool row 93, Item.IsUnique col 21 = true)");
{ var runs = Fresh(); var (h, _) = Host(runs);
  Run(h); Console.WriteLine("  run1 coffer: " + Coffer(h, 4)); h.Handle(J("{\"type\":\"duty-op\",\"ctx\":7,\"op\":\"leave\"}"), 20);
  Run(h); Console.WriteLine("  run2 coffer: " + Coffer(h, 4));
  Console.WriteLine("  run2 retry: " + Coffer(h, 5));
  Console.WriteLine("  31423 owned count: " + Count(runs, 31423)); }
