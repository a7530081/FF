// E27 adapt-market offline replay checks (work/e27/lanes/adapt-market). Pure rules only: reads market-items.json, writes nothing.
// ENGINEERING CHECKS ONLY: nothing here was run in the original client.
using System.Text.Json;
using Reimagined.Runs;

var project = FindUp("data/original-client/e27-adapt-market/market-items.json");
var path = Path.Combine(project, "data/original-client/e27-adapt-market/market-items.json");
var cat = E27MarketCatalog.Load(path);
var cfg = new E27MarketConfig();
var zeroTax = cfg with { SellerTaxPercent = 0, BuyerTaxPercent = 0 };
const long T0 = 1_796_000_000;   // a fixed unix time (no wall clock in the checks)
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what) { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what) { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what}: expected {expected} got {actual}"); }

Check("catalogue_loads_with_the_builder_counts", () =>
{
    using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
    Eq(doc.RootElement.GetProperty("counts").GetProperty("rows").GetInt32(), cat.Count, "rows");
    Eq("僱員", cat.SellerLabel, "seller label (Addon 532)");
    var potion = cat.Find(4551) ?? throw new Exception("4551 missing");   // 治療劑: PriceMid 28, PriceLow 1, CanBeHq (TC Item sheet)
    Eq(28, potion.PriceMid, "4551 PriceMid"); Eq(1, potion.PriceLow, "4551 PriceLow"); True(potion.CanHq, "4551 CanBeHq");
    True(cat.Find(1) is null, "Gil (ItemSearchCategory 0) is not marketable");
});

Check("generator_is_deterministic_per_item_and_day", () =>
{
    var f = cat.Find(5057)!;   // 黑鐵錠
    var d = E27Market.Day(T0);
    var a = JsonSerializer.Serialize(E27Market.SimListings(f, d, cfg, cat.SellerLabel));
    var b = JsonSerializer.Serialize(E27Market.SimListings(f, d, cfg, cat.SellerLabel));
    Eq(a, b, "same day");
    var differs = Enumerable.Range(1, 10).Any(k => JsonSerializer.Serialize(E27Market.SimListings(f, d + k, cfg, cat.SellerLabel)) != a);
    True(differs, "another day gives another board");
    Eq(E27Market.Day(T0 + 4199 - T0 % 4200), E27Market.Day(T0 - T0 % 4200), "one Eorzea day = 4200 s");
});

// ------------------------------------------------------------------------------------------- anti-exploit (exhaustive)
var counts = new Dictionary<string, int>();
void Count(string k) => counts[k] = counts.GetValueOrDefault(k) + 1;

Check("bands_bid_below_ask_above_vendor_for_every_row", () =>
{
    foreach (var f in cat.Items)
        foreach (var hq in new[] { false, true })
        {
            var b = E27Market.Band(f, hq);
            if (!b.Listed) { Count(hq ? "hq-unlisted" : "nq-unlisted"); continue; }
            True(b.AskFloor >= 2, $"{f.Id} floor");
            True(b.BidCeiling < b.AskFloor, $"{f.Id} hq={hq} bid {b.BidCeiling} < ask {b.AskFloor}");
            True(b.AskFloor > E27Market.VendorBuyback(f, hq), $"{f.Id} ask {b.AskFloor} > vendor buyback {E27Market.VendorBuyback(f, hq)}");
            True(b.AskFloor > f.PriceLow, $"{f.Id} ask > PriceLow (what RunService.ShopSell pays)");
            if (f.VendorMin >= 1 && !hq) True(   // gil shops sell NQ only (GilShopItem has no HQ column), so only NQ is bounded by them
b.BidCeiling < f.VendorMin, $"{f.Id} bid {b.BidCeiling} < cheapest gil shop {f.VendorMin}");
            if (f.VendorMin >= 0 && f.VendorMin <= f.PriceLow) Count("vendor-loop-outside-market");
        }
    Console.WriteLine("  " + string.Join(", ", counts.Select(kv => kv.Key + "=" + kv.Value)));
});

