namespace Reimagined.Runs;

/// <summary>
/// 水晶商城 (adapted store, 改編) operations of the original-client route (work/lane-store-impl). New file. Persistence: Career.ClientStore
/// (HOOK: one property in State.cs), the bag (Career.ClientInventory) for 戰利水晶 and bought items, ClientTravelState.Mounts for mount rows.
/// Every operation is a receipted store.Mutate like the inventory operations; refusals are results, never exceptions.
/// </summary>
public sealed partial class RunService
{
    private StoreCatalog? storeCatalog;

    /// <summary>Attach the store data (host start-up). Needs AttachItems first (the bag rules).</summary>
    public void AttachStore(StoreCatalog catalogue) => storeCatalog = catalogue;
    public StoreCatalog? StoreCatalogue => storeCatalog;

    private StoreRules StoreRulesOf() => new(storeCatalog ?? throw Error("store-unavailable"), ItemRules());
    private static ClientStoreState StoreOf(Career c) => c.ClientStore ??= new ClientStoreState();

    private List<int> MountOrders(ClientTravelState travel)
    {
        var res = new List<int>();
        foreach (var row in travel.Mounts)
        {
            if (travelCatalog is not null && travelCatalog.Mounts.TryGetValue(row, out var m) && m.Order >= 0) { res.Add(m.Order); continue; }
            var u = storeCatalog?.UnlockItems.Values.FirstOrDefault(x => x.Kind == "mount" && x.Row == row);
            if (u is { MountOrder: >= 0 }) res.Add(u.MountOrder);
        }
        return res;
    }

    private StoreSnapshot Snap(Career career, ClientInventory inv)
    {
        var st = career.ClientStore ?? new ClientStoreState(); var travel = career.ClientTravel ?? new ClientTravelState();
        return new StoreSnapshot(st.Minions.ToList(), st.Orchestrion.ToList(), st.GlassesStyles.ToList(), st.UnlockLinks.ToList(), travel.Mounts.ToList(),
            MountOrders(travel), StoreRules.Balance(inv), st.Mailbox.ToList(), st.CrystalsEarned, st.CrystalsSpent, st.CustomizeOverride?.ToArray(),
            StoreInDelivery(career).Order().ToArray(),
            storeCatalog?.Items.Values.Where(p => !storeCatalog.CanEquip(p, career.Appearance.RaceId, career.Appearance.Gender))
                .Select(p => p.ItemId).Order().ToArray());
    }

    // A mailed purchase is reserved until claimed, including when the reward inbox or the bag is full.
    private static HashSet<int> StoreInDelivery(Career career)
    {
        var mailbox = career.ClientMail;
        return mailbox?.Pending.Concat(mailbox.Letters)
            .Where(l => l.Source == "store").SelectMany(l => l.Items)
            .Where(a => !a.Taken).Select(a => a.ItemId).ToHashSet() ?? [];
    }

    /// <summary>Refresh the front's mailbox after a purchase or claim without another receipt or save revision.</summary>
    public StoreSnapshot StoreView(Operation operation) => store.Read(state =>
    {
        var career = Own(state, operation);
        return Snap(career, career.ClientInventory ?? new ClientInventory());
    });

    /// <summary>Read-only quotation. If inventory migration is needed before the first login, do it only on the detached read copy.</summary>
    public StoreQuote StoreQuote(Operation operation, int entryId, int piece)
    {
        var rules = StoreRulesOf();
        StoreQuote Price(Career c, ClientInventory inv) => rules.Quote(inv, c.ClientStore ?? new ClientStoreState(),
            c.ClientTravel ?? new ClientTravelState(), entryId, piece, c.Appearance.RaceId, c.Appearance.Gender, StoreInDelivery(c));
        // Normal deferred reads clone only the small quotation, never the full progression history.
        var quote = store.Read(state =>
        {
            var c = Own(state, operation);
            return c.ClientInventory is { } inv ? Price(c, inv) : null;
        });
        if (quote is not null) return quote;
        var migration = store.Read(state => Own(state, operation));
        return Price(migration, InventoryOf(migration, rules.Inventory, []));
    }

    /// <summary>Login data: the unlock lists for PlayerSetup (minions 0x60b, orchestrion 0x9dd, glasses 0x2fd, unlock links 0x363, mounts 0x2cc) and the balance.</summary>
    public StoreSnapshot StoreSync(Operation operation) => store.Mutate(operation, new { kind = "store-sync", operation.CharacterId }, state =>
    {
        var career = Own(state, operation);
        var inv = InventoryOf(career, ItemRules(), []);
        return Snap(career, inv);
    });

