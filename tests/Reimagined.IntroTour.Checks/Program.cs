// E26-intro engineering checks (switch OF_QUEST_INTRO, default off): IntroTour.cs, RunService.IntroTour.cs and the three guarded arms of
// QuestHost.cs. They read the project data (read-only) and write saves only under REIMAGINED_INTRO_TMP (default work/e26/tmp/intro-checks).
// Nothing here was run in the original client. The opening exit on accept is checked at Bridge level by the OriginalFront self-test.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_INTRO_TMP") ?? Path.Combine(project, "work", "e26", "tmp", "intro-checks");
if (!tmpRoot.Replace('\\', '/').Contains("/tmp/")) { Console.WriteLine("refusing to write outside a tmp directory: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var table = IntroTourTable.Load(project);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

var seq = 0;
Operation Op() => new("iop-" + ++seq, "owner", "character");
string FreshSave(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return Path.Combine(d, "careers.json"); }
RunService Fresh(string tag, string job, bool intro)
{
    var s = new RunService(skills, FreshSave(tag));
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    if (intro) s.AttachIntroTour(table);
    s.CreateCharacter(Op(), job);
    return s;
}
QuestDef Q(int id) => quests.Find(id)!;
string JobOf(int questId) => QuestCatalog.ClassJobIds.First(kv => kv.Value == Q(questId).StartClassJobId).Key;
// the previous main quest is granted (the test aid of the rules); 65643 is not in playable.json, so Limsa has no other way today
RunService Ready(string tag, int questId, bool intro = true)
{
    var s = Fresh(tag, JobOf(questId), intro);
    s.QuestGrant(Op(), Q(questId).Previous.ToList());
    return s;
}
int Nib(QuestEntry e, string counter) { var i = Array.IndexOf(QuestCatalog.CounterNames, counter); return (e.Vars[i / 2] >> (4 * (i % 2))) & 0xF; }
QuestOutcome Todo(RunService s, IntroTourQuest r, string kind) => kind switch
{
    "aetheryte" => s.QuestIntroTodo(Op(), r.QuestId, kind, 0, r.AetheryteId),
    "guild" => s.QuestIntroTodo(Op(), r.QuestId, kind, r.GuildNpc, 0),
    _ => s.QuestIntroTodo(Op(), r.QuestId, kind, r.MerchantNpc, 0)
};
string CounterOf(IntroTourQuest r, string kind) => kind switch { "aetheryte" => r.AetheryteCounter, "guild" => r.GuildCounter, _ => r.MerchantCounter };
int[] eight = [65621, 65644, 65645, 65659, 65660, 66104, 66105, 66106];
string[][] orders = [["aetheryte", "guild", "merchant"], ["aetheryte", "merchant", "guild"], ["guild", "aetheryte", "merchant"], ["guild", "merchant", "aetheryte"],
    ["merchant", "aetheryte", "guild"], ["merchant", "guild", "aetheryte"]];

// ------------------------------------------------------------------------------------------------------ data
Check("table_lists_the_eight_attune_quests_with_four_distinct_counters_each", () =>
{
    True(table.Quests.Keys.Order().SequenceEqual(eight), string.Join(",", table.Quests.Keys.Order()));
    True(eight.SequenceEqual(quests.Quests.Values.Where(q => q.Capabilities.Contains("attune")).Select(q => q.Id).Order()), "= playable.json capability attune");
    foreach (var r in table.Quests.Values)
    {
        var q = Q(r.QuestId);
        var st = q.Step(1)!;
        True(st.Type == "attune-aetheryte" && st.TargetNpcs.Order().SequenceEqual(new[] { r.GuildNpc, r.MerchantNpc }.Order()), $"{r.QuestId} seq 1 targets");
        True(q.NextSeq(1) == 255 && q.Step(255)!.Type == "report", $"{r.QuestId} 1 -> 255");
        Eq(4, r.TodoCounters.Append(r.ItemCounter).Distinct().Count(), $"{r.QuestId} counters");
        Eq("UI8CH", r.ItemCounter, $"{r.QuestId} item counter");
    }
});

Check("todo_counters_differ_by_city", () =>
{
    (string, string, string) C(int id) { var r = table.Find(id)!; return (r.AetheryteCounter, r.GuildCounter, r.MerchantCounter); }
    Eq(("UI8BL", "UI8AL", "UI8BH"), C(66104), "uldah"); Eq(C(66104), C(66105)); Eq(C(66104), C(66106));
    Eq(("UI8AL", "UI8BH", "UI8BL"), C(65621), "gridania"); Eq(C(65621), C(65659)); Eq(C(65621), C(65660));
    Eq(("UI8BL", "UI8AL", "UI8BH"), C(65644), "limsa");
    Eq(9, table.Find(66104)!.AetheryteId); Eq(2, table.Find(65621)!.AetheryteId); Eq(8, table.Find(65644)!.AetheryteId);
});

Check("missing_or_broken_table_file_is_an_empty_table_with_an_issue", () =>
{
    var issues = new List<string>();
    var none = IntroTourTable.Load(Path.Combine(tmpRoot, "no-such-root"), issues);
    True(none.Quests.Count == 0 && issues.Count == 1 && issues[0].Contains("missing"), string.Join("|", issues));
    var root = Path.Combine(tmpRoot, "broken-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(Path.Combine(root, "data/original-client/quests"));
    File.WriteAllText(Path.Combine(root, IntroTourTable.RelativePath), "{\"quests\":[{\"questId\":1}]}");
    issues.Clear();
    True(IntroTourTable.Load(root, issues).Quests.Count == 0 && issues.Count == 1, "broken file -> empty + issue: " + string.Join("|", issues));
});

Check("switch_is_read_from_the_environment_on_every_call_and_attach_is_per_service", () =>
{
    var before = Environment.GetEnvironmentVariable(IntroTourTable.Switch);
    try
    {
        Environment.SetEnvironmentVariable(IntroTourTable.Switch, null); True(!IntroTourTable.SwitchOn, "unset = off");
        Environment.SetEnvironmentVariable(IntroTourTable.Switch, "1"); True(IntroTourTable.SwitchOn, "1 = on");
        // the environment alone changes nothing in a service: only AttachIntroTour does
        var s = Fresh("env", "GLA", intro: false);
        True(!s.IntroHandles(66104), "no table attached = not handled even with the variable set");
        Environment.SetEnvironmentVariable(IntroTourTable.Switch, "0"); True(!IntroTourTable.SwitchOn, "0 = off");
    }
    finally { Environment.SetEnvironmentVariable(IntroTourTable.Switch, before); }
    var on = Fresh("attach", "GLA", intro: true);
    True(on.IntroHandles(66104) && !on.IntroHandles(66130) && on.IntroHandles(65645) && !on.IntroHandles(65643), "table quests only");
    on.AttachIntroTour(null); True(!on.IntroHandles(66104), "detached");
});

// ------------------------------------------------------------------------------------------------------ accept
Check("intro_accept_is_one_mutation_that_sets_the_event_item_counter", () =>
{
    foreach (var id in eight)
    {
        var r = table.Find(id)!;
        var s = Ready("accept", id);
        var o = s.QuestIntroAccept(Op(), id, Q(id).IssuerNpc);
        True(o.Accepted && o.Op == "accept" && o.Entry is { Seq: 1 } && o.Slot == 0, $"{id} accept {o.Reason}");
        Eq(1, Nib(o.Entry!, r.ItemCounter), $"{id} {r.ItemCounter}");
        True(o.Entry!.Counters.Count == 1 && o.Entry.Vars.Sum() == 0x10, $"{id} only the item counter: {string.Join(",", o.Entry.Vars)}");
        var snap = s.GetQuestSnapshot(Op()).Active.Single();
        True(snap.Vars.SequenceEqual(o.Entry.Vars) && snap.Seq == 1, $"{id} the saved entry is the answered entry");
    }
});

Check("intro_accept_refuses_exactly_what_the_normal_accept_refuses", () =>
{
    foreach (var id in new[] { 66104, 65621, 65644 })
    {
        var q = Q(id);
        // no prerequisite, wrong NPC, wrong start class, repeat: same reason from both paths
        var a = Fresh("ref-a", JobOf(id), intro: true); var b = Fresh("ref-b", JobOf(id), intro: false);
        Eq(b.QuestAccept(Op(), id, q.IssuerNpc).Reason, a.QuestIntroAccept(Op(), id, q.IssuerNpc).Reason, $"{id} prerequisite");
        a.QuestGrant(Op(), q.Previous.ToList()); b.QuestGrant(Op(), q.Previous.ToList());
        Eq(b.QuestAccept(Op(), id, q.IssuerNpc + 1).Reason, a.QuestIntroAccept(Op(), id, q.IssuerNpc + 1).Reason, $"{id} wrong npc");
        True(a.QuestIntroAccept(Op(), id, q.IssuerNpc).Accepted && b.QuestAccept(Op(), id, q.IssuerNpc).Accepted, $"{id} accept");
        Eq(b.QuestAccept(Op(), id, q.IssuerNpc).Reason, a.QuestIntroAccept(Op(), id, q.IssuerNpc).Reason, $"{id} repeat");
        var other = id == 66104 ? "THM" : "GLA";
        var c = Fresh("ref-c", other, intro: true); var d = Fresh("ref-d", other, intro: false);
        c.QuestGrant(Op(), q.Previous.ToList()); d.QuestGrant(Op(), q.Previous.ToList());
        var rc = c.QuestIntroAccept(Op(), id, q.IssuerNpc); var rd = d.QuestAccept(Op(), id, q.IssuerNpc);
        True(!rc.Accepted && rc.Reason == rd.Reason, $"{id} other start class: {rc.Reason} vs {rd.Reason}");
    }
    var n = Fresh("ref-n", "GLA", intro: true);
    Eq("not-an-intro-quest", n.QuestIntroAccept(Op(), 66130, Q(66130).IssuerNpc).Reason, "a quest outside the table");
});

Check("a_repeated_operation_id_replays_the_same_answer_without_a_second_effect", () =>
{
    var r = table.Find(66104)!;
    var s = Ready("replay", 66104);
    s.QuestIntroAccept(Op(), 66104, Q(66104).IssuerNpc);
    var op = Op();
    var first = s.QuestIntroTodo(op, 66104, "guild", r.GuildNpc, 0);
    var again = s.QuestIntroTodo(op, 66104, "guild", r.GuildNpc, 0);
    True(first.Accepted && again.Accepted && first.Entry!.Vars.SequenceEqual(again.Entry!.Vars), "replayed answer");
    Eq("already-credited", s.QuestIntroTodo(Op(), 66104, "guild", r.GuildNpc, 0).Reason, "a NEW operation is refused");
});

// ------------------------------------------------------------------------------------------------------ ToDos
Check("three_todos_in_every_order_reach_255_only_on_the_third_for_all_eight_quests", () =>
{
    var runs = 0;
    foreach (var id in eight)
        foreach (var order in id is 66104 or 65621 or 65644 or 65645 ? orders : [orders[eight.ToList().IndexOf(id) % 6]])
        {
            var r = table.Find(id)!;
            var s = Ready("order", id);
            True(s.QuestIntroAccept(Op(), id, Q(id).IssuerNpc).Accepted, $"{id} accept");
            True(s.AetheryteAttune(Op(), r.AetheryteId).Accepted, "attune");
            var done = new List<string>();
            foreach (var kind in order)
            {
                var o = Todo(s, r, kind);
                done.Add(kind);
                True(o.Accepted && o.Op == "intro-todo" && o.Entry is not null, $"{id} {string.Join(">", order)} {kind}: {o.Reason}");
                if (done.Count < 3)
                {
                    Eq(1, o.Entry!.Seq, $"{id} {string.Join(">", done)} seq");
                    foreach (var k in new[] { "aetheryte", "guild", "merchant" }) Eq(done.Contains(k) ? 1 : 0, Nib(o.Entry, CounterOf(r, k)), $"{id} {string.Join(">", done)} {k}");
                    Eq(done.Contains("merchant") ? 0 : 1, Nib(o.Entry, r.ItemCounter), $"{id} {string.Join(">", done)} item count");
                }
                else True(o.Entry!.Seq == 255 && o.Entry.Vars.All(v => v == 0) && o.Entry.Counters.Count == 0, $"{id} third ToDo -> 255 cleared: seq {o.Entry.Seq}");
            }
            var fin = s.QuestComplete(Op(), id, Q(id).ReceiverNpc, 0);
            True(fin.Accepted && fin.CompleteFlag && fin.Reward is { Gil: 107 }, $"{id} report: {fin.Reason}");
            runs++;
        }
    Eq(28, runs, "4 quests x 6 orders + 4 quests x 1 order");
});

Check("todo_refusals", () =>
{
    var r = table.Find(66104)!; var q = Q(66104);
    var s = Ready("refuse", 66104);
    Eq("not-active", s.QuestIntroTodo(Op(), 66104, "guild", r.GuildNpc, 0).Reason);
    s.QuestIntroAccept(Op(), 66104, q.IssuerNpc);
    Eq("attune-first", s.QuestIntroTodo(Op(), 66104, "aetheryte", 0, r.AetheryteId).Reason, "not attuned yet");
    s.AetheryteAttune(Op(), 33);       // another aetheryte of the city (a shard) is not the quest's
    Eq("attune-first", s.QuestIntroTodo(Op(), 66104, "aetheryte", 0, r.AetheryteId).Reason, "only a shard attuned");
    Eq("wrong-aetheryte", s.QuestIntroTodo(Op(), 66104, "aetheryte", 0, 33).Reason);
    Eq("wrong-aetheryte", s.QuestIntroTodo(Op(), 66104, "aetheryte", 0, 2).Reason, "Gridania's aetheryte");
    Eq("wrong-npc", s.QuestIntroTodo(Op(), 66104, "guild", r.MerchantNpc, 0).Reason);
    Eq("wrong-npc", s.QuestIntroTodo(Op(), 66104, "merchant", r.GuildNpc, 0).Reason);
    Eq("wrong-npc", s.QuestIntroTodo(Op(), 66104, "guild", table.Find(66105)!.GuildNpc, 0).Reason, "the guild NPC of another variant");
    Eq("bad-kind", s.QuestIntroTodo(Op(), 66104, "report", r.GuildNpc, 0).Reason);
    Eq("not-an-intro-quest", s.QuestIntroTodo(Op(), 66130, "guild", r.GuildNpc, 0).Reason);
    var e = s.GetQuestSnapshot(Op()).Active.Single();
    True(e.Seq == 1 && e.Vars.Sum() == 0x10, "no refusal changed the entry: " + string.Join(",", e.Vars));
    s.AetheryteAttune(Op(), r.AetheryteId);
    foreach (var k in new[] { "aetheryte", "guild" }) True(Todo(s, r, k).Accepted, k);
    Eq("already-credited", Todo(s, r, "guild").Reason); Eq("already-credited", Todo(s, r, "aetheryte").Reason);
    True(Todo(s, r, "merchant").Accepted, "third");
    Eq("not-at-intro-step", Todo(s, r, "merchant").Reason, "at 255");
});

Check("item_counter_is_repaired_by_the_next_todo", () =>
{
    // an entry accepted through the normal accept (no item counter) still gets a consistent item count on its first ToDo
    var r = table.Find(65621)!;
    var s = Ready("heal", 65621);
    True(s.QuestAccept(Op(), 65621, Q(65621).IssuerNpc).Accepted, "normal accept");
    var o = Todo(s, r, "guild");
    True(o.Accepted && Nib(o.Entry!, r.ItemCounter) == 1 && Nib(o.Entry!, r.GuildCounter) == 1, "guild ToDo sets the held item");
});

// ------------------------------------------------------------------------------------------------------ host answers (QuestHost JSON)
string Js(object? o) => JsonSerializer.Serialize(o);
JsonObject M(string op, int quest, int npc, string? kind = null, int aetheryte = 0)
{
    var m = new JsonObject { ["type"] = "quest-op", ["ctx"] = 5L, ["op"] = op, ["questId"] = quest, ["npc"] = npc };
    if (kind is not null) { m["kind"] = kind; m["aetheryte"] = aetheryte; }
    return m;
}
QuestHost Host(RunService s, List<string> said) => new(s, _ => Op(), said.Add);

Check("host_without_a_table_answers_accept_talk_hand_over_and_intro_todo_as_before", () =>
{
    // "before" = a service that never saw the table; "detached" = attached and detached again; "never" must equal "detached" byte for byte,
    // and the reasons are the ones of the code before this change (the talk op still advances straight to 255 there: the hole the switch closes)
    string Run(RunService s)
    {
        var r = table.Find(66104)!; var said = new List<string>(); var h = Host(s, said);
        var outp = new List<string>
        {
            Js(h.Handle(M("intro-todo", 66104, r.GuildNpc, "guild"))),
            Js(h.Handle(M("accept", 66104, Q(66104).IssuerNpc))),
            Js(h.Handle(M("intro-todo", 66104, r.GuildNpc, "guild"))),
            Js(h.Handle(M("hand-over", 66104, r.MerchantNpc))),
            Js(h.Handle(M("talk", 66104, r.GuildNpc))),
            Js(h.Handle(new JsonObject { ["type"] = "aetheryte-op", ["ctx"] = 6L, ["op"] = "attune", ["id"] = 9 })),
            Js(h.Handle(M("talk", 66104, r.GuildNpc))),
        };
        return string.Join("\n", outp.Concat(said));
    }
    var handover = Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER");
    Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER", null);
    try
    {
        var never = Ready("host-never", 66104, intro: false);
        var detached = Ready("host-detached", 66104, intro: true); detached.AttachIntroTour(null);
        var a = Run(never); var b = Run(detached);
        Eq(a, b, "never attached vs detached");
        var lines = a.Split('\n');
        True(lines[0].Contains("\"reason\":\"unknown-op\"") && lines[2].Contains("\"reason\":\"unknown-op\""), "intro-todo is an unknown op: " + lines[0]);
        True(lines[1].Contains("\"accepted\":true") && lines[1].Contains("\"vars\":[0,0,0,0,0,0]") && lines[1].Contains("\"counters\":{}"), "accept without item counter: " + lines[1]);
        True(lines[3].Contains("\"reason\":\"hand-over-disabled\""), lines[3]);
        True(lines[4].Contains("\"reason\":\"attune-first\""), lines[4]);
        True(lines[6].Contains("\"accepted\":true") && lines[6].Contains("\"seq\":255"), "old talk rule advances to 255 after any attunement: " + lines[6]);
    }
    finally { Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER", handover); }
});

Check("host_with_the_table_serves_accept_and_intro_todo_refuses_talk_and_leaves_other_quests_alone", () =>
{
    var r = table.Find(66104)!; var said = new List<string>();
    var s = Ready("host-on", 66104); var h = Host(s, said);
    var off = Ready("host-off", 66104, intro: false); var hOff = Host(off, []);
    var acc = JsonNode.Parse(Js(h.Handle(M("accept", 66104, Q(66104).IssuerNpc))))!.AsObject();
    var accOff = JsonNode.Parse(Js(hOff.Handle(M("accept", 66104, Q(66104).IssuerNpc))))!.AsObject();
    True(acc.Select(kv => kv.Key).SequenceEqual(accOff.Select(kv => kv.Key)), "same message keys as the normal accept answer");
    True((string?)acc["op"] == "accept" && (string?)acc["type"] == "quest-result" && (long)acc["ctx"]! == 5 && acc["accepted"]!.GetValue<bool>(), acc.ToJsonString());
    True(acc["entry"]!["vars"]!.ToJsonString() == "[0,0,16,0,0,0]" && (int)acc["entry"]!["counters"]!["UI8CH"]! == 1, "UI8CH = 1 in the one answer: " + acc["entry"]!.ToJsonString());
    var talk = Js(h.Handle(M("talk", 66104, r.GuildNpc)));
    True(talk.Contains("\"accepted\":false") && talk.Contains("\"reason\":\"intro-uses-todo-op\""), talk);
    var g = Js(h.Handle(M("intro-todo", 66104, r.GuildNpc, "guild")));
    True(g.Contains("\"op\":\"intro-todo\"") && g.Contains("\"accepted\":true") && g.Contains("\"vars\":[1,0,16,0,0,0]"), g);
    var bad = Js(h.Handle(M("intro-todo", 66104, r.GuildNpc, null)));        // no kind field
    True(bad.Contains("\"reason\":\"bad-kind\""), bad);
    True(said.Any(x => x.Contains("talk 66104 refused: intro-uses-todo-op")), "refusals are logged: " + string.Join("|", said));
    // a quest outside the table goes through the unchanged arms on both hosts
    var s2 = Fresh("host-other", "THM", intro: true); var s3 = Fresh("host-other-off", "THM", intro: false);
    var q = Q(65881);
    Eq(Js(Host(s3, []).Handle(M("accept", 65881, q.IssuerNpc))), Js(Host(s2, []).Handle(M("accept", 65881, q.IssuerNpc))), "65881 accept");
    Eq(Js(Host(s3, []).Handle(M("intro-todo", 65881, q.IssuerNpc, "guild"))), Js(Host(s2, []).Handle(M("intro-todo", 65881, q.IssuerNpc, "guild"))), "intro-todo for a normal quest = unknown-op");
});

// ------------------------------------------------------------------------------------------------------ start line
Check("quest_switch_line_lists_every_switch_with_a_dash_for_unset", () =>
{
    var env = new Dictionary<string, string?> { ["OF_QUEST_INTRO"] = "1", ["OF_OPENING"] = "1", ["OF_SCENES_NEW"] = "1", ["OF_QUEST_CUTSCENE_FLAGS"] = "0", ["OF_EVENTS"] = "" };
    Eq("QUEST switches: OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_ALLOW_HANDOVER=- OF_QUEST_CUTSCENE_FLAGS=0 OF_QUEST_TEST_AID=- " +
       "OF_QUEST_LOCK_INTERIM=- OF_QUEST_EXP_V0=- OF_NO_QUESTS=- OF_EVENTS=- "
       + "OF_QUEST_VARS=- OF_QUEST_VARS_COMPLETE=- OF_QUEST_VARS_SEED=- OF_QUEST_VARS_ADVANCE=- OF_QUEST_VARS_RETALK=- "
       + "OF_QB_PROMPT=- OF_QB_PROMPT_WIRE=-", QuestSwitches.Line(k => env.GetValueOrDefault(k)));   // E28 build-2: + the qb-entry-ct9003 switches
    True(QuestSwitches.Line().StartsWith("QUEST switches: OF_QUEST_INTRO=", StringComparison.Ordinal), "environment form");
});

// ------------------------------------------------------------------------------------------------------ stations 3-4 (what blocks them after the intro quest)
Check("after_the_intro_quest_station_3_is_blocked_only_by_level_4", () =>
{
    foreach (var (first, intro, station, job) in new[] { (66130, 66104, 66131, "GLA"), (65575, 65621, 65564, "LNC") })
    {
        var r = table.Find(intro)!;
        var s = Fresh("station", job, intro: true);
        True(s.QuestAccept(Op(), first, Q(first).IssuerNpc).Accepted && s.QuestComplete(Op(), first, Q(first).ReceiverNpc, 0).Accepted, $"{first} done");
        True(s.QuestIntroAccept(Op(), intro, Q(intro).IssuerNpc).Accepted, $"{intro} accept");
        s.AetheryteAttune(Op(), r.AetheryteId);
        foreach (var k in orders[0]) True(Todo(s, r, k).Accepted, k);
        var fin = s.QuestComplete(Op(), intro, Q(intro).ReceiverNpc, 0);
        var snap = s.GetQuestSnapshot(Op());
        var next = s.QuestAccept(Op(), station, Q(station).IssuerNpc);
        Console.WriteLine($"  MEASURED (rules): {job} after {first} + {intro}: level {snap.Level}, gil {fin.Reward!.GilAfter}; accept {station} (level {Q(station).Level}) -> {(next.Accepted ? "accepted" : next.Reason)}");
        True(fin.Accepted && snap.Level == 3 && fin.Reward.GilAfter == 210, $"level {snap.Level} gil {fin.Reward.GilAfter}");
        True(!next.Accepted && next.Reason == "level", $"station {station}: {next.Reason}");
    }
    True(new[] { 66131, 65564, 65998, 65737, 65999 }.All(id => Q(id).Level == 4 && Q(id).Capabilities.Count == 0), "stations 3-4 are level 4 without capabilities");
    True(quests.Find(65643) is null && quests.Find(65645) is not null && quests.Find(66207) is null, "65645 listed, 65643 / 66207 not listed");
});

Console.WriteLine($"INTRO TOUR CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
