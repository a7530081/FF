using Reimagined.Runs;

sealed partial class Checks
{
    void UpgradeChains(SkillCatalog catalog, DirectoryInfo scratch)
    {
        using var runs = new RunService(catalog, Path.Combine(scratch.FullName, "upgrades.json"), saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true, QuestLockInterim = false };

        Operation Legacy() => new("legacy-" + ++n, "legacy-owner", "legacy-player");
        runs.CreateCharacter(Legacy(), "PGL");
        runs.OriginalKitRuns = false;
        var legacy = runs.EnterFieldRun(Legacy(), "legacy-test", catalog.Builds.First(b => b.JobIds.Contains("PGL")).Id, 112UL).Run!;
        Check(!legacy.OriginalKit && legacy.Abilities.Count > 0 && legacy.Abilities.Keys.All(id =>
            catalog.Ability(id).MinPermanentLevel == 1), "Non-original field grants changed.");
        runs.EndFieldRun(Legacy(), legacy.Id);
        runs.OriginalKitRuns = true;
        var holes = new List<string>();
        void Verify(string id, int gate, string[] upgrades, int lower, string syncedAbility)
        {
            var job = catalog.Job(id);
            var baseJob = job.BaseJobId!;
            var build = catalog.Builds.First(b => b.JobIds.Contains(id)).Id;
            Operation Op() => new("upgrade-" + ++n, "upgrade-owner", "upgrade-" + id + "-" + gate);
            runs.CreateCharacter(Op(), baseJob);
            runs.GrantCareerExperience(Op(), baseJob, Enumerable.Range(1, 99).Sum(l => (long)RunService.CareerExperienceToNext(l)));
            foreach (var flag in job.RequiredUnlocks) runs.GrantUnlockFlag(Op(), flag);
            var gates = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();
            var enabled = catalog.Abilities.Where(a => RunService.PermanentlyEligible(job, 100, gates, a))
                .Select(a => a.RequiredQuestId).Where(q => q > 0 && q != gate && q != 66094).Distinct();
            foreach (var q in enabled) runs.GrantUnlockFlag(Op(), "jobquest." + q);
            runs.UnlockJob(Op(), id);
            runs.SelectJob(Op(), id);

            var before = runs.EnterFieldRun(Op(), "upgrade-test", build, 177UL).Run!;
            holes.AddRange(upgrades.Where(before.Abilities.ContainsKey));
            if (id == "MNK") Check(before.Abilities.ContainsKey("mnk.forbidden_chakra"),
                "A skill with its own quest incorrectly inherited a second quest.");
            if (id == "BLM") Check(before.Abilities.ContainsKey("blm.fire_iv") && before.Abilities.ContainsKey("thm.fire"),
                "An explicit keep-original pair was broken.");
            if (gate == 66599)
            {
                runs.EndFieldRun(Op(), before.Id);
                runs.QuestLockInterim = true;
                var interim = runs.EnterFieldRun(Op(), "interim-test", build, 180UL).Run!;
                Check(upgrades.All(interim.Abilities.ContainsKey), "Interim exemption did not reach upgrades.");
                runs.EndFieldRun(Op(), interim.Id);
                runs.QuestLockInterim = false;
                // Simulate an old quest identifier after its source sheet record is removed.
                var source = catalog.Ability("mnk.howling_fist").SourceActionIds[0];
                var maps = catalog.Kits.Values.Select(k => k.Generated?.Actions)
                    .OfType<Dictionary<int, GeneratedAction>>().Distinct().Where(m => m.ContainsKey(source))
                    .Select(m => (Map: m, Row: m[source])).ToArray();
                Check(maps.Length > 0, "Missing source for stale-record probe.");
                try
                {
                    foreach (var (m, _) in maps) m.Remove(source);
                    var stale = runs.EnterFieldRun(Op(), "removed-quest-test", build, 181UL).Run!;
                    Check(stale.Abilities.ContainsKey("mnk.enlightenment"), "A removed link still blocked the upgrade.");
                    runs.EndFieldRun(Op(), stale.Id);
                }
                finally { foreach (var (m, row) in maps) m[source] = row; }
                runs.EnterFieldRun(Op(), "upgrade-test", build, 182UL);
            }
            runs.GrantUnlockFlag(Op(), "jobquest." + gate);
            var after = runs.RefreshOriginalKit(Op()).Run!;
            Check(upgrades.All(after.Abilities.ContainsKey), $"Same-level refresh did not teach {string.Join(",", upgrades)}.");
            runs.EndFieldRun(Op(), after.Id);
            var sync = runs.EnterFieldRun(Op(), "upgrade-test", build, 178UL, lower).Run!;
            Check(sync.Abilities.ContainsKey(syncedAbility) && upgrades.All(a => !sync.Abilities.ContainsKey(a)),
                $"{id} lost its lower tier {syncedAbility} on sync.");
            runs.EndFieldRun(Op(), sync.Id);
        }

        Verify("MNK", 66599, ["mnk.enlightenment", "mnk.enlightened_meditation"], 60, "mnk.howling_fist");
        Verify("MNK", 67567, ["mnk.rising_phoenix", "mnk.phantom_rush", "mnk.elixir_burst"], 60, "mnk.elixir_field");
        Verify("BLM", 66612, ["blm.high_thunder"], 50, "blm.thunder_iii");
        Verify("WHM", 67257, ["whm.glare3"], 60, "whm.stone3");
        Verify("WHM", 66619, ["whm.holy3"], 60, "whm.holy");
        // A malformed cycle is rejected by normal catalog validation before a host may grant any abilities.
        var replacements = catalog.Ability("whm.glare").Replaces;
        var prior = replacements.Single();
        try
        {
            replacements[0] = "whm.glare3";
            bool refused = false;
            try { catalog.Validate(); }
            catch (InvalidDataException ex) when (ex.Message.Contains("cycle", StringComparison.OrdinalIgnoreCase)) { refused = true; }
            Check(refused, "Cycle was accepted.");
        }
        finally { replacements[0] = prior; catalog.Validate(); }
        Console.WriteLine("PASS draft, interim exemption, stale quest record and cycle rejection");
        Check(holes.Count == 0, "Granted upgrades before the replaced skill's quest: " + string.Join(",", holes));
        Console.WriteLine("PASS 5 quest gates, 8 upgrades, same-level refresh, independent quests and synced base skills");
    }
}
