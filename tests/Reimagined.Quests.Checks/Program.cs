// Engineering checks for the quest log, aetheryte attunement and shops (ClientQuests.cs, RunService.Quests.cs, ShopCatalog.cs, QuestHost.cs).
// They read the project data (read-only) and write saves only under a directory named lane-events/.../tmp (or REIMAGINED_QUESTS_TMP).
// Nothing here was run in the original client.
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = FindUp("docs/MASTER-SPEC-V3.1.md");
// E13 (live tree): the lane folder is only looked up when REIMAGINED_QUESTS_TMP is not given (work/e13/run-suites.sh gives it)
var laneDir = Environment.GetEnvironmentVariable("REIMAGINED_QUESTS_TMP") is null ? FindUpDir("lane-events") : "";
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_QUESTS_TMP") ?? Path.Combine(laneDir, "build/tmp");
if (!tmpRoot.Replace('\\', '/').Contains("lane-events/")) { Console.WriteLine("refusing to write outside lane-events: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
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

Check("gil_shop_weapons_match_inventory_and_keep_existing_rules", () =>
{
    var skills=JobData.LoadManifest(Path.Combine(project,"data/jobs"));
    var before=skills.NativeItems.ToArray();
    var count=shops.RegisterWeapons(cat,skills);
    True(count>0);
    Eq(0,shops.RegisterWeapons(cat,skills));
    Eq(before.Length+count,skills.NativeItems.Count);
    True(skills.NativeItems.Take(before.Length).SequenceEqual(before));
    foreach(var added in skills.NativeItems.Skip(before.Length))
    {
        var item=cat.Find(added.SourceItemId)!;
        True(item.Slots.SequenceEqual(new[]{0}) && item.LevelEquip<=50 && !added.Hq);
        True(added.AllowedJobs.Count>0 && added.AllowedJobs.All(j=>cat.UsableBy(item,j)));
        Eq(Math.Max(item.Phys,item.Mag),added.AsEquipment().WeaponPower);
        Eq(added.Id,LegacyItemIds.ToRulesId(item.Id,skills.NativeItems,[]));
    }
    foreach(var (line,id,job,other) in new[]{(1,1781,"MRD","ACN"),(13,2169,"ACN","MRD")})
    {
        Eq(id,shops.Find(262286)!.Items[line].Item);
        var w=skills.NativeItems.Single(n=>n.Id=="item."+id).AsEquipment();
        True(w.SupportsJob(job) && !w.SupportsJob(other));
        Eq(38,w.WeaponPower);
        Eq(38,w.RequiredLevel);
    }
    Console.WriteLine($"Verified {count} additional shop weapons");
});

Check("field_weapon_unmapped_requires_a_usable_equipped_main_hand_without_mutation", () =>
{
    var skills = Catalog();
    shops.RegisterWeapons(cat, skills);
    True(!skills.NativeItems.Any(n => n.SourceItemId == 2128), "non-shop staff must exercise fallback");
    using var rules = new RunService(skills, FreshSave("field-weapon"));
    rules.AttachItems(cat, starters);
    var inventory = new ClientInventory();
    var career = new Career { SelectedJobId = "THM", ClientInventory = inventory };
    var staff = new ItemStack { ItemId = 2128 };
    void Verify(int power, string label, string job = "THM", int level = 43)
    {
        var before = Js(new { career.Equipment, career.OwnedEquipment, career.PreferredWeapons, career.ClientInventory });
        Eq(power, rules.EquippedFieldWeaponPower(career, job, level), label);
        Eq(before, Js(new { career.Equipment, career.OwnedEquipment, career.PreferredWeapons, career.ClientInventory }), "unchanged " + label);
    }
    Verify(0, "empty main hand");
    inventory.Set(0, 0, staff);
    Verify(0, "backpack only");
    inventory.Set(0, 0, null);
    inventory.Set(InvContainers.Equipped, 0, staff);
    Verify(47, "equipped level 43 THM");
    Verify(0, "mismatched active job", job: "GLA");
    career.SelectedJobId = "GLA";
    Verify(0, "wrong class", job: "GLA");
    career.SelectedJobId = "THM";
    Verify(0, "below equip level", level: 40);
    staff.Condition = 0;
    Verify(0, "broken");
    staff.Condition = 30000;
    inventory.Set(InvContainers.Equipped, 1, new ItemStack { ItemId = 1 });
    Verify(0, "two-handed conflict");
    inventory.Set(InvContainers.Equipped, 1, null);
    career.Equipment["weapon"] = "starter.thm.staff";
    Verify(0, "legacy mapping takes precedence");
});

Check("doh_class_ids_and_category_filters_are_opt_in_and_match_the_local_sheet", () =>
{
    var saved = Environment.GetEnvironmentVariable("OF_DOH");
    try
    {
        Environment.SetEnvironmentVariable("OF_DOH", null);
        var ids = QuestCatalog.ClassJobIds;
        var categories = QuestRules.CategoryJobs;
        var rows = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/systems/doh-stage1/stage1.json")))!["classes"]!.AsArray();
        Eq(11, rows.Count);
        Environment.SetEnvironmentVariable("OF_DOH", "1");
        Eq(ids.Count + 11, QuestCatalog.ClassJobIds.Count);
        Eq(categories.Count + 11, QuestRules.CategoryJobs.Count);
        foreach (var row in rows)
        {
            var abbr = (string)row!["abbr"]!;
            True(!ids.ContainsKey(abbr));
            Eq((int)row["classJob"]!, QuestCatalog.ClassJobIds[abbr]);
            foreach (var entry in row["ownCategories"]!.AsArray())
            {
                var name = (string)entry!["name"]!;
                True(!categories.ContainsKey(name));
                True(QuestRules.CategoryJobs[name].SequenceEqual(new[] { abbr }));
            }
        }
        True(ids.All(p => QuestCatalog.ClassJobIds[p.Key] == p.Value));
        True(categories.All(p => QuestRules.CategoryJobs[p.Key].SequenceEqual(p.Value)));
        Environment.SetEnvironmentVariable("OF_DOH", "0");
        True(ReferenceEquals(ids, QuestCatalog.ClassJobIds) && ReferenceEquals(categories, QuestRules.CategoryJobs));
    }
    finally { Environment.SetEnvironmentVariable("OF_DOH", saved); }
});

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
Check("catalog_loads_32_playable_quests_with_mapped_counters", () =>   // E15: lane-scenes schema 2 (13 + 5); E19: + 65719 guild join, 65880 join variant; E20: + 4 from lane-batch2-prep; E21: + 8 class-guild joins
{
    Eq(189, quests.Quests.Count, "quests");   // E28 build-1: + 66284 橋上的證言 (msq-b lane, capability quest-var-sync); E28 build-2: + 66086 大霸王樹下 (gap-data-1, QB37)
    // E24 IC-QGEN-1: playable.json generated for 2.0 MSQ + Lv1-50 class quests (32 -> 123); E25-C: + 41 (R0: front-served capabilities only); E25-D: + 0 (every newly data-complete quest needs an unserved capability)
    True(Q(65719).Steps.Count == 1 && Q(65719).Steps[0].Type == "guild-join-dialogue" && Q(65719).StartClassJobId == 0, "65719 single guild-join step, no start-class restriction");
    True(Q(65880).Previous.SequenceEqual([65719]), "65880 needs 65719");
    True(quests.Quests.Values.All(q => q.Steps.SelectMany(s => s.Kills).All(k => k.IsEventEnemy || Array.IndexOf(QuestCatalog.CounterNames, k.Counter) >= 0)), "counters mapped");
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

Check("e16_hand_over_step_advances_deliver_item_acknowledges_report_and_is_opt_in_on_the_host", () =>
{
    var rules = new QuestRules(quests);
    var q = Q(65839);                                       // 預約的禮品: seq 1 deliver-item (1001455), seq 255 report with a hand-over (1001541)
    var log = new ClientQuestLog();
    rules.Accept(log, q, 7);
    var deliver = q.Step(log.Active[65839].Seq)!; Eq("deliver-item", deliver.Type, "step after accept");
    var talk = rules.Talk(log, q, deliver.TargetNpcs[0]); True(!talk.Ok && talk.Reason == "not-a-talk-step", "a talk does not do a hand-over");
    var wrong = rules.HandOver(log, q, 1); True(!wrong.Ok && wrong.Reason == "wrong-npc", "wrong npc");
    var ok = rules.HandOver(log, q, deliver.TargetNpcs[0]); True(ok.Ok && ok.Entry!.Seq == 255, "deliver-item advances to the report step");
    var rep = rules.HandOver(log, q, q.Step(255)!.TargetNpcs[0]); True(rep.Ok && rep.Entry!.Seq == 255, "report hand-over acknowledged, no change");
    True(rules.CompleteBlock(log, q, q.Step(255)!.TargetNpcs[0]) is null, "complete is possible after it");
    True(!rules.HandOver(new ClientQuestLog(), q, 1).Ok, "not active");
    var s = Fresh("handover"); var host = new QuestHost(s, _ => Op(), _ => { });
    var off = Jn(host.Handle(J("{\"type\":\"quest-op\",\"ctx\":1,\"op\":\"hand-over\",\"questId\":65839,\"npc\":1001455}"))!);
    Eq("hand-over-disabled", (string?)off["reason"], "default: refused (opt-in OF_QUEST_ALLOW_HANDOVER=1)");
    Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER", "1");
    try
    {
        var on = Jn(host.Handle(J("{\"type\":\"quest-op\",\"ctx\":2,\"op\":\"hand-over\",\"questId\":65839,\"npc\":1001455}"))!);
        Eq("not-active", (string?)on["reason"], "opt-in: the rules op runs (quest not accepted here)");
    }
    finally { Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER", null); }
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

Check("e19_guild_join_completes_without_reward_then_join_variant_and_alias_guard", () =>
{
    var s = Fresh("guild", "CNJ");     // any class: the guild dialogue is not a start-class quest
    var g = Q(65719);
    var acc = s.QuestAccept(Op(), 65719, g.IssuerNpc); True(!acc.Accepted && acc.Reason == "guild-join-completes-directly", "accept refused " + acc.Reason);
    var wrong = s.QuestComplete(Op(), 65719, g.IssuerNpc + 1, 0); True(!wrong.Accepted && wrong.Reason == "wrong-npc", "wrong npc " + wrong.Reason);
    var gil0 = s.GetCharacter("owner", "character").Career.Gil;
    var done = s.QuestComplete(Op(), 65719, g.IssuerNpc, 0);
    True(done.Accepted && done.CompleteFlag && !done.Cleared && done.Entry is null && done.Reward is null, "guild join " + done.Reason);
    Eq(gil0, s.GetCharacter("owner", "character").Career.Gil, "no gil");
    // E21 original-front-guild-unlock-v1: 65719 Quest.ClassJobUnlock 7 admits THM; the current class stays CNJ
    var cj = s.GetCharacter("owner", "character").Career;
    True(cj.UnlockedJobs.Contains("THM") && cj.Progress.ContainsKey("THM") && cj.SelectedJobId == "CNJ", "guild join unlocks THM, class unchanged: " + string.Join(",", cj.UnlockedJobs) + " sel " + cj.SelectedJobId);
    Eq(7, g.ClassJobUnlock, "65719 ClassJobUnlock");
    foreach (var (qid, cls) in new[] { (65987, 26), (65717, 5), (65718, 6), (65713, 1), (65716, 4), (65715, 3), (65714, 2), (65637, 29) })
        Eq(cls, Q(qid).ClassJobUnlock, $"{qid} ClassJobUnlock");
    var snap = s.GetQuestSnapshot(Op()); True(snap.Completed.Contains(65719) && snap.Active.Count == 0, "completed, never active");
    var again = s.QuestComplete(Op(), 65719, g.IssuerNpc, 0); True(!again.Accepted && again.Reason == "already-completed", "twice " + again.Reason);
    var v = s.QuestAccept(Op(), 65880, Q(65880).IssuerNpc); True(v.Accepted, "65880 after 65719: " + v.Reason);
    var host = new QuestHost(s, _ => Op(), _ => { });
    var r = Jn(host.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":3,\"op\":\"complete\",\"questId\":65719,\"npc\":{g.IssuerNpc}}}"))!);
    True(!(bool)r["accepted"]!, "host: second join refused as a result");
    var t = Fresh("guild-thm");
    True(t.QuestAccept(Op(), 65881, Q(65881).IssuerNpc).Accepted, "THM start variant");
    t.QuestComplete(Op(), 65719, g.IssuerNpc, 0);
    var sib = t.QuestAccept(Op(), 65880, Q(65880).IssuerNpc); True(!sib.Accepted && sib.Reason == "alias-taken", "alias guard " + sib.Reason);
    var hj = new QuestHost(Fresh("guild-host"), _ => Op(), _ => { });
    var hr = Jn(hj.Handle(J($"{{\"type\":\"quest-op\",\"ctx\":4,\"op\":\"complete\",\"questId\":65719,\"npc\":{g.IssuerNpc},\"choice\":0}}"))!);
    True((bool)hr["accepted"]! && (bool)hr["completeFlag"]! && !(bool)hr["cleared"]! && hr["entry"] is null && hr["reward"] is null, "host join answer " + hr.ToJsonString());
    // the join variant to its end: 65880 has only seq 0 (accept) and 255 (report at 1001709 可可比格), rewards 2055 + 2219 (client-sheet)
    Eq(255, s.GetQuestSnapshot(Op()).Active.Single(x => x.Quest == 65880).Seq, "65880 goes straight to the report step");
    var fin = Finish(s, 65880);
    True(fin.Accepted && fin.Cleared && fin.CompleteFlag, "65880 turn-in " + fin.Reason);
    True(fin.Reward!.Items.Any(i => i.ItemId == 2055) && fin.Reward.Items.Any(i => i.ItemId == 2219) && fin.Reward.Exp > 0, "65880 rewards " + string.Join(",", fin.Reward.Items.Select(i => i.ItemId)));
    True(!s.QuestAccept(Op(), 65881, Q(65881).IssuerNpc).Accepted, "65881 closed after 65880");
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
    var bought = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == line.Item && InvContainers.IsBag(x.Container));
    if (shops.SellPrice(line.Item) is null or <= 0)
    { var np = s.ShopSell(Op(), shop, bought.Container, bought.Slot); True(!np.Accepted && np.Reason == "no-sell-price", "no price " + np.Reason); }
    // E19: sell names (container, slot) and sells the whole stack (the window sends no quantity, INFERRED); a stackable item with a sell price
    var stackable = cat.Rows.Values.First(r => !r.IsEquipment && r.Stack >= 3 && !r.Untradable && r.Id > 100 && shops.SellPrice(r.Id) is > 0);
    True(s.GrantItem(Op(), stackable.Id, 3).Result.Accepted, "grant stackable");
    var slot = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == stackable.Id && InvContainers.IsBag(x.Container));
    var gil = s.GetCharacter("owner", "character").Career.Gil;
    var unit = shops.SellPrice(stackable.Id)!.Value;
    var r = s.ShopSell(Op(), shop, slot.Container, slot.Slot);
    True(r.Accepted && r.Item == stackable.Id, "sell " + r.Reason); Eq(3, r.Qty, "whole stack"); Eq(gil + unit * 3, r.GilAfter, "gil");
    True(s.GetInventorySnapshot(Op()).Slots.All(x => !(x.Container == slot.Container && x.Slot == slot.Slot)), "slot emptied");
    var again = s.ShopSell(Op(), shop, slot.Container, slot.Slot); True(!again.Accepted && again.Reason == "empty-slot", "empty " + again.Reason);
    var empty = s.ShopSell(Op(), shop, 3, 34); True(!empty.Accepted && empty.Reason == "empty-slot", "empty " + empty.Reason);
    var eq = s.ShopSell(Op(), shop, InvContainers.Equipped, 0); True(!eq.Accepted && eq.Reason == "bad-container", "equipped " + eq.Reason);
    True(s.ShopSell(Op(), shop, InvContainers.Gil, 0).Reason == "bad-container", "gil container");
    True(s.ShopSell(Op(), shop, 4, 0).Reason == "bad-container", "container 4");
    True(s.ShopSell(Op(), shop, 0, 35).Reason == "bad-slot", "slot past the bag");
    True(s.ShopSell(Op(), shop, 3500, 49).Reason == "empty-slot", "armoury main hand accepted as a container (slot empty)");
});

Check("buyback_publishes_only_committed_changes_and_never_replays_session_edits", () =>
{
    var path = FreshSave("buyback-commit");
    using var service = NewService(path);
    service.CreateCharacter(Op(), "THM");
    var (shop, _, _) = PickShop();
    var item = cat.Rows.Values.First(r => !r.IsEquipment && r.Stack >= 3 && !r.Untradable && r.Id > 100 && shops.SellPrice(r.Id) is > 0);
    True(service.GrantItem(Op(), item.Id, 3).Result.Accepted, "grant");
    var start = service.GetInventorySnapshot(Op());
    var slot = start.Slots.First(x => x.ItemId == item.Id && InvContainers.IsBag(x.Container));
    var sale = Op();
    var purchase = Op();
    ShopOutcome Sell() => service.ShopSell(sale, shop, slot.Container, slot.Slot);
    ShopOutcome Buy() => service.ShopBuyback(purchase, shop, 0, validateShop: true);

    void FailedWrite(Func<ShopOutcome> action)
    {
        // Windows file sharing lets the operation load the synthetic file but prevents replacement.
        if (!OperatingSystem.IsWindows()) return;
        var original = File.ReadAllBytes(path);
        var rows = service.Buyback("character");
        using (File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            try { action(); throw new Exception("expected blocked replacement"); }
            catch (IOException ex) when ((ex.HResult & 0xffff) == 32) { }
        }
        True(original.SequenceEqual(File.ReadAllBytes(path)), "file changed on failed commit");
        True(rows.SequenceEqual(service.Buyback("character")), "session rows changed on failed commit");
    }

    FailedWrite(Sell);
    True(Sell().Accepted && Sell().Accepted, "sell and retry");
    Eq(1, service.Buyback("character").Count, "sale creates one row");
    FailedWrite(Buy);
    True(Buy().Accepted && Buy().Accepted, "buy and retry");
    True(Sell().Accepted, "replay prior sale receipt after repurchase");
    Eq(0, service.Buyback("character").Count, "old sale does not recreate row");
    var end = service.GetInventorySnapshot(Op());
    Eq(start.Gil, end.Gil, "net balance");
    Eq(start.Slots.Where(x => x.ItemId == item.Id).Sum(x => x.Quantity),
       end.Slots.Where(x => x.ItemId == item.Id).Sum(x => x.Quantity), "net quantity");
});

Check("buyback_deferred_concurrent_retries_and_purchase_competition", () =>
{
    var path = FreshSave("buyback-parallel");
    var (shop, _, _) = PickShop();
    var item = cat.Rows.Values.First(r => !r.IsEquipment && r.Stack >= 3 && !r.Untradable && r.Id > 100 && shops.SellPrice(r.Id) is > 0);
    InventorySnapshot start;
    using (var service = new RunService(Catalog(), path, saveMode: SaveMode.Deferred))
    {
        service.AttachItems(cat, starters);
        service.AttachQuests(quests, shops);
        service.CreateCharacter(Op(), "THM");
        True(service.GrantItem(Op(), item.Id, 3).Result.Accepted, "grant");
        start = service.GetInventorySnapshot(Op());
        var slot = start.Slots.First(x => x.ItemId == item.Id && InvContainers.IsBag(x.Container));
        var sale = Op();
        var retries = Enumerable.Range(0, 4).Select(_ => Task.Run(() =>
            service.ShopSell(sale, shop, slot.Container, slot.Slot))).ToArray();
        True(Task.WhenAll(retries).WaitAsync(TimeSpan.FromSeconds(10)).GetAwaiter().GetResult().All(x => x.Accepted), "sale retries");
        var published = service.Buyback("character");
        Eq(1, published.Count, "one published sale");
        var requests = Enumerable.Range(0, 4).Select(_ => Op()).ToArray();
        var outcomes = Task.WhenAll(requests.Select(op => Task.Run(() =>
            service.ShopBuyback(op, shop, 0)))).WaitAsync(TimeSpan.FromSeconds(10)).GetAwaiter().GetResult();
        Eq(1, outcomes.Count(x => x.Accepted), "one successful buy");
        Eq(3, outcomes.Count(x => !x.Accepted && x.Reason == "bad-index"), "stale rows");
        Eq(1, published.Count, "previous snapshot remains stable");
        Eq(0, service.Buyback("character").Count, "no rows left");
        service.WhenDurable(service.Revision).WaitAsync(TimeSpan.FromSeconds(10)).GetAwaiter().GetResult();
    }
    using var reopened = NewService(path);
    var end = reopened.GetInventorySnapshot(Op());
    Eq(start.Gil, end.Gil, "balance after reload");
    Eq(start.Slots.Where(x => x.ItemId == item.Id).Sum(x => x.Quantity),
       end.Slots.Where(x => x.ItemId == item.Id).Sum(x => x.Quantity), "quantity after reload");
});

Check("e20_shop_buyback_at_the_sold_price_newest_first_and_cleared_with_the_area", () =>
{
    var s = Fresh("buyback");
    var (shop, _, _) = PickShop();
    var stackable = cat.Rows.Values.First(r => !r.IsEquipment && r.Stack >= 3 && !r.Untradable && r.Id > 100 && shops.SellPrice(r.Id) is > 0);
    True(s.GrantItem(Op(), stackable.Id, 3).Result.Accepted, "grant stackable");
    var slot = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == stackable.Id && InvContainers.IsBag(x.Container));
    var unit = shops.SellPrice(stackable.Id)!.Value;
    var sold = s.ShopSell(Op(), shop, slot.Container, slot.Slot); True(sold.Accepted, "sell " + sold.Reason);
    var list = s.Buyback("character"); Eq(1, list.Count, "one line"); Eq(stackable.Id, list[0].Item, "item"); Eq(3, list[0].Qty, "qty"); Eq((long)unit, list[0].UnitPrice, "unit");
    True(s.ShopBuyback(Op(), shop, 5).Reason == "bad-index", "bad index");
    var gil = s.GetCharacter("owner", "character").Career.Gil;
    Eq("bad-index", s.ShopBuyback(Op(), -1, 5).Reason, "default uses legacy index check");
    Eq("unknown-shop", s.ShopBuyback(Op(), -1, 0, validateShop: true).Reason, "enabled validates shop");
    Eq(gil, s.GetCharacter("owner", "character").Career.Gil, "refusal preserves gil");
    Eq(1, s.Buyback("character").Count, "refusal preserves row");
    var back = s.ShopBuyback(Op(), shop, 0, validateShop: true);
    True(back.Accepted, "buyback " + back.Reason); Eq(gil - unit * 3, back.GilAfter, "paid the sold price"); Eq(0, s.Buyback("character").Count, "line removed");
    True(s.GetInventorySnapshot(Op()).Slots.Where(x => x.ItemId == stackable.Id).Sum(x => x.Quantity) == 3, "stack back");
    s.ShopSell(Op(), shop, s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == stackable.Id && InvContainers.IsBag(x.Container)).Container,
        s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == stackable.Id && InvContainers.IsBag(x.Container)).Slot);
    Eq(1, s.Buyback("character").Count, "sold again"); s.ClearBuyback("character"); Eq(0, s.Buyback("character").Count, "area change clears");
});