// The vendor bound must hold against the CURRENT shops.json, not only the snapshot taken into market-items.json: a later shops rebuild
// that adds a cheaper gil-shop line would otherwise open a buy-from-vendor / sell-to-simulator loop silently.
Check("nq_bid_below_every_priced_gil_shop_line_of_the_live_shops_json", () =>
{
    var shops = Path.Combine(project, "data/original-client/items/shops.json");
    True(File.Exists(shops), "shops.json present: " + shops);
    using var doc = JsonDocument.Parse(File.ReadAllBytes(shops));
    var lines = 0;
    foreach (var s in doc.RootElement.GetProperty("shops").EnumerateArray())
        foreach (var it in s.GetProperty("items").EnumerateArray())
        {
            if (!it.TryGetProperty("price", out var p) || p.ValueKind != JsonValueKind.Number) continue;
            if (cat.Find(it.GetProperty("item").GetInt32()) is not { } f) continue;
            var b = E27Market.Band(f, false);
            if (!b.Listed) continue;
            True(b.BidCeiling < p.GetInt32(), $"item {f.Id}: NQ bid {b.BidCeiling} < gil shop {s.GetProperty("shop").GetInt32()} price {p.GetInt32()}");
            lines++;
        }
    Console.WriteLine($"  {lines} priced gil-shop lines checked");
});

Check("every_generated_ask_and_history_row_stays_in_band_over_60_days", () =>
{
    var d0 = E27Market.Day(T0);
    var st = new E27MarketState();
    long listings = 0;
    foreach (var f in cat.Items)
    {
        var nq = E27Market.Band(f, false); var hq = E27Market.Band(f, true);
        var minAsk = new[] { int.MaxValue, int.MaxValue };
        for (var d = d0; d < d0 + 60; d++)
            foreach (var l in E27Market.SimListings(f, d, cfg, ""))
            {
                var b = l.Hq ? hq : nq;
                True(l.Unit >= b.AskFloor && l.Unit <= b.AskCeil, $"{f.Id} day {d} unit {l.Unit} in [{b.AskFloor},{b.AskCeil}]");
                True(l.Qty >= 1 && l.Qty <= f.Stack, $"{f.Id} qty");
                True(!l.Hq || f.CanHq, $"{f.Id} HQ only when CanBeHq");
                minAsk[l.Hq ? 1 : 0] = Math.Min(minAsk[l.Hq ? 1 : 0], l.Unit); listings++;
            }
        if (minAsk[0] != int.MaxValue) True(nq.BidCeiling < minAsk[0], $"{f.Id} NQ max bid < min ask over all days");
        if (minAsk[1] != int.MaxValue) True(hq.BidCeiling < minAsk[1], $"{f.Id} HQ max bid < min ask over all days");
        foreach (var h in E27Market.History(f, T0, st, cfg))
        {
            var b = h.Hq ? hq : nq;
            True(h.Unit >= b.AskFloor && h.Unit <= b.AskCeil && h.Time < T0, $"{f.Id} history row in band and in the past");
        }
    }
    Console.WriteLine($"  {listings} simulated listings checked");
});

long Gil(E27MarketResult r) => r.Accepted ? r.GilDelta : throw new Exception("refused: " + r.Reason);

