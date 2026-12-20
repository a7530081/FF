using System.Text.Json;

namespace Reimagined.Runs;

// 水晶商城 (adapted store, 改編) of the original-client route: catalogue, unlock items, 戰利水晶 currency rules and the purchase / item-use
// transactions. New file (work/lane-store-impl). Data: data/original-client/store/catalogue.json and unlock-items.json
// (work/lane-store-impl/tools/build_catalogue.py from the TC sheets and work/lane-store-verify). Labels: SHEET = TC sheet value; MS = exe static
// (work/lane-store-impl/re); REF = Kawari source; INF = inferred; implementation_choice (IC) = no source. Nothing here ran in the client.

/// <summary>What using an item unlocks. Kind: mount | minion | unlock-link | orchestrion | facewear. Args are the ActorControlSelf arguments.</summary>
/// LogParams: the Emote rows for the 「」 holes of LogMessage (UnlockLink items; SHEET Emote col 23 = UnlockLink).
public sealed record StoreUnlockDef(string Kind, string Sheet, int Row, IReadOnlyList<int> Args, int Acs, int LogMessage = 0, int EmoteRow = 0, int MountOrder = -1,
    IReadOnlyList<int>? LogParams = null);

/// <summary>One product. Category: outfit-piece | mount | minion | emote | hairstyle | facewear | orchestrion. Verdict: sell | sell-gift.
/// OnSale false = listed but held (its after-unlock use has no path on this route yet; owner: every sold item must function); Held = why.
/// Restrict = Item EquipRestriction (EquipRaceCategory row) for outfits.</summary>
public sealed record StoreItemDef(int ItemId, string Name, string Category, int Price, string Verdict, StoreUnlockDef? Unlock, bool OnSale = true,
    string? Held = null, int Restrict = 1);

/// <summary>A FittingShopItemSet row (id >= 1,000,000) and its pieces (only the sold ones are bought).</summary>
public sealed record StoreSetDef(int SetId, string Name, IReadOnlyList<int> Pieces);

public sealed class StoreCatalog
{
    public const int Currency = 36656;          // 戰利水晶 (SHEET Item 36656: ui 100 currency, stack 20000)
    public const int SetIdBase = 1_000_000;     // FittingShopCategoryItem entries >= 1,000,000 are FittingShopItemSet rows (MS 0xdd58dc, lane-store-re Q2)
    private readonly Dictionary<int, StoreItemDef> items;
    private readonly Dictionary<int, StoreSetDef> sets;
    private readonly Dictionary<int, StoreUnlockDef> unlockItems;
    private readonly Dictionary<string, int> byName;
    private readonly Dictionary<int, bool[]> equipRace;
    public IReadOnlyDictionary<int, StoreItemDef> Items => items;
    public IReadOnlyDictionary<int, StoreSetDef> Sets => sets;
    /// <summary>Every TC item whose ItemAction is one of the five unlock types, sold or not (a dropped mount horn must work too).</summary>
    public IReadOnlyDictionary<int, StoreUnlockDef> UnlockItems => unlockItems;

