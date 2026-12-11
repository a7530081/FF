// Engineering checks for the quest log, aetheryte attunement and shops (ClientQuests.cs, RunService.Quests.cs, ShopCatalog.cs, QuestHost.cs).
// They read the project data (read-only) and write saves only under a directory named lane-events/.../tmp (or REIMAGINED_QUESTS_TMP).
// Nothing here was run in the original client.
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = FindUp("docs/MASTER-SPEC-V3.1.md");
var laneDir = FindUpDir("lane-events");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_QUESTS_TMP") ?? Path.Combine(laneDir, "build/tmp");
if (!tmpRoot.Replace('\\', '/').Contains("lane-events/")) { Console.WriteLine("refusing to write outside lane-events: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var quests = QuestCatalog.Load(Path.Combine(laneDir, "changed/data/original-client/quests/playable.json"));
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

JsonObject J(string s) => JsonNode.Parse(s)!.AsObject();
string Js(object o) => System.Text.Json.JsonSerializer.Serialize(o);
JsonNode Jn(object o) => JsonNode.Parse(Js(o))!;
SkillCatalog Catalog() => JobData.LoadManifest(Path.Combine(project, "data/jobs"));
string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
var seq = 0;
Operation Op() => new("qop-" + ++seq, "owner", "character");
RunService NewService(string save)
{
    var s = new RunService(Catalog(), save);
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    return s;
}
RunService Fresh(string tag, string job = "THM") { var s = NewService(FreshSave(tag)); s.CreateCharacter(Op(), job); return s; }
QuestDef Q(int id) => quests.Find(id)!;
int Report(int id) => Q(id).Steps.Last().TargetNpcs[0];
QuestOutcome Finish(RunService s, int id, int choice = 0) => s.QuestComplete(Op(), id, Report(id), choice);

// ------------------------------------------------------------------------------------------------------ data
Check("catalog_loads_13_playable_quests_with_mapped_counters", () =>
{
    Eq(13, quests.Quests.Count, "quests");
    True(quests.Quests.Values.All(q => q.Steps.SelectMany(s => s.Kills).All(k => Array.IndexOf(QuestCatalog.CounterNames, k.Counter) >= 0)), "counters mapped");
    True(quests.Aliases[65880].Contains(65881) && quests.Aliases[65881].Contains(65880), "alias present");
    True(Q(65881).Steps.Select(s => s.Seq).SequenceEqual([0, 1, 2, 255]), "65881 sequences " + string.Join(",", Q(65881).Steps.Select(s => s.Seq)));
    True(shops.Count > 1000, "shops loaded: " + shops.Count);
});

Check("var_bytes_pack_low_nibble_first", () =>
{
    var p = new QuestProgress { Counters = { ["UI8AL"] = 3, ["UI8AH"] = 2, ["UI8BL"] = 1, ["UI8CH"] = 15 } };
    True(p.VarBytes().SequenceEqual([0x23, 0x01, 0xF0, 0, 0, 0]), string.Join(",", p.VarBytes()));
    var bad = new QuestProgress { Counters = { ["UI8ZZ"] = 1 } };
    try { bad.VarBytes(); throw new Exception("no error"); } catch (InvalidDataException) { }
});

// ------------------------------------------------------------------------------------------------------ accept
Check("accept_start_variant_gives_slot0_seq1_and_refuses_repeat_wrong_npc_level_prerequisite", () =>
{
    var s = Fresh("accept");
    var a = Q(65881);
    var bad = s.QuestAccept(Op(), 65881, a.IssuerNpc + 1); True(!bad.Accepted && bad.Reason == "wrong-npc", "wrong npc " + bad.Reason);
    var ok = s.QuestAccept(Op(), 65881, a.IssuerNpc);
    True(ok.Accepted, "accept " + ok.Reason); Eq(0, ok.Entry!.Slot, "slot"); Eq(1, ok.Entry.Seq, "seq"); Eq(7, ok.Entry.AcceptJob, "THM class job id");
    var again = s.QuestAccept(Op(), 65881, a.IssuerNpc); True(!again.Accepted && again.Reason == "already-active", again.Reason ?? "");
    var pre = s.QuestAccept(Op(), 65882, Q(65882).IssuerNpc); True(!pre.Accepted && pre.Reason == "prerequisite", "prereq " + pre.Reason);
    var lvl = s.QuestAccept(Op(), 66131, Q(66131).IssuerNpc); True(!lvl.Accepted && lvl.Reason is "level" or "prerequisite", "level/prereq " + lvl.Reason);
    var unk = s.QuestAccept(Op(), 1, 1); True(!unk.Accepted && unk.Reason == "unknown-quest", "unknown");
});

Check("start_variant_of_another_class_is_refused", () =>
{
    var s = Fresh("class", "CNJ");
    var r = s.QuestAccept(Op(), 65881, Q(65881).IssuerNpc);
    True(!r.Accepted && r.Reason == "class", "class " + r.Reason);
});

Check("quest_log_full_at_30", () =>
{
    var log = new ClientQuestLog();
    for (var i = 0; i < 30; i++) log.Active[1000 + i] = new QuestProgress { Slot = i };
    var rules = new QuestRules(quests);
    Eq("quest-log-full", rules.AcceptBlock(log, Q(65881), "THM", 1, 7), "full");
});

// ------------------------------------------------------------------------------------------------------ talk, kill, complete
Check("talk_step_advances_only_for_its_npc", () =>
{
    var s = Fresh("talk");
    var q = Q(65881);
    s.QuestAccept(Op(), 65881, q.IssuerNpc);
    var talkStep = q.Steps.First(x => x.Type == "talk" || x.Type == "kill");
    if (talkStep.Type == "talk")
    {
        var wrong = s.QuestTalk(Op(), 65881, 1); True(!wrong.Accepted && wrong.Reason == "wrong-npc", "wrong " + wrong.Reason);
        var ok = s.QuestTalk(Op(), 65881, talkStep.TargetNpcs[0]); True(ok.Accepted, "talk " + ok.Reason); True(ok.Entry!.Seq > talkStep.Seq, "advanced");
    }
    var none = s.QuestTalk(Op(), 65882, 1); True(!none.Accepted && none.Reason == "not-active", "not active");
});

Check("kill_counters_cap_pack_and_advance_then_turn_in_pays_once", () =>
{
    var s = Fresh("kill");
    var q = Q(65881);
    s.QuestAccept(Op(), 65881, q.IssuerNpc);
    var talk = q.Steps.FirstOrDefault(x => x.Type == "talk");
    if (talk is not null) True(s.QuestTalk(Op(), 65881, talk.TargetNpcs[0]).Accepted, "talk step");
    var kill = q.Steps.First(x => x.Type == "kill");
    var snap0 = s.GetQuestSnapshot(Op()); Eq(kill.Seq, snap0.Active.Single().Seq, "at kill seq");
    var first = kill.Kills[0];
    True(s.QuestKill(Op(), first.BNpcNameId).Count == 1, "credited");
    True(s.QuestKill(Op(), 999999).Count == 0, "unrelated monster");
    var e = s.GetQuestSnapshot(Op()).Active.Single();
    Eq(1, e.Counters[first.Counter], "counter 1");
    var early = Finish(s, 65881); True(!early.Accepted && early.Reason == "not-ready", "not ready " + early.Reason);
    foreach (var k in kill.Kills) for (var i = 0; i < k.Qty + 2; i++) s.QuestKill(Op(), k.BNpcNameId);     // 2 extra defeats must not overflow
    var after = s.GetQuestSnapshot(Op()).Active.Single();
    Eq(255, after.Seq, "advanced to report");
    True(after.Counters.Count == 0, "counters reset for the report step");
    var wrong = s.QuestComplete(Op(), 65881, 1, 0); True(!wrong.Accepted && wrong.Reason == "wrong-npc", "wrong npc");
    var gilBefore = s.GetCharacter("owner", "character").Career.Gil;
    var done = Finish(s, 65881);
    True(done.Accepted && done.Cleared && done.CompleteFlag, "complete " + done.Reason);
    True(done.Reward!.Exp > 0, "exp " + done.Reward.Exp);
    True(done.Reward.Items.Any(i => i.ItemId == 4728 && i.Count == 5), "fixed reward items");
    var career = s.GetCharacter("owner", "character").Career;
    True(career.RewardedQuestIds.Contains(65881), "paid marker");
    var snap = s.GetQuestSnapshot(Op());
    True(snap.Completed.Contains(65881) && snap.Active.Count == 0, "log updated");
    var bag = s.GetInventorySnapshot(Op());
    True(bag.Slots.Where(x => x.ItemId == 4728).Sum(x => x.Quantity) == 5, "items in the bag");
    var again = Finish(s, 65881); True(!again.Accepted && again.Reason == "not-active", "no second payment");
    var reaccept = s.QuestAccept(Op(), 65881, q.IssuerNpc); True(!reaccept.Accepted && reaccept.Reason == "already-completed", "no repeat " + reaccept.Reason);
});

Check("alias_variant_satisfies_prerequisite_and_gil_reward_arrives", () =>
{
    var s = Fresh("alias");
    s.QuestGrant(Op(), [65881]);
    var a = s.QuestAccept(Op(), 65882, Q(65882).IssuerNpc);
    True(a.Accepted, "65882 after the start variant: " + a.Reason);
    foreach (var step in Q(65882).Steps.Where(x => x.Type == "kill")) foreach (var k in step.Kills) for (var i = 0; i < k.Qty; i++) s.QuestKill(Op(), k.BNpcNameId);
    var gil0 = s.GetCharacter("owner", "character").Career.Gil;
    var d = Finish(s, 65882);
    True(d.Accepted, "turn in " + d.Reason);
    Eq(gil0 + 115, s.GetCharacter("owner", "character").Career.Gil, "gil +115");
    Eq(115L, d.Reward!.Gil, "reward gil");
});

Check("optional_reward_choice_is_validated_and_granted", () =>
{
    var s = Fresh("choice");
    s.QuestGrant(Op(), Q(66131).Previous.ToList());
    s.GrantCareerExperience(Op(), "THM", 700);
    var a = s.QuestAccept(Op(), 66131, Q(66131).IssuerNpc);
    True(a.Accepted, "accept 66131: " + a.Reason);
    foreach (var st in Q(66131).Steps.Where(x => x.Type == "talk")) s.QuestTalk(Op(), 66131, st.TargetNpcs[0]);
    foreach (var st in Q(66131).Steps.Where(x => x.Type == "kill")) foreach (var k in st.Kills) for (var i = 0; i < k.Qty; i++) s.QuestKill(Op(), k.BNpcNameId);
    var bad = Finish(s, 66131, 99); True(!bad.Accepted && bad.Reason == "bad-reward-choice", "bad choice " + bad.Reason);
    var ok = Finish(s, 66131, 1); True(ok.Accepted, "choice 1 " + ok.Reason);
    var want = Q(66131).Rewards.OptionalItems[1].ItemId;
    True(ok.Reward!.Items.Any(i => i.ItemId == want), "chosen item granted");
    True(!ok.Reward.Items.Any(i => i.ItemId == Q(66131).Rewards.OptionalItems[0].ItemId && i.ItemId != want), "other option not granted");
});

Check("full_bag_refuses_whole_turn_in_and_changes_nothing", () =>
{
    var s = Fresh("full");
    var q = Q(65881);
    s.QuestAccept(Op(), 65881, q.IssuerNpc);
    foreach (var st in q.Steps.Where(x => x.Type == "talk")) s.QuestTalk(Op(), 65881, st.TargetNpcs[0]);
    foreach (var st in q.Steps.Where(x => x.Type == "kill")) foreach (var k in st.Kills) for (var i = 0; i < k.Qty; i++) s.QuestKill(Op(), k.BNpcNameId);
    var filled = 0;
    foreach (var row in cat.Rows.Values.Where(r => !r.IsEquipment && r.Stack > 1 && r.Id > 100 && r.Id != 4728 && r.Id != 2219))
    {
        var g = s.GrantItem(Op(), row.Id, 1);
        if (!g.Result.Accepted) break;
        filled++;
        if (filled > 400) break;
    }
    True(filled >= 140 && filled <= 400, "bags filled with distinct items: " + filled);
    var before = s.GetInventorySnapshot(Op());
    var careerBefore = s.GetCharacter("owner", "character").Career;
    var r = Finish(s, 65881);
    True(!r.Accepted && r.Reason is "reward-bag-full", "refused " + r.Reason);
    var after = s.GetInventorySnapshot(Op());
    Eq(before.Slots.Count, after.Slots.Count, "no slot added");
    True(!s.GetCharacter("owner", "character").Career.RewardedQuestIds.Contains(65881), "not marked paid");
    True(s.GetQuestSnapshot(Op()).Active.Any(a => a.Quest == 65881 && a.Seq == 255), "quest still waiting at the report step");
});

Check("quest_state_persists_across_restart_and_replays_idempotently", () =>
{
    var save = FreshSave("persist");
    var op1 = Op();
    using (var s = NewService(save))
    {
        s.CreateCharacter(Op(), "THM");
        s.QuestAccept(op1, 65881, Q(65881).IssuerNpc);
        var replay = s.QuestAccept(op1, 65881, Q(65881).IssuerNpc);
        True(replay.Accepted && replay.Entry!.Slot == 0, "same operation id replays the first answer");
        s.AetheryteAttune(Op(), 9);
    }
    using var s2 = NewService(save);
    var snap = s2.GetQuestSnapshot(Op());
    True(snap.Active.Single().Quest == 65881 && snap.Attuned.SequenceEqual([9]), "reloaded");
});

Check("attune_is_new_once_and_rejects_bad_ids", () =>
{
    var s = Fresh("attune");
    True(s.AetheryteAttune(Op(), 9).NewlyAttuned, "first");
    var second = s.AetheryteAttune(Op(), 9); True(second.Accepted && !second.NewlyAttuned, "second");
    True(!s.AetheryteAttune(Op(), 0).Accepted, "id 0");
});

Check("quest_changes_are_refused_as_results_during_a_dungeon_run", () =>
{
    var s = Fresh("rungate");
    var build = s.Catalog.Builds.FirstOrDefault(b => b.Id.StartsWith("thm."))?.Id;
    True(build is not null, "a THM build exists");
    s.EnterRun(Op(), new DungeonDefinition("lane-test", 1, ["boss"]), build!, 7);
    var host = new QuestHost(s, _ => Op(), _ => { });
    var r = Jn(host.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":1,\"op\":\"accept\",\"questId\":65881,\"npc\":{Q(65881).IssuerNpc}}}"))!);
    True(!(bool)r["accepted"]! && (string?)r["reason"] == "career-change-during-run", "got " + r);
    True(!(bool)Jn(host.Handle(J("{\"type\":\"shop-op\",\"ctx\":2,\"op\":\"buy\",\"shopId\":262144,\"index\":0,\"qty\":1}"))!)["accepted"]!, "shop refused too");
});

