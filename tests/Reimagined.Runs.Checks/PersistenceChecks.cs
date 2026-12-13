using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

/// <summary>
/// Checks for the authority's Deferred save mode: in-memory state, background writer, receipt retention.
/// Each deferred store runs with REIMAGINED_SAVE_VERIFY=1, so every commit and rollback is compared with a full
/// serialisation of the live state.
/// </summary>
static class PersistenceChecks
{
    const string Owner = "owner";
    const string Character = "character";

    public static void Run(string project, Action<string, Action> check, List<object> details)
    {
        check("deferred_failed_operations_leave_memory_and_disk_unchanged", () => FailedOperations(project));
        check("deferred_writer_survives_process_kills_mid_write_and_replays_operations_once", () => details.Add(CrashKills(project)));
        check("load_restores_a_save_left_between_the_two_renames_of_file_replace", () => InterruptedReplace(project));
        check("deferred_restart_replays_full_compacted_and_conflicting_receipts", () => RestartReplay(project));
        check("deferred_owner_lock_rejects_a_second_store_until_disposed", () => OwnerLock(project));
        check("deferred_reads_and_results_are_detached_from_live_state", () => DetachedReads(project));
        check("receipt_retention_migrates_a_legacy_fixture_without_changing_career_data", () => details.Add(RealSaveMigration(project)));
    }

    static string Directory(string project)
    {
        var directory = Path.Combine(project, "state/run-checks", "persist-" + Guid.NewGuid().ToString("N"));
        System.IO.Directory.CreateDirectory(directory);
        return directory;
    }

    static string ViewJson(RunService service) => JsonSerializer.Serialize(service.GetCharacter(Owner, Character));

