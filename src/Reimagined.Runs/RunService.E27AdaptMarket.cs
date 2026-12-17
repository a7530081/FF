#if E27_ADAPT_MARKET   // defined by HOOKS.md H1 (csproj DefineConstants); without it this file compiles to nothing
namespace Reimagined.Runs;

/// <summary>
/// E27 adapt-market (改編, work/e27/lanes/adapt-market): receipted operations of the NPC-simulated market board. New file of patch 2; it
/// needs the State.cs HOOK (Career.E27Market). Gil, bag and market state change in ONE store.Mutate: every step works on copies and the
/// career is only written when all steps were accepted, so a refusal changes nothing. Callers pass unix seconds (the host clock), which
/// are part of the receipt payload, so a replayed operation gives the same answer.
/// </summary>
public sealed partial class RunService
{
    private E27MarketCatalog? e27Market;
    private E27MarketConfig e27MarketConfig = new();

    /// <summary>Attach market-items.json (host start-up, OF_E27_MARKET=1). Needs AttachItems first.</summary>
    public void AttachE27Market(E27MarketCatalog catalogue, E27MarketConfig? config = null) { e27Market = catalogue; e27MarketConfig = config ?? new(); }
    public E27MarketCatalog? E27MarketCatalogue => e27Market;
    public E27MarketConfig E27MarketSettings => e27MarketConfig;

    /// <summary>Hired retainers. 0 until a retainer roster exists (browse and buy only). The host sets 1 for OF_E27_MARKET_VIRTUAL_RETAINER=1 (改編).</summary>
    public int E27MarketRetainers { get; set; }

    private static E27MarketState MarketOf(Career c) => c.E27Market ??= new E27MarketState();

    private E27MarketOutcome MarketNo(string op, string reason, Career career, E27MarketState st) =>
        new(op, false, reason, [], career.Gil, st.RetainerGil, OwnListings(st), [], [], []);

    private static List<E27MarketListing> OwnListings(E27MarketState st) =>
        st.Listings.Select(l => new E27MarketListing(l.Id, l.Item, l.Hq, l.Qty, l.Unit, "", true, l.CreatedTick * E27Market.TickSeconds)).ToList();

    /// <summary>The board of one item (simulated listings not yet bought + own listings) and its history. Resolves pending sales first.</summary>
    public E27MarketOutcome E27MarketBoard(Operation operation, int item, long now) => store.Mutate(operation,
        new { kind = "e27-market-board", operation.CharacterId, item, now }, state =>
        {
            var career = Own(state, operation);
            var cat = e27Market ?? throw Error("market-unavailable");
            var st = MarketOf(career).Copy();
            var sold = E27Market.Resolve(st, cat, e27MarketConfig, now);
            career.E27Market = st;
            if (cat.Find(item) is not { } f) return MarketNo("board", "not-marketable", career, st) with { Sold = sold };
            return new E27MarketOutcome("board", true, null, [], career.Gil, st.RetainerGil, OwnListings(st),
                E27Market.Board(f, now, st, e27MarketConfig, cat.SellerLabel), E27Market.History(f, now, st, e27MarketConfig), sold);
        });

