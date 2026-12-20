using System.Text.Json.Nodes;
using Reimagined.Runs;
using static Reimagined.Runs.BattleStageReceipt;
using static Reimagined.Runs.CastrumPhaseRules;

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
    Check(!System.Text.Json.JsonSerializer.Serialize(new QuestProgress { Seq=3 })
        .Contains("Trial5060Attempt",StringComparison.OrdinalIgnoreCase),"no marker on ordinary progress");
    var plain = QuestCatalog.Load(catalogPath);
    Check(plain.Find(quest) == null, "no ordinary registration");
    File.WriteAllText(trialPath, new JsonObject { ["quests"] = new JsonArray(trialRow) }.ToJsonString());
    var trial = QuestCatalog.LoadTrial(trialPath, catalogPath).Find(quest)!;
    Check(trial is { IsTrial: true, Rewards: { Gil: 3463, Items.Count: 0 } } &&
        trial.Rewards.OptionalItems.Select(i => (i.ItemId, i.Count)).SequenceEqual([(3183,1),(3191,1),(27677,1),(5826,2)]),
        "fixture reward projection");
    var gate = new QuestRules(plain);
    var eligibility = new ClientQuestLog { Completed={66058}, Active={ [66236]=new() } };
    Check(gate.AcceptBlock(eligibility,trial,"GLA",49,1)=="personal-chocobo-required",
        "an accepted chocobo quest does not confer the unlock");
    eligibility.Active.Clear();
    eligibility.Completed.Add(66237);
    eligibility.Active.Add(66572,new());
    Check(gate.AcceptBlock(eligibility,trial,"GLA",49,1)=="legacy-archon-active","active legacy quest");
    eligibility.Active.Clear();
    eligibility.Completed.Add(66572);
    Check(gate.AcceptBlock(eligibility,trial,"GLA",49,1)==null,"completed legacy quest is allowed");
    Check(gate.AcceptBlock(eligibility,trial,"GLA",48,1)=="level","entry level");
    Check(gate.AcceptBlock(eligibility,trial,"BLU",49,36)=="class","limited job");
    eligibility.Completed.Remove(66058);
    Check(gate.AcceptBlock(eligibility,trial,"GLA",49,1)=="prerequisite","prior main quest required");
    var catalog = QuestCatalog.LoadOfflineContinuation(Environment.CurrentDirectory);
    int[] routes = [70057,66726,66897,69421,66992,65611,65620,65624,65899];
    foreach (int id in routes)
        Check(plain.Find(id) == null && catalog.Find(id) is { IsTrial:true }, "isolated source " + id);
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
    Action? duringInspect = null;
    Snapshot Inspect()
    {
        Interlocked.Exchange(ref duringInspect, null)?.Invoke();
        return world;
    }
    BattleStageReceipt? Begin() => Begin5060(service, Inspect, enabled: true);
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
    // The same synthetic trace as Stream, serialized by the legacy batch API.
    Operation TicketOp() => new($"stage-5060-{world.Ticket.Id:N}", owner, character);
    Observation[] Batch(Operation op) =>
    [
        new(op.Id,5060,1,Signal.OpeningHit,58), new(op.Id,5060,2,Signal.OpeningHit,42),
        new(op.Id,5060,3,Signal.AddDown,Add:Slot.CenturionC),
        new(op.Id,5060,4,Signal.AddDown,Add:Slot.CenturionA),
        new(op.Id,5060,5,Signal.AddDown,Add:Slot.Tribune),
        new(op.Id,5060,6,Signal.AddDown,Add:Slot.CenturionB),
        new(op.Id,5060,7,Signal.EmpoweredHit,88), new(op.Id,5060,8,Signal.TransitionStarted),
        new(op.Id,5060,9,Signal.TransitionConfirmed), new(op.Id,5060,10,Signal.BoundHit,12),
        new(op.Id,5060,11,Signal.EndConfirmed)
    ];
    void RejectBatch(RunService s, string context)
    {
        var revision=s.Revision;
        foreach (var op in new[] { Op(), TicketOp() })
            Check(s.ReplayCastrum5060(op,Batch(op)) is { Accepted:false, Reason:"stage-receipt-required" }
                && s.Revision==revision, "no batch write " + context);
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
        foreach (int id in routes.Skip(1))
        {
            var def = catalog.Find(id)!;
            Check(!service.QuestAccept(Op(), id, def.IssuerNpc).Accepted, "no prerequisite " + id);
            Check(!service.QuestComplete(Op(), id, def.ReceiverNpc, -1).Accepted, "no early report " + id);
        }
        service.QuestGrant(Op(), [66058]);
        Check(service.QuestAccept(Op(),quest,1006690) is {Accepted:false, Reason:"personal-chocobo-required"},
            "main story alone is insufficient");
        foreach (int companyQuest in new[]{66236,66237,66238})
        {
            var log = new ClientQuestLog {Completed=[companyQuest]};
            var rules = new QuestRules(catalog);
            string? Gate()=>rules.AcceptBlock(log,catalog.Find(quest)!,"PGL",49,2);
            Check(Gate()!=null,"mount alone "+companyQuest);
            log.Completed.Add(66058);
            Check(Gate()==null,"combined prerequisite "+companyQuest);
        }
        service.QuestGrant(Op(), [66236]); // Synthetic prerequisites only, never the route under test.
        Enter();
        Check(!service.QuestBattleResult(Op(), quest, 865, true).Accepted &&
            !service.QuestBattleResult(Op(), quest, 5060, true).Accepted, "no raw victory");
        Check(!service.QuestInteract(Op(), quest, 2002252, 4301817).Accepted &&
            !service.QuestRoomArrival(Op(), quest, 140, 4, 11).Accepted, "marker and early return rejected");
        var legacy=Op();
        Check(service.ReplayCastrum5060(legacy,Batch(legacy)) is { Accepted:true, Entry.Seq:4, Reward:null }
            && service.QuestAbandon(Op(),quest).Accepted, "unclaimed offline batch still works");
        Enter();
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
        var interrupted=New();
        var firstFact=Stream()[0];
        duringInspect=()=>Check(interrupted.Observe(null)==Status.Failed, "nested missing fact");
        Check(interrupted.Observe(firstFact)==Status.Failed && interrupted.Observe(firstFact)==Status.Rejected,
            "outer observation must not continue after closing during inspection");
        foreach (var kind in new[] { Kind.Death, Kind.Timeout, Kind.Abandon })
        {
            var ready=New();
            Deliver(ready);
            var revision=service.Revision;
            duringInspect=()=>Check(ready.Observe(new(world.Ticket.Id,12,actors.Director,kind))==Status.Failed,
                "nested interruption " + kind);
            Check(ready.Replay()==null && ready.Replay()==null && service.Revision==revision && Current()==3,
                "interrupted settlement " + kind);
            RejectBatch(service,"after " + kind);
        }
        var unavailable=New();
        Deliver(unavailable);
        var beforeFault=service.Revision;
        duringInspect=()=>throw new TimeoutException("synthetic inspection failure");
        try
        {
            unavailable.Replay();
            throw new InvalidDataException("inspection error was swallowed");
        }
        catch (TimeoutException) { }
        Check(unavailable.Replay()==null && service.Revision==beforeFault && Current()==3,
            "an inspection error cannot leave a resumable result");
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
        var reopenedRevision=service.Revision;
        Check(stale.Replay() == null && service.Revision==reopenedRevision && Current()==3,
            "reaccepted same step cannot use old ticket or write a denial");
        var staleOp=TicketOp();
        Check(service.ReplayCastrum5060(staleOp,Batch(staleOp)) is { Accepted:false, Reason:"stage-receipt-required" }
            && Current()==3, "a discarded ticket key cannot become a new batch");
        Check(Balance()==before, "no award on rejected attempts");

        // Pin the old world so that this rejection can only come from the store,
        // not from changing the simulator snapshot before Replay.
        var oldWorld=world=Origin();
        var superseded=Begin5060(service,()=>oldWorld,enabled:true)!;
        Deliver(superseded);
        var replacement=New();
        var newerRevision=service.Revision;
        Check(replacement.Observe(null)==Status.Failed && superseded.Replay()==null &&
            service.Revision==newerRevision && Current()==3, "a failed retry cannot revive a previous ticket");
        Check(AtomicChecks.Stale(service, Op(), oldWorld.Ticket.Id, world.Ticket.Id) && Current()==3,
            "atomic stale receipt");

        world=Origin();
        var beforeRace=service.Revision;
        var collectors=Enumerable.Range(0,4).Select(_=>Task.Run(Begin)).ToArray();
        Task.WaitAll(collectors);
        var receipt=collectors.Select(t=>t.Result).Single(r=>r!=null)!;
        Check(Begin()==null && service.Revision==beforeRace+1, "single collector and one registration");
        foreach (var fact in Stream())
        {
            Check(receipt.Observe(fact with { TicketId=Guid.NewGuid() })==Status.Rejected, "foreign run dropped");
            Check(receipt.Observe(fact)==(fact.Kind==Kind.EndConfirmed ? Status.Ready : Status.Accepted), "valid stage");
            Check(receipt.Observe(fact)==Status.Duplicate, "identical resend");
            if (fact.Kind!=Kind.EndConfirmed) Check(receipt.Replay()==null, "no early result");
        }
        // Get*Snapshot writes operation receipts. Neither those writes nor a
        // different character's active attempt should displace this generation.
        Operation Other() => Op() with { CharacterId="other" };
        service.CreateCharacter(Other(),"PGL");
        service.GrantCareerExperience(Other(),"PGL",Enumerable.Range(1,48).Sum(RunService.CareerExperienceToNext));
        service.QuestGrant(Other(),[66058,66236]);
        Check(service.QuestAccept(Other(),quest,1006690).Accepted &&
            service.QuestTalk(Other(),quest,1006578).Accepted &&
            service.QuestTalk(Other(),quest,1006633).Accepted,"same quest on second character");
        var otherWorld=Origin() with { Character="other" };
        Check(Begin5060(service,()=>otherWorld,enabled:true)!=null,"independent second ticket");
        var beforeReads=service.Revision;
        Check(Balance()==before && Current()==3 && service.Revision>beforeReads,
            "inventory and quest snapshots changed the store version");
        RejectBatch(service,"while ready");
        var beforeSettlement=service.Revision;
        int nestedCalls=0;
        QuestOutcome? nestedResult=null;
        var lastFact=Stream()[^1];
        duringInspect=()=>
        {
            nestedCalls++;
            Check(receipt.Observe(lastFact)==Status.Duplicate &&
                receipt.Observe(lastFact with { TicketId=Guid.NewGuid() })==Status.Rejected,
                "nested duplicate and foreign records remain harmless");
            nestedResult=receipt.Replay();
        };
        var concurrent = Enumerable.Range(0,4).Select(_=>Task.Run(receipt.Replay)).ToArray();
        Task.WaitAll(concurrent);
        Check(concurrent.Count(t=>t.Result is { Accepted:true, Entry.Seq:4, Reward:null, CompleteFlag:false })==1 &&
            concurrent.Count(t=>t.Result==null)==3 && receipt.Replay()==null &&
            service.Revision==beforeSettlement+1,"one settlement, one write");
        Check(nestedCalls==1 && nestedResult==null, "recursive replay did not consume the result");
        Check(service.GetQuestSnapshot(Other()).Active.Single(x=>x.Quest==quest).Seq==3,
            "other character did not advance");
        Check(Current()==4 && Balance()==before && Begin()==null, "stage only, no award");
        Check(!service.QuestComplete(Op(),quest,1006578,3).Accepted &&
            !service.QuestRoomArrival(Op(),quest,1049,4,11).Accepted &&
            !service.QuestRoomArrival(Op(),quest,140).Accepted &&
            !service.QuestRoomArrival(Op(),quest,140,3,11).Accepted &&
            !service.QuestRoomArrival(Op(),quest,140,4,7).Accepted && Current()==4,
            "must leave arena and present the correct return scene");
        Check(service.QuestRoomArrival(Op(),quest,140,4,11).Accepted &&
            !service.QuestRoomArrival(Op(),quest,140,4,11).Accepted && Current()==255, "exactly one return");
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
    // Two independent write-through services reload only this newly generated
    // fixture. This catches in-memory-only tokens and stale cross-instance writes.
    {
        var shared=Path.Combine(scratch.FullName,"concurrent-generated.json");
        RunService Writer()
        {
            var s=new RunService(jobs,shared,saveMode:SaveMode.WriteThrough);
            s.AttachItems(items,starter);
            s.AttachQuests(catalog);
            return s;
        }
        using var one=Writer();
        using var two=Writer();
        one.CreateCharacter(Op(),"PGL");
        one.GrantCareerExperience(Op(),"PGL",Enumerable.Range(1,48).Sum(RunService.CareerExperienceToNext));
        one.QuestGrant(Op(),[66058,66236]);
        Check(one.QuestAccept(Op(),quest,1006690).Accepted && one.QuestTalk(Op(),quest,1006578).Accepted &&
            one.QuestTalk(Op(),quest,1006633).Accepted,"write-through entry");
        var timedOut=world=Origin();
        var expired=Begin5060(one,()=>timedOut,enabled:true)!;
        Check(expired.Observe(new(timedOut.Ticket.Id,1,actors.Director,Kind.Timeout))==Status.Failed,
            "write-through timeout");
        using (var resumed=Writer()) RejectBatch(resumed,"after reload of a timed-out ticket");
        var first=world=Origin();
        var loser=Begin5060(one,()=>first,enabled:true)!;
        Deliver(loser);
        var second=world=Origin();
        var winner=Begin5060(two,()=>second,enabled:true)!;
        Deliver(winner);
        _=one.GetInventorySnapshot(Op());
        Check(one.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==quest).Seq==3 &&
            loser.Replay()==null && winner.Replay() is {Accepted:true,Entry.Seq:4,Reward:null} &&
            one.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==quest).Seq==4,
            "newest ticket survives cross-instance reads and supersedes older ticket");
        using var reopened=Writer();
        var key=TicketOp();
        Check(reopened.ReplayCastrum5060(key,Batch(key)) is { Accepted:true,Entry.Seq:4,Reward:null },
            "committed exact batch retry survives restart");
        var changed=Batch(key);
        changed[^1]=changed[^1] with { Alive=false };
        try
        {
            reopened.ReplayCastrum5060(key,changed);
            throw new InvalidDataException("changed batch was not rejected");
        }
        catch (RuleException ex) when (ex.Code=="operation-conflict") { checks++; }
    }
    // Separate fixture boundaries, never grant any route under test.
    foreach (string key in new[]{"OF_THUNDER_REPLAY","OF_QUEST_RANGE","OF_SNOW","OF_SCENES_NEW",
        "OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_DUTY","OF_DUTY_COMBAT","OF_ICE","OF_MARSHAL","OF_PILLARS"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65611,65620,65624,65899");
    using (var s = new RunService(jobs, Path.Combine(scratch.FullName,"boundaries.json"), saveMode: SaveMode.Deferred))
    {
        s.AttachItems(items, starter);
        s.AttachQuests(QuestCatalog.LoadOfflineContinuation(Environment.CurrentDirectory));
        var contracts = new DutyQuestResults(root + "/duties/result-contracts");
        s.AttachSnowResults(contracts);
        s.AttachIceResults(contracts);
        s.AttachThunderResults(contracts);
        s.AttachQuestRange(QuestRangeTable.Load(Environment.CurrentDirectory));
        s.CreateCharacter(Op(),"PGL");
        s.GrantCareerExperience(Op(),"PGL",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
        s.QuestGrant(Op(), routes.Skip(1).Select(id=>catalog.Find(id)!.Previous.Single()).ToArray());
        void Yes(QuestOutcome result) => Check(result.Accepted, $"{result.QuestId} {result.Op} {result.Reason}");
        foreach (int id in routes.Skip(1))
        {
            var row = catalog.Find(id)!;
            var accepted = s.QuestAccept(Op(),id,row.IssuerNpc);
            Console.WriteLine($"Boundary {id} {accepted.Accepted} {accepted.Reason}");
            if (id == 65899)
            {
                Check(!accepted.Accepted && accepted.Reason=="pillars-clears-required","history required");
                // Synthetic history in this fixture only. No claim of playing these duties.
                s.AttachStore(new StoreCatalog([],[],new Dictionary<int,StoreUnlockDef>()));
                foreach (int clear in new[]{59,59,60})
                    s.StoreAwardDuty(Op(),"trial",50,clear,"synthetic-"+clear);
                Check(!s.QuestAccept(Op(),id,row.IssuerNpc).Accepted,"duplicate cannot replace missing clear");
                s.StoreAwardDuty(Op(),"trial",50,61,"synthetic-61");
                Yes(s.QuestAccept(Op(),id,row.IssuerNpc));
                Yes(s.QuestTalk(Op(),id,1010844));
                Yes(s.QuestComplete(Op(),id,row.ReceiverNpc,-1));
                Check(!s.QuestComplete(Op(),id,row.ReceiverNpc,-1).Accepted,"one history report");
                continue;
            }
            Yes(accepted);
            Check(!s.QuestComplete(Op(),id,row.ReceiverNpc,-1).Accepted,"early completion " + id);
            foreach(int cfc in row.InstanceCfcIds)
                Check(!s.QuestDutyCleared(Op(),cfc).Accepted,"raw clear " + id);
            if (id == 66726)
            {
                Yes(s.QuestTalk(Op(),id,1008275));
                Check(!s.QuestRange(Op(),id,4500856,152,new(0,0,0)).Accepted,"outside pier");
                Yes(s.QuestRange(Op(),id,4500856,152,new(-544.05f,12.72f,63.53f)));
                Yes(s.QuestTalk(Op(),id,1008276));
                var escort=new MoogleEscort();
                var station=new RunService.FieldStation(owner,character,id,1,4,152);
                MoogleEscort.Attempt Start(long number)=>s.BindEscort(Op(),escort,station with {Attempt=number},
                    1008276,4491855,4515258,"guard") ?? throw new InvalidDataException("escort binding");
                var lost=Start(1);
                Check(!s.EscortContact(Op(),escort,lost,false,true,2003347,4550125).Accepted,"not reached");
                Check(!s.EscortContact(Op(),escort,lost,true,false,2003347,4550125).Accepted,"lost");
                var retry=Start(2);
                Check(!s.EscortContact(Op(),escort,lost,true,true,2003347,4550125).Accepted,"stale escort");
                Yes(s.EscortContact(Op(),escort,retry,true,true,2003347,4550125));
                Yes(s.QuestTalk(Op(),id,1008277));
                Yes(s.QuestInteract(Op(),id,2003046,4516242));
            }
            if (id is 66726 or 66897)
            {
                int cfc=id==66726?66:72, area=id==66726?1067:281, contentId=id==66726?20011:20017;
                var data=JsonNode.Parse(File.ReadAllBytes(root+$"/duties/cfc-{cfc}.json"))!["duty"]!;
                var trialDef=new DutyDef((int)data["cfc"]!,"offline",(int)data["territoryType"]!,
                    (int)data["totalPlayers"]!,(int)data["levelRequired"]!,(int)data["levelSync"]!,
                    (int)data["timeLimitMin"]!,(int)data["unlock"]!["msqQuest"]!["id"]!,[],[],null,null,0)
                    { InstanceContentRow=(int)data["instanceContentRow"]! };
                DutySession AttemptTrial()=>new(trialDef,72,DutyParty.Plan(8,"damage")!,(0,0,0,0,0));
                var bad=AttemptTrial();
                bad.Party.RemoveAt(1);
                Check(!s.RegisterOfflineTrial(Op(),bad),"undersized refused");
                var stale=AttemptTrial();
                var current=AttemptTrial();
                Check(s.RegisterOfflineTrial(Op(),stale) && stale.Enter(1)==null &&
                    stale.DirectorCleared(72,area,contentId),"old session");
                Check(s.RegisterOfflineTrial(Op(),current) && current.Enter(2)==null,"new session");
                Check(!s.ClearOfflineTrial(Op(),stale,contracts,area,72).Accepted &&
                    !current.DirectorCleared(72,area,cfc) && current.DirectorCleared(72,area,contentId),"session binding");
                Check(!s.ClearOfflineTrial(Op(),current,contracts,area,73).Accepted,"instance binding");
                Yes(s.ClearOfflineTrial(Op(),current,contracts,area,72));
                Check(!s.ClearOfflineTrial(Op(),current,contracts,area,72).Accepted && current.Leave()==null,"one result");
                if (id==66726)
                {
                    Check(!s.ReturnOffline66(Op(),contracts,72,1067).Accepted,"wrong return");
                    Yes(s.ReturnOffline66(Op(),contracts,72,152));
                }
                Yes(s.QuestComplete(Op(),id,row.ReceiverNpc,-1));
            }
            if (id == 65624)
            {
                Yes(s.QuestTalk(Op(),id,1010045));
                Yes(s.QuestTalk(Op(),id,1010533));
                var def = Marshal101.Load(Environment.CurrentDirectory);
                var hits = def.Waves.SelectMany(w=>w).Select((e,i)=>new RunService.DuelObservation(i+1,410,false,e.Param)).ToArray();
                Check(hits.Length==33 && !s.MarshalCheck(Op(),1010046,5041818,6,101,0).Accepted,"marshal confirmation");
                Yes(s.MarshalCheck(Op(),1010046,5041818,6,101,1));
                Yes(s.ReplayMarshal101(Op(),def,147,1010046,5041818,6,true,hits));
                Check(!s.QuestComplete(Op(),id,row.ReceiverNpc,-1).Accepted,"marshal needs scene");
                Yes(s.MarshalReport(Op(),1010063,11,12,-1,[1,0]));
            }
            if (id == 66992)
            {
                Yes(s.QuestTalk(Op(),id,1008980));
                Check(!s.QuestTalk(Op(),id,1009282).Accepted,"no dialogue victory");
                var battle=QuestBattleDef.Load(root+"/quest-battles/89.json");
                Yes(s.ReplayDuel89(Op(),battle,156,1009282,4759661,4,true,
                    [new(1,379,false,"INIT_POP_1ST_01"),new(2,379,false,"INIT_POP_2ST_01")]));
                Yes(s.QuestComplete(Op(),id,row.ReceiverNpc,0));
            }
            if (id is 69421 or 65611 or 65620)
            {
                bool snow=id==65611, ice=id==65620;
                if (ice) Yes(s.IceTalk(Op(),1009996,2,3));
                foreach (int who in ice ? new[]{1009996,1010054} : snow ? new[]{1010001,1009996,1010054} : new[]{1009098,1033555,1009119})
                    Yes(s.QuestTalk(Op(),id,who));
                if (!snow && !ice) Yes(s.QuestRange(Op(),id,8361398,152,new(197.866f,-27.612f,-221.861f)));
                int arena=ice?377:snow?1062:374, content=ice?20024:snow?27:20022;
                var source=JsonNode.Parse(File.ReadAllBytes(root+"/duties/cfc-77.json"))!["duty"]!;
                var dutyDef=ice ? DutyCatalog.Load(root+"/duties",false,iceTrial:true).Duties[79] :
                    snow ? DutyCatalog.Load(root+"/duties",false,snowTrial:true).Duties[27] :
                    new DutyDef(77,"offline",374,8,(int)source["levelRequired"]!,(int)source["levelSync"]!,
                        (int)source["timeLimitMin"]!,69421,[],[],null,null,0);
                var run=new DutySession(dutyDef,id,DutyParty.Plan(snow?4:8,"damage")!,
                    (snow||ice)?(155,-916.655,229.328,-6.394,0):(152,197.866,-27.612,-221.861,0));
                Check(ice?s.RegisterIce(Op(),run):snow?s.RegisterSnow(Op(),run):s.RegisterThunder(Op(),run),"registration "+id);
                Check(run.Enter(1)==null && !run.DirectorCleared(id+1,arena,content) &&
                    run.DirectorCleared(id,arena,content),"director "+id);
                QuestOutcome Clear()=>ice?s.IceClear(Op(),run,arena,id):snow?s.SnowClear(Op(),run,arena,id):s.ThunderClear(Op(),run,arena,id);
                Yes(Clear());
                Check(!Clear().Accepted && run.Leave()==null,"single clear");
                Yes(ice?s.IceScene(Op(),155):snow?s.SnowScene(Op(),155):s.ThunderReturn(Op(),152));
                Yes(s.QuestComplete(Op(),id,row.ReceiverNpc,-1));
            }
            if (id is 66726 or 66897 or 69421 or 66992 or 65611 or 65620 or 65624)
                Check(s.GetQuestSnapshot(Op()).Completed.Contains(id) &&
                    !s.QuestComplete(Op(),id,row.ReceiverNpc,-1).Accepted,"one report "+id);
        }
    }
    using (var reloaded = new RunService(jobs,Path.Combine(scratch.FullName,"boundaries.json"),saveMode: SaveMode.Deferred))
    {
        reloaded.AttachItems(items,starter);
        reloaded.AttachQuests(QuestCatalog.LoadOfflineContinuation(Environment.CurrentDirectory));
        var completed=reloaded.GetQuestSnapshot(Op()).Completed;
        foreach (int id in routes.Skip(1)) Check(completed.Contains(id),"persisted "+id);
    }
    Console.WriteLine($"PASS 70057 and 8 offline routes, {checks} checks, synthetic only, live registration OFF");
    return 0;
}