    public StoreCatalog(IEnumerable<StoreItemDef> products, IEnumerable<StoreSetDef> setRows, IDictionary<int, StoreUnlockDef> unlocks,
        IDictionary<int, bool[]>? equipRaceCategory = null)
    {
        equipRace = new Dictionary<int, bool[]>(equipRaceCategory ?? new Dictionary<int, bool[]>());
        items = products.ToDictionary(p => p.ItemId);
        sets = setRows.ToDictionary(s => s.SetId);
        unlockItems = new Dictionary<int, StoreUnlockDef>(unlocks);
        foreach (var p in items.Values) if (p.Unlock is not null) unlockItems[p.ItemId] = p.Unlock;
        byName = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var p in items.Values) byName.TryAdd(p.Name, p.ItemId);
    }

    public StoreItemDef? Find(int itemId) => items.GetValueOrDefault(itemId);
    public StoreItemDef? FindByName(string name) => byName.TryGetValue(name.Trim(), out var id) ? items[id] : null;
    public StoreUnlockDef? UnlockOf(int itemId) => unlockItems.GetValueOrDefault(itemId);

    /// <summary>EquipRaceCategory (SHEET: [race 1..8, male, female]); gender 0 male / 1 female. An unknown row or race is allowed (the client decides).</summary>
    public bool CanEquip(StoreItemDef p, int raceId, int gender)
    {
        if (p.Restrict <= 1 || !equipRace.TryGetValue(p.Restrict, out var r) || r.Length < 10) return true;
        var raceOk = raceId is < 1 or > 8 || r[raceId - 1];
        return raceOk && r[gender == 1 ? 9 : 8];
    }

    /// <summary>Products an entry id stands for: an item id, a FittingShopItemSet id (every sold piece), or one piece of a set (piece != 0).</summary>
    public List<StoreItemDef> Resolve(int entryId, int piece = 0)
    {
        if (piece != 0)
        {   // one piece of a set (try-on window sub-entry): it must be a piece of that set
            if (entryId < SetIdBase || !Sets.TryGetValue(entryId, out var owner) || !owner.Pieces.Contains(piece)) return [];
            return Find(piece) is { } p ? [p] : [];
        }
        if (entryId >= SetIdBase)
            return Sets.TryGetValue(entryId, out var set) ? set.Pieces.Select(Find).Where(x => x is not null).Select(x => x!).ToList() : [];
        return Find(entryId) is { } one ? [one] : [];
    }


    static int I(JsonElement e, string n) => e.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
    static string S(JsonElement e, string n) => e.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";

    public static StoreUnlockDef? ParseUnlock(JsonElement u)
    {
        if (u.ValueKind != JsonValueKind.Object) return null;
        var args = u.TryGetProperty("args", out var a) && a.ValueKind == JsonValueKind.Array
            ? a.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.Number ? x.GetInt32() : 0).ToArray() : [];
        var lp = u.TryGetProperty("logParams", out var l) && l.ValueKind == JsonValueKind.Array
            ? l.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.Number ? x.GetInt32() : 0).ToArray() : null;
        return new StoreUnlockDef(S(u, "kind"), S(u, "sheet"), I(u, "row"), args, I(u, "acs"), I(u, "logMessage"), I(u, "emoteRow"),
            u.TryGetProperty("order", out var o) && o.ValueKind == JsonValueKind.Number ? o.GetInt32() : -1, lp);
    }

    /// <summary>catalogue.json (+ unlock-items.json in the same directory when present).</summary>
    public static StoreCatalog Load(string catalogueJsonPath)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(catalogueJsonPath));
        var r = doc.RootElement;
        var products = r.GetProperty("items").EnumerateArray().Select(e => new StoreItemDef(I(e, "item"), S(e, "name"), S(e, "category"), I(e, "price"), S(e, "verdict"),
            e.TryGetProperty("unlock", out var u) ? ParseUnlock(u) : null,
            !(e.TryGetProperty("onSale", out var os) && os.ValueKind == JsonValueKind.False), S(e, "held") is { Length: > 0 } h ? h : null,
            e.TryGetProperty("equip", out var eq) && eq.ValueKind == JsonValueKind.Object && I(eq, "restrict") > 0 ? I(eq, "restrict") : 1)).ToList();
        var race = new Dictionary<int, bool[]>();
        if (r.TryGetProperty("equipRaceCategory", out var erc) && erc.ValueKind == JsonValueKind.Object)
            foreach (var p in erc.EnumerateObject())
                race[int.Parse(p.Name)] = p.Value.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.True).ToArray();
        var setRows = r.GetProperty("sets").EnumerateArray().Select(s => new StoreSetDef(I(s, "set"), S(s, "name"),
            s.GetProperty("pieces").EnumerateArray().Select(p => I(p, "item")).ToArray())).ToList();
        var unlocks = new Dictionary<int, StoreUnlockDef>();
        var up = Path.Combine(Path.GetDirectoryName(catalogueJsonPath) ?? ".", "unlock-items.json");
        if (File.Exists(up))
        {
            using var u = JsonDocument.Parse(File.ReadAllBytes(up));
            foreach (var p in u.RootElement.GetProperty("items").EnumerateObject())
                if (ParseUnlock(p.Value) is { } d) unlocks[int.Parse(p.Name)] = d;
        }
        return new StoreCatalog(products, setRows, unlocks, race);
    }
}