Check("reward_choice_accepts_index_or_item_id", () =>
{
    var s = Fresh("choiceid");
    s.QuestGrant(Op(), Q(66131).Previous.ToList());
    s.GrantCareerExperience(Op(), "THM", 700);
    True(s.QuestAccept(Op(), 66131, Q(66131).IssuerNpc).Accepted, "accept");
    foreach (var st in Q(66131).Steps.Where(x => x.Type == "talk")) s.QuestTalk(Op(), 66131, st.TargetNpcs[0]);
    var want = Q(66131).Rewards.OptionalItems[2].ItemId;
    var ok = Finish(s, 66131, want);   // the chosen ITEM ID instead of an index
    True(ok.Accepted && ok.Reward!.Items.Any(i => i.ItemId == want), "item id accepted: " + ok.Reason);
});

Check("host_never_leaves_a_request_unanswered", () =>
{
    var s = Fresh("hostbad");
    var host = new QuestHost(s, _ => Op(), _ => { });
    var bad = Jn(host.Handle(J("{\"type\":\"quest-op\",\"ctx\":11,\"op\":\"accept\",\"questId\":\"abc\",\"npc\":1}"))!);
    True(!(bool)bad["accepted"]! && (string?)bad["reason"] == "internal-error" && (long)bad["ctx"]! == 11, "non-rules exception is still an answer: " + bad);
    var na = Jn(QuestHost.NotAttached(J("{\"type\":\"shop-op\",\"ctx\":12,\"op\":\"buy\",\"shopId\":5,\"index\":0,\"qty\":1}"))!);
    True(!(bool)na["accepted"]! && (string?)na["type"] == "shop-result" && (string?)na["reason"] == "quests-not-attached" && (long)na["ctx"]! == 12, "not attached answer");
    Eq("quest-state", (string?)Jn(QuestHost.EmptyState())["type"], "empty state");
});

