// E27-handover engineering checks (WP-A of work/e26/specs/wp-handover-eobj.md; switch OF_QUEST_TRADE_MULTI=1 with OF_QUEST_ALLOW_HANDOVER=1,
// default off): QuestTradeMulti.cs, its hunks in ClientQuests.cs / RunService.Quests.cs and the QuestHost arm. They read the project data
// (read-only) and write only under REIMAGINED_TRADE_TMP (default work/e26/tmp/trade-checks). Nothing here was run in the original client:
// the trade window carrier and the event-item display are front / live matters (work/original-client-run/test_trade_multi.py, work/e26/live/trade-multi.md).
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_TRADE_TMP") ?? Path.Combine(project, "work", "e26", "tmp", "trade-checks");
if (!tmpRoot.Replace('\\', '/').Contains("/tmp/")) { Console.WriteLine("refusing to write outside a tmp directory: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var playable = Path.Combine(project, "data/original-client/quests/playable.json");
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var failed = 0; var total = 0;
foreach (var k in new[] { TradeMulti.Switch, TradeMulti.HandOverSwitch }) Environment.SetEnvironmentVariable(k, null);   // the calling shell never reaches the checks

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
    finally { foreach (var k in new[] { TradeMulti.Switch, TradeMulti.HandOverSwitch }) Environment.SetEnvironmentVariable(k, null); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }
void Switches(bool multi, bool handover)
{
    Environment.SetEnvironmentVariable(TradeMulti.Switch, multi ? "1" : null);
    Environment.SetEnvironmentVariable(TradeMulti.HandOverSwitch, handover ? "1" : null);
}

var seq = 0;
Operation Op() => new("top-" + ++seq, "owner", "character");
string Dir(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return d; }
var plain = QuestCatalog.Load(playable);
var mergedPath = QuestTrial.Resolve(playable, project, Dir("merged"), [66207, 65856, 66003, 65938], _ => { });
var merged = QuestCatalog.Load(mergedPath);
RunService Fresh(string path, QuestCatalog quests, int level, params int[] done)
{
    var s = new RunService(skills, path);
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    s.CreateCharacter(Op(), "MRD");
    if (level > 1) s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, level - 1).Sum(RunService.CareerExperienceToNext));
    if (done.Length > 0) s.QuestGrant(Op(), done);
    return s;
}
RunService Reopen(string path, QuestCatalog quests)
{
    var s = new RunService(skills, path);
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    return s;
}
string Ser(object o) => JsonSerializer.Serialize(o);
JsonObject J(object o) => JsonNode.Parse(Ser(o))!.AsObject();
JsonObject Msg(QuestHost host, string op, int quest, string extra = "") =>
    J(host.Handle(JsonNode.Parse("{\"type\":\"quest-op\",\"ctx\":7,\"op\":\"" + op + "\",\"questId\":" + quest + extra + "}")!.AsObject())!);
int SeqOf(RunService s, int quest) => s.GetQuestSnapshot(Op()).Active.FirstOrDefault(e => e.Quest == quest)?.Seq ?? -1;
IEnumerable<int[]> Orders(int[] a) => a.Length <= 1 ? [a] : a.SelectMany((x, i) => Orders(a.Where((_, j) => j != i).ToArray()).Select(r => new[] { x }.Concat(r).ToArray()));
int[] Guards = [1004599, 1004600, 1004601];
int[] Children = [1002948, 1002949, 1002950, 1002951];
string[] OldKeys = ["type", "ctx", "op", "questId", "accepted", "reason", "slot", "entry", "cleared", "completeFlag", "reward", "updated"];

