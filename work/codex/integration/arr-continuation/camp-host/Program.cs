// Adapted from takeover3 CheckCampfire / CheckGuardian. Synthetic 43, trial kit,
// staged positions. Lost, abandoned, timeout are injected. Victory requires real wave deaths.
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
foreach(var name in new[]{"QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK","QB86","DUTY","DUTY_COMBAT","QB_PROMPT","QUEST_EMOTE","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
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
var merged=QuestTrial.Resolve(original,root,sandbox,[66503,69406],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(new[]{66503,69406}.All(id=>catalog.Find(id)?.IsTrial==true),"registration");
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
void EquipTrialKit(RunService s,string job,int level)
{
    var kit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=level &&
        x.ItemLevel<=level && x.AllowedJobs.Contains(job) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
        .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
    var weapon=kit.Single(x=>x.Slot=="weapon");
    foreach(var item in kit.Where(x=>!weapon.OccupiedSlots.Contains(x.Slot!)))
    {
        s.GrantEquipment(Op(),item.Id);
        s.Equip(Op(),item.AsEquipment());
    }
}
Reimagined.Server.FieldWorlds WesternWorld(RunService s,string job,int territory=140)
{
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    return new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==territory?Path.Combine(root,$"data/original-client/spawns/{territory}.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"western-"+job+"-"+Op().Id};
}

string ConfirmFieldDeath(RunService s, Reimagined.Server.FieldWorlds field, QuestHost host,
    string job, System.Numerics.Vector3 feet, int q, int seq, int row, int name, int zone=140)
{
    const string actor="test-character";
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0,string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single(m=>QuestHost.TryEventIdentity(m.Id,out var id,out var step,out var level)
        && (id,step,level,m.BNpcNameId)==(q,seq,row,name));
    // Legacy encounters trust a matching field event. Never credit a synthetic death before combat.
    if(q is 66425 or 69406 or 66518 or 66522 or 66537 or 66538)
    {
        var rejected=s.QuestEventEnemyKill(Op(),q,row,0);
        Need(!rejected.Accepted && rejected.Reason=="wrong-bnpcname","cargo missing identity "+row);
        Need(!host.OnEnemyDefeated(1988,"wrong-name",mob.Id).Any(),"cargo wrong identity "+row);
    }
    else if(q is not (66463 or 66475 or 66446 or 66054 or 66422 or 66345 or 66346 or 66348 or 66357 or 66358 or 66386 or 69401))
    {
        No(s.QuestEventEnemyKill(Op(),q,row,name),"direct kill");
        Need(!host.OnEnemyDefeated(name,"live",mob.Id).Any(),"live "+row);
    }
    Need(!host.OnEnemyDefeated(name,"ambient").Any(),"ambient "+row);
    bool killed=false;
    int seen=0;
    while(tick<60*180 && !killed)
    {
        field.Tick(++tick);
        if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==mob.Id))
            field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),tick,out _);
        foreach(var death in field.KillEvents.Skip(seen).ToArray())
        {
            seen++;
            if(death.MonsterId!=mob.Id) continue;
            var key=death.MonsterId+"-"+death.Generation;
            Need(!host.OnEnemyDefeated(999,key+"-bad",death.MonsterId).Any() &&
                host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat "+row);
            killed=true;
        }
    }
    Need(killed,"western field death "+q+" "+job+" "+row);
    field.Leave(actor,"western-return",tick);
    return mob.Id;
}
void CoastFieldDeath(RunService s,string job,QuestHost originalHost,StoryQuestSpawn spawn)
{
    int area=spawn.TerritoryId, id=spawn.QuestId, row=checked((int)spawn.LayoutInstanceId);
    var field=WesternWorld(s,job,area);
    var feet=new System.Numerics.Vector3((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
    var host=new QuestHost(s,_=>Op(),_=>{},list=>field.SetQuestSpawns("test-character",list,true))
        {StationEventEnemies=true,CurrentTerritory=()=>area,FieldPosition=()=>feet};
    var dead=ConfirmFieldDeath(s,field,host,job,feet,id,spawn.TodoIndex,row,spawn.BNpcNameId,area);
    originalHost.RefreshSpawns();
    Need(!originalHost.OnEnemyDefeated(spawn.BNpcNameId,"stale-"+dead,dead).Any(),"duplicate coastal death "+row);
    Console.WriteLine($"PASS coast death {job} quest={id} zone={area} row={row}");
}

Func<string> Fight(RunService s,string job,QuestBattleInstanceDef def,StoryQuestBattle story,bool companions)
{
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    var world=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[])
        {ClientLoadingHold=false,AutoAttacks=true,NonceSource=()=>"waves-"+job+"-86"};
    world.LevelSync[def.TerritoryTypeId]=def.LevelSync;
    const string who="test-character";
    var career=s.GetCharacter("test-owner",who).Career;
    var launch=new TownLocation(def.HostTerritoryId,1,2,3,.5);
    long tick=1;
    var arena=manorMaps.QuestBattleHost(def.QuestId,def.QuestBattleId,def.TerritoryTypeId,def.HostTerritoryId)
        ?? throw new InvalidDataException("missing battle arena");
    world.StartQuestBattleInstance(career,story,arena,launch,tick,companions);
    return ()=>
    {
        var label=$"QB86 {job}";
        HashSet<int> seen=[];
        string? target=null;
        while(tick<60*300 && world.QuestBattleOutcome(who)==null)
        {
            world.Tick(++tick);
            if(tick%15!=2 || world.QuestBattleOutcome(who)!=null) continue;
            var field=world.View(career,tick)!;
            var view=field.QuestBattle!;
            seen.Add(view.Wave);
            var mob=view.Enemies.FirstOrDefault(x=>x.Wave==view.Wave && x.State!="dead");
            if(mob==null || (mob.MonsterId==target && tick%300!=2)) continue;
            var live=field.Monsters.FirstOrDefault(x=>x.Id==mob.MonsterId);
            var e=story.Enemies.Single(x=>x.Param==mob.Param);
            var position=new System.Numerics.Vector3((float)(live?.X??e.X),(float)(live?.Y??e.Y),(float)(live?.Z??e.Z));
            var collision=arena.Collision;
            var offset=(job=="THM") ? ((tick/300)%4) switch
            {
                0=>new System.Numerics.Vector3(3,0,0), 1=>new System.Numerics.Vector3(0,0,3),
                2=>new System.Numerics.Vector3(-3,0,0), _=>new System.Numerics.Vector3(0,0,-3)
            } : System.Numerics.Vector3.Zero;
            var floor=Reimagined.Server.FieldTerritory.Stand(collision,position+offset,1.5f,2f)
                ?? Reimagined.Server.FieldTerritory.Stand(collision,position,1.5f,6f);
            if(floor==null) continue;
            world.Relocate(who,floor.Value,0,tick);
            if(live==null) continue;
            if(world.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.MonsterId}),tick,out _))
                target=mob.MonsterId;
        }
        var outcome=world.QuestBattleOutcome(who);
        var dead=world.View(career,tick)!.QuestBattle!.Enemies.Count(x=>x.State=="dead");
        string log=$"{label} field={outcome} waves={seen.Count}/{story.Waves.Count} dead={dead}/{story.Enemies.Count} tick={tick} companions={companions} target={target}";

        Console.WriteLine(log);
        Need(world.QuestBattleIssues.Count==0,label+" combat issues");
        Need(outcome!=null && (outcome!="won" || seen.Count==story.Waves.Count && dead==story.Enemies.Count),log);
        tick+=600;
        var result=world.TakeFinishedQuestBattles(tick).Single();
        Need(result.Outcome==outcome && result.Launch==launch && !world.TakeFinishedQuestBattles(tick).Any(),label+" return");
        world.Leave(who,"quest-return",tick,launch);
        return result.Outcome;
    };
}
void CheckCampfire(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService> resume)
{
    RunService Reopen()=>resume();
    const int id=66503, fire=2002189, site=4300218;
    var s=Reopen();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    Func<string>? finish=null;
    bool stage=false;
    int attempt=0;
    QuestBattleInstanceHost MakeBattle()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==330 && def.HostTerritoryId==138 && def.Cfc==379 && def.LevelSync==46 &&
                def.PromptScene==9 && story.Enemies.Count()==22 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,3,4,3,3,3}),"QB86 adapted waves");
            if(stage) finish=Fight(s,job,def,story,comp);
            return (null,new QuestBattleSpot(138,1,2,3,0.5));
        }
    };
    var battle=MakeBattle();
    StationTrial MakeStation()=>new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=battle};
    var st=MakeStation();
    RouteOffer(s,job,trial,id,1006503,"song offer",resume);
    Yes(s.QuestTalk(Op(),id,1006507),"dock");
    No(st.BattleEnter(id,86,1007716,0,0),"no early song");
    Yes(s.QuestTalk(Op(),id,1007716),"briefing");
    No(s.QuestTalk(Op(),id,1007716),"no skip");
    No(s.QuestInteract(Op(),id,fire,site),"no fire bypass");
    No(st.BattleEnter(id,86,0,2002328,4300228),"unmarked object");
    No(st.BattleEnter(id,86,0,fire,4300228),"wrong fire site");
    No(st.BattleEnter(id,86,1007716,0,0),"wrong singer");
    No(st.BattleEnter(id,61,0,fire,site),"wrong instance");
    Yes(st.BattleCheck(id,86,0,fire,site),"campfire check");
    Need(Seq()==3 && battle.TakePendingEnter()==null,"check only");
    foreach(string outcome in new[]{"lost","abandoned","timeout","won"})
    {
        stage=outcome=="won";
        if(stage) attempt++;
        Yes(st.BattleEnter(id,86,0,fire,site),"QB86 enter");
        Need(Seq()==3 && battle.TakePendingEnter()!=null,"QB86 pending");
        var observed=stage ? finish!() : outcome;

        Need(observed==outcome,$"QB86 {job} {observed}");
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(observed=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB86 outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(observed=="won"?4:3),"QB86 retry");
        if(observed=="won") break;
        {
            s=Reopen();
            Need(Seq()==3,"QB86 non-win persisted");
            No(s.QuestComplete(Op(),id,1006497,-1),"QB86 reward before retry");
            battle=MakeBattle();
            st=MakeStation();
            Yes(st.BattleCheck(id,86,0,fire,site),"QB86 retry prompt");
        }
    }
    s=Reopen();
    Need(Seq()==4,$"QB86 no persisted victory after {attempt} attempts {job} {order}");
    Yes(s.QuestTalk(Op(),id,1007716),"ship graveyard");
    Yes(s.QuestTalk(Op(),id,1006503),"lighthouse");
    No(s.QuestComplete(Op(),id,1006497,-1),"need jar");
    Yes(s.QuestHandOver(Op(),id,1006497),"deliver jar");
    s=CheckedReport(s,trial,id,1006497,-1,"song report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(id),"QB86 persisted");
    Console.WriteLine($"PASS campfire {job} {order} saved=4 handover=1");
}
void CheckGuardian(string job,string order,QuestCatalog trial,Func<RunService> resume)
{
    const int id=69406,hedyn=1006710,site=4300667,obj=2002195;
    RunService Reopen()=>resume();
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,1006497,"guardian offer",resume);
    Yes(s.QuestTalk(Op(),id,hedyn),"guardian directions");
    Need(Active().Seq==2 && Active().Counters["UI8BH"]==1,"guardian item");
    No(s.QuestInteract(Op(),id,obj,site),"no menu credit");
    No(s.QuestInteract(Op(),id,obj,site,eventItem:2003020),"wrong guardian item");
    No(s.QuestInteract(Op(),id,obj,4300668,eventItem:2003019),"enemy not the site");
    No(s.QuestEventEnemyKill(Op(),id,4300668,1982),"no early guardian");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"no early spawn");
    Yes(s.QuestInteract(Op(),id,obj,site,eventItem:2003019),"guardian item use");
    No(s.QuestInteract(Op(),id,obj,site,eventItem:2003019),"one guardian only");
    s=Reopen();
    var mob=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id);
    Need(mob is {TerritoryId:148,LayoutInstanceId:4300668,BNpcBaseId:1894,BNpcNameId:1982},"guardian placement");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>148};
    var key="q"+mob.Key+".1";
    No(s.QuestEventEnemyKill(Op(),id,4300668,0),"guardian missing name");
    Need(host.OnEnemyDefeated(1982,"ambient").Count==0 && host.OnEnemyDefeated(1981,"wrong",key).Count==0 &&
        Active().Seq==2,"guardian identity");
    CoastFieldDeath(s,job,host,mob);
    s=Reopen();
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==1 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"guardian crystal");
    No(s.QuestComplete(Op(),id,hedyn,-1),"guardian trade first");
    Yes(s.QuestHandOver(Op(),id,hedyn),"guardian trade");
    s=CheckedReport(s,trial,id,hedyn,-1,"guardian report",resume);
    RouteOffer(s,job,trial,66511,hedyn,"Enterprise offer",resume);
    No(s.QuestComplete(Op(),66511,1006492,0),"Enterprise trade first");
    Yes(s.QuestHandOver(Op(),66511,1006492),"Enterprise trade");
    s=CheckedReport(s,trial,66511,1006492,"agm".IndexOf(order[0]),"Enterprise reward",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66511),"Enterprise saved");
}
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
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,42).Sum(RunService.CareerExperienceToNext));

        No(service.QuestAccept(Op(),66503,1006503),"missing prerequisite");
        service.QuestGrant(Op(),[66499]);
        EquipTrialKit(service,job,42);
        var order=SpeechOrders()[i%6];
        CheckCampfire(job,order,catalog,bindings,Resume);
        CheckGuardian(job,order,catalog,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66499,66503,69406,66511}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