// ------------------------------------------------------------------------------------------------------ shops
(int shop, int index, ShopLine line) PickShop()
{
    var id = 0; ShopLine? l = null; var idx = 0;
    foreach (var sid in new[] { 262144, 262145, 262146, 262147, 262148, 262149 })
        if (shops.Find(sid) is { } sd && sd.Items.Count > 0) { id = sid; l = sd.Items[0]; idx = 0; break; }
    if (l is null) throw new Exception("no shop found");
    return (id, idx, l);
}
Check("shop_buy_charges_gil_adds_item_refuses_poor_and_is_idempotent", () =>
{
    var s = Fresh("buy");
    var (shop, index, line) = PickShop();
    var poor = s.ShopBuy(Op(), shop, index, 1); True(!poor.Accepted && poor.Reason == "not-enough-gil", "poor " + poor.Reason);
    s.ChangeGil(Op(), 5000);
    var buy = Op();
    var r = s.ShopBuy(buy, shop, index, 2);
    True(r.Accepted, "buy " + r.Reason); Eq((long)line.Price * 2, r.Total, "total");
    var replay = s.ShopBuy(buy, shop, index, 2); Eq(r.GilAfter, replay.GilAfter, "replay gives the same gil");
    Eq(5000L - line.Price * 2, s.GetCharacter("owner", "character").Career.Gil, "charged once");
    True(s.GetInventorySnapshot(Op()).Slots.Where(x => x.ItemId == line.Item).Sum(x => x.Quantity) >= 2, "item in the bag");
    True(!s.ShopBuy(Op(), shop, 999999, 1).Accepted, "bad index");
    True(!s.ShopBuy(Op(), 1, 0, 1).Accepted, "unknown shop");
    True(!s.ShopBuy(Op(), shop, index, 0).Accepted, "quantity 0");
});

