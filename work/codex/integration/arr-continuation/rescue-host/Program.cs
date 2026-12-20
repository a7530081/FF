// Adapted from takeover3/arr-city-rules. Level 45 synthetic state, only 66516 granted.
// Field defeat credits and QB62 results are synthetic. Test both branch orders.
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
foreach(var name in new[]{"QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK","QB62","DUTY","DUTY_COMBAT","QB_PROMPT","QUEST_EMOTE","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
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
int[] ids=[66517,66518,66519,66522,66537,66538,69407];
var merged=QuestTrial.Resolve(original,root,sandbox,ids,Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(ids.All(id=>catalog.Find(id)?.IsTrial==true),"trial registration");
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
void VerifyFortReturn(QuestBattleInstanceHost battle,int qb,QuestBattleSpot origin)
{
    var reply=JsonSerializer.SerializeToNode(battle.Return())!;
    Need(reply!=null && (bool)reply["accepted"]! && (int)reply["questBattleId"]! ==qb &&
        (int)reply["returnTerritory"]! ==origin.Territory && (double)reply["x"]! ==origin.X &&
        (double)reply["y"]! ==origin.Y && (double)reply["z"]! ==origin.Z &&
        (double)reply["rot"]! ==origin.Rot && battle.Return()==null,"QB"+qb+" return to prompt once");
}

void CheckRescue62Trial(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService> resume)
{
    const int id=66519, wedge=1006520, npc=1006525;
    var npcs=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/npcs/155.json")))!["npcs"]!.AsArray();
    var prompt=npcs.Single(x=>(int)x!["enpcBaseId"]! ==npc && (int)x["instanceId"]! ==4274613)!;
    var pos=prompt["position"]!;
    var origin=new QuestBattleSpot(155,(double)pos[0]!, (double)pos[1]!, (double)pos[2]!, (double)prompt["yaw"]!);
    RunService Reopen()=>resume();
    var s=Reopen();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    QuestBattleInstanceHost MakeBattle()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==304 && def.HostTerritoryId==155 && def.Cfc==351 && def.LevelSync==48 &&
                def.PromptScene==3 && story.Enemies.Count()==17 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{4,6,7}),"QB62 adapted waves");
            return (null,origin);
        }
    };
    var battle=MakeBattle();
    StationTrial MakeStation()=>new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=battle};
    var st=MakeStation();
    RouteOffer(s,job,trial,id,wedge,"QB62 offer",resume);
    No(st.BattleCheck(id,62,npc,0,0),"QB62 before Ignace");
    Yes(s.QuestTalk(Op(),id,1006522),"QB62 Ignace");
    No(s.QuestTalk(Op(),id,npc),"QB62 no talk bypass");
    No(s.QuestComplete(Op(),id,wedge,-1),"QB62 no early reward");
    No(st.BattleEnter(id,62,1006524,0,0),"QB62 secondary prompt unverified");
    No(st.BattleEnter(id,62,wedge,0,0),"QB62 wrong actor");
    No(st.BattleEnter(id,60,npc,0,0),"QB62 wrong battle");
    Yes(st.BattleCheck(id,62,npc,0,0),"QB62 check");
    Need(Seq()==2 && battle.TakePendingEnter()==null,"QB62 check only");
    foreach(string observed in new[]{"lost","abandoned","timeout","won"})
    {
        Yes(st.BattleEnter(id,62,npc,0,0),"QB62 enter");
        Need(Seq()==2 && battle.TakePendingEnter()!=null,"QB62 pending");
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(observed=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB62 outcome");
        Need(battle.Result("won")==null && Seq()==(observed=="won"?255:2),"QB62 retry");
        VerifyFortReturn(battle,62,origin);
        if(observed=="won") break;
        s=Reopen();
            Need(Seq()==2,"QB62 non-win persisted");
        No(s.QuestComplete(Op(),id,wedge,-1),"QB62 no reward after non-win");
        battle=MakeBattle();
        st=MakeStation();
        Yes(st.BattleCheck(id,62,npc,0,0),"QB62 retry prompt");
    }
    s=Reopen();
    Need(Seq()==255,$"QB62 no persisted victory {job} {order}");
    No(s.QuestComplete(Op(),id,1006522,-1),"QB62 wrong report");
    s=CheckedReport(s,trial,id,wedge,-1,"QB62 reward",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"QB62 saved");
    Console.WriteLine($"PASS rescue62 {job} {order} rejected=lost,abandoned,timeout saved=255");
}