Check("table_rows_match_the_generated_file_and_66039_has_none", () =>
{
    var t = TradeTable.Load(Path.Combine(project, TradeTable.RelativePath));
    True(t.Issue is null, "readable: " + t.Issue);
    True(t.Rows.Keys.Order().SequenceEqual(new[] { 65856, 65938, 66003, 66207 }), "rows " + string.Join(",", t.Rows.Keys.Order()));
    var r = t.Find(66207)!.At(1)!;
    True(r is { PerNpc: true, Counter: "UI8AH", Need: 3, ItemVar: "UI8CH" } && r.Npcs.Select(n => n.Enpc).SequenceEqual(Guards), "66207 seq 1 row");
    True(r.Npcs.Select(n => (n.TradeScene, n.AfterScene)).SequenceEqual(new[] { (1, 2), (4, 5), (7, 8) }), "66207 scene pairs");
    var c = t.Find(65856)!.At(2)!;
    True(c is { PerNpc: true, Counter: "UI8AH", Need: 4, ItemVar: "UI8CL" } && c.Npcs.Select(n => n.Enpc).SequenceEqual(Children), "65856 seq 2 row");
    True(t.Find(66003)!.At(255) is { PerNpc: false, ItemVar: "UI8BH" } s && s.Npcs.Single() is { Enpc: 1002631, TradeScene: 5, AfterScene: 94, PerTrade: 3 }, "66003 report trade");
    True(t.Find(65938)!.At(255) is { PerNpc: false } g && g.Npcs.Single() is { Enpc: 1003244, TradeScene: 6, AfterScene: 90, PerTrade: 1 }, "65938 report trade");
    True(t.Find(66039) is null, "66039 blocked");
    Eq(Path.GetFullPath(Path.Combine(project, TradeTable.RelativePath)), Path.GetFullPath(TradeTable.Discover(mergedPath)!), "the merged trial copy finds the project table");
    True(TradeTable.Load(Path.Combine(tmpRoot, "missing.json")).Rows.Count == 0, "missing file = empty table");
    var bad = Path.Combine(Dir("bad"), "trade-multi.json"); File.WriteAllText(bad, "{\"quests\":[{\"questId\":1}]}");
    True(TradeTable.Load(bad) is { Rows.Count: 0, Issue: not null }, "unreadable file = empty table with an issue");
    var data=JsonNode.Parse(File.ReadAllText(Path.Combine(project,TradeTable.RelativePath)))!;
    var rows=data["quests"]!.AsArray();
    rows.Add(rows[0]!.DeepClone());
    File.WriteAllText(bad,data.ToJsonString());
    True(TradeTable.Load(bad) is {Rows.Count:0,Issue:not null},"duplicate row refused");
    rows.RemoveAt(rows.Count-1);
    rows.Single(q=>q!["questId"]!.GetValue<int>()==66207)!["trades"]![0]!["need"]=1;
    File.WriteAllText(bad,data.ToJsonString());
    True(TradeTable.Load(bad) is {Rows.Count:0,Issue:not null},"early advance refused");
});

Check("off_no_listed_quest_gets_a_row_and_the_trial_quests_stay_closed_and_unreachable", () =>
{
    True(plain.Quests.Values.All(q => q.Trade is null), "no playable.json quest has a trade row");
    True(QuestCatalog.FrontServedCapabilities.SetEquals(new[] { "guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-var-sync", "quest-battle", "event-abort-cleanup" }), "seven listed capabilities (E28 + quest-var-sync, served only with OF_QUEST_VARS=1; + quest-battle, served only with OF_QB_PROMPT=1 in instance mode, per quest; + event-abort-cleanup, served only with OF_EVENT_ABORT on, carried by no quest)");
    foreach (var id in new[] { 66207, 65856 })
    {
        var q = merged.Find(id)!;
        True(q.Trade is not null && q.Capabilities.Contains(TradeMulti.Capability) && !merged.Reachable(id), $"{id}: row, closed token, unreachable");
        True(TradeMulti.Handles(q), $"{id} is a per-npc quest");
    }
    True(merged.Find(66003)!.Trade is not null && !TradeMulti.Handles(merged.Find(66003)!) && !merged.Find(66003)!.Capabilities.Contains(TradeMulti.Capability), "66003: single row, trial file untouched");
    foreach (var q in plain.Quests.Values) Eq(plain.Reachable(q.Id), merged.Reachable(q.Id), $"reachable {q.Id} (downstream snapshot)");
    var a = Fresh(Path.Combine(Dir("lock-a"), "careers.json"), plain, 1); var b = Fresh(Path.Combine(Dir("lock-b"), "careers.json"), merged, 1);
    True(a.QuestLockInterimList().Select(x => x.QuestId).SequenceEqual(b.QuestLockInterimList().Select(x => x.QuestId)), "interim skill lock list unchanged");
});