    /// <summary>Buy one catalogue entry (item id, FittingShopItemSet id, or one piece of a set) with 戰利水晶. mail: deliver into the store mailbox.</summary>
    public StorePurchase StoreBuy(Operation operation, int entryId, int piece, bool mail, int? expectedTotal = null, int[]? expectedItems = null)
    {
        // Preserve the original payload hash for chat, fitting and older receipts with no confirmation.
        object payload = expectedTotal is null && expectedItems is null
            ? new { kind = "store-buy", operation.CharacterId, entryId, piece, mail }
            : new { kind = "store-buy", operation.CharacterId, entryId, piece, mail, expectedTotal, expectedItems };
        return store.Mutate(operation, payload, state =>
        {
            var career = Own(state, operation);
            var rules = StoreRulesOf();
            var inv = InventoryOf(career, rules.Inventory, []);
            return rules.Buy(inv, StoreOf(career), TravelOf(career), entryId, piece, mail, career.Appearance.RaceId, career.Appearance.Gender,
                StoreInDelivery(career), expectedTotal, expectedItems);
        });
    }

    /// <summary>Claim the store mailbox into the bag (the Moogle mail claim; also the chat fallback `store mail`).</summary>
    public StorePurchase StoreClaimMail(Operation operation) => store.Mutate(operation, new { kind = "store-claim", operation.CharacterId }, state =>
    {
        var career = Own(state, operation);
        var rules = StoreRulesOf();
        var inv = InventoryOf(career, rules.Inventory, []);
        var (got, changed) = rules.Claim(inv, StoreOf(career));
        return new StorePurchase(got.Count > 0, got.Count > 0 ? null : "mailbox-empty-or-bag-full", 0, got.Select(i => new StoreLine(i, 1, 0)).ToList(), 0,
            StoreRules.Balance(inv), true, changed);
    });

    /// <summary>Use an unlock item (mount / minion / emote / hairstyle / orchestrion / facewear). container -1 = the client named no slot.</summary>
    public StoreUse StoreUseItem(Operation operation, int container, int slot, int itemId) => store.Mutate(operation,
        new { kind = "store-use", operation.CharacterId, container, slot, itemId }, state =>
        {
            var career = Own(state, operation);
            var rules = StoreRulesOf();
            var inv = InventoryOf(career, rules.Inventory, []);
            return rules.Use(inv, StoreOf(career), TravelOf(career), container, slot, itemId);
        });

    /// <summary>Field kill: roll store-currency-v1 for (level, rank). The seed is the persisted roll counter (store/character/kill/n), not the
    /// kill key: placement ids and generations restart with every session, a counter does not. killKey binds the receipt only; the host
    /// de-duplicates kills within a session.</summary>
    public StoreAward StoreAwardKill(Operation operation, int level, int rank, string killKey) => store.Mutate(operation,
        new { kind = "store-award-kill", operation.CharacterId, level, rank, killKey }, state =>
        {
            var career = Own(state, operation);
            var rules = StoreRulesOf();
            var inv = InventoryOf(career, rules.Inventory, []);
            var st = StoreOf(career);
            var roll = st.KillRolls++;
            var n = StoreCurrency.RollKill(level, rank, LootTable.StableSeed("store/" + operation.CharacterId + "/kill/" + roll));
            return rules.Award(inv, st, n, "kill/" + roll, StoreCurrency.Rule);
        });

    /// <summary>Duty clear: store-currency-v1 by duty class and level; the first clear of a ContentFinderCondition row (persisted) pays x2.</summary>
    public StoreAward StoreAwardDuty(Operation operation, string dutyClass, int level, int cfc, string clearKey) => store.Mutate(operation,
        new { kind = "store-award-duty", operation.CharacterId, dutyClass, level, cfc, clearKey }, state =>
        {
            var career = Own(state, operation);
            var rules = StoreRulesOf();
            var inv = InventoryOf(career, rules.Inventory, []);
            var st = StoreOf(career);
            var first = st.ClearedDuties.Add(cfc);
            var n = st.DutyClears++;
            return rules.Award(inv, st, StoreCurrency.DutyClear(dutyClass, level, first), "duty/" + n, StoreCurrency.Rule);
        });

    /// <summary>Aesthetician result (REF-only flow, default off): keep the 26 customize bytes the client returned in yield 27.</summary>
    public StoreSnapshot StoreSetCustomize(Operation operation, int[] customize) => store.Mutate(operation,
        new { kind = "store-customize", operation.CharacterId, customize }, state =>
        {
            if (customize.Length != 26 || customize.Any(b => b is < 0 or > 255)) throw Error("bad-customize");
            var career = Own(state, operation);
            StoreOf(career).CustomizeOverride = customize.ToArray();
            return Snap(career, InventoryOf(career, ItemRules(), []));
        });
}
