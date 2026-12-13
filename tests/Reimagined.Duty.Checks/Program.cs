// E16 engineering checks for the lane-duty merge (ClientDuties.cs, DutyHost.cs): catalogue (names verbatim from the TC sheets as built by the lane),
// party plans for 4 / 8 / 24, the session phases, clear gil and coffer items through RunService, the JSON contract. Saves only under
// REIMAGINED_DUTY_TMP (default work/e16/tmp/duty). Nothing here was run in the original client.
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_DUTY_TMP") ?? Path.Combine(project, "work/e16/tmp/duty");
Directory.CreateDirectory(tmpRoot);
var duties = DutyCatalog.Load(Path.Combine(project, "data/original-client/duties"));
var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
var starters = StarterData.Load(project);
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
JsonNode Jn(object o) => JsonNode.Parse(System.Text.Json.JsonSerializer.Serialize(o))!;
var seq = 0;
Operation Op() => new("dop-" + ++seq, "owner", "character");
RunService Fresh(string tag)
{
    var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d);
    var s = new RunService(JobData.LoadManifest(Path.Combine(project, "data/jobs")), Path.Combine(d, "careers.json"));
    s.AttachItems(items, starters); s.CreateCharacter(Op(), "THM"); return s;
}

Check("catalogue_loads_six_duties_sastasha_first_with_sheet_names", () =>
{
    Eq(6, duties.Duties.Count, "duties");
    var s = duties.Duties[4];
    Eq("天然要害沙斯塔夏溶洞", s.Name, "CFC 4 name verbatim (TC sheet)"); Eq(1036, s.Territory, "territory"); Eq(4, s.TotalPlayers, "players");
    Eq(65781, s.UnlockQuest, "MSQ unlock quest"); Eq(90, s.TimeLimitMin, "time limit"); Eq(15, s.LevelRequired, "level");
    Eq("海虎牙 鄧恩", s.Bosses.Single(b => b.Role == "final").Name, "final boss BNpcName 1206 verbatim");
    True(s.Coffers.Count == 7 && s.Coffers.All(c => c.ItemIds.Count > 0), "7 observed coffer pools");
    True(s.Entrance is { Length: 3 } && s.Exit is { Length: 3 }, "entrance (INFERRED) and exit positions");
});

Check("party_plan_4_is_1_tank_1_healer_2_damage_and_8_is_2_2_4_and_24_is_refused", () =>
{
    var p4 = DutyParty.Plan(4, "damage")!;
    Eq(1, p4.Count(x => x.Role == "tank")); Eq(1, p4.Count(x => x.Role == "healer")); Eq(2, p4.Count(x => x.Role == "damage"));
    Eq(1, p4.Count(x => x.Player), "one player slot"); Eq("damage", p4.Single(x => x.Player).Role, "THM takes a damage slot");
    var p8 = DutyParty.Plan(8, "healer")!;
    Eq(2, p8.Count(x => x.Role == "tank")); Eq(2, p8.Count(x => x.Role == "healer")); Eq(4, p8.Count(x => x.Role == "damage"));
    Eq("healer", p8.Single(x => x.Player).Role, "healer leader");
    True(DutyParty.Plan(24, "tank") is null, "24 (alliance) refused: M8 alliance packets unknown");
    var filled = DutyHost.FillParty(p4, "THM");
    True(filled.Select(f => f.Job).Distinct().Count() == 4 && filled.Single(f => f.Slot.Player).Job == "THM", "distinct jobs, player keeps THM");
});

Check("session_phases_register_enter_bosses_clear_coffer_leave", () =>
{
    var d = duties.Duties[4];
    var s = new DutySession(d, 1, DutyParty.Plan(4, "damage")!, (141, 1, 2, 3, 0));
    Eq("not-in-duty", s.BossDown(1206), "boss before enter");
    True(s.Enter(100) is null, "enter"); Eq("not-registered", s.Enter(101), "enter twice");
    Eq("not-a-boss", s.BossDown(1), "unknown name");
    True(s.BossDown(1204) is null && s.Phase == DutyPhase.Entered, "mid boss does not clear");
    True(s.BossDown(1206) is null && s.Phase == DutyPhase.Cleared, "final boss clears");
    var (item, why) = s.OpenCoffer(0); True(why is null && d.Coffers[0].ItemIds.Contains(item), "coffer item from the observed pool");
    Eq("already-opened", s.OpenCoffer(0).Reason, "coffer once");
    True(s.Leave() is null && s.Phase == DutyPhase.Left, "leave"); Eq("not-in-duty", s.Leave(), "leave twice");
    var t = new DutySession(d, 2, DutyParty.Plan(4, "damage")!, (141, 0, 0, 0, 0)); t.Enter(0);
    True(t.TimedOut(90 * 60 * 60 + 1, 60) && !t.TimedOut(60, 60), "90 min time limit");
    True(t.Wipe() is null && t.Wipes == 1, "wipe counted, session continues");
});

