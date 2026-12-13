// E27 adapt-market glue checks (patch 2: needs the State.cs HOOK). RunService.E27AdaptMarket.cs + E27AdaptMarketHost.cs over a real save.
// Reads the project's data (read-only); writes saves only under E27_MARKET_TMP, which must contain "adapt-market".
// ENGINEERING CHECKS ONLY: nothing here was run in the original client.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = Environment.GetEnvironmentVariable("E27_MARKET_ROOT") ?? FindUp("docs/MASTER-SPEC-V3.1.md");
var marketPath = Path.Combine(Environment.GetEnvironmentVariable("E27_MARKET_DATA_ROOT") ?? project, "data/original-client/e27-adapt-market/market-items.json");
var tmpRoot = Environment.GetEnvironmentVariable("E27_MARKET_TMP") ?? Path.Combine(Path.GetTempPath(), "adapt-market-glue");
if (!tmpRoot.Replace('\\', '/').Contains("adapt-market")) { Console.WriteLine("refusing to write outside adapt-market*: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var cat = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
var starters = StarterData.Load(project);
var market = E27MarketCatalog.Load(marketPath);
const long T0 = 1_796_000_000;
var failed = 0; var total = 0;
void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what) { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what) { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what}: expected {expected} got {actual}"); }

var seq = 0;
Operation Op() => new("op-" + ++seq, "owner", "character");
string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
RunService Open(string save, int retainers)
{
    var s = new RunService(JobData.LoadManifest(Path.Combine(project, "data/jobs")), save);
    s.AttachItems(cat, starters, null);
    s.AttachE27Market(market);
    s.E27MarketRetainers = retainers;
    return s;
}
RunService Fresh(string tag, long gil, int retainers, out string save)
{
    save = FreshSave(tag);
    var s = Open(save, retainers);
    s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
    if (gil > 0) True(s.ChangeGil(Op(), gil).Result.Accepted, "gil grant");
    return s;
}
int BagCount(RunService s, int item) => s.GetInventorySnapshot(Op()).Slots.Where(x => x.Container is >= 0 and <= 3 && x.ItemId == item).Sum(x => x.Quantity);
long GilOf(RunService s) => s.GetInventorySnapshot(Op()).Gil;
const int Ingot = 5057;   // 黑鐵錠 (TC Item 5057, in items.json and market-items.json)
long DayWithBoard(RunService s, int item)
{
    for (var k = 0; k < 20; k++)
    {
        var at = T0 + k * E27Market.DaySeconds;
        if (s.E27MarketBoard(Op(), item, at).Board.Any(l => !l.Own)) return at;
    }
    throw new Exception("no listings in 20 days");
}

Check("market_rows_known_to_the_bag_rules", () =>
{
    var known = market.Items.Count(f => cat.Find(f.Id) is not null);
    Console.WriteLine($"  {known} of {market.Count} marketable rows are in items.json (the rest are refused as unknown-item)");
    True(known > 0, "some rows");
});

Check("buy_moves_gil_and_items_in_one_receipted_operation", () =>
{
    var s = Fresh("buy", 1_000_000, 0, out _);
    var at = DayWithBoard(s, Ingot);
    var l = s.E27MarketBoard(Op(), Ingot, at).Board.First(x => !x.Own);
    var gil0 = GilOf(s); var bag0 = BagCount(s, Ingot);
    var op = Op();
    var r = s.E27MarketBuy(op, Ingot, l.Id, at);
    True(r.Accepted, "buy " + r.Reason);
    Eq(gil0 - (long)l.Unit * l.Qty, GilOf(s), "gil");
    Eq(bag0 + l.Qty, BagCount(s, Ingot), "bag");
    var replay = s.E27MarketBuy(op, Ingot, l.Id, at);
    Eq(JsonSerializer.Serialize(r), JsonSerializer.Serialize(replay), "receipt replay");
    Eq(gil0 - (long)l.Unit * l.Qty, GilOf(s), "no double charge");
    Eq("listing-gone", s.E27MarketBuy(Op(), Ingot, l.Id, at).Reason, "second buy");
});

Check("refusals_change_nothing", () =>
{
    var s = Fresh("poor", 0, 0, out _);
    var at = DayWithBoard(s, Ingot);
    var l = s.E27MarketBoard(Op(), Ingot, at).Board.First(x => !x.Own);
    var gil0 = GilOf(s); var bag0 = BagCount(s, Ingot);
    if (gil0 < (long)l.Unit * l.Qty) Eq("not-enough-gil", s.E27MarketBuy(Op(), Ingot, l.Id, at).Reason, "poor");
    Eq(gil0, GilOf(s), "gil"); Eq(bag0, BagCount(s, Ingot), "bag");
    Eq("retainer-missing", s.E27MarketList(Op(), 0, 0, 1, 10, 0, at).Reason, "no retainer: browse and buy only");
});

Check("list_sell_collect_and_withdraw_with_a_virtual_retainer_survive_reload", () =>
{
    var s = Fresh("sell", 1_000_000, 1, out var save);
    var at = DayWithBoard(s, Ingot);
    var l = s.E27MarketBoard(Op(), Ingot, at).Board.First(x => !x.Own);
    True(s.E27MarketBuy(Op(), Ingot, l.Id, at).Accepted, "buy");
    var slot = s.GetInventorySnapshot(Op()).Slots.First(x => x.Container is >= 0 and <= 3 && x.ItemId == Ingot);
    var bid = E27Market.Band(market.Find(Ingot)!, slot.Hq).BidCeiling;
    var list = s.E27MarketList(Op(), slot.Container, slot.Slot, 1, Math.Max(1, bid / 3), 0, at);
    True(list.Accepted, "list " + list.Reason);
    Eq(1, list.OwnListings.Count, "own listing");
    // reload from disk: the listing persists
    var s2 = Open(save, 1);
    Eq(1, s2.E27MarketBoard(Op(), Ingot, at).OwnListings.Count, "after reload");
    long when = at;
    for (var w = 1; w <= 300 && s2.E27MarketBoard(Op(), 0, at + w * E27Market.TickSeconds).OwnListings.Count > 0; w++) when = at + (w + 1) * E27Market.TickSeconds;
    var gil0 = GilOf(s2);
    var c = s2.E27MarketCollect(Op(), when);
    True(c.Accepted, "collect " + c.Reason);
    var unit = Math.Max(1, bid / 3);
    Eq(gil0 + unit - unit * 5L / 100, GilOf(s2), "proceeds after 5% seller tax");
    // withdraw path
    var slot2 = s2.GetInventorySnapshot(Op()).Slots.First(x => x.Container is >= 0 and <= 3 && x.ItemId == Ingot);
    var bag0 = BagCount(s2, Ingot);
    var l2 = s2.E27MarketList(Op(), slot2.Container, slot2.Slot, 1, 999_999, 0, when);
    True(l2.Accepted, "list 2");
    Eq(bag0 - 1, BagCount(s2, Ingot), "escrowed");
    var w2 = s2.E27MarketWithdraw(Op(), l2.Board[0].Id, when);
    True(w2.Accepted, "withdraw " + w2.Reason);
    Eq(bag0, BagCount(s2, Ingot), "returned");
});

Check("host_json_contract_and_log_rows", () =>
{
    var s = Fresh("host", 1_000_000, 0, out _);
    var n = 0;
    var host = new E27AdaptMarketHost(s, w => new Operation("host-" + w + "-" + ++n, "owner", "character"), _ => { }, () => DayWithBoard(s, Ingot));
    var board = JsonNode.Parse(JsonSerializer.Serialize(host.Handle(Msg($"{{\"type\":\"market-op\",\"ctx\":7,\"op\":\"board\",\"item\":{Ingot}}}"))))!;
    Eq(true, (bool)board["accepted"]!, "board accepted");
    Eq(7L, board["ctx"]!.GetValue<long>(), "ctx");
    var first = board["board"]!.AsArray()[0]!;
    Eq("僱員", (string)first["seller"]!, "seller label");
    var buy = JsonNode.Parse(JsonSerializer.Serialize(host.Handle(Msg($"{{\"type\":\"market-op\",\"ctx\":8,\"op\":\"buy\",\"item\":{Ingot},\"listing\":\"{(string)first["id"]!}\"}}"))))!;
    Eq(true, (bool)buy["accepted"]!, "buy accepted");
    Eq((int)first["qty"]! > 1 ? 734 : 735, (int)buy["log"]!, "LogMessage row");
    True(buy["changed"]!.AsArray().Count >= 2, "bag slot and gil slot changed");
    var list = JsonNode.Parse(JsonSerializer.Serialize(host.Handle(Msg("{\"type\":\"market-op\",\"ctx\":9,\"op\":\"list\",\"c\":0,\"s\":0,\"qty\":1,\"unit\":10}"))))!;
    Eq(491, (int)list["log"]!, "retainer missing -> LogMessage 491");
    var status = JsonNode.Parse(JsonSerializer.Serialize(host.Handle(Msg("{\"type\":\"market-op\",\"ctx\":10,\"op\":\"status\"}"))))!;
    Eq(true, (bool)status["accepted"]!, "status accepted");
    Eq(0, (int)status["log"]!, "status prints no LogMessage");
    var bad = JsonNode.Parse(JsonSerializer.Serialize(host.Handle(Msg("{\"type\":\"market-op\",\"op\":\"nope\"}"))))!;
    Eq("unknown-op", (string)bad["reason"]!, "unknown op");
});

Console.WriteLine($"{total} checks, {failed} failed");
return failed == 0 ? 0 : 1;

static JsonObject Msg(string json) => JsonNode.Parse(json)!.AsObject();   // the Link parses JSON lines, so do the checks

static string FindUp(string rel)
{
    for (var d = new DirectoryInfo(AppContext.BaseDirectory); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, rel))) return d.FullName;
    throw new FileNotFoundException(rel);
}
