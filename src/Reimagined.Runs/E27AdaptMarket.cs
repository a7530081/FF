using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

// E27 adapt-market (改編, work/e27/lanes/adapt-market). NPC-simulated market board for single play. New file, pure rules:
// no I/O except E27MarketCatalog.Load, no clock (callers pass unix seconds), no inventory access (callers apply the returned
// deltas inside their own store.Mutate). Nothing here is reachable until the HOOKS.md lines are applied, and the host switch
// OF_E27_MARKET is default off. Labels: MEASURED = TC sheet/script text, INFERRED = community or reasoning, IC = implementation_choice.

/// <summary>One market-items.json row (TC Item sheet source columns 16, 20, 25, 26, 27; lowest GilShop price from shops.json).</summary>
public sealed record E27MarketItem(int Id, int SearchCategory, int Stack, int PriceMid, int PriceLow, bool CanHq, int VendorMin);

/// <summary>data/original-client/e27-adapt-market/market-items.json.</summary>
public sealed class E27MarketCatalog
{
    private readonly Dictionary<int, E27MarketItem> rows;
    public E27MarketCatalog(IEnumerable<E27MarketItem> items, string sellerLabel) { rows = items.ToDictionary(i => i.Id); SellerLabel = sellerLabel; }
    public string SellerLabel { get; }
    public int Count => rows.Count;
    public IEnumerable<E27MarketItem> Items => rows.Values;
    public E27MarketItem? Find(int id) => rows.TryGetValue(id, out var r) ? r : null;

    public static E27MarketCatalog Load(string path)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var root = doc.RootElement;
        if (root.GetProperty("schema").GetString() != "e27-adapt-market-items/1") throw new InvalidDataException("market-items schema");
        var list = new List<E27MarketItem>();
        foreach (var r in root.GetProperty("rows").EnumerateArray())
        {
            int C(int i) => r[i].GetInt32();
            list.Add(new E27MarketItem(C(0), C(1), Math.Max(1, C(2)), C(3), C(4), C(5) != 0, C(6)));
        }
        return new E27MarketCatalog(list, root.GetProperty("sellerLabel").GetProperty("text").GetString() ?? "");
    }
}

/// <summary>Price band of one item quality. Every simulated ask is in [AskFloor, AskCeil]; simulated buyers never pay more than BidCeiling.</summary>
public sealed record E27MarketBand(bool Listed, int AskFloor, int AskCeil, int BidCeiling);

/// <summary>A simulated NPC listing (MarketBoardItemListing row candidate) or one of the player's own.</summary>
public sealed record E27MarketListing(ulong Id, int Item, bool Hq, int Qty, int Unit, string Seller, bool Own, long Created);

/// <summary>A history row (MarketBoardItemListingHistory row candidate). Buyer is "" for simulated buyers (no name source, OPEN).</summary>
public sealed record E27MarketSale(int Item, bool Hq, int Qty, int Unit, long Time, string Buyer, string Kind);

public sealed class E27PlayerListing
{
    public ulong Id { get; set; }
    public int Retainer { get; set; }
    public int Item { get; set; }
    public bool Hq { get; set; }
    public int Qty { get; set; }
    public int Unit { get; set; }
    public int Condition { get; set; } = 30000;
    public long CreatedTick { get; set; }
}

/// <summary>Persistent market state of one character (HOOK: Career.E27Market in State.cs). Plain JSON-serialisable data.</summary>
public sealed class E27MarketState
{
    public int Version { get; set; } = 1;
    public long LastTick { get; set; } = -1;
    public ulong NextSerial { get; set; } = 1;
    public long RetainerGil { get; set; }
    public List<E27PlayerListing> Listings { get; set; } = [];
    /// <summary>"day" -> simulated listing ids already bought by the player that Eorzea day.</summary>
    public SortedDictionary<string, SortedSet<ulong>> Bought { get; set; } = new(StringComparer.Ordinal);
    /// <summary>"item:day" -> units of simulated demand already used by the player's sales.</summary>
    public SortedDictionary<string, int> DemandUsed { get; set; } = new(StringComparer.Ordinal);
    public List<E27MarketSale> Log { get; set; } = [];

