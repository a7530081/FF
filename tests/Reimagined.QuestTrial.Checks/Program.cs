// E26-testplay engineering checks (switch OF_QUEST_TRIAL, default off): QuestTrial.cs (the merged playable copy the live rules host loads)
// and the rules walk of the 65643 trial quest on a RunService. They read the project data (read-only) and write only under
// REIMAGINED_TRIAL_TMP (default work/e26/tmp/trial-checks). Nothing here was run in the original client; the scene order of 65643 is
// INFERRED and is a front matter (work/original-client-run/test_quest_trial.py), the rules only see accept / talk / complete.
using System.Security.Cryptography;
using System.Text.Json;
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

Console.WriteLine($"QUEST TRIAL CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
