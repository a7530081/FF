using System.Text.Json.Nodes;
using Reimagined.Runs;
using static Reimagined.Runs.BattleStageReceipt;

try { return Run(); }
catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }

static int Run()
{
    int checks = 0, sequence = 0;
    void Check(bool ok, string issue)
    {
        if (!ok) throw new InvalidDataException(issue);
        checks++;
    }

    const int quest = 70057;
    const string owner = "fixture", character = "synthetic";
    const string root = "data/original-client";
    const string catalogPath = root + "/quests/playable.json";
    var scratch = Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory, "synthetic", Guid.NewGuid().ToString("N")));
    var trialPath = Path.Combine(scratch.FullName, "trial.json");
    var statePath = Path.Combine(scratch.FullName, "generated.json");
    var trialRow = JsonNode.Parse(File.ReadAllBytes("work/codex/takeover3/arr-city-rules/70057-isolated.json"))!;
    var condition = JsonNode.Parse(File.ReadAllBytes(root + "/duties/e27-2x-b/865.json"))!;
    var duty = condition["duty"]!;
    Check((int)condition["cfc"]! == 865 && !(bool)condition["registered"]! &&
        (int)duty["territoryType"]! == 1049 && (int)duty["instanceContentRow"]! == 5060 &&
        (int)duty["party"]!["totalPlayers"]! == 1 && (int)duty["levelRequired"]! == 49, "candidate mapping");
    var entry = trialRow["steps"]!.AsArray().Single(s => (int)s!["seq"]! == 3)!["targetEobj"]![0]!;
    Check((int)entry["territoryId"]! == 140 && (int)entry["eobjId"]! == 2002252 &&
        (int)entry["levelRow"]! == 4301817, "entry binding");
    var local = JsonNode.Parse(File.ReadAllBytes("data/story/scenes/70057.json"))!;
    var defs = local["defines"]!;
    Check((int)defs["QUESTBATTLE0"]!["value"]! == 5060 && (int)defs["EOBJECT0"]!["value"]! == 2002252 &&
        (int)defs["TERRITORYTYPE0"]!["value"]! == 1049 && (int)defs["TERRITORYTYPE1"]!["value"]! == 140,
        "local entry, result and return definitions");
    bool Branch(string hook, int index, bool allow, params string[] terms)
    {
        var step = local["hooks"]![hook]!["steps"]!.AsArray().Single(x => (int)x!["i"]! == index)!;
        var condition = (string)step["condition"]!;
        return (bool)step["args"]![0]! == allow && terms.All(t => condition.Contains(t, StringComparison.Ordinal));
    }
    Check(Branch("IsAcceptEvent", 5, false, "== SEQ_3", "p3 == EOBJECT0", "1 <= p1:GetQuestUI8AL") &&
        Branch("IsAcceptEvent", 6, true, "== SEQ_3", "p3 == EOBJECT0"), "blocked marker precedes entry");
    Check(Branch("IsAcceptDirectorResult", 0, true, "== SEQ_3", "DIRECTOR_RESULT_ID_INSTANCE_CONTENT", "== QUESTBATTLE0") &&
        Branch("IsAcceptEvent", 9, true, "== SEQ_4", "== OBJ_KIND_PC", "== TERRITORYTYPE1"), "result before return");
    Check(local["scenes"]!.AsArray().Single(s => (int)s!["scene"]! == 7)!["steps"]!.AsArray().Any(s =>
        (string?)s!["method"] == "YesNoQuestBattle" && (string?)s["args"]![0]!["define"] == "QUESTBATTLE0"), "scene 7 prompt");
    var map = JsonNode.Parse(File.ReadAllBytes(root + "/npcs/140.json"))!;
    var marker = map["eobjs"]!.AsArray().Single(e => (int)e!["eobjBaseId"]! == 2002252 && (int)e["instanceId"]! == 4301817)!;
    Check(marker["questUses"]!.AsArray().Any(e => (int)e!["questId"]! == quest && (int)e["seq"]! == 3), "level placement");
    Check(Enumerable.Range(0,3).All(i => Math.Abs((double)entry["position"]![i]! -
        (double)marker["position"]![i]!) <= 0.001), "trial position rounded from layout");
    Check(!CanEngage5060(null) && !CanEngage5060(new() { Seq=2 }) &&
        !CanEngage5060(new() { Seq=4 }) && CanEngage5060(new() { Seq=3 }), "entry stage");
    for (int value = -1; value <= 16; value++)
        Check(CanEngage5060(new() { Seq=3, Counters={ ["UI8AL"]=value } }) == (value == 0),
            "marker counter " + value);
    var plain = QuestCatalog.Load(catalogPath);
    Check(plain.Find(quest) == null, "no ordinary registration");
    File.WriteAllText(trialPath, new JsonObject { ["quests"] = new JsonArray(trialRow) }.ToJsonString());
    var trial = QuestCatalog.LoadTrial(trialPath, catalogPath).Find(quest)!;
    Check(trial is { IsTrial: true, Rewards: { Gil: 3463, Items.Count: 0 } } &&
        trial.Rewards.OptionalItems.Select(i => (i.ItemId, i.Count)).SequenceEqual([(3183,1),(3191,1),(27677,1),(5826,2)]),
        "fixture reward projection");
    var catalog = plain.WithIsolatedTrial(trial);
    var itemPath = root + "/items/items.json";
    var items = ItemCatalog.Load(itemPath);
    var starter = StarterData.Load(Environment.CurrentDirectory);
    var jobs = JobData.LoadManifest("data/jobs");
    RunService Fresh()
    {
        var service = new RunService(jobs, statePath, saveMode: SaveMode.Deferred);
        service.AttachItems(items, starter);
        service.AttachQuests(catalog);
        return service;
    }

    Operation Op() => new($"stage-check-{++sequence}", owner, character);
    var actors = new Actors(new(1,1), new(2,1), new(3,1), new(4,1), new(5,1), new(6,1));
    Snapshot Origin() => new(new Ticket(140, 2002252, 4301817, actors), owner, character, 1049, 5060, true);
    var world = Origin();
    var service = Fresh();
    BattleStageReceipt? Begin() => Begin5060(service, () => world, enabled: true);
    BattleStageReceipt New()
    {
        world = Origin();
        return Begin() ?? throw new InvalidDataException("failed to acquire synthetic ticket");
    }
    // Actor identifiers, numbers, HP and order here are fixture inputs only.
    // The trial consumes existing normalized units. No position, timing or HP trigger is inferred.
    Fact[] Stream()
    {
        var id = world.Ticket.Id;
        return [
            new(id,1,actors.Boss,Kind.Health,100,42),
            new(id,2,actors.Boss,Kind.Health,42,0),
            new(id,3,actors.C,Kind.Health,8,0),
            new(id,4,actors.A,Kind.Health,2,0),
            new(id,5,actors.D,Kind.Health,9,0),
            new(id,6,actors.B,Kind.Health,3,0),
            new(id,7,actors.Boss,Kind.Health,100,12),
            new(id,8,actors.Director,Kind.TransitionStarted),
            new(id,9,actors.Director,Kind.TransitionConfirmed),
            new(id,10,actors.Boss,Kind.Health,12,0),
            new(id,11,actors.Director,Kind.EndConfirmed)
        ];
    }
    int Current() => service.GetQuestSnapshot(Op()).Active.Single(x => x.Quest == quest).Seq;
    (long Gil, int Count) Balance()
    {
        var bag = service.GetInventorySnapshot(Op());
        return (bag.Gil, bag.Slots.Where(s => s.ItemId == 5826).Sum(s => s.Quantity));
    }
    void Enter()
    {
        Check(service.QuestAccept(Op(), quest, 1006690).Accepted, "accept trial");
        Check(service.QuestTalk(Op(), quest, 1006578).Accepted && Current() == 2, "first talk");
        Check(Begin() == null, "seq2 entry candidate refused");
        Check(service.QuestTalk(Op(), quest, 1006633).Accepted && Current() == 3, "second talk");
    }
    void VerifyDenied(string reason, Func<Fact[],IEnumerable<Fact>> corrupt)
    {
        var receipt = New();
        var stream = Stream();
        foreach (var fact in corrupt(stream)) receipt.Observe(fact);
        Check(receipt.Replay() == null && Current() == 3, reason);
    }
    void Deliver(BattleStageReceipt receipt)
    {
        var stream = Stream();
        foreach (var fact in stream)
            Check(receipt.Observe(fact) == (fact == stream[^1] ? Status.Ready : Status.Accepted), "valid fact " + fact.Serial);
    }
    (long Gil, int Count) expected;
    Operation report;
    using (service)
    {
        Check(Begin5060(service, () => throw new Exception("sampled while off")) == null, "off by default");
        Check(Begin5060(service, null, true) == null && Begin5060(service, () => null, true) == null, "missing authority");
        service.CreateCharacter(Op(), "PGL");
        service.GrantCareerExperience(Op(), "PGL", Enumerable.Range(1,48).Sum(RunService.CareerExperienceToNext));
        Check(!service.QuestAccept(Op(), quest, 1006690).Accepted, "previous quest required");
        service.QuestGrant(Op(), [66058]); // Only the fixture prerequisite, never 70057.
        Enter();
        Check(!service.QuestBattleResult(Op(), quest, 865, true).Accepted &&
            !service.QuestBattleResult(Op(), quest, 5060, true).Accepted, "no raw victory");
        Check(!service.QuestInteract(Op(), quest, 2002252, 4301817).Accepted &&
            !service.QuestRoomArrival(Op(), quest, 140).Accepted, "marker and early return rejected");
        var before = Balance();
        var valid = Origin();
        foreach (var invalid in new Snapshot[] {
            valid with { Arena=140 }, valid with { Content=865 }, valid with { Alive=null },
            valid with { Alive=false }, valid with { Character="missing" }, valid with { Owner="unrelated" },
            valid with { Ticket=new(212,2002252,4301817,actors) },
            valid with { Ticket=new(140,1006713,4301817,actors) },
            valid with { Ticket=new(140,2002252,0,actors) },
            valid with { Ticket=new(140,2002252,4301817,actors with { A=actors.B }) },
            valid with { Ticket=new(140,2002252,4301817,actors with { A=new(actors.B.Entity,7) }) },
            valid with { Ticket=new(140,2002252,4301817,actors with { Boss=default }) }
        })
        {
            world=invalid;
            Check(Begin() == null, "invalid origin, owner, actor or missing survival");
        }
        world = Origin();
        service.AttachQuests(plain);
        Check(Begin() == null, "no trial in ordinary catalog");
        var shifted = trial with { Steps=trial.Steps.Select(s => s.Seq == 3 ?
            s with { TargetEobjPlacements=new HashSet<(int,int)> { (2002252,4301817),(2002252,12) } } : s).ToArray() };
        service.AttachQuests(plain.WithIsolatedTrial(shifted));
        Check(Begin() == null, "ambiguous entry");
        service.AttachQuests(catalog);

        for (var omitted=0; omitted<Stream().Length; omitted++)
            VerifyDenied("omitted " + omitted, t => t.Where((_,i) => i!=omitted).Select((f,i) => f with { Serial=i+1L }));
        VerifyDenied("serial gap", t => t.Select((f,i) => i==1 ? f with { Serial=99 } : f));
        VerifyDenied("reused generation", t => t.Select((f,i) => i==2 ? f with { Sender=new(actors.C.Entity,2) } : f));
        VerifyDenied("repeated add", t => t.Select((f,i) => i==3 ? f with { Sender=actors.C } : f));
        VerifyDenied("nonfatal add", t => t.Select((f,i) => i==2 ? f with { After=1 } : f));
        VerifyDenied("bad health history", t => t.Select((f,i) => i==1 ? f with { Before=100 } : f));
        VerifyDenied("negative health", t => t.Select((f,i) => i==1 ? f with { After=-1 } : f));
        VerifyDenied("skip bound phase", t => t.Select((f,i) => i==6 ? f with { After=0 } : f));
        VerifyDenied("boss confirms end", t => t.Select((f,i) => i==10 ? f with { Sender=actors.Boss } : f));
        VerifyDenied("unknown event", t => t.Select((f,i) => i==8 ? f with { Kind=(Kind)99 } : f));
        VerifyDenied("conflicting duplicate", t => [t[0],t[0] with { After=32 },..t[1..]]);
        VerifyDenied("extra after end", t => [..t, t[^1] with { Serial=12 }]);
        foreach (var kind in new[] { Kind.Death, Kind.Abandon, Kind.Timeout })
            for (var position=0; position<=Stream().Length; position++)
                VerifyDenied(kind + " before " + position, t => t.Take(position)
                    .Append(new(world.Ticket.Id, 0, actors.Director, kind)).Concat(t.Skip(position))
                    .Select((f,i) => f with { Serial=i+1L }));

        foreach (var change in new Func<Snapshot,Snapshot>[] {
            s => s with { Alive=false }, s => s with { Alive=null }, s => s with { Arena=140 },
            s => s with { Content=865 }, s => s with { Character="other" }, s => s with { Owner="other" },
            s => s with { Ticket=Origin().Ticket }
        })
        {
            var expired=New();
            Deliver(expired);
            var previous=world;
            world=change(world);
            Check(expired.Replay() == null, "authority changed before settlement");
            world=previous;
            Check(expired.Replay() == null && Begin() == null, "expired tickets cannot resume");
        }
        var missing=New();
        Check(missing.Observe(null)==Status.Failed && missing.Observe(Stream()[0])==Status.Rejected,
            "missing current-ticket evidence fails closed");
        var lost=New();
        var opening=Stream()[0];
        world=world with { Alive=false };
        Check(lost.Observe(opening) == Status.Failed, "death before input");
        world=world with { Alive=true };
        Check(lost.Observe(opening) == Status.Rejected && Begin()==null, "failed ticket terminal");
        var stale=New();
        Deliver(stale);
        Check(service.QuestAbandon(Op(), quest).Accepted, "abandon trial");
        Enter();
        Check(stale.Replay() == null && Current()==3, "reaccepted same step cannot use old ticket");
        Check(Balance()==before, "no award on rejected attempts");

        var receipt=New();
        Check(Begin()==null, "single collector");
        foreach (var fact in Stream())
        {
            Check(receipt.Observe(fact with { TicketId=Guid.NewGuid() })==Status.Rejected, "foreign run dropped");
            Check(receipt.Observe(fact)==(fact.Kind==Kind.EndConfirmed ? Status.Ready : Status.Accepted), "valid stage");
            Check(receipt.Observe(fact)==Status.Duplicate, "identical resend");
            if (fact.Kind!=Kind.EndConfirmed) Check(receipt.Replay()==null, "no early result");
        }
        var concurrent = Enumerable.Range(0,4).Select(_=>Task.Run(receipt.Replay)).ToArray();
        Task.WaitAll(concurrent);
        Check(concurrent.Count(t=>t.Result is { Accepted:true, Entry.Seq:4, Reward:null, CompleteFlag:false })==1 &&
            concurrent.Count(t=>t.Result==null)==3 && receipt.Replay()==null, "one settlement");
        Check(Current()==4 && Balance()==before && Begin()==null, "stage only, no award");
        Check(!service.QuestComplete(Op(),quest,1006578,3).Accepted &&
            !service.QuestRoomArrival(Op(),quest,1049).Accepted, "must leave arena");
        Check(service.QuestRoomArrival(Op(),quest,140).Accepted &&
            !service.QuestRoomArrival(Op(),quest,140).Accepted && Current()==255, "exactly one return");
        Check(!service.QuestComplete(Op(),quest,1006633,3).Accepted &&
            !service.QuestComplete(Op(),quest,1006578,-1).Accepted && Balance()==before, "report and choice");
        report=Op();
        Check(service.QuestComplete(report,quest,1006578,3).Accepted, "report");
        expected=(before.Gil+3463, before.Count+2);
        Check(Balance()==expected && !service.QuestComplete(Op(),quest,1006578,3).Accepted, "one grant");
    }
    {
        using var reloaded=Fresh();
        Check(reloaded.GetQuestSnapshot(Op()).Completed.Contains(quest) &&
            reloaded.QuestComplete(report,quest,1006578,3).Accepted &&
            !reloaded.QuestComplete(Op(),quest,1006578,3).Accepted, "saved receipt exact retry");
        var restored=reloaded.GetInventorySnapshot(Op());
        Check((restored.Gil, restored.Slots.Where(s=>s.ItemId==5826).Sum(s=>s.Quantity))==expected, "no repeat after reload");
    }
    Console.WriteLine($"PASS 70057 stage receipts, {checks} checks, synthetic only, live registration OFF");
    return 0;
}
