#if ARR_COMBINED
#define ARR_SUITE
#endif
// Isolated rules experiment, derived from QuestTrial.Checks and IntroTour.Checks.
// One synthetic character per permutation. Earlier suite segments use XP assistance and synthetic outcomes.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

#if ARR_COMBINED
internal static class LimsaReplay
{
public static int Run(string[] args,int offset,int stride,Action<string,QuestCatalog,Func<RunService>> continueTrial,
    Action<string,QuestCatalog,Func<RunService>,string,int> continueCompany,
    Action<string,QuestCatalog,Func<RunService>,string> continueForest,
    Action<string,QuestCatalog,Func<RunService>,int> continueRescue,
    Action<string,QuestCatalog,Func<RunService>,int> continueWine,
    Action<string,QuestCatalog,Func<RunService>,int> continueToto,
    Action<string,RunService> equipOwned,
    Action<string,QuestCatalog,Func<RunService>,int> continueWilred,
    Action<string,QuestCatalog,Func<RunService>,int> continueManor,
    Action<string,QuestCatalog,Func<RunService>,string,int> continueCoast,
    Action<string,QuestCatalog,Func<RunService>,string,Action<RunService>> continueInquest)
{
#endif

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
shops.RegisterWeapons(items,skills);
var towns = OpeningData.Load(root).ToDictionary(t => t.OpeningTerritory, t => t.CityTerritory);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
Environment.SetEnvironmentVariable("OF_QB35",null);
Environment.SetEnvironmentVariable("OF_LIMSA_TOOLS",null);
var plain = QuestCatalog.Load(original);
Need(plain.Find(66004)!.Step(1)!.Kills.All(k=>k.Qty==2),"legacy threshold changed");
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
#if ARR_SUITE
var campMaps=new Lazy<Reimagined.Server.TerritoryCatalog>(()=>Reimagined.Server.TerritoryCatalog.Load(root,false));
#endif
#if !ARR_COMBINED
const int offset=0,stride=1;
#endif
int nextSample=0;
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
        int sample=nextSample++;
        if(sample%stride!=offset) continue;
#if ARR_COMBINED
        var routeTimer=System.Diagnostics.Stopwatch.StartNew();
        void Progress(string stage)=>Console.Error.WriteLine($"ROUTE pid={Environment.ProcessId} sample={sample} job={job} order={order} stage={stage} elapsedMs={routeTimer.ElapsedMilliseconds}");
        Progress("start");
#endif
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
        object? continuation=null;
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
            var flags=new[]{"OF_QUEST_EMOTE","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_QUEST_TRADE_MULTI","OF_LIMSA_TOOLS","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EOBJ","OF_QUEST_SHIP_PARTS","OF_QB24","OF_QB36","OF_QUEST_VARS_SEED","OF_ROOM_WARP","OF_DUTY_COMBAT","OF_QB44","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK"};
            var prior=flags.Concat(new[]{"OF_QUEST_EXCHANGE","OF_QB45","OF_QB46","OF_QB47","OF_QB48","OF_E27_GC","OF_MILKROOT","OF_CONTACT",
                "OF_MUSHROOMS","OF_SUPPLY","OF_QB57","OF_QB57_NAMES","OF_QUEST_TRIAL","OF_TAVERN","OF_KEEPSAKE","OF_WINE",
                "OF_SURVEY","OF_QB13","OF_DUTY_TOTO_TRIAL","OF_SYLPH_LETTER","OF_BEACON","OF_AMBUSH",
                "OF_FLOATING","OF_DUTY_MANOR_TRIAL","OF_DUTY_BRAY_TRIAL","OF_DUTY_VIGIL_TRIAL","OF_DUTY_GARUDA_TRIAL","OF_DUTY_TITAN_TRIAL","OF_QB60","OF_QB61","OF_QB62","OF_QB63","OF_QB64","OF_QB65","OF_WORKSHOP_TRIAL","OF_QB86","OF_QB58","OF_QB58_NAMES","OF_QB_BIND","OF_QUEST_VARS_COMPLETE"}).ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
            try
            {
                foreach(var flag in flags) Environment.SetEnvironmentVariable(flag,"1");
                var staged=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"rescue-"+token),
                    variant ? [65643,66002,66003,66005,65938,65939,65951,65949] : [65643,65645,66002,66003,66005,65938,65939,65951,65949], _=>{});
                var routeTable=QuestCatalog.LoadTrial(staged,original);
                Need(routeTable.Find(66002)?.IsTrial==true && routeTable.Find(66003)?.IsTrial==true,"rescue trial");
                RunService Reload()=>Fresh(job,routeTable,variant?oldTable:candidate,true);
                var route=Reload();
                void Stage(QuestOutcome r,int seq)
                {
                    Yes(r,"route "+r.Op);
                    Need(r.Entry?.Seq==seq,"unexpected route step "+r.Entry?.Seq);
                }
                No(route.QuestAccept(Op(),66003,1002627),"skip rescue");
                Stage(route.QuestAccept(Op(),66002,1002626),1);
                Stage(route.QuestEmote(Op(),66002,1002640,12),2);
                var friends=order.Select(ch=>1002641+"agm".IndexOf(ch)).ToArray();
                Stage(route.QuestTalk(Op(),66002,friends[0]),2);
                route=Reload();
                No(route.QuestTalk(Op(),66002,friends[0]),"repeat friend after reload");
                Stage(route.QuestTalk(Op(),66002,friends[1]),2);
                No(route.QuestInteract(Op(),66002,2001279,3929264),"early sack");
                Stage(route.QuestTalk(Op(),66002,friends[2]),3);
                Stage(route.QuestTalk(Op(),66002,1002640),4);
                Stage(route.QuestInteract(Op(),66002,2001279,3929264),5);
                route=Reload();
                bool Trade(int seq,int npc,int item,int amount=1,int confirm=1,int zone=134,int echo=0)
                {
                    var host=new QuestHost(route,_=>Op(),_=>{},_=>{}){LimsaRescueTrial=true,CurrentTerritory=()=>zone};
                    var result=Reply(host.Handle(new JsonObject{
                        ["type"]="quest-op",["ctx"]=9L,["op"]="hand-over",["questId"]=66002,
                        ["seq"]=seq,["npc"]=npc,["raw"]=echo==0?new JsonArray(confirm):new JsonArray(confirm,echo,amount,0),
                        ["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=amount})})!);
                    return (bool)result["accepted"]!;
                }
                foreach(var (seq,npc,item,other) in new[]{(5,1002630,2000356,2000357),(255,1002626,2000357,2000356)})
                {
                    Need(!Trade(seq,npc,item,zone:135),"cross-zone trade");
                    Need(!Trade(seq,npc,other),"swapped rescue items");
                    Need(!Trade(seq,npc,item,amount:2),"wrong trade count");
                    Need(!Trade(seq,npc,item,confirm:0),"cancelled trade");
                    Need(!Trade(seq==5?255:5,npc,item),"wrong trade stage");
                    No(route.QuestComplete(Op(),66002,1002626,0),"early payment");
                    Need(!Trade(seq,npc,item,echo:other),"wrong item echo");
                    Need(Trade(seq,npc,item,echo:variant?item:0),"rescue confirmation");
                    route=Reload();
                    var pending=route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66002);
                    Need(pending.Seq==255 && pending.Counters["UI8BL"]==1 && pending.Counters["UI8BH"]==0,"coin pouch");
                    Need(Trade(seq,npc,item)==(seq==255),"only report may reopen");
                }
                Yes(route.QuestComplete(Op(),66002,1002626,0),"rescue reward");
                route=Reload();
                No(route.QuestComplete(Op(),66002,1002626,0),"repeat rescue reward");
                Stage(route.QuestAccept(Op(),66003,1002627),1);
                Stage(route.QuestTalk(Op(),66003,1002629),2);
                foreach(var friend in friends)
                {
                    int i=friend-1002641;
                    var soil=route.QuestInteract(Op(),66003,2001237+i,3929266+i);
                    Stage(soil,friend==friends[2]?255:2);
                    route=Reload();
                    No(route.QuestInteract(Op(),66003,2001237+i,3929266+i),"repeat soil");
                }
                No(route.QuestComplete(Op(),66003,1002631,0),"soil trade required");
                Stage(route.QuestHandOver(Op(),66003,1002631),255);
                route=Reload();
                var soilHost=new QuestHost(route,_=>Op(),_=>{},_=>{}){CurrentTerritory=()=>134};
                var synced=Reply(soilHost.Sync());
                Need((int)synced["active"]!.AsArray().Single(x=>(int)x!["quest"]! ==66003)!["reportTradeConfirmed"]! ==1002631,
                    "missing soil receipt after reload");
                No(route.QuestHandOver(Op(),66003,1002631),"duplicate soil trade");
                Yes(route.QuestComplete(Op(),66003,1002631,4092),"soil report");
                route=Reload();
                No(route.QuestComplete(Op(),66003,1002631,0),"repeat soil reward");
                Need(new[]{66001,66002,66003}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"missing chain");
                Console.WriteLine($"PASS rescue and soil {job} {order}");
                const int tools=66004;
                Stage(route.QuestAccept(Op(),tools,1002631),1);
                Need(!route.QuestKill(Op(),419).Any(x=>x.Quest==tools),"unrelated kill");
                int[] pirates=order switch {
                    "agm"=>[418,418,418],"amg"=>[421,421,421],"gam"=>[421,418,421],
                    "gma"=>[418,421,418],"mag"=>[418,418,421],_=>[421,421,418]};
                for(int i=0;i<3;i++)
                {
                    No(route.QuestHandOver(Op(),tools,1002631),"early tools");
                    var kill=Op();
                    var credit=route.QuestKill(kill,pirates[i]).Single(x=>x.Quest==tools);
                    route.QuestKill(kill,pirates[i]);
                    route=Reload();
                    var journal=route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==tools);
                    Need(credit.Seq==journal.Seq && journal.Seq==(i==2?2:1),"tools advanced before three");
                    Need(journal.Counters.GetValueOrDefault("UI8AL")==(i==2?0:i+1)
                         && journal.Counters.GetValueOrDefault("UI8BH")==i+1,"tools AL/BH after kill "+(i+1));
                }
                Need(!route.QuestKill(Op(),418).Any(x=>x.Quest==tools),"surplus tools");
                bool Deliver(int amount=3,int item=2000348,int confirm=1,int zone=134)
                {
                    var host=new QuestHost(route,_=>Op(),_=>{},_=>{}){CurrentTerritory=()=>zone};
                    return (bool)Reply(host.Handle(new JsonObject{
                        ["type"]="quest-op",["ctx"]=4L,["op"]="hand-over",["questId"]=tools,["seq"]=2,
                        ["npc"]=1002631,["raw"]=new JsonArray(confirm,item,amount,0),
                        ["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000348})})!)["accepted"]!;
                }
                Need(!Deliver(2) && !Deliver(item:2000347) && !Deliver(confirm:0) && !Deliver(zone:135),"invalid tool trade");
                No(route.QuestComplete(Op(),tools,1002626,0),"report before delivery");
                Need(Deliver(),"deliver three tools");
                route=Reload();
                var reported=route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==tools);
                Need(reported.Seq==255 && reported.Counters.GetValueOrDefault("UI8BH")==0 && !Deliver(),"single debit");
                No(route.QuestComplete(Op(),tools,1002626,-1),"missing tool reward choice");
                Yes(route.QuestComplete(Op(),tools,1002626,variant?1751:2144),"farm tools report");
                route=Reload();
                No(route.QuestComplete(Op(),tools,1002626,0),"duplicate tools report");
                Console.WriteLine($"PASS tools {job} {order} level {route.GetQuestSnapshot(Op()).Level}");
                Need(routeTable.Find(66005)?.IsTrial==true,"missing QB29");
                int before29=route.GetQuestSnapshot(Op()).Level;
                if(before29<9)
                {
                    Need(route.QuestAccept(Op(),66005,1002626).Reason=="level","only level should block QB29");
                    // Synthetic field kills above give no combat XP. Do not grant quest prerequisites.
                    route.GrantCareerExperience(Op(),job,Enumerable.Range(before29,9-before29).Sum(RunService.CareerExperienceToNext));
                }
                Stage(route.QuestAccept(Op(),66005,1002626),1);
                Stage(route.QuestTalk(Op(),66005,1002633),2);
                Stage(route.QuestTalk(Op(),66005,1002645),3);
                Stage(route.QuestTalk(Op(),66005,1002646),4);
                route=Reload();
                Need(route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66005).Seq==4,"QB29 prompt after reload");
                Console.WriteLine($"PASS QB29 briefing {job} {order} xpAid={before29<9}");
                // Continue this same character. The field combat itself is exercised by ArrLimsaQB29.
                int zone29=134;
                var battle29=new QuestBattleInstanceHost(bindings,routeTable,route,_=>Op(),_=>{},new HashSet<string>())
                {
                    DutyOn=()=>true, SourceTerritory=()=>zone29,
                    EnterWorld=(def,story,comp)=>(null,new QuestBattleSpot(zone29,-34.8364,10.8796,-432.1203,-1.23))
                };
                var station29=new StationTrial(new(false,StationTrial.BattleInstance),routeTable,route,_=>Op(),_=>{}){Instance=battle29};
                var host29=new QuestHost(route,_=>Op(),_=>{},_=>{}){
                    LimsaBetrayalTrial=true,CurrentTerritory=()=>zone29,
                    StationBattleEnter=station29.BattleEnter,StationBattleCheck=station29.BattleCheck};
                bool Send29(string action,int actor=1002647) => (bool)Reply(host29.Handle(new JsonObject{
                    ["type"]="quest-op",["ctx"]=19L,["questId"]=66005,["op"]=action,["npc"]=actor,
                    ["questBattleId"]=29,["instance"]=3949674,["choice"]=-1})!)["accepted"]!;
                int Phase29()=>route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66005).Seq;
                foreach(var outcome in new[]{"stale","lost","timeout","abandoned","won"})
                {
                    Need(Send29("battle-check") && Phase29()==4 && battle29.TakePendingEnter()==null,"check only");
                    Need(Send29("battle-enter") && (int)Reply(battle29.TakePendingEnter()!)["territory"]! ==272,"enter 272");
                    if(outcome=="stale") Yes(route.QuestAbandon(Op(),66005),"abandon during QB29");
                    var result29=battle29.Result(outcome=="stale"?"won":outcome)!.Value;
                    bool won=outcome=="won";
                    var expected=outcome=="stale"?"lost":outcome;
                    Need((string)Reply(result29.State)["outcome"]! ==expected,"QB29 stale victory");
                    Need(result29.Quest.Count==(won?1:0) && result29.Quest.All(x=>x.Accepted && x.Entry is {Quest:66005,Seq:6}),
                        "QB29 exposes intermediate journal");
                    Need(battle29.Result("won")==null,"QB29 duplicate result");
                    var returned=Reply(battle29.Return()!);
                    Need((int)returned["returnTerritory"]! ==134 && (string)returned["outcome"]! ==expected
                        && (double)returned["rot"]! ==-1.23 && battle29.Return()==null,"QB29 return");
                    if(outcome=="stale")
                    {
                        Stage(route.QuestAccept(Op(),66005,1002626),1);
                        foreach(int n in new[]{1002633,1002645,1002646}) Yes(route.QuestTalk(Op(),66005,n),"restart briefing");
                        No(route.QuestTalk(Op(),66005,1002647),"no direct talk credit");
                        No(route.QuestBattleResult(Op(),66005,29,true),"no direct battle credit");
                    }
                    Need(Phase29()==(won?6:4),"QB29 journal");
                }
                route=Reload();
                Need(Phase29()==6,"QB29 persisted after battle");
                var cityHost=new QuestHost(route,_=>Op(),_=>{},_=>{}){LimsaBetrayalTrial=true,CurrentTerritory=()=>zone29};
                bool Debrief(int seq)=>(bool)Reply(cityHost.Handle(new JsonObject{["type"]="quest-op",["ctx"]=21L,
                    ["op"]="talk",["questId"]=66005,["npc"]=1002626,["seq"]=seq})!)["accepted"]!;
                Need(!Debrief(7) && Debrief(6) && !Debrief(6) && Phase29()==7,"no skipped debrief");
                Need(Debrief(7) && Phase29()==255,"QB29 instructions");
                bool Report29()=> (bool)Reply(cityHost.Handle(new JsonObject{["type"]="quest-op",["ctx"]=20L,
                    ["op"]="complete",["questId"]=66005,["npc"]=1000972,["choice"]=-1})!)["accepted"]!;
                Need(!Report29(),"must return to 128");
                zone29=128;
                Need(Report29() && !Report29(),"single city report");
                route=Reload();
                Need(route.GetQuestSnapshot(Op()).Completed.Contains(66005),"QB29 completion persisted");
                Console.WriteLine($"PASS QB29 return {job} {order} level {route.GetQuestSnapshot(Op()).Level}");
                No(route.QuestAccept(Op(),65933,1003239),"receiver cannot offer ladder");
                Stage(route.QuestAccept(Op(),65933,1000972),255);
                route=Reload();
                No(route.QuestComplete(Op(),65933,1000972,0),"wrong ladder receiver");
                No(route.QuestComplete(Op(),65933,1003239,-1),"ladder reward missing");
                Yes(route.QuestComplete(Op(),65933,1003239,variant?3318:3316),"ladder reward");
                route=Reload();
                No(route.QuestComplete(Op(),65933,1003239,0),"duplicate ladder reward");
                Need(route.GetQuestSnapshot(Op()).Completed.Contains(65933),"ladder persisted");
                Console.WriteLine($"PASS ladder {job} {order}");
                Stage(route.QuestAccept(Op(),65938,1003239),1);
                No(route.QuestEventEnemyKill(Op(),65938,3927183,961),"wrong enemy");
                No(route.QuestEventEnemyKill(Op(),65938,3927185,962),"wrong placement");
                int firstSlug=order[0]=='a'?3927183:3927184;
                int lastSlug=firstSlug==3927183?3927184:3927183;
                Need(route.QuestEventEnemies(Op(),65938).Select(x=>x.LevelRow).Order().SequenceEqual(new[]{3927183,3927184}),"two distinct placements");
                Stage(route.QuestEventEnemyKill(Op(),65938,firstSlug,962),1);
                route=Reload();
                Need(route.QuestEventEnemies(Op(),65938).Single().LevelRow==lastSlug,"remaining placement after reload");
                No(route.QuestEventEnemyKill(Op(),65938,firstSlug,962),"same placement twice");
                No(route.QuestHandOver(Op(),65938,1003244),"premature garden trade");
                Stage(route.QuestEventEnemyKill(Op(),65938,lastSlug,962),255);
                route=Reload();
                No(route.QuestEventEnemyKill(Op(),65938,3927183,962),"duplicate enemy");
                No(route.QuestComplete(Op(),65938,1003244,0),"trade required");
                No(route.QuestHandOver(Op(),65938,1003239),"wrong receiver");
                Stage(route.QuestHandOver(Op(),65938,1003244),255);
                route=Reload();
                var gardenHost=new QuestHost(route,_=>Op(),_=>{},_=>{}){CurrentTerritory=()=>138};
                var garden=Reply(gardenHost.Sync());
                Need((int)garden["active"]!.AsArray().Single(x=>(int)x!["quest"]! ==65938)!["reportTradeConfirmed"]! ==1003244,
                    "lost garden receipt");
                No(route.QuestHandOver(Op(),65938,1003244),"duplicate garden trade");
                Yes(route.QuestComplete(Op(),65938,1003244,3016),"garden report");
                route=Reload();
                No(route.QuestComplete(Op(),65938,1003244,3016),"duplicate garden report");
                Need(route.GetQuestSnapshot(Op()).Completed.Contains(65938),"garden persisted");
                Console.WriteLine($"PASS 65938 receipt {job} {order}");
                // Continue with the same character and no prerequisite grants. The death below is synthetic.
                int coast=138;
                var feet=new System.Numerics.Vector3(602.5024f,28.9768f,361.0436f);
                string[] actors=[];
                QuestHost ConnectLight()
                {
                    route=Reload();
                    actors=[];
                    var h=new QuestHost(route,_=>Op(),_=>{},_=>{}) {
                        StationEventEnemies=true,CurrentTerritory=()=>coast,FieldPosition=()=>feet};
                    h.AttachNest(root,()=>actors,lighthouse:true);
                    return h;
                }
                var beacon=ConnectLight();
                bool LightOp(string action,int seq,int npc=0,int obj=0,int site=0,int scene=0,JsonNode? choice=null)
                {
                    var m=new JsonObject {["type"]="quest-op",["questId"]=65939,["op"]=action,["seq"]=seq,
                        ["npc"]=npc,["eobj"]=obj,["instance"]=site,["scene"]=scene,["result"]=1};
                    if(choice!=null)m["choice"]=choice;
                    if(seq==2)m["eventItem"]=2000343;
                    if(seq==4)m["items"]=new JsonArray(new JsonObject {["eventItemId"]=2000344,["count"]=1});
                    return (bool)Reply(beacon.Handle(m) ?? throw new InvalidDataException("missing lighthouse reply "+action))["accepted"]!;
                }
                Need(LightOp("accept",0,1003245) && LightOp("talk",1,1003246),"lighthouse from 65938");
                beacon=ConnectLight();
                Need(LightOp("interact",2,0,2001260,3929792,2),"cage after reload");
                bool Ignite()=>LightOp("interact",3,0,2001261,3929797,9);
                Need(Ignite() && !Ignite(),"single fuse");
                beacon=ConnectLight();
                const string bombId="qq65939.3.3929855.1";
                Need(beacon.OnEnemyDefeated(963,"old",bombId).Count==0 && Ignite(),"reignite after reconnect");
                actors=[bombId];
                Need(beacon.OnEnemyDefeated(963,"new",bombId).Count==1,"lighthouse credit");
                beacon=ConnectLight();
                feet=new(443.2539f,14.6452f,452.8686f);
                Need(LightOp("hand-over",4,1003246,0,3921240,11),"lighthouse item after reload");
                beacon=ConnectLight();
                Need(!LightOp("hand-over",4,1003246,0,3921240,11) && LightOp("talk",5,1003245),"lighthouse debrief");
                coast=128;
                beacon=ConnectLight();
                bool FinishLight(JsonNode? pick)=>LightOp("complete",255,1001000,choice:pick);
                Need(!FinishLight(null) && !FinishLight("0") && !FinishLight(-1),"missing or malformed choice");
                Need(FinishLight(variant?2661:0) && !FinishLight(0),"single reward");
                route=Reload();
                Need(route.GetQuestSnapshot(Op()).Completed.Contains(65939),"lost lighthouse");
                No(route.QuestAccept(Op(),65948,1002238),"shipyard skip");
                Yes(route.QuestAccept(Op(),65942,1001000),"shipyard departure");
                Yes(route.QuestComplete(Op(),65942,1002238,0),"shipyard arrival");
                route=Reload();
                Yes(route.QuestAccept(Op(),65948,1002238),"shipwright");
                Yes(route.QuestComplete(Op(),65948,1002274,0),"shipwright report");
                route=Reload();
                Need(new[]{65939,65942,65948}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"lost shipyard");
                Console.WriteLine($"PASS 65939 through 65948 {job} {order}");
                Need(routeTable.Find(65951) is {ShipParts:true},"missing ship trial");
                Stage(route.QuestAccept(Op(),65951,1002274),1);
                Stage(route.QuestTalk(Op(),65951,1002456),2);
                coast=135;
                QuestHost ShipHost()
                {
                    route=Reload();
                    actors=[];
                    return new QuestHost(route,_=>Op(),_=>{},_=>{}) {
                        StationEventEnemies=true,ShipPartsTrial=true,CurrentTerritory=()=>coast,
                        FieldPosition=()=>feet,ShipPartActors=()=>actors};
                }
                var yard=ShipHost();
                bool ShipOp(JsonObject request)
                {
                    var answer=Reply(yard.Handle(request) ?? throw new InvalidDataException("no shipyard reply"));
                    bool ok=(bool)answer["accepted"]!;
                    if(ok && (string?)request["op"]=="hand-over")
                    {
                        var delivery=answer["entry"]!;
                        var vars=delivery["vars"]!.AsArray();
                        Need((int)answer["slot"]! == (int)delivery["slot"]! && (int)delivery["quest"]! ==65951 &&
                            (int)delivery["seq"]! ==255 && vars.Count==6 && (int)vars[1]! ==0 && (int)vars[2]! ==0 &&
                            !(bool)answer["cleared"]! && !(bool)answer["completeFlag"]! && answer["updated"]!.AsArray().Count==0,
                            "ship receipt shape");
                    }
                    return ok;
                }
                var parts=new (int site,int guard,System.Numerics.Vector3 spot)[]{
                    (3781818,3781826,new(-145.0947f,1.072f,709.1324f)),
                    (3781824,3781831,new(-185.6821f,-.1174f,694.6738f)),
                    (3781825,3781834,new(-168.8411f,1.9741f,659.327f))};
                foreach(char key in order)
                {
                    int index="agm".IndexOf(key);
                    var part=parts[index];
                    feet=part.spot;
                    bool Touch()=>ShipOp(new JsonObject {["type"]="quest-op",["questId"]=65951,
                        ["op"]="interact",["seq"]=2,["eobj"]=2000769+index,["instance"]=part.site});
                    Need(Touch(),"trigger guard "+key);
                    yard=ShipHost();
                    Need(route.QuestFieldSpawns(Op()).Single(x=>x.QuestId==65951).LayoutInstanceId==part.guard &&
                        !Touch(),"guard pending after reload");
                    string guardId=$"qq65951.2.{part.guard}.1";
                    Need(yard.OnEnemyDefeated(570,"absent"+key,guardId).Count==0,"absent guard");
                    actors=[guardId];
                    Need(yard.OnEnemyDefeated(570,"guard"+key,guardId).Count==1 &&
                        yard.OnEnemyDefeated(570,"duplicate"+key,guardId).Count==0,"single guard credit");
                    yard=ShipHost();
                    Need(!route.QuestFieldSpawns(Op()).Any(x=>x.QuestId==65951) && Touch() && !Touch(),"single pickup after reload");
                }
                feet=new(-94.865f,2.371f,734.303f);
                bool DeliverParts(bool cancel)=>ShipOp(new JsonObject {["type"]="quest-op",["questId"]=65951,
                    ["op"]="hand-over",["seq"]=3,["npc"]=1002456,["instance"]=3781814,["scene"]=21,
                    ["cancelled"]=cancel,["result"]=1,["items"]=new JsonArray(Enumerable.Range(2000222,3)
                        .Select(id=>new JsonObject {["eventItemId"]=id,["count"]=1}).ToArray())});
                Need(!DeliverParts(true),"cancel ship trade");
                yard=ShipHost();
                Need(DeliverParts(false) && !DeliverParts(false),"single ship trade");
                yard=ShipHost();
                Yes(route.QuestComplete(Op(),65951,1002238,0),"ship reward");
                Stage(route.QuestAccept(Op(),65949,1002238),1);
                No(route.QuestTalk(Op(),65949,1002240),"out of order");
                Stage(route.QuestTalk(Op(),65949,1002237),2);
                Stage(route.QuestTalk(Op(),65949,1002240),3);
                Stage(route.QuestTalk(Op(),65949,1002463),255);
                yard=ShipHost();
                bool ShipReward(JsonNode? pick)
                {
                    var req=new JsonObject {["type"]="quest-op",["questId"]=65949,["op"]="complete",["npc"]=1002237,["seq"]=255};
                    if(pick!=null)req["choice"]=pick;
                    return ShipOp(req);
                }
                Need(!ShipReward(null) && !ShipReward("0") && !ShipReward(4),"no implicit shipyard choice");
                Need(ShipReward(variant?2146:0) && !ShipReward(0),"single shipyard reward");
                route=Reload();
                Need(new[]{65951,65949}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"lost ship parts route");
                Console.WriteLine($"PASS 65951 through 65949 {job} {order}");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"coast-"+token),
                    [65950,66080],_=>{}),original);
                route=Reload();
                Need(routeTable.Find(65950)?.IsTrial==true && routeTable.Find(66080)?.IsTrial==true,"coast trials");
                int before24=route.GetQuestSnapshot(Op()).Level;
                if(before24<14)
                {
                    Need(route.QuestAccept(Op(),65950,1002237).Reason=="level","only level blocks shipyard");
                    route.GrantCareerExperience(Op(),job,Enumerable.Range(before24,14-before24).Sum(RunService.CareerExperienceToNext));
                }
                var coastBindings=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
                void Brief24()
                {
                    Stage(route.QuestAccept(Op(),65950,1002237),1);
                    int first=order[0]=='a'?1002229:1002240;
                    Stage(route.QuestTalk(Op(),65950,first),1);
                    route=Reload();
                    No(route.QuestTalk(Op(),65950,first),"repeat guard");
                    Stage(route.QuestTalk(Op(),65950,first==1002229?1002240:1002229),2);
                    Stage(route.QuestTalk(Op(),65950,1002651),3);
                    route=Reload();
                }
                void Brief36()
                {
                    Stage(route.QuestAccept(Op(),66080,1000972),1);
                    route=Reload();
                    var letter=new QuestHost(route,_=>Op(),_=>{}){CurrentTerritory=()=>128};
                    bool Deliver(bool cancel)=> (bool)Reply(letter.Handle(new JsonObject {
                        ["type"]="quest-op",["op"]="hand-over",["questId"]=66080,["npc"]=1003282,
                        ["seq"]=1,["scene"]=2,["result"]=1,["cancelled"]=cancel,["instance"]=4102426,
                        ["items"]=new JsonArray(new JsonObject {["eventItemId"]=2000519,["count"]=1})})
                        ?? throw new InvalidDataException("missing letter result"))["accepted"]!;
                    Need(!Deliver(true) && Deliver(false) && !Deliver(false),"letter retry");
                    route=Reload();
                }
                void CoastalBattle(int quest,int qb,int actor,int site,int zone,int area,int stage,int next,Action brief)
                {
                    brief();
                    No(route.QuestBattleResult(Op(),quest,qb,true),"generic victory");
                    No(route.LimsaInstanceVictory(Op(),quest,qb,zone,area,actor,site+1),"wrong victory site");
                    No(route.LimsaInstanceVictory(Op(),quest,qb,zone+1,area,actor,site),"wrong victory zone");
                    foreach(var outcome in new[]{"lost","timeout","abandoned","stale","won"})
                    {
                        var h=new QuestBattleInstanceHost(coastBindings,routeTable,route,_=>Op(),_=>{},new HashSet<string>())
                        {
                            DutyOn=()=>true,SourceTerritory=()=>zone,
                            WavesOf=n=>QuestBattleInstanceHost.FileWaves(Path.Combine(root,"data/original-client/quest-battles"),n),
                            EnterWorld=(def,story,comp)=>(null,new QuestBattleSpot(zone,1,2,3,-0.25))
                        };
                        var gate=new StationTrial(new(false,StationTrial.BattleInstance),routeTable,route,_=>Op(),_=>{}){Instance=h};
                        Yes(gate.BattleEnter(quest,qb,actor,0,site),"coast enter "+qb);
                        Need(h.TakePendingEnter()!=null,"coast pending");
                        if(outcome=="stale") Yes(route.QuestAbandon(Op(),quest),"abandon quest in battle");
                        var result=h.Result(outcome=="stale"?"won":outcome)!.Value;
                        var expected=outcome=="stale"?"lost":outcome;
                        Need((string)Reply(result.State)["outcome"]! ==expected &&
                            result.Quest.Count==(outcome=="won"?1:0) &&
                            result.Quest.All(x=>x.Accepted && x.Entry?.Seq==next),"coast outcome "+qb+" "+outcome);
                        var back=Reply(h.Return()!);
                        Need((int)back["returnTerritory"]! ==zone && (string)back["outcome"]! ==expected &&
                            h.Return()==null && h.Result("won")==null,"coast return once");
                        route=Reload();
                        if(outcome=="stale")brief();
                        Need(route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==quest).Seq==(outcome=="won"?next:stage),
                            "coast journal after reload");
                    }
                }
                CoastalBattle(65950,24,1002237,3766655,135,249,3,4,Brief24);
                Stage(route.QuestTalk(Op(),65950,1002238),255);
                Need(route.QuestComplete(Op(),65950,1002237,-1).Reward is {Gil:212},"shipyard payment");
                route=Reload();
                Yes(route.QuestAccept(Op(),66225,1002237),"tattoo");
                No(route.QuestComplete(Op(),66225,1002237,-1),"wrong tattoo receiver");
                No(route.QuestComplete(Op(),66225,1000972,-1),"tattoo letter required");
                Stage(route.QuestHandOver(Op(),66225,1000972),255);
                route=Reload();
                void CheckReceipt(int id)
                {
                    var sync=Reply(new QuestHost(route,_=>Op(),_=>{}){CurrentTerritory=()=>128}.Sync());
                    Need((int)sync["active"]!.AsArray().Single(x=>(int)x!["quest"]! ==id)!["reportTradeConfirmed"]! ==1000972,
                        "lost handover receipt "+id);
                }
                CheckReceipt(66225);
                var tattoo=route.QuestComplete(Op(),66225,1000972,-1);
                Yes(tattoo,"tattoo payment");
                Need(tattoo.Reward is {Gil:239},"tattoo gil "+tattoo.Reward?.Gil);
                route=Reload();
                CoastalBattle(66080,36,1003283,4102420,138,280,2,255,Brief36);
                Need(route.QuestComplete(Op(),66080,1003282,-1).Reward is {Gil:220},"swiftperch payment");
                route=Reload();
                Yes(route.QuestAccept(Op(),66226,1003282),"invitation");
                Yes(route.QuestTalk(Op(),66226,1000972),"invitation talk");
                Yes(route.QuestTalk(Op(),66226,1003355),"outfitter");
                No(route.QuestComplete(Op(),66226,1000972,-1),"invitation trade required");
                Stage(route.QuestHandOver(Op(),66226,1000972),255);
                route=Reload();
                CheckReceipt(66226);
                var shoes=route.QuestComplete(Op(),66226,1000972,-1);
                Yes(shoes,"invitation payment");
                Need(shoes.Reward is {Gil:230} && shoes.Reward.Items.Contains(new QuestRewardItemDef(3760,1)),"shoes");
                route=Reload();
                Need(new[]{65950,66225,66080,66226}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"lost coastal progress");
                Console.WriteLine($"PASS 65950 through 66226 {job} {order} before24={before24}");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"envoy-"+token),
                    [66081,66082],_=>{}),original);
                route=Reload();
                int town=128;
                JsonObject Visit(int id,string action,int npc,int seq,int? pick=null)
                {
                    var h=new QuestHost(route,_=>Op(),_=>{}){CurrentTerritory=()=>town};
                    var request=new JsonObject {["type"]="quest-op",["questId"]=id,["op"]=action,["npc"]=npc,["seq"]=seq};
                    if(pick.HasValue)request["choice"]=pick.Value;
                    return Reply(h.Handle(request) ?? throw new InvalidDataException("missing visit reply"));
                }
                bool VisitOk(int id,string action,int npc,int seq,int? pick=null)=>(bool)Visit(id,action,npc,seq,pick)["accepted"]!;
                SlotChange Boots()=>route.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==3760);
                var bagSlot=Boots();
                Need(bagSlot.Container!=1000 && bagSlot.Quantity==1,"reward boots in bag");
                Need(VisitOk(66081,"accept",1000972,0),"dinner offer");
                town=129;
                bool Guide()=>VisitOk(66081,"talk",1001029,1);
                Need(!Guide(),"bag admission");
                void Wear(bool equip)
                {
                    var src=Boots();
                    var swap=route.InventoryOperate(Op(),new InventoryRequest("exchange",src.Container,src.Slot,
                        SrcItem:3760,DstContainer:equip?1000:bagSlot.Container,DstSlot:equip?7:bagSlot.Slot));
                    Need(swap.Result.Accepted,"boots exchange "+swap.Result.Reason);
                }
                Wear(true);
                Wear(false);
                Need(!Guide(),"removed boots");
                Wear(true);
                route=Reload();
                Need(Boots() is {Container:1000,Slot:7} && Guide() && !Guide(),"dinner after reload");
                route=Reload();
                Need(!VisitOk(66081,"complete",1002694,255,-1),"remote banquet reward");
                town=198;
                var dinner=Visit(66081,"complete",1002694,255,-1);
                Need((int?)dinner["reward"]?["gil"]==319,"banquet reward "+dinner["reason"]);
                route=Reload();
                Need(Boots().Container==1000 && !VisitOk(66081,"complete",1002694,255,-1),"dinner persisted");
                RunService.EnvoyArrival? arrival=null;
                void AttachArrival()=>route.AttachEnvoyArrivals((_,_)=>arrival,true);
                AttachArrival();
                Need(VisitOk(66082,"accept",1002694,0),"envoy offer");
                Stage(route.QuestTalk(Op(),66082,1000972),2);
                Stage(route.QuestTalk(Op(),66082,1002695),3);
                // Arrival receipts are simulated here. ArrLimsaEnvoy separately checks the map and gangplanks.
                void Board(int seq,TownLocation dest)
                {
                    var leg=RunService.EnvoyLeg(66082,seq)!;
                    var progress=route.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[66082];
                    No(route.QuestEnvoyArrival(Op(),66082),"no travel proof");
                    arrival=new("test-owner","test-character",progress.EnvoyAcceptance!,leg,true);
                    No(route.QuestEnvoyArrival(Op(),66082),"no saved arrival");
                    Need(route.SaveTownLocation("test-owner","test-character",dest),"save arrival");
                    Stage(route.QuestEnvoyArrival(Op(),66082),seq+1);
                    route=Reload();
                    AttachArrival();
                    No(route.QuestEnvoyArrival(Op(),66082),"duplicate flight");
                    arrival=null;
                }
                Board(3,new TownLocation(132,35.113,-19,104.571,3.133));
                Stage(route.QuestTalk(Op(),66082,1002830),5);
                Stage(route.QuestHandOver(Op(),66082,1000460),6);
                route=Reload();
                AttachArrival();
                Stage(route.QuestTalk(Op(),66082,1000106),7);
                Board(7,new TownLocation(130,-17.537,83,3.712,1.71808));
                Stage(route.QuestTalk(Op(),66082,1004336),255);
                No(route.QuestComplete(Op(),66082,1001821,-1),"second letter required");
                Stage(route.QuestHandOver(Op(),66082,1001821),255);
                route=Reload();
                AttachArrival();
                Need(route.QuestComplete(Op(),66082,1001821,-1).Reward is {Gil:286},"envoy reward");
                route=Reload();
                Stage(route.QuestAccept(Op(),66210,1001821),255);
                var travel=TravelCatalog.Load(Path.Combine(root,"data/original-client/travel"));
                route.AttachTravel(travel);
                long wallet=route.TravelSync(Op()).Gil;
                var ticket=Op();
                for(int attempt=0;attempt<2;attempt++)
                    Need(route.CityFlight(ticket,131102,4077455,new TownLocation(130,-23.591,83.2,-2.275,0),true)
                        is {Accepted:true,Territory:128,Fee:120},"return ticket");
                route=Reload();
                route.AttachTravel(travel);
                Need(route.TravelSync(Op()).Gil==wallet-120 && route.TravelSync(Op()).Territory==128,"single fare");
                town=128;
                Need(!VisitOk(66210,"complete",1000972,255) && VisitOk(66210,"complete",1000972,255,variant?0:5824),
                    "explicit sea work reward");
                route=Reload();
                Need(new[]{66081,66082,66210}.All(route.GetQuestSnapshot(Op()).Completed.Contains) &&
                    !VisitOk(66210,"complete",1000972,255,0),"lost convergence");
                Console.WriteLine($"PASS 66081 through 66210 {job} {order}");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"caves-"+token),
                    [65781,66213,66196],_=>{}),original);
                route=Reload();
                var openingDuties=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,
                    sastashaTrial:true,tamTaraTrial:true,copperbellTrial:true);
                long dutyClock=0;
                void Cave(int id,int cfc,int city,int outside,int issuer,int desk,int report,int required,
                    params (int zone,int actor,int site,int scene)[] meetings)
                {
                    var duty=openingDuties.Duties[cfc];
                    var final=duty.Bosses.Single(b=>b.Role=="final");
                    var location=final.RequiredSpawn!.Value;
                    int natural=route.GetQuestSnapshot(Op()).Level;
                    if(natural<required)
                    {
                        Need(route.QuestAccept(Op(),id,issuer).Reason=="level","unexpected duty blocker "+id);
                        route.GrantCareerExperience(Op(),job,Enumerable.Range(natural,required-natural).Sum(RunService.CareerExperienceToNext));
                    }
                    town=city;
                    var dh=new DutyHost(openingDuties,route,_=>Op(),_=>{},()=>{
                        var snap=route.GetQuestSnapshot(Op());
                        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),(town,2.5,3.5,-4.5,1.5));
                    });
                    var qh=new QuestHost(route,_=>Op(),_=>{}){CurrentTerritory=()=>town};
                    JsonObject SendDuty(string action,string? answer=null)=>Reply(dh.Handle(new JsonObject
                        {["type"]="duty-op",["op"]=action,["cfc"]=cfc,["answer"]=answer},++dutyClock)!);
                    void SceneDuty(string action,int seq,int npc,int site,int scene)
                    {
                        var rep=Reply(qh.Handle(new JsonObject {["type"]="quest-op",["op"]=action,["seq"]=seq,
                            ["questId"]=id,["npc"]=npc,["instance"]=site,["scene"]=scene,["choice"]=-1})!);
                        Need((bool)rep["accepted"]!,$"{id} {action} {seq} {rep["reason"]}");
                    }
                    SceneDuty("accept",0,issuer,desk,0);
                    int waiting=1;
                    foreach(var meeting in meetings)
                    {
                        town=meeting.zone;
                        Need((string?)SendDuty("register")["reason"]=="duty-locked","premature registration");
                        SceneDuty("talk",waiting++,meeting.actor,meeting.site,meeting.scene);
                    }
                    int Journal()=>route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
                    No(route.QuestDutyCleared(Op(),cfc),"bare duty result");
                    void StartDuty()
                    {
                        Need((string?)SendDuty("register")["action"]=="ready","duty ready "+id);
                        var begin=SendDuty("commence");
                        Need((int)begin["territory"]! ==duty.Territory && begin["party"]!.AsArray().Count==4,"entry "+id);
                    }
                    StartDuty();
                    Need((int)SendDuty("abandon")["returnTerritory"]! ==outside && Journal()==waiting,"abandoned duty");
                    StartDuty();
                    No(route.QuestDutyCleared(Op(),cfc,dh.Active),"entered only");
                    // Synthetic death receipt. Separate ArrSastasha, ArrTamTara and ArrCopperbell run field combat.
                    var reward=dh.OnInstanceDefeat(duty.Territory,final.BNpcNameId,false,++dutyClock,location.Instance,location.Base);
                    Need(reward!=null && (string?)Reply(reward)["action"]=="award","missing award "+id);
                    bool ApplyDuty()=> (bool)Reply(qh.OnDutyAward(cfc,dh.Active)!)["accepted"]!;
                    Need(ApplyDuty() && !ApplyDuty() && Journal()==(cfc==3?4:255),"award once "+id);
                    Need((int)SendDuty("leave")["returnTerritory"]! ==outside && dh.Active==null,"return "+id);
                    route=Reload();
                    town=city;
                    if(cfc==3)
                    {
                        No(route.QuestComplete(Op(),id,issuer,-1),"QB44 still required");
                        var follow=new QuestBattleInstanceHost(coastBindings,routeTable,route,_=>Op(),_=>{},new HashSet<string>()){
                            DutyOn=()=>true, SourceTerritory=()=>town,
                            EnterWorld=(_,_,_)=>(null,new QuestBattleSpot(130,23.117,6.973,-86.504,0))};
                        var station=new StationTrial(new(false,StationTrial.BattleInstance),routeTable,route,_=>Op(),_=>{}){Instance=follow};
                        Yes(station.BattleEnter(id,44,1004621,0,4088929),"QB44 enter");
                        Need(follow.TakePendingEnter()!=null && follow.Result("won")!.Value.Quest.Single().Accepted &&
                            follow.Return()!=null && Journal()==255,"QB44 win");
                    }
                    qh=new QuestHost(route,_=>Op(),_=>{}){CurrentTerritory=()=>town};
                    SceneDuty("complete",255,issuer,desk,report);
                    route=Reload();
                    Need(route.GetQuestSnapshot(Op()).Completed.Contains(id),"duty report persisted");
                    Console.WriteLine($"PASS duty {id} {job} {order} levelBefore={natural} required={required}");
                }
                void NextCity(int quest,int issuer,int receiver,int flight,int desk,TownLocation from,int dest)
                {
                    Yes(route.QuestAccept(Op(),quest,issuer),"city offer "+quest);
                    route.AttachTravel(travel);
                    long startGil=route.TravelSync(Op()).Gil;
                    var buy=Op();
                    for(int retry=0;retry<2;retry++)
                    {
                        var result=route.CityFlight(buy,flight,desk,from,true);
                        Need(result.Accepted && result.Territory==dest && result.Fee==120,"city flight "+quest);
                    }
                    Need(route.TravelSync(Op()).Gil==startGil-120,"fare once "+quest);
                    Yes(route.QuestComplete(Op(),quest,receiver,-1),"city receiver "+quest);
                    route=Reload();
                }
                Cave(65781,4,128,138,1000972,1673081,21,15,(129,1003621,4203677,2),(138,1017075,6238941,3),(138,1004472,4082815,5));
                NextCity(66212,1000972,1000100,131106,4081477,new TownLocation(128,-25.925,92.002,-3.677,0),132);
                Cave(66213,2,132,148,1000100,1140490,14,16,(148,1004612,4084697,2));
                NextCity(66214,1000100,1001353,131103,1141020,new TownLocation(132,29.038,-19.028,105.486,0),130);
                Cave(66196,3,130,140,1001353,3146810,13,17,(130,1004621,4088929,2),(140,1002285,3921235,3));
                Need(new[]{65781,66212,66213,66214,66196}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"opening dungeons persisted");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"camp-"+token),
                    [66154,66156,66157,66158,66110],_=>{}),original);
                route=Reload();
                Stage(route.QuestAccept(Op(),66045,1001353),1);
                Stage(route.QuestTalk(Op(),66045,1004603),255);
                route=Reload();
                town=212;
                No(route.QuestAccept(Op(),66046,1003783),"camp before Scions");
                Need(!VisitOk(66045,"complete",1005012,255),"Scions missing choice");
                var scion=Visit(66045,"complete",1005012,255,variant?0:3552);
                Need((bool)scion["accepted"]!,"Scions report "+scion["reason"]);
                route=Reload();
                Stage(route.QuestAccept(Op(),66046,1003783),1);
                No(route.QuestTalk(Op(),66046,1005119),"reminder cannot count as briefing");
                Stage(route.QuestTalk(Op(),66046,1005015),255);
                route=Reload();
                town=145;
                Need(VisitOk(66046,"complete",1003929,255),"camp arrival");
                var desk54=new System.Numerics.Vector3(-378.6526f,-55.7717f,106.7979f);
                System.Numerics.Vector3[] sites54=[new(-341.8008f,-37.6058f,243.4504f),
                    new(-335.1472f,-37.2144f,242.2197f),new(-335.7137f,-37.3806f,245.3222f)];
                feet=desk54;
                QuestHost CampHost()
                {
                    route=Reload();
                    return new QuestHost(route,_=>Op(),_=>{},_=>{}){CurrentTerritory=()=>town,
                        RecoveryTrial=true,BurialTrial=true,CampRescueTrial=true,LeafletTrial=true,
                        StationEventEnemies=true,FieldPosition=()=>feet,OreActors=()=>actors};
                }
                var camp=CampHost();
                bool Inspect(string action,int stage,int actor,int site,int scene,int amount=3)
                {
                    var req=new JsonObject {["type"]="quest-op",["questId"]=66154,["op"]=action,["seq"]=stage,
                        ["npc"]=actor,["instance"]=site,["scene"]=scene,["choice"]=-1};
                    if(action=="hand-over")
                    {
                        req["raw"]=new JsonArray(1);
                        req["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000399,["count"]=amount});
                    }
                    var reply54=Reply(camp.Handle(req)!);
                    return (bool)reply54["accepted"]!;
                }
                Need(Inspect("accept",0,1003929,3967311,0),"recovery offer");
                No(route.QuestAccept(Op(),66155,1003929),"letter before recovery");
                actors=["qq66154.1.4100865.1","qq66154.1.4100866.1"];
                foreach(var mob in actors)
                {
                    camp.OnEnemyDefeated(1177,"camp"+mob,mob);
                    camp=CampHost();
                }
                Need(!route.QuestFieldSpawns(Op()).Any(x=>x.QuestId==66154) &&
                    route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66154).Seq==1,"defeat alone cannot recover");
                foreach(var key in order)
                {
                    int i="agm".IndexOf(key);
                    feet=sites54[i];
                    bool Take()=>Inspect("talk",1,1003942+i,3975199+i,0);
                    Need(Take(),"inspect site "+i);
                    camp=CampHost();
                    Need(!Take(),"duplicate site "+i);
                }
                feet=desk54;
                bool Submit(int n)=>Inspect("hand-over",255,1003929,3967311,19,n);
                bool Claim()=>Inspect("complete",255,1003929,3967311,20);
                Need(!Claim() && !Submit(2) && Submit(3),"three required");
                camp=CampHost();
                Need(!Submit(3) && Claim() && !Claim(),"recovery claim once");
                route=Reload();
                Stage(route.QuestAccept(Op(),66155,1003929),1);
                Stage(route.QuestHandOver(Op(),66155,1003964),2);
                int interviews=0;
                foreach(var key in order)
                {
                    int target=1003965+"agm".IndexOf(key);
                    Stage(route.QuestTalk(Op(),66155,target),++interviews==3?3:2);
                    route=Reload();
                    No(route.QuestTalk(Op(),66155,target),"duplicate interview");
                }
                Stage(route.QuestTalk(Op(),66155,1003964),255);
                Need(!VisitOk(66155,"complete",1003929,255) && VisitOk(66155,"complete",1003929,255,variant?2697:0),
                    "explicit interview reward");
                route=Reload();
                Need(new[]{66045,66046,66154,66155}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"camp persistence");
                Console.WriteLine($"PASS 66045 through 66155 {job} {order}");
                actors=[];
                camp=CampHost();
                JsonNode? campDrop=null;
                bool CampOp(int id,string action,int seq,int npc,int site,int scene,int obj=0,int used=0,int choice=-1)
                {
                    var req=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=action,["seq"]=seq,
                        ["npc"]=npc,["instance"]=site,["eobj"]=obj,["eventItem"]=used,["result"]=1,["choice"]=choice};
                    if(action=="range") req["levelRow"]=site;
                    else req["scene"]=scene;
                    if(action=="hand-over")
                    {
                        req["raw"]=new JsonArray(1);
                        req["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000390,["count"]=1});
                    }
                    var answer=Reply(camp.Handle(req)!);
                    campDrop=answer["reward"];
                    return (bool)answer["accepted"]!;
                }
                void CheckCamp(int id,int seq,string counter,int count)
                {
                    camp=CampHost();
                    var current=route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
                    Need(current.Seq==seq && current.Counters.GetValueOrDefault(counter)==count,$"camp reload {id}/{seq}/{counter}");
                }
                void CampReport(int id,int scene,int[] items)
                {
                    feet=desk54;
                    int selected="agm".IndexOf(order[0]);
                    bool Reward()=>CampOp(id,"complete",255,1003929,3967311,scene,choice:selected);
                    camp=CampHost();
                    int expected=items[selected];
                    int quantity=(id,selected) switch {(66156,2)=>5,(66157,2)=>4,_=>1};
                    int InBag()=>route.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==expected).Sum(x=>x.Quantity);
                    int beforeItems=InBag();
                    long beforeGil=route.GetInventorySnapshot(Op()).Gil;
                    long gil=routeTable.Find(id)!.Rewards.Gil;
                    Need(Reward() && (int?)campDrop?["items"]?[0]?["item"]==expected &&
                        (int?)campDrop?["items"]?[0]?["qty"]==quantity && (long?)campDrop?["gil"]==gil,"camp choice "+id);
                    camp=CampHost();
                    bool PaidOnce()=>InBag()==beforeItems+quantity && route.GetInventorySnapshot(Op()).Gil==beforeGil+gil;
                    Need(PaidOnce(),"camp saved payout "+id);
                    Need(!Reward() && route.GetQuestSnapshot(Op()).Completed.Contains(id),"camp duplicate "+id);
                    camp=CampHost();
                    Need(PaidOnce(),"camp duplicate payout "+id);
                }
                bool OfferCamp(int id)=>CampOp(id,"accept",0,1003929,3967311,0);
                Need(!OfferCamp(66157) && OfferCamp(66156),"burial prerequisite");
                feet=new(-522.209f,-17.075f,18.997f);
                Need(CampOp(66156,"talk",1,1005136,4175947,1),"burial briefing");
                CheckCamp(66156,2,"UI8BH",1);
                feet=new(-541.161f,-5.257f,46.112f);
                bool Cover()=>CampOp(66156,"interact",3,0,4101646,5,2001658);
                bool Place()=>CampOp(66156,"interact",2,0,4101645,2,2001657,2000517);
                Need(!Cover() && Place(),"burial first object");
                CheckCamp(66156,3,"UI8BH",0);
                Need(!Place() && Cover(),"burial second object");
                CheckCamp(66156,4,"UI8BH",0);
                feet=new(-522.209f,-17.075f,18.997f);
                Need(CampOp(66156,"talk",4,1005136,4175947,9),"keeper return");
                feet=new(-504.936f,-16.22f,-3.689f);
                Need(CampOp(66156,"talk",5,1003969,4101683,12),"burial witness");
                CampReport(66156,16,[3039,27666,5825]);

                Need(!OfferCamp(66158) && OfferCamp(66157),"rescue prerequisite");
                feet=new(-549.023f,4.788f,-266.744f);
                Need(CampOp(66157,"talk",1,1003976,4102003,2),"rescue briefing");
                feet=new(-420.41f,-.344f,-278.061f);
                Need(CampOp(66157,"range",2,0,4102016,0),"ambush trigger");
                actors=["qq66157.2.4102012.1","qq66157.2.4102013.1"];
                feet=new(-418.541f,-.188f,-280.379f);
                bool Rescue()=>CampOp(66157,"talk",2,1003975,4102002,9);
                int firstMob=order[1]<order[2]?0:1;
                for(int n=0;n<2;n++)
                {
                    int i=firstMob^n;
                    Need(!Rescue(),"early rescue");
                    Need(camp.OnEnemyDefeated(1218+i,"camp57"+i,actors[i]).Count==1,"ambush credit");
                    CheckCamp(66157,2,"UI8BL",n+1);
                    Need(!camp.OnEnemyDefeated(1218+i,"camp57"+i,actors[i]).Any(),"duplicate ambush credit");
                }
                actors=[];
                Need(Rescue() && !Rescue(),"rescue once");
                CampReport(66157,17,[3332,3334,5824]);

                Need(OfferCamp(66158),"leaflet offer");
                feet=new(-200.252f,-28.349f,324.785f);
                Need(CampOp(66158,"talk",1,1003977,4102113,1),"leaflet briefing");
                feet=new(-95.1524f,-27.0087f,274.0132f);
                Need(CampOp(66158,"interact",2,0,3975264,2,2001410),"collect paper");
                CheckCamp(66158,3,"UI8BH",1);
                feet=new(-200.252f,-28.349f,324.785f);
                bool ShowPaper()=>CampOp(66158,"hand-over",3,1003977,4102113,6);
                Need(ShowPaper(),"show paper");
                CheckCamp(66158,4,"UI8BH",1);
                Need(!ShowPaper(),"duplicate paper");
                feet=new(-444.709f,-55.548f,92.097f);
                Need(CampOp(66158,"hand-over",4,1004323,4102116,8),"pass paper");
                CheckCamp(66158,5,"UI8BH",0);
                feet=new(-442.674f,-55.711f,90.944f);
                Need(CampOp(66158,"talk",5,1003978,4102115,13),"paper debrief");
                CampReport(66158,17,[3784,3788,5825]);
                Need(new[]{66155,66156,66157,66158}.All(route.GetQuestSnapshot(Op()).Completed.Contains),"saved camp chain");
                Console.WriteLine($"PASS 66156 through 66158 {job} {order} first={firstMob}");
                CampReplay.DisguiseRun(job,sample,Reload,Op);
                CampReplay.ExchangeRun(job,sample,Reload,Op,root,campMaps.Value);
                route=Reload();
                Need(new[]{66155,66156,66157,66158,66110,65808}.All(route.GetQuestSnapshot(Op()).Completed.Contains),
                    "saved disguise and exchange "+job+" "+order);
                Console.WriteLine($"PASS 66110 through 65808 {job} {order}");
                // Use the same journal with the next trial enabled. Do not grant levels or prerequisites.
                Environment.SetEnvironmentVariable("OF_QB45","1");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"next-"+token),
                    [66154,66156,66157,66158,66110,65879],_=>{}),original);
                route=Reload();
                var nextTrial=routeTable.Find(65879) ?? throw new InvalidDataException("65879 trial unavailable");
                var savedCamp=route.GetQuestSnapshot(Op());
                Need(nextTrial.Previous.All(savedCamp.Completed.Contains) && !savedCamp.Active.Any(x=>x.Quest==65879),
                    "65879 missing predecessor or already active");
                int entryLevel=savedCamp.Level;
                town=212;
                feet=new(39.3147f,1.2148f,.823f);
                JsonObject TrialStep(string action,int stage,int npc,int site,int scene,bool cancel=false)
                {
                    var bridge=new QuestHost(route,_=>Op(),_=>{}){IfritTrial=true,CurrentTerritory=()=>town,FieldPosition=()=>feet};
                    return Reply(bridge.Handle(new JsonObject{["type"]="quest-op",["questId"]=65879,["seq"]=stage,
                        ["op"]=action,["npc"]=npc,["instance"]=site,["scene"]=scene,["cancelled"]=cancel,["choice"]=-1})!);
                }
                JsonObject OfferTrial(bool cancel)=>TrialStep("accept",0,1005116,4170055,0,cancel);
                Need(!(bool)OfferTrial(true)["accepted"]!,"cancelled trial");
                var offered=OfferTrial(false);
                route=Reload();
                var admitted=(bool)offered["accepted"]!;
                if(entryLevel<nextTrial.Level)
                {
                    Need(!admitted && (string?)offered["reason"]=="level" &&
                        !route.GetQuestSnapshot(Op()).Active.Any(x=>x.Quest==65879),"unexpected trial blocker "+offered);
                }
                else
                {
                    Need(admitted && !((bool)OfferTrial(false)["accepted"]!) &&
                        route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65879).Seq==1,"trial acceptance "+offered);
                    feet=new(-360.8301f,-55.375f,145.4948f);
                    bool Brief()=> (bool)TrialStep("talk",1,1004584,4163974,2)["accepted"]!;
                    Need(!Brief(),"briefing wrong territory");
                    town=145;
                    Need(Brief(),"trial briefing");
                    route=Reload();
                    Need(!Brief() && route.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65879).Seq==2,"briefing persisted");
                    No(route.QuestBattleResult(Op(),65879,45,true),"unsourced result");
                    No(route.QuestDutyCleared(Op(),56),"premature clear");
                }
                var verified=Reload().GetQuestSnapshot(Op());
                int savedSeq=verified.Active.SingleOrDefault(x=>x.Quest==65879)?.Seq ?? 0;
                Need(savedSeq==(admitted?2:0) && verified.Completed.Order().SequenceEqual(savedCamp.Completed.Order()),
                    "65879 checkpoint drift");
                continuation=new {lastCompleted=65808,quest=65879,entryLevel,required=nextTrial.Level,admitted,
                    reason=(string?)offered["reason"],savedSeq};
                Console.WriteLine($"CHECK 65879 {job} {order} "+JsonSerializer.Serialize(continuation));
                Need(admitted && savedSeq==2,$"65879 route stopped {job}/{order} level={entryLevel} required={nextTrial.Level}");