    public E27MarketOutcome E27MarketBuy(Operation operation, int item, ulong listingId, long now) => store.Mutate(operation,
        new { kind = "e27-market-buy", operation.CharacterId, item, listingId, now }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            var cat = e27Market ?? throw Error("market-unavailable");
            var rules = ItemRules();
            var inv = InventoryOf(career, rules, []).Clone();
            var st = MarketOf(career).Copy();
            if (rules.Items.Find(item) is null) return MarketNo("buy", "unknown-item", career, st);
            var r = E27Market.Buy(st, cat, e27MarketConfig, item, listingId, inv.Gil, now);
            if (!r.Accepted) return MarketNo("buy", r.Reason ?? "refused", career, st);
            var a = rules.Add(inv, r.ItemIn, r.QtyIn, r.HqIn);
            if (!a.Accepted) return MarketNo("buy", a.Reason?.Contains("unique") == true ? "unique" : "bag-full", career, st);
            var g = rules.ChangeGil(inv, r.GilDelta);
            if (!g.Accepted) return MarketNo("buy", "not-enough-gil", career, st);
            career.ClientInventory = inv; career.Gil = inv.Gil; career.E27Market = st;
            return new E27MarketOutcome("buy", true, null, Merge(a.Changed, g.Changed), career.Gil, st.RetainerGil, OwnListings(st), [r.Listing!], [], r.Sales);
        });

    /// <summary>List qty of the stack in (container, slot) at unit gil through retainer `retainer`.</summary>
    public E27MarketOutcome E27MarketList(Operation operation, int container, int slot, int qty, int unit, int retainer, long now) => store.Mutate(operation,
        new { kind = "e27-market-list", operation.CharacterId, container, slot, qty, unit, retainer, now }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            var cat = e27Market ?? throw Error("market-unavailable");
            var rules = ItemRules();
            var inv = InventoryOf(career, rules, []).Clone();
            var st = MarketOf(career).Copy();
            if (E27MarketRetainers <= 0) return MarketNo("list", "retainer-missing", career, st);
            if (!InvContainers.IsBag(container) || slot < 0 || slot >= InvContainers.Capacity(container)) return MarketNo("list", "bad-container", career, st);
            if (inv.Get(container, slot) is not { } stack) return MarketNo("list", "empty-slot", career, st);
            // Listing rows cannot carry a custom look. Refuse rather than lose it on cancellation.
            if (stack.Look is not null || rules.Items.Find(stack.ItemId) is { Untradable: true }) return MarketNo("list", "not-marketable", career, st);
            if (qty < 1 || qty > stack.Quantity) return MarketNo("list", "bad-quantity", career, st);
            // condition only matters for gear (materials carry the ItemStack default); damaged gear is refused (LogMessage 746)
            var condition = rules.Items.Find(stack.ItemId) is { IsEquipment: true } ? stack.Condition : 30000;
            var r = E27Market.List(st, cat, e27MarketConfig, E27MarketRetainers, retainer, stack.ItemId, stack.Hq, qty, condition, unit, now);
            if (!r.Accepted) return MarketNo("list", r.Reason ?? "refused", career, st);
            var left = stack.Copy(); left.Quantity -= qty;
            inv.Set(container, slot, left.Quantity > 0 ? left : null);
            var after = inv.Get(container, slot);
            career.ClientInventory = inv; career.E27Market = st;
            return new E27MarketOutcome("list", true, null, [new SlotChange(container, slot, after?.ItemId ?? 0, after?.Quantity ?? 0, after?.Hq ?? false, after?.Condition ?? 0, true)],
                career.Gil, st.RetainerGil, OwnListings(st), [r.Listing!], [], []);
        });

    public E27MarketOutcome E27MarketWithdraw(Operation operation, ulong listingId, long now) => store.Mutate(operation,
        new { kind = "e27-market-withdraw", operation.CharacterId, listingId, now }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            var cat = e27Market ?? throw Error("market-unavailable");
            var rules = ItemRules();
            var inv = InventoryOf(career, rules, []).Clone();
            var st = MarketOf(career).Copy();
            var r = E27Market.Withdraw(st, cat, e27MarketConfig, listingId, now);
            if (!r.Accepted) return MarketNo("withdraw", r.Reason ?? "refused", career, st);
            var a = rules.Add(inv, r.ItemIn, r.QtyIn, r.HqIn);   // IC: the stack comes back with full condition (InventoryRules.Add has no condition)
            if (!a.Accepted) return MarketNo("withdraw", "bag-full", career, st);
            career.ClientInventory = inv; career.E27Market = st;
            return new E27MarketOutcome("withdraw", true, null, a.Changed, career.Gil, st.RetainerGil, OwnListings(st), [r.Listing!], [], []);
        });

    public E27MarketOutcome E27MarketReprice(Operation operation, ulong listingId, int unit, long now) => store.Mutate(operation,
        new { kind = "e27-market-reprice", operation.CharacterId, listingId, unit, now }, state =>
        {
            var career = Own(state, operation);
            var cat = e27Market ?? throw Error("market-unavailable");
            var st = MarketOf(career).Copy();
            var r = E27Market.Reprice(st, cat, e27MarketConfig, listingId, unit, now);
            if (!r.Accepted) return MarketNo("reprice", r.Reason ?? "refused", career, st);
            career.E27Market = st;
            return new E27MarketOutcome("reprice", true, null, [], career.Gil, st.RetainerGil, OwnListings(st), [r.Listing!], [], []);
        });

    /// <summary>Own listings, retainer gil and the sales resolved up to now (chat `market status`).</summary>
    public E27MarketOutcome E27MarketStatus(Operation operation, long now) => store.Mutate(operation,
        new { kind = "e27-market-status", operation.CharacterId, now }, state =>
        {
            var career = Own(state, operation);
            var cat = e27Market ?? throw Error("market-unavailable");
            var st = MarketOf(career).Copy();
            var sold = E27Market.Resolve(st, cat, e27MarketConfig, now);
            career.E27Market = st;
            return new E27MarketOutcome("status", true, null, [], career.Gil, st.RetainerGil, OwnListings(st), [], [], sold);
        });

    /// <summary>Sales are paid to the retainer (RetainerGil); collect moves them to the player (the bell's gil withdrawal, INFERRED).</summary>
    public E27MarketOutcome E27MarketCollect(Operation operation, long now) => store.Mutate(operation,
        new { kind = "e27-market-collect", operation.CharacterId, now }, state =>
        {
            var career = Own(state, operation);
            var cat = e27Market ?? throw Error("market-unavailable");
            var rules = ItemRules();
            var inv = InventoryOf(career, rules, []).Clone();
            var st = MarketOf(career).Copy();
            var sold = E27Market.Resolve(st, cat, e27MarketConfig, now);
            var r = E27Market.Collect(st, cat, e27MarketConfig, inv.Gil, now);
            if (!r.Accepted) { career.E27Market = st; return MarketNo("collect", r.Reason ?? "refused", career, st) with { Sold = sold }; }
            var g = rules.ChangeGil(inv, r.GilDelta);
            if (!g.Accepted) return MarketNo("collect", "gil-full", career, MarketOf(career));
            career.ClientInventory = inv; career.Gil = inv.Gil; career.E27Market = st;
            return new E27MarketOutcome("collect", true, null, g.Changed, career.Gil, st.RetainerGil, OwnListings(st), [], [], sold);
        });

    private static List<SlotChange> Merge(params List<SlotChange>[] lists) =>
        lists.SelectMany(l => l).GroupBy(c => (c.Container, c.Slot)).Select(x => x.Last()).ToList();
}

/// <summary>Answer of every market operation. Board/History are filled by "board"; Sold = the player's sales resolved by this call.</summary>
public sealed record E27MarketOutcome(string Op, bool Accepted, string? Reason, List<SlotChange> Changed, long Gil, long RetainerGil,
    List<E27MarketListing> OwnListings, List<E27MarketListing> Board, List<E27MarketSale> History, List<E27MarketSale> Sold);
#endif