Check("switch_needs_both_variables_read_per_call", () =>
{
    Switches(false, false); True(!TradeMulti.On, "unset");
    Switches(true, false); True(!TradeMulti.On, "multi without allow-handover");
    Switches(false, true); True(!TradeMulti.On, "allow-handover alone");
    Switches(true, true); True(TradeMulti.On, "both");
    Environment.SetEnvironmentVariable(TradeMulti.Switch, "true"); True(!TradeMulti.On, "only the exact value 1");
});

Check("legacy_65839_hand_over_is_identical_with_the_switch_off_and_on", () =>
{
    string Walk()
    {
        var r = new QuestRules(plain); var log = new ClientQuestLog(); var q = plain.Find(65839)!;
        var (p, e0) = r.Accept(log, q, 3);
        var h1 = r.HandOver(log, q, 1001541); var h2 = r.HandOver(log, q, 1001455); var h3 = r.HandOver(log, q, 1001541);
        return Ser(new object?[] { e0, h1.Ok, h1.Reason, h1.Entry, h2.Ok, h2.Reason, h2.Entry, h3.Ok, h3.Entry, r.CompleteBlock(log, q, 1001541), log });
    }
    Switches(false, true); var off = Walk();
    Switches(true, true); var on = Walk();
    Eq(off, on, "rules walk");
    True(off.Contains("\"Seq\":255"), "legacy deliver-item still advances (unchanged behaviour of a quest without a row)");
});

Check("per_npc_missing_or_invalid_table_never_falls_back_to_one_delivery", () =>
{
    var rules=new QuestRules(merged);
    foreach(var id in new[]{66207,65856})
    {
        var q=merged.Find(id)!;
        var row=q.Trade!.Trades.Single();
        var npc=row.Npcs[0].Enpc;
        var log=new ClientQuestLog();
        Switches(true,true);
        var (p,_)=rules.Accept(log,q,3);
        if(id==65856) True(rules.Talk(log,q,1002947).Ok);
        var before=Ser(log);
        void Reject(QuestDef candidate,string test)
        {
            var result=rules.HandOver(log,candidate,npc);
            True(!result.Ok && result.Entry==null,$"{id} {test} advanced to {p.Seq}");
            Eq(before,Ser(log),test);
        }
        Reject(q with {Trade=null},"missing");
        Reject(q with {Trade=q.Trade with {QuestId=id+1}},"wrong quest");
        foreach(var bad in new[]{row with {Need=1},row with {Mode="single"},
            row with {Npcs=row.Npcs.Skip(1).Append(row.Npcs[1]).ToArray()},
            row with {Npcs=row.Npcs.Select(n=>n==row.Npcs[0]?n with {PerTrade=0}:n).ToArray()},
            row with {Npcs=row.Npcs.Select(n=>n==row.Npcs[1]?n with {Enpc=999999}:n).ToArray()}})
            Reject(q with {Trade=q.Trade with {Trades=[bad]}},"invalid target or count");
        Switches(false,true);
        Reject(q,"disabled");
        Switches(true,false);
        Reject(q,"handover disabled");
    }
});

