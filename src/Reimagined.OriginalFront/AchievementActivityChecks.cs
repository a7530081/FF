using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

internal sealed partial class AchievementActivity
{
    public static void SelfTest(string project, string dir, Action<bool, string> check)
    {
        var previous = Environment.GetEnvironmentVariable(RunService.AchievementSwitch);
        try
        {
            string scratch = Path.Combine(dir, "achievement-" + Guid.NewGuid().ToString("N"));
            if (Path.Exists(scratch)) throw new IOException("Expected an unused test folder.");
            Directory.CreateDirectory(scratch);
            TestActivity(project, scratch, (ok, name) => check(ok, "Achievements " + name));
        }
        catch (Exception e) { check(false, $"Achievement check: {e.GetType().Name} {e.Message}"); }
        finally { Environment.SetEnvironmentVariable(RunService.AchievementSwitch, previous); }
    }

    private static void TestActivity(string root, string scratch, Action<bool, string> check)
    {
        string owner = "synthetic", character = "first";
        int n = 0;
        var jobs = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
        var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
        var starter = StarterData.Load(root);
        var live = QuestCatalog.Load(Path.Combine(root, "data/original-client/quests/playable.json"));
        // Synthetic, dialog-only settlement steps to test the table's quest-any and chained rules.
        // The real 65625 settlement below uses its unmodified definition from playable.json.
        QuestDef Fixture(int id) => new(id, "fixture", 1, "", 0, [], "all", 1, 2,
            [new(0, "accept", [1], []), new(255, "report", [2], [])], new(0, 0, [], []));
        int[] flags = [65801, 65977, 65705, 66142];
        var table = new QuestCatalog(live.Quests.Values.Where(q => !flags.Contains(q.Id)).Concat(flags.Select(Fixture)),
            live.Aliases.ToDictionary(p => p.Key, p => p.Value.ToHashSet()));
        RunService Open(SaveMode mode)
        {
            var service = new RunService(jobs, Path.Combine(scratch, "synthetic.json"), saveMode: mode) { OriginalKitRuns = true };
            service.AttachItems(items, starter);
            service.AttachQuests(table);
            return service;
        }
        Operation Next(string kind) => new($"achievement-{kind}-{++n}", owner, character);
        var place = new RoomWarpState(140, default, false, false, false, false, false, new HashSet<int>());
        ActivityContext Context(RunService s) =>
            new(root, s, Next, () => s.GetCharacter(owner, character).Career, () => place, () => DateTimeOffset.UnixEpoch, _ => { });
        static JsonObject Call(AchievementActivity host, string op, int? title = null, string? revision = null)
        {
            var m = new JsonObject { ["type"] = host.MessageType, ["op"] = op, ["ctx"] = 23 };
            if (title.HasValue) m["titleId"] = title.Value;
            if (revision != null) m["revision"] = revision;
            return (JsonObject)host.Handle(m);
        }
        static bool Ok(JsonObject reply) => (string?)reply["type"] == "achievement-result" &&
            (long?)reply["ctx"] == 23L && (bool?)reply["accepted"] == true && reply["reason"] == null;
        static bool No(JsonObject reply, string reason) =>
            (bool?)reply["accepted"] == false && (string?)reply["reason"] == reason;
        void Expect(bool ok, string message)
        {
            if (!ok) throw new InvalidDataException(message);
        }
        string savedRevision;
        int savedPoints;
        using (var runs = Open(SaveMode.Deferred))
        {
            runs.CreateCharacter(Next("create"), "THM");
            character = "second";
            runs.CreateCharacter(Next("create"), "THM");
            character = "first";
            var ctx = Context(runs);
            Environment.SetEnvironmentVariable(RunService.AchievementSwitch, null);
            check(Attach(ctx) == null && runs.GetCharacter(owner, character).Career.ClientAchievements == null, "default off");
            Environment.SetEnvironmentVariable(RunService.AchievementSwitch, "1");
            check(Attach(ctx with { Project = scratch }) == null, "missing catalogue fails closed");
            string changed = Path.Combine(scratch, "data/original-client/e27-sys-achievements");
            Directory.CreateDirectory(changed);
            File.WriteAllText(Path.Combine(changed, "achievements.json"), "{}");
            check(Attach(ctx with { Project = scratch }) == null, "changed catalogue fails closed");

            var host = Attach(ctx) ?? throw new InvalidDataException("Could not read achievement table.");
            var router = new ActivityRouter();
            router.Register(host);
            AchievementView View() => runs.AchievementSnapshot(Next("read"));
            var rev = runs.Revision;
            JsonObject? received = null;
            var query = JsonNode.Parse("""{"type":"achievement-op","ctx":23,"op":"sync"}""")!.AsObject();
            check(router.TryHandle(host.MessageType, query, r => received = (JsonObject)r) && received != null && Ok(received)
                && runs.Revision == rev && View().Earned.Length == 0, "read has no side effects");
            foreach (string op in new[] { "grant", "kill", "quest", "claim", "clear", "level" })
                check(No(Call(host, op), "unsupported-operation"), "refuse client " + op);
            foreach (var key in new[] { "owner", "characterId", "points", "item", "defeats", "earned", "target", "revision" })
            {
                var tampered = (JsonObject)query.DeepClone();
                tampered[key] = 1;
                check(No((JsonObject)host.Handle(tampered), "bad-message"), "reject extra field " + key);
            }
            foreach (var raw in new[] { "{}", """{"type":"achievement-op","op":"sync","ctx":{}}""",
                """{"type":"achievement-op","op":"sync","ctx":-1}""", """{"type":"achievement-op","op":"equip","titleId":"1"}""" })
                check(No((JsonObject)host.Handle(JsonNode.Parse(raw)!.AsObject()), "bad-message"), "reject malformed message");
            check(runs.Revision == rev, "invalid messages do not touch the character");

            var build = jobs.Builds.First(b => b.JobIds.Contains("THM")).Id;
            var run = runs.EnterFieldRun(Next("start"), "offline", build, 17).Run!;
            var death = new ActivityDefeat(140, 71, "monster-1", null, run.Id);
            router.Observe(death with { FieldRun = "expired" });
            router.Observe(death with { FieldRun = null });
            router.Observe(death with { Territory = 141 });
            router.Observe(death with { DutyInstance = 1 });
            router.Observe(death with { Receipt = "" });
            router.Observe(death with { BNpcNameId = 0 });
            place = place with { ZonePending = true };
            router.Observe(death);
            place = place with { ZonePending = false };
            check(View().Defeats == 0, "ignore wrong context or invalid defeat");
            for (int i = 1; i <= 99; ++i)
            {
                var evidence = death with { Receipt = "monster-" + i };
                router.Observe(evidence);
                router.Observe(evidence);
            }
            check(View() is { Defeats: 99, Points: 0 }, "duplicate authoritative deaths counted once");
            place = place with { InDuty = true };
            router.Observe(death with { DutyInstance = 1 });
            router.Observe(death with { DutyInstance = 1 });
            check(View() is { Defeats: 100, Points: 5, Earned: [1] }, "threshold 100 only once, separate duty receipt");
            router.Observe(death with { DutyInstance = 2 });
            place = place with { InDuty = false };
            check(View() is { Defeats: 101, Points: 5 }, "second duty instance counts as a new defeat");

            var expOp = Next("field");
            long toTwenty = Enumerable.Range(1, 19).Sum(RunService.CareerExperienceToNext);
            runs.AwardRunExperience(expOp, 1, toTwenty);
            runs.AwardRunExperience(expOp, 1, toTwenty);
            check(View().Earned.SequenceEqual(new[] { 1, 50, 51 }), "THM level 10 and 20 earned in one transaction, replay safe");
            runs.EndFieldRun(Next("leave"), run.Id);
            runs.GrantCareerExperience(Next("test-level"), "THM", Enumerable.Range(20, 30).Sum(RunService.CareerExperienceToNext));
            runs.QuestGrant(Next("quest-grant"), [66656, 65624]);
            check(View().Earned.SequenceEqual(new[] { 1, 50, 51 }), "grant and test levels never confer achievements");
            var real = live.Find(65625) ?? throw new InvalidDataException("Missing 65625.");
            var accepted = runs.QuestAccept(Next("accept"), real.Id, real.IssuerNpc);
            Expect(accepted.Accepted, "65625 accept: " + accepted.Reason);
            check(!runs.QuestComplete(Next("bad"), real.Id, real.ReceiverNpc + 1, 0).Accepted &&
                !View().Titles.Contains(183), "failed report cannot give a title");
            var report = Next("report");
            var done = runs.QuestComplete(report, real.Id, real.ReceiverNpc, 0);
            Expect(done.Accepted, "65625 complete: " + done.Reason);
            runs.QuestComplete(report, real.Id, real.ReceiverNpc, 0);
            var earned = View();
            check(earned.Earned.Contains(1029) && earned.Titles.SequenceEqual(new[] { 183 }) &&
                !earned.Earned.Contains(129), "real 65625 settlement -> 1029 and title 183 only");
            check(No(Call(host, "equip", 2, earned.Revision), "unearned-title"), "refuse a title from quest-grant");
            var equip = Call(host, "equip", 183, earned.Revision);
            check(Ok(equip) && View().Title == 183, "equip a legitimately earned title");
            check(No(Call(host, "equip", 0, earned.Revision), "stale-title") && View().Title == 183, "stale title change refused");

            runs.QuestGrant(Next("prepare"), [66898, 65963]);
            foreach (var (quest, achievement) in new[] { (66899, 899), (65964, 1129) })
            {
                var q = live.Find(quest) ?? throw new InvalidDataException($"Missing {quest}.");
                var start = runs.QuestAccept(Next("accept"), q.Id, q.IssuerNpc);
                Expect(start.Accepted, $"{q.Id} accept: {start.Reason}");
                if (q.Rewards.OptionalItems.Count > 0)
                    check(!runs.QuestComplete(Next("bad-choice"), q.Id, q.ReceiverNpc, -2).Accepted &&
                        !View().Earned.Contains(achievement), "a failed optional reward choice does not earn credit");
                var result = runs.QuestComplete(Next("report"), q.Id, q.ReceiverNpc, 0);
                check(result.Accepted && View().Earned.Contains(achievement), $"real {quest} -> {achievement}");
            }
            check(View().Titles.Contains(211) && View().Title == 183, "earning a second title preserves the equipped title");

            foreach (int id in flags)
            {
                var a = runs.QuestAccept(Next("offer"), id, 1);
                Expect(a.Accepted, $"fixture {id} accept: {a.Reason}");
                var c = runs.QuestComplete(Next("finish"), id, 2, 0);
                Expect(c.Accepted, $"fixture {id} complete: {c.Reason}");
            }
            var chained = View();
            check(new[] { 313, 314, 315, 316, 317, 318 }.All(chained.Earned.Contains) &&
                chained.Pending is [{ Achievement: 318, Item: 2908 }] &&
                runs.ReadInventorySlots(owner, character).Slots.All(s => s.ItemId != 2908), "quest-any cascade; item pending, never issued");
            savedRevision = chained.Revision!;
            savedPoints = chained.Points;
            character = "second";
            check(View() is { Defeats: 0, Points: 0, Title: null } && No(Call(host, "equip", 183, savedRevision), "stale-title"),
                "new character cannot borrow title or progress");
            var other = runs.EnterFieldRun(Next("new-field"), "offline", build, 21).Run!;
            router.Observe(death);
            check(View().Defeats == 0, "stale field receipt cannot follow a character switch");
            router.Observe(death with { FieldRun = other.Id });
            check(View().Defeats == 1, "two characters have separate receipt histories");
            runs.EndFieldRun(Next("leave-other"), other.Id);
            other = runs.EnterFieldRun(Next("same-field"), "offline", build, 21).Run!;
            router.Observe(death with { FieldRun = other.Id });
            router.Observe(death with { FieldRun = other.Id });
            check(View().Defeats == 2, "same territory, new field visit, same placement and generation");
            check(!Call(host, "sync").ToJsonString().Contains(other.Id, StringComparison.Ordinal),
                "the internal visit key never leaves the server");
            runs.EndFieldRun(Next("leave-other-again"), other.Id);
            owner = "companions-check";
            character = "companion-check";
            runs.CreateCharacter(Next("companion"), "THM");
            var companion = runs.EnterFieldRun(Next("companion-start"), "offline", build, 19).Run!;
            runs.AwardRunExperience(Next("companion-exp"), 1, toTwenty);
            router.Observe(death with { FieldRun = companion.Id });
            check(runs.GetCharacter(owner, character).Career.Progress["THM"].Level == 20 &&
                View() is { Defeats: 0, Points: 0 }, "companions level up without earning player achievements");
            runs.EndFieldRun(Next("companion-leave"), companion.Id);
            character = "second";
            owner = "different";
            check(No(Call(host, "sync"), "character-owner-mismatch"), "ownership checked on every request");
            owner = "synthetic";
            character = "first";
            runs.Flush();
        }
        using (var runs = Open(SaveMode.WriteThrough))
        {
            var host = Attach(Context(runs)) ?? throw new InvalidDataException("Reattach failed.");
            var view = runs.AchievementSnapshot(Next("reload"));
            check(view.Points == savedPoints && view.Title == 183 && view.Revision == savedRevision && view.Defeats == 101 &&
                view.Pending is [{ Achievement: 318, Item: 2908 }], "reload preserves count, points, title and pending item");
            check(Ok(Call(host, "equip", 0, savedRevision)) && runs.AchievementSnapshot(Next("after")).Title is null, "clear title");
            Environment.SetEnvironmentVariable(RunService.AchievementSwitch, null);
            check(Attach(Context(runs)) == null && No(Call(host, "sync"), "achievements-disabled"), "disabled mode refuses a stale host");
        }
        using (var runs = Open(SaveMode.Deferred))
        {
            var s = runs.GetCharacter(owner, character).Career.ClientAchievements;
            check(s != null && s.Title == null && s.Earned.Contains(1029), "clearing title retained the entitlement");
        }
    }
}
