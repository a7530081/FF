using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Judge = Reimagined.Runs.QuestBattle59Adjudicator;

try
{
    if (args is not ["guarded"]) throw new ArgumentException("Expected guarded");
    var root = Environment.CurrentDirectory;
    var data = Path.Combine(root, "data", "original-client");
    var work = Path.Combine(root, "work", "e27", "suite", "route-qb59");
    if (!Directory.Exists(work) || (File.GetAttributes(work) & FileAttributes.ReparsePoint) != 0)
        throw new InvalidOperationException("Missing isolated directory");
    var sandbox = Path.Combine(work, "of-selftest-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(sandbox);
    int checks = 0;
    void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(label);
        checks++;
    }
    const int id = QuestContest.Quest;
    const string flag = "OF_QB59_CONTEST";
    string original = Path.Combine(data, "quests", "playable.json");
    var skills = JobData.LoadManifest(Path.Combine(root, "data", "jobs"));
    var items = ItemCatalog.Load(Path.Combine(data, "items", "items.json"));
    var starter = StarterData.Load(root);
    string build = skills.Builds.First(b => b.JobIds.Contains("ACN")).Id;
    Environment.SetEnvironmentVariable("OF_DUTY", "1");
    Environment.SetEnvironmentVariable(flag, null);
    var closed = QuestCatalog.Load(original);
    var source = closed.Find(id) ?? throw new InvalidDataException("Quest not present");
    Need(source.Previous.SequenceEqual([66346]) && source.IssuerNpc == 1006264 &&
         source.ReceiverNpc == 1006266 && source.Step(1) is { Type:"talk", TargetNpcs:[1006265] } &&
         source.NextSeq(1) == 255, "unexpected quest shape");
    Need(!closed.Battles.Served(id) && !closed.Reachable(id) && !QuestContest.Ready(closed), "inactive offer leaked");
    Environment.SetEnvironmentVariable(flag, "1");
    var quests = QuestCatalog.Load(original);
    Need(!QuestContest.Ready(closed) && QuestContest.Ready(quests) &&
        quests.ServedFor(source, QuestBattlePrompt.Capability), "unexpected contest availability");
    Need(quests.Find(66346)==null && !quests.Reachable(id), "plain catalog has no natural prerequisite");
    // Use the normal trial merger, so the adjacent quests and the contest sidecar
    // have to be available in the same catalog rather than swapping tables mid-route.
    foreach (var key in new[]{"OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"})
        Environment.SetEnvironmentVariable(key,"1");
    var combined=QuestTrial.Resolve(original,root,sandbox,[66345,66346,66348],_=>{});
    var adjacent=QuestCatalog.LoadTrial(combined,original);
    Need(combined!=original && QuestContest.Ready(adjacent) &&
        adjacent.Find(66345) is {Previous:[66052]} && adjacent.Find(66346) is {Previous:[66345]} &&
        adjacent.Find(66348) is {Previous:[id],IssuerNpc:1006266,IssuerTerritory:137},"adjacent trial links");
    foreach (string bypass in new[]{"seq=early","noenemies","names=candidate"})
    {
        Environment.SetEnvironmentVariable("OF_QB_WIRE", bypass);
        Need(!QuestContest.Ready(quests), "trial wire enabled a contest");
    }
    Environment.SetEnvironmentVariable("OF_QB_WIRE", null);
    var stale = new ClientQuestLog();
    stale.Completed.Add(66346);
    var rules = new QuestRules(quests);
    var waiting = rules.Accept(stale, source, 26).Progress;
    waiting.Seq = 255;
    Need(rules.CompleteBlock(stale, source, 1006266) == "contest-return-required", "stale 255 without a return receipt");
    waiting.Contest = null;
    Need(rules.CompleteBlock(stale, source, 1006266) == "contest-return-required", "legacy 255 without any admission");

    Judge.Roster Roster()
    {
        using var layout = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(data, "quest-battles", "59.json")));
        var rows = layout.RootElement.GetProperty("enemies").GetProperty("layout");
        Judge.Site Site(ulong entity, int placement)
        {
            var r = rows.EnumerateArray().Single(e => e.GetProperty("levelRow").GetInt32() == placement);
            var p = r.GetProperty("position");
            return new(new(entity, 1), placement, r.GetProperty("bnpcBaseId").GetInt32(),
                r.GetProperty("nameCandidate").GetProperty("bnpcNameId").GetInt32(),
                new(p[0].GetSingle(), p[1].GetSingle(), p[2].GetSingle()));
        }
        return new(new(100, 1), Site(101,4295469), Site(102,4295470), Site(103,4295472), Site(104,4295473));
    }
    var roster = Roster();
    foreach (var mode in new[] { SaveMode.Deferred, SaveMode.WriteThrough })
    {
        string path = Path.Combine(sandbox, mode.ToString(), "synthetic.json");
        RunService Open()
        {
            var run = new RunService(skills, path, saveMode:mode)
                { OriginalKitRuns=true, OriginalSoulCrystals=true, QuestLockInterim=false };
            run.AttachItems(items, starter);
            run.AttachQuests(adjacent);
            return run;
        }
        int count=0, enters=0;
        string actor="probe";
        Operation Op(string step) => new($"qb59-{Interlocked.Increment(ref count)}-{step}", "local", actor);
        int zone = 135;
        Vector3 feet = new(710.914f,66.027f,-277.649f);
        var here = new TownLocation(135,703.529,65.783,-288.749,0);
        QuestHost Host(RunService service) => new(service,Op,_=>{})
        {
            StationEventEnemies = true, CurrentTerritory=()=>zone, FieldPosition=()=>feet,
            StationBattleEnter = (q,b,n,e,i,item) =>
            {
                ++enters;
                return new("battle-enter",q,true,null,null,false,false,null,[]);
            },
            StationBattleCheck = (q,b,n,e,i) => new("battle-check",q,true,null,null,false,false,null,[])
        };
        JsonObject Message(string name) => name switch
        {
            "accept" => new() {["npc"]=1006264,["instance"]=4259850,["seq"]=0,["scene"]=0},
            "complete" => new() {["npc"]=1006266,["instance"]=4258355,["seq"]=255,["scene"]=5,["choice"]=-1},
            _ => new() {["npc"]=1006265,["instance"]=4259892,["seq"]=1,["scene"]=2,["questBattleId"]=59,["kind"]=10}
        };
        bool Request(QuestHost host, string name, Action<JsonObject>? mutate=null, string? rejection=null)
        {
            var m=Message(name);
            m["type"]="quest-op";
            m["op"]=name;
            m["ctx"]=(long)count+1;
            m["questId"]=id;
            mutate?.Invoke(m);
            var answer=JsonSerializer.SerializeToNode(host.Handle(m))!;
            Need((string?)answer["type"]=="quest-result" && (string?)answer["op"]==name &&
                (int?)answer["questId"]==id,"response shape "+name);
            if (rejection!=null) Need((string?)answer["reason"]==rejection, "wrong rejection "+name);
            return (bool)answer["accepted"]!;
        }

        using (var s = Open())
        {
            QuestSnapshot Snapshot() => s.GetQuestSnapshot(Op("snapshot"));
            int Stage() => Snapshot().Active.FirstOrDefault(x=>x.Quest==id)?.Seq ?? -1;
            var host = Host(s);
            s.CreateCharacter(Op("create"),"ACN");
            s.GrantCareerExperience(Op("level"),"ACN",Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
            Need(Snapshot().Level==30 && !Request(host,"accept"),"missing prerequisite");
            Need(!s.QuestAccept(Op("early-next"),66348,1006266).Accepted,"next quest before report");
            foreach (int granted in new[]{66346,id})
            {
                host.Handle(new JsonObject { ["type"]="quest-grant", ["quests"]=new JsonArray(12345,granted) });
                var completed=Snapshot().Completed;
                Need(!completed.Contains(12345) && !completed.Contains(granted),"protected grant");
            }
            s.QuestGrant(Op("synthetic-prerequisite"),[66346]);
            Environment.SetEnvironmentVariable(flag,null);
            Need(!Request(host,"accept",rejection:"qb59-outcome-unavailable") && Stage()==-1,"inactive quest leaked");
            Need(!s.QuestAccept(Op("closed"),id,1006264).Accepted && Stage()==-1,"inactive service accepted");
            Environment.SetEnvironmentVariable(flag,"1");
            Need(!Request(host,"accept",m=>m.Remove("seq")) && !Request(host,"accept",m=>m["instance"]=4259892),"wrong offer");
            feet=Vector3.Zero;
            Need(!Request(host,"accept"),"far offer");
            feet=new(710.914f,66.027f,-277.649f);
            Need(Request(host,"accept") && Stage()==1,"valid offer");
            Need(!s.QuestTalk(Op("talk"),id,1006265).Accepted && !s.QuestBattleResult(Op("won"),id,59,true).Accepted &&
                !s.QuestComplete(Op("early"),id,1006266,-1).Accepted && Stage()==1,"direct shortcut");
            Environment.SetEnvironmentVariable(flag,null);
            foreach(var operation in new[]{"talk","battle-check","battle-enter","battle-result","complete"})
                Need(!Request(host,operation,rejection:"qb59-outcome-unavailable") && Stage()==1,"inactive progress leak "+operation);
            host.StationEventEnemies=false;
            Need(!Request(host,"abandon",rejection:"unknown-op") && Stage()==1,"abandon enabled unexpectedly");
            host.StationEventEnemies=true;
            Environment.SetEnvironmentVariable(flag,"1");
            feet = new(703.529f,65.783f,-288.749f);
            foreach (var name in new[]{"battle-check","battle-enter"})
            {
                foreach (var key in new[]{"npc","instance","seq","scene","questBattleId","kind","eobj","eventItem"})
                    Need(!Request(host,name,m=>m[key]=999),"wrong prompt "+key);
                Need(!Request(host,name,m=>m["cancelled"]=true) && !Request(host,name,m=>m["won"]=true),"cancelled or forged result");
                zone=307;
                Need(!Request(host,name),"battle already entered");
                zone=135;
                Need(Request(host,name) && Stage()==1,"prompt is not completion");
            }
            Need(enters==1 && !Request(host,"talk") && !Request(host,"battle-result",m=>m["won"]=true),"client bypass");
            QuestContest.Attempt? Start() => s.BeginQuestContest(Op("enter"),135,1006265,4259892);
            Need(Start()==null,"entry with no launch");
            s.SaveTownLocation("local",actor,here);
            Need(s.BeginQuestContest(Op("other-site"),135,1006265,4259893)==null &&
                s.BeginQuestContest(Op("other-owner") with { OwnerId="foreign" },135,1006265,4259892)==null,"invalid starter");
            Judge.Result Race(bool lose)
            {
                var attempt=Start() ?? throw new InvalidDataException("could not enter trial");
                Need(Start()==null,"duplicate admission");
                Judge.Ticket Ticket() => new("local",actor,1,roster,attempt);
                var ticket=Ticket();
                var f=new Judge.Frame(ticket,"local",actor,id,1,59,135,1006265,4259892,307,roster,Judge.Phase.Active,true,
                    1,5,4,3,2,default);
                var judge=new Judge(()=>f);
                Need(judge.Begin().Outcome==Judge.Outcome.Running,"entry");
                var duplicate=Ticket();
                Need(new Judge(()=>f with {Session=duplicate}).Begin().Outcome==Judge.Outcome.Rejected,"second ticket");
                duplicate.Revoke();
                Need(attempt.Active && ticket.Active,"other ticket revoked first");
                f = lose ? f with {Tick=2,SmallHp=0} : f with {Tick=2,LargeHp=0,LargeBreaker=roster.Player};
                var outcome=judge.Observe();
                Need(judge.Observe().Victory==null && Stage()==1,"pre-return advancement");
                Need(lose ? outcome.Outcome==Judge.Outcome.Lost && outcome.Victory==null && !attempt.Active :
                    outcome.Outcome==Judge.Outcome.Won && outcome.Victory?.Attempt==attempt,"outcome");
                return outcome;
            }
            Race(true);
            Need(!s.ReturnQuestContest(Op("none"),null,135).Accepted && Stage()==1,"loss receipt");
            var revoked=Race(false).Victory!;
            revoked.Attempt.Cancel();
            Need(!s.ReturnQuestContest(Op("revoked"),revoked,135).Accepted,"cancelled victory");
            var noField=Race(false).Victory!;
            Need(!s.ReturnQuestContest(Op("no-field"),noField,135).Accepted,"missing field visit");
            var wrong=Race(false).Victory!;
            string wrongRun=s.EnterFieldRun(Op("other-field"),"field.137",build,1).Run!.Id;
            Need(!s.ReturnQuestContest(Op("bad-field"),wrong,135).Accepted,"wrong field visit");
            s.EndFieldRun(Op("exit-other"),wrongRun);
            var old=Race(false).Victory!;
            Need(Request(host,"abandon") && Stage()==-1,"failed to abandon");
            feet=new(710.914f,66.027f,-277.649f);
            Need(Request(host,"accept") && Stage()==1,"reaccept failed");
            string run=s.EnterFieldRun(Op("return-old"),"field.135",build,2).Run!.Id;
            Need(!s.ReturnQuestContest(Op("stale"),old,135).Accepted && Stage()==1,"old admission");
            s.EndFieldRun(Op("exit-old"),run);
            var won=Race(false).Victory!;
            run=s.EnterFieldRun(Op("return"),"field.135",build,3).Run!.Id;
            Need(!s.ReturnQuestContest(Op("bad-owner") with {OwnerId="other"},won,135).Accepted &&
                !s.ReturnQuestContest(Op("bad-character") with {CharacterId="other"},won,135).Accepted &&
                !s.ReturnQuestContest(Op("bad-return"),won,307).Accepted && Stage()==1,"misbound proof");
            var results=Enumerable.Range(1,6).AsParallel().WithDegreeOfParallelism(2)
                .Select(i=>s.ReturnQuestContest(Op("settle-"+i),won,135)).ToArray();
            Need(results.Count(r=>r.Accepted)==1 && results.Single(r=>r.Accepted).Entry is {Seq:255,Quest:id} &&
                !won.Attempt.Active && Stage()==255 && !Snapshot().Completed.Contains(id),"one settlement");
            s.EndFieldRun(Op("exit"),run);
        }

        using (var reopened = Open())
        {
            var host = Host(reopened);
            Need(reopened.GetQuestSnapshot(Op("reload")).Active.Single(e=>e.Quest==id).Seq==255,"missing pending report");
            Need(!Request(host,"complete"),"wrong territory");
            zone=137; feet=new(560.357f,20.753f,455.894f);
            Need(!Request(host,"complete",m=>m["choice"]=0) && !Request(host,"complete",m=>m["scene"]=3),"invalid reward");
            var before=reopened.GetCharacter("local",actor).Career.Gil;
            Need(Request(host,"complete") && !Request(host,"complete") &&
                reopened.GetCharacter("local",actor).Career.Gil==before+2416,"exactly one reward");
        }
        using var final = Open();
        Need(final.GetQuestSnapshot(Op("paid")).Completed.Contains(id) && !Request(Host(final),"complete"),"reward after restart");
        var nextQuest=final.QuestAccept(Op("next"),66348,1006266);
        Need(nextQuest.Accepted && nextQuest.Entry?.Quest==66348,"next quest after saved report: "+nextQuest.Reason);
        // If the session disappears while racing, an old live proof must not transfer to
        // another service. The persisted, unfinished quest can start a fresh attempt.
        actor="restart";
        QuestContest.Victory lostSession;
        string lostPath = Path.Combine(sandbox, mode.ToString(), "interrupted.json");
        path=lostPath;
        using (var prior=Open())
        {
            prior.CreateCharacter(Op("create"),"ACN");
            prior.GrantCareerExperience(Op("level"),"ACN",Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
            prior.QuestGrant(Op("synthetic-prerequisite"),[66346]);
            Need(prior.QuestAccept(Op("accept"),id,1006264).Accepted,"interrupted acceptance");
            prior.SaveTownLocation("local",actor,new TownLocation(135,703.529,65.783,-288.749,0));
            var old=prior.BeginQuestContest(Op("old"),135,1006265,4259892)!;
            var ticket=new Judge.Ticket("local",actor,1,roster,old);
            var frame=new Judge.Frame(ticket,"local",actor,id,1,59,135,1006265,4259892,307,roster,Judge.Phase.Active,true,
                1,5,4,3,2,default);
            var judge=new Judge(()=>frame);
            Need(judge.Begin().Outcome==Judge.Outcome.Running,"interrupted opening");
            frame=frame with { Tick=2, LargeHp=0, LargeBreaker=roster.Player };
            lostSession=judge.Observe().Victory ?? throw new InvalidDataException("interrupted win");
        }
        using (var next=Open())
        {
            var retry=next.BeginQuestContest(Op("new"),135,1006265,4259892);
            Need(retry is {Active:true} && retry.Id!=lostSession.Attempt.Id,"restart retry unavailable");
            string run=next.EnterFieldRun(Op("restart-return"),"field.135",build,4).Run!.Id;
            Need(!next.ReturnQuestContest(Op("restart-stale"),lostSession,135).Accepted &&
                next.GetQuestSnapshot(Op("restart-snapshot")).Active.Single(e=>e.Quest==id).Seq==1,"stale service win");
            next.EndFieldRun(Op("restart-exit"),run);
            retry!.Cancel();
            lostSession.Attempt.Cancel();
        }
        Console.WriteLine($"QB59 {mode} PASS ({checks} cumulative checks) on synthetic frames, one return and report");
    }
    var maps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    foreach (string job in new[]{"GLA","MRD","PGL","LNC","THM","CNJ","ACN","ARC"})
    {
        string path=Path.Combine(sandbox,job,"synthetic.json");
        Need(ContestReplay.RunSeeded(root,path,skills,items,starter,quests,maps,job),job+" race report after reload");
    }
    Console.WriteLine("QB59 PASS 8 offline combat simulations on synthetic characters");
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex.ToString());
    return 1;
}