Check("per_npc_66207_every_order_advances_only_at_the_third_guard", () =>
{
    Switches(true, true);
    var q = merged.Find(66207)!;
    foreach (var order in Orders(Guards))
    {
        var r = new QuestRules(merged); var log = new ClientQuestLog();
        var (p, e0) = r.Accept(log, q, 3);
        Eq(1, e0.Seq, "accepted at seq 1");
        True(e0.Counters.GetValueOrDefault("UI8AH") == 0 && e0.Counters.GetValueOrDefault("UI8CH") == 3 && e0.Vars.SequenceEqual(new[] { 0, 0, 0x30, 0, 0, 0 }), "seed: AH 0, CH 3 " + Ser(e0));
        Eq<string?>("not-ready", r.CompleteBlock(log, q, 1003995), "report not ready");
        for (var i = 0; i < 3; i++)
        {
            var w = r.HandOver(log, q, 1003995);
            True(!w.Ok && w.Reason == "wrong-npc" && w.Entry is null, "the issuer is not a trade NPC");
            var h = r.HandOver(log, q, order[i]);
            True(h.Ok && h.Entry is not null, $"trade {i + 1} accepted ({string.Join(",", order)})");
            if (i < 2)
            {
                Eq(1, h.Entry!.Seq, "no early completion");
                Eq(i + 1, h.Entry.Counters["UI8AH"], "ToDo counter"); Eq(2 - i, h.Entry.Counters["UI8CH"], "item nibble");
                True(h.Entry.Vars.SequenceEqual(new[] { (i + 1) << 4, 0, (2 - i) << 4, 0, 0, 0 }), "var bytes " + Ser(h.Entry.Vars));
                var again = r.HandOver(log, q, order[i]);
                True(!again.Ok && again.Reason == "already-credited" && again.Entry is null, "repeat refused");
                True(TradeMulti.Done(q, p).Order().SequenceEqual(order.Take(i + 1).Order()), "done list");
            }
            else
            {
                Eq(255, h.Entry!.Seq, "third trade advances");
                True(h.Entry.Counters.Keys.SequenceEqual(new[] { "UI8CL" }) && h.Entry.Counters["UI8CL"] == 0 && h.Entry.Vars.All(v => v == 0), "seq 255 seed " + Ser(h.Entry));
                True(p.Credited is null && TradeMulti.Done(q, p).Length == 0, "credited cleared on advance");
                True(r.HandOver(log, q, order[0]) is { Ok: false, Reason: "not-a-hand-over-step" }, "no trade at the report step");
                Eq<string?>(null, r.CompleteBlock(log, q, 1003995), "report can complete");
            }
        }
    }
});

Check("refusals_change_nothing_no_item_and_not_active", () =>
{
    Switches(true, true);
    var q = merged.Find(66207)!; var r = new QuestRules(merged); var log = new ClientQuestLog();
    True(r.HandOver(log, q, Guards[0]) is { Ok: false, Reason: "not-active" }, "not active");
    var (p, _) = r.Accept(log, q, 3);
    p.Counters["UI8CH"] = 0;
    var before = Ser(log);
    True(r.HandOver(log, q, Guards[1]) is { Ok: false, Reason: "no-item", Entry: null }, "no item left");
    Eq(before, Ser(log), "log unchanged after a refusal");
});

Check("per_npc_65856_four_children_in_every_order_then_the_stalling_seq_3", () =>
{
    Switches(true, true);
    var q = merged.Find(65856)!;
    foreach (var order in Orders(Children))
    {
        var r = new QuestRules(merged); var log = new ClientQuestLog();
        var (p, e0) = r.Accept(log, q, 3);
        True(e0.Seq == 1 && e0.Counters.GetValueOrDefault("UI8BH") == 4, "seed UI8BH 4 at seq 1");
        var t = r.Talk(log, q, 1002947);
        True(t.Ok && t.Entry!.Seq == 2 && t.Entry.Counters["UI8CL"] == 4 && t.Entry.Counters["UI8AH"] == 0 && !t.Entry.Counters.ContainsKey("UI8BH"), "seq 2 carry " + Ser(t.Entry!));
        for (var i = 0; i < 4; i++)
        {
            var h = r.HandOver(log, q, order[i]);
            True(h.Ok, "trade " + i);
            Eq(i < 3 ? 2 : 3, h.Entry!.Seq, $"seq after trade {i + 1}");
            if (i < 3) True(h.Entry.Counters["UI8AH"] == i + 1 && h.Entry.Counters["UI8CL"] == 3 - i, "counters");
        }
    }
});

