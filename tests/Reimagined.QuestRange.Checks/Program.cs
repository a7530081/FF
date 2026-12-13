// E26-ranges part A engineering checks (switch OF_QUEST_RANGE, default off): RunService.QuestRange.cs and the one guarded arm of
// QuestHost.cs. They read the project data (read-only) and write only under REIMAGINED_RANGE_TMP (default work/e26/tmp/range-checks).
// Nothing here was run in the original client. The effect "set the gate counter" is an INFERRED TRIAL (see RunService.QuestRange.cs).
//
// Fixture: the only range quest of playable.json is 66608 蒼天之龍騎士 (level 50 job quest; its seq 1 is the range step). The checks load
// a COPY of playable.json in which that one quest is made acceptable for a new character (level 1, no prerequisite, no class) and, for
// the counter-collision checks, its seq 1 gets a ToDo quantity or a kill on the gate counter. The copies live in the tmp directory only.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_RANGE_TMP") ?? Path.Combine(project, "work", "e26", "tmp", "range-checks");
if (!tmpRoot.Replace('\\', '/').Contains("/tmp/")) { Console.WriteLine("refusing to write outside a tmp directory: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var playable = Path.Combine(project, "data/original-client/quests/playable.json");
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var table = QuestRangeTable.Load(project);
var failed = 0; var total = 0;
const int Quest = 66608, Row = 4307802, Issuer = 1006748, Eobj = 2002426;
const string Gate = "UI8AL";

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

var seq = 0;
Operation Op() => new("rop-" + ++seq, "owner", "character");
string Dir(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return d; }
string Js(object? o) => JsonSerializer.Serialize(o);

// the fixture catalogs (copies of playable.json with quest 66608 edited; see the header)
QuestCatalog Fixture(string tag, Action<JsonObject>? step1 = null)
{
    var doc = JsonNode.Parse(File.ReadAllText(playable))!.AsObject();
    var q = doc["quests"]!.AsArray().Select(x => x!.AsObject()).Single(x => (int)x["questId"]! == Quest);
    q["level"] = 1;
    var req = q["requirements"]!.AsObject();
    req["previous"] = new JsonArray(); req["categoryName"] = "所有職業"; req["startClassJobId"] = null;
    var s1 = q["steps"]!.AsArray().Select(x => x!.AsObject()).Single(x => (int)x["seq"]! == 1);
    step1?.Invoke(s1);
    var path = Path.Combine(Dir("fixture-" + tag), "playable-fixture.json");
    File.WriteAllText(path, doc.ToJsonString());
    return QuestCatalog.Load(path);
}
var plain = Fixture("plain");
var todoQty = Fixture("todo", s => s["todos"] = new JsonArray(new JsonObject { ["index"] = 0, ["text"] = "fixture", ["qty"] = 3, ["counter"] = Gate, ["counterMax"] = 3 }));
var killOn = Fixture("kill", s => s["kills"] = new JsonArray(new JsonObject { ["bnpcNameId"] = 1, ["name"] = "fixture", ["qty"] = 2, ["counter"] = Gate }));

RunService Fresh(string tag, QuestCatalog quests, QuestRangeTable? ranges)
{
    var s = new RunService(skills, Path.Combine(Dir(tag), "careers.json"));
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    if (ranges is not null) s.AttachQuestRange(ranges);
    s.CreateCharacter(Op(), "THM");
    return s;
}
int Nib(QuestEntry e, string counter) { var i = Array.IndexOf(QuestCatalog.CounterNames, counter); return (e.Vars[i / 2] >> (4 * (i % 2))) & 0xF; }
QuestRangeRow R(int seqNo, int type, string? counter, string effect, int row = Row) => new(Quest, seqNo, row, type, 155, counter, counter is null ? 0 : 1, effect);
QuestHost Host(RunService s, List<string> said) => new(s, _ => Op(), said.Add);
JsonObject M(int quest, int row) => new() { ["type"] = "quest-op", ["ctx"] = 0L, ["op"] = "range", ["questId"] = quest, ["levelRow"] = row, ["source"] = "client", ["arg"] = row };

// ------------------------------------------------------------------------------------------------------ data
Check("table_has_91_rows_of_55_quests_21_with_the_trial_counter_effect", () =>
{
    Eq(91, table.Rows.Count, "rows");
    Eq(55, table.Rows.Select(r => r.QuestId).Distinct().Count(), "quests");
    Eq(70, table.Rows.Select(r => (r.QuestId, r.Seq)).Distinct().Count(), "steps");
    Eq(1, table.Rows.Count(r => r.EventType == 11), "outside-range rows");
    foreach (var (id,level,gate) in new[]{(65628,4195892,"UI8BL"),(66218,4126799,"UI8BH"),(66448,4333660,"UI8BH"),(66519,4330077,"UI8BH")})
    {
        var direct=table.Find(id,level).Single();
        True(direct.Counter==gate && direct.Threshold==1 && direct.ServerEffect=="set-counter","direct IsAcceptEvent "+id);
    }
    True(table.Find(65589,5046024).Single().ServerEffect=="none","bare accept does not set a counter");
    Eq(25, table.Rows.Count(r => r.ServerEffect == "set-counter"), "set-counter rows");
    True(table.Rows.Where(r => r.ServerEffect == "set-counter").All(r => r.EventType == QuestRangeTable.WithinRange && r.Counter is not null && r.Threshold == 1), "every effect row is a within row with a counter and threshold 1");
    True(table.Rows.Where(r => r.ServerEffect != "set-counter").All(r => r.Counter is null), "rows without the effect have no counter");
    var r728 = table.Find(66728, 4502916).Single();
    True(r728 is { Seq: 2, Counter: "UI8AL", Threshold: 1, Territory: 140, EventType: 10 }, "66728 seq 2 range 4502916");
    Eq(2, table.Find(66002, 3929588).Count(), "66002 has a within and an outside row on one Level row");
    True(table.Find(Quest, Row).Single() is { Seq: 1, Counter: Gate, ServerEffect: "set-counter", Territory: 155 }, "66608 seq 1");
    Eq(Quest, table.Rows.Where(r => QuestCatalog.Load(playable).Find(r.QuestId) is not null).Select(r => r.QuestId).Distinct().Single(), "the only playable range quest");
});

Check("missing_or_broken_data_gives_an_empty_table_and_an_issue", () =>
{
    var issues = new List<string>();
    Eq(0, QuestRangeTable.Load(Dir("nodata"), issues).Rows.Count, "missing file");
    True(issues.Count == 1 && issues[0].Contains("missing", StringComparison.Ordinal), string.Join("|", issues));
    var d = Dir("broken"); Directory.CreateDirectory(Path.Combine(d, "data/original-client/quests"));
    File.WriteAllText(Path.Combine(d, QuestRangeTable.RelativePath), "{\"rows\":[{\"questId\":1,\"seq\":1,\"levelRow\":2,\"eventType\":10,\"territory\":3,\"counter\":\"NOPE\",\"threshold\":1,\"serverEffect\":\"set-counter\"}]}");
    issues.Clear();
    Eq(0, QuestRangeTable.Load(d, issues).Rows.Count, "bad counter name");
    Eq(1, issues.Count, "one issue");
});

Check("switch_is_read_from_the_environment_on_every_call", () =>
{
    var before = Environment.GetEnvironmentVariable(QuestRangeTable.Switch);
    try
    {
        Environment.SetEnvironmentVariable(QuestRangeTable.Switch, null); True(!QuestRangeTable.SwitchOn, "unset = off");
        Environment.SetEnvironmentVariable(QuestRangeTable.Switch, "1"); True(QuestRangeTable.SwitchOn, "1 = on");
        Environment.SetEnvironmentVariable(QuestRangeTable.Switch, "0"); True(!QuestRangeTable.SwitchOn, "0 = off");
        Environment.SetEnvironmentVariable(QuestRangeTable.Switch, "true"); True(!QuestRangeTable.SwitchOn, "only the value 1 is on");
    }
    finally { Environment.SetEnvironmentVariable(QuestRangeTable.Switch, before); }
});

// ------------------------------------------------------------------------------------------------------ off
Check("without_a_table_the_host_answers_unknown_op_and_the_log_is_untouched", () =>
{
    var s = Fresh("off", plain, null);
    True(!s.RangeAttached, "not attached");
    True(s.QuestAccept(Op(), Quest, Issuer).Accepted, "accept");
    var before = Js(s.GetQuestSnapshot(Op()));
    var said = new List<string>();
    var answer = Js(Host(s, said).Handle(M(Quest, Row)));
    True(answer.Contains("\"accepted\":false", StringComparison.Ordinal) && answer.Contains("\"reason\":\"unknown-op\"", StringComparison.Ordinal), answer);
    True(said.Count == 1 && said[0] == $"quests: range {Quest} refused: unknown-op", string.Join("|", said));
    Eq(before, Js(s.GetQuestSnapshot(Op())), "snapshot");
    Eq("range-not-attached", s.QuestRange(Op(), Quest, Row).Reason, "direct call without a table");
});

Check("attached_but_never_sent_leaves_accept_and_snapshot_identical", () =>
{
    string Walk(QuestRangeTable? t)
    {
        var s = Fresh("same", plain, t);
        var a = s.QuestAccept(Op(), Quest, Issuer);
        return Js(a.Entry) + Js(s.GetQuestSnapshot(Op()));
    }
    Eq(Walk(null), Walk(table), "accept entry + snapshot");
    var s2 = Fresh("detach", plain, table); s2.AttachQuestRange(null);
    True(!s2.RangeAttached, "detached");
});

// ------------------------------------------------------------------------------------------------------ on
Check("range_sets_the_gate_counter_once_and_never_changes_the_sequence", () =>
{
    var s = Fresh("once", plain, table);
    var acc = s.QuestAccept(Op(), Quest, Issuer);
    True(acc.Accepted && acc.Entry!.Seq == 1 && Nib(acc.Entry, Gate) == 0, "accepted at seq 1, counter 0");
    var o = s.QuestRange(Op(), Quest, Row);
    True(o.Accepted && o.Op == "range" && o.Entry is { Seq: 1 } && Nib(o.Entry!, Gate) == 1 && o.Entry!.Counters[Gate] == 1 && o.Slot == acc.Slot, $"{o.Accepted} {o.Reason}");
    True(!o.Cleared && !o.CompleteFlag && o.Reward is null, "no completion");
    var again = s.QuestRange(Op(), Quest, Row);
    True(!again.Accepted && again.Reason == "already-credited", $"second: {again.Reason}");
    var snap = s.GetQuestSnapshot(Op());
    True(snap.Active.Single() is { Seq: 1 } e && Nib(e, Gate) == 1, "snapshot keeps seq 1 and the counter");
});

Check("the_counter_does_not_block_the_step_and_is_cleared_when_the_step_advances", () =>
{
    var s = Fresh("advance", plain, table);
    True(s.QuestAccept(Op(), Quest, Issuer).Accepted && s.QuestRange(Op(), Quest, Row).Accepted, "accept + range");
    var i = s.QuestInteract(Op(), Quest, Eobj);
    True(i.Accepted && i.Entry is { Seq: 255 } && i.Entry!.Counters.Count == 0, $"interact after the range: {i.Reason} seq {i.Entry?.Seq} counters {i.Entry?.Counters.Count}");
    Eq("wrong-seq", s.QuestRange(Op(), Quest, Row).Reason, "the range is not armed at seq 255");
});

Check("refusals_unknown_range_unknown_quest_not_active_wrong_seq_no_server_effect", () =>
{
    var s = Fresh("refuse", plain, table);
    Eq("not-active", s.QuestRange(Op(), Quest, Row).Reason, "before accept");
    Eq("unknown-range", s.QuestRange(Op(), Quest, 1).Reason, "a Level row that is no range of the quest");
    Eq("unknown-range", s.QuestRange(Op(), 1, Row).Reason, "a quest without ranges");
    Eq("unknown-quest", s.QuestRange(Op(), 66728, 4502916).Reason, "a range quest that is not in the catalog");
    True(s.QuestAccept(Op(), Quest, Issuer).Accepted, "accept");
    foreach (var (t, why) in new (QuestRangeTable, string)[]
    {
        (new QuestRangeTable([R(5, 10, Gate, "set-counter")]), "wrong-seq"),
        (new QuestRangeTable([R(1, 11, null, "none")]), "no-server-effect"),             // an outside-range row
        (new QuestRangeTable([R(1, 10, null, "none")]), "no-server-effect"),             // no counter gate (kill-step ranges)
        (new QuestRangeTable([R(1, 10, Gate, "none")]), "no-server-effect"),             // the generator withheld the effect
        (new QuestRangeTable([R(1, 11, Gate, "set-counter")]), "no-server-effect"),      // an outside row never sets a counter
    })
    {
        s.AttachQuestRange(t);
        var o = s.QuestRange(Op(), Quest, Row);
        True(!o.Accepted && o.Reason == why, $"expected {why} got {o.Reason}");
    }
    s.AttachQuestRange(table);
    True(Nib(s.GetQuestSnapshot(Op()).Active.Single(), Gate) == 0, "no refusal changed the counter");
});

Check("a_gate_counter_that_the_step_itself_counts_with_is_refused", () =>
{
    var a = Fresh("todo", todoQty, table);
    True(a.QuestAccept(Op(), Quest, Issuer).Accepted, "accept (ToDo quantity 3 on the gate counter)");
    Eq("counter-in-use", a.QuestRange(Op(), Quest, Row).Reason, "ToDo counter with quantity > 1");
    var b = Fresh("kill", killOn, table);
    True(b.QuestAccept(Op(), Quest, Issuer).Accepted, "accept (kill counter on the gate counter)");
    Eq("counter-in-use", b.QuestRange(Op(), Quest, Row).Reason, "kill counter");
    // the real data never needs this refusal: none of the 25 effect rows sits on a kill step counter (generator: counterInUse 0)
    using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, QuestRangeTable.RelativePath)));
    Eq(0, doc.RootElement.GetProperty("counts").GetProperty("counterInUse").GetInt32(), "generator counterInUse");
});

// ------------------------------------------------------------------------------------------------------ host JSON
Check("host_answer_is_a_quest_result_with_the_entry_and_refusals_are_said", () =>
{
    var s = Fresh("host", plain, table);
    True(s.QuestAccept(Op(), Quest, Issuer).Accepted, "accept");
    var said = new List<string>(); var h = Host(s, said);
    var ok = JsonNode.Parse(Js(h.Handle(M(Quest, Row))))!.AsObject();
    True((string?)ok["type"] == "quest-result" && (long?)ok["ctx"] == 0 && (string?)ok["op"] == "range" && (bool?)ok["accepted"] == true && (int?)ok["questId"] == Quest, ok.ToJsonString());
    True(ok["entry"] is JsonObject e && (int?)e["seq"] == 1 && (int?)e["quest"] == Quest, "entry of the answer: " + ok.ToJsonString());
    Eq(0, said.Count, "nothing said on success");
    var no = JsonNode.Parse(Js(h.Handle(M(Quest, Row))))!.AsObject();
    True((bool?)no["accepted"] == false && (string?)no["reason"] == "already-credited" && said.Single() == $"quests: range {Quest} refused: already-credited", no.ToJsonString());
});

Console.WriteLine($"QUEST RANGE CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