// A greedy adversary per item over 30 days, with every tax at 0 (worst case): (a) buy the cheapest simulated listing, relist it at the
// highest price simulated buyers accept, wait until it sells, collect; (b) buy the cheapest listing and sell it to the gil shop at
// PriceLow; (c) buy from the cheapest gil shop at VendorMin and relist at the bid ceiling. Every cycle must lose gil.
Check("no_buy_low_sell_high_loop_against_the_simulator_and_vendors", () =>
{
    var rows = cat.Items.Where(f => E27Market.Band(f, false).Listed).OrderBy(f => f.Id).ToList();
    var sample = rows.Where(f => f.VendorMin >= 1).Concat(rows.Where((f, i) => f.VendorMin < 1 && i % 7 == 0)).ToList();
    long cycles = 0, profitable = 0, worst = long.MinValue;
    foreach (var f in sample)
    {
        var st = new E27MarketState();
        for (var k = 0; k < 30; k++)
        {
            var now = T0 + k * E27Market.DaySeconds;
            var board = E27Market.Board(f, now, st, zeroTax, cat.SellerLabel).Where(l => !l.Own).ToList();
            if (board.Count == 0) continue;
            var cheapest = board[0];
            var paid = -Gil(E27Market.Buy(st, cat, zeroTax, f.Id, cheapest.Id, long.MaxValue / 4, now));
            // (b) straight to the vendor
            var vendor = E27Market.VendorBuyback(f, cheapest.Hq) * cheapest.Qty;
            cycles++; if (vendor >= paid) profitable++; worst = Math.Max(worst, vendor - paid);
            // (a) relist at the bid ceiling and let the buyers take it (up to 30 days)
            var bid = E27Market.Band(f, cheapest.Hq).BidCeiling;
            if (bid >= 1)
            {
                var before = st.RetainerGil;
                var lr = E27Market.List(st, cat, zeroTax, 1, 0, f.Id, cheapest.Hq, cheapest.Qty, 30000, bid, now);
                True(lr.Accepted, "list " + lr.Reason);
                for (var w = 1; w <= 90 && st.Listings.Count > 0; w++) E27Market.Resolve(st, cat, zeroTax, now + w * E27Market.TickSeconds);
                if (st.Listings.Count > 0) { E27Market.Withdraw(st, cat, zeroTax, st.Listings[0].Id, now + 91 * E27Market.TickSeconds); continue; }
                var got = st.RetainerGil - before;
                cycles++; if (got >= paid) profitable++; worst = Math.Max(worst, got - paid);
            }
        }
        if (f.VendorMin >= 1)
        {
            var nqBid = E27Market.Band(f, false).BidCeiling;
            cycles++; if (nqBid >= f.VendorMin) profitable++; worst = Math.Max(worst, (long)nqBid - f.VendorMin);
        }
    }
    Console.WriteLine($"  {sample.Count} items, {cycles} cycles, best cycle result {worst} gil");
    Eq(0L, profitable, "profitable cycles");
    True(worst < 0, "every cycle loses gil");
});

Check("relisting_withdrawing_or_repricing_cannot_reroll_or_exceed_demand", () =>
{
    var f = cat.Items.Where(x => x.Stack >= 99 && E27Market.Band(x, false).BidCeiling >= 10).OrderBy(x => x.Id).First();
    var bid = E27Market.Band(f, false).BidCeiling;
    var st = new E27MarketState();
    var now = T0 - T0 % E27Market.DaySeconds;
    var day = E27Market.Day(now);
    var demand = E27Market.Demand(f, day, cfg);
    // 3 retainers x 20 listings of 1 unit at the bid ceiling, churned every tick within the same day
    for (var r = 0; r < 3; r++) for (var i = 0; i < 20; i++) True(E27Market.List(st, cat, cfg, 3, r, f.Id, false, 1, 30000, bid, now).Accepted, "list");
    for (var t = 1; t <= 2; t++)
    {
        var at = now + t * E27Market.TickSeconds;
        E27Market.Resolve(st, cat, cfg, at);
        foreach (var l in st.Listings.ToList())
        {
            E27Market.Withdraw(st, cat, cfg, l.Id, at);
            E27Market.List(st, cat, cfg, 3, l.Retainer, f.Id, false, 1, 30000, bid, at);
        }
    }
    var soldToday = st.Log.Where(s => s.Kind == "player-sale" && E27Market.Day(s.Time) == day).Sum(s => s.Qty);
    True(soldToday <= demand, $"sold {soldToday} <= demand {demand}");
    Eq(soldToday, st.DemandUsed.GetValueOrDefault(f.Id + ":" + day), "demand bookkeeping");
    // same history replayed from a copy gives the same result (no hidden randomness)
    var a = new E27MarketState(); var b = new E27MarketState();
    foreach (var s in new[] { a, b }) { E27Market.List(s, cat, cfg, 1, 0, f.Id, false, 1, 30000, bid, now); E27Market.Resolve(s, cat, cfg, now + 30 * E27Market.TickSeconds); }
    Eq(JsonSerializer.Serialize(a), JsonSerializer.Serialize(b), "replay");
});