Check("shop_sell_pays_items_sell_price_and_removes_the_stack", () =>
{
    var s = Fresh("sell");
    var (shop, index, line) = PickShop();
    s.ChangeGil(Op(), 5000);
    s.ShopBuy(Op(), shop, index, 3);
    var snap = s.GetInventorySnapshot(Op());
    var slot = snap.Slots.First(x => x.ItemId == line.Item && InvContainers.IsBag(x.Container));
    var sellIndex = slot.Container * InvContainers.BagSize + slot.Slot;
    var gil = s.GetCharacter("owner", "character").Career.Gil;
    var unit = shops.SellPrice(line.Item);
    var r = s.ShopSell(Op(), shop, sellIndex, 1);
    if (unit is null or <= 0) { True(!r.Accepted && r.Reason == "no-sell-price", "no price " + r.Reason); return; }
    True(r.Accepted, "sell " + r.Reason); Eq(gil + unit.Value, r.GilAfter, "gil");
    var empty = s.ShopSell(Op(), shop, 139, 1); True(!empty.Accepted && empty.Reason == "empty-slot", "empty " + empty.Reason);
    var over = s.ShopSell(Op(), shop, sellIndex, 99); True(!over.Accepted && over.Reason == "bad-quantity", "over " + over.Reason);
});

