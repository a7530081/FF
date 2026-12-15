// E26-testplay engineering checks (switch OF_QUEST_TRIAL, default off): QuestTrial.cs (the merged playable copy the live rules host loads)
// and the rules walk of the 65643 trial quest on a RunService. They read the project data (read-only) and write only under
// REIMAGINED_TRIAL_TMP (default work/e26/tmp/trial-checks). Nothing here was run in the original client; the scene order of 65643 is
// INFERRED and is a front matter (work/original-client-run/test_quest_trial.py), the rules only see accept / talk / complete.
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_TRIAL_TMP") ?? Path.Combine(project, "work", "e26", "tmp", "trial-checks");
if (!tmpRoot.Replace('\\', '/').Contains("/tmp/")) { Console.WriteLine("refusing to write outside a tmp directory: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var playable = Path.Combine(project, "data/original-client/quests/playable.json");
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var plain = QuestCatalog.Load(playable);
var failed = 0; var total = 0;
const int Trial = 65643, Issuer = 1001028, Lift = 1002732, Receiver = 1002697;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

var seq = 0;
Operation Op() => new("top-" + ++seq, "owner", "character");
string Dir(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return d; }
string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
RunService Fresh(string tag, string job, QuestCatalog quests)
{
    var s = new RunService(skills, Path.Combine(Dir(tag), "careers.json"));
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    s.CreateCharacter(Op(), job);
    return s;
}
string Merged(string tag, List<string> said, params int[] ids) => QuestTrial.Resolve(playable, project, Dir(tag), ids, said.Add);

Check("switch_is_a_comma_list_read_from_the_environment_on_every_call", () =>
{
    var before = Environment.GetEnvironmentVariable(QuestTrial.Switch);
    try
    {
        Environment.SetEnvironmentVariable(QuestTrial.Switch, null); Eq(0, QuestTrial.FromEnvironment().Count, "unset = off");
        Environment.SetEnvironmentVariable(QuestTrial.Switch, ""); Eq(0, QuestTrial.FromEnvironment().Count, "empty = off");
        Environment.SetEnvironmentVariable(QuestTrial.Switch, " 65643, 66130,abc,65643,-1,1x"); True(QuestTrial.FromEnvironment().SequenceEqual(new[] { 65643, 66130 }), string.Join(",", QuestTrial.FromEnvironment()));
        Environment.SetEnvironmentVariable(QuestTrial.Switch, "1"); True(QuestTrial.FromEnvironment().SequenceEqual(new[] { 1 }), "a bare 1 is quest id 1, not 'on'");
    }
    finally { Environment.SetEnvironmentVariable(QuestTrial.Switch, before); }
});

Check("no_ids_returns_the_input_path_writes_nothing_and_says_nothing", () =>
{
    var said = new List<string>(); var state = Dir("off");
    Eq(playable, QuestTrial.Resolve(playable, project, state, [], said.Add), "path");
    True(said.Count == 0 && !Directory.EnumerateFileSystemEntries(state).Any(), "nothing written, nothing said");
});

Check("playable_json_does_not_list_the_trial_quest_and_the_plain_catalog_refuses_it", () =>
{
    True(plain.Find(Trial) is null, "65643 is not in playable.json");
    var s = Fresh("plain", "MRD", plain);
    var o = s.QuestAccept(Op(), Trial, Issuer);
    True(!o.Accepted && o.Reason == "unknown-quest", "accept without the switch on the host: " + o.Reason);
});

Check("merged_copy_is_playable_plus_the_trial_quest_under_the_state_dir_and_the_original_is_untouched", () =>
{
    var hash = Hash(playable); var said = new List<string>(); var state = Dir("on");
    var merged = QuestTrial.Resolve(playable, project, state, [Trial], said.Add);
    Eq(Path.Combine(state, QuestTrial.StateFolder, "playable.json"), merged, "path");
    Eq(hash, Hash(playable), "playable.json bytes");
    var exp = Path.Combine(Path.GetDirectoryName(playable)!, "quest-exp.json");
    True(!File.Exists(exp) || Hash(exp) == Hash(Path.Combine(state, QuestTrial.StateFolder, "quest-exp.json")), "quest-exp.json copied beside it");
    using var a = JsonDocument.Parse(File.ReadAllBytes(playable)); using var b = JsonDocument.Parse(File.ReadAllBytes(merged));
    var qa = a.RootElement.GetProperty("quests").EnumerateArray().ToList(); var qb = b.RootElement.GetProperty("quests").EnumerateArray().ToList();
    Eq(qa.Count + 1, qb.Count, "one quest more");
    True(qa.Select(q => q.GetProperty("questId").GetInt32()).SequenceEqual(qb.Take(qa.Count).Select(q => q.GetProperty("questId").GetInt32())), "listed quests keep their order");
    Eq(Trial, qb[^1].GetProperty("questId").GetInt32(), "appended last");
    True(JsonSerializer.Serialize(a.RootElement.GetProperty("aliases")) == JsonSerializer.Serialize(b.RootElement.GetProperty("aliases")), "aliases unchanged");
    True(said.Count == 2 && said[0].Contains("65643") && said[0].Contains("INFERRED") && said[0].Contains("never played") && said[1].Contains("playable.json itself is unchanged"), string.Join(" | ", said));
});

Check("merged_catalog_equals_the_plain_catalog_for_every_listed_quest", () =>
{
    var m = QuestCatalog.Load(Merged("same", [], Trial));
    Eq(plain.Quests.Count + 1, m.Quests.Count, "count");
    foreach (var q in plain.Quests.Values)
    {
        var o = m.Find(q.Id)!;
        True(o.Name == q.Name && o.Level == q.Level && o.Previous.SequenceEqual(q.Previous) && o.IssuerNpc == q.IssuerNpc && o.ReceiverNpc == q.ReceiverNpc
            && o.Steps.Count == q.Steps.Count && o.Rewards.Gil == q.Rewards.Gil && o.Capabilities.SequenceEqual(q.Capabilities), $"quest {q.Id}");
        // only quests whose chain needs the trial quest may become reachable; with 65644 still blocked by `attune` none does
        Eq(plain.Reachable(q.Id), m.Reachable(q.Id), $"reachable {q.Id}");
    }
    True((plain.QuestExp is null) == (m.QuestExp is null), "quest EXP table present in both or neither");
});

Check("trial_66207_keeps_66086_battle_and_ignores_stale_companions", () =>
{
    var state = Dir("trial-sidecars");
    var merged = QuestTrial.Resolve(playable, project, state, [66207], _ => { });
    Eq(Path.Combine(state, QuestTrial.StateFolder, "playable.json"), merged, "trial not loaded");
    True(plain.Battles.ByQuest.ContainsKey(66086), "battle in original");
    True(!QuestCatalog.Load(merged).Battles.ByQuest.ContainsKey(66086), "control must reproduce old discovery failure");
    // Empty companions beside the temporary catalog must not mask the installation.
    foreach (var name in new[] { "trade-multi.json", "quest-vars.json", "quest-exp.json" })
        File.WriteAllText(Path.Combine(Path.GetDirectoryName(merged)!, name), "{}");
    var battleDir = Directory.CreateDirectory(Path.Combine(state, "quest-battles"));
    File.WriteAllText(Path.Combine(battleDir.FullName, "instance-bindings.json"), "{}");
    var m = QuestCatalog.LoadTrial(merged, playable);
    True(m.Find(66207) is { Trade: not null, Vars: not null }, "multi-target handover and vars");
    True(m.QuestExp != null && plain.QuestExp != null, "original experience");
    True(m.Battles.ByQuest.OrderBy(p => p.Key).SequenceEqual(plain.Battles.ByQuest.OrderBy(p => p.Key)), "battle gates");
    True(plain.Find(66207) == null, "trial leaked to original");
});

Check("trial_quest_definition_as_the_rules_see_it", () =>
{
    var m = QuestCatalog.Load(Merged("def", [], Trial));
    var q = m.Find(Trial)!;
    True(q.Level == 1 && q.Previous.Count == 0 && q.StartClassJobId == 0 && q.IssuerNpc == Issuer && q.ReceiverNpc == Receiver, "issuer / receiver / no prerequisite");
    True(q.IssuerTerritory == 181 && q.ReceiverTerritory == 181, "both in the opening territory 181 (no opening exit on accept)");
    True(q.Steps.Select(s => s.Seq).SequenceEqual(new[] { 0, 1, 255 }), "sequences 0, 1, 255");
    True(q.Step(1)!.Type == "talk" && q.Step(1)!.TargetNpcs.SequenceEqual(new[] { Lift }), "seq 1 = talk to 1002732");
    True(q.Step(255)!.Type == "report" && q.Step(255)!.TargetNpcs.SequenceEqual(new[] { Receiver }), "seq 255 = report to 1002697");
    True(q.Capabilities.SequenceEqual(new[] { "cutscene" }) && m.Reachable(Trial), "capability cutscene is one the front serves");
    True(m.Find(65644) is { } next && next.Previous.Contains(Trial) && !m.Reachable(65644), "65644 still needs `attune`: not reachable, so the trial ends in 181");
    Eq(103L, q.Rewards.Gil, "gil reward (client-sheet)");
});

Check("rules_walk_accept_talk_complete_pays_once", () =>
{
    var m = QuestCatalog.Load(Merged("walk", [], Trial));
    foreach (var job in new[] { "MRD", "ACN" })
    {
        var s = Fresh("walk-" + job, job, m);
        True(!s.QuestAccept(Op(), Trial, Lift).Accepted, "accept from the wrong NPC is refused");
        var acc = s.QuestAccept(Op(), Trial, Issuer);
        True(acc.Accepted && acc.Entry is { Seq: 1 }, $"{job} accept: {acc.Reason}");
        True(!s.QuestAccept(Op(), Trial, Issuer).Accepted, "second accept refused");
        True(!s.QuestTalk(Op(), Trial, Receiver).Accepted, "talk to the receiver at seq 1 is refused");
        True(!s.QuestComplete(Op(), Trial, Receiver, 0).Accepted, "complete at seq 1 is refused");
        var talk = s.QuestTalk(Op(), Trial, Lift);
        True(talk.Accepted && talk.Op == "talk" && talk.Entry is { Seq: 255 }, $"{job} talk 1002732 -> seq 255 (the leftover targetEobj of seq 1 does not hold the step): {talk.Reason} seq {talk.Entry?.Seq}");
        True(!s.QuestTalk(Op(), Trial, Lift).Accepted, "a second talk at seq 255 is refused");
        True(!s.QuestComplete(Op(), Trial, Lift, 0).Accepted, "complete at the lift NPC is refused");
        var gilBefore = s.GetInventorySnapshot(Op()).Gil;
        var fin = s.QuestComplete(Op(), Trial, Receiver, 0);
        True(fin.Accepted && fin.CompleteFlag && fin.Cleared && fin.Reward is { Gil: 103 }, $"{job} complete: {fin.Reason}");
        Eq(gilBefore + 103, s.GetInventorySnapshot(Op()).Gil, "gil paid");
        True(!s.QuestComplete(Op(), Trial, Receiver, 0).Accepted, "second complete refused");
        Eq(gilBefore + 103, s.GetInventorySnapshot(Op()).Gil, "gil paid once");
        var snap = s.GetQuestSnapshot(Op());
        True(snap.Completed.Contains(Trial) && snap.Active.Count == 0, "completed, nothing active");
        True(!s.QuestAccept(Op(), Trial, Issuer).Accepted, "a completed quest is not offered again");
    }
});

Check("interim_skill_lock_list_is_the_same_with_and_without_the_trial_quest", () =>
{
    var a = Fresh("lock-a", "MRD", plain); var b = Fresh("lock-b", "MRD", QuestCatalog.Load(Merged("lock", [], Trial)));
    True(a.QuestLockInterimList().Select(x => x.QuestId).SequenceEqual(b.QuestLockInterimList().Select(x => x.QuestId)), "65643 gates no ability");
});

Check("a_save_with_the_trial_quest_is_tolerated_by_a_host_without_the_switch", () =>
{
    var dir = Dir("residue"); var save = Path.Combine(dir, "careers.json");
    var on = new RunService(skills, save); on.AttachItems(cat, starters); on.AttachQuests(QuestCatalog.Load(Merged("residue-m", [], Trial)), shops);
    on.CreateCharacter(Op(), "MRD");
    True(on.QuestAccept(Op(), Trial, Issuer).Accepted, "accept with the switch");
    var off = new RunService(skills, save); off.AttachItems(cat, starters); off.AttachQuests(plain, shops);
    var snap = off.GetQuestSnapshot(Op());
    True(snap.Active.Any(e => e.Quest == Trial), "the active trial quest is still in the log");
    var t = off.QuestTalk(Op(), Trial, Lift);
    True(!t.Accepted && t.Reason == "unknown-quest", "and cannot be advanced without the switch: " + t.Reason);
});

Check("ids_without_a_trial_file_or_already_listed_are_reported_and_skipped", () =>
{
    var said = new List<string>(); var state = Dir("skip");
    Eq(playable, QuestTrial.Resolve(playable, project, state, [99999, 66130], said.Add), "nothing to add = the original path");
    True(said.Count == 2 && said[0].Contains("99999") && said[0].Contains("no trial file") && said[1].Contains("66130") && said[1].Contains("already in playable.json"), string.Join(" | ", said));
    True(!Directory.EnumerateFileSystemEntries(state).Any(), "nothing written");
    said.Clear();
    var merged = QuestTrial.Resolve(playable, project, state, [99999, Trial], said.Add);
    True(merged != playable && QuestCatalog.Load(merged).Find(Trial) is not null && said.Any(x => x.Contains("99999")), "the readable id is still added");
});

Check("the_merged_copy_is_rewritten_on_every_start", () =>
{
    var state = Dir("stale"); var said = new List<string>();
    var merged = QuestTrial.Resolve(playable, project, state, [Trial], said.Add);
    File.WriteAllText(merged, "{\"stale\":true}");
    Eq(merged, QuestTrial.Resolve(playable, project, state, [Trial], said.Add), "same path");
    True(QuestCatalog.Load(merged).Find(Trial) is not null, "stale content replaced");
});

Check("a_broken_or_foreign_trial_file_is_skipped_with_a_line", () =>
{
    var root = Dir("broken"); var qdir = Path.Combine(root, QuestTrial.TrialDirectory); Directory.CreateDirectory(qdir);
    File.WriteAllText(Path.Combine(qdir, "70001.json"), "{not json");
    File.WriteAllText(Path.Combine(qdir, "70002.json"), "{\"questId\":70003,\"trial\":{}}");
    File.WriteAllText(Path.Combine(qdir, "70004.json"), "{\"questId\":70004}");
    var said = new List<string>();
    Eq(playable, QuestTrial.Resolve(playable, root, Dir("broken-state"), [70001, 70002, 70004], said.Add), "original path");
    True(said.Count == 3 && said.All(x => x.Contains("unreadable")), string.Join(" | ", said));
});

Check("trial_files_are_under_the_trial_folder_and_the_host_adapter_never_reads_the_environment_in_resolve", () =>
{
    True(File.Exists(Path.Combine(project, QuestTrial.TrialDirectory, Trial + ".json")), "trial/65643.json exists");
    var before = Environment.GetEnvironmentVariable(QuestTrial.Switch);
    try
    {
        Environment.SetEnvironmentVariable(QuestTrial.Switch, "65643");
        var said = new List<string>();
        Eq(playable, QuestTrial.Resolve(playable, project, Dir("env"), [], said.Add), "the variable alone changes nothing: only the ids passed in do");
    }
    finally { Environment.SetEnvironmentVariable(QuestTrial.Switch, before); }
    var program = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/Program.cs"));
    Eq(1, program.Split("QuestTrial.FromEnvironment()").Length - 1, "Program.cs reads the switch in exactly one place (Main)");
    True(program.Contains("new Bridge(a) { QuestTrialIds = QuestTrial.FromEnvironment() }"), "and that place is the live Bridge of Main");
});

// ---- E27-eobj (WP-B B-5.1 / B-8.3): per-file load isolation and the install sets S1 / S2 of station-trial.json
var defsDoc = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!;
System.Text.Json.Nodes.JsonObject DefTrial(int id)
{
    var q = defsDoc["quests"]!.AsArray().First(x => (int)x!["questId"]! == id)!.DeepClone().AsObject();
    q["trial"] = new System.Text.Json.Nodes.JsonObject { ["status"] = "E27-eobj check fixture (temporary root only)" };
    return q;
}
string FixtureRoot(string tag, params (int Id, string Json)[] files)
{
    var root = Dir(tag); var qdir = Path.Combine(root, QuestTrial.TrialDirectory); Directory.CreateDirectory(qdir);
    foreach (var (id, json) in files) File.WriteAllText(Path.Combine(qdir, id + ".json"), json);
    return root;
}
string RealTrial(int id) => File.ReadAllText(Path.Combine(project, QuestTrial.TrialDirectory, id + ".json"));
var installSets = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/station-trial.json")))!["installSets"]!;
int[] SetIds(string name) => QuestTrial.Parse((string?)installSets[name]!["questTrial"]).ToArray();

Check("e27_isolation_a_trial_file_that_makes_the_loader_throw_is_rejected_and_the_others_still_load", () =>
{
    True(Throws(() => { var r = FixtureRoot("iso-alone", (66039, DefTrial(66039).ToJsonString())); var f = Path.Combine(r, "p.json");
        var doc = JsonNode.Parse(File.ReadAllBytes(playable))!.AsObject(); doc["quests"]!.AsArray().Add(DefTrial(66039)); File.WriteAllText(f, doc.ToJsonString()); QuestCatalog.Load(f); }),
        "precondition: playable.json + the 66039 definition row makes QuestCatalog.Load throw (the A13 / B5 class)");
    var root = FixtureRoot("iso", (66039, DefTrial(66039).ToJsonString()), (65913, RealTrial(65913)), (66003, RealTrial(66003)));
    var said = new List<string>(); var state = Dir("iso-state");
    var merged = QuestTrial.Resolve(playable, root, state, [66039, 65913, 66003], said.Add);
    True(merged != playable, "something was added");
    var m = QuestCatalog.Load(merged);
    True(m.Find(66039) is null && m.Find(65913) is not null && m.Find(66003) is not null, "66039 left out, 65913 and 66003 loaded");
    Eq(plain.Quests.Count + 2, m.Quests.Count, "count");
    True(said.Count(x => x.Contains("66039 rejected") && x.Contains("not added")) == 1, string.Join(" | ", said));
    True(!Directory.Exists(Path.Combine(state, QuestTrial.StateFolder, "isolation-probe")), "the probe scratch folder is removed");
});

Check("e27_isolation_only_bad_files_returns_the_original_path_and_leaves_nothing_behind", () =>
{
    var root = FixtureRoot("iso-bad", (66039, DefTrial(66039).ToJsonString()));
    var said = new List<string>(); var state = Dir("iso-bad-state");
    Eq(playable, QuestTrial.Resolve(playable, root, state, [66039], said.Add), "original path");
    True(said.Count == 1 && said[0].Contains("66039 rejected"), string.Join(" | ", said));
    True(!Directory.EnumerateFileSystemEntries(state).Any(), "nothing written");
});

Check("e27_isolation_with_only_good_files_the_lines_and_the_merged_bytes_are_those_of_a_plain_merge", () =>
{
    var said = new List<string>(); var state = Dir("iso-good");
    var merged = QuestTrial.Resolve(playable, project, state, [Trial], said.Add);
    True(said.Count == 2 && !said.Any(x => x.Contains("rejected")), string.Join(" | ", said));
    var expect = JsonNode.Parse(File.ReadAllBytes(playable))!.AsObject();
    expect["quests"]!.AsArray().Add(JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, QuestTrial.TrialDirectory, Trial + ".json")))!);
    Eq(expect.ToJsonString(), File.ReadAllText(merged), "merged bytes = playable.json + the trial object");
    True(Directory.EnumerateFileSystemEntries(Path.GetDirectoryName(merged)!).All(p => !p.EndsWith("isolation-probe")), "no probe folder left");
});