Check("e19_shop_sell_from_the_armoury", () =>
{
    // E19: the owner's measured failure was [2, 3500, 17] (armoury main hand). Seed a sellable main-hand weapon into 3500 and sell it from there.
    var s = Fresh("sell-armoury");
    var (shop, _, _) = PickShop();
    var weapon = cat.Rows.Values.First(r => r.Slots.Contains(0) && !r.Untradable && r.Stack == 1 && shops.SellPrice(r.Id) is > 0);
    var g = s.GrantItem(Op(), weapon.Id, 1); True(g.Result.Accepted, "grant " + g.Result.Reason);
    var at = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == weapon.Id && x.Container != InvContainers.Equipped);
    if (at.Container != 3500)
    {
        var mv = s.InventoryOperate(Op(), new InventoryRequest("move", at.Container, at.Slot, 1, weapon.Id, 3500, 17, 0, 0));
        True(mv.Result.Accepted, "move to 3500/17 " + mv.Result.Reason);
        at = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == weapon.Id && x.Container == 3500);
    }
    Eq(3500, at.Container, "weapon in the armoury main hand");
    var gil = s.GetCharacter("owner", "character").Career.Gil;
    var r = s.ShopSell(Op(), shop, 3500, at.Slot);
    True(r.Accepted && r.Item == weapon.Id && r.Qty == 1, "armoury sell " + r.Reason);
    Eq(gil + shops.SellPrice(weapon.Id)!.Value, r.GilAfter, "armoury sell gil");
    True(r.Changed.Any(c => c.Container == 3500 && c.Slot == at.Slot && c.ItemId == 0), "armoury slot change reported empty");
    var eq = s.GetInventorySnapshot(Op()).Slots.FirstOrDefault(x => x.Container == InvContainers.Equipped);
    if (eq is not null) { var e = s.ShopSell(Op(), shop, InvContainers.Equipped, eq.Slot); True(!e.Accepted && e.Reason == "bad-container", "equipped item never sold " + e.Reason); }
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
    var bought = s.GetInventorySnapshot(Op()).Slots.First(x => x.ItemId == line.Item && InvContainers.IsBag(x.Container));
    var sell = Jn(host.Handle(J($"{{\"type\":\"shop-op\",\"ctx\":6,\"op\":\"sell\",\"shopId\":{shop},\"container\":{bought.Container},\"slot\":{bought.Slot},\"qty\":0}}"))!);
    Eq("shop-result", (string?)sell["type"], "sell type"); Eq(6L, (long)sell["ctx"]!, "sell ctx");
    if (shops.SellPrice(line.Item) is > 0) { True((bool)sell["accepted"]! && (int)sell["item"]! == line.Item && (int)sell["qty"]! == bought.Quantity, "host sell " + sell.ToJsonString()); }
    else True(!(bool)sell["accepted"]!, "host sell without price refused");
    var at = Jn(host.Handle(J("{\"type\":\"aetheryte-op\",\"ctx\":5,\"op\":\"attune\",\"id\":33}"))!);
    True((bool)at["accepted"]! && (bool)at["newlyAttuned"]!, "attune");
    True(host.Handle(J("{\"type\":\"nonsense\"}")) is null, "unknown type -> null");
    var grant = Jn(host.Handle(J("{\"type\":\"quest-grant\",\"quests\":[65881]}"))!);
    True(grant["completed"]!.AsArray().Any(x => (int)x! == 65881), "grant aid");
});