    public E27MarketState Copy() => JsonSerializer.Deserialize<E27MarketState>(JsonSerializer.Serialize(this))!;
}

/// <summary>Result of one market operation. Gil and item deltas are applied by the caller in the same Mutate; nothing is applied on refusal.</summary>
public sealed record E27MarketResult(bool Accepted, string? Reason, long GilDelta, int ItemIn, int QtyIn, bool HqIn, int ConditionIn,
    E27MarketListing? Listing, List<E27MarketSale> Sales)
{
    public static E27MarketResult No(string reason) => new(false, reason, 0, 0, 0, false, 0, null, []);
}

/// <summary>Tunables. Defaults are the documented values (DESIGN.md); tests override them.</summary>
public sealed record E27MarketConfig
{
    public ulong WorldSeed { get; init; } = 0x45323741444D4B54UL;   // "E27ADMKT"
    /// <summary>MEASURED text (HowToPage 0: 賣出道具時，成交價格的5%會作為稅金上繳). City reductions (GetMarketSellTaxRates) OPEN.</summary>
    public int SellerTaxPercent { get; init; } = 5;
    /// <summary>OPEN: the purchase dialog (Addon) carries a 間接稅（%）line whose rate is not measured. Default 0.</summary>
    public int BuyerTaxPercent { get; init; }
    /// <summary>INFERRED (community): 20 listings per retainer.</summary>
    public int ListingsPerRetainer { get; init; } = 20;
    public int MaxUnitPrice { get; init; } = InvContainers.MaxGil;
    /// <summary>IC: at most this many sale ticks are resolved after a long absence (7 real days of 1400 s ticks).</summary>
    public int MaxCatchUpTicks { get; init; } = 432;
    public int LogSize { get; init; } = 200;
}

public static class E27Market
{
    /// <summary>1 Eorzea day = 70 real minutes (ET = unix*144/7, the formula of work/original-client-run/weather_front.py).</summary>
    public const long DaySeconds = 4200;
    /// <summary>Sale tick = 8 Eorzea hours (1400 s), the weather period of weather_front.py.</summary>
    public const long TickSeconds = 1400;
    public const int MaxSimListings = 12;
    public static readonly int[] QtyBands = [1, 2, 3, 5, 10, 12, 20, 30, 50, 99];

    public static long Day(long unix) => Math.DivRem(unix, DaySeconds, out var r) - (r < 0 ? 1 : 0);
    public static long Tick(long unix) => Math.DivRem(unix, TickSeconds, out var r) - (r < 0 ? 1 : 0);

    // -------------------------------------------------------------------------------------------- pricing (IC-MKT-PRICE-1)
    /// <summary>What a gil shop pays per unit (RunService.ShopSell pays Item.PriceLow for NQ and HQ). The HQ guard (+10%) keeps the
    /// floor safe if an HQ premium is ever added (INFERRED original behaviour).</summary>
    public static long VendorBuyback(E27MarketItem f, bool hq) => hq ? (f.PriceLow * 11L + 9) / 10 : f.PriceLow;