foreach (var set in new[] { "S1", "S2" })
    Check($"e27_install_set_{set}_loads_together_and_changes_nothing_for_the_listed_quests", () =>
    {
        var ids = SetIds(set);
        True(ids.Length == (set == "S1" ? 2 : 3) && ids.Contains(65913) && ids.Contains(66003) && (set == "S1" || ids.Contains(65938)), string.Join(",", ids));
        var said = new List<string>();
        var m = QuestCatalog.Load(QuestTrial.Resolve(playable, project, Dir("set-" + set), ids, said.Add));
        True(!said.Any(x => x.Contains("rejected") || x.Contains("unreadable") || x.Contains("no trial file")), string.Join(" | ", said));
        Eq(plain.Quests.Count + ids.Length, m.Quests.Count, "playable.json + the set");
        foreach (var id in ids) True(m.Find(id) is { } q && q.Capabilities.Any(c => !QuestCatalog.FrontServedCapabilities.Contains(c)) && !m.Reachable(id), $"{id}: installed, capability still closed, not Reachable");
        foreach (var q in plain.Quests.Values) Eq(plain.Reachable(q.Id), m.Reachable(q.Id), $"reachable {q.Id} ({set})");
        var a = Fresh("lock-" + set + "-a", "MRD", plain); var b = Fresh("lock-" + set + "-b", "MRD", m);
        True(a.QuestLockInterimList().Select(x => x.QuestId).SequenceEqual(b.QuestLockInterimList().Select(x => x.QuestId)), "interim skill lock list unchanged");
    });

