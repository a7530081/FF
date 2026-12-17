using System.Text.Json;
using Reimagined.Runs;

// Rules only. No service loop, accounts, saves or character databases.
try
{
    VerifyRules();
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine($"ACN audit failed: {error.GetType().Name}: {error.Message}");
    return 1;
}

static void VerifyRules()
{
    var here = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Parent!.Parent!;
    if (here.Name != ".artifacts" || here.Parent?.Name != "acn-chain")
        throw new InvalidOperationException("Use verify.py");
    var root = Path.GetFullPath(Path.Combine(here.Parent.FullName, "../../../.."));
    int total = 0;
    void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(label);
        ++total;
    }
    QuestCatalog Trial(string tag)
    {
        return QuestCatalog.LoadStationReview(Path.Combine(here.FullName, tag + ".json"),
            (id, reason) => throw new InvalidDataException($"unexpected review rejection {id} {reason}"), true);
    }
    var live = QuestCatalog.Load(Path.Combine(root, "data/original-client/quests/playable.json"));
    const int start = 65991, branch = 65993, other = 65992, unlock = 66639;
    const int a = 4260926, b = 4260927;
    var issues = new Dictionary<int,string>();
    var posOnly = QuestCatalog.LoadStationReview(Path.Combine(here.FullName, "position-only.json"),
        (id, why) => issues.Add(id, why), true);
    Check(issues.Count == 1 && issues[start] == "missing-bnpc-name" && posOnly.Find(start) is null,
        "position fix must leave unresolved names blocked");
    Check(live.Find(start) is null && live.Find(branch) is null && live.Find(other) is null &&
          live.Find(unlock) != null && !live.Reachable(unlock), "live prerequisites");
    Check(!live.Battles.ByQuest.ContainsKey(branch) && !live.Battles.ByQuest.ContainsKey(other),
        "replace this check after a verified QB50 binding is added");
    var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
    Check(skills.Abilities.Any(x => x.RequiredQuestId == unlock && x.SourceActionIds.Contains(25803)),
        "skill mapping for 66639");
    Check(QuestCatalog.ClassJobIds["ACN"] == 26, "job mapping");

    // A synthetic completed prerequisite is used only to test the truth table. It never becomes a save.
    var action = skills.Abilities.Single(x => x.RequiredQuestId == unlock && x.SourceActionIds.Contains(25803));
    var owner = skills.Job("ACN");
    Check(action.MinPermanentLevel == 15, "job level");
    Check(!RunService.PermanentlyEligible(owner, 15, new HashSet<int>(), action), "level is insufficient");
    Check(!RunService.PermanentlyEligible(owner, 15, new HashSet<int> { start,branch }, action), "branch is insufficient");
    Check(!RunService.PermanentlyEligible(owner, 14, new HashSet<int> { unlock }, action), "completion alone is insufficient");
    Check(!RunService.PermanentlyEligible(skills.Job("THM"), 15, new HashSet<int> { unlock }, action), "wrong current job");
    Check(RunService.PermanentlyEligible(owner, 15, new HashSet<int> { unlock }, action), "fully eligible test character");

    var selected = Trial("legacy-name");
    var combined = new QuestCatalog(live.Quests.Values.Concat(selected.Quests.Values),
        live.Aliases.ToDictionary(pair => pair.Key, pair => pair.Value.ToHashSet())) { Battles = live.Battles };
    var rules = new QuestRules(combined);
    foreach (int id in new[] { start, branch, other, unlock })
        Check(!combined.Reachable(id), $"test-only placements must not open {id}");
    var first = combined.Find(start)!;
    var next = combined.Find(branch)!;
    var alt = combined.Find(other)!;
    var goal = combined.Find(unlock)!;
    Check(!combined.ServedFor(first, "event-enemies") && !combined.ServedFor(first, "eobj-interact") &&
          !combined.ServedFor(next, "quest-battle"), "unsupported capabilities");
    Check(first.PreviousJoin == "any" && first.Previous.SequenceEqual([65989,65990]) &&
          goal.PreviousJoin == "any" && goal.Previous.SequenceEqual([other,branch]), "any prerequisites");
    Check(next.PreviousJoin == "all" && next.Previous.SequenceEqual([65990,start]) &&
          alt.PreviousJoin == "all" && alt.Previous.SequenceEqual([65989,start]), "branch prerequisites");

    bool Can(QuestDef q, params int[] done) =>
        rules.AcceptBlock(new ClientQuestLog { Completed = new(done) }, q, "ACN", 15, 26) == null;
    Check(!Can(first) && Can(first,65989) && Can(first,65990), "intro alternatives");
    Check(!Can(next,65990) && !Can(next,start) && !Can(next,65989,start) && Can(next,65990,start),
         "65993 cannot borrow 65989");
    Check(!Can(alt,65989) && !Can(alt,start) && !Can(alt,65990,start) && Can(alt,65989,start),
         "65992 cannot borrow 65990");
    Check(!Can(goal,65990,start) && Can(goal,branch) && Can(goal,other), "66639 requires completed branch");
    Check(rules.AcceptBlock(new ClientQuestLog { Completed = [branch] }, goal, "THM", 15, 7) == "class" &&
          rules.AcceptBlock(new ClientQuestLog { Completed = [branch] }, goal, "ACN", 14, 26) == "level",
          "other class or low level");

    // Test both interpretations of the conflicting first objective. Only the original field data
    // and the extracted script's own counter thresholds are used. No interpretation is activated.
    ClientQuestLog StopAtGroup(QuestRules r, QuestDef q, int quantity)
    {
        var log = new ClientQuestLog { Completed = [65990] };
        Check(r.AcceptBlock(log,q,"ACN",5,26) == null, "low-level acceptance predicate");
        var p = r.Accept(log,q,26).Progress;
        Check(p.Seq == 1, "enter sequence 1");
        Check(!r.EventEnemyKilled(log,q,a,39).Ok && !r.Talk(log,q,1000909).Ok, "no shortcuts");
        for (int i = 0; i < quantity; i++) r.Kill(log,393);
        r.Kill(log,393);
        Check(p.Seq == 1, "cannot replace a second species with the first");
        for (int i = 1; i < quantity; i++) r.Kill(log,405);
        Check(p.Seq == 1, "second species incomplete");
        r.Kill(log,405);
        Check(p.Seq == 2, "both first counters satisfied");
        Check(!r.Talk(log,q,1005199).Ok && p.Seq == 2, "second step rejects wrong actor");
        Check(r.Talk(log,q,1000909).Ok && p.Seq == 3, "talk starts third step");
        return log;
    }
    var old = Trial("repeat");
    var oldQuest = old.Find(start)!;
    var oldRules = new QuestRules(old);
    var previous = StopAtGroup(oldRules,oldQuest,1);
    Check(oldRules.EventEnemyGroup(previous,oldQuest).Count == 1, "old repeated rows collapse");
    Check(oldRules.EventEnemyKilled(previous,oldQuest,a,39).Ok && previous.Active[start].Seq == 4,
        "reproduce early completion with the old repeated placement and a temporary name binding");
    var script = Trial("counter-max");
    _ = StopAtGroup(new QuestRules(script),script.Find(start)!,3);

    int variants = 0;
    foreach ((var table, int name, int wrong) in new[] { (selected,39,962), (Trial("area-name"),962,39) })
    {
        var q = table.Find(start)!;
        var r = new QuestRules(table);
        foreach ((int firstRow,int lastRow) in new[] { (a,b), (b,a) })
        {
            var log = StopAtGroup(r,q,1);
            var rows = r.EventEnemyGroup(log,q);
            Check(rows.Select(k => k.EventLevelRow).Order().SequenceEqual([a,b]) &&
                rows.All(k => k.BNpcNameId == name && k.Placement is { TerritoryId:134, BNpcBaseId:39 }),
                "two physical placements");
            Check(r.Kill(log,name).Count == 0 && log.Active[start].Seq == 3, "ambient kills cannot count");
            Check(r.EventEnemyKilled(log,q,firstRow,wrong).Reason == "wrong-bnpcname" &&
                r.EventEnemyKilled(log,q,firstRow+100,name).Reason == "not-an-event-enemy", "wrong binding");
            Check(r.EventEnemyKilled(log,q,firstRow,name).Ok && log.Active[start].Seq == 3, "one death is insufficient");
            var roundTrip = JsonSerializer.Deserialize<ClientQuestLog>(JsonSerializer.SerializeToUtf8Bytes(log))!;
            Check(r.EventEnemyGroup(roundTrip,q).Single().EventLevelRow == lastRow, "pending identity after memory round-trip");
            Check(r.EventEnemyKilled(roundTrip,q,firstRow,name).Reason == "already-credited" &&
                roundTrip.Active[start].Seq == 3, "duplicate rejected");
            Check(r.EventEnemyKilled(roundTrip,q,lastRow,name).Ok && roundTrip.Active[start].Seq == 4,
                "both credited exactly once");
            Check(!r.EventEnemyKilled(roundTrip,q,lastRow,name).Ok && roundTrip.Active[start].Seq == 4 &&
                  !roundTrip.Completed.Contains(start), "no direct report or grant");
            ++variants;
        }
    }

    var battle = new ClientQuestLog { Completed = [65990,start] };
    var progress = rules.Accept(battle,next,26).Progress;
    foreach (var mob in new[] { 400,399,400,399,400,399 }) rules.Kill(battle,mob);
    Check(progress.Seq == 2 && rules.Talk(battle,next,1000909).Ok && progress.Seq == 3, "65993 ordinary objectives");
    Check(!rules.Talk(battle,next,1005200).Ok && progress.Seq == 3, "65993 cannot skip briefing");
    Check(rules.Talk(battle,next,1005199).Ok && progress.Seq == 4, "65993 step 3 candidate");
    Check(!rules.BattleResult(battle,next,50,true).Ok && !rules.BattleResult(battle,next,50,false).Ok &&
          progress.Seq == 4, "unbound QB50 result cannot grant progression");
    // Diagnostic only. If generic talk accepts this step, it demonstrates why the definition must stay closed.
    var unsafeTalk = rules.Talk(battle,next,1005200).Ok && progress.Seq > 4;
    Check(!battle.Completed.Contains(branch) && rules.AcceptBlock(battle,goal,"ACN",15,26) == "prerequisite",
          "no branch grant from isolated talk");
    var post = new ClientQuestLog { Completed = [branch] };
    var postStep = rules.Accept(post,goal,26).Progress;
    Check(postStep.Seq == 1 && rules.Talk(post,goal,1005199).Ok && postStep.Seq == 255 &&
        !post.Completed.Contains(unlock), "66639 talk is not a quest completion");
    Check(!RunService.PermanentlyEligible(owner, 15, post.Completed, action),
          "stage 255 does not grant the action");
    Console.WriteLine("ACN_RESULT " + JsonSerializer.Serialize(new
    {
        checks = total, matrixCases = variants, oldCount = 1, correctedCount = 2, productionEnabled = false,
        genericTalkWouldAdvanceWithoutBattle = unsafeTalk, qb50HasActiveBinding = false, skillAction = 25803
    }));
}
