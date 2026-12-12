// E28 quest-var-sync engineering checks (work/e28/specs/quest-var-sync.md section 9; switch OF_QUEST_VARS=1, default off): QuestVars.cs,
// its hooks in ClientQuests.cs / QuestTradeMulti.cs and the table data/original-client/quests/quest-vars.json. They read the project data
// (read-only) and write only under REIMAGINED_QUESTVARS_TMP (default work/e28/tmp/questvars-checks). Nothing here was run in the client:
// markers, journal ticks and repeat scenes are live matters (work/e28/live-checklist.md L1-L7).
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.QuestVars.Checks;
using Reimagined.Runs;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_QUESTVARS_TMP") ?? Path.Combine(project, "work", "e28", "tmp", "questvars-checks");
if (!tmpRoot.Replace('\\', '/').Contains("/tmp/")) { Console.WriteLine("refusing to write outside a tmp directory: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var playable = Path.Combine(project, "data/original-client/quests/playable.json");
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
string[] all = [.. QuestVars.Switches, TradeMulti.Switch, TradeMulti.HandOverSwitch, "OF_QUEST_INTRO"];
void Reset() { foreach (var k in all) Environment.SetEnvironmentVariable(k, null); }
Reset();   // the calling shell never reaches the checks
var failed = 0; var total = 0;
void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
    finally { Reset(); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }
void Env(bool vars, params (string K, string V)[] more)
{
    Environment.SetEnvironmentVariable(TradeMulti.Switch, "1");          // the golden was recorded with the trade-multi trial on
    Environment.SetEnvironmentVariable(TradeMulti.HandOverSwitch, "1");
    Environment.SetEnvironmentVariable(QuestVars.Switch, vars ? "1" : null);
    foreach (var (k, v) in more) Environment.SetEnvironmentVariable(k, v);
}
string Dir(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return d; }
var merged = QuestCatalog.Load(QuestTrial.Resolve(playable, project, Dir("merged"), [66207, 66003], _ => { }));
var plain = QuestCatalog.Load(playable);
QuestDef Q(int id) => merged.Find(id) ?? throw new Exception("quest " + id + " not loaded");
RunService Fresh(QuestDef q, QuestCatalog? c = null, string? path = null) =>
    Flows.Fresh(skills, cat, starters, shops, path ?? Path.Combine(Dir("s"), "save.json"), c ?? merged, Math.Max(1, q.Level), q.Previous);
string Hex(int[] v) => string.Join("", v.Select(b => b.ToString("x2")));
int Nib(int[] v, string name) { var i = Array.IndexOf(QuestCatalog.CounterNames, name); return i % 2 == 1 ? (v[i / 2] >> 4) & 0xF : v[i / 2] & 0xF; }
IEnumerable<int[]> Perms(int[] xs) => xs.Length <= 1 ? [xs] : xs.SelectMany((x, i) => Perms(xs.Where((_, j) => j != i).ToArray()).Select(r => (int[])[x, .. r]));
var golden = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "tests/Reimagined.QuestVars.Checks/golden-off.json")))!["flows"]!.AsObject();

// ------------------------------------------------------------------ 1. table
Check("1 table: 66207 seq 1 = 1004599 AL / 1004600 BH / 1004601 BL, ToDo AH 3, item CH 3; 66003 seq 2 = 2001237 AL / 2001238 BH / 2001239 BL; "
      + "69393 seq 1 is a shared row the sheet already counts; 65711 mixed (BH threshold 2, refused); 66284 seq 1 repeat scenes 3/5/7", () =>
{
    var s1 = Q(66207).Vars!.At(1)!;
    Eq("per-target", s1.Kind); Eq("ok", s1.Status);
    Eq("1004599:UI8AL:1:3 1004600:UI8BH:1:6 1004601:UI8BL:1:9", string.Join(" ", s1.Targets.Select(t => $"{t.Id}:{t.Var}:{t.Threshold}:{t.RepeatScene}")));
    True(s1.Todo.Any(t => t.Var == "UI8AH" && t.Max == 3) && s1.Items.Single(i => i.Seed is not null) is { Var: "UI8CH", Seed: 3 }, "todo / item");
    Eq("2001237:UI8AL 2001238:UI8BH 2001239:UI8BL", string.Join(" ", Q(66003).Vars!.At(2)!.Targets.Select(t => $"{t.Id}:{t.Var}")));
    Eq("sheet-counted", plain.Find(69393)!.Vars!.At(1)!.Status);
    var doc = JsonNode.Parse(File.ReadAllText(Path.Combine(project, QuestVarTable.RelativePath)))!;
    var m = doc["quests"]!.AsArray().First(q => (int)q!["questId"]! == 65711)!["seqs"]!.AsArray().First(s => (int)s!["seq"]! == 1)!;
    True((string)m["kind"]! == "mixed" && (string)m["status"]! == "refused" && m["targets"]!.AsArray().Count(t => (string)t!["var"]! == "UI8BH" && (int)t["threshold"]! == 2) == 2, "65711");
    Eq("3 5 7", string.Join(" ", plain.Find(66284)!.Vars!.At(1)!.Targets.Select(t => t.RepeatScene)));
    True(QuestVarTable.Load(Path.Combine(project, "no-such-quest-vars.json")).Rows.Count == 0, "missing file = empty table");
});