Check("65951_ship_parts_requires_all_switches", () =>
{
    string[] gates=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
                    "OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER"];
    const string flag="OF_QUEST_SHIP_PARTS";
    var old=gates.Append(flag).ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable(flag,"0");
        True(QuestCatalog.LoadTrial(Merged("ship-legacy",[],65951),playable).Find(65951)?.ShipParts==false);
        Environment.SetEnvironmentVariable(flag,"1");
        foreach(var key in gates)
        {
            Environment.SetEnvironmentVariable(key,"0");
            True(QuestCatalog.LoadTrial(Merged("ship-off-"+key,[],65951),playable).Find(65951)==null,"missing "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
        True(QuestCatalog.LoadTrial(Merged("ship-all",[],65951),playable).Find(65951)?.ShipParts==true);
    }
    finally {foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v);}
});

Check("65939_lighthouse_off_unless_all_receipts_and_flags_are_available", () =>
{
    string[] gates=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
                    "OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER"];
    var old=gates.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        True(plain.Find(65939)==null);
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        foreach(var key in gates)
        {
            Environment.SetEnvironmentVariable(key,"0");
            True(QuestCatalog.LoadTrial(Merged("light-off-"+key,[],65939),playable).Find(65939)==null,"missing "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
        var merged=QuestCatalog.LoadTrial(Merged("light-combined",[],65939,65917),playable);
        var q=merged.Find(65939);
        True(merged.Find(65917)?.IsTrial==true && q?.IsTrial==true,"both field routes registered");
        True(q!.Previous.SequenceEqual([65938]) && q.Step(2)!.TargetEobjPlacements.SetEquals([(2001260,3929792)]) &&
             q.Step(3)!.TargetEobjPlacements.SetEquals([(2001261,3929797)]) && q.Step(4)!.Type=="deliver-item");
    }
    finally {foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v);}
});

