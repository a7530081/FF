#if E27_ADAPT_MARKET   // defined by HOOKS.md H1 (csproj DefineConstants); without it this file compiles to nothing
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E27 adapt-market (改編, work/e27/lanes/adapt-market). Rules-side adapter between the Python front (e27_adapt_market_flow.py) and
/// RunService.E27AdaptMarket.cs. JSON-line contract (HOOKS.md):
///
///   front -> rules {"type":"market-op","ctx":n,"op":"board","item":id}                         -> market-result (board + history)
///   front -> rules {"type":"market-op","ctx":n,"op":"buy","item":id,"listing":"<u64>"}
///   front -> rules {"type":"market-op","ctx":n,"op":"list","c":container,"s":slot,"qty":q,"unit":gil,"retainer":0}
///   front -> rules {"type":"market-op","ctx":n,"op":"withdraw"|"reprice","listing":"<u64>"[,"unit":gil]}
///   front -> rules {"type":"market-op","ctx":n,"op":"collect"} / {"op":"status"} (status = board of item 0: own listings and retainer gil)
///   rules -> front {"type":"market-result","ctx","op","accepted","reason","log","logParams","changed":[slot objects],"gil","retainerGil",
///                   "own":[...],"board":[...],"history":[...],"sold":[...],"lines":[text for the front log]}
///
/// log = the TC LogMessage row for the outcome (MEASURED texts, row list in DESIGN.md); logParams order is INFERRED. Listing ids travel
/// as strings (u64). Switches (read here, default off): OF_E27_MARKET (attach), OF_E27_MARKET_VIRTUAL_RETAINER (改編: one virtual
/// retainer so selling can be tried before the retainer system exists). ENGINEERING CHECK ONLY: never run against the client.
/// </summary>
public sealed class E27AdaptMarketHost(RunService runs, Func<string, Operation> op, Action<string> say, Func<long>? clock = null)
{
    private readonly Func<long> now = clock ?? (() => DateTimeOffset.UtcNow.ToUnixTimeSeconds());

    /// <summary>Program.cs HOOK: attach when OF_E27_MARKET=1 and the data file exists; null otherwise.</summary>
    public static E27AdaptMarketHost? Attach(RunService runs, string project, Func<string, Operation> op, Action<string> say)
    {
        if (Environment.GetEnvironmentVariable("OF_E27_MARKET") != "1") return null;
        var path = Path.Combine(project, "data/original-client/e27-adapt-market/market-items.json");
        if (!File.Exists(path)) { say("market: market-items.json missing"); return null; }
        runs.AttachE27Market(E27MarketCatalog.Load(path));
        if (Environment.GetEnvironmentVariable("OF_E27_MARKET_VIRTUAL_RETAINER") == "1") runs.E27MarketRetainers = 1;
        Console.WriteLine($"MARKET attached (OF_E27_MARKET=1): {runs.E27MarketCatalogue!.Count} marketable rows, retainers {runs.E27MarketRetainers}; code only, never run live");
        return new E27AdaptMarketHost(runs, op, say);
    }

    public static object Disabled(JsonObject m) => new
    {
        type = "market-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? "", accepted = false, reason = "market-disabled", log = 0
    };

    /// <summary>LogMessage rows (TC sheet, MEASURED text) for outcomes. 0 = no row (the front log only).</summary>
    public static int LogRow(string op, string? reason, bool accepted, int qty) => (op, reason) switch
    {
        ("buy", null) when accepted => qty > 1 ? 734 : 735,        // 從市場購買了「」×… / 從市場購買了「」。
        ("buy", "not-enough-gil") => 392,                           // 無法在市場中購買物品，Gil不足。
        ("buy", "bag-full") => 388,                                 // …背包已滿。
        ("buy", "unique") => 389,                                   // …背包中已有同樣的珍稀道具。
        ("buy", "own-listing") => 468,                              // 無法購買自己的僱員所出售的道具。
        ("buy", "listing-gone" or "listing-expired") => 387,        // 無法在市場中購買物品，請稍後再試。
        ("buy", _) => 386,                                          // 無法在市場中購買物品。
        ("list", null) when accepted => 398,                        // 開始在市場出售物品。
        ("list", "retainer-missing") => 491,                        // 要在市場出售物品請先對僱員進行登記。
        ("list", "retainer-full") => 4526,                          // 出售管理僱員出售的道具數量已達上限…
        ("list", "not-marketable") => 742,                          // 無法在市場出售該道具。
        ("list", "damaged") => 746,                                 // 耐久度低於100%的物品無法出售。
        ("list", _) => 490,                                         // 無法在市場出售物品。
        ("withdraw", null) when accepted => 399,                    // 停止在市場出售物品。
        ("withdraw", _) => 495,                                     // 無法停止在市場出售物品。
        ("reprice", _) when !accepted => 490,                       // no own row for a bad price (4582 is "not marketable")
        ("board", "not-marketable") => 4249,                        // 無法在市場買賣該道具。
        _ => 0,
    };

