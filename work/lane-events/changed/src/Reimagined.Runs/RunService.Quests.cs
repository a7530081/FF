namespace Reimagined.Runs;

/// <summary>What a shop transaction did (JSON-safe; the save store round-trips results).</summary>
public sealed record ShopOutcome(string Op, bool Accepted, string? Reason, int ShopId, int Item, int Qty, long Total, List<SlotChange> Changed, long GilAfter, List<string> Notes);

public sealed record AttuneOutcome(bool Accepted, string? Reason, bool NewlyAttuned, int Id);

/// <summary>
/// Quest log, aetheryte attunement and shops of the original-client route (work/lane-events/PATCH.md). New file. Persistence is
/// Career.ClientQuests (State.cs hunk). Rewards use the TC inventory of RunService.Items.cs. Everything is an engineering model, not client behaviour.
/// </summary>
public sealed partial class RunService
{
    private QuestRules? questRules;
    private ShopCatalog? shopCatalog;

    public void AttachQuests(QuestCatalog quests, ShopCatalog? shops = null) { questRules = new QuestRules(quests); shopCatalog = shops; }

    private QuestRules QRules() => questRules ?? throw Error("quests-unavailable");

    private static ClientQuestLog LogOf(Career c) => c.ClientQuests ??= new ClientQuestLog();

    private static int OriginalClassJobId(Career c) => QuestCatalog.ClassJobIds.GetValueOrDefault(c.OriginalClass, 0);