Check("66005_betrayal_trial_requires_the_bound_instance_and_exact_quest_steps", () =>
{
    var flags=new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT","OF_QB_BIND","OF_QB_WIRE"};
    var old=flags.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        string Value(string k)=>k switch {"OF_QUEST_BATTLE"=>"instance","OF_QB_BIND" or "OF_QB_WIRE"=>"",_=>"1"};
        foreach(var k in flags) Environment.SetEnvironmentVariable(k,Value(k));
        foreach(var k in flags)
        {
            Environment.SetEnvironmentVariable(k,k switch {"OF_QB_WIRE"=>"seq=early","OF_QB_BIND"=>"strict",_=>"0"});
            True(QuestCatalog.Load(Merged("qb29-off",[],66005)).Find(66005)==null,"missing gate "+k);
            Environment.SetEnvironmentVariable(k,Value(k));
        }
        var log=new List<string>();
        var t=QuestCatalog.LoadTrial(Merged("qb29",log,66005),playable);
        True(plain.Find(66005)==null && t.Find(66005) is {IsTrial:true},string.Join(" | ",log));
        var q=t.Find(66005)!;
        True(q.Step(4) is {Type:"talk",Qty:1} st && st.TargetNpcs.SequenceEqual([1002647]));
        True(q.Step(5) is {Type:"quest-battle",QuestBattleId:29} && q.NextSeq(5)==6);
    }
    finally { foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v); }
});