Check("e21_quest_exp_original_formula_matches_published_rewards", () =>
{
    // original-front-quest-exp-v1: floor(ExpFactor x ScaledQuestXP x QuestExpModifier / 100) (TC ParamGrow cols 6/14). Published rewards
    // (consolegameswiki, read 2026-12-08): 65564 前往烤餅練兵所 (To the Bannock, Lv4) 1,040 EXP; 66057 逃離中央堡 (Escape from Castrum Centri, Lv46) 25,300 EXP.
    var qx = quests.QuestExp ?? throw new Exception("quest-exp.json not loaded");
    True(qx.Original(400, 4) == 1040, $"Lv4 x400 -> {qx.Original(400, 4)}, published 1040");
    True(qx.Original(400, 46) == 25300, $"Lv46 x400 -> {qx.Original(400, 46)}, published 25300");
    // rules units: the same share of the player's level (CareerToNext 100 L): 1040 / 970 of a Lv4 level -> 432 at CareerToNext 400
    True(qx.Career(400, 4, 4, 400) == (long)Math.Round(1040 * 400.0 / 970), $"career {qx.Career(400, 4, 4, 400)}");
});

Check("e21_ko_wears_equipped_gear_2_percent_once_per_ko", () =>
{
    var s = Fresh("ko-wear");
    var snap = s.GetInventorySnapshot(Op());
    var gear = snap.Slots.Where(x => x.Container == 1000).ToList();
    True(gear.Count > 0 && gear.All(x => x.Condition == 30000), "starter gear equipped at 100 %: " + gear.Count);
    var ko = s.WearOnDeath(new Operation("ko-1", "owner", "character"), "ko-1");
    True(ko.Result.Accepted && ko.Result.Changed.Count == gear.Count && ko.Result.Changed.All(c => c.Condition == 29400), "every equipped piece 30000 -> 29400 (2 %)");
    var again = s.WearOnDeath(new Operation("ko-1", "owner", "character"), "ko-1");   // same operation id: the receipt, not a second KO
    True(again.Result.Changed.All(c => c.Condition == 29400), "one KO counted once");
    s.WearOnDeath(new Operation("ko-2", "owner", "character"), "ko-2");
    True(s.GetInventorySnapshot(Op()).Slots.Where(x => x.Container == 1000).All(x => x.Condition == 28800), "second KO 28800");
});

// ------------------------------------------------------------------------------------------------------ E25-B generic step machinery
QuestDef Syn(int id, params QuestStepDef[] mid)
{
    var steps = new List<QuestStepDef> { new(0, "accept", [100], []) };
    steps.AddRange(mid);
    steps.Add(new(255, "report", [100], []));
    return new QuestDef(id, "syn" + id, 1, "", 0, [], "all", 100, 100, steps, new QuestRewardDef(0, 0, [], []))
    { InstanceCfcIds = id == 9003 ? [27] : [], QuestBattleIds = id == 9004 ? [7] : [] };
}
(QuestRules R, ClientQuestLog L) SynLog(params QuestDef[] defs)
{
    var r = new QuestRules(new QuestCatalog(defs, new Dictionary<int, HashSet<int>>()));
    var l = new ClientQuestLog();
    foreach (var d in defs) r.Accept(l, d, 7);
    return (r, l);
}

Check("e25b_multi_target_talk_needs_distinct_npcs_and_counts_on_the_todo_counter", () =>
{
    var q = Syn(9001, new QuestStepDef(1, "talk", [201, 202, 203], []) { Qty = 3, TodoCounter = "UI8AL" });
    var (r, l) = SynLog(q);
    Eq(0, l.Active[9001].Counters["UI8AL"], "counter starts at 0");
    True(r.Talk(l, q, 201).Ok && l.Active[9001].Seq == 1 && l.Active[9001].Counters["UI8AL"] == 1, "first NPC 1/3, same step");
    Eq("already-credited", r.Talk(l, q, 201).Reason, "same NPC twice");
    Eq("wrong-npc", r.Talk(l, q, 999).Reason, "not a target");
    True(r.Talk(l, q, 202).Ok && l.Active[9001].Seq == 1, "2/3");
    var e = r.Talk(l, q, 203);
    True(e.Ok && l.Active[9001].Seq == 255 && l.Active[9001].Credited is null, "3/3 advances to report and clears the credit set");
    True(r.CompleteBlock(l, q, 100) is null, "report ready");
    // the real list: 1 talk step with ToDo qty 3 is loaded with its quantity and counter
    True(quests.Quests.Values.SelectMany(x => x.Steps).Any(s => s.Type == "talk" && s.Qty == 3 && s.TodoCounter is not null), "playable.json talk qty 3 loaded");
});