Check("listings_above_the_bid_ceiling_never_sell", () =>
{
    var f = cat.Find(5057)!;
    var st = new E27MarketState();
    var b = E27Market.Band(f, false);
    E27Market.List(st, cat, cfg, 1, 0, f.Id, false, 1, 30000, b.BidCeiling + 1, T0);
    E27Market.Resolve(st, cat, cfg, T0 + 400 * E27Market.TickSeconds);
    Eq(1, st.Listings.Count, "still listed");
});

Check("seller_tax_is_5_percent_rounded_down_and_paid_to_the_retainer", () =>
{
    var f = cat.Items.Where(x => E27Market.Band(x, false).BidCeiling >= 200).OrderBy(x => x.Id).First();
    var st = new E27MarketState();
    var unit = E27Market.Band(f, false).BidCeiling / 4;   // cheap: high chance per tick
    E27Market.List(st, cat, cfg, 1, 0, f.Id, false, 1, 30000, unit, T0);
    for (var w = 1; w <= 200 && st.Listings.Count > 0; w++) E27Market.Resolve(st, cat, cfg, T0 + w * E27Market.TickSeconds);
    Eq(0, st.Listings.Count, "sold");
    Eq(unit - unit * 5L / 100, st.RetainerGil, "proceeds after tax");
    var c = E27Market.Collect(st, cat, cfg, 0, T0 + 300 * E27Market.TickSeconds);
    Eq(unit - unit * 5L / 100, c.GilDelta, "collect"); Eq(0L, st.RetainerGil, "retainer emptied");
    Eq("nothing-to-collect", E27Market.Collect(st, cat, cfg, 0, T0 + 301 * E27Market.TickSeconds).Reason, "second collect");
});

Check("without_retainers_the_board_is_browse_and_buy_only", () =>
{
    var f = cat.Find(5057)!;
    var st = new E27MarketState();
    Eq("retainer-missing", E27Market.List(st, cat, cfg, 0, 0, f.Id, false, 1, 30000, 50, T0).Reason, "listing refused");
    var now = T0;
    for (var k = 0; k < 10 && E27Market.Board(f, now, st, cfg, "").Count == 0; k++) now += E27Market.DaySeconds;
    var l = E27Market.Board(f, now, st, cfg, cat.SellerLabel)[0];
    var r = E27Market.Buy(st, cat, cfg, f.Id, l.Id, 10_000_000, now);
    True(r.Accepted, "buy " + r.Reason);
    Eq(-(long)l.Unit * l.Qty, r.GilDelta, "price (buyer tax 0, OPEN)");
    Eq(l.Qty, r.QtyIn, "whole listing");
    Eq("listing-gone", E27Market.Buy(st, cat, cfg, f.Id, l.Id, 10_000_000, now).Reason, "bought once");
    Eq("listing-expired", E27Market.Buy(st, cat, cfg, f.Id, l.Id, 10_000_000, now + E27Market.DaySeconds).Reason, "next day");
    if (E27Market.Board(f, now, st, cfg, "").FirstOrDefault(x => !x.Own) is { } other)
        Eq("not-enough-gil", E27Market.Buy(st, cat, cfg, f.Id, other.Id, 0, now).Reason, "poor buyer refused");
    Eq("not-marketable", E27Market.Buy(st, cat, cfg, 1, 1, 10, now).Reason, "gil row");
});