// ------------------------------------------------------------------ 3. switch off: byte-identical to the code before the capability
Check("3 OF_QUEST_VARS unset: the 15 golden flows are byte-identical to the bytes recorded from the code before quest-var-sync", () =>
{
    Env(false);
    foreach (var id in Flows.GoldenQuests)
    {
        var q = Q(id);
        var got = Flows.Text(Flows.Run(Fresh(q), q));
        if (got != (string)golden[id.ToString()]!) throw new Exception($"{id} differs:\n{got}\n--- golden ---\n{golden[id.ToString()]}");
    }
});
Check("3b OF_QUEST_VARS=0 (not 1) is off as well: 66245 ends on the first NPC as before", () =>
{
    Env(false, (QuestVars.Switch, "0"));
    var q = Q(66245);
    Eq((string)golden["66245"]!, Flows.Text(Flows.Run(Fresh(q), q)));
});

// ------------------------------------------------------------------ 2. 66207 per guard, all six orders
Check("2 66207 with OF_QUEST_VARS=1, six orders: after k guards AH=k, each credited guard's own nibble 1, CH=3-k (all 6 bytes asserted); "
      + "a repeat is refused already-credited; seq 255 entry is all zero (CL 0)", () =>
{
    Env(true);
    var q = Q(66207); var row = q.Vars!.At(1)!;
    foreach (var order in Perms([1004599, 1004600, 1004601]))
    {
        var s = Fresh(q);
        True(s.QuestAccept(Flows.Op(), q.Id, q.IssuerNpc).Accepted, "accept");
        var done = new List<int>();
        foreach (var npc in order)
        {
            var o = s.QuestHandOver(Flows.Op(), q.Id, npc);
            True(o.Accepted, $"hand-over {npc} ({string.Join(",", order)}): {o.Reason}");
            done.Add(npc);
            var v = o.Entry!.Vars;
            if (done.Count < 3)
            {
                var want = new int[6];
                void Set(string n, int x) { var i = Array.IndexOf(QuestCatalog.CounterNames, n); want[i / 2] |= x << (4 * (i % 2)); }
                Set("UI8AH", done.Count); Set("UI8CH", 3 - done.Count);
                foreach (var d in done) Set(row.Target(d)!.Var, 1);
                Eq(Hex(want), Hex(v), $"order {string.Join(",", order)} after {done.Count}");
                var again = s.QuestHandOver(Flows.Op(), q.Id, npc);
                True(!again.Accepted && again.Reason == "already-credited", "repeat refused: " + again.Reason);
            }
            else { Eq(255, o.Entry.Seq); Eq("000000000000", Hex(v), "seq 255"); }
        }
    }
});
Check("2b spec example: 1004600 first gives byte A 0x10 (AH 1), byte B 0x10 (BH 1), byte C 0x20 (CH 2)", () =>
{
    Env(true);
    var q = Q(66207); var s = Fresh(q);
    s.QuestAccept(Flows.Op(), q.Id, q.IssuerNpc);
    Eq("101020000000", Hex(s.QuestHandOver(Flows.Op(), q.Id, 1004600).Entry!.Vars));
});

