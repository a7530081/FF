// Adapted from takeover3/arr-city-rules/Program.cs.inc, CheckInquest through CheckStone11.
// Synthetic level 41, prerequisite 66447. Injected field credits, QB outcomes and CFC11 callback. No combat.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

try
{
var root=Directory.GetCurrentDirectory();
var sandbox=Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"fixture-"+Guid.NewGuid().ToString("N"))).FullName;
foreach(var flag in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k=>k.StartsWith("OF_")).ToArray())
    Environment.SetEnvironmentVariable(flag,null);
foreach(var name in new[]{"QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK","QB60","QB61","DUTY","DUTY_COMBAT","DUTY_VIGIL_TRIAL","QB_PROMPT","QUEST_EMOTE","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
    Environment.SetEnvironmentVariable("OF_"+name,"1");
Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
shops.RegisterWeapons(items,skills);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
int token = 0;
Operation Op() => new("city-" + ++token,"test-owner","test-character");
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
int asserts=0,reloads=0;
void Need(bool ok,string why) { if(!ok) throw new InvalidDataException(why); asserts++; }
var merged=QuestTrial.Resolve(original,root,sandbox,[66448,66463,66475,66476,66477,66488],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(new[]{66448,66463,66475,66476,66477,66488}.All(id=>catalog.Find(id)?.IsTrial==true),"registration");
void RouteOffer(RunService s,string job,QuestCatalog trial,int id,int npc,string label,Func<RunService> resume)
{
    Need(s.GetQuestSnapshot(Op()).Level>=trial.Find(id)!.Level,job+" level");
    Yes(s.QuestAccept(Op(),id,npc),label);
}
void CheckSavedReward(RunService service,QuestCatalog catalog,int quest,InventorySnapshot before,int choice=-1)
{
    var rewards=catalog.Find(quest)!.Rewards;
    var after=service.GetInventorySnapshot(Op());
    Need(after.Gil-before.Gil==rewards.Gil,"saved gil "+quest);
    var expected=rewards.Items.ToList();
    if(choice>=0) expected.Add(rewards.OptionalItems[choice]);
    else Need(rewards.OptionalItems.Count==0,"missing choice "+quest);
    foreach(int item in expected.Concat(rewards.OptionalItems).Select(x=>x.ItemId).Distinct())
    {
        int Count(InventorySnapshot bag)=>bag.Slots.Where(x=>x.ItemId==item).Sum(x=>x.Quantity);
        Need(Count(after)-Count(before)==expected.Where(x=>x.ItemId==item).Sum(x=>x.Count),
            $"saved item {quest}/{item} choice={choice}");
    }
}
RunService CheckedReport(RunService service,QuestCatalog catalog,int id,int npc,int choice,string label,Func<RunService> resume)
{
    var before=service.GetInventorySnapshot(Op());
    Yes(service.QuestComplete(Op(),id,npc,choice),label);

    var saved=resume();
    CheckSavedReward(saved,catalog,id,before,choice);
    static string Progress(RunService svc) => System.Text.Json.JsonSerializer.Serialize(
        svc.GetCharacter("test-owner","test-character").Career.Progress);
    var paid = Progress(saved);
    No(saved.QuestComplete(Op(),id,npc,choice),"duplicate report "+id);
    Need(Progress(saved)==paid,"duplicate experience "+id);
    saved=resume();
    CheckSavedReward(saved,catalog,id,before,choice);
    Need(Progress(saved)==paid,"persisted duplicate experience "+id);
    Console.WriteLine($"PASS saved report {id} choice={choice}");
    return saved;
}
static string[] SpeechOrders()=>["agm","amg","gam","gma","mag","mga"];
var manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
var ranges=QuestRangeTable.Load(root);
(DutyCatalog Catalog,Reimagined.Server.FieldSpawn Ice) LoadStone11Probe()
{
    Need(manorMaps.RegisterInstance(1042,"r1d1","Stone Vigil"),"Stone Vigil collision");
    var stone11Catalog=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,vigilTrial:true);
    var stone11Field=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1042],root,[],
        datasetPath:Path.Combine(root,"data/original-client/spawns/encounters/1042.json"));
    var ice=stone11Field.Spawns.Single(x=>x.InstanceId==4001014);
    var entry11=stone11Catalog.Duties[11].Entrance!;
    Need(!DutyCatalog.Load(Path.Combine(root,"data/original-client/duties")).Duties.ContainsKey(11) && !stone11Catalog.Duties.ContainsKey(8) && ice.BNpcNameId==1680 && ice.BNpcBaseId==1455 &&
        Reimagined.Server.FieldTerritory.Stand(stone11Field.Map.Collision,new((float)entry11[0],(float)entry11[1],(float)entry11[2]))!=null,"Vigil ground and spawn");
    return (stone11Catalog,ice);
}
void CheckLetter(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66476,npc=1006444;
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,1006467,"letter offer",resume);
    No(s.QuestHandOver(Op(),id,1006468),"wrong witness");
    foreach(int witness in new[]{1006466,1006468})
    {
        No(s.QuestTalk(Op(),id,witness),"letter required");
        Yes(s.QuestHandOver(Op(),id,witness),"show letter");
        s=Reopen();
        Need(Active().Counters["UI8BH"]==1,"letter retained");
    }
    No(s.QuestTalk(Op(),id,1006468),"doubt required");
    var host=new QuestHost(s,_=>Op(),_=>{});
    Need(host.OnEmote(12,"1006466")==null && host.OnEmote(35,"1006468")==null &&
        host.OnEmote(12,"1006468")!=null && Active().Seq==4,"targeted doubt");
    No(s.QuestInteract(Op(),id,2002175,4297163),"snow first");
    Yes(s.QuestInteract(Op(),id,2002174,4297161),"remove snow");
    s=Reopen();
    Need(Active().Seq==5 && Active().Counters["UI8BH"]==1 && Active().Counters.GetValueOrDefault("UI8BL")==0,"crate untouched");
    No(s.QuestInteract(Op(),id,2002625,4297163),"unplaced prop");
    No(s.QuestInteract(Op(),id,2002175,4297161),"wrong crate");
    Yes(s.QuestInteract(Op(),id,2002175,4297163),"recover necklace");
    s=Reopen();
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==1 && Active().Counters["UI8BL"]==1,"one of each");
    No(s.QuestComplete(Op(),id,npc,0),"letter before trade");
    Yes(s.QuestHandOver(Op(),id,npc),"submit evidence");
    s=CheckedReport(s,trial,id,npc,Array.IndexOf(new[]{"agm","amg","gam"},order)+1,"letter reward",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"letter persisted");
}