Check("e25b_emote_step_checks_npc_and_emote_and_counts_distinct_npcs", () =>
{
    var q = Syn(9002, new QuestStepDef(1, "use-emote", [201, 202], []) { Qty = 2, TodoCounter = "UI8AL", EmoteIds = [6] });
    var (r, l) = SynLog(q);
    Eq("wrong-emote", r.Emote(l, q, 201, 5).Reason, "emote id");
    Eq("wrong-npc", r.Emote(l, q, 300, 6).Reason, "npc");
    Eq("not-a-talk-step", r.Talk(l, q, 201).Reason, "talk does not finish an emote step");
    True(r.Emote(l, q, 201, 6).Ok && l.Active[9002].Seq == 1, "1/2");
    True(r.Emote(l, q, 202, 6).Ok && l.Active[9002].Seq == 255, "2/2 advances");
    var q2 = Syn(9012, new QuestStepDef(1, "use-emote", [201], []));
    var (r2, l2) = SynLog(q2);
    Eq("no-emote-data", r2.Emote(l2, q2, 201, 6).Reason, "no emote ids in the data: refused, never guessed");
});

Check("e25b_interact_family_instances_and_use_action_at_location", () =>
{
    var q = Syn(9005, new QuestStepDef(1, "interact-eobj", [], []) { TargetEobjs = [2000001], Qty = 3, TodoCounter = "UI8BL" },
                      new QuestStepDef(2, "use-action-at-location", [], []) { TargetEobjs = [2000002], ActionIds = [123] });
    var (r, l) = SynLog(q);
    Eq("missing-eobj-instance", r.Interact(l, q, 2000001).Reason, "missing instance cannot earn credit");
    Eq("missing-eobj-instance", r.Interact(l, q, 2000001, -1).Reason, "negative instance");
    True(r.Interact(l, q, 2000001, 11).Ok && r.Interact(l, q, 2000001, 12).Ok && l.Active[9005].Seq == 1, "two placed instances 2/3");
    Eq("already-credited", r.Interact(l, q, 2000001, 12).Reason, "same instance twice");
    True(r.Interact(l, q, 2000001, 13).Ok && l.Active[9005].Seq == 2, "third instance advances");
    Eq("wrong-action", r.Interact(l, q, 2000002, 0, 5).Reason, "action");
    True(r.Interact(l, q, 2000002, 0, 123).Ok && l.Active[9005].Seq == 255, "use-action-at-location advances");
});

Check("e25b_quest_battle_result_and_duty_clear_advance_only_their_step", () =>
{
    var qb = Syn(9004, new QuestStepDef(1, "quest-battle", [], []));
    var qd = Syn(9003, new QuestStepDef(1, "instance-entry", [], []));
    var (r, l) = SynLog(qb, qd);
    Eq("wrong-battle", r.BattleResult(l, qb, 8, true).Reason, "battle id");
    var lost = r.BattleResult(l, qb, 7, false);
    True(!lost.Ok && lost.Reason == "battle-lost" && l.Active[9004].Seq == 1, "a loss keeps the sequence");
    True(r.BattleResult(l, qb, 7, true).Ok && l.Active[9004].Seq == 255, "a win advances");
    Eq(0, r.DutyCleared(l, 4).Count, "another duty moves nothing");
    var moved = r.DutyCleared(l, 27);
    True(moved.Count == 1 && moved[0].QuestId == 9003 && l.Active[9003].Seq == 255, "cfc 27 advances 9003 only");
});

Check("arr_attune_intro_quests_stay_out_of_reachability", () =>
{
    int[] ids = [65621, 65644, 65659, 65660, 66104, 66105, 66106];
    foreach (int id in ids)
    {
        var q = Q(id);
        True(q.Capabilities.Contains("attune"), id + " requires attune");
        True(!quests.Reachable(id), id + " remains blocked pending objective evidence");
    }
    True(!QuestCatalog.FrontServedCapabilities.Contains("attune"), "intro objective credit is not yet verified");
});

Check("arr_lominsa_intro_scene_order_stays_unlisted", () =>
{
    True(quests.Find(65643) is null, "unconfirmed scene order must not enter the rules catalog");
    True(!quests.Reachable(65643), "unconfirmed city opening must not extend the playable route");
});

Check("e25b_attune_step_talk_needs_an_attunement", () =>
{
    var q = Syn(9006, new QuestStepDef(1, "attune-aetheryte", [201], []));
    var (r, l) = SynLog(q);
    Eq("attune-first", r.Talk(l, q, 201).Reason, "no aetheryte yet");
    l.Attuned.Add(2);
    True(r.Talk(l, q, 201).Ok && l.Active[9006].Seq == 255, "after attuning the talk ends the step");
});

Check("e25b_credit_set_is_not_written_for_older_save_shapes", () =>
{
    var p = new QuestProgress { Slot = 0, Seq = 1 };
    True(!Js(p).Contains("Credited"), "null credit set omitted: " + Js(p));
    p.Credited = [5];
    True(Js(p).Contains("Credited"), "written while a step is half done");
});

// 66597: independently verify the two world interactions and the *adapted* battle.
// No synthetic quest step is allowed to count as a measured transition to territory 314.
Check("mnk_66597_measurement_recovery_trade_and_adapted_qb70", () =>
{
    JsonNode Read(string file) => JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data", file)))!;
    var doc = Read("story/scenes/66597.json");
    var defs = doc["defines"]!;
    int Id(string key) => (int)defs[key]!["value"]!;
    var world = Read("original-client/npcs/141.json")["eobjs"]!.AsArray();
    foreach (var (key, obj, row) in new[]{("EOBJECT0",2002439,4308108),("EOBJECT1",2002440,4308110)})
    {
        Eq(obj, Id(key));
        var site = world.Single(x => (int)x!["instanceId"]! == row && (int)x["eobjBaseId"]! == obj)!;
        Eq("QST_JobMnk300_002", (string)site["layer"]!);
        True((double)site["position"]![0]! == -232.8 && (double)site["position"]![2]! == 125.32, "same XZ, distinct identities");
    }
    var hooks = doc["hooks"]!;
    var use = hooks["IsEventItemUsable"]!["steps"]![0]!;
    var condition = (string)use["condition"]!;
    True((bool)use["args"]![0]! && new[]{"== SEQ_2", "== EOBJECT0", "== ITEM0"}.All(condition.Contains), "placement conditions");
    Eq(2000951, Id("ITEM0"));
    Eq(2000816, Id("ITEM1"));
    Eq(2001061, Id("ITEM2"));
    var trade = hooks["GetNpcTradeItemInfo"]!["steps"]![0]!;
    var item = (string)trade["args"]![0]!["expr"]!;
    True(item.Contains("1=ITEM2, 2=1,") && !item.Contains("ITEM1") &&
        ((string)trade["condition"]!).EndsWith("p2 == SEQ_FINISH and p3 == ACTOR1"), "only recovered instrument is handed in");
    JsonArray Steps(int n) => doc["scenes"]!.AsArray().Single(x => (int)x!["scene"]! == n)!["steps"]!.AsArray();
    Eq("Inventory", (string)Steps(4)[0]!["method"]!);
    var prompt = Steps(5).Single(x => (string?)x!["method"] == "YesNoQuestBattle");
    Eq(70, Id((string)prompt!["args"]![0]!["define"]!));
    var dir = Path.Combine(project, "data/original-client/quest-battles");
    var def = QuestBattleDef.Load(Path.Combine(dir, "70.json"), QuestBattleDef.GatingNames(dir)[70]);
    True(def.Complete && def.QuestId == 66597 && def.TerritoryTypeId == 314 && def.LevelSync == 34 &&
        def.TimeLimitSeconds == 1800 && def.Waves.Select(w => w.Count).SequenceEqual(new[]{6,3,1}), "QB70 proposal");
    var run = new QuestBattleRun(def, 0);
    Eq(6, run.Start().Spawn.Count);
    var boss = def.Waves.Last().Single();
    Eq("not-in-current-wave", run.Defeated(boss.Param).Reason);
    foreach (var wave in def.Waves)
    {
        foreach (var mob in wave.Reverse())
        {
            run.Defeated(mob.Param);
            if (!mob.Boss)
            {
                Eq("running", run.Phase);
                run.Defeated(mob.Param);
            }
        }
    }
    Eq("won",run.Phase);
    var timeout = new QuestBattleRun(def,0);
    Eq("running",timeout.Tick(1799).Phase);
    Eq("lost",timeout.Tick(1800).Phase);
    Eq("lost",new QuestBattleRun(def,0).PlayerDown().Phase);
});

Check("e25b_quest_battle_7_waves_boss_last_win_lose_and_time_limit", () =>
{
    var def = QuestBattleDef.Load(Path.Combine(project, "data/original-client/quest-battles/7.json"));
    True(def.QuestId == 65591 && def.TerritoryTypeId == 237 && def.TimeLimitSeconds == 1800 && def.LevelSync == 19, $"sheet {def.QuestId} {def.TerritoryTypeId} {def.TimeLimitSeconds} {def.LevelSync}");
    True(def.Complete && def.Waves.Count == 12 && def.Waves[^1].Single().Boss, "12 waves, boss last, every enemy named");
    var run = new QuestBattleRun(def, 0);
    True(run.Start().Spawn.Count == 1, "wave 1 spawns");
    Eq("not-in-current-wave", run.Defeated("INIT_POP_BOSS").Reason, "boss not yet");
    for (var i = 0; i < def.Waves.Count - 1; i++) True(run.Defeated(def.Waves[i][0].Param).Spawn.Count == 1, "next wave " + (i + 1));
    Eq("won", run.Defeated("INIT_POP_BOSS").Phase, "boss down = won");
    var r2 = new QuestBattleRun(def, 0); r2.Start();
    Eq("running", r2.Tick(1799).Phase, "inside the limit");
    Eq("lost", r2.Tick(1800).Phase, "time limit");
    var r3 = new QuestBattleRun(def, 0); r3.Start();
    Eq("lost", r3.PlayerDown().Phase, "player KO");
});