// ------------------------------------------------------------------ 4 / 11. 66003 three objects
Check("4/11 66003 with OF_QUEST_VARS=1, six orders: each object sets its own nibble, AH counts, rule 5b CH = 1, 2, 3; a repeat is refused "
      + "already-credited; seq 255 BH = 3 (trade-multi seed unchanged)", () =>
{
    Env(true);
    var q = Q(66003); var row = q.Vars!.At(2)!;
    var inst = q.Step(2)!.TargetEobjPlacements.ToDictionary(p => p.Base, p => p.LevelRow);
    foreach (var order in Perms([2001237, 2001238, 2001239]))
    {
        var s = Fresh(q);
        s.QuestAccept(Flows.Op(), q.Id, q.IssuerNpc);
        var cur = s.GetQuestSnapshot(Flows.Op()).Active.First(x => x.Quest == q.Id);
        if (cur.Seq != 2) s.QuestTalk(Flows.Op(), q.Id, q.Step(cur.Seq)!.TargetNpcs[0]);
        Eq(2, s.GetQuestSnapshot(Flows.Op()).Active.First(x => x.Quest == q.Id).Seq, "at seq 2");
        var k = 0;
        foreach (var e in order)
        {
            var o = s.QuestInteract(Flows.Op(), q.Id, e, inst.GetValueOrDefault(e));
            True(o.Accepted, $"interact {e}: {o.Reason}");
            k++;
            if (k < 3)
            {
                Eq(1, Nib(o.Entry!.Vars, row.Target(e)!.Var), "own nibble"); Eq(k, Nib(o.Entry.Vars, "UI8AH"), "AH"); Eq(k, Nib(o.Entry.Vars, "UI8CH"), "CH");
                var again = s.QuestInteract(Flows.Op(), q.Id, e, inst.GetValueOrDefault(e));
                True(!again.Accepted && again.Reason == "already-credited", "repeat: " + again.Reason);
            }
            else { Eq(255, o.Entry!.Seq); Eq(3, Nib(o.Entry.Vars, "UI8BH"), "seq 255 BH"); Eq(3, o.Entry.Vars.Sum(b => (b & 0xF) + (b >> 4)), "only BH set"); }
        }
    }
});

// ------------------------------------------------------------------ 5. advance clears, save / reload keeps the nibbles
Check("5 the nibbles survive save -> JSON -> load (Counters, entry bytes); the advance clears the gates", () =>
{
    Env(true);
    var q = Q(66245); var path = Path.Combine(Dir("save"), "save.json");
    var s = Fresh(q, path: path);
    s.QuestAccept(Flows.Op(), q.Id, q.IssuerNpc);
    var o = s.QuestTalk(Flows.Op(), q.Id, 1000557);
    Eq(1, o.Entry!.Seq); Eq(1, Nib(o.Entry.Vars, "UI8BH"));
    var r = new RunService(skills, path); r.AttachItems(cat, starters); r.AttachQuests(merged, shops);
    var e = r.GetQuestSnapshot(Flows.Op()).Active.First(x => x.Quest == q.Id);
    Eq(Hex(o.Entry.Vars), Hex(e.Vars), "reloaded bytes");
    True(!r.QuestTalk(Flows.Op(), q.Id, 1000557).Accepted, "credited set reloaded too");
    r.QuestTalk(Flows.Op(), q.Id, 1000615);
    var end = r.QuestTalk(Flows.Op(), q.Id, 1000553).Entry!;
    Eq(255, end.Seq); Eq(0, Nib(end.Vars, "UI8BH") + Nib(end.Vars, "UI8AL") + Nib(end.Vars, "UI8BL"), "cleared at the advance");
});

// ------------------------------------------------------------------ 6. intro quests
Check("6 OF_QUEST_INTRO=1: intro-owned rows are never used (IntroTour writes those nibbles); with OF_QUEST_INTRO unset they are visible", () =>
{
    var intro = plain.Quests.Values.Where(q => q.Vars is { IntroOwned: true }).ToList();
    True(intro.Count >= 7, "intro rows " + intro.Count);
    Env(true, ("OF_QUEST_INTRO", "1"));
    True(intro.All(q => QuestVars.Row(q) is null), "intro on: no row");
    Env(true, ("OF_QUEST_INTRO", null!));
    True(intro.All(q => QuestVars.Row(q) is not null), "intro off: rows visible");
});