Check("structural_report_trades_require_confirmation_and_allow_reward_retry", () =>
{
    string[] keys = ["OF_SCENES_NEW","OF_QUEST_REPORT_TRADE",TradeMulti.HandOverSwitch];
    var old = keys.ToDictionary(k=>k,Environment.GetEnvironmentVariable);
    try
    {
        var rules = new QuestRules(plain);
        var selected = plain.Quests.Values.Where(q=>q.Step(255)?.ReportTradeNpc > 0).ToArray();
        True(selected.Length==34 && selected.Single(q=>q.Id==65982).Step(255)!.ReportTradeNpc==1000100 &&
            selected.Single(q=>q.Id==65916).Step(255)!.ReportTradeNpc==1000741, $"review structural trade coverage {selected.Length}");
        foreach(var q in selected)
        {
            var log=new ClientQuestLog();
            log.Active.Add(q.Id,new QuestProgress { Seq=255 });
            int npc=q.ReceiverNpc;
            foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
            foreach(var k in keys)
            {
                Environment.SetEnvironmentVariable(k,null);
                True(rules.CompleteBlock(log,q,npc)==null,$"legacy {q.Id} {k}");
                Environment.SetEnvironmentVariable(k,"1");
            }
            True(!rules.HandOver(log,q,npc+1).Ok && rules.CompleteBlock(log,q,npc)=="trade-first",$"wrong target {q.Id}");
            if(q.Id==69390)
            {
                log.Active[q.Id].Counters["UI8BH"]=2;
                True(!rules.HandOver(log,q,npc).Ok && rules.CompleteBlock(log,q,npc)=="trade-first","missing third egg sac");
                log.Active[q.Id].Counters["UI8BH"]=3;
            }
            if(q.Id is 65916 or 65982)
            {
                var vars=Environment.GetEnvironmentVariable(QuestVars.Switch);
                var seed=Environment.GetEnvironmentVariable(QuestVars.SeedSwitch);
                try
                {
                    Environment.SetEnvironmentVariable(QuestVars.Switch,"1");
                    Environment.SetEnvironmentVariable(QuestVars.SeedSwitch,null);
                    log.Active[q.Id].Counters["UI8BL"]=1;
                    True(!rules.HandOver(log,q,npc).Ok && rules.CompleteBlock(log,q,npc)=="trade-first",$"wrong letter for {q.Id}");
                    log.Active[q.Id].Counters.Clear();
                    log.Active[q.Id].Counters[q.Id==65982?"UI8BH":"UI8CH"]=1;
                }
                finally
                {
                    Environment.SetEnvironmentVariable(QuestVars.Switch,vars);
                    Environment.SetEnvironmentVariable(QuestVars.SeedSwitch,seed);
                }
            }
            True(rules.HandOver(log,q,npc).Ok && rules.CompleteBlock(log,q,npc)==null,$"confirmed {q.Id}");
            True(rules.HandOver(log,q,npc).Ok && rules.CompleteBlock(log,q,npc)==null,$"retry {q.Id}");
        }
    }
    finally { foreach(var pair in old) Environment.SetEnvironmentVariable(pair.Key,pair.Value); }
});