Check("arr_67636_native_talk_requires_an_eligible_summoner", () =>
{
    var q = Q(67636);
    var rules = new QuestRules(quests);
    var log = new ClientQuestLog();
    Eq("prerequisite", rules.AcceptBlock(log, q, "SMN", q.Level, 26), "both prerequisites required");
    log.Completed.Add(66632);
    Eq("prerequisite", rules.AcceptBlock(log, q, "SMN", q.Level, 26), "second prerequisite required");
    log.Completed.Add(65964);
    Eq("class", rules.AcceptBlock(log, q, "ACN", q.Level, 26), "base class is not summoner");
    Eq("level", rules.AcceptBlock(log, q, "SMN", q.Level - 1, 26), "required level");
    True(rules.AcceptBlock(log, q, "SMN", q.Level, 26) is null, "eligible summoner");
    rules.Accept(log, q, 27);
    Eq("wrong-npc", rules.Talk(log, q, 1014017).Reason, "optional NPC cannot complete");
    Eq("not-an-interact-step", rules.Interact(log, q, 1006725).Reason, "NPC is not an EObj");
    True(rules.Talk(log, q, 1006725).Ok && log.Active[q.Id].Seq == 2, "first target");
    True(rules.Talk(log, q, 1014018).Ok && log.Active[q.Id].Seq == 255, "second target");
    True(rules.CompleteBlock(log, q, 1006756) is null, "report at issuer");
});

Check("arr_65913_mushrooms_have_distinct_base_and_placement_identity", () =>
{
    var defs = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/definitions-e25c.json")))!;
    var mushroom = defs["quests"]!.AsArray().Single(q => (int)q!["questId"]! == 65913)!;
    var file = Path.Combine(Path.GetDirectoryName(FreshSave("mushrooms"))!, "definition.json");
    File.WriteAllText(file, new JsonObject { ["quests"] = new JsonArray(mushroom.DeepClone()) }.ToJsonString());
    var catalog = QuestCatalog.Load(file);
    var q = catalog.Find(65913)!;
    var rules = new QuestRules(catalog);
    var log = new ClientQuestLog();
    rules.Accept(log, q, 7);
    var step = q.Step(1)!;
    (int Base, int Level)[] targets = [(2000748, 3800559), (2000749, 3800562), (2000750, 3800569), (2000751, 3800617)];
    True(step.TargetEobjPlacements.SetEquals(targets), "quest placement pairs");
    foreach (var target in targets)
    {
        Eq("wrong-eobj-instance", rules.Interact(log, q, target.Base, targets.First(other => other.Base != target.Base).Level).Reason, "another target placement before first credit");
        True(rules.Interact(log, q, target.Base, target.Level).Ok, "unique mushroom");
        if (log.Active[q.Id].Seq == 1)
            Eq("already-credited", rules.Interact(log, q, target.Base, target.Level).Reason, "replaying a valid placement cannot credit the same base");
    }
    Eq(255, log.Active[q.Id].Seq, "all four reach report");

    var mixed = Syn(9081, new QuestStepDef(1, "interact-eobj", [], []) {
        TargetEobjs = [2], Qty = 2, TodoCounter = "UI8AL",
        TargetEobjPlacements = new HashSet<(int, int)> { (2, 21), (2, 22) } });
    var (r, l) = SynLog(mixed);
    l.Active[mixed.Id].Credited = [2]; // old base-only credit has no resolvable instance
    l.Active[mixed.Id].Counters["UI8AL"] = 1;
    Eq("wrong-eobj-instance", r.Interact(l, mixed, 2, 23).Reason, "unlisted instance");
    True(r.Interact(l, mixed, 2, 21).Ok && l.Active[mixed.Id].Seq == 1, "old counter cannot cause early completion");
    Eq(1, l.Active[mixed.Id].Counters["UI8AL"], "old visible progress retained");
    Eq("already-credited", r.Interact(l, mixed, 2, 21).Reason, "duplicate instance");
    True(r.Interact(l, mixed, 2, 22).Ok && l.Active[mixed.Id].Seq == 255, "second known instance");
});

Check("arr_qb37_real_waves_and_qb53_missing_layout", () =>
{
    var dir = Path.Combine(project, "data/original-client/quest-battles");
    var def = QuestBattleDef.Load(Path.Combine(dir, "37.json"));
    True(def.Complete && def.QuestId == 66086 && def.Waves.Select(w => w.Count).SequenceEqual([2, 4, 1]), "QB37 adapted waves");
    var run = new QuestBattleRun(def, 0);
    Eq(2, run.Start().Spawn.Count, "first wave");
    Eq("not-in-current-wave", run.Defeated("INIT_POP_BOSS").Reason, "early boss");
    var first = def.Waves[0][0].Param;
    run.Defeated(first);
    Eq(0, run.Defeated(first).Wave, "duplicate does not release next wave");
    foreach (var wave in def.Waves)
        foreach (var enemy in wave) run.Defeated(enemy.Param);
    Eq("won", run.Phase, "all seven enemies defeated");
    Eq(0, run.Start().Spawn.Count, "no respawn after victory");
    var empty = QuestBattleDef.Load(Path.Combine(dir, "53.json"));
    var partialDoc = JsonNode.Parse(File.ReadAllText(Path.Combine(dir, "37.json")))!;
    partialDoc["adaptedProposal"]!["waves"]![0]!["members"]!.AsArray().Add("MISSING_LAYOUT_ROW");
    var partialPath = Path.Combine(Path.GetDirectoryName(FreshSave("partial-battle"))!, "partial.json");
    File.WriteAllText(partialPath, partialDoc.ToJsonString());
    var partial = QuestBattleDef.Load(partialPath);
    True(partial.Unbound.Contains("MISSING_LAYOUT_ROW"), "missing proposal member remains visible");
    foreach (var bad in new[] { empty, partial })
    {
        var refused = new QuestBattleRun(bad, 0);
        True(!bad.Complete && refused.Start().Spawn.Count == 0, "incomplete battle emits no spawns");
        Eq("unavailable", refused.Defeated("INIT_POP_BOSS").Phase, "no win on a missing encounter");
        Eq("unavailable", refused.Tick(99999).Phase, "timeout cannot change unavailable encounter");
        Eq("unavailable", refused.PlayerDown().Phase, "KO cannot change unavailable encounter");
    }
});

Check("arr_battle_result_requires_a_positive_bound_id", () =>
{
    Eq(35, Q(66079).Step(2)!.QuestBattleId, "native result binding survives catalog loading");
    var step = new QuestStepDef(1, "quest-battle", [], []);
    var unbound = Syn(9037, step);
    var (rules, log) = SynLog(unbound);
    foreach (var id in new[] { 0, 37 })
        Eq("wrong-battle", rules.BattleResult(log, unbound, id, true).Reason, "unbound result");
    Eq(1, log.Active[unbound.Id].Seq, "denial preserves sequence");
    var bound = Syn(9038, step with { QuestBattleId = 37 }) with { QuestBattleIds = [53] };
    var (r, l) = SynLog(bound);
    Eq("wrong-battle", r.BattleResult(l, bound, 53, true).Reason, "step binding takes precedence");
    Eq("battle-lost", r.BattleResult(l, bound, 37, false).Reason, "retry at same step");
    True(r.BattleResult(l, bound, 37, true).Ok && l.Active[bound.Id].Seq == 255, "bound win after retry");
});

Check("e25b_rules_walk_every_listed_quest_from_accept_to_report", () =>
{
    // No client scenes. Ordinary rules receive the first matching data targets.
    // For an instance-only result the walk supplies a level-appropriate synthetic character.
    var rules = new QuestRules(quests);
    var stuck = new List<string>(); var walked = 0; var contests = 0;
    foreach (var q in quests.Quests.Values)
    {
        if (q.Steps.Any(s => s.Type == "guild-join-dialogue")) continue;
        if (q.Id == QuestContest.Quest)
        {
            // This single talk step is a prompt. Only a real race and field return
            // can reach 255, so walk it through the same service as the long route.
            Eq(QuestContest.Reporter, q.Step(255)!.TargetNpcs.FirstOrDefault(), "contest report target");
            True(ContestReplay.RunSeeded(project, FreshSave("qb59"), Catalog(), cat, starters, quests,
                Reimagined.Server.TerritoryCatalog.Load(project, false), "THM"), "persisted contest report");
            contests++;
            walked++;
            continue;
        }
        var log = new ClientQuestLog();
        rules.Accept(log, q, 7);
        for (var guard = 0; guard < 40 && log.Active[q.Id].Seq != 255; guard++)
        {
            var p = log.Active[q.Id]; var st = q.Step(p.Seq)!;
            var before = (p.Seq, string.Join(",", p.Counters.Values));
            switch (st.Type)
            {
                case "talk": foreach (var n in st.TargetNpcs) if (log.Active[q.Id].Seq == st.Seq) rules.Talk(log, q, n); break;
                case "attune-aetheryte": log.Attuned.Add(1); rules.Talk(log, q, st.TargetNpcs.FirstOrDefault()); break;
                case "deliver-item": rules.HandOver(log, q, st.TargetNpcs.FirstOrDefault()); break;
                case "kill":   // E25-D: event enemies are credited by their Level row (K1)
                    foreach (var k in st.Kills) if (k.IsEventEnemy) rules.EventEnemyKilled(log, q, k.EventLevelRow, k.BNpcNameId); else for (var i = 0; i < k.Qty; i++) rules.Kill(log, k.BNpcNameId);
                    break;
                case "use-emote": foreach (var n in st.TargetNpcs) if (log.Active[q.Id].Seq == st.Seq) rules.Emote(log, q, n, st.EmoteIds.FirstOrDefault()); break;
                case "quest-battle": rules.BattleResult(log, q, st.QuestBattleId != 0 ? st.QuestBattleId : q.QuestBattleIds.FirstOrDefault(), true); break;
                case "interact-eobj" or "investigate" or "wait-at-location" or "enter-area" or "use-action-at-location":
                    for (var i = 1; i <= Math.Max(1, st.Qty) && log.Active[q.Id].Seq == st.Seq; i++)
                        rules.Interact(log, q, st.TargetEobjs.Count > 0 ? st.TargetEobjs[(i - 1) % st.TargetEobjs.Count] : 0, i, st.ActionIds.FirstOrDefault());
                    break;
            }
            if ((log.Active[q.Id].Seq, string.Join(",", log.Active[q.Id].Counters.Values)) == before) { stuck.Add($"{q.Id} seq {st.Seq} {st.Type}"); break; }
        }
        if (log.Active[q.Id].Seq == 255 && rules.CompleteBlock(log, q, q.Step(255)!.TargetNpcs.FirstOrDefault()) is null) walked++;
        else if (!stuck.Any(x => x.StartsWith(q.Id + " "))) stuck.Add($"{q.Id} report not reachable");
    }
    Console.WriteLine($"  walk: {walked} listed quests accept->report; stuck {stuck.Count}: {string.Join("; ", stuck)}");
    // Issuer guild dialogue is handled separately. Every remaining sequence must reach report.
    var guildJoins = quests.Quests.Values.Count(q => q.Steps.Any(s => s.Type == "guild-join-dialogue"));
    Eq(1, contests, "listed objective races completed");
    Eq(0, stuck.Count, "unexpected walk gaps");
    Eq(quests.Quests.Count - guildJoins - stuck.Count, walked, "every other listed quest reaches report");
});