/// <summary>Per character store state (Career.ClientStore, HOOK in State.cs). Mount rows stay in ClientTravelState.Mounts (one list for the client bits).</summary>
public sealed class ClientStoreState
{
    /// <summary>Companion rows (PlayerSetup 0x60b bit = row, ACS 271).</summary>
    public SortedSet<int> Minions { get; set; } = [];
    /// <summary>Orchestrion rows (PlayerSetup 0x9dd bit = row, ACS 919).</summary>
    public SortedSet<int> Orchestrion { get; set; } = [];
    /// <summary>GlassesStyle rows (PlayerSetup 0x2fd bit = style, ACS 945).</summary>
    public SortedSet<int> GlassesStyles { get; set; } = [];
    /// <summary>UnlockLink ids from items (emotes, hairstyles; PlayerSetup 0x363 bit = link, ACS 41).</summary>
    public SortedSet<int> UnlockLinks { get; set; } = [];
    /// <summary>Items bought but not yet claimed (mail delivery mode). Each entry is one unit.</summary>
    public List<int> Mailbox { get; set; } = [];
    /// <summary>Awarded kill / clear keys (bounded, newest kept) so one kill never pays twice even if the host repeats it.</summary>
    public List<string> AwardKeys { get; set; } = [];
    /// <summary>Kill rolls made so far: the roll seed (store/character/kill/n), so a new session never repeats or blocks an earlier roll.</summary>
    public long KillRolls { get; set; }
    /// <summary>Duty clear awards made so far (award key duty/n).</summary>
    public long DutyClears { get; set; }
    /// <summary>ContentFinderCondition rows previously credited by the optional store, also used for legacy first-clear history.</summary>
    public SortedSet<int> ClearedDuties { get; set; } = [];
    public long CrystalsEarned { get; set; }
    public long CrystalsSpent { get; set; }
    /// <summary>Aesthetician result (26 customize bytes) when the beauty-salon flow is on (REF-only, default off); null = charamake values.</summary>
    public int[]? CustomizeOverride { get; set; }
    public const int MaxAwardKeys = 512;
}

/// <summary>
/// 戰利水晶 acquisition (implementation_choice store-currency-v1, docs/original-client-store.md 改編設計 3, retuned here):
/// field kill: chance 0.20 x rank factor (rank 1/2/5/9 -> x1 / x1.5 / x2.5 / x4, capped 0.9), quantity 1 + floor(level / 10);
/// duty clear: base by duty class x (1 + level / 50), first clear x2.
/// Pace model (E20 MEASURED kills 10-20 s; 9 s between kills IC): 150 kills per hour. See ExpectedPerHour and the checks.
/// </summary>
public static class StoreCurrency
{
    public const string Rule = "store-currency-v1 (implementation_choice): kill p=0.20 x rank factor (1:1, 2:1.5, 5:2.5, 9:4; cap 0.9), qty 1+floor(lv/10); " +
                               "duty base dungeon 40 / guildhest 20 / trial 60 / raid 100 / alliance 150 / deep 30 / other 20, x(1+lv/50), first clear x2";
    public const double BaseKillChance = 0.20, KillChanceCap = 0.9, KillsPerHour = 150;

    public static double RankFactor(int rank) => rank switch { >= 9 => 4.0, >= 5 => 2.5, >= 2 => 1.5, _ => 1.0 };
    public static double KillChance(int rank) => Math.Min(KillChanceCap, BaseKillChance * RankFactor(rank));
    public static int KillQuantity(int level) => 1 + Math.Max(0, level) / 10;

    /// <summary>Deterministic: the same (character, kill key) always gives the same answer.</summary>
    public static int RollKill(int level, int rank, ulong seed)
    {
        // splitmix64 finalizer first: LootTable.StableSeed of similar keys ("kill-1", "kill-2") is not uniform in its high bits (the check
        // measured 0.245 instead of 0.30 without it)
        var z = seed + 0x9E3779B97F4A7C15UL;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9UL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBUL; z ^= z >> 31;
        var u = (z >> 11) * (1.0 / (1UL << 53));
        return u < KillChance(rank) ? KillQuantity(level) : 0;
    }

    public static int DutyBase(string dutyClass) => dutyClass switch
    {
        "dungeon" => 40, "guildhest" => 20, "trial" => 60, "raid" => 100, "alliance" => 150, "deep-dungeon" => 30, _ => 20
    };

    /// <summary>Duty class from the party size when the duty data gives none (IC): 4 dungeon, 8 trial, 24 alliance.</summary>
    public static string ClassOf(string? dutyClass, int totalPlayers) =>
        !string.IsNullOrEmpty(dutyClass) ? dutyClass : totalPlayers switch { >= 24 => "alliance", >= 8 => "trial", 4 => "dungeon", _ => "other" };

