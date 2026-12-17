// Engineering checks for the 水晶商城 (adapted store, 改編): ClientStore.cs, RunService.Store.cs, StoreHost.cs (work/lane-store-impl).
// They read the project's data files (read-only) and write saves only under a directory named lane-store-impl/.../tmp (or REIMAGINED_STORE_TMP,
// which must contain "lane-store"). Nothing here was run in the original client: these are rules checks, not client acceptance.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_STORE_TMP") ?? Path.Combine(FindUpDir("lane-store-impl", project), "build/tmp");
if (!tmpRoot.Replace('\\', '/').Contains("lane-store")) { Console.WriteLine("refusing to write outside lane-store*: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
// catalogue: REIMAGINED_STORE_DATA, else the final path, else the lane drop
var cataloguePath = Environment.GetEnvironmentVariable("REIMAGINED_STORE_DATA") ?? new[]
{
    Path.Combine(project, "data/original-client/store/catalogue.json"),
    Path.Combine(project, "work/lane-store-impl/drop/data/original-client/store/catalogue.json")
}.First(File.Exists);
Console.WriteLine("catalogue " + cataloguePath);
var cat = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
var starters = StarterData.Load(project);
var store = StoreCatalog.Load(cataloguePath);
var travelDir = Path.Combine(project, "data/original-client/travel");
var travel = Directory.Exists(travelDir) ? TravelCatalog.Load(travelDir) : null;
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

SkillCatalog Catalog() => JobData.LoadManifest(Path.Combine(project, "data/jobs"));
string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
var seq = 0;
Operation Op() => new("op-" + ++seq, "owner", "character");
RunService NewService(string save, SaveMode saveMode = SaveMode.WriteThrough)
{
    var s = new RunService(Catalog(), save, saveMode: saveMode);
    s.AttachItems(cat, starters, null);
    if (travel is not null) s.AttachTravel(travel);
    s.AttachStore(store);
    return s;
}
RunService Fresh(string tag, int crystals)
{
    var s = NewService(FreshSave(tag));
    s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
    if (crystals > 0) True(s.GrantItem(Op(), StoreCatalog.Currency, crystals).Result.Accepted, "currency grant");
    return s;
}
int BagCount(RunService s, int item) => s.GetInventorySnapshot(Op()).Slots.Where(x => x.Container is >= 0 and <= 3 && x.ItemId == item).Sum(x => x.Quantity);
StoreItemDef First(string category) => store.Items.Values.Where(p => p.Category == category).OrderBy(p => p.ItemId).First();

// ------------------------------------------------------------------------------------------------------ catalogue
Check("catalogue_counts_match_the_builder", () =>
{
    Eq(638, store.Items.Count, "sold");   // E21 pricing pass: 65 normal-play items excluded (work/e21/pricing/REPORT.md)
    var by = store.Items.Values.GroupBy(p => p.Category).ToDictionary(g => g.Key, g => g.Count());
    Eq(386, by["outfit-piece"]); Eq(52, by["mount"]); Eq(74, by["minion"]); Eq(39, by["emote"]); Eq(15, by["hairstyle"]); Eq(72, by["orchestrion"]); True(!by.ContainsKey("facewear"), "facewear: all 7 are in-game rewards (excluded)");
    Eq(214, store.Sets.Count, "sets");
    Eq(551, store.Items.Values.Count(p => p.OnSale), "on sale (hairstyle 15 + orchestrion 72 held: no usage path yet)");
    True(store.Items.Values.Where(p => !p.OnSale).All(p => p.Category is "hairstyle" or "orchestrion" && p.Held is not null), "held categories");
    True(store.UnlockItems.Count >= 1900, "unlock items (all TC items of the 5 unlock types): " + store.UnlockItems.Count);
    Eq(StoreCatalog.Currency, 36656);
});
Check("names_are_verbatim_tc_item_names", () =>
{
    // E21: catalogue nameFallbacks (12066: the items.json Name cell of that row holds the description; the generator takes the TC Singular)
    var fallbacks = JsonDocument.Parse(File.ReadAllBytes(cataloguePath)).RootElement.TryGetProperty("nameFallbacks", out var nf) ? nf : default;
    bool Fallback(int id) => fallbacks.ValueKind == JsonValueKind.Object ? fallbacks.TryGetProperty(id.ToString(), out _) : fallbacks.ValueKind == JsonValueKind.Array && fallbacks.EnumerateArray().Any(x => x.ToString().Contains(id.ToString()));
    foreach (var p in store.Items.Values.Where(p => !Fallback(p.ItemId))) Eq(cat.Find(p.ItemId)?.Name, p.Name, "item " + p.ItemId);
    True(store.Items.Values.Where(p => Fallback(p.ItemId)).All(p => p.ItemId != 12066 || p.Name == "卡邦庫爾-橄欖石"), "12066 TC Singular name");
    Eq("戰利水晶", cat.Find(StoreCatalog.Currency)!.Name, "currency name");
});
Check("every_non_outfit_product_has_an_unlock_with_client_range_args", () =>
{
    foreach (var p in store.Items.Values)
    {
        if (p.Category == "outfit-piece") { True(p.Unlock is null, "outfit has no unlock " + p.ItemId); continue; }
        var u = p.Unlock ?? throw new Exception("no unlock " + p.ItemId);
        switch (u.Kind)
        {
            case "mount": Eq(903, u.Acs); True(u.MountOrder is >= 0 and <= 0x147, "order"); Eq(u.Row, u.Args[2], "mount row arg"); break;
            case "minion": Eq(271, u.Acs); True(u.Row is > 0 and < 71 * 8, "minion bit"); break;
            case "unlock-link": Eq(41, u.Acs); True(u.Row is > 0 and < 92 * 8, "link bit"); True(u.LogMessage > 0, "emote/hairstyle log (ItemAction Data1: 5211 / 4659 / 11130 / 9391 / 9398)"); break;
            case "orchestrion": Eq(919, u.Acs); True(u.Row is >= 1 and <= 0x314, "orchestrion bit"); Eq(p.ItemId, u.Args[2], "orchestrion item arg"); break;
            case "facewear": Eq(945, u.Acs); True(u.Args[0] is >= 0 and <= 0x27, "style"); break;
            default: throw new Exception("kind " + u.Kind);
        }
        Eq(p.Category switch { "emote" or "hairstyle" => "unlock-link", var k => k }, u.Kind, "category/kind " + p.ItemId);
    }
});
Check("set_entries_and_piece_must_belong_to_its_set", () =>
{
    var set = store.Sets.Values.First(s => s.Pieces.Count(store.Items.ContainsKey) >= 2);
    True(store.Resolve(set.SetId).Count >= 2, "whole set");
    var piece = set.Pieces.First(store.Items.ContainsKey);
    Eq(piece, store.Resolve(set.SetId, piece).Single().ItemId, "piece of set");
    var stranger = store.Items.Keys.First(i => !set.Pieces.Contains(i));
    Eq(0, store.Resolve(set.SetId, stranger).Count, "a piece of another set is refused");
    Eq(0, store.Resolve(999_999_999).Count, "unknown set");
    Eq(0, store.Resolve(StoreCatalog.Currency).Count, "currency is not sold");
});

// ------------------------------------------------------------------------------------------------------ buying
Check("buy_refused_without_currency_changes_nothing", () =>
{
    using var s = Fresh("poor", 0);
    var m = First("minion");
    var r = s.StoreBuy(Op(), m.ItemId, 0, false);
    True(!r.Accepted, "refused"); Eq("not-enough-currency", r.Reason); Eq(5282, r.LogMessage); Eq(0, r.Changed.Count);
    Eq(0, BagCount(s, m.ItemId));
});
Check("buy_minion_spends_price_and_delivers_to_the_bag", () =>
{
    using var s = Fresh("buy", 1000);
    var m = First("minion");
    var r = s.StoreBuy(Op(), m.ItemId, 0, false);
    True(r.Accepted, "accepted " + r.Reason); Eq(m.Price, r.Total); Eq(1000 - m.Price, r.Balance);
    Eq(1, BagCount(s, m.ItemId)); Eq(1000 - m.Price, BagCount(s, StoreCatalog.Currency));
    True(r.Changed.Any(c => c.ItemId == m.ItemId), "changed lists the item");
    var again = s.StoreBuy(Op(), m.ItemId, 0, false);
    True(!again.Accepted && again.Reason == "already-owned" && again.LogMessage == 1268, "second copy refused while held");
    Eq(1000 - m.Price, BagCount(s, StoreCatalog.Currency), "nothing spent on refusal");
});
Check("use_records_unlock_consumes_one_and_relearn_is_refused_without_consuming", () =>
{
    using var s = Fresh("use", 2000);
    var m = First("minion");
    True(s.StoreBuy(Op(), m.ItemId, 0, false).Accepted, "buy");
    var u = s.StoreUseItem(Op(), -1, -1, m.ItemId);
    True(u.Accepted && u.Newly, "used"); Eq("minion", u.Unlock!.Kind); Eq(0, BagCount(s, m.ItemId), "consumed");
    True(s.StoreSync(Op()).Minions.Contains(u.Unlock.Row), "snapshot minion bit");
    var buy2 = s.StoreBuy(Op(), m.ItemId, 0, false);
    True(!buy2.Accepted && buy2.Reason == "already-unlocked" && buy2.LogMessage == 1269, "cannot buy what is learned");
    True(s.GrantItem(Op(), m.ItemId, 1).Result.Accepted, "a second copy from elsewhere");
    var u2 = s.StoreUseItem(Op(), -1, -1, m.ItemId);
    True(!u2.Accepted && u2.Reason == "already-unlocked" && u2.LogMessage == 1269, "refused"); Eq(1, BagCount(s, m.ItemId), "NOT consumed");
});
Check("use_with_a_stale_slot_is_refused", () =>
{
    using var s = Fresh("stale", 1000);
    var m = First("minion");
    s.StoreBuy(Op(), m.ItemId, 0, false);
    var slot = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == m.ItemId);
    var wrong = s.StoreUseItem(Op(), slot.Container, slot.Slot + 1, m.ItemId);
    True(!wrong.Accepted && wrong.Reason == "stale-source", "stale"); Eq(1, BagCount(s, m.ItemId));
    True(s.StoreUseItem(Op(), slot.Container, slot.Slot, m.ItemId).Accepted, "right slot");
});
Check("each_unlock_kind_is_recorded_in_its_list", () =>
{
    using var s = Fresh("kinds", 20000);
    // E21 pricing pass: facewear is no longer sold (all 7 are in-game rewards); the category is checked only while it has products
    foreach (var cat2 in new[] { "mount", "minion", "emote", "hairstyle", "orchestrion", "facewear" }.Where(c => store.Items.Values.Any(p => p.Category == c)))
    {
        var p = First(cat2);
        if (p.OnSale) True(s.StoreBuy(Op(), p.ItemId, 0, false).Accepted, "buy " + cat2);
        else True(s.GrantItem(Op(), p.ItemId, 1).Result.Accepted, "a held item obtained elsewhere still unlocks: " + cat2);
        var u = s.StoreUseItem(Op(), -1, -1, p.ItemId);
        True(u.Accepted && u.Newly, "use " + cat2 + " " + u.Reason);
    }
    var snap = s.StoreSync(Op());
    True(snap.Mounts.Contains(First("mount").Unlock!.Row), "mount row in ClientTravelState.Mounts");
    True(snap.MountOrders.Contains(First("mount").Unlock!.MountOrder), "mount order for PlayerSetup 0x2cc");
    True(snap.UnlockLinks.Contains(First("emote").Unlock!.Row) && snap.UnlockLinks.Contains(First("hairstyle").Unlock!.Row), "links");
    True(snap.Orchestrion.Contains(First("orchestrion").Unlock!.Row), "orchestrion");
    if (store.Items.Values.Any(p => p.Category == "facewear")) True(snap.GlassesStyles.Contains(First("facewear").Unlock!.Args[0]), "glasses style");
});
Check("held_categories_are_refused_without_spending", () =>
{
    using var s = Fresh("held", 5000);
    foreach (var cat2 in new[] { "hairstyle", "orchestrion" })
    {
        var r = s.StoreBuy(Op(), First(cat2).ItemId, 0, false);
        True(!r.Accepted && r.Reason!.StartsWith("held"), cat2 + " held: " + r.Reason); Eq(0, r.Changed.Count);
    }
    Eq(5000, BagCount(s, StoreCatalog.Currency), "nothing spent");
});
Check("equip_restriction_refuses_or_skips_pieces_the_character_cannot_wear", () =>
{
    var female = store.Items.Values.First(p => p.Category == "outfit-piece" && p.Restrict == 3);
    var male = store.Items.Values.First(p => p.Category == "outfit-piece" && p.Restrict == 2);
    True(!store.CanEquip(female, 1, 0) && store.CanEquip(female, 1, 1) && store.CanEquip(male, 4, 0) && !store.CanEquip(male, 4, 1), "EquipRaceCategory 2/3");
    using var s = Fresh("restrict", 5000);   // default appearance: race 1, gender 0 (male)
    True(s.StoreView(Op()).CannotEquip!.Contains(female.ItemId));
    True(!s.StoreView(Op()).CannotEquip!.Contains(male.ItemId));
    Eq("cannot-equip", s.StoreQuote(Op(), female.ItemId, 0).Reason);
    var r = s.StoreBuy(Op(), female.ItemId, 0, false);
    True(!r.Accepted && r.Reason == "cannot-equip" && r.LogMessage == 4523, "female-only piece refused for a male character: " + r.Reason);
    var set = store.Sets.Values.FirstOrDefault(x => x.Pieces.Any(i => store.Items.TryGetValue(i, out var p) && p.Restrict == 3) &&
                                                    x.Pieces.Any(i => store.Items.TryGetValue(i, out var p) && p.Restrict <= 1));
    if (set is not null)
    {
        var b = s.StoreBuy(Op(), set.SetId, 0, false);
        True(b.Accepted && b.Bought.All(x => store.Items[x.ItemId].Restrict != 3), "female-only pieces skipped inside a set");
    }
    else Console.WriteLine("  (no set mixes female-only and unrestricted pieces)");
});
Check("facewear_items_map_one_style_each_and_relearn_is_refused", () =>
{
    var fw = store.UnlockItems.Where(kv => kv.Value.Kind == "facewear").ToList();
    Eq(fw.Count, fw.Select(kv => kv.Value.Args[0]).Distinct().Count(), "one style per facewear item (SHEET Glasses col 1)");
    foreach (var (_, u) in fw) Eq(12 * u.Args[0] + 1, u.Row, "Glasses row = 12 x style + 1 (12 colour rows per style)");
    var item = fw.First().Key;
    using var s = Fresh("glasses", 0);
    True(s.GrantItem(Op(), item, 2).Result.Accepted, "grant two");
    True(s.StoreUseItem(Op(), -1, -1, item).Accepted, "first");
    var second = s.StoreUseItem(Op(), -1, -1, item);
    True(!second.Accepted && second.Reason == "already-unlocked", "already learned"); Eq(1, BagCount(s, item), "kept");
});
Check("unsold_unlock_items_work_too", () =>
{
    var notSold = store.UnlockItems.Keys.First(i => !store.Items.ContainsKey(i) && store.UnlockItems[i].Kind == "minion");
    using var s = Fresh("dropped", 0);
    True(s.GrantItem(Op(), notSold, 1).Result.Accepted, "grant");
    True(s.StoreUseItem(Op(), -1, -1, notSold).Accepted, "a minion item from a drop or quest unlocks the same way");
    True(!s.StoreUseItem(Op(), -1, -1, 5594).Accepted, "a non-unlock item is not a store use");
});
Check("set_buy_skips_owned_pieces_and_prices_the_rest", () =>
{
    var set = store.Sets.Values.First(x => x.Pieces.Count(store.Items.ContainsKey) >= 3);
    var sold = set.Pieces.Where(store.Items.ContainsKey).ToList();
    using var s = Fresh("set", 5000);
    True(s.StoreBuy(Op(), set.SetId, sold[0], false).Accepted, "one piece first");
    var r = s.StoreBuy(Op(), set.SetId, 0, false);
    True(r.Accepted, "set " + r.Reason);
    Eq(sold.Count - 1, r.Bought.Count, "owned piece skipped");
    Eq(sold.Skip(1).Sum(i => store.Items[i].Price), r.Total, "price of the rest");
    var again = s.StoreBuy(Op(), set.SetId, 0, false);
    True(!again.Accepted && again.Reason == "set-already-owned", "nothing left");
});
Check("bag_full_refuses_all_or_nothing_and_mail_still_works", () =>
{
    using var s = Fresh("full", 1000);
    // fill every free bag slot with a stackable item (5594 stacks 999)
    var free = 4 * 35 - s.GetInventorySnapshot(Op()).Slots.Count(x => x.Container is >= 0 and <= 3);
    True(s.GrantItem(Op(), 5594, free * 999).Result.Accepted, "fill");
    var m = First("minion");
    var r = s.StoreBuy(Op(), m.ItemId, 0, false);
    True(!r.Accepted && r.Reason == "bag-full" && r.LogMessage == 1780, "bag full: " + r.Reason);
    Eq(1000, BagCount(s, StoreCatalog.Currency), "nothing spent");
    var mail = s.StoreBuy(Op(), m.ItemId, 0, true);
    True(mail.Accepted && mail.Mailed, "mail delivery needs no bag space"); Eq(1000 - m.Price, mail.Balance);
    Eq(m.ItemId, s.StoreSync(Op()).Mailbox.Single());
    var claimFull = s.StoreClaimMail(Op());
    True(!claimFull.Accepted, "claim waits while the bag is full"); Eq(1, s.StoreSync(Op()).Mailbox.Count, "kept in the mailbox");
});
Check("mail_claim_moves_items_into_the_bag", () =>
{
    using var s = Fresh("mail", 1000);
    var m = First("minion");
    True(s.StoreBuy(Op(), m.ItemId, 0, true).Accepted, "mailed");
    Eq(0, BagCount(s, m.ItemId), "not in the bag yet");
    True(!s.StoreBuy(Op(), m.ItemId, 0, true).Accepted, "a mailed item counts as owned");
    var c = s.StoreClaimMail(Op());
    True(c.Accepted && c.Bought.Single().ItemId == m.ItemId, "claimed"); Eq(1, BagCount(s, m.ItemId)); Eq(0, s.StoreSync(Op()).Mailbox.Count);
});
Check("store_ownership_survives_absorption_reload_delivery_and_claim", () =>
{
    var save = FreshSave("mail-reserved");
    var m = First("minion");
    using (var s = NewService(save))
    {
        s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
        True(s.GrantItem(Op(), StoreCatalog.Currency, 1000).Result.Accepted, "grant");
        True(s.StoreBuy(Op(), m.ItemId, 0, true).Accepted, "mail");
        Eq(1, s.MailSync(Op(), true, 1).Status.Pending, "awaiting request");
        Eq(0, s.StoreSync(Op()).Mailbox.Count, "store queue drained");
    }
    using var reopened = NewService(save);
    void Refused()
    {
        foreach (var mail in new[] { false, true })
        {
            var r = reopened.StoreBuy(Op(), m.ItemId, 0, mail);
            True(!r.Accepted && r.Reason == "already-owned" && r.Total == 0 && r.Changed.Count == 0, "no duplicate");
        }
        var snap = reopened.StoreSync(Op());
        Eq(1000 - m.Price, snap.Balance); Eq((long)m.Price, snap.Spent); Eq(0, snap.Mailbox.Count);
    }
    Refused();
    Eq(1, reopened.MailRequest(Op(), true, false, 2).Status.Reward, "delivered");
    Eq(0, BagCount(reopened, m.ItemId));
    Refused();
    Eq(m.ItemId, reopened.MailRequest(Op(), true, true, 3).Taken.Single().ItemId);
    Eq(1, BagCount(reopened, m.ItemId));
    Refused();
});
Check("store_set_skips_unclaimed_attachments", () =>
{
    using var s = Fresh("reserved-set", 5000);
    var set = store.Sets.Values.First(x => x.Pieces.Count(store.Items.ContainsKey) >= 3);
    var sold = set.Pieces.Where(store.Items.ContainsKey).ToList();
    True(s.StoreBuy(Op(), set.SetId, sold[0], true).Accepted, "mail one piece");
    Eq(1, s.MailSync(Op(), true, 1).Status.Pending);
    var rest = s.StoreBuy(Op(), set.SetId, 0, true);
    True(rest.Accepted, "buy remaining pieces");
    Eq(sold.Count - 1, rest.Bought.Count);
    Eq(sold.Skip(1).Sum(i => store.Items[i].Price), rest.Total);
    s.MailRequest(Op(), true, false, 2);
    Eq("set-already-owned", s.StoreBuy(Op(), set.SetId, 0, false).Reason ?? "");
    var claim = s.MailRequest(Op(), true, true, 3);
    True(claim.Accepted, "claim the complete set");
    Eq(sold.Count, claim.Taken.Count);
    // Fresh inventory has space in each armoury container. Gear goes there before the bags.
    var slots = s.GetInventorySnapshot(Op()).Slots;
    foreach (var id in sold)
    {
        Eq(1, claim.Taken.Single(t => t.ItemId == id).Quantity, $"claimed piece {id}");
        var slot = slots.Single(x => x.ItemId == id);
        Eq(1, slot.Quantity, $"owned piece {id}");
        True(InvContainers.IsArmoury(slot.Container), $"expected piece {id} in armoury, got {slot.Container}");
    }
    Eq(0, s.MailRequest(Op(), true, true, 4).Taken.Count, "second claim must be empty");
});
Check("store_state_persists_across_reload", () =>
{
    var save = FreshSave("persist");
    var m = First("minion");
    using (var s = NewService(save))
    {
        s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
        s.GrantItem(Op(), StoreCatalog.Currency, 500);
        s.StoreBuy(Op(), m.ItemId, 0, false); s.StoreUseItem(Op(), -1, -1, m.ItemId);
    }
    using (var s2 = NewService(save))
    {
        var snap = s2.StoreSync(Op());
        True(snap.Minions.Contains(m.Unlock!.Row), "minion persisted"); Eq(500 - m.Price, snap.Balance); Eq((long)m.Price, snap.Spent);
    }
});

// ------------------------------------------------------------------------------------------------------ currency (store-currency-v1, implementation_choice)
Check("kill_roll_is_deterministic_and_near_its_chance", () =>
{
    foreach (var rank in new[] { 1, 2, 5, 9 })
    {
        var hits = 0; const int n = 20000;
        for (var i = 0; i < n; i++)
        {
            var seed = LootTable.StableSeed("k" + rank + "/" + i);
            var a = StoreCurrency.RollKill(30, rank, seed);
            Eq(a, StoreCurrency.RollKill(30, rank, seed), "deterministic");
            True(a == 0 || a == StoreCurrency.KillQuantity(30), "quantity"); if (a > 0) hits++;
        }
        var p = hits / (double)n;
        True(Math.Abs(p - StoreCurrency.KillChance(rank)) < 0.02, $"rank {rank} rate {p:F3} vs {StoreCurrency.KillChance(rank)}");
    }
});
Check("award_receipt_replay_pays_once", () =>
{
    using var s = Fresh("award", 0);
    StoreAward a;
    var n = 0;
    do { var o = Op(); a = s.StoreAwardKill(o, 50, 9, "kill-" + n++); if (a.Quantity > 0) { var again = s.StoreAwardKill(o, 50, 9, "kill-" + (n - 1)); Eq(a.Quantity, again.Quantity, "replay returns the stored result"); } }
    while (a.Quantity == 0 && n < 100);
    Eq(6, a.Quantity, "1 + 50/10"); Eq(6, BagCount(s, StoreCatalog.Currency), "the replay did not pay again");
});
Check("awards_continue_across_sessions_with_the_same_keys", () =>
{
    var save = FreshSave("sessions");
    int Session(out List<int> seq)
    {
        using var s = NewService(save);
        try { s.CreateCharacter(Op(), "THM"); } catch (RuleException) { }
        s.GetInventorySnapshot(Op());
        seq = Enumerable.Range(0, 60).Select(i => s.StoreAwardKill(Op(), 30, 1, "m140.1-" + i).Quantity).ToList();
        s.StoreAwardDuty(Op(), "dungeon", 15, 4, "4-1");
        return BagCount(s, StoreCatalog.Currency);
    }
    var after1 = Session(out var s1);
    var after2 = Session(out var s2);
    True(s2.Sum() > 0, "the second session still pays for kills with the same keys");
    True(!s1.SequenceEqual(s2), "the rolls continue (persisted counter), they do not repeat");
    Eq(after1 + s2.Sum() + StoreCurrency.DutyClear("dungeon", 15, false), after2, "second clear of cfc 4 pays the normal amount (first-clear bonus persisted)");
});
Check("duty_clear_award_by_class_level_and_first_clear", () =>
{
    Eq(160, StoreCurrency.DutyClear("dungeon", 50, true)); Eq(80, StoreCurrency.DutyClear("dungeon", 50, false));
    Eq(41, StoreCurrency.DutyClear("dungeon", 1, false)); Eq(120, StoreCurrency.DutyClear("trial", 50, false));
    Eq("alliance", StoreCurrency.ClassOf(null, 24)); Eq("trial", StoreCurrency.ClassOf("", 8)); Eq("dungeon", StoreCurrency.ClassOf(null, 4)); Eq("raid", StoreCurrency.ClassOf("raid", 8));
    using var s = Fresh("duty", 0);
    Eq(StoreCurrency.DutyClear("dungeon", 15, true), s.StoreAwardDuty(Op(), "dungeon", 15, 4, "4-1").Quantity, "first clear x2");
    Eq(StoreCurrency.DutyClear("dungeon", 15, false), s.StoreAwardDuty(Op(), "dungeon", 15, 4, "4-2").Quantity, "second clear x1");
});
Check("pace_table_hours_per_item_printed", () =>
{
    Console.WriteLine("  store-currency-v1 pace (150 kills/h, rank 1 field monsters; 1 dungeon clear ~ 20 min IC):");
    foreach (var lv in new[] { 1, 15, 30, 50, 70, 90, 100 })
    {
        var perHour = StoreCurrency.ExpectedPerHour(lv);
        var dungeonPerHour = 3 * StoreCurrency.DutyClear("dungeon", lv, false);
        Console.WriteLine($"  lv{lv,3}: kills {perHour,6:F0}/h, dungeon {dungeonPerHour,4}/h; mount 1000 = {1000 / perHour,5:F1} h of kills, outfit piece 80 = {80 / perHour * 60,5:F1} min");
    }
    True(StoreCurrency.ExpectedPerHour(1) > 20 && StoreCurrency.ExpectedPerHour(90) < 400, "pace within the design band");
});

// ------------------------------------------------------------------------------------------------------ host messages
Check("host_quote_matches_checkout_before_and_after_mail_delivery", () =>
{
    var save = FreshSave("quoted-set");
    var set = store.Sets.Values.First(x => x.Pieces.Count(store.Items.ContainsKey) >= 3);
    var sold = set.Pieces.Where(store.Items.ContainsKey).ToArray();
    var expected = sold.Skip(1).Sum(i => store.Items[i].Price);
    JsonElement Shop(RunService service, string action, int piece = 0)
    {
        var host = new StoreHost(service, _ => Op(), _ => { });
        return JsonSerializer.SerializeToElement(host.Handle(new JsonObject
        {
            ["type"] = "store-op", ["ctx"] = 7, ["op"] = action, ["entry"] = set.SetId,
            ["piece"] = piece, ["mail"] = true, ["via"] = "fitting"
        }));
    }
    JsonElement Mail(RunService service, bool take)
    {
        var host = new MailHost(service, _ => Op(), _ => { }, absorbStore: true, clock: () => 9);
        return JsonSerializer.SerializeToElement(host.Handle(new JsonObject { ["type"] = "mail-op", ["op"] = "request", ["take"] = take }));
    }
    void Quote(RunService s)
    {
        var revision = s.Revision;
        var quote = Shop(s, "quote");
        True(quote.GetProperty("accepted").GetBoolean());
        Eq(expected, quote.GetProperty("total").GetInt32(), "only missing pieces");
        True(quote.GetProperty("bought").EnumerateArray().Select(b => b.GetProperty("item").GetInt32()).SequenceEqual(sold.Skip(1)));
        Eq("already-owned", Shop(s, "quote", sold[0]).GetProperty("reason").GetString());
        Eq(revision, s.Revision, "quote is read-only");
    }
    using (var s = NewService(save))
    {
        s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
        True(s.GrantItem(Op(), StoreCatalog.Currency, 5000).Result.Accepted);
        var buy = Shop(s, "buy", sold[0]);
        True(buy.GetProperty("mailed").GetBoolean());
        Eq(sold[0], buy.GetProperty("state").GetProperty("mailbox")[0].GetInt32());
        Quote(s);
        Eq(1, s.MailSync(Op(), true, 1).Status.Pending);
    }
    using (var s = NewService(save))
    {
        Eq(sold[0], s.StoreView(Op()).InDelivery!.Single());
        Quote(s);
        var req = Mail(s, false);
        Eq(0, req.GetProperty("storeDelivery").GetProperty("mailbox").GetArrayLength());
        Eq(sold[0], req.GetProperty("storeDelivery").GetProperty("inDelivery")[0].GetInt32());
        Quote(s);
        var rest = Shop(s, "buy");
        Eq(expected, rest.GetProperty("total").GetInt32());
        Eq(sold.Length - 1, rest.GetProperty("state").GetProperty("mailbox").GetArrayLength());
        Eq("set-already-owned", Shop(s, "quote").GetProperty("reason").GetString());
    }
    using (var s = NewService(save))
    {
        var taken = Mail(s, true);
        Eq(sold.Length, taken.GetProperty("taken").GetArrayLength());
        Eq(0, taken.GetProperty("storeDelivery").GetProperty("inDelivery").GetArrayLength());
        Eq(0, taken.GetProperty("storeDelivery").GetProperty("mailbox").GetArrayLength());
    }
    using (var s = NewService(save))
    {
        Eq(0, Mail(s, true).GetProperty("taken").GetArrayLength(), "no second claim");
        Eq("set-already-owned", Shop(s, "quote").GetProperty("reason").GetString());
        Eq("set-already-owned", Shop(s, "buy").GetProperty("reason").GetString());
        Eq((long)sold.Sum(i => store.Items[i].Price), s.StoreView(Op()).Spent, "paid for each piece once");
        var slots = s.GetInventorySnapshot(Op()).Slots;
        foreach (var item in sold) Eq(1, slots.Where(x => x.ItemId == item).Sum(x => x.Quantity), "owned once");
    }
});

Check("host_rejects_malformed_order_before_spend", () =>
{
    using var s = Fresh("bad-order", 5000);
    var host = new StoreHost(s, _ => Op(), _ => { });
    var product = First("minion");
    var revision = s.Revision;
    foreach (var (key, bad) in new (string Key, JsonNode? Value)[]
    {
        ("ctx", false), ("entry", null), ("entry", "1"), ("piece", -1), ("piece", null), ("piece", JsonNode.Parse("2147483648")),
        ("mail", "false"), ("via", 12), ("type", "mail-op"), ("expectedTotal", null), ("expectedTotal", "100"),
        ("expectedTotal", 0), ("expectedTotal", false), ("expectedTotal", JsonNode.Parse("2147483648")), ("expectedItems", new JsonArray(1))
    })
    {
        var order = new JsonObject { ["type"] = "store-op", ["op"] = "buy", ["entry"] = product.ItemId };
        order[key] = bad;
        var r = JsonSerializer.SerializeToElement(host.Handle(order));
        True(!r.GetProperty("accepted").GetBoolean(), key);
        Eq(0, r.GetProperty("changed").GetArrayLength());
    }
    Eq(revision, s.Revision, "invalid envelope creates no receipt");
    Eq(0, store.Resolve(product.ItemId, First("mount").ItemId).Count, "unrelated piece is not a product");
    Eq(0, store.Resolve(0, product.ItemId).Count, "no missing entry fallback");
    var view = s.StoreView(Op());
    Eq(5000, view.Balance); Eq(0L, view.Spent); Eq(0, view.Mailbox.Count);
});

Check("checkout_revalidates_price_and_selection_inside_the_mutation", () =>
{
    using var s = NewService(FreshSave("deferred-quote"), SaveMode.Deferred);
    s.CreateCharacter(Op(), "THM");
    var set = store.Sets.Values.First(x => x.Pieces.Count(store.Items.ContainsKey) >= 3);
    var original = s.StoreQuote(Op(), set.SetId, 0); // even before inventory initialisation
    True(original.Accepted);
    True(s.GrantItem(Op(), StoreCatalog.Currency, 5000).Result.Accepted);
    var host = new StoreHost(s, _ => Op(), _ => { });
    JsonElement Confirm(int price, int[] ids)
    {
        var msg = new { type = "store-op", op = "buy", entry = set.SetId, via = "web", mail = true, expectedTotal = price, expectedItems = ids };
        return JsonSerializer.SerializeToElement(host.Handle(JsonSerializer.SerializeToNode(msg)!.AsObject()));
    }
    var ids = original.Products.Select(p => p.ItemId).ToArray();
    var first = s.StoreBuy(Op(), set.SetId, ids[0], true); // legacy order without a quote
    True(first.Accepted);
    var remaining = original.Total - first.Total;
    Eq("quote-changed", Confirm(original.Total, ids).GetProperty("reason").GetString(), "stale quote");
    Eq("quote-changed", Confirm(remaining - 1, ids[1..]).GetProperty("reason").GetString(), "underquote");
    Eq("quote-changed", Confirm(remaining, ids[..^1]).GetProperty("reason").GetString(), "same total, different items");
    Eq("bad-quote", Confirm(remaining, []).GetProperty("reason").GetString());
    Eq(first.Balance, s.StoreView(Op()).Balance);
    Eq(1, s.StoreView(Op()).Mailbox.Count);
    var accepted = Confirm(remaining, ids[1..]);
    True(accepted.GetProperty("accepted").GetBoolean());
    Eq(original.Total, (int)s.StoreView(Op()).Spent);
    Eq(ids.Length, s.StoreView(Op()).Mailbox.Count);
});

Check("unpriced_product_or_overflow_is_unavailable_even_without_confirmation", () =>
{
    var m = First("minion");
    using var s = Fresh("unpriced", 5000);
    foreach (var price in new[] { 0, -1 })
    {
        s.AttachStore(new StoreCatalog([m with { Price = price }], [], new Dictionary<int, StoreUnlockDef>()));
        Eq("price-unavailable", s.StoreQuote(Op(), m.ItemId, 0).Reason);
        Eq("price-unavailable", s.StoreBuy(Op(), m.ItemId, 0, false).Reason);
    }
    var second = First("mount");
    var set = new StoreSetDef(StoreCatalog.SetIdBase, "test", [m.ItemId, second.ItemId]);
    s.AttachStore(new StoreCatalog([m with { Price = int.MaxValue }, second], [set], new Dictionary<int, StoreUnlockDef>()));
    Eq("price-unavailable", s.StoreQuote(Op(), set.SetId, 0).Reason);
    Eq("price-unavailable", s.StoreBuy(Op(), set.SetId, 0, true).Reason);
    Eq(5000, s.StoreView(Op()).Balance);
    Eq(0L, s.StoreView(Op()).Spent);
});

Check("full_bag_keeps_delivery_reservation_until_successful_claim_after_restart", () =>
{
    var save = FreshSave("full-inbox");
    var item = First("minion");
    using (var s = NewService(save, SaveMode.Deferred))
    {
        s.CreateCharacter(Op(), "THM"); s.GetInventorySnapshot(Op());
        True(s.GrantItem(Op(), StoreCatalog.Currency, 5000).Result.Accepted);
        var free = 4 * 35 - s.GetInventorySnapshot(Op()).Slots.Count(x => x.Container is >= 0 and <= 3);
        True(s.GrantItem(Op(), 5594, free * 999).Result.Accepted);
        True(s.StoreBuy(Op(), item.ItemId, 0, true, item.Price, [item.ItemId]).Accepted);
        var host = new MailHost(s, _ => Op(), _ => { }, absorbStore: true);
        var blocked = JsonSerializer.SerializeToElement(host.Handle(new JsonObject { ["op"] = "request", ["take"] = true }));
        Eq("bag-full", blocked.GetProperty("reason").GetString());
        Eq(item.ItemId, blocked.GetProperty("storeDelivery").GetProperty("inDelivery")[0].GetInt32());
        Eq("already-owned", s.StoreQuote(Op(), item.ItemId, 0).Reason);
    }
    using (var s = NewService(save))
    {
        Eq("already-owned", s.StoreBuy(Op(), item.ItemId, 0, true).Reason);
        var filler = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == 5594);
        True(s.InventoryOperate(Op(), new InventoryRequest("discard", filler.Container, filler.Slot)).Result.Accepted);
        Eq(item.ItemId, s.MailRequest(Op(), true, true, 11).Taken.Single().ItemId);
        Eq(0, s.StoreView(Op()).InDelivery!.Length);
        Eq(1, BagCount(s, item.ItemId));
        Eq("already-owned", s.StoreQuote(Op(), item.ItemId, 0).Reason);
        True(s.StoreUseItem(Op(), -1, -1, item.ItemId).Accepted);
        Eq("already-unlocked", s.StoreQuote(Op(), item.ItemId, 0).Reason);
    }
    using var final = NewService(save);
    Eq("already-unlocked", final.StoreBuy(Op(), item.ItemId, 0, true).Reason);
    Eq(0, final.MailTake(Op(), 0).Taken.Count);
    Eq((long)item.Price, final.StoreView(Op()).Spent);
});