Check("e25b_every_quest_battle_file_loads_and_gating_status_matches_complete", () =>
{
    var dir = Path.Combine(project, "data/original-client/quest-battles");
    var files = Directory.GetFiles(dir, "*.json").Where(f => int.TryParse(Path.GetFileNameWithoutExtension(f), out _)).ToList();
    var gn = QuestBattleDef.GatingNames(dir);
    var defs = files.Select(f => { var id = int.Parse(Path.GetFileNameWithoutExtension(f)); return QuestBattleDef.Load(f, gn.GetValueOrDefault(id)); }).ToDictionary(d => d.Id);
    True(defs.Count == files.Count && defs.Count > 90, "loaded " + defs.Count);
    var gate = JsonNode.Parse(File.ReadAllText(Path.Combine(dir, "gating-class-quests.json")))!;
    var bad = new List<string>();
    foreach (var q in gate["quests"]!.AsArray())
        foreach (var b in q!["questBattles"]!.AsArray())
        {
            var id = (int)b!["questBattleId"]!;
            if (!defs.TryGetValue(id, out var d)) { bad.Add(id + " missing"); continue; }
            if (d.Complete != ((string?)b["status"] == "rules-data-complete")) bad.Add($"{id} Complete={d.Complete} status={(string?)b["status"]}");
        }
    True(bad.Count == 0, string.Join("; ", bad));
});

Check("e25b_host_routes_emote_battle_and_duty_ops_as_results", () =>
{
    var s = Fresh("e25b-host");
    var host = new QuestHost(s, n => Op(), _ => { });
    foreach (var (opName, extra) in new[] { ("emote", ",\"npc\":1,\"emote\":6"), ("battle-result", ",\"questBattleId\":7,\"won\":true"), ("duty-cleared", ",\"cfcId\":4") })
    {
        var res = Jn(host.Handle(J("{\"type\":\"quest-op\",\"ctx\":5,\"op\":\"" + opName + "\",\"questId\":65591" + extra + "}"))!);
        True((string?)res["type"] == "quest-result" && (bool?)res["accepted"] == false && (long?)res["ctx"] == 5, opName + " -> " + res.ToJsonString());
    }
});

Check("e25c_new_listed_quests_need_only_front_served_capabilities_and_kept_entries_are_unchanged", () =>
{
    // R0: a quest added by E25-C is listed only when the front serves every capability it needs; the 123 earlier entries stay listed
    var doc = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/playable.json")))!;
    var before = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "work/e25c/out/playable-before-e25c.json")))!["quests"]!.AsArray().Select(q => (int)q!["questId"]!).ToHashSet();
    True(before.All(id => quests.Find(id) is not null), "every earlier entry still listed");
    var added = quests.Quests.Values.Where(q => !before.Contains(q.Id)).ToList();
    var historical = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "work/e25d/out/playable-before-e25d.json")))!["quests"]!.AsArray().Select(q => (int)q!["questId"]!).ToHashSet();
    var historicalAdded = historical.Except(before).ToHashSet();
    Eq(41, historicalAdded.Count, "E25-C historical added");
    True(historicalAdded.All(id => added.Any(q => q.Id == id)), "every E25-C added entry still listed");
    var bad = added.Where(q => q.Capabilities.Any(c => !QuestCatalog.FrontServedCapabilities.Contains(c))).Select(q => q.Id).ToList();
    True(bad.Count == 0, "unserved capability: " + string.Join(",", bad));
    var orders = doc["quests"]!.AsArray().Select(q => (int)q!["order"]!).ToList();
    True(orders.Distinct().Count() == orders.Count, "order unique");
});

Check("e25c_definitions_load_and_data_ready_quests_wait_only_for_the_front", () =>
{
    // definitions-e25c.json: plan() of every typed quest (playable.json shape; blocked ones keep their gaps). The data-ready quests that do not
    // wait for event enemies (those have no ToDo counter by design) must load in QuestCatalog as they are.
    var defsDoc = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/definitions-e25c.json")))!.AsObject();
    True(defsDoc["quests"]!.AsArray().Count >= 500, "definitions " + defsDoc["quests"]!.AsArray().Count);
    var historicalReady = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/data-ready-e25c.json")))!;
    var historicalFront = historicalReady["frontServed"]!.AsArray().Select(c => (string)c!).ToHashSet();
    var historicalListed = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "work/e25d/out/playable-before-e25d.json")))!["quests"]!.AsArray().Select(q => (int)q!["questId"]!).ToHashSet();
    var ready = historicalReady["quests"]!.AsArray();
    True(ready.Count > 0, "data-ready list");
    var loadable = ready.Where(r => !r!["waitsForFront"]!.AsArray().Any(c => (string?)c == "event-enemies")).Select(r => (int)r!["questId"]!).ToHashSet();
    var sub = new JsonObject { ["schema"] = "e25c-check", ["quests"] = new JsonArray(defsDoc["quests"]!.AsArray().Where(q => loadable.Contains((int)q!["questId"]!)).Select(q => q!.DeepClone()).ToArray()) };
    var subPath = Path.Combine(Path.GetDirectoryName(FreshSave("e25c-defs"))!, "data-ready.json");
    File.WriteAllText(subPath, sub.ToJsonString());
    var defs = QuestCatalog.Load(subPath);
    Eq(loadable.Count, defs.Quests.Count, "data-ready definitions loaded");
    foreach (var r in ready)
    {
        var id = (int)r!["questId"]!;
        True(!historicalListed.Contains(id), id + " E25-C data-ready was not historically listed");
        if (quests.Find(id) is { } current) True(current.Capabilities.All(QuestCatalog.FrontServedCapabilities.Contains), id + " newly listed only when current front serves all capabilities");
        if (r["waitsForFront"]!.AsArray().Any(c => (string?)c == "event-enemies")) True(r["waitsForRules"] is JsonArray { Count: > 0 }, id + " event-enemy kills also wait for a rules change");
        True(r["waitsForFront"]!.AsArray().Count > 0 && r["waitsForFront"]!.AsArray().All(c => !historicalFront.Contains((string)c!)), id + " historically waits for an unserved capability");
        True(defsDoc["quests"]!.AsArray().Any(q => (int)q!["questId"]! == id), id + " has a definition");
    }
});

Check("e25c_kill_bindings_are_unique_named_and_listed_kills_agree", () =>
{
    // kill-bindings.json binds a BNpcBase only to one BNpcName (TC sheet column 0 verbatim; tools/job_audit/check_enemy_names.py checks the text)
    var kb = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/kill-bindings.json")))!;
    var byId = new Dictionary<int, string>();
    foreach (var b in kb["bindings"]!.AsArray())
    {
        var id = (int)b!["bnpcNameId"]!; var name = (string?)b["name"];
        True(id > 0 && !string.IsNullOrWhiteSpace(name), "named binding");
        if (byId.TryGetValue(id, out var n)) Eq(n, name, "same BNpcName same text " + id); else byId[id] = name!;
    }
    var mismatch = quests.Quests.Values.SelectMany(q => q.Steps.SelectMany(s => s.Kills)).Where(k => byId.TryGetValue(k.BNpcNameId, out var n) && n != k.Name).Select(k => k.BNpcNameId).ToList();
    True(mismatch.Count == 0, "listed kill name differs from binding: " + string.Join(",", mismatch));
});

// ------------------------------------------------------------------------------------------------------ E25-D
QuestStepDef K1Step(int seq, int[] targets, params (int Row, int Name)[] members) =>
    new(seq, "kill", targets, members.Select(m => new QuestKillDef(m.Name, "n" + m.Name, 1, "") { EventLevelRow = m.Row }).ToList()) { Qty = 1, TodoCounter = "UI8AL" };

Check("e25d_k1_event_enemy_group_completes_its_step_by_level_row_only", () =>
{
    var q = Syn(9101, K1Step(1, [], (4000001, 962), (4000002, 962)));
    var (r, l) = SynLog(q);
    True(!l.Active[9101].Counters.ContainsKey(""), "no counter slot for an event enemy");
    Eq(0, r.Kill(l, 962).Count, "a field kill of the same BNpcName credits nothing");
    Eq("not-an-event-enemy", r.EventEnemyKilled(l, q, 4999999, 962).Reason, "row not in the step");
    Eq("wrong-bnpcname", r.EventEnemyKilled(l, q, 4000001, 1).Reason, "name of another monster");
    Eq(2, r.EventEnemyGroup(l, q).Count, "two members to spawn");
    var a = r.EventEnemyKilled(l, q, 4000001, 962);
    True(a.Ok && l.Active[9101].Seq == 1 && l.Active[9101].Counters["UI8AL"] == 1, "1/2 stays on the step, ToDo counter shows it");
    Eq("already-credited", r.EventEnemyKilled(l, q, 4000001, 962).Reason, "same member twice");
    True(r.EventEnemyGroup(l, q).Single().EventLevelRow == 4000002, "only the live member is left");
    var b = r.EventEnemyKilled(l, q, 4000002, 0);
    True(b.Ok && l.Active[9101].Seq == 255 && l.Active[9101].Credited is null, "group dead -> next sequence, credit set cleared");
    True(!Js(l.Active[9101]).Contains("Credited"), "save shape after the step equals the older shape");
});