#if ARR_COMBINED
                string EquipmentState(RunService service)
                {
                    var career=service.GetCharacter("test-owner","test-character").Career;
                    var worn=service.GetInventorySnapshot(Op()).Slots.Where(x=>x.Container==InvContainers.Equipped)
                        .OrderBy(x=>x.Slot).Select(x=>new {x.Slot,x.ItemId,x.Quantity,x.Hq}).ToArray();
                    Need(worn.Length>0,"missing client equipment");
                    return JsonSerializer.Serialize(new {career.Equipment,career.OwnedEquipment,worn});
                }
                var gearBefore=EquipmentState(Reload());
                Progress("trial");
                continueTrial(job,routeTable,Reload);
                var savedTrial=Reload();
                var afterTrial=savedTrial.GetQuestSnapshot(Op());
                bool equipmentPreserved=EquipmentState(savedTrial)==gearBefore;
                Need(equipmentPreserved,"unexpected equipment change during trial "+job+"/"+order);
                Need(afterTrial.Completed.Order().SequenceEqual(savedCamp.Completed.Append(65879).Order()) &&
                    !afterTrial.Active.Any(x=>x.Quest==65879),"unexpected journal change after trial");
                continuation=new {lastCompleted=65879,entryLevel,required=nextTrial.Level,admitted,savedSeq,
                    afterLevel=afterTrial.Level,equipmentPreserved};
                Console.WriteLine($"PASS continuous 65879 {job} {order} entry={entryLevel} after={afterTrial.Level} gear={equipmentPreserved}");
                foreach(var key in new[]{"OF_QB46","OF_QB47","OF_QB48","OF_E27_GC"})
                    Environment.SetEnvironmentVariable(key,"1");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"company-"+token),
                    [66154,66156,66157,66158,66110,65879,66047,66216,66217,66218],_=>{}),original);
                int branch="agm".IndexOf(order[0]);
                int rescueId=66216+branch;
                int oathId=rescueId+3;
                Need(QuestRules.InitialCompany(afterTrial.Completed)==0,"unexpected starting membership");
                Progress("company");
                continueCompany(job,routeTable,Reload,order,branch);
                var savedMember=Reload();
                var member=savedMember.GetQuestSnapshot(Op());
                int company=QuestRules.InitialCompany(member.Completed);
                Need(company==new[]{2,1,3}[branch] && member.Completed.Order().SequenceEqual(
                    afterTrial.Completed.Concat(new[]{66047,rescueId,oathId}).Order()),"wrong saved branch "+order);
                Need(EquipmentState(savedMember)==gearBefore,"company equipment changed "+job+"/"+order);
                continuation=new {lastCompleted=oathId,entryLevel,required=nextTrial.Level,admitted,savedSeq,
                    afterLevel=member.Level,equipmentPreserved,company,rescueId,speechOrder=order};
                Console.WriteLine($"PASS continuous company {job} {order} rescue={rescueId} oath={oathId} company={company}");
                Environment.SetEnvironmentVariable("OF_MILKROOT","1");
                Environment.SetEnvironmentVariable("OF_CONTACT","1");
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"forest-"+token),
                    [66154,66156,66157,66158,66110,65879,66047,66216,66217,66218,66246,66251],_=>{}),original);
                Progress("forest");
                continueForest(job,routeTable,Reload,order);
                var forestService=Reload();
                var forestLog=forestService.GetQuestSnapshot(Op());
                int[] joined=[66049,69392,66245,66246,66251,69393];
                Need(forestLog.Completed.Order().SequenceEqual(member.Completed.Concat(joined).Order()) &&
                    !forestLog.Active.Any(x=>joined.Contains(x.Quest)) && QuestRules.InitialCompany(forestLog.Completed)==company,
                    "forest convergence "+job+"/"+order);
                Need(EquipmentState(forestService)==gearBefore,"forest equipment changed "+job+"/"+order);
                continuation=new {lastCompleted=69393,entryLevel,required=nextTrial.Level,admitted,savedSeq,
                    afterLevel=forestLog.Level,equipmentPreserved,company,rescueId,oathId,speechOrder=order};
                Console.WriteLine($"PASS continuous forest {job} {order} company={company} through=69393");
                foreach(var key in new[]{"OF_MUSHROOMS","OF_SUPPLY","OF_QB57"})
                    Environment.SetEnvironmentVariable(key,"1");
                Environment.SetEnvironmentVariable("OF_QB57_NAMES","candidate");
                // The battle gate also checks the runtime trial list, not only the resolved catalog.
                int[] rescueTrials=[66154,66156,66157,66158,66110,65879,66047,66216,66217,66218,66246,66251,69394,66255,66260];
                Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",rescueTrials));
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"rescue-"+token),
                    rescueTrials,_=>{}),original);
                Need(QuestBattlePrompt.ClaxioTrial && routeTable.Find(66260) is {IsTrial:true} &&
                    routeTable.Battles.Served(66260),"missing QB57 runtime registration");
                Progress("rescue");
                continueRescue(job,routeTable,Reload,sample);
                var savedRescue=Reload();
                var rescueLog=savedRescue.GetQuestSnapshot(Op());
                int[] forestEnd=[69394,66255,66260,66261];
                Need(rescueLog.Completed.Order().SequenceEqual(forestLog.Completed.Concat(forestEnd).Order()) &&
                    !rescueLog.Active.Any(x=>forestEnd.Contains(x.Quest)) && QuestRules.InitialCompany(rescueLog.Completed)==company,
                    "rescue convergence "+job+"/"+order);
                Need(EquipmentState(savedRescue)==gearBefore,"rescue changed equipment "+job+"/"+order);
                continuation=new {lastCompleted=66261,entryLevel,required=nextTrial.Level,admitted,savedSeq,
                    afterLevel=rescueLog.Level,equipmentPreserved,company,rescueId,oathId,speechOrder=order,qb57Names="candidate"};
                Console.WriteLine($"PASS continuous rescue {job} {order} company={company} through=66261 names=candidate");
                foreach(var key in new[]{"OF_TAVERN","OF_KEEPSAKE","OF_WINE"})
                    Environment.SetEnvironmentVariable(key,"1");
                Progress("wine");
                continueWine(job,routeTable,Reload,sample);
                var savedDelivery=Reload();
                var wineLog=savedDelivery.GetQuestSnapshot(Op());
                int[] deliveryIds=[69395,69396,69397,66273];
                Need(wineLog.Completed.Order().SequenceEqual(rescueLog.Completed.Concat(deliveryIds).Order()) &&
                    !wineLog.Active.Any(x=>deliveryIds.Contains(x.Quest)) && QuestRules.InitialCompany(wineLog.Completed)==company,
                    "delivery journal "+job+"/"+order);
                Need(EquipmentState(savedDelivery)==gearBefore,"delivery equipment changed "+job+"/"+order);
                continuation=new {lastCompleted=66273,entryLevel,required=nextTrial.Level,admitted,savedSeq,
                    afterLevel=wineLog.Level,equipmentPreserved,company,rescueId,oathId,speechOrder=order,qb57Names="candidate"};
                Console.WriteLine($"PASS continuous wine {job} {order} company={company} through=66273 choice={sample%4}");
                foreach(var key in new[]{"OF_SURVEY","OF_QB13","OF_DUTY_TOTO_TRIAL"})
                    Environment.SetEnvironmentVariable(key,"1");
                int[] totoTrials=[..rescueTrials,66274,69398,66050];
                Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",totoTrials));
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"toto-"+token),
                    totoTrials,_=>{}),original);
                Progress("toto");
                continueToto(job,routeTable,Reload,sample);
                var afterGift=Reload();
                var giftLog=afterGift.GetQuestSnapshot(Op());
                int[] giftIds=[66274,69398,66050,66279];
                Need(giftLog.Completed.Order().SequenceEqual(wineLog.Completed.Concat(giftIds).Order()) &&
                    !giftLog.Active.Any(x=>giftIds.Contains(x.Quest)) && QuestRules.InitialCompany(giftLog.Completed)==company,
                    "gift journal "+job+"/"+order);
                Need(EquipmentState(afterGift)==gearBefore,"gift equipment changed "+job+"/"+order);
                Console.WriteLine($"PASS continuous gift {job} {order} company={company} through=66279 choice={sample%4} disconnect={sample%8==7}");
                foreach(var key in new[]{"OF_SYLPH_LETTER","OF_BEACON","OF_AMBUSH","OF_QB58"})
                    Environment.SetEnvironmentVariable(key,"1");
                Environment.SetEnvironmentVariable("OF_QB58_NAMES","candidate");
                Environment.SetEnvironmentVariable("OF_QB_BIND",null);
                Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
                int[] nextTrials=[..totoTrials,66280,66282,66292,66311,66314,66318];
                Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",nextTrials));
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"wilred-"+token),
                    nextTrials,_=>{}),original);
                Progress("wilred");
                var beforeWilred=Reload();
                Need(EquipmentState(beforeWilred)==gearBefore,"gear before Wilred swap");
                equipOwned(job,beforeWilred);
                gearBefore=EquipmentState(beforeWilred);
                Need(EquipmentState(Reload())==gearBefore,"Wilred equipment did not persist");
                continueWilred(job,routeTable,Reload,sample);
                var wilredSave=Reload();
                var returnLog=wilredSave.GetQuestSnapshot(Op());
                int[] routeIds=[66280,66282,66283,66284,66292,66293,66297,66298,66299,66301,66310,66311,66312,66313,66314,66318,66319];
                Need(returnLog.Completed.Order().SequenceEqual(giftLog.Completed.Concat(routeIds).Order()) &&
                    !returnLog.Active.Any(x=>routeIds.Contains(x.Quest)) && QuestRules.InitialCompany(returnLog.Completed)==company,
                    "return journal "+job+"/"+order);
                Need(EquipmentState(wilredSave)==gearBefore,"return equipment changed "+job+"/"+order);
                Console.WriteLine($"PASS continuous return {job} {order} company={company} through=66319 choice={sample%4}");
                Environment.SetEnvironmentVariable("OF_FLOATING","1");
                Environment.SetEnvironmentVariable("OF_DUTY_MANOR_TRIAL","1");
                int[] manorTrials=[..nextTrials,69399,66322,66323,66335,66336,66337];
                Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",manorTrials));
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"manor-"+token),
                    manorTrials,_=>{}),original);
                Progress("manor");
                continueManor(job,routeTable,Reload,sample);
                var manorSave=Reload();
                var manorLog=manorSave.GetQuestSnapshot(Op());
                int[] manorIds=[69399,69400,66322,66323,66335,66336,66337,66052];
                Need(manorLog.Completed.Order().SequenceEqual(returnLog.Completed.Concat(manorIds).Order()) &&
                    !manorLog.Active.Any(x=>manorIds.Contains(x.Quest)) && QuestRules.InitialCompany(manorLog.Completed)==company,
                    "manor journal "+job+"/"+order);
                Need(EquipmentState(manorSave)==gearBefore,"manor equipment changed "+job+"/"+order);
                Console.WriteLine($"PASS continuous manor {job} {order} company={company} through=66052 branch={sample%4} disconnect={sample==7}");
                Environment.SetEnvironmentVariable("OF_DUTY_BRAY_TRIAL","1");
                Environment.SetEnvironmentVariable("OF_DUTY_VIGIL_TRIAL","1");
                Environment.SetEnvironmentVariable("OF_DUTY_GARUDA_TRIAL","1");
                Environment.SetEnvironmentVariable("OF_DUTY_TITAN_TRIAL","1");
                Environment.SetEnvironmentVariable("OF_QB60","1");
                Environment.SetEnvironmentVariable("OF_QB61","1");
                Environment.SetEnvironmentVariable("OF_QB62","1");
                Environment.SetEnvironmentVariable("OF_QB63","1");
                Environment.SetEnvironmentVariable("OF_QB64","1");
                Environment.SetEnvironmentVariable("OF_QB65","1");
                Environment.SetEnvironmentVariable("OF_WORKSHOP_TRIAL","1");
                Environment.SetEnvironmentVariable("OF_QB86","1");
                int[] coastTrials=[..manorTrials,66345,66346,66348,69401,66357,66358,66368,66384,66386,66391,66392,66393,66053,66412,66054,66422,66425,66426,66446,66447,66448,66463,66475,66476,66477,66488,66492,66503,69406,66055,66517,66518,66519,66522,66537,66538,69407,66540,66541,66057,66058];
                Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",coastTrials));
                routeTable=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"coast-"+token),
                    coastTrials,_=>{}),original);
                Need(routeTable.Find(66448)?.IsTrial==true,"66448 needs QB60 trial binding and scene 4");
                Need(routeTable.Find(66477)?.IsTrial==true,"66477 needs QB61 trial binding and scene 2");
                Need(routeTable.Find(69406)?.IsTrial==true && routeTable.Find(66511)!=null,"guardian route missing");
                Need(routeTable.Find(66055)?.Step(2)?.DutyClearCfcId==58 && routeTable.Find(66056)!=null && routeTable.Find(66514)!=null,"Garuda route missing");
                Need(routeTable.Find(66516) is { IsTrial:false } && routeTable.Find(66517)?.IsTrial==true &&
                    routeTable.Find(66518)?.IsTrial==true,"post-Garuda letter, footprints or cave unavailable");
                Need(routeTable.Find(66520) is { IsTrial:false } &&
                    new[]{66519,66522,66537,66538,69407,66540,66541,66057,66058}.All(id=>routeTable.Find(id)?.IsTrial==true),
                    "QB62, marsh, relay, disguise or patrol unavailable");
                Progress("coast");
                continueCoast(job,routeTable,Reload,order,sample);
                Need(EquipmentState(Reload())==gearBefore,"coast changed equipment before owned swap");
                string? expectedGear=null;
                int gearChecks=0;
                continueInquest(job,routeTable,Reload,order,service=>{
                    Need(++gearChecks<=4,"repeated owned gear checkpoint");
                    expectedGear=EquipmentState(service);
                    Need(EquipmentState(Reload())==expectedGear,"owned gear did not persist");
                });
                var coastSave=Reload();
                var coastLog=coastSave.GetQuestSnapshot(Op());
                int[] coastIds=[66345,66346,66347,66348,66350,69401,66357,66358,66367,66368,
                    69402,66376,66379,66381,66382,66384,66386,66391,66392,66393,
                    66053,69403,66412,66414,66054,66419,66420,66422,66423,66425,66426,66433,66446,66447,66448,69404,66460,66463,69405,66474,66475,66476,66477,66488,
                    66489,66491,66492,66495,66496,66497,66498,66499,66503,69406,66511,66055,66056,66514,66516,66517,66518,66519,66520,66522,66537,66538,69407,66540,66541,66057,66058];
                Need(coastLog.Completed.Order().SequenceEqual(manorLog.Completed.Concat(coastIds).Order()) &&
                    !coastLog.Active.Any(x=>coastIds.Contains(x.Quest)) && QuestRules.InitialCompany(coastLog.Completed)==company,
                    "coast journal "+job+"/"+order);
                Need(gearChecks==4 && expectedGear!=null && EquipmentState(coastSave)==expectedGear,"inquest equipment changed "+job+"/"+order);
                const int fortLast=66058;
                continuation=new {lastCompleted=fortLast,titanCandidate=true,entryLevel,required=nextTrial.Level,admitted,savedSeq,
                    afterLevel=coastLog.Level,equipmentPreserved,company,rescueId,oathId,speechOrder=order,qb57Names="candidate",qb58Names="candidate"};
                Console.WriteLine($"PASS continuous coast {job} {order} company={company} through={fortLast} reverse={order[0]>order[1]}");