RunService CheckImperialUniform(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService> resume)
{
    const int salute=66538,uniform=69407,giver=1006552,smith=1006988;
    RunService Reopen()=>resume();
    var s=Reopen();
    s.AttachQuestRange(ranges);
    var pos=new System.Numerics.Vector3(-502.741f,-2.016f,-470.709f);
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    No(s.QuestAccept(Op(),uniform,giver),"salute first");
    RouteOffer(s,job,trial,salute,1006531,"salute offer",resume);
    No(s.QuestRange(Op(),salute,4324033,155,pos),"salute wrong zone");
    No(s.QuestRange(Op(),salute,4324033,156,pos+new System.Numerics.Vector3(6,0,0)),"salute radius");
    No(s.QuestRange(Op(),salute,4324033,156,pos+new System.Numerics.Vector3(0,4,0)),"salute height");
    No(s.QuestEventEnemyKill(Op(),salute,4300144,57),"salute dormant");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>156,FieldPosition=()=>pos};
    Need((bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["op"]="range",["questId"]=salute,["levelRow"]=4324033}))!["accepted"]!,"salute range");
    No(s.QuestRange(Op(),salute,4324033,156,pos),"salute repeat");
    Need(s.QuestFieldSpawns(Op()).Count(x=>x.QuestId==salute && x.BNpcBaseId==55)==2,"salute group");
    No(s.QuestEventEnemyKill(Op(),salute,4300144,1809),"ambient name");
    int i=0;
    foreach(int site in order.IndexOf('a')<order.IndexOf('m')?new[]{4300144,4300145}:new[]{4300145,4300144})
    {
        No(s.QuestInteract(Op(),salute,2002238,4300142),"wait blocked");
        var target=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==salute && x.LayoutInstanceId==site);
        Need(target.BNpcNameId==57 && target.TerritoryId==156,"salute enemy");
        Yes(s.QuestEventEnemyKill(Op(),salute,site,57),"salute defeat");
        No(s.QuestEventEnemyKill(Op(),salute,site,57),"salute duplicate");
        s=Reopen();
        host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>156,FieldPosition=()=>pos};
        Need(Active(salute).Counters["UI8AL"]==++i,"salute retained");
    }
    No(s.QuestInteract(Op(),salute,2002546,4325071),"hidden patrol");
    Yes(s.QuestInteract(Op(),salute,2002238,4300142),"observe salute");
    s=CheckedReport(s,trial,salute,1006531,-1,"salute report",resume);
    RouteOffer(s,job,trial,uniform,giver,"uniform offer",resume);
    No(s.QuestHandOver(Op(),uniform,giver),"missing gear");
    Need(!s.QuestKill(Op(),57).Any(x=>x.Quest==uniform),"patrol cannot drop gear");
    void Cloth(int name)
    {
        s.QuestKill(Op(),name);
        s=Reopen();
    }
    int coats=0;
    foreach(char ch in order)
    {
        int row="agm".IndexOf(ch);
        Cloth(1811+row);
        Need(Active(uniform).Counters["UI8BL"]==++coats,"coat retained");
    }
    Need(Active(uniform).Seq==1 && Active(uniform).Counters["UI8BL"]==3 && Active(uniform).Counters["UI8CH"]==0,"three coats");
    Cloth(1809);
    Need(Active(uniform).Counters["UI8CH"]==1,"first helmet retained");
    Cloth(1810);
    Need(Active(uniform).Counters["UI8CH"]==2,"second helmet retained");
    Cloth(1809);
    Need(Active(uniform).Seq==2,"three helmets");
    No(s.QuestHandOver(Op(),uniform,smith),"inspection first");
    Yes(s.QuestHandOver(Op(),uniform,giver),"inspection");
    Yes(s.QuestHandOver(Op(),uniform,smith),"repair");
    s=Reopen();
    No(s.QuestComplete(Op(),uniform,giver,-1),"trade before reward");
    Yes(s.QuestHandOver(Op(),uniform,giver),"return repaired pair");
    Need(trial.Find(uniform)!.Rewards.Items.Select(x=>x.ItemId).Order().SequenceEqual([6223,6224]),"uniform reward pair");
        s=CheckedReport(s,trial,uniform,giver,-1,"uniform report",resume);
        Console.WriteLine($"PASS disguise {job} {order} zone=156 coats=3 helmets=3 items=6223,6224");
    return s;
}

