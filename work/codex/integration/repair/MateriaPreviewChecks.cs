using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

try { Verify(args); }
catch (Exception error)
{
    Console.Error.WriteLine(error);
    Environment.ExitCode = 1;
}

static void Verify(string[] args)
{
    if (args.Length != 2) throw new ArgumentException("Expected project and new scratch directory.");
    string root = Path.GetFullPath(args[0]), scratch = Path.GetFullPath(args[1]);
    var prefix = Path.GetFullPath(Path.Combine(root, "work/e27/suite/results/materia-"));
    if (Path.Exists(scratch) || !scratch.StartsWith(prefix, StringComparison.OrdinalIgnoreCase) ||
        !Guid.TryParseExact(Path.GetFileName(Path.GetDirectoryName(scratch))?["materia-".Length..], "N", out _) ||
        Path.GetFileName(scratch) is not ("scratch-0" or "scratch-1")) throw new IOException("New private scratch required.");
    Directory.CreateDirectory(scratch);
    int passed = 0;
    void Check(bool ok, string why)
    {
        if (!ok) throw new InvalidDataException(why);
        passed++;
    }
    var existing = RepairMateriaChecks.Run();
    Check(existing.Count == 0, "In-memory repair compatibility");
    RepairMateriaTransactionChecks.Run(root, scratch, Check);
    int prior = passed;
    var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
    var source = Path.Combine(root, "data/original-client/e27-open-materia");
    var catalog = RepairMateriaCatalog.Load(root);
    static InventorySlotView Pair(int equipment, int stone) => new([
        new(0, 0, equipment, 1, false, 30000, false), new(1, 1, stone, 2, false, 30000, false)], 90);
    static RepairTarget Gear(int id) => new(0, 0, id);
    static RepairTarget Stone(int id) => new(1, 1, id);
    int candidates = 0, obsolete = 0, standard = 0, sparse = 0, unslotted = 0;
    using (var grades = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(source, "materia-table.json"))))
    {
        var families = new Dictionary<int, HashSet<int>>();
        foreach (var row in grades.RootElement.GetProperty("rows").EnumerateArray())
        foreach (var cell in row.GetProperty("grades").EnumerateArray())
        {
            int id = cell.GetProperty("itemId").GetInt32();
            int value = cell.GetProperty("value").GetInt32();
            int param = row.GetProperty("baseParamId").GetInt32();
            int tier = cell.GetProperty("grade").GetInt32() + 1;
            int level = cell.GetProperty("itemLevel").GetInt32();
            if (value == 0)
            {
                Check(catalog.Check(Pair(1607, id), Gear(1607), Stone(id), items.Find, out var blank) == "materia-open" &&
                      blank == null, "Historical stones never have previews");
                obsolete++;
                continue;
            }
            var family = families.TryGetValue(param, out var g) ? g : families[param] = [];
            Check(family.Add(tier) && items.Find(id) is { Ui: 58, IsEquipment: false } stone &&
                stone.ItemLevel == level && stone.Name == cell.GetProperty("itemName").GetString(), "Catalogue membership");
            foreach (int delta in new[] {-1, 0, 1})
            {
                // Only the boundary cases substitute a synthetic item level. The next sweep uses the actual rows.
                ItemRow? Resolve(int target) => target == 1607 ? items.Find(target)! with { ItemLevel = level + delta } : items.Find(target);
                var refusal = catalog.Check(Pair(1607, id), Gear(1607), Stone(id), Resolve, out var preview);
                Check(refusal == (delta < 0 ? "materia-item-level" : "materia-open") &&
                    preview == new RepairMateriaCatalog.Preview(tier, param, value, level, level + delta, 1), "Per-grade threshold");
            }
            candidates++;
        }
        Check(candidates == 156 && obsolete == 78 && families.Keys.ToHashSet().SetEquals([6, 10, 11, 19, 22, 27, 44, 45, 46, 70, 71, 72, 73]) &&
            families.Values.All(family => family.SetEquals(Enumerable.Range(1, 12))), "Exact scope");
    }
    using (var slots = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(source, "item-materia-slots.json"))))
    {
        foreach (var group in slots.RootElement.GetProperty("groups").EnumerateObject())
        {
            var count = int.Parse(group.Name.Split(',')[0].Split('=')[1]);
            foreach (var id in group.Value.EnumerateArray().Select(x => x.GetInt32()))
            {
                if (items.Find(id) is not { } gear) continue;
                var actual = catalog.Check(Pair(id, 5669), Gear(id), Stone(5669), items.Find, out var preview);
                if (count == 0)
                {
                    Check(actual == "no-standard-slot" && preview == null, "Column 87 cannot provide a socket");
                    unslotted++;
                }
                else if (!gear.IsEquipment)
                {
                    Check(actual == "materia-data-unavailable" && preview == null, "Sparse item is not validated equipment");
                    sparse++;
                }
                else
                {
                    Check(actual == "materia-open" && preview == new RepairMateriaCatalog.Preview(1, 27, 1, 15, gear.ItemLevel, count),
                        "Real item socket counts and critical-hit grade I");
                    standard++;
                }
            }
        }
    }
    Check(standard == 4541 && sparse == 816 && unslotted == 209, "Reviewed item subset");
    var broken = Pair(1607, 5669);
    broken.Slots.Add(broken.Slots[0]);
    Check(catalog.Check(broken, Gear(1607), Stone(5669), items.Find, out var duplicated) == "item-mismatch" && duplicated == null, "Conflicting slot");
    Check(catalog.Check(Pair(1607, 5669), Gear(1607), Stone(5669), id =>
        id == 5669 ? items.Find(id)! with { ItemLevel = 1 } : items.Find(id), out var wrong) == "materia-data-unavailable" && wrong == null, "Stone level disagreement");
    Check(catalog.Check(Pair(1607, 5669), Gear(1607), Stone(5669), id =>
        id == 5669 ? items.Find(id)! with { Name = "substituted" } : items.Find(id), out _) == "materia-data-unavailable", "Stone identity disagreement");
    Check(catalog.Check(Pair(1607, 5669), Gear(1607), Stone(5669), _ => null, out _) == "materia-data-unavailable", "Missing item metadata");
    Check(catalog.Check(Pair(1607, 1608), Gear(1607), Stone(1608), items.Find, out _) == "unknown-materia", "Ordinary item submitted as materia");
    Check(catalog.Check(Pair(1607, 5669), new(0,-1,1607), Stone(5669), items.Find, out _) == "bad-target", "Negative slot");
    var altered = Path.Combine(scratch,"data/original-client/e27-open-materia");
    Directory.CreateDirectory(altered);
    File.WriteAllText(Path.Combine(altered,"item-materia-slots.json"), """{"schema":"e27-open-materia-item-slots/1","groups":{}}""");
    try { RepairMateriaCatalog.Load(scratch); Check(false, "Unreviewed table accepted"); }
    catch (InvalidDataException) { Check(true, "Changed source refused"); }

    var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
    var starters = StarterData.Load(root);
    foreach (var mode in new[] { SaveMode.Deferred, SaveMode.WriteThrough })
    {
        var path = Path.Combine(scratch, mode + ".json");
        const string owner = "test", actor = "sample";
        Operation Op(string key) => new(key,owner,actor);
        InventorySlotView before;
        using (var runs = new RunService(jobs, path, saveMode: mode))
        {
            runs.AttachItems(items,starters);
            runs.CreateCharacter(Op("create"),"THM","Synthetic Test");
            runs.ChangeGil(Op("wallet"),1000);
            foreach (int item in new[] { 1607, 2800, 5604, 5669, 5672, 41772 })
                runs.GrantItem(Op("item-"+item), item, item is 1607 or 2800 ? 1 : 3);
            runs.Flush();
            var snapshot = runs.ReadInventorySlots(owner,actor);
            var revision = runs.Revision;
            before = snapshot;
            var disk = File.ReadAllBytes(path);
            RoomWarpState Current() => new(128, Vector3.Zero, false, false, false, false, false, new HashSet<int>());
            int updates = 0;
            var host = RepairMateriaRunsAdapter.Attach(runs,root,owner,()=>actor,Current,_=>{},()=>updates++);
            JsonObject Target(int id)
            {
                var slot = snapshot.Slots.First(x=>x.ItemId==id);
                return new() { ["c"]=slot.Container, ["s"]=slot.Slot, ["item"]=id };
            }
            JsonObject Request(int gear, int stone) => new() { ["type"]="e27-meld", ["key"]="inspect-only", ["ctx"]=73,
                ["gear"]=Target(gear), ["materia"]=Target(stone) };
            JsonObject Query(JsonObject req, string reason)
            {
                var reply=JsonSerializer.SerializeToNode(host.Handle(JsonNode.Parse(req.ToJsonString())!.AsObject()))!.AsObject();
                Check((bool?)reply["accepted"]==false && (int?)reply["ctx"]==73 && (string?)reply["reason"]==reason &&
                    (bool?)reply["equippedChanged"]==false && reply["changed"] is JsonArray { Count:0 } &&
                    reply["gil"]==null && (string?)reply["mode"]=="meld" && (string?)reply["key"]=="inspect-only", "Rejected preflight envelope");
                return reply;
            }
            var within = Query(Request(1607,5669),"materia-open");
            Check(JsonNode.DeepEquals(within,Query(Request(1607,5669),"materia-open")), "Read-only retry");
            Check(within["preview"] is JsonObject p && (bool?)p["readOnly"]==true && (int?)p["grade"]==1 &&
                (int?)p["minimumItemLevel"]==15 && (int?)p["gearItemLevel"]==15 && (int?)p["totalStandardSlots"]==1 &&
                (int?)p["baseParamId"]==27 && (int?)p["estimatedBaseValue"]==1 &&
                p.ContainsKey("effectiveValue") && p["effectiveValue"]==null && p.ContainsKey("remainingSlots") &&
                p["remainingSlots"]==null, "Unknown remaining and effective values");
            var low = Query(Request(2800,5672),"materia-item-level")["preview"]!;
            Check((int?)low["minimumItemLevel"]==70 && (int?)low["gearItemLevel"]==38 && (int?)low["totalStandardSlots"]==2, "Two-slot level refusal");
            var top = Query(Request(1607,41772),"materia-item-level")["preview"]!;
            Check((int?)top["grade"]==12 && (int?)top["estimatedBaseValue"]==54 && (int?)top["minimumItemLevel"]==690, "Grade XII");
            Check(!Query(Request(1607,5604),"materia-open").ContainsKey("preview"), "Legacy stone without bonus");
            var spoof = Request(1607,5669);
            spoof["minimumItemLevel"] = 1;
            Check(!Query(spoof,"bad-request").ContainsKey("preview"), "Client cannot specify bonus data");
            var switched = Request(1607,5669);
            switched["materia"]!["item"] = 5672;
            Check(!Query(switched,"item-mismatch").ContainsKey("preview"), "Wrong slot binding");
            runs.Flush();
            Check(runs.Revision==revision && updates==0 && JsonSerializer.Serialize(before)==JsonSerializer.Serialize(runs.ReadInventorySlots(owner,actor)) &&
                disk.AsSpan().SequenceEqual(File.ReadAllBytes(path)), "No change, receipt, refresh, fee or consumption");
        }
        using var reopened = new RunService(jobs,path,saveMode:mode);
        reopened.AttachItems(items,starters);
        // The in-memory gil slot is transient. Compare every other slot, the saved balance,
        // and the same authoritative gil projection used by the live adapter.
        var restored = reopened.ReadInventorySlots(owner,actor);
        Check(before.Gil == restored.Gil &&
            before.Slots.Where(s => s.Container != InvContainers.Gil).SequenceEqual(
                restored.Slots.Where(s => s.Container != InvContainers.Gil)) &&
            JsonSerializer.Serialize(RepairMateriaRunsAdapter.View(before)) ==
                JsonSerializer.Serialize(RepairMateriaRunsAdapter.View(restored)), "Unchanged after reopen");
    }
    Console.WriteLine($"Repair {prior}, preview {passed-prior}, total {passed}, reviewed {candidates}, eligible equipment metadata {standard}, appearance={Environment.GetEnvironmentVariable("OF_E27_GLAMOUR")}");
}