    public static E27MarketBand Band(E27MarketItem f, bool hq)
    {
        if (hq && !f.CanHq) return new(false, 0, 0, 0);
        long b = f.VendorMin >= 1 ? Math.Max(1, f.VendorMin * 9L / 10)          // vendor-stocked: 90% of the cheapest gil shop
               : f.PriceMid > 0 ? (f.PriceMid * 3L + 1) / 2                     // otherwise 150% of PriceMid
               : f.PriceLow * 4L;                                               // otherwise 4 x PriceLow
        if (b <= 0) return new(false, 0, 0, 0);
        if (hq) b = (b * 13 + 9) / 10;                                          // HQ: +30%
        long floor = Math.Max(Math.Max(b, VendorBuyback(f, hq) + 1), 2);
        if (floor > InvContainers.MaxGil / 2) return new(false, 0, 0, 0);
        long ceil = floor + Math.Max(1, floor * 6 / 10);
        long bid = floor * 95 / 100;
        if (bid >= floor) bid = floor - 1;
        if (!hq && f.VendorMin >= 1) bid = Math.Min(bid, f.VendorMin - 1L);    // never above the gil-shop price
        return new(true, (int)floor, (int)ceil, (int)Math.Max(0, bid));
    }

    // -------------------------------------------------------------------------------------------- deterministic generator
    private static ulong Seed(ulong world, string kind, params long[] parts)
    {
        var h = 14695981039346656037UL ^ world;
        foreach (var b in Encoding.UTF8.GetBytes(kind)) { h ^= b; h *= 1099511628211UL; }
        foreach (var p in parts) for (var i = 0; i < 8; i++) { h ^= (byte)(p >> (8 * i)); h *= 1099511628211UL; }
        return h;
    }

    /// <summary>SplitMix64, portable (the same sequence in any language).</summary>
    public sealed class Rng(ulong seed)
    {
        private ulong s = seed;
        public ulong NextU64() { var z = s += 0x9E3779B97F4A7C15UL; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL; return z ^ (z >> 31); }
        public double NextDouble() => (NextU64() >> 11) * (1.0 / (1UL << 53));
        public int Next(int n) => n <= 1 ? 0 : (int)(NextU64() % (ulong)n);
    }

    private static int PickQty(Rng r, int stack)
    {
        var bands = QtyBands.Where(q => q <= stack).ToArray();
        return bands.Length == 0 ? 1 : bands[r.Next(bands.Length)];
    }

    private static int Ask(Rng r, E27MarketBand band)
    {
        var u = r.NextDouble();
        return band.AskFloor + (int)Math.Floor((band.AskCeil - band.AskFloor) * u * u);
    }

    /// <summary>The simulated NPC listings of an item on an Eorzea day, before removing what the player bought. Sorted by unit price.</summary>
    public static List<E27MarketListing> SimListings(E27MarketItem f, long day, E27MarketConfig cfg, string seller)
    {
        var nq = Band(f, false); var hq = Band(f, true);
        var res = new List<E27MarketListing>();
        if (!nq.Listed) return res;
        var r = new Rng(Seed(cfg.WorldSeed, "ask", f.Id, day));
        var n = r.NextDouble() < 0.15 ? 0 : 1 + r.Next(MaxSimListings);
        for (var i = 0; i < n; i++)
        {
            var isHq = hq.Listed && r.NextDouble() < 0.30;
            var qty = PickQty(r, f.Stack);
            var unit = Ask(r, isHq ? hq : nq);
            var id = ((ulong)(uint)day << 32) | ((ulong)(uint)f.Id << 5) | (uint)i;
            res.Add(new E27MarketListing(id, f.Id, isHq, qty, unit, seller, false, day * DaySeconds));
        }
        return res.OrderBy(l => l.Unit).ThenBy(l => l.Id).ToList();
    }

    /// <summary>IC: units the simulated buyers take from the player's listings of this item on this day = half the simulated supply (min 1).</summary>
    public static int Demand(E27MarketItem f, long day, E27MarketConfig cfg)
    {
        var sim = SimListings(f, day, cfg, "");
        var supply = sim.Sum(l => l.Qty);
        return supply > 0 ? Math.Max(1, supply / 2) : 1 + new Rng(Seed(cfg.WorldSeed, "demand", f.Id, day)).Next(3);
    }

