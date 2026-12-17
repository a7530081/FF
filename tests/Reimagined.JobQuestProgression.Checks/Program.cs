using Reimagined.Runs;

// Standalone server-rules replay. Every run creates new disposable characters in the build
// output. Never opens a user-supplied save. No game, network, or host is needed.
try
{
    Verify(args);
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine("FAIL job progression " + error);
    return 1;
}

static void Verify(string[] args)
{
    var root = Path.GetFullPath(args.Length == 0 ? Environment.CurrentDirectory : args[0]);
    var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
    var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
    var starters = StarterData.Load(root);
    var live = QuestCatalog.Load(Path.Combine(root, "data/original-client/quests/playable.json"));
    var output = Path.Combine(AppContext.BaseDirectory, "synthetic", Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(output);
    var sequence = 0;
    Operation Op() => new("jobtest-" + ++sequence, "offline", "actor");
    Career Read(RunService service) => service.GetCharacter("offline", "actor").Career;
    RunService Open(string name, QuestCatalog quests, bool enabled = true, SaveMode mode = SaveMode.WriteThrough)
    {
        var service = new RunService(skills, Path.Combine(output, name + ".json"), saveMode: mode)
            { OriginalKitRuns = true, OriginalSoulCrystals = enabled, QuestLockInterim = false };
        service.AttachItems(items, starters);
        service.AttachQuests(quests);
        return service;
    }
    static void Require(bool ok, string check)
    {
        if (!ok) throw new InvalidDataException(check);
    }
    static void Reject(Action call, string expected)
    {
        try { call(); }
        catch (RuleException e) when (e.Code == expected) { return; }
        throw new InvalidDataException("Expected refusal " + expected);
    }
    void Start(RunService s, string job, int level)
    {
        s.CreateCharacter(Op(), job);
        if (level > 1)
            s.GrantCareerExperience(Op(), job, Enumerable.Range(1, level - 1).Sum(RunService.CareerExperienceToNext));
    }
    QuestDef FromSheet(int id) => live.Find(id) ?? throw new InvalidDataException("Missing playable row " + id);
    JobQuestDefinition Job(int id) => skills.JobQuests.Single(q => q.QuestId == id);

    // A minimal dialogue fixture is used only to exercise settlement of a non-playable row.
    // It models neither the real encounter nor the client event sequence.
    QuestDef SettlementFixture(int id, string category)
    {
        var q = Job(id);
        return new(id, q.Name, q.RequiredLevel, category, 0, q.SourcePreviousQuestIds, "all", q.Issuer.Id, q.Receiver.Id,
            [new(0, "accept", [q.Issuer.Id], []), new(1, "talk", [q.Receiver.Id], []),
             new(255, "report", [q.Receiver.Id], [])], new QuestRewardDef(0, 0, [], []));
    }
    QuestCatalog Combined(params QuestDef[] fixtures) =>
        new(live.Quests.Values.Where(q => !fixtures.Any(f => f.Id == q.Id)).Concat(fixtures),
            live.Aliases.ToDictionary(pair => pair.Key, pair => pair.Value.ToHashSet()));

    void ToReport(RunService s, QuestDef q)
    {
        var accepted = s.QuestAccept(Op(), q.Id, q.IssuerNpc);
        Require(accepted.Accepted, $"accept {q.Id}: {accepted.Reason}");
        foreach (var step in q.Steps.Where(step => step.Seq is > 0 and < 255))
        {
            Require(step.Type == "talk" && step.TargetNpcs.Count > 0, $"unexpected step {q.Id}/{step.Seq}");
            var talk = s.QuestTalk(Op(), q.Id, step.TargetNpcs[0], step.Seq);
            Require(talk.Accepted, $"talk {q.Id}/{step.Seq}: {talk.Reason}");
        }
        Require(s.GetQuestSnapshot(Op()).Active.Single(e => e.Quest == q.Id).Seq == 255, "await report " + q.Id);
    }
    void Report(RunService s, QuestDef q)
    {
        var done = s.QuestComplete(Op(), q.Id, q.ReceiverNpc, 0);
        Require(done.Accepted && done.Cleared && done.CompleteFlag, $"report {q.Id}: {done.Reason}");
    }
    InventoryRequest PutOn(RunService s, int stone)
    {
        var at = s.GetInventorySnapshot(Op()).Slots.Single(x => x.ItemId == stone);
        Require(at.Quantity == 1 && at.Container != InvContainers.Equipped, "one loose crystal " + stone);
        return new("exchange", at.Container, at.Slot, 0, 0, InvContainers.Equipped, 13, 0, 0);
    }
    static InventoryRequest Remove(InventoryRequest equip) =>
        new("move", InvContainers.Equipped, 13, 0, 0, equip.SrcContainer, equip.SrcSlot, 0, 0);
    void Change(RunService s, InventoryRequest request, string expected)
    {
        var outcome = s.InventoryOperate(Op(), request);
        Require(outcome.Result.Accepted && outcome.Job == expected, $"change to {expected}: {outcome.Result.Reason}");
    }
    void NotQualified(RunService s, string job, int id)
    {
        var c = Read(s);
        Require(!c.QualifiedJobs.Contains(job) && !c.UnlockedJobs.Contains(job) &&
            !c.JobQuests.ContainsKey(id) && !c.UnlockFlags.Contains("jobquest." + id), "no early qualification " + job);
    }

    // Real 66633 has three dialogue objectives, two prerequisite clears and a listed item reward.
    // Replay an older report, then re-open the character in the physical-stone mode.
    var scholar = FromSheet(66633);
    Require(scholar.Rewards.Items.Single(i => i.ItemId == 4550).Count == 1 &&
        scholar.Steps.Count(s => s.Type == "talk") == 3, "SCH source");
    using (var s = Open("old-report", live, enabled: false))
    {
        Start(s, "ACN", 30);
        s.QuestGrant(Op(), scholar.Previous);
        ToReport(s, scholar);
        Report(s, scholar);
        NotQualified(s, "SCH", scholar.Id);
        Require(Read(s).RewardedQuestIds.Contains(scholar.Id), "older paid report");
        _ = PutOn(s, 4550);
    }
    InventoryRequest scholarEquip;
    using (var s = Open("old-report", live, mode: SaveMode.Deferred))
    {
        scholarEquip = PutOn(s, 4550);
        var before = Read(s);
        Require(!s.PreviewSoulChange("offline", "actor", scholarEquip, true).Result.Accepted, "blocked preview");
        var preview = s.PreviewSoulChange("offline", "actor", scholarEquip, false);
        Require(preview.Result.Accepted && preview.Job == "SCH", "valid recovery preview");
        NotQualified(s, "SCH", scholar.Id);
        var bad = s.InventoryOperate(Op(), scholarEquip with { SrcItem = 4549 });
        Require(!bad.Result.Accepted && bad.Result.Reason == "stale-source", "stale equip after qualification checks");
        NotQualified(s, "SCH", scholar.Id);
        Change(s, scholarEquip, "SCH");
        var after = Read(s);
        Require(after.QualifiedJobs.Contains("SCH") && after.UnlockedJobs.Contains("SCH") &&
            after.JobQuests[scholar.Id].Status == "completed" && after.UnlockFlags.Contains("jobquest.66633"), "recovered SCH");
        Require(after.Gil == before.Gil && after.Progress["ACN"].Experience == before.Progress["ACN"].Experience &&
            !after.Progress.ContainsKey("SCH") && after.RewardedQuestIds.SetEquals(before.RewardedQuestIds), "no replayed reward");
        Require(!after.UnlockedJobs.Contains("SMN"), "sibling job stays locked");
        Reject(() => s.SelectJob(Op(), "ACN"), "soul-change-required");
    }
    using (var s = Open("old-report", live))
    {
        Require(Read(s).SelectedJobId == "SCH" && Read(s).QualifiedJobs.Contains("SCH"), "reload selected SCH");
        Require(!s.QuestComplete(Op(), scholar.Id, scholar.ReceiverNpc, -1).Accepted, "no duplicate report");
        Change(s, Remove(scholarEquip), "ACN");
        Reject(() => s.SelectJob(Op(), "SCH"), "soul-change-required");
        Change(s, PutOn(s, 4550), "SCH");
    }
    Console.WriteLine("PASS 66633 playable row, paid legacy report, preview, manual recovery, reload and direct selection guard");

    using (var s = Open("unpaid", live))
    {
        Start(s, "ACN", 30);
        s.QuestGrant(Op(), [.. scholar.Previous, scholar.Id]);
        Require(s.GrantItem(Op(), 4550, 1).Result.Accepted, "seed stone only");
        var equip = PutOn(s, 4550);
        Require(s.PreviewSoulChange("offline", "actor", equip, false).Result.Reason == "soul-job-locked" &&
            s.InventoryOperate(Op(), equip).Result.Reason == "soul-job-locked", "unpaid clear cannot qualify");
        NotQualified(s, "SCH", scholar.Id);
    }
    Console.WriteLine("PASS completion flag and crystal alone do not grant SCH");

    // The PGL/MNK chain remains a settlement fixture, even if a source row is later registered.
    var pugilist = SettlementFixture(66103, "格鬥士");
    var monk = SettlementFixture(66597, "格鬥士");
    var guild = FromSheet(65719);
    using (var s = Open("monk", Combined(pugilist, monk)))
    {
        Start(s, "PGL", 30);
        s.QuestGrant(Op(), [.. pugilist.Previous, 66049]);
        Require(s.QuestAccept(Op(), monk.Id, monk.IssuerNpc).Reason == "promotion-requirements", "missing PGL 30 report");
        ToReport(s, pugilist);
        Require(s.QuestComplete(Op(), guild.Id, guild.IssuerNpc, -1).Accepted, "admit THM");
        s.SelectJob(Op(), "THM");
        var refused = s.QuestComplete(Op(), pugilist.Id, pugilist.ReceiverNpc, -1);
        Require(!refused.Accepted && refused.Reason == "class" && refused.Reward == null, "PGL report on THM");
        var held = Read(s);
        Require(!held.RewardedQuestIds.Contains(pugilist.Id) && !held.JobQuests.ContainsKey(pugilist.Id) &&
            !held.UnlockFlags.Contains("jobquest.66103") && held.ClientQuests!.Active[pugilist.Id].Seq == 255, "rejected report atomic");
        s.SelectJob(Op(), "PGL");
        Report(s, pugilist);
        Require(Read(s).JobQuests[pugilist.Id].Status == "completed", "class quest logged");
        Reject(() => s.AcceptJobQuest(Op(), monk.Id, monk.IssuerNpc), "original-job-quest-required");
        Reject(() => s.FinishJobQuest(Op(), monk.Id, monk.ReceiverNpc), "original-job-quest-required");
        ToReport(s, monk);
        NotQualified(s, "MNK", monk.Id);
        Report(s, monk);
        Require(Read(s).SelectedJobId == "PGL", "no automatic promotion");
        Reject(() => s.SelectJob(Op(), "MNK"), "soul-change-required");
        Change(s, PutOn(s, 4543), "MNK");
    }
    Console.WriteLine("PASS 66103/66597 settlement fixtures, wrong-class hand-in, required clear, manual promotion");

    var mage = SettlementFixture(66609, "咒術士");
    var followup = FromSheet(67214);
    using (var s = Open("mage", Combined(mage)))
    {
        Start(s, "THM", 50);
        s.QuestGrant(Op(), [.. mage.Previous, .. followup.Previous]);
        ToReport(s, mage);
        Report(s, mage);
        var equip = PutOn(s, 4548);
        Change(s, equip, "BLM");
        ToReport(s, followup);
        Change(s, Remove(equip), "THM");
        var blocked = s.QuestComplete(Op(), followup.Id, followup.ReceiverNpc, 0);
        Require(blocked.Reason == "class" && !Read(s).RewardedQuestIds.Contains(followup.Id), "BLM report after removing stone");
        Change(s, PutOn(s, 4548), "BLM");
        Report(s, followup);
    }
    Console.WriteLine("PASS playable 67214 job quest after fixture promotion, remove and restore stone before report");

    // 67636 is present in playable.json, but the legacy job quest table doesn't list it.
    // Its real SMN category must still reject a hand-in as SCH, even though the level track is shared.
    var summoner = SettlementFixture(66627, "巴術士");
    var summonerFollowup = FromSheet(67636);
    using (var s = Open("siblings", Combined(summoner)))
    {
        Start(s, "ACN", 50);
        s.QuestGrant(Op(), [.. scholar.Previous, .. summoner.Previous, .. summonerFollowup.Previous]);
        ToReport(s, scholar);
        Report(s, scholar);
        ToReport(s, summoner);
        Report(s, summoner);
        Change(s, PutOn(s, 4549), "SMN");
        ToReport(s, summonerFollowup);
        Change(s, PutOn(s, 4550), "SCH");
        var refused = s.QuestComplete(Op(), summonerFollowup.Id, summonerFollowup.ReceiverNpc, 0);
        Require(refused.Reason == "class" && !Read(s).RewardedQuestIds.Contains(summonerFollowup.Id), "SCH cannot report SMN");
        Change(s, PutOn(s, 4549), "SMN");
        Report(s, summonerFollowup);
        Require(Read(s).JobQuests[summonerFollowup.Id].Status == "completed", "SMN completion mirrored");
    }
    Console.WriteLine("PASS playable 67636 rejects the sibling job despite the shared level track");

    using (var s = Open("held", live))
    {
        Start(s, "PGL", 30);
        Reject(() => s.AcceptJobQuest(Op(), pugilist.Id, pugilist.IssuerNpc), "original-job-quest-required");
        Reject(() => s.FinishJobQuest(Op(), pugilist.Id, pugilist.ReceiverNpc), "original-job-quest-required");
        Require(!Read(s).JobQuests.ContainsKey(pugilist.Id), "no bypass of a held quest");
    }
    Console.WriteLine("PASS unavailable rows cannot be settled via legacy placeholders");

    using (var s = Open("legacy", live, enabled: false))
    {
        Start(s, "THM", 1);
        var first = Job(65881);
        s.AcceptJobQuest(Op(), first.QuestId, first.Issuer.Id);
        Require(Read(s).JobQuests.ContainsKey(first.QuestId), "legacy route remains available with feature off");
    }
    Console.WriteLine("PASS disabled mode retains legacy entry");
}
