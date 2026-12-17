using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront.E27;
using Reimagined.Runs;

internal static class IntegrationCases
{
    private static bool Denied(string reason, Action call)
    {
        try { call(); }
        catch (RuleException ex) when (ex.Code == reason) { return true; }
        return false;
    }

    public static void Run(string root, string scratch, Action<bool, string> check)
    {
        var items = ItemCatalog.Load(Path.Combine(root, GatheringWireHost.ItemsPath));
        var inventory = new InventoryRules(items);
        var sample = Path.Combine(root, CraftingRunsPort.DataPath);
        var stage = Path.Combine(root, CraftingGatheringCatalog.RelativePath);
        var basic = new ManualCrafting(sample);
        var craft = new ManualCrafting(sample, stage);
        check(basic.RecipeCount == 3 && craft.RecipeCount == 28, "three samples plus 26 Stage-1 rows with one shared recipe");
        using var data = JsonDocument.Parse(File.ReadAllBytes(stage));
        var source = data.RootElement;
        var classes = source.GetProperty("classes").EnumerateArray().Where(c => c.GetProperty("role").GetString() == "crafter")
            .ToDictionary(c => c.GetProperty("craftType").GetInt32(), c => c.GetProperty("abbr").GetString()!);
        int tested = 0;
        foreach (var row in source.GetProperty("recipes").EnumerateArray())
        {
            var job = classes[row.GetProperty("craftType").GetInt32()];
            var recipe = row.GetProperty("recipe").GetInt32();
            var amount = row.GetProperty("amountResult").GetInt32();
            var output = row.GetProperty("result").GetInt32();
            var level = row.GetProperty("level").GetProperty("classJobLevel").GetInt32();
            var ingredients = row.GetProperty("ingredients").EnumerateArray()
                .Select(r => new CraftMaterial(r.GetProperty("item").GetInt32(), r.GetProperty("amount").GetInt32())).ToArray();
            var who = new Career { SelectedJobId = job, ClientInventory = new() };
            who.Progress[job] = new JobProgress { Level = level };
            var bag = who.ClientInventory;
            check(Denied("profession-level", () => craft.Check(who, inventory, recipe, true)), $"recipe {recipe}: locked");
            who.UnlockedJobs.Add(job);
            who.Progress[job].Level--;
            check(Denied("profession-level", () => craft.Check(who, inventory, recipe, true)), $"recipe {recipe}: below level");
            who.Progress[job].Level = level;
            check(Denied("materials", () => craft.Check(who, inventory, recipe, true)), $"recipe {recipe}: missing materials");
            foreach (var material in ingredients)
                if (!inventory.Add(bag, material.Item, material.Quantity).Accepted) throw new InvalidDataException($"recipe {recipe}: input unavailable");
            var begin = craft.Check(who, inventory, recipe, false);
            check(begin.Item == output && begin.Quantity == amount && begin.Changed.Count == 0 &&
                ingredients.All(i => bag.Count(i.Item) == i.Quantity), $"recipe {recipe}: preview changes nothing");
            var end = craft.Check(who, inventory, recipe, true);
            check(end.Item == output && end.Quantity == amount && bag.Count(output) == amount &&
                ingredients.All(i => bag.Count(i.Item) == 0), $"recipe {recipe}: exact settlement");
            check(Denied("materials", () => craft.Check(who, inventory, recipe, true)) &&
                  bag.Count(output) == amount, $"recipe {recipe}: no repeated output without inputs");
            tested++;
        }
        check(tested == 26 && classes.Count == 8, "all supplied craft classes");
        var nodes = new Dictionary<int, GatherPoint>();
        CraftingGatheringCatalog.MergeGathering(stage, nodes, [], items);
        var placements = nodes.Values.Sum(n => n.Members.Count);
        var ordinary = nodes.Values.Count(n => n.Bonus.Count == 0 && n.Subcategory == 0);
        check(nodes.Count == 379 && ordinary == 190 && placements == 479, "verified placements are distinct from usable points");
        var rules = new GatheringRules(nodes, inventory);
        foreach (var p in nodes.Values)
        {
            // One use is a probe of context validation. The index's Count is never taken as the attempt count.
            var reason = rules.Open(new(), p.Id, p.Id, p.Territory, p.Type, 1);
            check(reason == (p.Bonus.Count == 0 && p.Subcategory == 0 ? null : "special-node-unverified"),
                $"point {p.Id}: context and bonus gates");
        }
        Console.WriteLine($"Stage-1 data: {tested} recipes, {classes.Count} crafting classes, {placements} members across {nodes.Count} points ({ordinary} ordinary).");
        var dir = Path.Combine(scratch, Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        var edited = JsonNode.Parse(File.ReadAllBytes(stage))!.AsObject();
        var shared = edited["recipes"]!.AsArray().Single(r => (int?)r!["recipe"] == 1)!;
        shared["amountResult"] = 3;
        var badPath = Path.Combine(dir, "conflicting.stage1.json");
        File.WriteAllText(badPath, edited.ToJsonString());
        bool rejected = false;
        try { _ = new ManualCrafting(sample, badPath); }
        catch (InvalidDataException) { rejected = true; }
        check(rejected, "a conflict with the sample cannot modify the output amount");

        var ordinaryPt = edited["points"]!.AsArray().Single(p => (int?)p!["point"] == 30013)!;
        ordinaryPt["baseItems"]![0] = 123456;
        File.WriteAllText(badPath, edited.ToJsonString());
        rejected = false;
        try { CraftingGatheringCatalog.MergeGathering(badPath, [], [], items); }
        catch (InvalidDataException) { rejected = true; }
        check(rejected, "conflicting source slot prevents attaching a point");
        var altered = JsonNode.Parse(File.ReadAllBytes(sample))!.AsObject();
        altered["rows"]![0]!["requirements"]!["Quest"] = 100;
        File.WriteAllText(badPath, altered.ToJsonString());
        rejected = false;
        try { _ = new ManualCrafting(badPath); }
        catch (InvalidDataException) { rejected = true; }
        check(rejected, "a recipe marked simple still cannot bypass its gate");
        var probe = new GatherVisit();
        var crystals = new ClientInventory();
        var journal = new GatheringJournal();
        check(inventory.Add(crystals, 2, 1).Accepted && rules.Open(probe, 30414, 901, 140, 0, 1) is null &&
              rules.Select(probe, 901, 6, 1) is null &&
              rules.Resolve(probe, journal, crystals, 901, 1, int.MaxValue, 0) == "stack-full" &&
              probe.Remaining == 1 && crystals.Count(2) == 1 && journal.DiscoveredGatherRows.Count == 0,
              "a crystal quantity cannot overflow the slot or mark discovery");
        AllProfessionStarts(root, Path.Combine(dir, "classes.json"), items, craft, source, check);
        ProspectAndSmith(root, Path.Combine(dir, "miner.json"), items, check);
        // Reload, storage receipts and two stale visits in the exact same save format as the live service.
        foreach (var mode in new[] { SaveMode.WriteThrough, SaveMode.Deferred })
            Persistence(root, Path.Combine(dir, mode + ".json"), mode, items, craft, rules, check);
    }

    private static void AllProfessionStarts(string root, string path, ItemCatalog items, ManualCrafting craft, JsonElement source,
        Action<bool, string> check)
    {
        var catalog = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        catalog.AttachArtisans(root, items);
        using var runs = new RunService(catalog, path, saveMode: SaveMode.Deferred);
        runs.AttachItems(items, StarterData.Load(root));
        int seq = 0, professions = 0;
        foreach (var profession in catalog.Artisans!.Classes.Where(c => c.CraftType != null))
        {
            var job = profession.Job.Id;
            Operation Op(string what) => new($"{what}-{++seq}", "offline-owner", $"intro-{job}");
            runs.CreateCharacter(Op("create"), "THM", "Craft Check");
            GatheringWireChecks.Enroll(runs, catalog, root, Op, job);
            var levelOne = source.GetProperty("recipes").EnumerateArray().Where(r =>
                r.GetProperty("craftType").GetInt32() == profession.CraftType &&
                r.GetProperty("level").GetProperty("classJobLevel").GetInt32() == 1).ToArray();
            check(levelOne.Length > 0, $"{job} has an introductory recipe");
            foreach (var recipe in levelOne)
            {
                foreach (var m in recipe.GetProperty("ingredients").EnumerateArray())
                    if (!runs.GrantItem(Op("ingredient"), m.GetProperty("item").GetInt32(),
                        m.GetProperty("amount").GetInt32()).Result.Accepted) throw new InvalidOperationException($"{job} test inputs");
                var id = recipe.GetProperty("recipe").GetInt32();
                var result = runs.ManualCraft(Op("make"), craft, id, $"craft/intro-{job}/{id}");
                check(result.Item == recipe.GetProperty("result").GetInt32() && result.Quantity == recipe.GetProperty("amountResult").GetInt32(),
                    $"{job} introductory recipe {id} settled under the enrolled profession");
            }
            professions++;
        }
        check(professions == 8, "eight professions tested after real enrolment");
    }

    // End-to-end inventory bridge. Witnesses and node quantities are in-process fixtures, not recovered live rates.
    private static void ProspectAndSmith(string root, string file, ItemCatalog items, Action<bool, string> check)
    {
        var catalog = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        catalog.AttachArtisans(root, items);
        using var service = new RunService(catalog, file, saveMode: SaveMode.Deferred);
        service.AttachItems(items, StarterData.Load(root));
        int n = 0;
        Operation Op(string kind) => new($"{kind}-{++n}", "offline-owner", "prospector");
        service.CreateCharacter(Op("create"), "THM", "Prospector");
        GatheringWireChecks.Enroll(service, catalog, root, Op, "MIN");
        var field = service.EnterFieldRun(Op("enter"), "field.140", ArtisanField.VisitId, 1UL).Run!;
        check(ArtisanField.IsVisit(field), "MIN uses a real noncombat field visit");
        string? On(string key) => key is CraftingWireHost.Switch or CraftingRunsPort.ManualSwitch or
            GatheringGate.EnvName or CraftingGatheringCatalog.Switch ? "1" : null;
        var gathering = GatheringWireHost.TryAttach(service, Op, _ => {}, () => 140, () => "MIN", root, On)!;
        const int point = 30414;
        const long target = 0x1_0000_7C01L;
        gathering.WorldSource = (_, p, instance) => p.Id == point && instance == target;
        gathering.RemainingSource = _ => 2;
        gathering.YieldSource = (_, member, attempt) => (member.GatherRow, attempt) switch
        {
            (75, 1) => new GatherYield(2, 1),
            (1, 2) => new GatherYield(1, 0),
            _ => null
        };
        JsonObject Call(JsonObject message) => JsonSerializer.SerializeToNode(gathering.Handle(message))!.AsObject();
        JsonObject Open(long ctx) => Call(new()
        {
            ["type"] = "gather-op", ["ctx"] = ctx, ["op"] = "open", ["target"] = target,
            ["handler"] = (0xEEL << 16) | point, ["point"] = point, ["objectType"] = 1
        });
        JsonObject Take(long ctx, int slot, int row) => Call(new()
        {
            ["type"] = "gather-op", ["ctx"] = ctx, ["op"] = "select", ["instance"] = target,
            ["slot"] = slot, ["gatherRow"] = row, ["item"] = 1, ["qty"] = 99999, ["remaining"] = 50
        });
        check((bool?)Open(1)["accepted"] == true, "MIN ordinary point from expanded data");
        var ore = Take(2, 0, 75);
        check((int?)ore["item"] == 5106 && (int?)ore["qty"] == 2 && (int?)ore["remaining"] == 1,
            "MIN ignores claimed item, quantity and uses");
        Call(new() { ["type"] = "gather-op", ["op"] = "close", ["ctx"] = 3L, ["instance"] = target });
        check((int?)Open(4)["attempt"] == 1, "reopen the window for the second member");
        var shard = Take(5, 6, 1);
        check((int?)shard["item"] == 2 && (int?)shard["qty"] == 1 && (int?)shard["remaining"] == 0 &&
            shard["loot"]!["changed"]!.AsArray().Any(c => (int?)c!["c"] == InvContainers.Crystals && (int?)c["s"] == 0),
            "MIN shard in the crystal container");
        service.EndFieldRun(Op("leave"), field.Id);
        GatheringWireChecks.Enroll(service, catalog, root, Op, "BSM");
        var manual = CraftingRunsPort.TryAttach(service, root, _ => {}, On)!;
        check(Denied("materials", () => manual.Begin(Op("preview"), 1)), "missing tin ore blocks payment");
        check(service.GrantItem(Op("tin-fixture"), 5107, 1).Result.Accepted, "tin is supplied as a separate test fixture");
        var projected = manual.Begin(Op("preview"), 1);
        var output = manual.Settle(Op("make"), 1, "craft/prospect/1");
        var saved = service.GetInventorySnapshot(Op("read")).Slots;
        check(projected.Item == 5056 && output.Item == 5056 && output.Quantity == 1 &&
            !saved.Any(s => s.ItemId is 5106 or 5107 or 2) &&
            saved.Single(s => s.ItemId == 5056).Quantity == 1, "MIN copper and crystal consumed by the real BSM bag");
    }

    private static void Persistence(string root, string path, SaveMode mode, ItemCatalog items, ManualCrafting craft,
        GatheringRules rules, Action<bool, string> check)
    {
        var catalog = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        catalog.AttachArtisans(root, items);
        var starter = StarterData.Load(root);
        int serial = 0;
        Operation Op(string kind) => new($"{kind}-{++serial}", "offline-owner", "weaver");
        Operation G(string kind) => new($"{kind}-{++serial}", "offline-owner", "botanist");
        int Count(RunService s, int item) => s.GetInventorySnapshot(Op("read")).Slots.Where(x => x.ItemId == item).Sum(x => x.Quantity);
        bool active = true;
        string? Switches(string key) => (key is CraftingWireHost.Switch or CraftingRunsPort.ManualSwitch ||
            key == CraftingGatheringCatalog.Switch && active) ? "1" : null;
        var attemptKey = "";
        int before = 0;
        const int yarn = 5333, fibre = 5341, crystal = 6;
        var node = new GatherSettlementRequest("BTN", 148, 30013, 1298, 1, 2, 0, 137, 1, 1);
        var id = G("gather-receipt");
        using (var runs = new RunService(catalog, path, saveMode: mode))
        {
            runs.AttachItems(items, starter);
            runs.CreateCharacter(Op("create"), "THM", "Weaver Check");
            var port = CraftingRunsPort.TryAttach(runs, root, _ => {}, Switches);
            if (port is null) throw new InvalidOperationException("Expected manual port.");
            var host = new CraftingWireHost(true, port, Op, _ => {});
            JsonObject Send(string verb, long ctx, int recipe = 464, int attempt = 0) =>
                JsonSerializer.SerializeToNode(host.Handle(new JsonObject
                {
                    ["type"] = "craft-op", ["op"] = verb, ["ctx"] = ctx, ["attempt"] = attempt,
                    ["recipeId"] = recipe, ["job"] = "WVR", ["level"] = 100, ["hq"] = true,
                    ["success"] = true, ["item"] = 1, ["qty"] = 100000
                }))!.AsObject();
            check((string?)Send("start", 1)["reason"] == "profession-level", $"{mode} cannot spoof the job");
            GatheringWireChecks.Enroll(runs, catalog, root, Op, "WVR");
            before = Count(runs, yarn);
            var fibreBefore = Count(runs, fibre);
            var crystalBefore = Count(runs, crystal);
            check(runs.GrantItem(Op("issue"), fibre, 4).Result.Accepted &&
                  runs.GrantItem(Op("issue"), crystal, 2).Result.Accepted, $"{mode} fixture materials");
            check((string?)Send("start", 2, 1)["reason"] == "profession-level" &&
                  (string?)Send("start", 3, 465)["reason"] == "profession-level", $"{mode} wrong class and above-level recipes");
            var started = Send("start", 4);
            int attempt = (int?)started["attempt"] ?? 0;
            check((bool?)started["accepted"] == true && attempt > 0, $"{mode} WVR starts 464");
            active = false;
            check((string?)Send("complete", 5, 1, attempt)["reason"] == "crafting-disabled" &&
                Count(runs, fibre) == fibreBefore + 4, $"{mode} gate closed before settlement");
            active = true;
            var result = Send("complete", 6, 1, attempt);
            check((bool?)result["accepted"] == true && (int?)result["item"] == yarn &&
                (int?)result["qty"] == 2 && (bool?)result["hq"] == false && Count(runs, yarn) == before + 2 &&
                Count(runs, fibre) == fibreBefore + 2 && Count(runs, crystal) == crystalBefore + 1,
                $"{mode} saved output derived from 464 and exact inputs");
            check((string?)Send("complete", 6, 464, attempt)["reason"] == "stale-context" &&
                (string?)Send("complete", 7, 464, attempt)["reason"] == "not-working", $"{mode} no duplicate completion");
            attemptKey = host.AttemptKey(attempt);

            runs.CreateCharacter(G("create"), "THM", "Botanist Check");
            GatheringWireChecks.Enroll(runs, catalog, root, G, "BTN");
            check(Denied("artisan-field-unavailable", () => runs.SettleGathering(G("outside"), rules, node)),
                $"{mode} cannot settle from outside a field");
            runs.EnterFieldRun(G("enter"), "field.148", ArtisanField.VisitId, 2UL);
            check(Denied("artisan-field-unavailable", () => runs.SettleGathering(G("zone"), rules, node with { Territory = 140 })),
                $"{mode} mismatched saved field cannot award an item");
            check(Denied("unavailable-member", () => runs.SettleGathering(G("invalid"), rules, node with { Row = 5509 })) &&
                  Denied("invalid-result", () => runs.SettleGathering(G("invalid"), rules, node with { RemainingAfter = 3 })) &&
                  runs.ReadGathering(G("read"), "BTN", node.Instance).Node is null, $"{mode} never commit an unverified result");
            var delivered = runs.SettleGathering(id, rules, node);
            check(delivered.Node is { Attempt: 1, Remaining: 1 } && delivered.Delivery is { Accepted: true },
                $"{mode} trusted outcome and node committed");
            check(Denied("stale-result", () => runs.SettleGathering(G("stale"), rules, node)), $"{mode} competing window rejected");
            if (mode == SaveMode.Deferred) runs.WhenDurable(runs.Revision).GetAwaiter().GetResult();
        }

        using var again = new RunService(catalog, path, saveMode: mode);
        again.AttachItems(items, starter);
        var original = again.ManualCraft(Op("replay"), craft, 464, attemptKey);
        check(original.Item == yarn && original.Quantity == 2 && Count(again, yarn) == before + 2 &&
              Denied("operation-conflict", () => again.ManualCraft(Op("replace"), craft, 1, attemptKey)),
              $"{mode} replayed craft receipt survives restart and rejects another recipe");
        var repeated = again.SettleGathering(id, rules, node);
        var restored = again.ReadGathering(G("read"), "BTN", node.Instance);
        check(repeated.Node == restored.Node && restored.Journal.DiscoveredGatherRows.SetEquals([137]) &&
              again.GetInventorySnapshot(G("bag")).Slots.Where(s => s.ItemId == 5509).Sum(s => s.Quantity) == 1 &&
              Denied("operation-conflict", () => again.SettleGathering(id, rules, node with { Quantity = 2 })),
              $"{mode} gathering replay survives restart without secondary award");
        var restarted = new CraftingWireHost(true, CraftingRunsPort.TryAttach(again, root, _ => {}, Switches), Op, _ => {});
        var stale = JsonSerializer.SerializeToNode(restarted.Handle(new JsonObject
            { ["type"] = "craft-op", ["op"] = "complete", ["attempt"] = 1, ["ctx"] = 1L }));
        check((string?)stale!["reason"] == "unknown-attempt" && Count(again, yarn) == before + 2,
            $"{mode} incomplete session does not resume implicitly");
    }
}