// ------------------------------------------------------------------ 7. collision refusals at run time
Check("7 a synthetic row whose gate is the kill counter / the qty>1 ToDo counter / an item nibble is refused and the quest behaves as off", () =>
{
    var steps = new List<QuestStepDef> { new(0, "accept", [1], []), new(1, "talk", [11, 12], [new QuestKillDef(5, "x", 3, "UI8AL")]) { Qty = 0 }, new(255, "report", [1], []) };
    var rew = plain.Quests.Values.First().Rewards;
    QvSeq Row(string a, string b, QvItem[] items) => new(1, "per-target", "ok", [new("ACTOR1", "enpc", 11, a, 1, null, 0), new("ACTOR2", "enpc", 12, b, 1, null, 0)], [], items);
    var kill = new QuestDef(90001, "t", 1, "所有職業", 0, [], "all", 1, 1, steps, rew) { Vars = new QvQuest(90001, false, true, [Row("UI8AL", "UI8BH", [])]) };
    var item = new QuestDef(90002, "t", 1, "所有職業", 0, [], "all", 1, 1, steps, rew) { Vars = new QvQuest(90002, false, true, [Row("UI8CH", "UI8BH", [new QvItem(2000001, "UI8CH", 1, 0)])]) };
    var dup = new QuestDef(90003, "t", 1, "所有職業", 0, [], "all", 1, 1, steps, rew) { Vars = new QvQuest(90003, false, true, [Row("UI8BH", "UI8BH", [])]) };
    var alien = new QuestDef(90004, "t", 1, "所有職業", 0, [], "all", 1, 1, steps, rew) { Vars = new QvQuest(90004, false, true, [new(1, "per-target", "ok", [new("ACTOR1", "enpc", 99, "UI8BL", 1, null, 0)], [], [])]) };
    Env(true);
    foreach (var q in new[] { kill, item, dup, alien })
    {
        True(QuestVars.Collision(q, q.Vars!.At(1)!) is not null && QuestVars.Actionable(q, 1) is null, q.Id + " refused");
        var rules = new QuestRules(new QuestCatalog([q], new Dictionary<int, HashSet<int>>()));
        var log = new ClientQuestLog();
        rules.Accept(log, q, 1);
        Eq(255, rules.Talk(log, q, 11).Entry!.Seq, q.Id + " ends on the first NPC as with the switch off");
    }
    var sheet = new List<QuestStepDef> { new(0, "accept", [1], []), new(1, "talk", [11, 12], []) { Qty = 2, TodoCounter = "UI8AH" }, new(255, "report", [1], []) };
    var qty = new QuestDef(90005, "t", 1, "所有職業", 0, [], "all", 1, 1, sheet, rew) { Vars = new QvQuest(90005, false, true, [Row("UI8AH", "UI8BH", [])]) };
    True(QuestVars.Collision(qty, qty.Vars!.At(1)!) is not null, "sheet qty>1 counter");
});

// ------------------------------------------------------------------ 8. ADVANCE=keep
Check("8 OF_QUEST_VARS_ADVANCE=keep: 66003 / 66207 (a nibble changes meaning between sequences) keep the clear; keepSafe 66245 carries its gates", () =>
{
    True(!Q(66003).Vars!.KeepSafe && !Q(66207).Vars!.KeepSafe && Q(66245).Vars!.KeepSafe, "keepSafe flags");
    Env(true, (QuestVars.AdvanceSwitch, "keep"));
    var q = Q(66245); var s = Fresh(q);
    s.QuestAccept(Flows.Op(), q.Id, q.IssuerNpc);
    foreach (var n in new[] { 1000615, 1000557 }) s.QuestTalk(Flows.Op(), q.Id, n);
    var end = s.QuestTalk(Flows.Op(), q.Id, 1000553).Entry!;
    Eq(255, end.Seq); Eq(3, Nib(end.Vars, "UI8AL") + Nib(end.Vars, "UI8BH") + Nib(end.Vars, "UI8BL"), "kept");
    var t = Q(66003); var s2 = Fresh(t);
    s2.QuestAccept(Flows.Op(), t.Id, t.IssuerNpc);
    if (s2.GetQuestSnapshot(Flows.Op()).Active.First(x => x.Quest == t.Id).Seq != 2) s2.QuestTalk(Flows.Op(), t.Id, t.Step(1)!.TargetNpcs[0]);
    var inst = t.Step(2)!.TargetEobjPlacements.ToDictionary(p => p.Base, p => p.LevelRow);
    QuestEntry? last = null;
    foreach (var e in new[] { 2001237, 2001238, 2001239 }) last = s2.QuestInteract(Flows.Op(), t.Id, e, inst.GetValueOrDefault(e)).Entry;
    Eq(255, last!.Seq); Eq(3, Nib(last.Vars, "UI8BH")); Eq(0, Nib(last.Vars, "UI8AL") + Nib(last.Vars, "UI8CH"), "66003 cleared");
});

