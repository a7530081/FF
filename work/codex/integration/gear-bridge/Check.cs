using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

Console.OutputEncoding = new System.Text.UTF8Encoding(false);
try
{
    if (args.Length != 3 || args[2] is not ("one" or "eight") ||
        args[1] != "source" && !System.Text.RegularExpressions.Regex.IsMatch(args[1], "^v2-[a-z0-9_-]{8}$"))
        throw new InvalidOperationException("Use check.ps1 -Stage <package stage>");
    string root = Path.GetFullPath(args[0]);
    string Local(string name) => Path.Combine(root, name);
    var output = new DirectoryInfo(Environment.CurrentDirectory);
    if (output.Parent?.FullName != Path.GetFullPath(Local("work/e27/suite/results")) ||
        !output.Name.StartsWith("gear-bridge-", StringComparison.Ordinal) ||
        !Guid.TryParseExact(output.Name["gear-bridge-".Length..], "N", out _) ||
        output.Attributes.HasFlag(FileAttributes.ReparsePoint))
        throw new InvalidDataException("Fresh output required");

    int checks = 0, serial = 0;
    void Need(bool ok, string where)
    {
        if (!ok) throw new InvalidDataException(where);
        ++checks;
    }
    string[] jobs = args[2] == "one" ? ["THM"] : ["THM","GLA","CNJ","PGL","LNC","ARC","MRD","ACN"];
    var manifest = args[1]=="source" ? null : JsonNode.Parse(File.ReadAllBytes(Local($"work/e27/suite/{args[1]}/package/manifest.json")))!;
    var itemsFile = Local("data/original-client/items/items.json");
    var items = ItemCatalog.Load(itemsFile);
    var shops = ShopCatalog.Load(Local("data/original-client/items/shops.json"), itemsFile);
    var skills = JobData.LoadManifest(Local("data/jobs"));
    shops.RegisterWeapons(items, skills);
    var starter = StarterData.Load(root);
    using var npcs = JsonDocument.Parse(File.ReadAllBytes(Local("data/original-client/npcs/138.json")));
    var merchant = npcs.RootElement.GetProperty("npcs").EnumerateArray().Single(n =>
        n.GetProperty("enpcBaseId").GetInt32() == 1005180 && n.GetProperty("instanceId").GetInt32() == 4255857);
    Need(merchant.GetProperty("spawn").GetProperty("policy").GetString() == "standing", "merchant policy");
    var pos = merchant.GetProperty("position");
    var stall = new Vector3(pos[0].GetSingle(), pos[1].GetSingle(), pos[2].GetSingle());
    int[] vendors = [262343,262344];
    foreach (int vendor in vendors)
    {
        var handler = merchant.GetProperty("handlers").EnumerateArray().Single(h =>
            h.GetProperty("kind").GetString() == "GilShop" && h.GetProperty("handlerId").GetInt32() == vendor);
        var shop = shops.Find(vendor)!;
        Need(shop.QuestGate == null && handler.GetProperty("shopId").GetInt32() == vendor &&
            handler.GetProperty("itemCount").GetInt32() == shop.Items.Count, "merchant catalogue");
    }

    // No story, existing inventory or character data is imported. Only the
    // level and exact purchase budget are prepared before opening the host.
    using var front = new FrontProbe(root);
    var reports = new List<object>();
    const int set = InvContainers.Equipped;
    foreach (var job in jobs)
    {
        var cart = new List<(int Slot, int Shop, int Index, ItemRow Piece, int Price)>();
        int[] slots = job == "GLA" ? [0,1,2,3,4,6,7] : [0,2,3,4,6,7];
        foreach (var slot in slots)
        {
            int shop = vendors[slot < 2 ? 0 : 1];
            var best = shops.Find(shop)!.Items.Select((line,index) =>
                (index, line.Price, row: items.Find(line.Item)!))
                .Where(e => e.Price > 0 && e.row.Slots.SequenceEqual(new[] {slot}) &&
                       e.row.LevelEquip <= 51 && items.UsableBy(e.row, job) &&
                       (slot != 0 || e.row.TwoHanded == (job != "GLA")) &&
                       !e.row.Blocked.Any(slots.Contains))
                .OrderByDescending(e => e.row.ItemLevel).ThenBy(e => e.Price).ThenBy(e => e.index).First();
            cart.Add((slot,shop,best.index,best.row,best.Price));
        }
        long budget = cart.Sum(e => e.Price);
        int expectedLevel = cart.Sum(e => e.Piece.ItemLevel * (e.Piece.TwoHanded ? 2 : 1)) / 12;
        string actor = "gear-probe-" + job.ToLowerInvariant();
        var state = Path.Combine(output.FullName, actor);
        Need(!Directory.Exists(state) && !File.Exists(state), "no prior fixture");
        Directory.CreateDirectory(state);
        var file = Path.Combine(state, "careers.json");
        Operation Op() => new("gear-prepare-" + ++serial, Bridge.Owner, actor);
        using (var setup = new RunService(skills, file, CombatCapabilities.Supports, saveMode:SaveMode.Deferred)
            { OriginalKitRuns = true })
        {
            setup.CreateCharacter(Op(), job);
            setup.GrantCareerExperience(Op(), job, Enumerable.Range(1,50).Sum(RunService.CareerExperienceToNext));
            setup.AttachItems(items, starter);
            long balance = setup.GetInventorySnapshot(Op()).Gil;
            Need(setup.ChangeGil(Op(), budget - balance).Result.Accepted, "fixture budget");
            var profile = setup.GetCharacter(Bridge.Owner, actor).Career;
            Need(profile.Gil == budget && profile.ActiveRunId == null && profile.SelectedJobId == job, "fixture identity");
        }
        var config = new Args(root, state, 0, 138, false, 0, false, "Gear probe", false) { ExplicitTerritory = true };
        string? endInventory = null, endStats = null;
        int statLevel = 0, startLevel = 0, beforeHp = 0, afterHp = 0;
        string? binding = null, registration = null;
        int rejectedPurchases = 0, rejectedEquips = 0;
        for (int pass=0; pass<2; ++pass)
        {
            // Exercise the released command handler, never Program.Main or Serve.
            using var bridge = new Bridge(config);
            bridge.Load();
            bridge.Drain();
            Need(bridge.CharacterId == actor, "host selected a different character");
            int statChanges = 0;
            string? stats = null;
            JsonObject Send(JsonObject request, string wanted)
            {
                bridge.Handle(request);
                var reply = bridge.Drain().Select(line => JsonNode.Parse(line)!.AsObject()).ToArray();
                var result = reply.Single(x => (string?)x["type"] == wanted);
                if (request.ContainsKey("ctx"))
                    Need((long?)result["ctx"] == (long?)request["ctx"], "response correlation " + wanted);
                foreach (var s in reply.Where(r => (string?)r["type"] == "stats"))
                {
                    Need((string?)s["jobId"] == job && (int?)s["level"] is 50 or 51, "stat identity");
                    statLevel = (int)s["level"]!;
                    stats = s["values"]!.ToJsonString();
                    ++statChanges;
                }
                return result;
            }
            JsonObject Sync() => Send(new() { ["type"]="inv-sync" }, "inv");
            JsonObject Enter()
            {
                var entered = Send(new() { ["type"]="hello" }, "entered");
                Need((string?)entered["characterId"] == actor && (int?)entered["territory"] == 138 &&
                    (string?)entered["jobId"] == job && (int?)entered["level"] == 51, "entered identity");
                return entered;
            }
            int ActiveHp() => bridge.StudySnapshot()!.Actors.Single(p => p.Id == actor && p.JobId == job).MaxHealth;
            var entry = Enter();
            Need(ActiveHp() == (int)entry["hpMax"]!, "field and entry HP");
            var inv = Sync();
            Need((string?)inv["job"] == job && (int?)inv["level"] == 51, "inventory identity");
            if (pass == 1)
            {
                Need(bridge.StudyPlayerFeet() is {} restored && Vector3.Distance(stall,restored)<3f, "vendor location on reload");
                Need((int?)front.Ask("finish",inv)["paired"] == cart.Count, "front and reloaded inventory");
                Need(inv.ToJsonString() == endInventory && (long?)inv["gil"] == 0 &&
                    (int?)inv["itemLevel"] == expectedLevel, "reopen all slots, funds and item level");
                Need(stats != null && stats == endStats && statLevel == 51 && (int?)entry["hpMax"] == afterHp, "reopen effective stats");
                Console.WriteLine($"GEAR {job} {cart.Count} purchases, {budget} gil, stats at {statLevel}, item level {startLevel}->{expectedLevel}, HP {beforeHp}->{afterHp}, reload OK, CFC77 {binding}/{registration}");
                continue;
            }
            beforeHp = (int)entry["hpMax"]!;
            var startStats = stats;
            startLevel = (int)inv["itemLevel"]!;
            Need((long?)inv["gil"] == budget && startLevel < expectedLevel && startStats != null, "initial values");
            Need(!inv["slots"]!.AsArray().Any(p => cart.Any(e => e.Piece.Id == (int)p!["item"]!)), "preowned shop piece");
            // This is an explicit location fixture, not a travel or client test.
            bridge.StudyPlaceRulesPlayer(stall + Vector3.UnitX);
            Need(bridge.StudyPlayerFeet() is {} feet && Vector3.Distance(stall,feet) < 1.2f, "merchant position");
            Need((int?)front.Ask("start",inv)["merchant"] == 1005180, "front did not resolve merchant");
            long context = 0x400000;
            JsonObject Buy(int shop, int index, int qty, int item) => new()
            {
                ["type"]="shop-op", ["op"]="buy", ["ctx"]=++context,
                ["shopId"]=shop, ["index"]=index, ["qty"]=qty, ["item"]=item
            };
            JsonObject Refuse(JsonObject message, string kind, string reason)
            {
                var before = Sync();
                var rejected = Send(message, kind);
                var remaining = Sync();
                Need((bool?)rejected["accepted"] == false && (string?)rejected["reason"] == reason &&
                    rejected["changed"]!.AsArray().Count == 0 && before.ToJsonString() == remaining.ToJsonString(),
                    $"expected {reason}, received accepted={rejected["accepted"]} reason={rejected["reason"]} item={rejected["item"]} total={rejected["total"]} wallet={before["gil"]}->{remaining["gil"]}");
                if (kind == "shop-result") ++rejectedPurchases;
                else if (kind == "inv-result") ++rejectedEquips;
                return rejected;
            }
            Refuse(Buy(0,0,1,1659), "shop-result", "unknown-shop");
            Refuse(Buy(262343,999,1,1659), "shop-result", "bad-index");
            Refuse(Buy(262343,0,0,1659), "shop-result", "bad-quantity");
            Refuse(Buy(262343,0,2,1659), "shop-result", "bad-quantity");
            var stale = front.Ask("buy",new {shop=262343,index=0});
            Need((int?)stale["item"] == 1659, "stale cart source");
            stale["item"] = 1728; // Simulate disagreement about the first line.
            var blocked = Refuse(stale, "shop-result", "item-mismatch");
            Need((bool?)front.Ask("bought",new {result=blocked,slot=0})["rejected"] == true, "stale cart update");
            foreach (var malformed in new JsonNode?[] { null, 0, -1, "1659", 1659.5, true })
            {
                var bad = Buy(262343,0,1,1659);
                bad["item"] = malformed;
                Refuse(bad, "shop-result", "item-mismatch");
            }
            var missing = Buy(262343,0,1,1659);
            missing.Remove("index");
            Refuse(missing, "shop-result", "item-mismatch");

            // Run the mismatch case first so a stale package identifies the old debit bug.
            Need(statLevel == 51, "character level 51 lost during field stat computation");
            long money = budget;
            int changes = statChanges;
            foreach (var (slot,shop,index,piece,price) in cart)
            {
                var order = front.Ask("buy",new {shop,index});
                Need((int?)order["item"] == piece.Id && (int?)order["shopId"] == shop &&
                    (int?)order["index"] == index, "front shop mismatch");
                var purchase = Send(order, "shop-result");
                money -= price;
                Need((bool?)purchase["accepted"] == true && (int?)purchase["item"] == piece.Id &&
                    (int?)purchase["qty"] == 1 && (long?)purchase["total"] == price &&
                    (long?)purchase["gil"] == money && (int?)purchase["shopId"] == shop,
                    $"purchase {piece.Id} {purchase["reason"]}");
                var bag = Sync()["slots"]!.AsArray();
                var source = bag.Single(p => (int?)p!["item"] == piece.Id)!;
                var old = bag.SingleOrDefault(p => (int?)p!["c"] == set && (int?)p["s"] == slot);
                Need((int?)source["c"] != set && (int?)source["qty"] == 1, "purchase inventory");
                JsonObject Wear(int where, int id) => new()
                {
                    ["type"]="inv-op", ["ctx"]=++context, ["op"]=old==null?"move":"exchange",
                    ["srcC"]=(int)source["c"]!, ["srcS"]=(int)source["s"]!, ["srcItem"]=id, ["srcQ"]=1,
                    ["dstC"]=set, ["dstS"]=where, ["dstItem"]=(int?)old?["item"] ?? 0
                };
                if (slot == 2)
                {
                    Refuse(Wear(slot,1659), "inv-result", "stale-source");
                    var wrong = Wear(5,piece.Id);
                    wrong["dstItem"] = 0;
                    Refuse(wrong, "inv-result", "wrong-equip-slot");
                }
                var equipment = front.Ask("bought",new {result=purchase,slot});
                Need((int?)equipment["srcC"] == (int)source["c"]! && (int?)equipment["srcS"] == (int)source["s"]! &&
                    (int?)equipment["srcItem"] == piece.Id && (int?)equipment["dstS"] == slot, "front inventory mismatch");
                var worn = Send(equipment, "inv-result");
                var previousItems = bag.Where(p => (int?)p!["c"] == set && (int?)p["item"] > 0 &&
                    (int?)p["s"] != slot && (int?)p["s"] is >= 0 and <= 12 and not 5)
                    .Select(p => items.Find((int)p!["item"]!)!);
                int stepLevel = previousItems.Append(piece).Sum(p => p.ItemLevel * (p.TwoHanded ? 2 : 1)) / 12;
                Need((int?)worn["itemLevel"] == stepLevel && statLevel == 51,
                    "item level or stat level after " + piece.Id);
                Need((bool?)worn["accepted"] == true && (bool?)worn["equippedChanged"] == true &&
                    (long?)worn["gil"] == money && (string?)worn["job"] == job &&
                    worn["changed"]!.AsArray().Any(p => (int?)p!["item"] == piece.Id &&
                        (int?)p["c"] == set && (int?)p["s"] == slot), $"wear {piece.Id} {worn["reason"]}");
                Need((int?)front.Ask("worn",worn)["worn"] == piece.Id, "front wear response");
            }
            var after = Sync();
            var pieces = after["slots"]!.AsArray().Where(p => (int?)p!["c"] == set && (int?)p["item"] > 0)
                .ToDictionary(p => (int)p!["s"]!,p => (int)p!["item"]!);
            Need(cart.All(e => pieces.GetValueOrDefault(e.Slot) == e.Piece.Id) &&
                !pieces.Keys.Any(k => k is >=8 and <=12), "loadout mismatch");
            Need(money == 0 && (long?)after["gil"] == 0 && (int?)after["itemLevel"] == expectedLevel,
                "equipment or wallet mismatch");
            Need(statChanges > changes && stats != null && stats != startStats, "no effective stat change");
            endStats = stats;
            var wornHp = ActiveHp();
            afterHp = (int)Enter()["hpMax"]!;
            Need(wornHp == afterHp, "immediate field HP");
            Need(afterHp > beforeHp && stats == endStats, "field HP or stat mismatch");
            Refuse(Buy(262343,0,1,1659), "shop-result", "not-enough-gil");
            var legacy = Buy(262343,0,1,1659);
            legacy.Remove("item");
            Refuse(legacy, "shop-result", "not-enough-gil");

            var query = Send(new() { ["type"]="duty-difficulty", ["op"]="check", ["ctx"]=++context,
                ["cfc"]=77 }, "duty-difficulty-result");
            Need((bool?)query["accepted"] == true, "difficulty unavailable " + query["reason"]);
            var info = query["result"]!;
            var duty = info["duty"]!;
            binding = (string?)duty["binding"];
            var blockers = info["blockers"]!.AsArray().Select(r => (string)r!).ToArray();
            Need((int?)duty["cfc"] == 77 && (int?)duty["itemLevelRequired"] == 65 &&
                (int?)info["player"]!["itemLevel"] == expectedLevel && blockers.Contains("item-level") && blockers.Contains("quest-locked") &&
                (bool?)info["readyForFieldCheck"] == false, "difficulty report " + info);
            var request = Send(new() { ["type"]="duty-op", ["op"]="register", ["ctx"]=++context,
                ["cfc"]=77 }, "duty-result");
            registration = (string?)request["reason"];
            Need((bool?)request["accepted"] == false && !bridge.InDuty && !bridge.InDutyWorld &&
                registration == ((bool)duty["loaded"]! ? "duty-locked" : "unknown-duty"),
                "unexpected duty admission " + request);
            endInventory = Sync().ToJsonString();
            Need(endInventory == after.ToJsonString(), "registration affected inventory");
            reports.Add(new { job, statLevel, budget, frontPurchases=cart.Count, startLevel, itemLevel=expectedLevel, beforeHp, afterHp,
                rejectedPurchases, rejectedEquips, endingGil=(long)after["gil"]!,
                equipment = cart.Select(e => new { e.Shop,e.Index,e.Slot,item=e.Piece.Id,e.Price }),
                loaded=(bool)duty["loaded"]!, binding, blockers, registration });
        }
    }
    var assemblyHashes = Directory.EnumerateFiles(AppContext.BaseDirectory, "Reimagined.*.dll")
        .ToDictionary(f=>Path.GetFileName(f),f=>Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(f))));
    var frontHashes = new[]{"event_flow.py","inventory_flow.py","inventory_packets.py","event_packets.py"}
        .ToDictionary(f=>f,f=>Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(Local("work/original-client-run/"+f)))));
    File.WriteAllText("summary.json", JsonSerializer.Serialize(new { stage=args[1], release=(string?)manifest?["release"], assemblyHashes, frontHashes,
        checks, jobs=reports }, new JsonSerializerOptions { WriteIndented=true }));
    Console.WriteLine($"PASS {reports.Count} independent characters. {checks} checks. No service, game, or player save.");
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine($"FAIL {ex}");
    return 1;
}