    public static int DutyClear(string dutyClass, int level, bool firstClear) =>
        (int)Math.Round(DutyBase(dutyClass) * (1 + Math.Max(0, level) / 50.0)) * (firstClear ? 2 : 1);

    public static double ExpectedPerKill(int level, int rank) => KillChance(rank) * KillQuantity(level);
    public static double ExpectedPerHour(int level, int rank = 1) => ExpectedPerKill(level, rank) * KillsPerHour;
}

/// <summary>Results (JSON round-trippable: the save store replays receipts).</summary>
public sealed record StoreLine(int ItemId, int Quantity, int Price);
public sealed record StoreQuote(bool Accepted, string? Reason, List<StoreItemDef> Products, int Total, int LogMessage = 0);
public sealed record StorePurchase(bool Accepted, string? Reason, int EntryId, List<StoreLine> Bought, int Total, int Balance, bool Mailed,
    List<SlotChange> Changed, int LogMessage = 0);
public sealed record StoreUse(bool Accepted, string? Reason, int ItemId, StoreUnlockDef? Unlock, bool Newly, List<SlotChange> Changed, int LogMessage = 0);
public sealed record StoreAward(int Quantity, string Rule, int Balance, List<SlotChange> Changed, string? Reason = null);
public sealed record StoreSnapshot(List<int> Minions, List<int> Orchestrion, List<int> GlassesStyles, List<int> UnlockLinks, List<int> Mounts, List<int> MountOrders,
    int Balance, List<int> Mailbox, long Earned, long Spent, int[]? CustomizeOverride, int[]? InDelivery = null, int[]? CannotEquip = null);

/// <summary>Pure store rules over a ClientInventory copy (atomic: commit only when accepted; changes reported as a before/after diff).</summary>
public sealed class StoreRules(StoreCatalog catalog, InventoryRules inventory)
{
    public StoreCatalog Catalog { get; } = catalog;
    public InventoryRules Inventory { get; } = inventory;

    // LogMessage rows used in refusals (SHEET text): 5282 無法進行交換，所持道具不足。 1780 無法進行交換，背包已滿。
    // 1268 已持有，無法再次獲得。 1269 已習得，無法再次獲得。 (their use for the store is implementation_choice)
    // 4523 無法購買物品，道具的出售狀況發生了變化。 = not for sale / held / cannot be worn (IC: the closest TC row; nothing names those cases)
    public const int LogNotEnough = 5282, LogBagFull = 1780, LogOwned = 1268, LogLearned = 1269, LogUnavailable = 4523;

    public static int Balance(ClientInventory inv) => inv.Count(StoreCatalog.Currency);

    /// <summary>Is the unlock already recorded?</summary>
    public static bool Has(StoreUnlockDef u, ClientStoreState st, ClientTravelState travel) => u.Kind switch
    {
        "mount" => travel.Mounts.Contains(u.Row),
        "minion" => st.Minions.Contains(u.Row),
        "orchestrion" => st.Orchestrion.Contains(u.Row),
        "facewear" => u.Args.Count > 0 && st.GlassesStyles.Contains(u.Args[0]),
        "unlock-link" => st.UnlockLinks.Contains(u.Row),
        _ => false
    };

    private static bool Record(StoreUnlockDef u, ClientStoreState st, ClientTravelState travel) => u.Kind switch
    {
        "mount" => travel.Mounts.Add(u.Row),
        "minion" => st.Minions.Add(u.Row),
        "orchestrion" => st.Orchestrion.Add(u.Row),
        "facewear" => u.Args.Count > 0 && st.GlassesStyles.Add(u.Args[0]),
        "unlock-link" => st.UnlockLinks.Add(u.Row),
        _ => false
    };

    /// <summary>Remove n units of an item from bags 0..3 (lowest bag and slot first). False when fewer are held.</summary>
    public static bool Remove(ClientInventory w, int itemId, int n)
    {
        if (n <= 0) return true;
        var held = w.All().Where(x => InvContainers.IsBag(x.Container) && x.Stack.ItemId == itemId).OrderBy(x => x.Container).ThenBy(x => x.Slot).ToList();
        if (held.Sum(x => x.Stack.Quantity) < n) return false;
        foreach (var (c, s, st) in held)
        {
            var take = Math.Min(n, st.Quantity);
            st.Quantity -= take; n -= take;
            if (st.Quantity == 0) w.Set(c, s, null);
            if (n == 0) break;
        }
        return true;
    }