// ------------------------------------------------------------------ 9. kill counters
Check("9 kill counters: no actionable row of a listed quest uses a kill counter or a qty>1 sheet counter as its gate (rule 3 sweep)", () =>
{
    Env(true);
    var bad = plain.Quests.Values.Concat(merged.Quests.Values).Where(q => q.Vars is not null).SelectMany(q => q.Vars!.Seqs.Where(r => r.Actionable && QuestVars.Collision(q, r) is not null)
        .Select(r => $"{q.Id}/{r.Seq}: {QuestVars.Collision(q, r)}")).Distinct().ToList();
    True(bad.Count == 0, string.Join("; ", bad));
    var killq = plain.Quests.Values.Where(q => q.Steps.Any(st => st.Kills.Any(k => k.Counter != ""))).ToList();
    True(killq.Count > 0 && killq.All(q => q.Steps.All(st => QuestVars.Actionable(q, st.Seq) is not { } r || r.Targets.All(t => st.Kills.All(k => k.Counter != t.Var)))), "kill gates");
});

// ------------------------------------------------------------------ 10. rule 8 completion
foreach (var id in new[] { 66245, 66433, 66711, 66313, 66474, 66297, 66379, 66496, 66499, 66155 })
    Check($"10 rule 8 {id}: with OF_QUEST_VARS=1 the multi-target sequence advances only after its last distinct target, in every order "
          + "(first, reversed); OF_QUEST_VARS_COMPLETE=first keeps the earlier completion (the golden sequence column; nibbles and seeds still written)", () =>
    {
        var q = Q(id);
        Env(true);
        var st = q.Steps.First(x => QuestVars.Rule8(q, x.Seq) is not null);
        foreach (var rev in new[] { false, true })
        {
            var flow = Flows.Run(Fresh(q), q, (seq, ts) => seq == st.Seq && rev ? ts.Reverse().ToArray() : ts);
            var at = flow.Where(f => f.Op is "talk" or "hand-over" && st.TargetNpcs.Contains(f.Target) && f.Accepted).ToList();
            Eq(st.TargetNpcs.Count, at.Count, $"distinct credits (rev {rev})\n{Flows.Text(flow)}");
            True(at.Take(at.Count - 1).All(f => f.Seq == st.Seq) && at[^1].Seq != st.Seq, $"advance only at the last (rev {rev})\n{Flows.Text(flow)}");
            True(flow.Any(f => f.Reason == "already-credited"), "a repeat is refused");
        }
        Env(true, (QuestVars.CompleteSwitch, "first"));
        var first = Flows.Run(Fresh(q), q);
        static string Cols(IEnumerable<string> lines) => string.Join("\n", lines.Select(l => string.Join(" ", l.Split(' ').Take(5))));
        Eq(Cols(((string)golden[id.ToString()]!).Split('\n')), Cols(Flows.Text(first).Split('\n')), "COMPLETE=first: op / target / answer / seq as the golden");
    });