Check("host_messages_have_the_documented_shapes", () =>
{
    using var s = Fresh("host", 1000);
    var said = new List<string>(); var n = 0;
    var host = new StoreHost(s, w => new Operation("host-" + w + "-" + ++n, "owner", "character"), said.Add);
    var opts = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
    JsonElement J(object? o) => JsonSerializer.SerializeToElement(o, opts);
    var state = J(host.Sync());
    Eq("store-state", state.GetProperty("type").GetString()); Eq(1000, state.GetProperty("balance").GetInt32());
    var m = First("minion");
    var held = J(host.Handle(new JsonObject { ["type"] = "store-op", ["ctx"] = 6L, ["op"] = "buy", ["entry"] = First("hairstyle").ItemId }));
    True(!held.GetProperty("accepted").GetBoolean() && held.GetProperty("reason").GetString()!.StartsWith("held"), "held item refused by the host");
    var buy = J(host.Handle(new JsonObject { ["type"] = "store-op", ["ctx"] = 7L, ["op"] = "buy", ["name"] = m.Name, ["via"] = "chat" }));
    Eq("store-result", buy.GetProperty("type").GetString()); True(buy.GetProperty("accepted").GetBoolean(), "buy by TC name");
    Eq(7L, buy.GetProperty("ctx").GetInt64()); Eq(m.ItemId, buy.GetProperty("bought")[0].GetProperty("item").GetInt32());
    True(buy.GetProperty("changed").EnumerateArray().Any(c => c.GetProperty("item").GetInt32() == m.ItemId), "slot objects");
    var quote = J(host.Handle(new JsonObject { ["type"] = "store-op", ["ctx"] = 8L, ["op"] = "quote", ["entry"] = First("mount").ItemId }));
    True(quote.GetProperty("accepted").GetBoolean() && quote.GetProperty("total").GetInt32() == First("mount").Price, "quote (E21: real-price mount, not the flat 1000)");
    var bad = J(host.Handle(new JsonObject { ["type"] = "store-op", ["ctx"] = 9L, ["op"] = "buy", ["name"] = "不存在的商品" }));
    True(!bad.GetProperty("accepted").GetBoolean() && bad.GetProperty("reason").GetString() == "not-for-sale", "unknown name");
    True(host.ItemUse(new JsonObject { ["seq"] = 3, ["item"] = 4650, ["c"] = -1, ["s"] = -1 }) is null, "food is not a store item: the caller's own ItemUse goes on");
    var use = J(host.ItemUse(new JsonObject { ["seq"] = 4, ["item"] = m.ItemId, ["c"] = -1, ["s"] = -1, ["ctx"] = 11L }));
    Eq("item-result", use.GetProperty("type").GetString()); True(use.GetProperty("accepted").GetBoolean(), "use");
    Eq(853, use.GetProperty("actionType").GetInt32()); Eq(271, use.GetProperty("unlock").GetProperty("acs").GetInt32());
    True(use.GetProperty("unlock").GetProperty("newly").GetBoolean(), "newly");
    True(use.GetProperty("inv").GetProperty("accepted").GetBoolean() && use.GetProperty("inv").GetProperty("changed").GetArrayLength() == 1, "inv-result shape");
    var cmd = J(host.Command("store buy " + First("emote").ItemId + " mail"));
    True(cmd.GetProperty("accepted").GetBoolean() && cmd.GetProperty("mailed").GetBoolean(), "chat command with mail");
    string key = ""; object? lootObj = null;
    for (var i = 0; i < 200 && lootObj is null; i++) { key = "h-" + i; lootObj = host.OnEnemyDefeated(20, 9, key); }
    var loot = J(lootObj);
    Eq("inv-loot", loot.GetProperty("type").GetString()); Eq(StoreCatalog.Currency, loot.GetProperty("drops")[0].GetProperty("item").GetInt32());
    True(host.OnEnemyDefeated(20, 9, key) is null, "same kill once per session");
    True(loot.GetProperty("itemLevel").ValueKind == JsonValueKind.Null, "itemLevel null: the front mirror keeps its item level");
    var clear = J(host.OnDutyClear(null, 4, 15, 4, "cfc-4"));
    Eq(StoreCurrency.DutyClear("dungeon", 15, true), clear.GetProperty("drops")[0].GetProperty("qty").GetInt32());
});

Console.WriteLine($"{total - failed}/{total} store checks passed");
return failed == 0 ? 0 : 1;

static string FindUp(string relative)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, relative))) return d.FullName;
    throw new Exception("project root not found from " + Directory.GetCurrentDirectory());
}
static string FindUpDir(string name, string project)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (d.Name == name) return d.FullName;
    return Path.Combine(project, "work", name);
}
