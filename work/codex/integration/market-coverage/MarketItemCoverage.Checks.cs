// Offline coverage check. Work only with the project tables and a fresh temporary character.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try
{
    CheckCoverage();
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine($"FAIL {ex.GetType().Name}: {ex.Message}");
    return 1;
}

static void Verify(bool ok, string reason)
{
    if (!ok) throw new InvalidDataException(reason);
}

static void CheckCoverage()
{
    var project = Directory.GetCurrentDirectory();
    var data = Path.Combine(project, "data", "original-client");
    var scratch = Path.Combine(project, "work", "codex", "integration", "market-coverage", "obj", "synthetic", Guid.NewGuid().ToString("N"));
    var items = ItemCatalog.Load(Path.Combine(data, "items", "items.json"));
    var market = E27MarketCatalog.Load(Path.Combine(data, "e27-adapt-market", "market-items.json"));
    var missing = market.Items.Where(m => items.Find(m.Id) is null).OrderBy(m => m.Id).ToArray();
    var known = market.Items.Where(m => items.Find(m.Id) is not null).ToArray();
    foreach (var m in known)
    {
        var row = items.Find(m.Id)!;
        Verify(!row.Untradable && row.CanHq == m.CanHq && row.Stack == m.Stack, $"item metadata mismatch {m.Id}");
    }
    var ids = missing.Select(m => m.Id).ToHashSet();
    var categories = missing.Select(m => m.SearchCategory).ToHashSet();
    var peers = known.Where(m => categories.Contains(m.SearchCategory)).GroupBy(m => m.SearchCategory,
        m => items.Find(m.Id)!).ToArray();
    int Vary<T>(Func<ItemRow, T> key) => peers.Count(g => g.Select(key).Distinct().Skip(1).Any());
    Console.WriteLine($"market={market.Count} inventory={items.Rows.Count} matched={known.Length} missing={missing.Length}");
    Console.WriteLine($"missing stack1={missing.Count(m => m.Stack == 1)} hq={missing.Count(m => m.CanHq)} noVendor={missing.Count(m => m.VendorMin < 0)}");
    Console.WriteLine($"searchCategories={categories.Count} knownPeers={peers.Sum(g => g.Count())} equipmentPeers={peers.Sum(g => g.Count(i => i.IsEquipment))}");
    Console.WriteLine($"categories with multiple values: slot={Vary(i => i.SlotCat)} jobs={Vary(i => i.Cjc)} unique={Vary(i => i.Unique)} level={Vary(i => i.LevelEquip)} model={Vary(i => i.MainModel)}");

    using (var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(data, "e27-open-materia", "item-materia-slots.json"))))
    {
        var slots = doc.RootElement.GetProperty("groups").EnumerateObject()
            .SelectMany(g => g.Value.EnumerateArray()).Select(v => v.GetInt32()).ToHashSet();
        Console.WriteLine($"missing with materia metadata only={ids.Count(slots.Contains)}");
    }
    foreach (var file in new[] { "hw-base/ordinary-trades/items-extra.json", "ew-base/satchel-proof/ring-overlay.json" })
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "work", "codex", file)));
        var rows = doc.RootElement.GetProperty("rows").EnumerateArray().Select(x => x.GetProperty("id").GetInt32()).ToHashSet();
        Console.WriteLine($"{file} candidates={rows.Count} overlap={ids.Count(rows.Contains)}");
    }
    using (var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(data, "quests", "e27-doh-WVR", "sheet-snapshot.json"))))
    {
        var rows = doc.RootElement.GetProperty("items").EnumerateObject().Select(x => int.Parse(x.Name)).ToHashSet();
        Console.WriteLine($"weaver candidates={rows.Count} overlap={ids.Count(rows.Contains)}");
    }

    Directory.CreateDirectory(scratch);
    using var service = new RunService(JobData.LoadManifest(Path.Combine(project, "data", "jobs")),
        Path.Combine(scratch, "synthetic.json"), saveMode: SaveMode.Deferred);
    service.AttachItems(items, StarterData.Load(project));
    service.AttachE27Market(market);
    var seq = 0;
    Operation Op(string kind = "op") => new(kind + "-" + ++seq, "synthetic-owner", "synthetic-character");
    const long now = 1_796_000_000;
    service.CreateCharacter(Op(), "THM");
    var before = service.GetInventorySnapshot(Op());
    var host = new E27AdaptMarketHost(service, Op, _ => { }, () => now);
    JsonElement Query(object? id)
    {
        var wire = JsonSerializer.Serialize(new { type = "market-op", op = "board", ctx = 7L, item = id });
        return JsonSerializer.SerializeToElement(host.Handle(JsonNode.Parse(wire)!.AsObject()));
    }
    var generated = 0;
    var directRulesAccepted = 0;
    var acceptedUnknown = 0;
    var shownUnknown = 0;
    var historyUnknown = 0;
    foreach (var m in missing)
    {
        var raw = E27Market.Board(m, now, new E27MarketState(), service.E27MarketSettings, market.SellerLabel);
        if (raw.Count > 0) generated++;
        // Raw rules and host are measured separately. A future rules-side guard may also reject the row.
        if (service.E27MarketBoard(Op("rules"), m.Id, now).Accepted) directRulesAccepted++;
        var prior = service.Revision;
        var board = Query(m.Id);
        if (board.GetProperty("accepted").GetBoolean())
        {
            acceptedUnknown++;
            if (board.GetProperty("board").GetArrayLength() > 0) shownUnknown++;
            if (board.GetProperty("history").GetArrayLength() > 0) historyUnknown++;
            continue;
        }
        Verify(service.Revision == prior, $"refused host query mutated state {m.Id}");
        Verify(board.GetProperty("reason").GetString() == "not-marketable"
            && board.GetProperty("log").GetInt32() == 4249, $"missing row was offered {m.Id}");
        foreach (var name in new[] { "changed", "board", "history" })
            Verify(board.GetProperty(name).GetArrayLength() == 0, $"{name} not empty for unavailable {m.Id}");
    }
    if (missing.Length > 0)
    {
        var direct = service.E27MarketBuy(Op(), missing[0].Id, 1, now);
        Verify(!direct.Accepted && direct.Reason == "unknown-item" && direct.Changed.Count == 0, "direct purchase guard");
    }
    foreach (var invalid in new object?[] { null, false, "123", 12.5, long.MaxValue, int.MaxValue })
        Verify(Query(invalid).GetProperty("reason").GetString() == "not-marketable", "invalid or out-of-market guard");
    var represented = known.GroupBy(m => m.SearchCategory).Select(g => g.First()).ToArray();
    foreach (var m in represented)
    {
        var board = Query(m.Id);
        Verify(board.GetProperty("accepted").GetBoolean(), $"valid item hidden {m.Id}");
        var expected = E27Market.Board(m, now, new E27MarketState(), service.E27MarketSettings, market.SellerLabel);
        Verify(board.GetProperty("board").GetArrayLength() == expected.Count, $"valid listing count changed {m.Id}");
    }
    var after = service.GetInventorySnapshot(Op());
    Verify(after.Gil == before.Gil && after.Slots.SequenceEqual(before.Slots), "balance or inventory changed");
    Console.WriteLine($"rawGenerated={generated} directRulesAccepted={directRulesAccepted} unknownAccepted={acceptedUnknown} unknownListings={shownUnknown} unknownHistory={historyUnknown}");
    Console.WriteLine($"unavailableHidden={missing.Length - acceptedUnknown} availableCategories={represented.Length} gilAndBagUnchanged=true");
    Verify(acceptedUnknown == 0, "one or more unavailable items were offered");
    Console.WriteLine("PASS market item coverage");
}