Check("single_report_trade_66003_trade_first_then_complete_off_is_legacy", () =>
{
    (QuestRules R, ClientQuestLog Log, QuestDef Q, QuestProgress P) At255()
    {
        var r = new QuestRules(merged); var log = new ClientQuestLog(); var q = merged.Find(66003)!;
        var (p, _) = r.Accept(log, q, 3);
        True(r.Talk(log, q, 1002629).Ok, "talk");
        foreach (var e in new[] { 2001237, 2001238, 2001239 }) True(r.Interact(log, q, e).Ok, "soil " + e);
        Eq(255, p.Seq, "report step");
        return (r, log, q, p);
    }
    Switches(true, true);
    var (r, log, q, p) = At255();
    Eq(3, p.Counters.GetValueOrDefault("UI8BH"), "carry seed UI8BH 3");
    Eq<string?>("trade-first", r.CompleteBlock(log, q, 1002631), "complete before the trade");
    True(r.HandOver(log, q, 1002629) is { Ok: false, Reason: "wrong-npc" }, "only the report NPC");
    var h = r.HandOver(log, q, 1002631);
    True(h.Ok && h.Entry!.Seq == 255 && h.Entry.Counters["UI8BH"] == 0, "trade accepted, single never advances " + Ser(h.Entry!));
    True(r.HandOver(log, q, 1002631) is { Ok: false, Reason: "already-credited" }, "once");
    Eq<string?>(null, r.CompleteBlock(log, q, 1002631), "complete after the trade");
    Switches(false, true);
    var (r2, log2, q2, p2) = At255();
    Eq(0, p2.Counters.GetValueOrDefault("UI8BH"), "off: no seed");
    Eq<string?>(null, r2.CompleteBlock(log2, q2, 1002631), "off: completes as before");
    var legacy = r2.HandOver(log2, q2, 1002631);
    True(legacy.Ok && legacy.Entry!.Seq == 255, "off: legacy acknowledge on the report step");
});

Check("credited_survives_a_json_round_trip_of_the_log", () =>
{
    Switches(true, true);
    var q = merged.Find(66207)!; var r = new QuestRules(merged); var log = new ClientQuestLog();
    r.Accept(log, q, 3); r.HandOver(log, q, Guards[1]);
    var back = JsonSerializer.Deserialize<ClientQuestLog>(Ser(log))!;
    True(back.Active[66207].Credited!.SequenceEqual(new long[] { Guards[1] }), "credited kept");
    True(r.HandOver(back, q, Guards[1]) is { Ok: false, Reason: "already-credited" }, "refused after reload");
    var fresh = new ClientQuestLog(); r.Accept(fresh, merged.Find(65839)!, 3);
    True(!Ser(fresh).Contains("Credited"), "a log without credits still writes no Credited key");
});

Check("host_off_refuses_trade_multi_off_and_keeps_the_answer_shape", () =>
{
    Switches(false, true);
    var path = Path.Combine(Dir("host-off"), "careers.json");
    var s = Fresh(path, merged, 4, 66131, 66086);
    var said = new List<string>(); var host = new QuestHost(s, _ => Op(), said.Add);
    True((bool)Msg(host, "accept", 66207, ",\"npc\":1003995")["accepted"]!, "accept (TEST AID path: accept never checks capabilities)");
    var h = Msg(host, "hand-over", 66207, ",\"npc\":" + Guards[0]);
    True(!(bool)h["accepted"]! && (string)h["reason"]! == "trade-multi-off", "reason " + h["reason"]);
    Eq(1, SeqOf(s, 66207), "quest unchanged");
    True(h.Select(kv => kv.Key).SequenceEqual(OldKeys), "answer keys " + string.Join(",", h.Select(kv => kv.Key)));
    Switches(false, false);
    True((string)Msg(host, "hand-over", 66207, ",\"npc\":" + Guards[0])["reason"]! == "trade-multi-off", "without allow-handover too");
    Switches(false, true);
    True((bool)Msg(host, "accept", 65839, ",\"npc\":1001500")["accepted"]!, "accept 65839");
    var legacy = Msg(host, "hand-over", 65839, ",\"npc\":1001455");
    True((bool)legacy["accepted"]! && (int)legacy["entry"]!["seq"]! == 255 && legacy.Select(kv => kv.Key).SequenceEqual(OldKeys), "legacy hand-over unchanged: " + legacy.ToJsonString());
    Switches(true, true);
    var legacyOn = Msg(host, "complete", 65839, ",\"npc\":1001541");
    True(legacyOn.Select(kv => kv.Key).SequenceEqual(OldKeys), "a quest without a row never gets tradeDone");
});