Check("66002_rescue_all_orders_exact_sack_and_two_separate_confirmations_before_66003", () =>
{
    const int id=66002, farm=1002626, severin=1002640, soldier=1002630;
    var flags=new[]{"OF_SCENES_NEW","OF_QUEST_EMOTE","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_VARS"};
    var old=flags.ToDictionary(f=>f,f=>Environment.GetEnvironmentVariable(f));
    try
    {
        foreach(var f in flags) Environment.SetEnvironmentVariable(f,"1");
        var messages=new List<string>();
        foreach(var f in flags)
        {
            Environment.SetEnvironmentVariable(f,"0");
            True(QuestCatalog.Load(Merged("severin-off-"+f,new List<string>(),id)).Find(id)==null,"missing gate "+f);
            Environment.SetEnvironmentVariable(f,"1");
        }
        var table=QuestCatalog.Load(Merged("severin",messages,id,66003));
        True(plain.Find(id)==null && table.Find(id) is { IsTrial:true },string.Join(" | ",messages));
        int[] friends=[1002641,1002642,1002643];
        foreach(var a in friends)
        foreach(var b in friends.Where(x=>x!=a))
        {
            int c=friends.Single(x=>x!=a && x!=b);
            var s=Fresh("severin-walk","MRD",table);
            s.GrantCareerExperience(Op(),"MRD",Enumerable.Range(1,4).Sum(RunService.CareerExperienceToNext));
            True(!s.QuestAccept(Op(),id,farm).Accepted,"previous quest missing");
            s.QuestGrant(Op(),[66001]);
            Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","0");
            True(!s.QuestAccept(Op(),id,farm).Accepted,"missing report gate");
            Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
            QuestEntry Stage(QuestOutcome r,int stage)
            {
                True(r.Accepted && r.Entry?.Seq==stage,$"{r.Op} to {stage}: {r.Reason} / {r.Entry?.Seq}");
                return r.Entry!;
            }
            Stage(s.QuestAccept(Op(),id,farm),1);
            True(!s.QuestEmote(Op(),id,farm,12).Accepted && !s.QuestEmote(Op(),id,severin,13).Accepted);
            Stage(s.QuestEmote(Op(),id,severin,12),2);
            True(!s.QuestTalk(Op(),id,severin).Accepted && !s.QuestEventEnemyKill(Op(),id,3931777,283).Accepted);
            Eq(1,Stage(s.QuestTalk(Op(),id,a),2).Counters["UI8AL"]);
            True(!s.QuestTalk(Op(),id,a).Accepted,"duplicate rescue");
            Eq(2,Stage(s.QuestTalk(Op(),id,b),2).Counters["UI8AL"]);
            True(!s.QuestInteract(Op(),id,2001279,3929264).Accepted,"early sack");
            Stage(s.QuestTalk(Op(),id,c),3);
            Stage(s.QuestTalk(Op(),id,severin),4);
            True(!s.QuestInteract(Op(),id,2001279).Accepted && !s.QuestInteract(Op(),id,2001279,3929263).Accepted);
            True(!s.QuestInteract(Op(),id,2000449,3929264).Accepted);
            var sack=Stage(s.QuestInteract(Op(),id,2001279,3929264),5);
            Eq(1,sack.Counters["UI8BH"]); Eq(0,sack.Counters["UI8BL"]);
            True(!s.QuestTalk(Op(),id,soldier).Accepted && !s.QuestHandOver(Op(),id,farm).Accepted);
            var coins=Stage(s.QuestHandOver(Op(),id,soldier),255);
            Eq(0,coins.Counters["UI8BH"]); Eq(1,coins.Counters["UI8BL"]);
            True(!s.QuestHandOver(Op(),id,soldier).Accepted && !s.QuestComplete(Op(),id,farm,0).Accepted);
            Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","0");
            True(!s.QuestComplete(Op(),id,farm,0).Accepted,"disabled trade cannot bypass the second confirmation");
            Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
            Eq(1,Stage(s.QuestHandOver(Op(),id,farm),255).Counters["UI8BL"]);
            Eq(1,Stage(s.QuestHandOver(Op(),id,farm),255).Counters["UI8BL"],"reopen after cancelling reward");
            True(s.QuestComplete(Op(),id,farm,0) is {Accepted:true,Reward:not null});
            True(!s.QuestComplete(Op(),id,farm,0).Accepted,"no duplicate reward");
            Stage(s.QuestAccept(Op(),66003,1002627),1);
        }
    }
    finally { foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v); }
});