Check("full_coffer_retry_requires_opt_in_and_does_not_double_grant", () =>
{
    const string flag = "OF_E27_LOOT_COFFERS";
    var previous = Environment.GetEnvironmentVariable(flag);
    try
    {
        foreach (var enabled in new[] { false, true })
        foreach (var refusal in new[] { "bag-full", "stack-full", "already-granted" })
        {
            Environment.SetEnvironmentVariable(flag, enabled ? "1" : null);
            using var runs = Fresh("coffer-retry");
            var host = new DutyHost(duties, runs, _ => Op(), _ => { }, () => ("THM", "damage", 20, new List<int> { 65781 }, (141, 10.0, 0.0, -5.0, 1.0)));
            var attempts = new List<(int Item, string Key)>();
            host.CofferGrant = (item, key) =>
            {
                attempts.Add((item, key));
                return attempts.Count == 1 ? (false, refusal) : (true, null);
            };
            JsonNode Send(string op) => Jn(host.Handle(new JsonObject { ["type"]="duty-op", ["op"]=op,
                ["cfc"]=4, ["answer"]="commence", ["index"]=0 }, 10)!);
            True((bool)Send("register")["accepted"]!);
            Eq("enter", (string?)Send("commence")["action"]);
            Eq(refusal, (string?)Send("coffer")["reason"]);
            var retry = enabled && refusal != "already-granted";
            Eq(retry, (bool)Send("coffer")["accepted"]!);
            Eq("already-opened", (string?)Send("coffer")["reason"]);
            Eq(retry ? 2 : 1, attempts.Count);
            if (retry) Eq(attempts[0], attempts[1]);
        }
    }
    finally { Environment.SetEnvironmentVariable(flag, previous); }
});

Check("host_contract_locked_register_commence_clear_coffer_leave_returns_to_launch", () =>
{
    var runs = Fresh("host");
    var quests = new List<int>();
    var host = new DutyHost(duties, runs, _ => Op(), _ => { }, () => ("THM", "damage", 20, quests, (141, 10.0, 0.0, -5.0, 1.0)));
    var st = Jn(host.Handle(J("{\"type\":\"duty-sync\"}"), 0)!);
    Eq("duty-state", (string?)st["type"]); True(st["unlocked"]!.AsArray().All(x => (int)x! != 4), "Sastasha locked before the MSQ quest");
    Eq("duty-locked", (string?)Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":1,\"op\":\"register\",\"cfc\":4}"), 0)!)["reason"], "locked");
    quests.Add(65781);
    var reg = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":2,\"op\":\"register\",\"cfc\":4}"), 0)!);
    True((bool)reg["accepted"]! && (string?)reg["action"] == "ready", "registered: queue pops at once"); Eq(2L, (long)reg["ctx"]!, "ctx echoed");
    var en = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":3,\"op\":\"commence\",\"answer\":\"commence\"}"), 10)!);
    Eq("enter", (string?)en["action"]); Eq(1036, (int)en["territory"]!, "instance territory"); Eq(4, en["party"]!.AsArray().Count, "party of 4");
    var gilBefore = runs.GetCharacter("owner", "character").Career.Gil;
    Eq("state", (string?)Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":4,\"op\":\"event\",\"kind\":\"boss-down\",\"bnpcName\":1204}"), 20)!)["action"], "mid boss");
    var aw = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":5,\"op\":\"event\",\"kind\":\"boss-down\",\"bnpcName\":1206}"), 30)!);
    True((bool)aw["firstClear"]! && (string?)aw["action"] == "award", "first clear");
    Eq(gilBefore + duties.Duties[4].ClearGil, runs.GetCharacter("owner", "character").Career.Gil, "clear gil (InstanceClearGil, column INFERRED)");
    var cf = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":6,\"op\":\"coffer\",\"index\":0}"), 40)!);
    True((bool)cf["accepted"]! && cf["items"]!.AsArray().Count == 1, "coffer item granted through the inventory: " + cf.ToJsonString());
    var lv = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":7,\"op\":\"leave\",\"mode\":\"alone\"}"), 50)!);
    Eq("return", (string?)lv["action"]); Eq(141, (int)lv["returnTerritory"]!, "back to the launch territory"); Eq(10.0, (double)lv["x"]!, "launch x");
    True(host.Active is null, "no session after leave");
    host.Handle(J("{\"type\":\"duty-op\",\"ctx\":8,\"op\":\"register\",\"cfc\":4}"), 60); host.Handle(J("{\"type\":\"duty-op\",\"ctx\":9,\"op\":\"commence\"}"), 61);
    var again = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":10,\"op\":\"event\",\"kind\":\"boss-down\",\"bnpcName\":1206}"), 70)!);
    True(!(bool)again["firstClear"]! && (long)again["gil"]! == 0, "second clear pays no first-clear gil");
    Eq("unknown-op", (string?)Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":11,\"op\":\"nonsense\"}"), 0)!)["reason"], "unknown op is a result");
    True(host.Handle(J("{\"type\":\"travel-sync\"}"), 0) is null, "other types are not ours");
});