    static void FailedOperations(string project)
    {
        var directory = Directory(project);
        try
        {
            var path = Path.Combine(directory, "career.json");
            var catalog = Fixture.CatalogFixture();
            var number = 0;
            Operation Op() => new("op-" + ++number, Owner, Character);
            using (var service = new RunService(catalog, path, saveMode: SaveMode.Deferred))
            {
                service.CreateCharacter(Op(), "THM");
                service.EnterRun(Op(), Fixture.Dungeon(), "test.build", 123);
                service.AwardEnemyLoot(Op(), [new EnemyLoot("chitin", false)]);
                var before = ViewJson(service);
                var revision = service.Revision;
                // Throws after the first item was already added to career and run.
                Reject("invalid-enemy-loot", () => service.AwardEnemyLoot(Op(), [new EnemyLoot("chitin", false), new EnemyLoot("", false)]));
                Reject("career-change-during-run", () => service.SelectJob(Op(), "THM"));
                Reject("invalid-boss-reward", () => service.RecordBossDefeat(Op(), "not-a-boss"));
                Equal(before, ViewJson(service));
                Equal(revision, service.Revision);
                service.Flush();
            }
            // The flushed file matches the in-memory state and loads in the shared write-through mode.
            using var reopened = new RunService(catalog, path);
            var view = reopened.GetCharacter(Owner, Character);
            Equal(1, view.Career.QuestItems["chitin"]);
            Equal(1, view.Run!.ObtainedLoot["chitin"]);
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    static void DetachedReads(string project)
    {
        var directory = Directory(project);
        try
        {
            var path = Path.Combine(directory, "career.json");
            using var service = new RunService(Fixture.CatalogFixture(), path, saveMode: SaveMode.Deferred);
            service.CreateCharacter(new Operation("create", Owner, Character), "THM");
            var entered = service.EnterRun(new Operation("enter", Owner, Character), Fixture.Dungeon(), "test.build", 123);
            var view = service.GetCharacter(Owner, Character);
            var combined = service.GetCharacterWithSettlement(Owner, Character);
            var listed = service.ListCharacters(Owner);
            var snapshot = JsonSerializer.Serialize(new object[] { entered, view, combined, listed });
            service.AwardRunExperience(new Operation("xp", Owner, Character), 500, 50);
            service.AwardEnemyLoot(new Operation("loot", Owner, Character), [new EnemyLoot("chitin", false)]);
            // Earlier reads and results must not observe later mutations (replies are serialised outside every lock).
            Equal(snapshot, JsonSerializer.Serialize(new object[] { entered, view, combined, listed }));
            True(!ReferenceEquals(view.Career, combined.View.Career));
            Equal(50L, service.GetCharacter(Owner, Character).Run!.EarnedCareerExperience);
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    static void OwnerLock(string project)
    {
        var directory = Directory(project);
        try
        {
            var path = Path.Combine(directory, "career.json");
            var catalog = Fixture.CatalogFixture();
            using (var owner = new RunService(catalog, path, saveMode: SaveMode.Deferred))
            {
                owner.CreateCharacter(new Operation("create", Owner, Character), "THM");
                try { using var second = new RunService(catalog, path, saveMode: SaveMode.Deferred); throw new Exception("Second owner was accepted."); }
                catch (IOException) { }
            }
            using var after = new RunService(catalog, path, saveMode: SaveMode.Deferred);
            Equal(Character, after.GetCharacter(Owner, Character).Career.CharacterId);
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    /// <summary>
    /// E27: File.Replace renames the save to .previous and then the temporary file to the save. The state between the two
    /// renames (what a kill there leaves behind) is built by hand here, so the restore is checked on every run instead of
    /// only when a timed kill happens to land in that window.
    /// </summary>
    static void InterruptedReplace(string project)
    {
        var directory = Directory(project);
        try
        {
            var path = Path.Combine(directory, "career.json");
            var previous = path + ".previous";
            var catalog = Fixture.CatalogFixture();
            using (var service = new RunService(catalog, path, saveMode: SaveMode.Deferred))
            {
                service.CreateCharacter(new Operation("create", Owner, Character), "THM");
                service.Flush();
                service.EnterRun(new Operation("enter", Owner, Character), Fixture.Dungeon(), "test.build", 1);
                service.AwardRunExperience(new Operation("xp-1", Owner, Character), 0, 3);
                service.Flush();
            }
            True(File.Exists(previous));
            void Interrupt()
            {
                // The last durable save becomes .previous; the newer, unacknowledged version is still a temporary file.
                File.Delete(previous);
                File.Move(path, previous);
                File.WriteAllText(path + "." + Guid.NewGuid().ToString("N") + ".tmp", "unacknowledged write; never loaded");
            }
            Interrupt();
            using (var authority = new RunService(catalog, path, saveMode: SaveMode.Deferred))
                Equal(3L, authority.GetCharacter(Owner, Character).Run!.EarnedCareerExperience);
            True(File.Exists(path));
            Equal(0, System.IO.Directory.GetFiles(directory, "*.tmp").Length);
            Equal(0, System.IO.Directory.GetFiles(directory, "*.restore").Length);
            // The shared write-through reader restores it the same way (it holds the per-call lock file while loading).
            Interrupt();
            var reader = new RunService(catalog, path);
            Equal(3L, reader.GetCharacter(Owner, Character).Run!.EarnedCareerExperience);
            True(File.Exists(path) && File.Exists(previous));
            Equal(0, System.IO.Directory.GetFiles(directory, "*.tmp").Length);
            // A kill during a restore (before its move) leaves a .restore copy: the next load restores again and removes it.
            Interrupt();
            File.WriteAllText(path + "." + Guid.NewGuid().ToString("N") + ".restore", "partial restore copy; never loaded");
            using (var authority = new RunService(catalog, path, saveMode: SaveMode.Deferred))
                Equal(3L, authority.GetCharacter(Owner, Character).Run!.EarnedCareerExperience);
            Equal(0, System.IO.Directory.GetFiles(directory, "*.restore").Length);
            Equal(0, System.IO.Directory.GetFiles(directory, "*.tmp").Length);
            // A save removed without a temporary file of its own is not resurrected from .previous.
            foreach (var stale in System.IO.Directory.GetFiles(directory, "*.tmp")) File.Delete(stale);
            File.Delete(path);
            using (var fresh = new RunService(catalog, path, saveMode: SaveMode.Deferred))
                True(!fresh.ListCharacters(Owner).Any());
            True(!File.Exists(path));
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    static void RestartReplay(string project)
    {
        var directory = Directory(project);
        try
        {
            var path = Path.Combine(directory, "career.json");
            var catalog = Fixture.CatalogFixture();
            var xp = new Operation("xp-first", Owner, Character);
            CharacterView original;
            using (var service = new RunService(catalog, path, saveMode: SaveMode.Deferred))
            {
                service.CreateCharacter(new Operation("create-1", Owner, Character), "THM");
                service.EnterRun(new Operation("enter", Owner, Character), Fixture.Dungeon(), "test.build", 123);
                original = service.AwardRunExperience(xp, 0, 5);
                service.WhenDurable(service.Revision).Wait();
            }
            using (var restarted = new RunService(catalog, path, saveMode: SaveMode.Deferred))
            {
                // Full receipt: the original reply is returned and nothing is granted twice.
                Equal(JsonSerializer.Serialize(original), JsonSerializer.Serialize(restarted.AwardRunExperience(xp, 0, 5)));
                Equal(5L, restarted.GetCharacter(Owner, Character).Run!.EarnedCareerExperience);
                Reject("operation-conflict", () => restarted.AwardRunExperience(xp, 0, 6));
                // Push it out of the full-result window; inside the active run it stays as a hash-only receipt.
                for (var i = 0; i < 12; i++) restarted.AwardRunExperience(new Operation("xp-" + i, Owner, Character), 0, 1);
                var current = restarted.GetCharacter(Owner, Character);
                Equal(17L, current.Run!.EarnedCareerExperience);
                var replay = restarted.AwardRunExperience(xp, 0, 5);
                Equal(17L, replay.Run!.EarnedCareerExperience);
                Reject("operation-conflict", () => restarted.AwardRunExperience(xp, 0, 6));
                restarted.RecordBossDefeat(new Operation("boss", Owner, Character), "boss");
                restarted.SettleRun(new Operation("settle", Owner, Character), current.Run.Id);
            }
            using (var settled = new RunService(catalog, path, saveMode: SaveMode.Deferred))
            {
                // A settled run's receipts leave once newer operations fill the window; settlement stays idempotent.
                for (var i = 0; i < 10; i++) settled.GrantEquipment(new Operation("gear-" + i, Owner, Character), "item-" + i);
                var again = settled.SettleRun(new Operation("settle-other", Owner, Character), original.Run!.Id);
                Equal(117L, again.CareerExperienceAwarded);
                settled.Flush();
            }
            var payload = JsonNode.Parse(JsonNode.Parse(File.ReadAllText(path))!["payload"]!.GetValue<string>())!;
            var receipts = payload["receipts"]!.AsObject();
            True(receipts.Count <= SaveStoreLimits.FullResults + 1);
            True(receipts.Any(r => r.Key.EndsWith("\0create-1", StringComparison.Ordinal)));
            True(!receipts.Any(r => r.Key.EndsWith("\0xp-first", StringComparison.Ordinal)));
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    // ------------------------------------------------------------------ crash safety (child process)

    /// <summary>Set in a save-writer child's environment: such a process never runs the suite or spawns children.</summary>
    public const string ChildVariable = "REIMAGINED_SAVE_WRITER_CHILD";
    /// <summary>A child is killed by its parent within a second; this cap ends it even if the parent never does.</summary>
    static readonly TimeSpan ChildLifetime = TimeSpan.FromSeconds(60);

    public static int Child(string path, int? parentId = null)
    {
        // Watchdog: exit when the parent is gone or the lifetime cap is reached (a child must never outlive the check).
        var started = Stopwatch.StartNew();
        Process? parent = null;
        try { if (parentId is { } id) parent = Process.GetProcessById(id); } catch (ArgumentException) { return 3; }
        new Thread(() =>
        {
            while (true)
            {
                Thread.Sleep(250);
                if (started.Elapsed > ChildLifetime || parent is { HasExited: true }) Environment.Exit(4);
            }
        }) { IsBackground = true }.Start();
        var catalog = Fixture.CatalogFixture();
        using var service = new RunService(catalog, path, saveMode: SaveMode.Deferred);
        if (!service.ListCharacters(Owner).Any())
        {
            // Bulk so each write takes long enough to be interrupted: many characters with long names.
            for (var i = 0; i < 300; i++)
                service.CreateCharacter(new Operation("bulk-" + i, Owner, "bulk-" + i), "THM", "bulk character " + i + new string('x', 10));
            service.CreateCharacter(new Operation("create", Owner, Character), "THM");
            service.EnterRun(new Operation("enter", Owner, Character), Fixture.Dungeon(), "test.build", 9);
        }
        var applied = service.GetCharacter(Owner, Character).Run!.EarnedCareerExperience;
        Console.WriteLine("resume " + applied);
        // Every op adds exactly one career XP to the run; a double application would show as XP > highest op index.
        for (var i = applied + 1; ; i++)
        {
            var view = service.AwardRunExperience(new Operation("xp-" + i, Owner, Character), 0, 1);
            if (i % 10 == 0)
            {
                service.WhenDurable(view.Revision).Wait();
                Console.WriteLine("durable " + i);
            }
        }
    }

    static object CrashKills(string project)
    {
        var directory = Directory(project);
        try
        {
            var path = Path.Combine(directory, "career.json");
            var random = new Random(20261204);
            long lastDurable = 0;
            var kills = 0;
            var killsDuringWrite = 0;
            var killsBeforeFirstSave = 0;
            var killsBetweenReplaceRenames = 0;
            var maxFile = 0L;
            for (var round = 0; round < 20; round++)
            {
                // Same host as this process: "dotnet <dll> ..." when run through dotnet, "<apphost> ..." when run as the exe.
                var host = Environment.ProcessPath!;
                var start = new ProcessStartInfo(host) { RedirectStandardOutput = true, UseShellExecute = false };
                if (Path.GetFileNameWithoutExtension(host).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
                    start.ArgumentList.Add(typeof(PersistenceChecks).Assembly.Location);
                start.ArgumentList.Add("save-writer-child");
                start.ArgumentList.Add(path);
                start.ArgumentList.Add(Environment.ProcessId.ToString(System.Globalization.CultureInfo.InvariantCulture));
                start.Environment["REIMAGINED_SAVE_VERIFY"] = "0";
                start.Environment[ChildVariable] = "1";
                using var child = Process.Start(start)!;
                var resumed = child.StandardOutput.ReadLine() ?? throw new Exception("Child exited before resuming.");
                True(resumed.StartsWith("resume ", StringComparison.Ordinal));
                // The resumed count is what survived the previous kill: never less than what was acknowledged as durable.
                True(long.Parse(resumed[7..]) >= lastDurable);
                var until = Stopwatch.StartNew();
                var wait = random.Next(150, 900);
                while (until.ElapsedMilliseconds < wait)
                {
                    var line = child.StandardOutput.ReadLine();
                    if (line is null) throw new Exception("Child exited unexpectedly.");
                    if (line.StartsWith("durable ", StringComparison.Ordinal)) lastDurable = long.Parse(line[8..]);
                }
                child.Kill(entireProcessTree: true);
                child.WaitForExit();
                kills++;
                // A temporary file left behind means the kill landed between creating and replacing it.
                if (System.IO.Directory.GetFiles(directory, "*.tmp").Length > 0) killsDuringWrite++;
                // E8: the first child creates 300 characters and prints "resume 0" before its first deferred save is on disk; a kill
                // 150-900 ms later can land before that save exists (slower disk or a busy machine: the E7 runs). Nothing was
                // acknowledged durable then, so a missing file is correct; once anything was acknowledged, it must exist.
                // E27: a kill between the two renames of File.Replace leaves no save, the last durable version as .previous and
                // the new temporary file (MEASURED in the scratch reproduction). The next load restores .previous.
                var betweenRenames = !File.Exists(path) && File.Exists(path + ".previous");
                if (betweenRenames)
                {
                    True(System.IO.Directory.GetFiles(directory, "*.tmp").Length > 0);
                    killsBetweenReplaceRenames++;
                }
                else if (!File.Exists(path))
                {
                    True(lastDurable == 0);
                    killsBeforeFirstSave++;
                    continue;
                }
                // The file loads (checksum verified) in a fresh process-independent reader.
                using var reader = new RunService(Fixture.CatalogFixture(), path);
                var survived = reader.GetCharacter(Owner, Character).Run!.EarnedCareerExperience;
                True(survived >= lastDurable);
                maxFile = Math.Max(maxFile, new FileInfo(path).Length);
            }
            // Replaying every acknowledged operation after the last kill grants nothing twice.
            using var final = new RunService(Fixture.CatalogFixture(), path, saveMode: SaveMode.Deferred);
            var total = final.GetCharacter(Owner, Character).Run!.EarnedCareerExperience;
            for (var i = Math.Max(1, lastDurable - 20); i <= lastDurable; i++)
                final.AwardRunExperience(new Operation("xp-" + i, Owner, Character), 0, 1);
            Equal(total, final.GetCharacter(Owner, Character).Run!.EarnedCareerExperience);
            return new { name = "crash_kill_rounds", kills, killsDuringWrite, killsBeforeFirstSave, killsBetweenReplaceRenames, lastAcknowledgedDurableOperation = lastDurable, survivedOperations = total,
                largestSaveBytes = maxFile, leftoverTemporaryFiles = System.IO.Directory.GetFiles(directory, "*.tmp").Length };
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    // ------------------------------------------------------------------ synthetic legacy receipt migration

    static object RealSaveMigration(string project)
    {
        var directory = Directory(project);
        try
        {
            var jobs = Path.Combine(project, "data/jobs");
            SkillCatalog Catalog() => SkillCatalog.Load(Path.Combine(jobs, "blackmage-v31.json"), Path.Combine(jobs, "conjurer-starter.json"),
                Path.Combine(jobs, "marauder-starter.json"), Path.Combine(jobs, "archer-starter.json"), Path.Combine(jobs, "job-promotions.json"),
                Path.Combine(jobs, "job-quests.json"), Path.Combine(jobs, "quest-rewards.json"));
            var real = Path.Combine(directory, "legacy-fixture.json");
            using (var seed = new RunService(Catalog(), real))
                seed.CreateCharacter(new Operation("create-legacy", Owner, Character), "THM");
            var envelope = JsonNode.Parse(File.ReadAllBytes(real))!;
            var payload = JsonNode.Parse(envelope["payload"]!.GetValue<string>())!;
            var legacyReceipt = payload["receipts"]!.AsObject().Single().Value!.AsObject();
            foreach (var key in new[] { "characterId", "runId", "sequence", "kind", "pinned" }) legacyReceipt.Remove(key);
            var legacy = payload.ToJsonString();
            envelope["payload"] = legacy;
            envelope["sha256"] = Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(legacy)));
            File.WriteAllText(real, envelope.ToJsonString());
            var originalBytes = File.ReadAllBytes(real);
            var originalHash = Convert.ToHexString(SHA256.HashData(originalBytes));
            var reference = Path.Combine(directory, "reference.json");
            var migrated = Path.Combine(directory, "careers.json");
            File.WriteAllBytes(reference, originalBytes);
            File.WriteAllBytes(migrated, originalBytes);
            using (var authority = new RunService(Catalog(), migrated, saveMode: SaveMode.Deferred)) authority.Flush();
            Equal(originalHash, Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(real))));
            Equal(originalHash, Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(migrated + ".pre-receipt-retention"))));
            JsonNode Payload(string file) => JsonNode.Parse(JsonNode.Parse(File.ReadAllText(file))!["payload"]!.GetValue<string>())!;
            var before = Payload(reference);
            var after = Payload(migrated);
            True(JsonNode.DeepEquals(before["runs"], after["runs"]));
            True(JsonNode.DeepEquals(before["settlements"], after["settlements"]));
            Equal(before["revision"]!.GetValue<long>(), after["revision"]!.GetValue<long>());
            // Careers are compared through the same reader so load-time reconciliation applies to both sides.
            var oldReader = new RunService(Catalog(), reference);
            var newReader = new RunService(Catalog(), migrated);
            var careers = before["careers"]!.AsObject();
            foreach (var (id, career) in careers)
            {
                var owner = career!["ownerId"]!.GetValue<string>();
                Equal(JsonSerializer.Serialize(oldReader.GetCharacter(owner, id)), JsonSerializer.Serialize(newReader.GetCharacter(owner, id)));
            }
            var oldReceipts = before["receipts"]!.AsObject();
            var newReceipts = after["receipts"]!.AsObject();
            foreach (var (key, receipt) in newReceipts)
                Equal(oldReceipts[key]!["payloadHash"]!.GetValue<string>(), receipt!["payloadHash"]!.GetValue<string>());
            True(newReceipts.Count < oldReceipts.Count || oldReceipts.Count <= SaveStoreLimits.FullResults * careers.Count);
            return new { name = "synthetic_legacy_save_migration", originalBytes = originalBytes.Length, migratedBytes = new FileInfo(migrated).Length,
                careers = careers.Count, receiptsBefore = oldReceipts.Count, receiptsAfter = newReceipts.Count,
                fullResultsAfter = newReceipts.Count(r => r.Value!["resultJson"] is not null), fixtureUnchanged = true };
        }
        finally { System.IO.Directory.Delete(directory, true); }
    }

    static void True(bool condition) { if (!condition) throw new Exception("Expected true."); }
    static void Equal<T>(T expected, T actual)
    {
        if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"Expected {expected}, got {actual}.");
    }
    static void Reject(string code, Action action)
    {
        try { action(); throw new Exception("Expected rejection " + code); }
        catch (RuleException error) when (error.Code == code) { }
    }
}

static class SaveStoreLimits
{
    // Mirrors SaveStore.FullResultsPerCharacter.
    public const int FullResults = 8;
}