    /// <summary>Simulated sale history (20 rows, newest first) merged with the player's own market log for the item.</summary>
    public static List<E27MarketSale> History(E27MarketItem f, long now, E27MarketState st, E27MarketConfig cfg, int count = 20)
    {
        var res = new List<E27MarketSale>(st.Log.Where(s => s.Item == f.Id && s.Time <= now));
        var nq = Band(f, false); var hq = Band(f, true);
        if (nq.Listed)
        {
            var today = Day(now);
            var sims = 0;
            for (long d = today - 1; d >= today - 30 && sims < count; d--)
            {
                var r = new Rng(Seed(cfg.WorldSeed, "hist", f.Id, d));
                var k = r.Next(4);
                for (var i = 0; i < k; i++)
                {
                    var isHq = hq.Listed && r.NextDouble() < 0.30;
                    var b = isHq ? hq : nq;
                    var u = r.NextDouble();
                    var unit = b.AskFloor + (int)Math.Floor((b.AskCeil - b.AskFloor) * 0.5 * u);
                    res.Add(new E27MarketSale(f.Id, isHq, PickQty(r, f.Stack), unit, d * DaySeconds + r.Next((int)DaySeconds), "", "sim")); sims++;
                }
            }
        }
        return res.OrderByDescending(s => s.Time).Take(count).ToList();
    }

    /// <summary>What the board shows now: simulated listings not yet bought plus the player's own (Own = true). Sorted by unit price.</summary>
    public static List<E27MarketListing> Board(E27MarketItem f, long now, E27MarketState st, E27MarketConfig cfg, string seller)
    {
        var day = Day(now);
        var bought = st.Bought.TryGetValue(day.ToString(), out var b) ? b : null;
        var res = SimListings(f, day, cfg, seller).Where(l => bought is null || !bought.Contains(l.Id)).ToList();
        res.AddRange(st.Listings.Where(l => l.Item == f.Id).Select(l => new E27MarketListing(l.Id, l.Item, l.Hq, l.Qty, l.Unit, seller, true, l.CreatedTick * TickSeconds)));
        return res.OrderBy(l => l.Unit).ThenBy(l => l.Own).ThenBy(l => l.Id).ToList();
    }

    private static long Tax(long total, int percent) => total * percent / 100;   // IC: rounded down

    private static void Prune(E27MarketState st, long day)
    {
        foreach (var k in st.Bought.Keys.Where(k => long.Parse(k) < day - 2).ToList()) st.Bought.Remove(k);
        foreach (var k in st.DemandUsed.Keys.Where(k => long.Parse(k[(k.IndexOf(':') + 1)..]) < day - 2).ToList()) st.DemandUsed.Remove(k);
    }

    private static void AddLog(E27MarketState st, E27MarketSale s, E27MarketConfig cfg)
    {
        st.Log.Add(s);
        if (st.Log.Count > cfg.LogSize) st.Log.RemoveRange(0, st.Log.Count - cfg.LogSize);
    }

    // -------------------------------------------------------------------------------------------- operations (state is mutated in place: callers pass a copy)
    /// <summary>Buy one whole simulated listing (the original sells whole listings, INFERRED). gil = the player's gil now.</summary>
    public static E27MarketResult Buy(E27MarketState st, E27MarketCatalog cat, E27MarketConfig cfg, int item, ulong listingId, long gil, long now)
    {
        if (cat.Find(item) is not { } f) return E27MarketResult.No("not-marketable");
        var day = Day(now);
        Resolve(st, cat, cfg, now);
        if (st.Listings.Any(l => l.Id == listingId)) return E27MarketResult.No("own-listing");
        var l = Board(f, now, st, cfg, cat.SellerLabel).FirstOrDefault(x => x.Id == listingId && !x.Own);
        if (l is null) return E27MarketResult.No((listingId >> 32) != (ulong)(uint)day ? "listing-expired" : "listing-gone");
        var total = (long)l.Unit * l.Qty;
        var cost = total + Tax(total, cfg.BuyerTaxPercent);
        if (cost > gil) return E27MarketResult.No("not-enough-gil");
        if (!st.Bought.TryGetValue(day.ToString(), out var set)) st.Bought[day.ToString()] = set = [];
        set.Add(listingId);
        var sale = new E27MarketSale(item, l.Hq, l.Qty, l.Unit, now, "", "player-buy");
        AddLog(st, sale, cfg);
        return new E27MarketResult(true, null, -cost, item, l.Qty, l.Hq, 30000, l, [sale]);
    }