Check("e24_clear_exp_once_per_run_leave_keeps_rewards_abandon_before_clear_returns", () =>
{
    static (int, long) Prog(Reimagined.Runs.RunService r) { var p = r.GetCharacter("owner", "character").Career.Progress; return (p.Values.Max(x => x.Level), p.Values.Sum(x => x.Experience)); }
    // E24 coordinator: player went 45 -> 49 in one run (check clear EXP is granted once); leave after clear keeps rewards; leave before clear = abandon
    var runs = Fresh("e24leave");
    var quests = new List<int> { 65781 };
    var host = new DutyHost(duties, runs, _ => Op(), _ => { }, () => ("THM", "damage", 20, quests, (141, 10.0, 0.0, -5.0, 1.0))) { ClearExp = new() { [4] = 23500 } };
    host.Handle(J("{\"type\":\"duty-op\",\"ctx\":1,\"op\":\"register\",\"cfc\":4}"), 0); host.Handle(J("{\"type\":\"duty-op\",\"ctx\":2,\"op\":\"commence\"}"), 1);
    var (lv0, xp0) = Prog(runs);
    var aw = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":3,\"op\":\"event\",\"kind\":\"boss-down\",\"bnpcName\":1206}"), 10)!);
    Eq(23500L, (long)aw["exp"]!, "clear EXP granted");
    var (lv1, xp1) = Prog(runs);
    var dup = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":4,\"op\":\"event\",\"kind\":\"boss-down\",\"bnpcName\":1206}"), 11)!);
    True(!(bool)dup["accepted"]!, "a repeated final boss-down in the same run is refused: " + dup.ToJsonString());
    True(Prog(runs) == (lv1, xp1), "no second clear EXP");
    True(lv1 > lv0, $"clear EXP is applied in TC units through ParamGrow ({lv0} -> {lv1}, exp {xp0} -> {xp1}); a fresh Lv1 test character rises many levels, as 23500 TC EXP would in the original");
    host.Handle(J("{\"type\":\"duty-op\",\"ctx\":5,\"op\":\"coffer\",\"index\":0}"), 12);
    var lv = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":6,\"op\":\"leave\",\"mode\":\"alone\"}"), 13)!);
    Eq("return", (string?)lv["action"]);
    True(Prog(runs) == (lv1, xp1), "leave after clear keeps the EXP");
    // abandon before the clear: same return to the launch point, no award
    host.Handle(J("{\"type\":\"duty-op\",\"ctx\":7,\"op\":\"register\",\"cfc\":4}"), 20); host.Handle(J("{\"type\":\"duty-op\",\"ctx\":8,\"op\":\"commence\"}"), 21);
    var ab = Jn(host.Handle(J("{\"type\":\"duty-op\",\"ctx\":9,\"op\":\"leave\",\"mode\":\"alone\"}"), 22)!);
    True((bool)ab["accepted"]! && (string?)ab["action"] == "return" && (int)ab["returnTerritory"]! == 141, "abandon before clear returns to the launch territory");
    True(Prog(runs) == (lv1, xp1) && host.Active is null, "abandon grants nothing and ends the session");
});

Check("e24_level_sync_caps_the_run_and_survives_a_level_up_refresh", () =>
{   // e24-dsas6 (MEASURED): Lv44 synced to 18 got Fire III (Lv35) intents after a kill's EXP refreshed the original kit
    var runs = Fresh("e24sync"); runs.OriginalKitRuns = true;
    runs.GrantDutyClearExperience(Op(), 100_000);
    var career = runs.GetCharacter("owner", "character").Career;
    var lv = career.Progress.Values.Max(p => p.Level); True(lv > 30, "test character above the sync: Lv" + lv);
    var build = runs.Catalog.Builds.First(b => b.JobIds.Contains(career.SelectedJobId)).Id;
    var view = runs.EnterFieldRun(Op(), "duty-1036", build, 1, levelCap: 18);
    Eq(18, view.Run!.PermanentLevelAtEntry, "run plays at the sync");
    runs.GrantDutyClearExperience(Op(), 20_000);
    var run = runs.GetCharacter("owner", "character").Run!;
    Eq(18, run.PermanentLevelAtEntry, "a level-up refresh keeps the sync");
});