    private string Name(int item) => runs.FindItem(item)?.Name ?? ("#" + item);

    private static object Slot(SlotChange c) => new { c = c.Container, s = c.Slot, item = c.ItemId, qty = c.Quantity, hq = c.Hq, cond = c.Condition, primary = c.Primary };
    private static object L(E27MarketListing l) => new { id = l.Id.ToString(), item = l.Item, hq = l.Hq, qty = l.Qty, unit = l.Unit, seller = l.Seller, own = l.Own };
    private static object H(E27MarketSale s) => new { item = s.Item, hq = s.Hq, qty = s.Qty, unit = s.Unit, time = s.Time, buyer = s.Buyer, kind = s.Kind };

    public object Handle(JsonObject m)
    {
        var ctx = (long?)m["ctx"] ?? 0;
        var name = (string?)m["op"] ?? "";
        var t = now();
        static ulong Id(JsonNode? n) => ulong.TryParse(n?.ToString(), out var v) ? v : 0;
        try
        {
            // The listing source includes items with no inventory representation. Do not offer
            // a quote or transaction history for an item the host cannot deliver.
            if (name == "board" && (m["item"] is not JsonValue item ||
                !item.TryGetValue<int>(out var itemId) || runs.FindItem(itemId) is null))
                return new
                {
                    type = "market-result", ctx, op = name, accepted = false, reason = "not-marketable",
                    log = LogRow(name, "not-marketable", false, 0), logParams = Array.Empty<int>(),
                    changed = Array.Empty<object>(), board = Array.Empty<object>(), history = Array.Empty<object>(),
                    lines = Array.Empty<string>()
                };
            var o = name switch
            {
                "board" => runs.E27MarketBoard(op("market-board"), (int?)m["item"] ?? 0, t),
                "status" => runs.E27MarketStatus(op("market-status"), t),
                "buy" => runs.E27MarketBuy(op("market-buy"), (int?)m["item"] ?? 0, Id(m["listing"]), t),
                "list" => runs.E27MarketList(op("market-list"), (int?)m["c"] ?? -1, (int?)m["s"] ?? -1, (int?)m["qty"] ?? 0, (int?)m["unit"] ?? 0, (int?)m["retainer"] ?? 0, t),
                "withdraw" => runs.E27MarketWithdraw(op("market-withdraw"), Id(m["listing"]), t),
                "reprice" => runs.E27MarketReprice(op("market-reprice"), Id(m["listing"]), (int?)m["unit"] ?? 0, t),
                "collect" => runs.E27MarketCollect(op("market-collect"), t),
                _ => null,
            };
            if (o is null) return new { type = "market-result", ctx, op = name, accepted = false, reason = "unknown-op", log = 0 };
            var first = o.Board.FirstOrDefault();
            var qty = name == "buy" && o.Accepted && first is not null ? first.Qty : 0;
            var log = LogRow(name, o.Reason, o.Accepted, qty);
            int[] logParams = name == "buy" && o.Accepted && first is not null ? (qty > 1 ? [first.Item, qty] : [first.Item]) : [];
            var lines = new List<string>();
            foreach (var s in o.Sold) lines.Add($"market: sold {Name(s.Item)}{(s.Hq ? " HQ" : "")} x{s.Qty} at {s.Unit} gil (paid to the retainer, seller tax {runs.E27MarketSettings.SellerTaxPercent}%)");
            if (name == "status") lines.Add($"market: {o.OwnListings.Count} own listings, retainer gil {o.RetainerGil}, retainers {runs.E27MarketRetainers}");
            if (name == "board" && o.Accepted)
                foreach (var l in o.Board.Take(10)) lines.Add($"market: {l.Id} {Name(l.Item)}{(l.Hq ? " HQ" : "")} x{l.Qty} {l.Unit} gil {(l.Own ? "(own)" : l.Seller)}");
            if (!o.Accepted) lines.Add($"market {name} refused: {o.Reason}");
            return new
            {
                type = "market-result", ctx, op = name, accepted = o.Accepted, reason = o.Reason, log, logParams,
                changed = o.Changed.Select(Slot).ToArray(), gil = o.Gil, retainerGil = o.RetainerGil,
                own = o.OwnListings.Select(L).ToArray(), board = o.Board.Select(L).ToArray(), history = o.History.Select(H).ToArray(),
                sold = o.Sold.Select(H).ToArray(), lines,
            };
        }
        catch (RuleException e)
        {
            say("market: " + name + " failed: " + e.Code);
            return new { type = "market-result", ctx, op = name, accepted = false, reason = e.Code, log = 0 };
        }
    }
}
#endif