    /// <summary>Register a listing through retainer `retainer` (0-based). retainers = hired retainers (0 today: refused, browse and buy only).
    /// The caller has already taken qty of (item, hq, condition) out of the bag in the same Mutate.</summary>
    public static E27MarketResult List(E27MarketState st, E27MarketCatalog cat, E27MarketConfig cfg, int retainers, int retainer, int item, bool hq,
        int qty, int condition, int unit, long now)
    {
        if (retainers <= 0) return E27MarketResult.No("retainer-missing");
        if (retainer < 0 || retainer >= retainers) return E27MarketResult.No("bad-retainer");
        if (cat.Find(item) is not { } f) return E27MarketResult.No("not-marketable");
        if (hq && !f.CanHq) return E27MarketResult.No("bad-quality");
        if (condition < 30000) return E27MarketResult.No("damaged");   // MEASURED LogMessage 746 耐久度低於100%的物品無法出售。
        if (qty < 1 || qty > f.Stack) return E27MarketResult.No("bad-quantity");
        if (unit < 1 || unit > cfg.MaxUnitPrice) return E27MarketResult.No("bad-price");
        if ((long)unit * qty > InvContainers.MaxGil) return E27MarketResult.No("bad-price");
        Resolve(st, cat, cfg, now);
        if (st.Listings.Count(l => l.Retainer == retainer) >= cfg.ListingsPerRetainer) return E27MarketResult.No("retainer-full");
        var p = new E27PlayerListing { Id = (1UL << 63) | st.NextSerial++, Retainer = retainer, Item = item, Hq = hq, Qty = qty, Unit = unit, Condition = condition, CreatedTick = Tick(now) };
        st.Listings.Add(p);
        return new E27MarketResult(true, null, 0, 0, 0, false, 0, new E27MarketListing(p.Id, item, hq, qty, unit, cat.SellerLabel, true, now), []);
    }

    /// <summary>Take a listing back (the caller puts ItemIn/QtyIn into the bag; refused there = the whole operation is refused).</summary>
    public static E27MarketResult Withdraw(E27MarketState st, E27MarketCatalog cat, E27MarketConfig cfg, ulong listingId, long now)
    {
        Resolve(st, cat, cfg, now);
        var p = st.Listings.FirstOrDefault(l => l.Id == listingId);
        if (p is null) return E27MarketResult.No("listing-gone");
        st.Listings.Remove(p);
        return new E27MarketResult(true, null, 0, p.Item, p.Qty, p.Hq, p.Condition, new E27MarketListing(p.Id, p.Item, p.Hq, p.Qty, p.Unit, cat.SellerLabel, true, now), []);
    }

    /// <summary>Change the price of an own listing (Addon 修改價格). The sale clock of the listing restarts (IC).</summary>
    public static E27MarketResult Reprice(E27MarketState st, E27MarketCatalog cat, E27MarketConfig cfg, ulong listingId, int unit, long now)
    {
        Resolve(st, cat, cfg, now);
        var p = st.Listings.FirstOrDefault(l => l.Id == listingId);
        if (p is null) return E27MarketResult.No("listing-gone");
        if (unit < 1 || unit > cfg.MaxUnitPrice || (long)unit * p.Qty > InvContainers.MaxGil) return E27MarketResult.No("bad-price");
        p.Unit = unit; p.CreatedTick = Tick(now);
        return new E27MarketResult(true, null, 0, 0, 0, false, 0, new E27MarketListing(p.Id, p.Item, p.Hq, p.Qty, p.Unit, cat.SellerLabel, true, now), []);
    }