Check("e25d_k2_event_enemies_with_a_talk_target_never_complete_by_kills_and_mixed_steps_need_both", () =>
{
    var k2 = Syn(9102, K1Step(1, [201], (4000011, 5)));
    var (r, l) = SynLog(k2);
    True(r.EventEnemyKilled(l, k2, 4000011, 5).Ok && l.Active[9102].Seq == 1, "K2: kill credited, step kept (kill requirement OPEN)");
    var mixed = Syn(9103, new QuestStepDef(1, "kill", [], [new QuestKillDef(7, "n7", 2, "UI8BL"), new QuestKillDef(8, "n8", 1, "") { EventLevelRow = 4000021 }]));
    var (r2, l2) = SynLog(mixed);
    r2.Kill(l2, 7); r2.Kill(l2, 7);
    True(l2.Active[9103].Seq == 1, "counted kills full, event member alive: stays");
    True(r2.EventEnemyKilled(l2, mixed, 4000021, 8).Ok && l2.Active[9103].Seq == 255, "both done: advances");
});

Check("e25d_playable_json_shape_event_enemy_loads_once_per_level_row_and_bare_counterless_kill_is_refused", () =>
{
    string Doc(string kills) => "{\"quests\":[{\"questId\":9201,\"name\":\"x\",\"level\":1,\"requirements\":{\"categoryName\":\"\",\"previous\":[],\"previousJoin\":\"all\"},\"issuer\":{\"enpcBaseId\":1},\"receiver\":{\"enpcBaseId\":1},"
        + "\"rewards\":{\"gil\":0,\"expFactor\":0,\"items\":[],\"optionalItems\":[]},\"steps\":[{\"seq\":0,\"type\":\"accept\",\"targetEnpc\":[],\"kills\":[]},{\"seq\":1,\"type\":\"kill\",\"targetEnpc\":[],\"kills\":[" + kills + "]},{\"seq\":255,\"type\":\"report\",\"targetEnpc\":[{\"enpcBaseId\":1}],\"kills\":[]}]}]}";
    var ev = "{\"bnpcNameId\":962,\"name\":\"海岸蛞蝓\",\"qty\":0,\"todoIndex\":255,\"counter\":null,\"eventEnemy\":{\"levelRow\":3927183}}";
    var path = Path.Combine(Path.GetDirectoryName(FreshSave("e25d-shape"))!, "p.json");
    File.WriteAllText(path, Doc(ev + "," + ev));
    var k = QuestCatalog.Load(path).Find(9201)!.Step(1)!.Kills.Single();
    True(k.IsEventEnemy && k.EventLevelRow == 3927183 && k.Qty == 1 && k.Counter == "", "one member, qty 1, no counter");
    File.WriteAllText(path, Doc("{\"bnpcNameId\":962,\"name\":\"x\",\"qty\":1,\"todoIndex\":1,\"counter\":null}"));
    var threw = false; try { QuestCatalog.Load(path); } catch (InvalidDataException) { threw = true; }
    True(threw, "a counted kill without counter is still a data error");
});

Check("e25d_rules_ready_event_enemy_quests_load_and_walk_to_report", () =>
{
    // data-ready-e25d.json lists the quests that pass every data gate but wait for the front; the K1 event-enemy ones no longer wait for rules.
    var ready = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/data-ready-e25d.json")))!["quests"]!.AsArray();
    var defsDoc = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!;
    True(ready.All(r => r!["waitsForRules"] is null), "no data-ready quest waits for the rules any more");
    var ids = ready.Select(r => (int)r!["questId"]!).Concat(quests.Quests.Values.Where(q => q.Capabilities.Contains(QuestHost.EventEnemyCapability)).Select(q => q.Id)).ToHashSet();
    var sub = new JsonObject { ["quests"] = new JsonArray(defsDoc["quests"]!.AsArray().Where(q => ids.Contains((int)q!["questId"]!)).Select(q => q!.DeepClone()).ToArray()) };
    var subPath = Path.Combine(Path.GetDirectoryName(FreshSave("e25d-ready"))!, "ready.json");
    File.WriteAllText(subPath, sub.ToJsonString());
    var cat2 = QuestCatalog.Load(subPath);
    Eq(ids.Count, cat2.Quests.Count, "every data-ready definition loads");
    var k1 = cat2.Quests.Values.Where(q => q.Steps.Any(QuestRules.IsK1Step)).ToList();
    True(k1.Count >= 18, "K1 quests " + k1.Count);
    var rules = new QuestRules(cat2); var stuck = new List<string>();
    foreach (var q in k1)
    {
        var log = new ClientQuestLog(); rules.Accept(log, q, 7);
        for (var g = 0; g < 40 && log.Active[q.Id].Seq != 255; g++)
        {
            var st = q.Step(log.Active[q.Id].Seq)!; var before = (st.Seq, string.Join(",", log.Active[q.Id].Counters.Values), log.Active[q.Id].Credited?.Count);
            switch (st.Type)
            {
                case "talk": foreach (var n in st.TargetNpcs) if (log.Active[q.Id].Seq == st.Seq) rules.Talk(log, q, n); break;
                case "kill": foreach (var k in st.Kills) if (k.IsEventEnemy) rules.EventEnemyKilled(log, q, k.EventLevelRow, k.BNpcNameId); else for (var i = 0; i < k.Qty; i++) rules.Kill(log, k.BNpcNameId); break;
                case "deliver-item": rules.HandOver(log, q, st.TargetNpcs.FirstOrDefault()); break;
                case "attune-aetheryte": log.Attuned.Add(1); rules.Talk(log, q, st.TargetNpcs.FirstOrDefault()); break;
                case "use-emote": foreach (var n in st.TargetNpcs) if (log.Active[q.Id].Seq == st.Seq) rules.Emote(log, q, n, st.EmoteIds.FirstOrDefault()); break;
                case "quest-battle": rules.BattleResult(log, q, st.QuestBattleId != 0 ? st.QuestBattleId : q.QuestBattleIds.FirstOrDefault(), true); break;
                case "instance-entry": rules.DutyCleared(log, q.InstanceCfcIds.FirstOrDefault()); break;
                case "interact-eobj" or "investigate" or "wait-at-location" or "enter-area" or "use-action-at-location":
                    for (var i = 1; i <= Math.Max(1, st.Qty) && log.Active[q.Id].Seq == st.Seq; i++)
                        rules.Interact(log, q, st.TargetEobjs.Count > 0 ? st.TargetEobjs[(i - 1) % st.TargetEobjs.Count] : 0, i, st.ActionIds.FirstOrDefault());
                    break;
            }
            var now = log.Active[q.Id];
            if ((now.Seq, string.Join(",", now.Counters.Values), now.Credited?.Count) == before) { stuck.Add($"{q.Id} seq {st.Seq} {st.Type}"); break; }
        }
        if (log.Active[q.Id].Seq != 255 && !stuck.Any(x => x.StartsWith(q.Id + " "))) stuck.Add(q.Id + " no report");
    }
    Console.WriteLine($"  K1 walk: {k1.Count - stuck.Count}/{k1.Count} to report; stuck: {string.Join("; ", stuck)}");
    // a stop on a non-kill step is a known gap of another rule (66728 seq 2 enter-area: only a Level-row area, no EObj id; same kind as 67636)
    var k1Stuck = stuck.Where(x => x.EndsWith(" kill") || x.EndsWith("no report")).ToList();
    True(k1Stuck.Count == 0, "stuck at an event-enemy step: " + string.Join("; ", k1Stuck));
    True(stuck.Count <= 1, "other stops " + string.Join("; ", stuck));
    // R0: none of them is listed until the front serves event-enemies
    True(k1.All(q => quests.Find(q.Id) is null || q.Capabilities.All(QuestCatalog.FrontServedCapabilities.Contains)), "K1 quests are listed only when every capability is served");
});

Check("codex_cutscene_quests_are_loaded_and_reachable_without_grants", () =>
{
    True(QuestCatalog.FrontServedCapabilities.Contains("cutscene"), "capability enabled");
    foreach (var id in new[] { 66130, 65575 })
    {
        True(quests.Find(id) is { } q && q.Capabilities.Contains("cutscene"), "real cutscene definition " + id);
        True(quests.Reachable(id), "opening quest is reachable " + id);
    }
});


Check("codex_event_placement_loads_native_65938", () =>
{
    var all = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!;
    var selected = all["quests"]!.AsArray().Single(q => (int)q!["questId"]! == 65938)!;
    var path = Path.Combine(Path.GetDirectoryName(FreshSave("codex-placement"))!, "placement.json");
    File.WriteAllText(path, new JsonObject { ["quests"] = new JsonArray(selected.DeepClone()) }.ToJsonString());
    var defs = QuestCatalog.Load(path);
    var q = defs.Find(65938)!; var k = q.Step(1)!.Kills.Single();
    Eq(3927183, k.EventLevelRow); Eq(134, k.Placement!.TerritoryId); Eq(39, k.Placement.BNpcBaseId);
    Eq(-320.943, k.Placement.X); Eq(25.954, k.Placement.Y); Eq(-526.726, k.Placement.Z);
});
Check("arr_65917_one_defeat_updates_duplicate_native_listeners_once", () =>
{
    var defs = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!;
    var entries = defs["quests"]!.AsArray().Where(q => (int)q!["questId"]! is 65917 or 65584 or 65629);
    var path = Path.Combine(Path.GetDirectoryName(FreshSave("counted-rows"))!, "definitions.json");
    File.WriteAllText(path, new JsonObject { ["quests"] = new JsonArray(entries.Select(q => q!.DeepClone()).ToArray()) }.ToJsonString());
    var catalog = QuestCatalog.Load(path);
    var st = catalog.Find(65917)!.Step(1)!;
    True(st.Kills.Count(k => k.BNpcNameId == 590 && k.Counter == "UI8AL" && k.Qty == 2) == 2, "two native references");
    // Isolate the native objective from eligibility and call the normal host defeat adapter.
    var q = Syn(9501, st);
    using var service = Fresh("counted-host");
    service.AttachQuests(new QuestCatalog([q], new Dictionary<int, HashSet<int>>()), shops);
    int spawnCalls = 0;
    var host = new QuestHost(service, _ => Op(), _ => {}, _ => spawnCalls++);
    True(service.QuestAccept(Op(), q.Id, q.IssuerNpc).Accepted);
    Eq(0, host.OnEnemyDefeated(591, "unrelated").Count);
    Eq(1, host.OnEnemyDefeated(590, "one").Count, "one defeat");
    var current = service.GetQuestSnapshot(Op()).Active.Single();
    Eq(1, current.Counters["UI8AL"], "one increment");
    Eq(1, current.Seq, "one defeat does not complete the step");
    Eq(0, host.OnEnemyDefeated(590, "one").Count, "ignore a replay");
    Eq(1, host.OnEnemyDefeated(590, "two").Count);
    Eq(255, service.GetQuestSnapshot(Op()).Active.Single().Seq, "two distinct defeats advance");
    Eq(0, spawnCalls, "closed capability does not dispatch");
    foreach (var (id, seq, name) in new[] { (65584, 2, 134), (65629, 1, 134), (65629, 3, 135), (65629, 5, 136) })
    {
        var native = catalog.Find(id)!;
        var log = new ClientQuestLog();
        var rules = new QuestRules(catalog);
        rules.Accept(log, native, 6);
        log.Active[id].Seq = seq; // isolated kill step; no object trigger is simulated
        Eq(0, rules.EventEnemyGroup(log, native).Count, "ordinary target is not a K1 spawn");
        Eq(0, rules.Kill(log, name + 10000).Count, "wrong BNpcName");
        True(rules.Kill(log, name).Single().Advanced, "one ordinary defeat advances this step");
    }
});