    private static List<SlotChange> Diff(ClientInventory before, ClientInventory after)
    {
        var a = before.All().ToDictionary(x => (x.Container, x.Slot), x => x.Stack);
        var b = after.All().ToDictionary(x => (x.Container, x.Slot), x => x.Stack);
        var res = new List<SlotChange>();
        foreach (var key in a.Keys.Union(b.Keys).OrderBy(k => k.Item1).ThenBy(k => k.Item2))
        {
            a.TryGetValue(key, out var x); b.TryGetValue(key, out var y);
            if (x is not null && y is not null && x.ItemId == y.ItemId && x.Quantity == y.Quantity && x.Hq == y.Hq && x.Condition == y.Condition) continue;
            res.Add(y is null ? new SlotChange(key.Item1, key.Item2, 0, 0, false, 0, true) : new SlotChange(key.Item1, key.Item2, y.ItemId, y.Quantity, y.Hq, y.Condition, true));
        }
        return res;
    }

    private static void Commit(ClientInventory inv, ClientInventory work) { inv.Containers = work.Containers; }

    public List<StoreItemDef> Resolve(int entryId, int piece = 0) => Catalog.Resolve(entryId, piece);

    /// <summary>Why one product cannot be bought now (owned / learned), or null.</summary>
    public string? OwnedBlock(StoreItemDef p, ClientInventory inv, ClientStoreState st, ClientTravelState travel, IReadOnlySet<int>? inDelivery = null)
    {
        if (p.Unlock is { } u && Has(u, st, travel)) return "already-unlocked";
        if (inv.Count(p.ItemId) > 0 || st.Mailbox.Contains(p.ItemId) || inDelivery?.Contains(p.ItemId) == true) return "already-owned";
        return null;
    }

    /// <summary>The price of the eligible pieces, independent of funds or bag space. Checkout rechecks the same rules inside its mutation.</summary>
    public StoreQuote Quote(ClientInventory inv, ClientStoreState st, ClientTravelState travel, int entryId, int piece, int raceId = 0, int gender = 0,
        IReadOnlySet<int>? inDelivery = null)
    {
        static StoreQuote No(string why, int log) => new(false, why, [], 0, log);
        var products = Resolve(entryId, piece);
        if (products.Count == 0) return No("not-for-sale", LogUnavailable);
        var single = products.Count == 1;
        var buy = new List<StoreItemDef>();
        foreach (var p in products)
        {
            if (!p.OnSale)
            {   // a set never contains held categories (outfits only); a held single item is refused before anything changes
                if (single) return No("held: " + (p.Held ?? p.Category), LogUnavailable);
                continue;
            }
            if (!Catalog.CanEquip(p, raceId, gender))
            {   // EquipRestriction: a piece this character cannot wear is refused, or skipped inside a set
                if (single) return No("cannot-equip", LogUnavailable);
                continue;
            }
            var block = OwnedBlock(p, inv, st, travel, inDelivery);
            if (block is null) { buy.Add(p); continue; }
            if (single) return No(block, block == "already-unlocked" ? LogLearned : LogOwned);
        }
        if (buy.Count == 0) return No("set-already-owned", LogOwned);
        var total = buy.Sum(p => (long)p.Price);
        if (total > int.MaxValue || buy.Any(p => p.Price <= 0)) return No("price-unavailable", LogUnavailable);
        return new StoreQuote(true, null, buy, (int)total);
    }