    /// <summary>Move the retainers' sale proceeds to the player (the original pays sales to the retainer; INFERRED). gil = the player's gil now.</summary>
    public static E27MarketResult Collect(E27MarketState st, E27MarketCatalog cat, E27MarketConfig cfg, long gil, long now)
    {
        Resolve(st, cat, cfg, now);
        if (st.RetainerGil <= 0) return E27MarketResult.No("nothing-to-collect");
        var take = Math.Min(st.RetainerGil, InvContainers.MaxGil - gil);
        if (take <= 0) return E27MarketResult.No("gil-full");
        st.RetainerGil -= take;
        return new E27MarketResult(true, null, take, 0, 0, false, 0, null, []);
    }

    /// <summary>
    /// Simulated buyers (IC-MKT-SALE-1). For every 1400 s tick since LastTick (at most MaxCatchUpTicks), the player's listings of each item are
    /// visited cheapest first. A listing sells whole when unit &lt;= BidCeiling, the day's remaining demand covers its quantity, and the roll
    /// passes. The roll depends only on (item, tick, price band, remaining demand), never on the listing id, so relisting, repricing to the
    /// same band or reopening the board cannot reroll it. Proceeds minus the seller tax go to RetainerGil.
    /// </summary>
    public static List<E27MarketSale> Resolve(E27MarketState st, E27MarketCatalog cat, E27MarketConfig cfg, long now)
    {
        var sold = new List<E27MarketSale>();
        var tNow = Tick(now);
        if (st.LastTick < 0 || st.Listings.Count == 0 || tNow <= st.LastTick) { st.LastTick = Math.Max(st.LastTick, tNow); Prune(st, Day(now)); return sold; }
        var from = Math.Max(st.LastTick + 1, tNow - cfg.MaxCatchUpTicks + 1);
        for (var t = from; t <= tNow; t++)
        {
            var day = Math.DivRem(t * TickSeconds, DaySeconds, out _);
            foreach (var g in st.Listings.Where(l => l.CreatedTick < t).GroupBy(l => l.Item).OrderBy(g => g.Key).ToList())
            {
                if (cat.Find(g.Key) is not { } f) continue;
                var key = g.Key + ":" + day;
                var demand = Demand(f, day, cfg);
                foreach (var l in g.OrderBy(l => l.Unit).ThenBy(l => l.Id).ToList())
                {
                    var bid = Band(f, l.Hq).BidCeiling;
                    if (bid <= 0 || l.Unit > bid) continue;
                    var used = st.DemandUsed.GetValueOrDefault(key);
                    var remaining = demand - used;
                    if (remaining < l.Qty) continue;
                    var ratio = (double)l.Unit / bid;
                    var band = Math.Min(19, (int)(ratio * 20));
                    var chance = ratio <= 0.5 ? 0.9 : 0.9 - (ratio - 0.5) * 1.4;
                    var roll = new Rng(Seed(cfg.WorldSeed, "bid", f.Id, t, band, remaining, l.Hq ? 1 : 0)).NextDouble();
                    if (roll >= chance) continue;
                    var total = (long)l.Unit * l.Qty;
                    st.RetainerGil += total - Tax(total, cfg.SellerTaxPercent);
                    st.DemandUsed[key] = used + l.Qty;
                    st.Listings.Remove(l);
                    var s = new E27MarketSale(l.Item, l.Hq, l.Qty, l.Unit, t * TickSeconds, "", "player-sale");
                    AddLog(st, s, cfg); sold.Add(s);
                }
            }
        }
        st.LastTick = Math.Max(st.LastTick, tNow);
        Prune(st, Day(now));   // after the catch-up loop: the days it replayed keep their demand bookkeeping until done
        return sold;
    }
}