void CheckRelays(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    const int id=66537,cid=1006535,meter=2000766;
    RunService Reopen()=>resume();
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    QuestOutcome Scan(int i)=>s.QuestInteract(Op(),id,2002230+i,4300103+i,0,meter);
    void Count(int n)=>Need(Active().Seq==1 && Active().Counters.GetValueOrDefault("UI8AH")==n,"relay count "+n);
    int[] Pending()=>s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).Select(x=>(int)x.LayoutInstanceId).Order().ToArray();
    void Kill(int row)
    {
        var mob=s.QuestFieldSpawns(Op()).Single(m=>m.QuestId==id && m.LayoutInstanceId==row);
        Need(mob.BNpcNameId==46 && mob.TerritoryId==156,"relay enemy identity");
        Yes(s.QuestEventEnemyKill(Op(),id,row,46),"relay death");
        No(s.QuestEventEnemyKill(Op(),id,row,46),"duplicate death");
        s=Reopen();
    }
    RouteOffer(s,job,trial,id,cid,"meter issued",resume);
    Need(Active().Counters["UI8DH"]==1 && Pending().Length==0,"meter and dormant groups");
    No(s.QuestInteract(Op(),id,2002230,4300103,0,meter+1),"wrong meter");
    No(s.QuestInteract(Op(),id,2002230,4300104,0,meter),"wrong survey position");
    No(s.QuestEventEnemyKill(Op(),id,4300120,46),"relay not armed");
    No(s.QuestHandOver(Op(),id,cid),"meter still needed");
    int completed=0;
    foreach(char ch in order)
    {
        if(ch=='a')
        {
            foreach(int i in new[]{4,1,3})
            {
                Yes(Scan(i),"relay site "+i);
                No(Scan(i),"relay site repeat");
                completed++;
                if(completed<5) Count(completed);
            }
        }
        else if(ch=='g')
        {
            Yes(Scan(0),"triple site");
            No(Scan(0),"repeat encounter");
            Count(completed);
            Need(Pending().SequenceEqual([4300120,4300124,4300125]),"triple group only");
            No(s.QuestEventEnemyKill(Op(),id,4300128,46),"other site");
            No(s.QuestEventEnemyKill(Op(),id,4300120,0),"missing name");
            Kill(4300124); Kill(4300120);
            Count(completed);
            Need(Pending().SequenceEqual([4300125]),"third enemy retained");
            Kill(4300125);
            completed++;
        }
        else
        {
            Yes(Scan(2),"single site");
            Need(Pending().SequenceEqual([4300128]),"single group only");
            Kill(4300128);
            completed++;
        }
        if(completed<5) Count(completed);
    }
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==1 && Pending().Length==0,"meter return");
    No(s.QuestComplete(Op(),id,cid,-1),"handover first");
    Yes(s.QuestHandOver(Op(),id,cid),"return meter");
    s=CheckedReport(s,trial,id,cid,-1,"relay report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"relay saved");
    Console.WriteLine($"PASS relays {job} {order} scans=5 kills=4 handed=1");
}