    /// <summary>
    /// Buy an entry with 戰利水晶. A set buys every sold piece the character does not own yet (IC); a single item that is owned or already
    /// learned is refused. mail = true keeps the bought items in ClientStoreState.Mailbox (delivery by the Moogle mail, claim later);
    /// false puts them straight into the bag. All or nothing.
    /// </summary>
    public StorePurchase Buy(ClientInventory inv, ClientStoreState st, ClientTravelState travel, int entryId, int piece, bool mail, int raceId = 0, int gender = 0,
        IReadOnlySet<int>? inDelivery = null, int? expectedTotal = null, int[]? expectedItems = null)
    {
        var bal = Balance(inv);
        StorePurchase No(string why, int log = 0) => new(false, why, entryId, [], 0, bal, mail, [], log);
        var quote = Quote(inv, st, travel, entryId, piece, raceId, gender, inDelivery);
        if (!quote.Accepted) return No(quote.Reason!, quote.LogMessage);
        var buy = quote.Products;
        var total = quote.Total;
        // An optional confirmation binds both the cost and the remaining pieces. Never trust it as a price source.
        if ((expectedTotal.HasValue && expectedTotal.Value != total) ||
            (expectedItems is not null && (!expectedTotal.HasValue || !buy.Select(p => p.ItemId).Order().SequenceEqual(expectedItems.Order()))))
            return No("quote-changed", LogUnavailable);
        if (bal < total) return No("not-enough-currency", LogNotEnough);
        var work = inv.Clone();
        if (!Remove(work, StoreCatalog.Currency, total)) return No("not-enough-currency", LogNotEnough);
        if (!mail)
            foreach (var p in buy)
            {
                var r = Inventory.Add(work, p.ItemId, 1);
                if (!r.Accepted) return No(r.Reason == "bag-full" ? "bag-full" : "add-refused:" + r.Reason, LogBagFull);
            }
        var changed = Diff(inv, work);
        Commit(inv, work);
        if (mail) st.Mailbox.AddRange(buy.Select(p => p.ItemId));
        st.CrystalsSpent += total;
        return new StorePurchase(true, null, entryId, buy.Select(p => new StoreLine(p.ItemId, 1, p.Price)).ToList(), total, Balance(inv), mail, changed);
    }

    /// <summary>Move every mailed item that fits into the bag (the Moogle mail claim). Items that do not fit stay in the mailbox.</summary>
    public (List<int> Claimed, List<SlotChange> Changed) Claim(ClientInventory inv, ClientStoreState st)
    {
        var work = inv.Clone(); var got = new List<int>(); var left = new List<int>();
        foreach (var id in st.Mailbox)
            if (Inventory.Add(work, id, 1).Accepted) got.Add(id); else left.Add(id);
        var changed = Diff(inv, work);
        Commit(inv, work);
        st.Mailbox = left;
        return (got, changed);
    }

    /// <summary>
    /// Item use of an unlock item (client 473 type 2). The item must be at (container, slot), or anywhere in the bags when the client named no
    /// slot (container -1). Already unlocked: refused, nothing consumed (LogMessage 1269; the client itself also checks some kinds). Otherwise one
    /// unit is consumed and the unlock recorded; Newly tells the front to send the ACS (it is sent in both cases only when Newly).
    /// </summary>
    public StoreUse Use(ClientInventory inv, ClientStoreState st, ClientTravelState travel, int container, int slot, int itemId)
    {
        StoreUse No(string why, int log = 0) => new(false, why, itemId, Catalog.UnlockOf(itemId), false, [], log);
        if (Catalog.UnlockOf(itemId) is not { } u) return No("not-an-unlock-item");
        if (Has(u, st, travel)) return No("already-unlocked", LogLearned);
        var work = inv.Clone();
        if (container >= 0)
        {
            if (work.Get(container, slot) is not { } held || held.ItemId != itemId) return No("stale-source");
            held.Quantity -= 1;
            if (held.Quantity <= 0) work.Set(container, slot, null);
        }
        else if (!Remove(work, itemId, 1)) return No("not-held");
        var changed = Diff(inv, work);
        Commit(inv, work);
        var newly = Record(u, st, travel);
        return new StoreUse(true, null, itemId, u, newly, changed);
    }

    /// <summary>Currency award (kill or clear). Idempotent by key. A full bag skips the award (reason) instead of failing the caller.</summary>
    public StoreAward Award(ClientInventory inv, ClientStoreState st, int quantity, string key, string rule)
    {
        if (quantity <= 0) return new StoreAward(0, rule, Balance(inv), []);
        if (st.AwardKeys.Contains(key)) return new StoreAward(0, rule, Balance(inv), [], "duplicate-key");
        var work = inv.Clone();
        var r = Inventory.Add(work, StoreCatalog.Currency, quantity);
        if (!r.Accepted) return new StoreAward(0, rule, Balance(inv), [], r.Reason);
        var changed = Diff(inv, work);
        Commit(inv, work);
        st.AwardKeys.Add(key);
        if (st.AwardKeys.Count > ClientStoreState.MaxAwardKeys) st.AwardKeys.RemoveRange(0, st.AwardKeys.Count - ClientStoreState.MaxAwardKeys);
        st.CrystalsEarned += quantity;
        return new StoreAward(quantity, rule, Balance(inv), changed);
    }
}