void CheckSnow(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66475,npc=1006467;
    var s=Reopen();
    s.AttachQuestRange(ranges);
    var pos=new System.Numerics.Vector3(-486.58f,150.072f,-315.876f);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155,FieldPosition=()=>pos};
    var host=Host();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,npc,"snow offer",resume);
    No(s.QuestRange(Op(),id,4297079,155,pos+new System.Numerics.Vector3(9,0,0)),"snow radius");
    No(s.QuestRange(Op(),id,4297079,155,pos+new System.Numerics.Vector3(0,5,0)),"snow height");
    No(s.QuestRange(Op(),id,4297079,154,pos),"snow wrong zone");
    No(s.QuestEventEnemyKill(Op(),id,4297103,46),"snow before range");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"snow dormant");
    Need((bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["op"]="range",["questId"]=id,["levelRow"]=4297079}))!["accepted"]!,"snow range");
    No(s.QuestRange(Op(),id,4297079,155,pos),"snow once");
    var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
    Need(mobs.Length==3 && mobs[0].LayoutInstanceId==4297103 && mobs[1].LayoutInstanceId==4297104 &&
        mobs[2].LayoutInstanceId==4297106 && mobs.All(x=>x.BNpcBaseId==46),"snow distinct spawns");
    int count=0;
    foreach(char ch in order)
    {
        No(s.QuestInteract(Op(),id,2002170,4297129),"snow guarded");
        No(s.QuestInteract(Op(),id,2002322,4297099),"hidden body");
        var key="q"+mobs["agm".IndexOf(ch)].Key+".1";
        Need(host.OnEnemyDefeated(46,"ambient"+ch).Count==0 && host.OnEnemyDefeated(45,"wrong"+ch,key).Count==0,"snow identity");
        Need(host.OnEnemyDefeated(46,"snow"+ch,key).Count==1 && host.OnEnemyDefeated(46,"dup"+ch,key).Count==0,"snow credit");
        s=Reopen();
        s.AttachQuestRange(ranges);
        host=Host();
        count++;
        Need(Active().Seq==1 && Active().Counters["UI8AL"]==count && s.QuestFieldSpawns(Op()).Count(x=>x.QuestId==id)==3-count,"snow retained");
    }
    No(s.QuestInteract(Op(),id,2002590,4330878),"snow first");
    Yes(s.QuestInteract(Op(),id,2002170,4297129),"clear snow");
    Need(Active().Seq==2 && Active().Counters.GetValueOrDefault("UI8AL")==0,"reset snow count");
    No(s.QuestInteract(Op(),id,2002590,4297099),"wrong corpse");
    Yes(s.QuestInteract(Op(),id,2002590,4330878),"inspect corpse");
    s=Reopen();
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==1,"snow evidence");
    No(s.QuestComplete(Op(),id,npc,-1),"snow before trade");
    Yes(s.QuestHandOver(Op(),id,npc),"snow trade");
    s=CheckedReport(s,trial,id,npc,-1,"snow report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"snow persisted");
}