Check("arr_counted_defeat_updates_each_different_counter_once", () =>
{
    var q = Syn(9502, new QuestStepDef(1, "kill", [], [
        new(590, "n", 1, "UI8AL"), new(590, "n", 3, "UI8AL"), new(590, "n", 2, "UI8AH")]));
    var (rules, log) = SynLog(q);
    rules.Kill(log, 590);
    Eq(1, log.Active[q.Id].Counters["UI8AL"]); Eq(1, log.Active[q.Id].Counters["UI8AH"]);
    rules.Kill(log, 590);
    Eq(2, log.Active[q.Id].Counters["UI8AL"]); Eq(2, log.Active[q.Id].Counters["UI8AH"]);
    True(rules.Kill(log, 590).Single().Advanced, "highest required quantity on shared counter");
});

Check("codex_event_identity_rejects_unrelated_and_malformed", () =>
{
    True(QuestHost.TryEventIdentity("qq65938.1.3927183.17", out var q, out var seq, out var row));
    Eq(65938,q); Eq(1,seq); Eq(3927183,row);
    foreach (var id in new[]{ "m134.3927183", "qb7.42", "qq1.256.3.4", "qq1.1.-3.4", "qq1.1.3", "qq1.1.3.4.extra" })
        True(!QuestHost.TryEventIdentity(id,out _,out _,out _),id);
});
Check("codex_disabled_capability_does_not_call_spawn_sink", () =>
{
    var caps=(HashSet<string>)QuestCatalog.FrontServedCapabilities;var removed=caps.Remove(QuestHost.EventEnemyCapability);
    try {
    var calls=0;var service=Fresh("codex-disabled");var host=new QuestHost(service,_=>Op(),_=>{},_=>calls++);
    host.Sync();host.RefreshSpawns();host.OnEnemyDefeated(962,"disabled","qq65938.1.3927183.1");
    Eq(0,calls);True(!QuestHost.EventEnemiesEnabled);
    } finally {if(removed)caps.Add(QuestHost.EventEnemyCapability);}
});
Check("codex_k1_host_updates_dedupes_cleans_abandons_and_reaccepts", () =>
{
    var caps=(HashSet<string>)QuestCatalog.FrontServedCapabilities;var added=caps.Add(QuestHost.EventEnemyCapability);
    try
    {
        var member=new QuestKillDef(962,"n962",1,"") { EventLevelRow=3927183,Placement=new(134,39,-320.943,25.954,-526.726,0.7019) };
        var q=Syn(9301,new QuestStepDef(1,"kill",[],[member]));var catalog=new QuestCatalog([q],new Dictionary<int,HashSet<int>>());
        var service=Fresh("codex-enabled");service.AttachQuests(catalog,shops);IReadOnlyList<StoryQuestSpawn> desired=[];
        var host=new QuestHost(service,_=>Op(),_=>{},x=>desired=x);
        object Msg(string op)=>host.Handle(J("{\"type\":\"quest-op\",\"op\":\""+op+"\",\"questId\":9301,\"npc\":100}"))!;
        True((bool)Jn(Msg("accept"))["accepted"]!);Eq(1,desired.Count);Eq(q.Level,desired[0].Level);
        Eq(0,host.OnEnemyDefeated(962,"ambient","m134.1").Count);Eq(1,desired.Count);
        Eq(1,host.OnEnemyDefeated(962,"event-1","qq9301.1.3927183.1").Count);Eq(0,desired.Count);
        Eq(0,host.OnEnemyDefeated(962,"event-1","qq9301.1.3927183.1").Count);
        True((bool)Jn(Msg("abandon"))["accepted"]!);True((bool)Jn(Msg("accept"))["accepted"]!);Eq(1,desired.Count);
        Eq(0,host.OnEnemyDefeated(1,"wrong-name","qq9301.1.3927183.2").Count);
        Eq(0,host.OnEnemyDefeated(962,"stale-seq","qq9301.2.3927183.3").Count);
        Eq(1,host.OnEnemyDefeated(962,"event-2","qq9301.1.3927183.4").Count);
        True((bool)Jn(Msg("complete"))["accepted"]!);host.Sync();Eq(0,desired.Count);
    }
    finally { if(added)caps.Remove(QuestHost.EventEnemyCapability); }
});

// E26-opening: the opening -> city move is derived from quest data (issuer in the opening territory, receiver in the city of the same bg pack);
// no quest id in the rule. Statically it fires for the "second" main quest of each city and nothing else in the playable list.
Check("opening_exit_rule_fires_only_for_the_second_main_quests", () =>
{
    var towns = OpeningData.Load(project);
    Eq(3, towns.Count, "towns in " + OpeningData.RelativePath);
    var cities = towns.ToDictionary(t => t.OpeningTerritory, t => t.CityTerritory);
    True(cities.Count == 3 && cities[182] == 130 && cities[183] == 132 && cities[181] == 128, "182->130, 183->132, 181->128");
    True(towns.All(t => new[] { t.X, t.Y, t.Z, t.Facing }.All(double.IsFinite) && t.Source.Contains("POS_SEQ_1_CLOSED_RETURN_1")), "start points carry their source");
    var fired = quests.Quests.Values.SelectMany(q => cities.Keys.Select(here => (q, here, city: OpeningRules.ExitCity(q, here, cities))))
        .Where(x => x.city is not null).OrderBy(x => x.q.Id).ToArray();
    Console.WriteLine("  opening exit rule fires for: " + string.Join(", ", fired.Select(x => $"{x.q.Id} {x.q.Name} (start class {x.q.StartClassJobId}) {x.here}->{x.city}")));
    // Ul'dah 66104 GLA / 66105 PGL / 66106 THM, Gridania 65621 LNC / 65659 ARC / 65660 CNJ, Limsa 65644 MRD (65645 ACN is not in playable.json)
    True(fired.Select(x => x.q.Id).SequenceEqual([65621, 65644, 65659, 65660, 66104, 66105, 66106]), "fired for " + string.Join(",", fired.Select(x => x.q.Id)));
    True(fired.All(x => x.q.Name == "冒險者入門" && x.q.Previous.Count == 1 && x.q.StartClassJobId != 0), "all are 冒險者入門 start-class variants with one previous quest");
    True(fired.Where(x => x.here == 182).All(x => x.city == 130 && x.q.IssuerNpc == 1003988 && x.q.ReceiverNpc == 1001353 && x.q.Previous[0] == 66130), "Ul'dah: 莫莫蒂 1003988 @182 -> 1001353 @130 after 66130");
    True(fired.Where(x => x.here == 183).All(x => x.city == 132 && x.q.IssuerNpc == 1001140 && x.q.ReceiverNpc == 1000100 && x.q.Previous[0] == 65575), "Gridania: 繆恩 1001140 @183 -> 1000100 @132 after 65575");
    True(fired.Where(x => x.here == 181).All(x => x.city == 128 && x.q.IssuerNpc == 1002697 && x.q.ReceiverNpc == 1000972 && x.q.Previous[0] == 65643), "Limsa: 巴德龍 1002697 @181 -> 1000972 @128 after 65643");
    // never from the city or any other territory, never for the first quests, never without the map (switch off = empty map)
    True(quests.Quests.Values.All(q => new[] { 128, 130, 132, 131, 140 }.All(here => OpeningRules.ExitCity(q, here, cities) is null)), "no move outside an opening territory");
    True(OpeningRules.ExitCity(Q(66130), 182, cities) is null && OpeningRules.ExitCity(Q(65575), 183, cities) is null, "the first quests (issuer and receiver both in the opening) do not move");
    True(quests.Quests.Values.All(q => OpeningRules.ExitCity(q, 182, new Dictionary<int, int>()) is null), "no registered opening territory = no move");
    True(Q(66130).IssuerTerritory == 182 && Q(66130).ReceiverTerritory == 182 && Q(66106).IssuerTerritory == 182 && Q(66106).ReceiverTerritory == 130, "territories read from playable.json");
    // the rules accept the second quest from the opening NPC once the first is done (the front does not offer it yet: capability attune)
    var s = Fresh("opening-exit");
    True(s.QuestAccept(Op(), 66130, 1003987).Accepted && s.QuestComplete(Op(), 66130, 1003988, 0).Accepted, "66130 accept + complete");
    var second = s.QuestAccept(Op(), 66106, 1003988);
    True(second.Accepted && second.Entry!.Seq == 1, "66106 accepted from 莫莫蒂 1003988, seq 1: " + second.Reason);
    True(Q(66106).Capabilities.Contains("attune") && !QuestCatalog.FrontServedCapabilities.Contains("attune") && !quests.Reachable(66106),
        "66106 needs the attune capability, which the front does not serve: the move cannot be reached from the client this round");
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