void CheckMarsh(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    const int id=66522;
    RunService Reopen()=>resume();
    var s=Reopen();
    RouteOffer(s,job,trial,66520,1006528,"fort offer",resume);
    No(s.QuestComplete(Op(),66520,1006531,-1),"fort briefing first");
    Yes(s.QuestTalk(Op(),66520,1006530),"fort briefing");
    s=CheckedReport(s,trial,66520,1006531,-1,"fort report",resume);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>156};
    var host=Host();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,1006531,"marsh offer",resume);
    No(s.QuestInteract(Op(),id,2002201,4301946),"marsh swapped placement");
    No(s.QuestInteract(Op(),id,2002202,4301936),"marsh swapped object");
    No(s.QuestEventEnemyKill(Op(),id,4301976,43),"marsh before search");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"marsh dormant");
    Yes(s.QuestInteract(Op(),id,2002201,4301936),"marsh search");
    No(s.QuestInteract(Op(),id,2002201,4301936),"marsh repeat");
    var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
    Need(mobs.Length==4 && mobs[0].LayoutInstanceId==4301976 && mobs[1].LayoutInstanceId==4301980 &&
        mobs[2].LayoutInstanceId==4301981 && mobs[3].LayoutInstanceId==4301983 &&
        mobs.All(x=>x.BNpcBaseId==43 && x.BNpcNameId==43 && x.TerritoryId==156),"marsh distinct spawns");
    No(s.QuestEventEnemyKill(Op(),id,4301982,43),"marsh unrelated");
    No(s.QuestEventEnemyKill(Op(),id,4301976,0),"marsh name required");
    var pending=mobs.Select(x=>x.LayoutInstanceId).ToHashSet();
    foreach(char ch in order.Insert(job=="GLA"?0:job=="PGL"?2:3,"x"))
    {
        No(s.QuestInteract(Op(),id,2002202,4301946),"marsh guarded");
        var target=mobs["agmx".IndexOf(ch)];
        var key="q"+target.Key+".1";
        Need(host.OnEnemyDefeated(43,"ambient"+ch).Count==0 && host.OnEnemyDefeated(42,"wrong"+ch,key).Count==0,"marsh identity");
        Need(host.OnEnemyDefeated(43,"marsh"+ch,key).Count==1 && host.OnEnemyDefeated(43,"dup"+ch,key).Count==0,"marsh credit");
        s=Reopen();
        host=Host();
        var remaining=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).Select(x=>x.LayoutInstanceId).ToArray();
        Need(pending.Remove(target.LayoutInstanceId) && pending.Count==remaining.Length && pending.SetEquals(remaining) &&
            Active().Seq==(pending.Count==0?2:1),"marsh retained "+target.LayoutInstanceId);
    }
    No(s.QuestInteract(Op(),id,2002201,4301936),"marsh cleared");
    No(s.QuestTalk(Op(),id,1006534),"marsh listen first");
    Yes(s.QuestInteract(Op(),id,2002202,4301946),"marsh listen");
    No(s.QuestInteract(Op(),id,2002202,4301946),"marsh only once");
    Yes(s.QuestTalk(Op(),id,1006534),"marsh Alphinaud");
    s=CheckedReport(s,trial,id,1006535,-1,"marsh Cid",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"marsh saved");
    Console.WriteLine($"PASS marsh {job} {order} kills=4 saved=4");
}

void CheckCave(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    const int id=66518,site=4301773,obj=2002265;
    RunService Reopen()=>resume();
    var s=Reopen();
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155};
    var host=Host();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,1006520,"cave offer",resume);
    No(s.QuestInteract(Op(),id,obj,site),"cave briefing required");
    Yes(s.QuestTalk(Op(),id,1006521),"cave directions");
    No(s.QuestInteract(Op(),id,obj,site+1),"wrong cave site");
    No(s.QuestInteract(Op(),id,obj+1,site),"wrong cave object");
    No(s.QuestEventEnemyKill(Op(),id,4301775,236),"cave before search");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"cave dormant");
    Yes(s.QuestInteract(Op(),id,obj,site),"search cave");
    No(s.QuestInteract(Op(),id,obj,site),"cave repeat");
    var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
    Need(mobs.Length==3 && mobs[0].LayoutInstanceId==4301775 && mobs[1].LayoutInstanceId==4301776 &&
        mobs[2].LayoutInstanceId==4301778 && mobs.All(x=>x.BNpcBaseId==305 && x.BNpcNameId==236 && x.TerritoryId==155),
        "cave distinct spawns");
    No(s.QuestEventEnemyKill(Op(),id,4301777,236),"cave missing row");
    No(s.QuestEventEnemyKill(Op(),id,4301775,0),"cave name required");
    var pending=mobs.Select(x=>x.LayoutInstanceId).ToHashSet();
    foreach(char ch in order)
    {
        No(s.QuestComplete(Op(),id,1006520,-1),"cave premature");
        var target=mobs["agm".IndexOf(ch)];
        var key="q"+target.Key+".1";
        Need(host.OnEnemyDefeated(236,"ambient"+ch).Count==0 && host.OnEnemyDefeated(235,"wrong"+ch,key).Count==0,"cave identity");
        Need(host.OnEnemyDefeated(236,"cave"+ch,key).Count==1 && host.OnEnemyDefeated(236,"dup"+ch,key).Count==0,"cave credit");
        s=Reopen();
        host=Host();
        var remaining=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).Select(x=>x.LayoutInstanceId).ToArray();
        Need(pending.Remove(target.LayoutInstanceId) && remaining.Length==pending.Count && pending.SetEquals(remaining) &&
            Active().Seq==(pending.Count==0?255:2),"cave retained "+target.LayoutInstanceId);
    }
    Need(pending.Count==0,"cave incomplete");
    s=CheckedReport(s,trial,id,1006520,-1,"cave report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"cave saved");
    Console.WriteLine($"PASS cave {job} {order} kills=3 saved=3");
}