Check("state_survives_a_json_round_trip_and_replays_identically", () =>
{
    var f = cat.Find(5057)!;
    var st = new E27MarketState();
    E27Market.List(st, cat, cfg, 2, 1, f.Id, false, 3, 30000, E27Market.Band(f, false).BidCeiling / 2, T0);
    E27Market.List(st, cat, cfg, 2, 0, f.Id, true, 1, 30000, E27Market.Band(f, true).BidCeiling, T0);
    var json = JsonSerializer.Serialize(st);
    var back = JsonSerializer.Deserialize<E27MarketState>(json)!;
    Eq(json, JsonSerializer.Serialize(back), "round trip");
    var later = T0 + 20 * E27Market.TickSeconds;
    E27Market.Resolve(st, cat, cfg, later); E27Market.Resolve(back, cat, cfg, later);
    Eq(JsonSerializer.Serialize(st), JsonSerializer.Serialize(back), "same outcome after reload");
    var again = JsonSerializer.Serialize(back);
    E27Market.Resolve(back, cat, cfg, later);
    Eq(again, JsonSerializer.Serialize(back), "resolving the same time twice changes nothing");
    var copy = st.Copy();
    Eq(JsonSerializer.Serialize(st), JsonSerializer.Serialize(copy), "Copy()");
});

Check("limits_and_refusals", () =>
{
    var f = cat.Find(5057)!;
    var st = new E27MarketState();
    for (var i = 0; i < 20; i++) True(E27Market.List(st, cat, cfg, 1, 0, f.Id, false, 1, 30000, 999_999, T0).Accepted, "list " + i);
    Eq("retainer-full", E27Market.List(st, cat, cfg, 1, 0, f.Id, false, 1, 30000, 999_999, T0).Reason, "21st");
    Eq("bad-retainer", E27Market.List(st, cat, cfg, 1, 1, f.Id, false, 1, 30000, 10, T0).Reason, "retainer index");
    Eq("bad-quantity", E27Market.List(st, cat, cfg, 2, 1, f.Id, false, f.Stack + 1, 30000, 10, T0).Reason, "over stack");
    Eq("bad-price", E27Market.List(st, cat, cfg, 2, 1, f.Id, false, 1, 30000, 0, T0).Reason, "zero price");
    Eq("damaged", E27Market.List(st, cat, cfg, 2, 1, f.Id, false, 1, 29999, 10, T0).Reason, "condition below 100% (LogMessage 746)");
    var noHq = cat.Items.First(x => !x.CanHq);
    Eq("bad-quality", E27Market.List(st, cat, cfg, 2, 1, noHq.Id, true, 1, 30000, 10, T0).Reason, "HQ of a no-HQ item");
    Eq("own-listing", E27Market.Buy(st, cat, cfg, f.Id, st.Listings[0].Id, 10_000_000, T0).Reason, "own listing");
    var w = E27Market.Withdraw(st, cat, cfg, st.Listings[0].Id, T0);
    True(w.Accepted && w.ItemIn == f.Id && w.QtyIn == 1, "withdraw returns the item");
    Eq("listing-gone", E27Market.Withdraw(st, cat, cfg, w.Listing!.Id, T0).Reason, "withdraw twice");
    var r = E27Market.Reprice(st, cat, cfg, st.Listings[0].Id, 12, T0);
    True(r.Accepted && st.Listings[0].Unit == 12, "reprice");
});

Check("long_absence_resolves_at_most_the_catch_up_window", () =>
{
    var f = cat.Find(5057)!;
    var st = new E27MarketState();
    E27Market.List(st, cat, cfg, 1, 0, f.Id, false, 1, 30000, E27Market.Band(f, false).BidCeiling, T0);
    var far = T0 + 10_000 * E27Market.TickSeconds;
    E27Market.Resolve(st, cat, cfg, far);
    Eq(E27Market.Tick(far), st.LastTick, "last tick");
});

Console.WriteLine($"{total} checks, {failed} failed");
return failed == 0 ? 0 : 1;

static string FindUp(string rel)
{
    var env = Environment.GetEnvironmentVariable("E27_MARKET_ROOT");
    if (env is not null) return env;
    for (var d = new DirectoryInfo(AppContext.BaseDirectory); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, rel))) return d.FullName;
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, rel))) return d.FullName;
    throw new FileNotFoundException(rel);
}
