// Isolated rules experiment, derived from QuestTrial.Checks and IntroTour.Checks.
// One synthetic character per permutation. No grants, no event or scene simulation.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

try
{
var root = Path.GetFullPath(args[0]);
#if ARR_SUITE
var parent = Path.GetFullPath(args[1]);
if (!parent.StartsWith(Path.Combine(root,"work","e27","suite","results")+Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
    || Path.GetFileName(parent)!="tmp") throw new ArgumentException("Expected suite scratch path");
var sandbox = Directory.CreateDirectory(Path.Combine(parent, "limsa-" + Guid.NewGuid().ToString("N"))).FullName;
#else
var sandbox = Path.GetFullPath(args[1]);
if (!sandbox.StartsWith(Path.Combine(root, "work", "e27", "suite", "tmp", "arr-limsa-"), StringComparison.OrdinalIgnoreCase))
    throw new ArgumentException("Dedicated scratch required");
#endif
var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
var towns = OpeningData.Load(root).ToDictionary(t => t.OpeningTerritory, t => t.CityTerritory);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
Environment.SetEnvironmentVariable("OF_QB35",null);
var plain = QuestCatalog.Load(original);
var oldTable = IntroTourTable.Load(root);
var candidate = IntroTourTable.Load(root, acnTrial:true);
foreach (var key in new[]{"OF_QUEST_INTRO","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER"})
    Environment.SetEnvironmentVariable(key,"1");
if (QuestTrial.Resolve(original,root,Path.Combine(sandbox,"missing43"),[65645],Console.WriteLine)!=original)
    throw new InvalidDataException("missing prerequisite");
Environment.SetEnvironmentVariable("OF_QUEST_INTRO",null);
var off = QuestCatalog.LoadTrial(QuestTrial.Resolve(original, root, Path.Combine(sandbox, "off"), [65643,65645], Console.WriteLine), original);
if (off.Find(65645)!=null || off.Find(65643)==null) throw new InvalidDataException("intro gate");
Environment.SetEnvironmentVariable("OF_QUEST_INTRO","1");
var trial = QuestCatalog.LoadTrial(QuestTrial.Resolve(original, root, Path.Combine(sandbox, "only43"), [65643], Console.WriteLine), original);
var both = QuestCatalog.LoadTrial(QuestTrial.Resolve(original, root, Path.Combine(sandbox, "both"), [65645,65643], Console.WriteLine), original);
void Need(bool b, string why) { if (!b) throw new InvalidDataException(why); }
Need(plain.Find(65643) == null && plain.Find(65645) == null && oldTable.Find(65645) == null, "base changed");
Need(trial.Find(65643) != null && trial.Find(65645) == null && both.Find(65645) != null, "scratch trial failed");
Need(candidate.Find(65645) != null && candidate.Quests.Count == oldTable.Quests.Count + 1, "scratch intro failed");
Need(trial.QuestExp != null && both.QuestExp != null, "quest-exp.json missing");
foreach (var catalog in new[] {plain,trial,both})
{
    var exits = catalog.Quests.Values.Where(q => OpeningRules.ExitCity(q,181,towns)==128).Select(q=>q.Id).Order().ToArray();
    Need(exits.SequenceEqual(catalog == both ? new[] {65644,65645} : new[] {65644}), "unexpected exit");
    Console.WriteLine($"catalog={catalog.Quests.Count} LimsaExits={string.Join(',', exits)} reach43={catalog.Reachable(65643)} reach44={catalog.Reachable(65644)} reach45={catalog.Reachable(65645)} reach998={catalog.Reachable(65998)}");
}
#if ARR_SUITE
var farmRules = new QuestRules(plain);
var farmQuest = plain.Find(66001)!;
var farmers = Enumerable.Range(1002635,5).ToArray();
IEnumerable<int[]> Orders(int[] rest)
{
    if (rest.Length==0) yield return [];
    foreach(var n in rest)
        foreach(var tail in Orders(rest.Where(i=>i!=n).ToArray()))
            yield return [n,..tail];
}
var orders=0;
foreach(var route in Orders(farmers))
{
    var journal=new ClientQuestLog();
    var progress=new QuestProgress{Seq=1};
    journal.Active[66001]=progress;
    for(var i=0;i<5;i++)
    {
        var credit=farmRules.Talk(journal,farmQuest,route[i]);
        Need(credit.Ok && credit.Entry?.Seq==(i==4?255:1),"farmer order");
        Need(!farmRules.Talk(journal,farmQuest,route[i]).Ok,"duplicate credit");
        if(i<4) Need(progress.Counters["UI8AL"]==i+1,"farmer counter");
    }
    orders++;
}
Need(orders==120,"all farmer permutations");
var partialLog=new ClientQuestLog();
var partialProgress=new QuestProgress{Seq=1};
partialLog.Active[66001]=partialProgress;
partialProgress.Counters["UI8AL"]=4;
Need(farmRules.Talk(partialLog,farmQuest,1002635).Ok && partialProgress.Seq==1,
    "display counter alone must not complete five distinct farmers");
foreach(var npc in farmers.Skip(1)) Need(farmRules.Talk(partialLog,farmQuest,npc).Ok,"recover missing identities");
Need(partialProgress.Seq==255,"five proven credits recover the journal");
Console.WriteLine("PASS 66001 all 120 orders and partial journal");
#endif
int token = 0;
Operation Op() => new("limsa-" + ++token,"test-owner","test-character");
string? syntheticFile = null;
RunService Fresh(string job, QuestCatalog catalog, IntroTourTable? table, bool reload = false)
{
    if (!reload) syntheticFile = Path.Combine(sandbox,"synthetic",Guid.NewGuid().ToString("N"),"synthetic.json");
    var s = new RunService(skills, syntheticFile ?? throw new InvalidOperationException("no synthetic character"));
    s.AttachItems(items,starter);
    s.AttachQuests(catalog,shops);
    if (table != null) s.AttachIntroTour(table);
    if (!reload) s.CreateCharacter(Op(),job);
    return s;
}
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
QuestOutcome First(RunService s)
{
    Yes(s.QuestAccept(Op(),65643,1001028), "first quest");
    No(s.QuestComplete(Op(),65643,1002697,0), "no skipping lift");
    var talk=s.QuestTalk(Op(),65643,1002732);
    Need(talk.Accepted && talk.Entry?.Seq==255,"lift");
    No(s.QuestComplete(Op(),65643,1002732,0),"wrong report actor");
    var first=s.QuestComplete(Op(),65643,1002697,0);
    Need(first.Accepted && first.Reward?.Gil==103,"first reward");
    No(s.QuestComplete(Op(),65643,1002697,0),"double first reward");
    return first;
}
QuestOutcome ClassQuest(RunService s, string job)
{
    var plan=RunService.StarterRoute(job,true)!;
    var q=plan.Quest;
    Yes(s.QuestAccept(Op(),q,plan.Issuer), "starter accept");
    Yes(s.QuestTalk(Op(),q,plan.Mentor), "starter mentor");
    long death = 0;
    foreach (var hunt in plan.Hunts)
        for (int n=0;n<hunt.Count;n++)
            Yes(s.StarterDefeat(Op(),job,hunt.NameId,hunt.BaseId,hunt.Zones.First(),++death,true,true), "synthetic credit");
    var report=s.QuestComplete(Op(),q,plan.Receiver,-1);
    Yes(report,"starter report");
    return report;
}
var results=new List<object>();
foreach (var job in new[]{"MRD","ACN"})
{
    int intro=job=="MRD" ? 65644 : 65645;
    var baseRun=Fresh(job,plain,oldTable);
    No(baseRun.QuestAccept(Op(),65643,1001028),"trial disabled");
    No(baseRun.QuestIntroAccept(Op(),intro,1002697),"no baseline intro");
    var single=Fresh(job,trial,oldTable);
    First(single);
    if (job=="ACN")
    {
        Need(!single.IntroHandles(65645),"ACN absent");
        No(single.QuestAccept(Op(),65645,1002697),"ACN cannot accept missing quest");
    }
    else Yes(single.QuestIntroAccept(Op(),65644,1002697),"MRD with only 65643 trial");
    var withoutTable=Fresh(job,both,null);
    Need(!withoutTable.IntroHandles(intro),"intro detached");
    var wrong=Fresh(job,both,candidate);
    First(wrong);
    Need(wrong.QuestIntroAccept(Op(),job=="MRD"?65645:65644,1002697).Reason=="class","reject other class");
    foreach (var order in new[]{"agm","amg","gam","gma","mag","mga"})
    {
        var cat=job=="MRD"?trial:both;
        var row=(job=="MRD"?oldTable:candidate).Find(intro)!;
        var s=Fresh(job,cat,job=="MRD"?oldTable:candidate);
        int Level()=>s.GetQuestSnapshot(Op()).Level;
        int initial=Level();
        Need(s.QuestIntroAccept(Op(),intro,1002697).Reason=="prerequisite","requires 65643");
        var a=First(s);
        int firstLevel=Level();
        Yes(s.QuestIntroAccept(Op(),intro,1002697),"intro accept");
        Need(OpeningRules.ExitCity(cat.Find(intro)!,181,towns)==128,"exit rule");
        No(s.QuestIntroTodo(Op(),intro,"aetheryte",0,8),"cannot credit before attune");
        No(s.QuestComplete(Op(),intro,1000972,0),"no early report");
        QuestOutcome Todo(char code)=>code switch {
            'a'=>s.QuestIntroTodo(Op(),intro,"aetheryte",0,row.AetheryteId),
            'g'=>s.QuestIntroTodo(Op(),intro,"guild",row.GuildNpc,0),
            _=>s.QuestIntroTodo(Op(),intro,"merchant",row.MerchantNpc,0)
        };
        for (int n=0;n<3;n++)
        {
            if (order[n]=='a') Need(s.AetheryteAttune(Op(),8).Accepted,"attune");
            var step=Todo(order[n]);
            Need(step.Accepted && step.Entry?.Seq==(n==2?255:1), $"bad {order}:{n} {step.Reason}");
            if (n<2)
            {
                int Expected(char code) => order.Take(n+1).Contains(code) ? 1 : 0;
                var counters = step.Entry!.Counters;
                Need(counters.GetValueOrDefault(row.GuildCounter) == Expected('g') &&
                     counters.GetValueOrDefault(row.AetheryteCounter) == Expected('a') &&
                     counters.GetValueOrDefault(row.MerchantCounter) == Expected('m') &&
                     counters.GetValueOrDefault(row.ItemCounter) == 1-Expected('m'), "counter or hand-over drift");
            }
            No(Todo(order[n]),"duplicate credit");
        }
        var b=s.QuestComplete(Op(),intro,1000972,0);
        Need(b.Accepted && b.Reward?.Gil==107,"intro report "+b.Reason);
        No(s.QuestComplete(Op(),intro,1000972,0),"duplicate report");
        int introLevel=Level();
        var next=s.QuestAccept(Op(),65998,1000972);
        Need(!next.Accepted && next.Reason=="level","65998 must require level 4 after intro");
        int? side=null;
        long? sideExp=null;
        if (!next.Accepted && next.Reason=="level")
        {
            var sideResult=ClassQuest(s,job);
            side=sideResult.QuestId;
            sideExp=sideResult.Reward?.Exp;
            next=s.QuestAccept(Op(),65998,1000972);
        }
        int classLevel=Level();
        var blockedAfterStarter=next.Reason;
        int? follow=null;
        long? followExp=null;
        if (!next.Accepted && next.Reason=="level")
        {
            var plan=RunService.StarterRoute(job,true)!;
            var followQuest=cat.Find(plan.Follow)!;
            var enter=s.QuestAccept(Op(),plan.Follow,followQuest.IssuerNpc);
            Yes(enter,"followup via sibling prerequisite");
            follow=followQuest.Id;
            foreach (var k in followQuest.Step(1)!.Kills)
                for (int n=0;n<k.Qty;n++)
                    Need(s.QuestKill(Op(),k.BNpcNameId).Any(e=>e.Quest==followQuest.Id),"followup credit");
            var end=s.QuestComplete(Op(),followQuest.Id,followQuest.ReceiverNpc,0);
            Yes(end,"followup report");
            followExp=end.Reward?.Exp;
            next=s.QuestAccept(Op(),65998,1000972);
        }
        int finalLevel=Level();
        Need(next.Accepted && finalLevel == 4,"65998 not unlocked through class quests");
        if (next.Accepted)
        {
            No(s.QuestComplete(Op(),65998,1002626,-1),"require optional choice");
            Yes(s.QuestComplete(Op(),65998,1002626,0),"complete 65998");
            No(s.QuestComplete(Op(),65998,1002626,0),"single reward");
            Yes(s.QuestAccept(Op(),65999,cat.Find(65999)!.IssuerNpc),"verify next");
        }
        var saved=s.GetQuestSnapshot(Op());
        var done=saved.Completed;
        var resumed=Fresh(job,cat,job=="MRD"?oldTable:candidate,true);
        var after=resumed.GetQuestSnapshot(Op());
        Need(after.Level==saved.Level && after.Completed.Order().SequenceEqual(done.Order())
             && after.Active.Count==1 && after.Active.Single().Quest==65999
             && after.Active.Single().Seq==saved.Active.Single().Seq,
             $"reload drift {job}/{order} level {finalLevel}->{saved.Level}->{after.Level} active {saved.Active.Count}->{after.Active.Count}");
        if(order=="agm") Console.WriteLine($"reload {job}: entry {finalLevel}, saved {saved.Level}, restored {after.Level}");
        No(resumed.QuestComplete(Op(),65998,1002626,0),"duplicate reward after reload");
        Need(done.Contains(65643)&&done.Contains(intro)&&!done.Contains(job=="MRD"?65645:65644),"only one variant");
        No(resumed.QuestComplete(Op(),65999,1002626,-1),"65999 requires choice");
        Yes(resumed.QuestComplete(Op(),65999,1002626,0),"65999 completion");
        var final=Fresh(job,cat,job=="MRD"?oldTable:candidate,true);
        var frozen=final.GetQuestSnapshot(Op());
        Need(frozen.Active.Count==0 && frozen.Completed.Order().SequenceEqual(done.Append(65999).Order()),"65999 reload");
        No(final.QuestComplete(Op(),65999,1002626,0),"duplicate 65999");
        // Eligibility is separate from front capability checks. Verify both with an isolated synthetic role.
        Need(!cat.Battles.ByQuest.ContainsKey(66079) && !cat.ServedFor(cat.Find(66079)!,"quest-battle"),
             "review QB35 registration");
        Yes(final.QuestAccept(Op(),66079,1002626),"predecessor and level met for 66079");
        No(final.QuestComplete(Op(),66079,1002626,0),"cannot skip QB35");
#if ARR_SUITE
        {
            foreach (var k in new[]{"OF_QB35","OF_QB_PROMPT","OF_DUTY","OF_QUEST_EOBJ"})
                Environment.SetEnvironmentVariable(k,"1");
            Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
            Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
            Environment.SetEnvironmentVariable("OF_QB_BIND","strict");
            var variant=job=="MRD";
            var staged35=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"trial35-"+token),
                variant ? [65643] : [65643,65645], _ => {});
            var trial35=QuestCatalog.LoadTrial(staged35,original);
            Need(trial35.Quests.Keys.Order().SequenceEqual(cat.Quests.Keys.Order()),"changed starter catalog");
            var quest35=trial35.Find(66079)!;
            var bindings=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
            Need(bindings.Count==5 && !bindings[66079].AllBound && !trial35.ServedFor(quest35,"quest-battle"),"strict gate");
            Environment.SetEnvironmentVariable("OF_QB_BIND",null);
            Need(bindings[66079].AllBound && trial35.ServedFor(quest35,"quest-battle"),"QB35 served");
            var resume35=Fresh(job,trial35,job=="MRD"?oldTable:candidate,true);
            var questHost = new QuestHost(resume35, _ => Op(), _ => {}, _ => {});
            var sw = StationTrial.Parse(null, "instance", "");
            int starts = 0, source = 134;
            var battle = new QuestBattleInstanceHost(bindings, trial35, resume35, _ => Op(), _ => {},
                QuestBattleInstanceHost.ParseTokens(sw.QbWire))
            {
                DutyOn = () => true, SourceTerritory = () => source,
                EnterWorld = (def,story,comp) =>
                {
                    Need(story.Enemies.Count() == 7, "invalid roster");
                    starts++;
                    return (null,new QuestBattleSpot(def.HostTerritoryId,1,2,3,0.5));
                }
            };
            var stationHost = new StationTrial(sw,trial35,resume35,_ => Op(),_ => {}) {Instance=battle};
            questHost.StationBattleEnter=stationHost.BattleEnter;
            questHost.StationBattleCheck=stationHost.BattleCheck;
            JsonObject Reply(object value) => JsonSerializer.SerializeToNode(value)!.AsObject();
            JsonObject Request(string action,int obj=2001582,int site=4081044) => Reply(questHost.Handle(new JsonObject {
                ["type"]="quest-op",["ctx"]=5L,["op"]=action,["questId"]=66079,
                ["questBattleId"]=35,["npc"]=0,["eobj"]=obj,["instance"]=site,["kind"]=10 })!);
            int Seq() => resume35.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66079).Seq;
            var denied=Request("battle-enter",1000740);
            Need(!(bool)denied["accepted"]! && (string)denied["reason"]! == "prompt-actor-unconfirmed",denied.ToJsonString());
            foreach (var action in new[]{"battle-check","battle-enter"})
            {
                Need(!(bool)Request(action,site:4081045)["accepted"]!, "other stele placement accepted");
                source=135;
                Need(!(bool)Request(action)["accepted"]!, "other territory accepted");
                source=134;
            }
            var prompt = Request("battle-check");
            Need((bool)prompt["accepted"]!, prompt.ToJsonString());
            Need(starts==0 && Seq()==1
                 && battle.TakePendingEnter()==null, "unanswered prompt must not enter");
            No(resume35.SteleVictory(Op(),35,134,252,2001582,4081045),"wrong victory site");
            No(resume35.SteleVictory(Op(),35,134,253,2001582,4081044),"wrong victory zone");
            Need(Seq()==1,"invalid victory changed quest");
            Need((bool)Request("battle-enter")["accepted"]!, "enter before abandon");
            Need(battle.TakePendingEnter()!=null,"no enter before abandon");
            Yes(resume35.QuestAbandon(Op(),66079),"abandon while fighting");
            var stale=battle.Result("won")!.Value;
            Need(stale.Quest.Count==0 && (string)Reply(stale.State)["phase"]! == "lost"
                 && (string)Reply(battle.Return()!)["outcome"]! == "lost","win without active quest");
            Yes(resume35.QuestAccept(Op(),66079,1002626),"restart after abandon");
            foreach(var outcome in new[]{"abandoned","lost","timeout","won"})
            {
                Need((bool)Request("battle-check")["accepted"]! && Seq()==1, "retry check");
                var entered=Request("battle-enter");
                Need((bool)entered["accepted"]!, entered.ToJsonString());
                var enteredZone=Reply(battle.TakePendingEnter()!);
                Need((int)enteredZone["territory"]! ==252 && (int)enteredZone["cfc"]! ==332
                     && (string)enteredZone["enemies"]! =="bound", "unexpected destination");
                var repeated = Request("battle-enter");
                Need(!(bool)repeated["accepted"]! && (string)repeated["reason"]! == "quest-battle-busy", repeated.ToJsonString());
                var outcome35=battle.Result(outcome)!.Value;
                Need(outcome35.Quest.Count==(outcome=="won"?1:0) && outcome35.Quest.All(x=>x.Accepted && x.Entry is {Quest:66079,Seq:255}), "outcome35 application");
                Need(battle.Result("won")==null, "duplicate outcome35");
                var back=Reply(battle.Return()!);
                Need((int)back["returnTerritory"]! ==134 && (double)back["x"]! ==1 && (double)back["y"]! ==2
                     && (double)back["z"]! ==3 && (double)back["rot"]! ==0.5 && (string)back["outcome"]! ==outcome
                     && battle.Return()==null,"single return to launch");
                Need(Seq()==(outcome=="won"?255:1), "wrong sequence");
            }
            Need(starts==5, "duplicate world creation");
            var postBattle=Fresh(job,trial35,job=="MRD"?oldTable:candidate,true);
            Need(postBattle.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66079).Seq==255,"reload before trade");
            No(postBattle.SteleVictory(Op(),35,134,252,2001582,4081044),"replayed victory after reload");
            resume35=postBattle;
            foreach (var k in new[]{"OF_QUEST_REPORT_TRADE","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER"})
                Environment.SetEnvironmentVariable(k,"1");
            No(resume35.QuestComplete(Op(),66079,1002626,0),"QB35 report needs trade");
            Yes(resume35.QuestHandOver(Op(),66079,1002626),"QB35 report trade");
            No(resume35.QuestComplete(Op(),66079,1002626,-1),"mandatory choice");
            Yes(resume35.QuestComplete(Op(),66079,1002626,0),"report after QB35");
            var again=Fresh(job,trial35,job=="MRD"?oldTable:candidate,true);
            No(again.QuestComplete(Op(),66079,1002626,0),"duplicate QB35 after reload");
            Need(again.GetQuestSnapshot(Op()).Completed.Order().SequenceEqual(frozen.Completed.Append(66079).Order()),"completion drift after reload");
            Yes(again.QuestAccept(Op(),66001,1002626),"accept after QB35");
            No(again.QuestTalk(Op(),66001,1002626),"issuer cannot count");
            var people=job=="MRD"?farmers:farmers.Reverse().ToArray();
            for(var i=0;i<5;i++)
            {
                if(i==2) again=Fresh(job,trial35,job=="MRD"?oldTable:candidate,true);
                if(i>0) No(again.QuestTalk(Op(),66001,people[0]),"repeat after reload");
                No(again.QuestComplete(Op(),66001,1002626,0),"premature report");
                var credited=again.QuestTalk(Op(),66001,people[i]);
                Yes(credited,"farmer");
                Need(credited.Entry?.Seq==(i==4?255:1),"progress through reload");
            }
            No(again.QuestComplete(Op(),66001,people[0],0),"farmer cannot pay");
            Yes(again.QuestComplete(Op(),66001,1002626,0),"farm report");
            var afterFarm=Fresh(job,trial35,job=="MRD"?oldTable:candidate,true);
            No(afterFarm.QuestComplete(Op(),66001,1002626,0),"repeat farm report");
            Need(afterFarm.GetQuestSnapshot(Op()).Completed.Contains(66001),"farm completion lost");
            foreach (var k in new[]{"OF_QB35","OF_QUEST_REPORT_TRADE"})
                Environment.SetEnvironmentVariable(k,null);
        }
#endif
        var result=new {job,order,initial,firstLevel,firstExp=a.Reward?.Exp,intro,introLevel,introExp=b.Reward?.Exp,side,sideExp,classLevel,blockedAfterStarter,follow,followExp,finalLevel,
            next=next.Accepted?"accepted":next.Reason,complete65998=done.Contains(65998)};
        results.Add(result);
        if(order=="agm") Console.WriteLine(JsonSerializer.Serialize(result));
    }
}
File.WriteAllText(Path.Combine(sandbox,"result.json"), JsonSerializer.Serialize(results));
Console.WriteLine("PASS 12 rules permutations");
return 0;
}
catch (Exception failure)
{
    Console.Error.WriteLine($"ArrLimsa failed (pid {Environment.ProcessId}): {failure}");
    return 1;
}