    private QuestSnapshot Snap(Career career) => new(LogOf(career).Active.Select(a => QuestRules.View(a.Key, a.Value)).OrderBy(e => e.Slot).ToList(),
        LogOf(career).Completed.ToList(), LogOf(career).Attuned.ToList(), Level(career, career.SelectedJobId), career.SelectedJobId,
        QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));

    private static QuestOutcome Refuse(string op, int quest, string reason) => new(op, quest, false, reason, null, false, false, null, []);

    /// <summary>The whole log for the login batches (398 active list, 503 complete mask, 820 tracker).</summary>
    public QuestSnapshot GetQuestSnapshot(Operation operation) => store.Mutate(operation, new { kind = "quest-snapshot", operation.CharacterId }, state =>
        Snap(Own(state, operation)));

    public QuestOutcome QuestAccept(Operation operation, int questId, int npc) => store.Mutate(operation, new { kind = "quest-accept", operation.CharacterId, questId, npc }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("accept", questId, "unknown-quest");
        var log = LogOf(career);
        if (q.IssuerNpc != npc) return Refuse("accept", questId, "wrong-npc");
        if (rules.AcceptBlock(log, q, career.SelectedJobId, Level(career, career.SelectedJobId), OriginalClassJobId(career)) is { } why) return Refuse("accept", questId, why);
        var (p, entry) = rules.Accept(log, q, QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0));
        return new QuestOutcome("accept", questId, true, null, entry, false, false, null, [], p.Slot);
    });

    public QuestOutcome QuestTalk(Operation operation, int questId, int npc) => store.Mutate(operation, new { kind = "quest-talk", operation.CharacterId, questId, npc }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("talk", questId, "unknown-quest");
        var (ok, reason, entry) = rules.Talk(LogOf(career), q, npc);
        return ok ? new QuestOutcome("talk", questId, true, null, entry, false, false, null, [], entry!.Slot) : Refuse("talk", questId, reason ?? "refused");
    });

    /// <summary>
    /// Turn-in. Everything or nothing: the rewards are first applied to a copy of the inventory (gil, fixed items, the chosen optional item); if it does
    /// not fit nothing changes and the answer is a refusal "reward-bag-full". Experience (IC-QEXP-1, implementation_choice: ToNext(level) x ExpFactor / 1000,
    /// to the selected job's track; the sheet gives only ExpFactor) is paid only when the quest id was not already in Career.RewardedQuestIds (the older
    /// StoryQuests paid marker), so a quest paid by the rules route is never paid twice.
    /// </summary>
    public QuestOutcome QuestComplete(Operation operation, int questId, int npc, int choice) => store.Mutate(operation,
        new { kind = "quest-complete", operation.CharacterId, questId, npc, choice }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("complete", questId, "unknown-quest");
        var log = LogOf(career);
        if (rules.CompleteBlock(log, q, npc) is { } why) return Refuse("complete", questId, why);
        var optional = q.Rewards.OptionalItems;
        // IC-Q-CHOICE-1 (implementation_choice): the reward scene's return carries either a 0-based index or the chosen item id (the reference emulator is
        // not confirmed to use either); both are accepted. Item ids never fall in the index range of 0..count-1 for these quests.
        var pick = optional.Count == 0 ? -1 : choice >= 0 && choice < optional.Count ? choice : optional.ToList().FindIndex(i => i.ItemId == choice);
        if (optional.Count > 0 && pick < 0) return Refuse("complete", questId, "bad-reward-choice");
        var notes = new List<string>();
        var itemRules = ItemRules();
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var changed = new Dictionary<(int, int), SlotChange>();
        var granted = new List<QuestRewardItemDef>();
        void Merge(InventoryResult r) { foreach (var c in r.Changed) changed[(c.Container, c.Slot)] = c; }
        var paid = career.RewardedQuestIds.Contains(questId);
        if (!paid && q.Rewards.Gil > 0)
        {
            var g = itemRules.ChangeGil(inv, q.Rewards.Gil);
            if (!g.Accepted) return Refuse("complete", questId, "reward-" + g.Reason);
            Merge(g);
        }
        if (!paid)
        {
            foreach (var it in q.Rewards.Items.Concat(pick >= 0 ? [optional[pick]] : []))
            {
                if (itemRules.Items.Find(it.ItemId) is null) { notes.Add($"reward item {it.ItemId} is not in items.json: skipped"); continue; }
                var r = itemRules.Add(inv, it.ItemId, it.Count);
                if (!r.Accepted) return Refuse("complete", questId, "reward-" + r.Reason);
                Merge(r); granted.Add(it);
            }
        }
        long exp = 0;
        if (!paid)
        {
            var track = catalog.ProgressionTrack(career.SelectedJobId);
            exp = CareerExperienceToNext(Level(career, career.SelectedJobId)) * q.Rewards.ExpFactor / 1000;
            if (exp > 0) AddExperienceToTrack(career, track, exp);
            career.ClientInventory = inv;
            career.Gil = inv.Gil;
            career.RewardedQuestIds.Add(questId);
        }
        else notes.Add("already paid (Career.RewardedQuestIds): no reward");
        var slot = log.Active[questId].Slot;
        log.Active.Remove(questId);
        log.Completed.Add(questId);
        var reward = new QuestRewardOutcome(exp, paid ? 0 : q.Rewards.Gil, granted, changed.Values.ToList(), career.Gil, notes);
        return new QuestOutcome("complete", questId, true, null, null, true, true, reward, [], slot);
    });

    /// <summary>One defeat of BNpcName <paramref name="bnpcNameId"/>. killKey (the front's unique key of the defeat) makes it idempotent through the operation id.</summary>
    public List<QuestEntry> QuestKill(Operation operation, int bnpcNameId) => store.Mutate(operation, new { kind = "quest-kill", operation.CharacterId, bnpcNameId }, state =>
        QRules().Kill(LogOf(Own(state, operation)), bnpcNameId).Select(k => k.Entry).ToList());

    /// <summary>Test aid (implementation_choice): mark quests completed without rewards, so a later quest of a chain can be tried. Never called by the front on its own.</summary>
    public QuestSnapshot QuestGrant(Operation operation, IReadOnlyList<int> questIds) => store.Mutate(operation, new { kind = "quest-grant", operation.CharacterId, questIds }, state =>
    {
        var career = Own(state, operation);
        var log = LogOf(career);
        foreach (var id in questIds) { log.Completed.Add(id); log.Active.Remove(id); }
        return Snap(career);
    });

    public AttuneOutcome AetheryteAttune(Operation operation, int id) => store.Mutate(operation, new { kind = "aetheryte-attune", operation.CharacterId, id }, state =>
    {
        var career = Own(state, operation);
        if (id <= 0 || id > 0xFFFF) return new AttuneOutcome(false, "bad-aetheryte", false, id);
        return new AttuneOutcome(true, null, LogOf(career).Attuned.Add(id), id);
    });

    // ------------------------------------------------------------------------------------------------ shops
    public ShopOutcome ShopBuy(Operation operation, int shopId, int index, int qty) => store.Mutate(operation, new { kind = "shop-buy", operation.CharacterId, shopId, index, qty }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        ShopOutcome No(string r, int item = 0, long total = 0) => new("buy", false, r, shopId, item, qty, total, [], career.Gil, []);
        if (shopCatalog is null) return No("shops-unavailable");
        if (shopCatalog.Find(shopId) is not { } shop) return No("unknown-shop");
        if (index < 0 || index >= shop.Items.Count) return No("bad-index");
        var line = shop.Items[index];
        if (line.Price < 0) return No("unresolved-price", line.Item);   // 39 GilShopItem lines have no resolved price (shops.json "unresolved")
        var itemRules = ItemRules();
        var notes = new List<string>();
        if (itemRules.Items.Find(line.Item) is not { } row) return No("unknown-item", line.Item);
        if (qty < 1 || qty > row.Stack) return No("bad-quantity", line.Item);
        var total = (long)line.Price * qty;
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var g = itemRules.ChangeGil(inv, -total);
        if (!g.Accepted) return No(g.Reason ?? "refused", line.Item, total);
        var a = itemRules.Add(inv, line.Item, qty);
        if (!a.Accepted) return No(a.Reason ?? "refused", line.Item, total);
        career.ClientInventory = inv; career.Gil = inv.Gil;
        if (shop.QuestGate is { } gate) notes.Add($"shop has questGate {gate}: not enforced (IC-SHOP-GATE-1)");
        return new ShopOutcome("buy", true, null, shopId, line.Item, qty, total, a.Changed.Concat(g.Changed).GroupBy(c => (c.Container, c.Slot)).Select(x => x.Last()).ToList(), career.Gil, notes);
    });

    /// <summary>Sell. index = flattened bag slot (container*35+slot, INFERRED: the carrier of the sell index is U6). Price per unit is items.json "sell" (client-sheet, Item.PriceLow); items without one cannot be sold.</summary>
    public ShopOutcome ShopSell(Operation operation, int shopId, int index, int qty) => store.Mutate(operation, new { kind = "shop-sell", operation.CharacterId, shopId, index, qty }, state =>
    {
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        ShopOutcome No(string r, int item = 0, long total = 0) => new("sell", false, r, shopId, item, qty, total, [], career.Gil, []);
        if (shopCatalog is null) return No("shops-unavailable");
        if (shopCatalog.Find(shopId) is null) return No("unknown-shop");
        var itemRules = ItemRules();
        var notes = new List<string>();
        var inv = InventoryOf(career, itemRules, notes).Clone();
        var (c, s) = (index / InvContainers.BagSize, index % InvContainers.BagSize);
        if (index < 0 || !InvContainers.IsBag(c) || inv.Get(c, s) is not { } st) return No("empty-slot");
        if (qty < 1 || qty > st.Quantity) return No("bad-quantity", st.ItemId);
        if (itemRules.Items.Find(st.ItemId) is { Untradable: true }) return No("untradable", st.ItemId);
        if (shopCatalog.SellPrice(st.ItemId) is not { } unit || unit <= 0) return No("no-sell-price", st.ItemId);
        var total = (long)unit * qty;
        var itemId = st.ItemId;
        if (qty == st.Quantity) inv.Set(c, s, null); else st.Quantity -= qty;
        var g = itemRules.ChangeGil(inv, total);
        if (!g.Accepted) return No(g.Reason ?? "refused", itemId, total);
        career.ClientInventory = inv; career.Gil = inv.Gil;
        var ch = new List<SlotChange> { new(c, s, inv.Get(c, s)?.ItemId ?? 0, inv.Get(c, s)?.Quantity ?? 0, inv.Get(c, s)?.Hq ?? false, inv.Get(c, s)?.Condition ?? 0, true) };
        ch.AddRange(g.Changed);
        return new ShopOutcome("sell", true, null, shopId, itemId, qty, total, ch, career.Gil, notes);
    });
}