void CheckMeals(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66463,cook=1006448,hospital=1007567;
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,cook,"meals offer",resume);
    Need(Active().Counters["UI8BL"]==1 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"meals before search");
    No(s.QuestInteract(Op(),id,2002158,4293214),"wrong spring");
    No(s.QuestEventEnemyKill(Op(),id,4293214,2060),"early newt");
    Yes(s.QuestInteract(Op(),id,2002158,4293213),"search spring");
    No(s.QuestInteract(Op(),id,2002158,4293213),"duplicate spring");
    s=Reopen();
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155};
    var mob=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id);
    var key="q"+mob.Key+".1";
    Need(mob is {LayoutInstanceId:4293214,BNpcBaseId:2196} && host.OnEnemyDefeated(2060,"ambient").Count==0 &&
        host.OnEnemyDefeated(2059,"wrong",key).Count==0,"newt identity");
    Need(host.OnEnemyDefeated(2060,"newt",key).Count==1 &&
        host.OnEnemyDefeated(2060,"again",key).Count==0,"one newt");
    Need(Active().Seq==2 && Active().Counters["UI8BH"]==1 && Active().Counters.GetValueOrDefault("UI8AL")==0,"raw meat");
    Yes(s.QuestHandOver(Op(),id,cook),"cook meat");
    Need(Active().Seq==3 && Active().Counters["UI8CH"]==3,"three meals");
    int n=0;
    foreach(char ch in order)
    {
        int i="agm".IndexOf(ch),npc=1006449+i;
        No(s.QuestTalk(Op(),id,cook),"meals not delivered");
        Yes(s.QuestHandOver(Op(),id,npc),"feed trooper");
        s=Reopen();
        No(s.QuestHandOver(Op(),id,npc),"no second serving");
        var a=Active();
        if(++n<3) Need(a.Seq==3 && a.Counters["UI8CH"]==3-n && a.Counters["UI8AH"]==n &&
            a.Counters[new[]{"UI8AL","UI8BH","UI8BL"}[i]]==1,"meals remaining");
        else Need(a.Seq==4 && a.Counters.GetValueOrDefault("UI8BH")==0,"return to cook");
    }
    Yes(s.QuestTalk(Op(),id,cook),"last serving");
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==1,"hospital meal");
    No(s.QuestComplete(Op(),id,hospital,0),"hospital before trade");
    Yes(s.QuestHandOver(Op(),id,hospital),"hospital handover");
    s=CheckedReport(s,trial,id,hospital,order[0]=='a'?0:1,"hospital reward",resume);
    s=Reopen();
    RouteOffer(s,job,trial,69405,1006461,"Cid offer",resume);
    for(int i=1;i<=3;i++)
    {
        QuestEntry e;
        e=s.QuestKill(Op(),114).Single(x=>x.Quest==69405);
        Need(e.Seq==(i==3?255:1) && e.Counters["UI8BH"]==i,"ice sprite collection");
    }
    Console.WriteLine($"PASS ice {job} {order} synthetic-kills=3 saved=3");
    No(s.QuestComplete(Op(),69405,1006461,-1),"Cid before trade");
    Yes(s.QuestHandOver(Op(),69405,1006461),"Cid trade");
    s=CheckedReport(s,trial,69405,1006461,-1,"Cid reward",resume);
    RouteOffer(s,job,trial,66474,1006461,"inquisitor offer",resume);
    var targets=new[]{1006466,1006441,1006448,1007585};
    var visits=order.Select(ch=>targets["agm".IndexOf(ch)]).ToList();
    visits.Insert(job=="GLA"?0:job=="THM"?2:3,targets[3]);
    foreach(int npc in visits)
    {
        No(s.QuestComplete(Op(),66474,1006467,-1),"inquisitor early report");
        Yes(s.QuestTalk(Op(),66474,npc),"inquisitor talk");
        s=Reopen();
        No(s.QuestTalk(Op(),66474,npc),"inquisitor repeat");
    }
    s=CheckedReport(s,trial,66474,1006467,-1,"inquisitor report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66474),"inquisitor persisted");
}
void CheckDragonTrial(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66477, knight=1006444, npc=1006469;
    var s=Reopen();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    QuestBattleInstanceHost MakeBattle()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==302 && def.HostTerritoryId==155 && def.Cfc==344 && def.LevelSync==44 &&
                def.PromptScene==2 && story.Enemies.Count()==10 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{4,2,3,1}),"QB61 adapted waves");
            return (null,new QuestBattleSpot(155,1,2,3,0.5));
        }
    };
    var battle=MakeBattle();
    StationTrial MakeStation()=>new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=battle};
    var st=MakeStation();
    RouteOffer(s,job,trial,id,knight,"dragon offer",resume);
    No(s.QuestTalk(Op(),id,npc),"QB61 no talk bypass");
    No(s.QuestComplete(Op(),id,1006467,-1),"QB61 no early reward");
    No(st.BattleEnter(id,61,0,2002572,4330072),"QB61 untargetable scene 9");
    No(st.BattleEnter(id,61,0,2002323,4297303),"QB61 untargetable scene 8");
    No(st.BattleEnter(id,61,knight,0,0),"QB61 wrong actor");
    No(st.BattleEnter(id,60,npc,0,0),"QB61 wrong battle");
    Yes(st.BattleCheck(id,61,npc,0,0),"QB61 check");
    Need(Seq()==1 && battle.TakePendingEnter()==null,"QB61 check only");
    foreach(string outcome in new[]{"lost","abandoned","timeout","won"})
    {
        Yes(st.BattleEnter(id,61,npc,0,0),"QB61 enter");
        Need(Seq()==1 && battle.TakePendingEnter()!=null,"QB61 pending");
        var observed=outcome;
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(observed=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB61 outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(observed=="won"?255:1),"QB61 retry");
        if(observed=="won") break;
        {
            s=Reopen();
            Need(Seq()==1,"QB61 non-win persisted");
            No(s.QuestComplete(Op(),id,1006467,-1),"QB61 reward before retry");
            battle=MakeBattle();
            st=MakeStation();
            Yes(st.BattleCheck(id,61,npc,0,0),"QB61 retry prompt");
        }
    }
    s=Reopen();
    Need(Seq()==255,$"QB61 no persisted victory after retry {job} {order}");
    No(s.QuestComplete(Op(),id,knight,-1),"QB61 wrong report");
    s=CheckedReport(s,trial,id,1006467,-1,"QB61 reward",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"QB61 saved");
    Console.WriteLine($"PASS dragon {job} {order} rejected=lost,abandoned,timeout saved=255");
}
void CheckInquest(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService> resume)
{
    const int id=66448, knight=1006384, npc=1006416;
    var s=resume();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    var battle=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            var pickup=new Reimagined.Server.InquestPickup();
            var p=Reimagined.Server.InquestPickup.Position;
            bool Take(System.Numerics.Vector3 at)=>pickup.Take(2002279,4285063,at);
            Need(!Take(p) && !pickup.AfterWave(story,3,_=>true) && !pickup.AfterWave(story,4,_=>false),"QB60 early pickup");
            Need(pickup.AfterWave(story,4,x=>x=="INIT_POP_ALDLEC") && pickup.Ready,"QB60 after last wave");
            Need(!pickup.Take(2002279,4285064,p) && !pickup.Take(2002278,4285063,p) &&
                 !Take(p+new System.Numerics.Vector3(0,6,0)) && !Take(new(float.NaN,0,0)),"QB60 reject wrong pickup");
            Need(Take(p) && !Take(p) && !pickup.AfterWave(story,4,_=>true),"QB60 pickup once");
            Need(def.TerritoryTypeId==301 && def.HostTerritoryId==155 && def.Cfc==343 && def.LevelSync==42 &&
                def.PromptScene==4 && story.Enemies.Count()==10 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{4,2,3,1}),"QB60 adapted waves");
            return (null,new QuestBattleSpot(155,1,2,3,0.5));
        }
    };
    var st=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=battle};
    RouteOffer(s,job,trial,id,knight,"inquest offer",resume);
    Yes(s.QuestTalk(Op(),id,1006415),"inquest witness");
    No(st.BattleEnter(id,60,knight,0,0),"inquest early scene");
    Yes(s.QuestTalk(Op(),id,knight),"inquest report");
    No(s.QuestTalk(Op(),id,npc),"no talk bypass");
    No(st.BattleEnter(id,60,1006425,0,0),"inquest alternate actor OPEN");
    No(st.BattleEnter(id,60,knight,0,0),"inquest wrong actor");
    No(st.BattleEnter(id,59,npc,0,0),"inquest wrong battle");
    Yes(st.BattleCheck(id,60,npc,0,0),"inquest check");
    Need(Seq()==3 && battle.TakePendingEnter()==null,"inquest check only");
    foreach(string outcome in new[]{"lost","abandoned","won"})
    {
        Yes(st.BattleEnter(id,60,npc,0,0),"inquest enter");
        Need(Seq()==3 && battle.TakePendingEnter()!=null,"inquest pending");
        var observed=outcome;
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted),"inquest outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(outcome=="won"?255:3),"inquest retry");
    }
    {
        s=resume();
        Need(Seq()==255,"inquest result after reload");
    }
    s=CheckedReport(s,trial,id,knight,-1,"inquest reward",resume);
    foreach(var (qid,issuer,targets,report) in new[]{
        (69404,knight,new[]{1006434,knight,1006383},1006435),
        (66460,1006435,new[]{1006441,1006442,1006443},1006444)})
    {
        RouteOffer(s,job,trial,qid,issuer,"post-inquest offer",resume);
        foreach(int target in targets) Yes(s.QuestTalk(Op(),qid,target),"post-inquest talk");
        var a=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==qid);
        Need(a.Seq==255 && a.Counters["UI8BH"]==1 && a.Counters["UI8BL"]==1,"post-inquest two items");
        No(s.QuestComplete(Op(),qid,report,-1),"post-inquest premature reward");
        Yes(s.QuestHandOver(Op(),qid,report),"post-inquest delivery");
        s=CheckedReport(s,trial,qid,report,-1,"post-inquest report",resume);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(qid),"post-inquest persisted");
    }
    Console.WriteLine($"PASS inquest {job} {order} field=synthetic through=66460");
}
void CheckStone11(string job,string order,QuestCatalog trial,
    (DutyCatalog Catalog,Reimagined.Server.FieldSpawn Ice) probe,Func<RunService> resume)
{
    var (stone11Catalog,ice)=probe;
    RunService Reopen()=>resume();
    const int id=66488,npc=1006490;
    var s=Reopen();
    var host=new DutyHost(stone11Catalog,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            (155,-673.193,205.96,-515.764,0.0));
    });
    long tick=0;
    JsonNode Duty(string op)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=11},++tick))!;
    var quests=new QuestHost(s,_=>Op(),_=>{});
    var awardHook=typeof(QuestHost).GetMethod("OnDutyAward",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)!;
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(awardHook.Invoke(quests,[11,host.Active]))!["accepted"]!;
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    RouteOffer(s,job,trial,id,1006467,"Vigil offer",resume);
    Yes(s.QuestTalk(Op(),id,1006444),"Vigil briefing");
    Need((string?)Duty("register")["reason"]=="duty-locked","Vigil locked");
    Yes(s.QuestTalk(Op(),id,npc),"Vigil open");
    No(s.QuestTalk(Op(),id,npc),"Vigil reminder");
    No(s.QuestRoomArrival(Op(),id,132),"no early landing");
    No(s.QuestDutyCleared(Op(),8),"wrong dungeon");
    void Enter()
    {
        var ready=Duty("register"); Need((string?)ready["action"]=="ready","Vigil ready "+job+" "+ready);
        var enter=Duty("commence"); Need(enter["territory"]!=null,"Vigil commence "+job+" "+enter);
        Need((int)enter["territory"]! ==1042 && enter["party"]!.AsArray().Count==4,"Vigil party");
    }
    Enter();
    Need(!Credit() && (int)Duty("abandon")["returnTerritory"]! ==155 && Seq()==3,"Vigil abandoned");
    Enter();
    var raw=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="duty-op",["op"]="event",
        ["kind"]="boss-down",["bnpcName"]=1680},++tick))!;
    Need((string?)raw["reason"]=="vigil-placement-required","no raw ice credit");
    Need(host.OnInstanceDefeat(1042,1680,true,++tick,4001014,1455)==null &&
        host.OnInstanceDefeat(1041,1680,false,++tick,4001014,1455)==null &&
        host.OnInstanceDefeat(1042,1680,false,++tick,4001014,1456)==null &&
        host.OnInstanceDefeat(1042,1680,false,++tick,4001015,1455)==null && !Credit(),"wrong ice identity");
    void Defeat(long site,int nameId,int basis)
    {
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(1042,nameId,false,++tick,site,basis))!;
        Need((string?)award["action"]=="award" && Credit() && !Credit() && Seq()==4 &&
            host.OnInstanceDefeat(1042,nameId,false,++tick,site,basis)==null,"Vigil one award");
    }
    Need(host.Active!.BossDown(ice.BNpcNameId)!=null && !Credit(),"Vigil no name-only result");
    Defeat(ice.InstanceId,ice.BNpcNameId,ice.BNpcBaseId);
    var exit=Duty("leave");
    Need((int)exit["returnTerritory"]! ==132 && (double)exit["x"]! ==10.1149 && !Credit(),"Vigil airship");
    s=Reopen();
    Need(Seq()==4,"Vigil award persisted");
    No(s.QuestComplete(Op(),id,1006491,-1),"Vigil no early report");
    No(s.QuestRoomArrival(Op(),id,155),"Vigil wrong arrival");
    Yes(s.QuestRoomArrival(Op(),id,132),"Vigil arrival");
    No(s.QuestRoomArrival(Op(),id,132),"Vigil arrival once");
    Need(Seq()==255,"Vigil report ready");
    s=CheckedReport(s,trial,id,1006491,-1,"Vigil report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"Vigil persisted");
    Console.WriteLine($"PASS Stone11 {job} {order} field=synthetic return=132 award=1");
}
var bindings=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
var probe=LoadStone11Probe();
string[] jobs=["THM","GLA","PGL","LNC","ARC","CNJ","MRD","ACN"];
for(int i=0;i<jobs.Length;i++)
{
    var job=jobs[i];
    string path=Path.Combine(sandbox,job+".json");
    RunService? current=null;
    RunService Resume()
    {
        current?.Dispose();
        reloads++;
        current=new RunService(skills,path);
        current.AttachItems(items,starter);
        current.AttachQuests(catalog,shops);
        return current;
    }
    try
    {
        var service=Resume();
        service.CreateCharacter(Op(),job);
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,40).Sum(RunService.CareerExperienceToNext));
        No(service.QuestAccept(Op(),66448,1006384),"missing 66447");
        service.QuestGrant(Op(),[66447]);
        var order=SpeechOrders()[i%6];
        CheckInquest(job,order,catalog,bindings,Resume);
        CheckMeals(job,order,catalog,Resume);
        CheckSnow(job,order,catalog,ranges,Resume);
        CheckLetter(job,order,catalog,Resume);
        CheckDragonTrial(job,order,catalog,bindings,Resume);
        CheckStone11(job,order,catalog,probe,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66447,66448,69404,66460,66463,69405,66474,66475,66476,66477,66488}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
        Console.WriteLine($"PASS {job} 66448 through 66488 synthetic events");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