Check("multi_delivery_replay_and_character_isolation_after_reload", () =>
{
    Switches(true,true);
    var path=Path.Combine(Dir("receipts"),"synthetic.json");
    var s=Fresh(path,merged,4,66131);
    True(s.QuestAccept(Op(),66207,1003995).Accepted,"accept");
    var op=Op();
    var first=s.QuestHandOver(op,66207,Guards[1]);
    True(first.Accepted && first.TradeDone is [1004600],"one receipt");
    s=Reopen(path,merged);
    var before=Ser(s.GetQuestSnapshot(Op()));
    Eq(Ser(first),Ser(s.QuestHandOver(op,66207,Guards[1])),"same request after reload");
    void Refused(Operation request,int npc,string reason)
    {
        try { s.QuestHandOver(request,66207,npc); }
        catch(RuleException ex) when(ex.Code==reason) { return; }
        throw new Exception($"expected {reason}");
    }
    Refused(op,Guards[0],"operation-conflict");
    Refused(op with { CharacterId="other" },Guards[1],"operation-conflict");
    Refused(op with { OwnerId="other" },Guards[1],"character-owner-mismatch");
    Eq(before,Ser(s.GetQuestSnapshot(Op())),"replay and conflicts leave progress unchanged");
    True(s.QuestHandOver(Op(),66207,Guards[0]).TradeDone is [1004599,1004600],"second distinct recipient");
    Eq(1,SeqOf(s,66207),"still one left");
    True(s.QuestHandOver(Op(),66207,Guards[2]).Accepted,"last distinct recipient");
    Eq(255,SeqOf(s,66207),"ready to report");
});

Check("host_on_three_deliveries_then_reward_and_the_save_keeps_the_credits", () =>
{
    Switches(true, true);
    var path = Path.Combine(Dir("host-on"), "careers.json");
    var s = Fresh(path, merged, 4, 66131);
    var host = new QuestHost(s, _ => Op(), _ => { });
    var a = Msg(host, "accept", 66207, ",\"npc\":1003995");
    True((bool)a["accepted"]! && (int)a["entry"]!["counters"]!["UI8CH"]! == 3, "accept seeds the item nibble " + a.ToJsonString());
    var h1 = Msg(host, "hand-over", 66207, ",\"npc\":" + Guards[1]);
    True((bool)h1["accepted"]! && (int)h1["entry"]!["seq"]! == 1 && h1["tradeDone"]!.AsArray().Select(x => (int)x!).SequenceEqual(new[] { Guards[1] }), "first: " + h1.ToJsonString());
    True(h1.Select(kv => kv.Key).SequenceEqual(OldKeys.Append("tradeDone")), "the only new key is tradeDone");
    var s2 = Reopen(path, merged); var host2 = new QuestHost(s2, _ => Op(), _ => { });
    var again = Msg(host2, "hand-over", 66207, ",\"npc\":" + Guards[1]);
    True(!(bool)again["accepted"]! && (string)again["reason"]! == "already-credited" && again["tradeDone"]!.AsArray().Count == 1, "after reload: " + again.ToJsonString());
    True((string)Msg(host2, "complete", 66207, ",\"npc\":1003995")["reason"]! == "not-ready", "no early completion");
    var h2 = Msg(host2, "hand-over", 66207, ",\"npc\":" + Guards[0]);
    var h3 = Msg(host2, "hand-over", 66207, ",\"npc\":" + Guards[2]);
    True((int)h2["entry"]!["seq"]! == 1 && (int)h3["entry"]!["seq"]! == 255 && h3["tradeDone"]!.AsArray().Count == 0, "third advances: " + h3.ToJsonString());
    var c = Msg(host2, "complete", 66207, ",\"npc\":1003995");
    True((bool)c["accepted"]! && (bool)c["completeFlag"]! && c["reward"] is not null, "reward: " + c.ToJsonString());
    True(s2.GetQuestSnapshot(Op()).Completed.Contains(66207), "completed");
});

Console.WriteLine($"TRADE MULTI CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