Check("incomplete_catalog_cannot_award_on_intermediate", () =>
{
    var incomplete = duties.Duties[4] with { Bosses = [new DutyBoss("intermediate", 1204, "fixture")] };
    var session = new DutySession(incomplete, 1, [], default);
    Eq(null, session.Enter(1));
    Eq(null, session.BossDown(1204));
    Eq(DutyPhase.Entered, session.Phase);
});

foreach (var (cfc, quest, waiting, next, territory, final) in new[]
    { (4, 65781, 4, 255, 1036, 1206), (2, 66213, 2, 255, 1037, 73), (3, 66196, 3, 4, 1038, 101), (1, 66050, 2, 3, 1039, 444) })
    Check($"arr_duty_{cfc}_registration_instance_defeat_award_quest_return", () =>
    {
        var source = JsonNode.Parse(File.ReadAllText(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!;
        var row = source["quests"]!.AsArray().Single(q => (int)q!["questId"]! == quest)!;
        var path = Path.Combine(tmpRoot, $"quest-{quest}.json");
        File.WriteAllText(path, new JsonObject { ["quests"] = new JsonArray(row.DeepClone()) }.ToJsonString());
        var rules = new QuestRules(QuestCatalog.Load(path));
        var log = new ClientQuestLog();
        // Isolate the duty objective from earlier quest acceptance and the client scene route.
        var progress = new QuestProgress { Seq = waiting };
        using var runs = Fresh("arr-duty-" + cfc);
        var host = new DutyHost(duties, runs, _ => Op(), _ => {}, () =>
            ("THM", "damage", duties.Duties[cfc].LevelRequired, log.Active.Keys.ToList(), (140, 2.5, 3.5, -4.5, 1.5)))
            { ClearExp = DutyHost.LoadClearExp(Path.Combine(project, "data/original-client/duties")) };
        long tick = 0;
        JsonNode Send(string op) => Jn(host.Handle(new JsonObject { ["type"] = "duty-op", ["op"] = op, ["cfc"] = cfc }, ++tick)!);
        Eq("duty-locked", (string?)Send("register")["reason"]);
        log.Active.Add(quest, progress);
        Eq("ready", (string?)Send("register")["action"]);
        var entry = Send("commence");
        Eq("enter", (string?)entry["action"]); Eq(territory, (int)entry["territory"]!); Eq(4, entry["party"]!.AsArray().Count);
        True(host.OnInstanceDefeat(null, final, false, ++tick) is null);
        True(host.OnInstanceDefeat(territory + 20, final, false, ++tick) is null);
        True(host.OnInstanceDefeat(territory, final, true, ++tick) is null);
        True(host.OnInstanceDefeat(territory, -1, false, ++tick) is null);
        var mids = duties.Duties[cfc].Bosses.Where(b => b.Role == "mid").ToList();
        if (cfc != 1) True(mids.Count > 0); // CFC1 has a verified final identity and no bound intermediate boss.
        foreach (var mid in mids)
        {
            Eq("state", (string?)Jn(host.OnInstanceDefeat(territory, mid.BNpcNameId, false, ++tick)!)["action"]);
            True(host.OnInstanceDefeat(territory, mid.BNpcNameId, false, ++tick) is null);
        }
        var award = Jn(host.OnInstanceDefeat(territory, final, false, ++tick)!);
        Eq("award", (string?)award["action"]); Eq("event", (string?)award["op"]); True((bool)award["firstClear"]!);
        Eq(duties.Duties[cfc].ClearGil, (long)award["gil"]!); Eq(host.ClearExp[cfc], (long)award["exp"]!);
        True(host.OnInstanceDefeat(territory, final, false, ++tick) is null);
        Eq(0, rules.DutyCleared(log, cfc + 100).Count);
        Eq(next, rules.DutyCleared(log, (int)award["cfc"]!).Single().Entry.Seq);
        Eq(0, rules.DutyCleared(log, cfc).Count);
        if (quest == 66196) { progress.Seq = 5; Eq(0, rules.DutyCleared(log, 3).Count); Eq(5, progress.Seq); }
        var result = Send("leave");
        Eq("return", (string?)result["action"]); Eq(140, (int)result["returnTerritory"]!);
        Eq(2.5, (double)result["x"]!); Eq(3.5, (double)result["y"]!); Eq(-4.5, (double)result["z"]!);
        Eq(1.5, (double)result["rot"]!); True(host.Active is null);
    });

Console.WriteLine($"DUTY CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string relative)
{
    for (var d = new DirectoryInfo(Directory.GetCurrentDirectory()); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, relative))) return d.FullName;
    throw new Exception("project root not found from " + Directory.GetCurrentDirectory());
}