Check("e27_s1_66003_can_be_accepted_after_the_questgrant_aid_of_its_unlisted_previous_66002", () =>
{
    var m = QuestCatalog.Load(QuestTrial.Resolve(playable, project, Dir("grant"), SetIds("S1"), _ => { }));
    True(m.Find(66002) is null && plain.Find(66002) is null, "66002 is in no catalog (the aid marks an id the catalog does not know)");
    var s = Fresh("grant-run", "MRD", m);
    s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, 4).Sum(RunService.CareerExperienceToNext));
    Eq(5, s.GetQuestSnapshot(Op()).Level, "level 5");
    True(!s.QuestAccept(Op(), 66003, 1002627).Accepted, "before the grant: refused (previous 66002 missing)");
    True(s.QuestGrant(Op(), [66002]).Completed.Contains(66002), "questgrant keeps an id unknown to the catalog");
    var acc = s.QuestAccept(Op(), 66003, 1002627);
    True(acc.Accepted && acc.Entry is { Seq: 1 }, "accept 66003 from the issuer ENpc 1002627 at Lv5 after the grant: " + acc.Reason);
});

Check("e27_negative_a_quest_not_named_by_the_set_stays_unknown_to_the_host", () =>
{
    var m = QuestCatalog.Load(QuestTrial.Resolve(playable, project, Dir("neg"), SetIds("S1"), _ => { }));
    True(m.Find(65915) is null && m.Find(65938) is null && m.Find(66207) is null, "65915 / 65938 / 66207 are not in the S1 catalog");
    var s = Fresh("neg-run", "MRD", m);
    var o = s.QuestAccept(Op(), 65915, 1000435);
    True(!o.Accepted && o.Reason == "unknown-quest", "accept of an unlisted trial quest: " + o.Reason);
});

Console.WriteLine($"QUEST TRIAL CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static bool Throws(Action a) { try { a(); return false; } catch (Exception) { return true; } }

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