#endif

            }
            finally { foreach(var pair in prior) Environment.SetEnvironmentVariable(pair.Key,pair.Value); }
            foreach (var k in new[]{"OF_QB35","OF_QUEST_REPORT_TRADE"})
                Environment.SetEnvironmentVariable(k,null);
        }
#endif
        var result=new {job,order,initial,firstLevel,firstExp=a.Reward?.Exp,intro,introLevel,introExp=b.Reward?.Exp,side,sideExp,classLevel,blockedAfterStarter,follow,followExp,finalLevel,
#if ARR_SUITE
            continuation,
#endif
            next=next.Accepted?"accepted":next.Reason,complete65998=done.Contains(65998)};
        results.Add(result);
#if ARR_COMBINED
        Progress("complete");
        Console.WriteLine($"PASS route-complete {job} {order}");
#endif
        if(order=="agm") Console.WriteLine(JsonSerializer.Serialize(result));
    }
}
Need(nextSample==12 && results.Count==12/stride,"incomplete route matrix");
File.WriteAllText(Path.Combine(sandbox,"result.json"), JsonSerializer.Serialize(results));
Console.WriteLine($"PASS {results.Count} rules permutations");
return 0;
}
catch (Exception failure)
{
    Console.Error.WriteLine($"ArrLimsa failed (pid {Environment.ProcessId}): {failure}");
    return 1;
}
#if ARR_COMBINED
}
}
#endif