// ------------------------------------------------------------------------------------------------------ host messages
Check("host_json_contract_accept_kill_update_complete_reward_loot", () =>
{
    var s = Fresh("host");
    var said = new List<string>();
    var host = new QuestHost(s, _ => Op(), said.Add);
    var sync = Jn(host.Sync()); Eq("quest-state", (string?)sync["type"], "sync type"); Eq(0, sync["active"]!.AsArray().Count, "no active");
    var q = Q(65881);
    var acc = Jn(host.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":7,\"op\":\"accept\",\"questId\":65881,\"npc\":{q.IssuerNpc}}}"))!);
    Eq("quest-result", (string?)acc["type"], "type"); Eq(7L, (long)acc["ctx"]!, "ctx echoed"); True((bool)acc["accepted"]!, "accepted");
    Eq(6, acc["entry"]!["vars"]!.AsArray().Count, "6 var bytes"); Eq(1, (int)acc["entry"]!["seq"]!, "seq");
    var refuse = Jn(host.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":8,\"op\":\"accept\",\"questId\":65881,\"npc\":{q.IssuerNpc}}}"))!);
    True(!(bool)refuse["accepted"]! && (string?)refuse["reason"] == "already-active", "refusal is a result");
    foreach (var st in q.Steps.Where(x => x.Type == "talk")) host.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":9,\"op\":\"talk\",\"questId\":65881,\"npc\":{st.TargetNpcs[0]}}}"));
    var kill = q.Steps.First(x => x.Type == "kill").Kills[0];
    var u1 = host.OnEnemyDefeated(kill.BNpcNameId, "kill-1"); Eq(1, u1.Count, "one update");
    Eq("quest-update", (string?)Jn(u1[0])["type"], "update type");
    Eq(0, host.OnEnemyDefeated(kill.BNpcNameId, "kill-1").Count, "same kill key counts once");
    Eq(0, host.OnEnemyDefeated(424242, "kill-2").Count, "no quest wants it");
    foreach (var st in q.Steps.Where(x => x.Type == "kill")) foreach (var k in st.Kills) for (var i = 0; i < k.Qty + 1; i++) host.OnEnemyDefeated(k.BNpcNameId, $"k-{k.BNpcNameId}-{i}");
    var done = Jn(host.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":10,\"op\":\"complete\",\"questId\":65881,\"npc\":{Report(65881)},\"choice\":0}}"))!);
    True((bool)done["accepted"]! && (bool)done["cleared"]! && (bool)done["completeFlag"]!, "complete " + done);
    var loot = done["reward"]!["loot"]!; Eq("inv-loot", (string?)loot["type"], "loot message"); Eq("quest", (string?)loot["source"], "source");
    True(loot["changed"]!.AsArray().Count >= 1 && loot["drops"]!.AsArray().Count >= 1, "slots and drops present");
    var st2 = Jn(host.Sync()); True(st2["completed"]!.AsArray().Any(x => (int)x! == 65881), "completed listed");
});
Check("host_shop_and_aetheryte_messages", () =>
{
    var s = Fresh("hostshop");
    var host = new QuestHost(s, _ => Op(), _ => { });
    var (shop, index, line) = PickShop();
    s.ChangeGil(Op(), 3000);
    var buy = Jn(host.Handle(J($"{{\"type\":\"shop-op\",\"ctx\":3,\"op\":\"buy\",\"shopId\":{shop},\"index\":{index},\"qty\":1}}"))!);
    Eq("shop-result", (string?)buy["type"], "type"); True((bool)buy["accepted"]!, "buy"); Eq(line.Item, (int)buy["item"]!, "item"); Eq((long)line.Price, (long)buy["total"]!, "total");
    True(buy["changed"]!.AsArray().Count >= 1, "slots");
    var poor = Jn(host.Handle(J($"{{\"type\":\"shop-op\",\"ctx\":4,\"op\":\"buy\",\"shopId\":{shop},\"index\":{index},\"qty\":99}}"))!);
    True(!(bool)poor["accepted"]!, "poor refused as result");
    var at = Jn(host.Handle(J("{\"type\":\"aetheryte-op\",\"ctx\":5,\"op\":\"attune\",\"id\":33}"))!);
    True((bool)at["accepted"]! && (bool)at["newlyAttuned"]!, "attune");
    True(host.Handle(J("{\"type\":\"nonsense\"}")) is null, "unknown type -> null");
    var grant = Jn(host.Handle(J("{\"type\":\"quest-grant\",\"quests\":[65881]}"))!);
    True(grant["completed"]!.AsArray().Any(x => (int)x! == 65881), "grant aid");
});

Console.WriteLine($"QUEST CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string relative)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, relative))) return d.FullName;
    throw new Exception("project root not found from " + Directory.GetCurrentDirectory());
}
static string FindUpDir(string name)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (d.Name == name) return d.FullName;
    throw new Exception("no '" + name + "' directory above " + Directory.GetCurrentDirectory());
}