// ------------------------------------------------------------------ sweep: every listed actionable row completes
Check("sweep: every listed quest with an actionable row reaches the next sequence after all its targets with OF_QUEST_VARS=1", () =>
{
    Env(true);
    var bad = new List<string>(); var n = 0;
    foreach (var q in merged.Quests.Values.Where(q => q.Vars is not null && q.Steps.Any(st => QuestVars.Actionable(q, st.Seq) is not null)))
    {
        n++;
        var flow = Flows.Run(Fresh(q), q);
        foreach (var st in q.Steps.Where(st => QuestVars.Actionable(q, st.Seq) is not null))
        {
            var row = QuestVars.Actionable(q, st.Seq)!;
            var credits = flow.Where(f => f.Accepted && f.Op is "talk" or "hand-over" or "interact" && row.Target(f.Target) is not null).Select(f => f.Target).Distinct().Count();
            var passed = flow.Any(f => f.Seq != st.Seq && f.Seq != -1 && flow.IndexOf(f) > 0 && q.Steps.ToList().FindIndex(x => x.Seq == f.Seq) > q.Steps.ToList().FindIndex(x => x.Seq == st.Seq));
            if (credits != row.Targets.Count || !passed) bad.Add($"{q.Id}/{st.Seq}: {credits}/{row.Targets.Count} credited, passed {passed}");
        }
    }
    True(n >= 10, "quests swept " + n);
    True(bad.Count == 0, string.Join("; ", bad));
});

// ------------------------------------------------------------------ registration of 66284 (msq-b) and the capability gate
Check("66284 橋上的證言 is listed with capability quest-var-sync: Reachable only while OF_QUEST_VARS=1 (given 66283); with the switch it needs all three merchants", () =>
{
    var q = plain.Find(66284) ?? throw new Exception("66284 not in playable.json");
    Eq("橋上的證言", q.Name); True(q.Capabilities.SequenceEqual(["quest-var-sync"]), "capabilities");
    True(!plain.Reachable(66284) && !QuestCatalog.Served("quest-var-sync"), "off: not reachable");
    Env(true);
    True(QuestCatalog.Served("quest-var-sync"), "served with the switch");
    var flow = Flows.Run(Fresh(q, plain), q);
    var talks = flow.Where(f => f.Op == "talk" && f.Accepted).ToList();
    Eq(3, talks.Count, Flows.Text(flow)); Eq(255, talks[^1].Seq); True(talks.Take(2).All(f => f.Seq == 1), "advance at the third");
    Eq(1, Nib(talks[0].Vars, q.Vars!.At(1)!.Target(talks[0].Target)!.Var)); Eq(2, Nib(talks[1].Vars, "UI8AH"), "ToDo AH counts");
});
Check("capability literal: FrontServedCapabilities lists quest-var-sync; Served() hides it with the switch off; every other name is served as before", () =>
{
    True(QuestCatalog.FrontServedCapabilities.SetEquals(["guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-var-sync", "quest-battle", "event-abort-cleanup"]), "literal (E28 build-2: + quest-battle; build-3: + event-abort-cleanup)");
    True(QuestCatalog.FrontServedCapabilities.Where(c => c != "quest-var-sync" && c != "quest-battle" && c != "event-abort-cleanup").All(QuestCatalog.Served) && !QuestCatalog.Served("quest-var-sync"), "off");
    True(!QuestCatalog.Served("quest-battle"), "unlisted never served");
});
Check("E28 build-3: event-abort-cleanup is served only while OF_EVENT_ABORT is on (unset, empty, blank or 0 = off; the front event_abort.on reads the same rule)", () =>
{
    var keep = Environment.GetEnvironmentVariable(EventAbort.Switch);
    try
    {
        foreach (var (v, want) in new (string?, bool)[] { (null, false), ("", false), (" ", false), ("0", false), ("late", true), ("late,pre,reopen,retry=10,death,prompt=15,cmd", true), ("1", true) })
        {
            Environment.SetEnvironmentVariable(EventAbort.Switch, v);
            True(QuestCatalog.Served(EventAbort.Capability) == want && EventAbort.On == want, $"OF_EVENT_ABORT={v ?? "unset"} -> {want}");
        }
    }
    finally { Environment.SetEnvironmentVariable(EventAbort.Switch, keep); }
});
Check("start line: QuestSwitches.Names holds the five QuestVars.Switches in order, followed only by the E28 build-2 qb-entry switches", () =>
    True(QuestSwitches.Names.SkipLast(2).TakeLast(5).SequenceEqual(QuestVars.Switches)
        && QuestSwitches.Names.TakeLast(2).SequenceEqual([QuestBattlePrompt.Switch, QuestBattlePrompt.WireSwitch]), string.Join(",", QuestSwitches.Names)));

Console.WriteLine($"quest-vars checks: {total - failed}/{total} passed");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    for (var d = new DirectoryInfo(AppContext.BaseDirectory); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, marker))) return d.FullName;
    throw new Exception("project root not found");
}