void CheckFootprints(string job,string order,QuestCatalog snow,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    var s=Reopen();
    No(s.QuestAccept(Op(),66518,1006520),"footprints required before cave");
    RouteOffer(s,job,snow,66517,1006518,"snow offer",resume);
    int Footstep()=>s.GetQuestSnapshot(Op()).Active.Single(q=>q.Quest==66517).Seq;
    int[] sites=[4301694,4301697,4301701,4301704,4301713];
    for(int i=0;i<sites.Length;i++)
    {
        if(i==2) s=Reopen();
        Need(Footstep()==i+1,"footprint sequence "+i);
        int obj=2002196+i;
        No(s.QuestInteract(Op(),66517,2002681+i,4358197+i),"snow incidental");
        No(s.QuestInteract(Op(),66517,obj,sites[(i+1)%5]),"snow wrong site");
        No(s.QuestInteract(Op(),66517,2002196+(i+1)%5,sites[(i+1)%5]),"snow wrong order");
        Yes(s.QuestInteract(Op(),66517,obj,sites[i]),"snow step "+i);
        No(s.QuestInteract(Op(),66517,obj,sites[i]),"snow repeat");
    }
    Need(Footstep()==6,"footprints completed");
    No(s.QuestComplete(Op(),66517,1006521,-1),"snow talk first");
    Yes(s.QuestTalk(Op(),66517,1006519),"under bridge");
    Need(Footstep()==255,"footprints ready to report");
    s=CheckedReport(s,snow,66517,1006521,-1,"snow report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66517),"snow saved");
    Console.WriteLine($"PASS footprints {job} {order} steps=5 reopen=2 talk=1");
}

var ranges=QuestRangeTable.Load(root);
var bindings=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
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
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,44).Sum(RunService.CareerExperienceToNext));
        No(service.QuestAccept(Op(),66517,1006518),"missing 66516");
        service.QuestGrant(Op(),[66516]);
        var order=SpeechOrders()[i%6];
        CheckFootprints(job,order,catalog,Resume);
        CheckCave(job,order,catalog,Resume);
        Need(bindings.TryGetValue(66519,out var qb62) && qb62.QuestBattleId==62,"continuous QB62 binding");
        CheckRescue62Trial(job,order,catalog,bindings,Resume);
        CheckMarsh(job,order,catalog,Resume);
        bool relayFirst=order.IndexOf('g')<order.IndexOf('m');
        if(relayFirst) CheckRelays(job,order,catalog,Resume);
        else CheckImperialUniform(job,order,catalog,ranges,Resume);
        var branch=Resume().GetQuestSnapshot(Op());
        Need(branch.Completed.Contains(66537)==relayFirst && branch.Completed.Contains(69407)!=relayFirst,
            "only one prerequisite is complete");
        if(relayFirst) CheckImperialUniform(job,order,catalog,ranges,Resume);
        else CheckRelays(job,order,catalog,Resume);
        var ready=Resume().GetQuestSnapshot(Op());
        Need(ready.Completed.Contains(66537) && ready.Completed.Contains(69407),"branches saved");
        Need(ids.Append(66520).All(ready.Completed.Contains) && !ready.Active.Any(),"persisted eight completions");
        Console.WriteLine($"PASS rescue {job} {order} relayFirst={relayFirst}");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
