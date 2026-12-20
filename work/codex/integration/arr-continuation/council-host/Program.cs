// Adapted from takeover3/arr-city-rules CheckImperialUniform and CheckFortEscape.
// Only synthetic prerequisites, field kills and instance outcomes. No combat or network.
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
foreach(var name in new[]{"QUEST_EVENT_ENEMIES","QUEST_RANGE","QUEST_RANGE_FALLBACK","QB63","QB64","QB65","DUTY","DUTY_COMBAT","WORKSHOP_TRIAL","QB_PROMPT","QUEST_EMOTE","ROOM_WARP","SCENES_NEW","QUEST_VARS","QUEST_ALLOW_HANDOVER","QUEST_REPORT_TRADE","QUEST_EOBJ","QUEST_EOBJ_SPAWN"})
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
var merged=QuestTrial.Resolve(original,root,sandbox,[66538,69407,66540,66541,66057,66058],Console.WriteLine);
var catalog=QuestCatalog.LoadTrial(merged,original);
Need(new[]{66538,69407,66540,66541,66057,66058}.All(id=>catalog.Find(id)?.IsTrial==true),"registration");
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
    void Cloth(int name,int basis,int position)
    {
        s.QuestKill(Op(),name);
        s=Reopen();
    }
    int coats=0;
    foreach(char ch in order)
    {
        int row="agm".IndexOf(ch);
        Cloth(1811+row,62+row,0);
        Need(Active(uniform).Counters["UI8BL"]==++coats,"coat retained");
    }
    Need(Active(uniform).Seq==1 && Active(uniform).Counters["UI8BL"]==3 && Active(uniform).Counters["UI8CH"]==0,"three coats");
    Cloth(1809,55,0);
    Need(Active(uniform).Counters["UI8CH"]==1,"first helmet retained");
    Cloth(1810,61,0);
    Need(Active(uniform).Counters["UI8CH"]==2,"second helmet retained");
    Cloth(1809,55,1);
    Need(Active(uniform).Seq==2,"three helmets");
    No(s.QuestHandOver(Op(),uniform,smith),"inspection first");
    Yes(s.QuestHandOver(Op(),uniform,giver),"inspection");
    Yes(s.QuestHandOver(Op(),uniform,smith),"repair");
    s=Reopen();
    No(s.QuestComplete(Op(),uniform,giver,-1),"trade before reward");
    Yes(s.QuestHandOver(Op(),uniform,giver),"return repaired pair");
    Need(trial.Find(uniform)!.Rewards.Items.Select(x=>x.ItemId).Order().SequenceEqual([6223,6224]),"uniform reward pair");
    {
        s=CheckedReport(s,trial,uniform,giver,-1,"uniform report",resume);
        Console.WriteLine($"PASS disguise {job} {order} zone=156 coats=3 helmets=3 items=6223,6224");
    }
    return s;
}
void CheckFortEscape(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,
    RunService s, QuestRangeTable ranges, TravelCatalog rides, Func<RunService> resume)
{
    const int uniform=69407;
    RunService Reopen()=>resume();
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    var originalSlots=s.GetInventorySnapshot(Op()).Slots.Where(x=>x.Container==1000 && x.Slot is 2 or 3 && x.Quantity>0)
        .ToDictionary(x=>x.Slot,x=>x);
    void EquipUniform(int item,int slot)
    {
        var inventory=s.GetInventorySnapshot(Op()).Slots;
        var src=inventory.Single(x=>x.ItemId==item);
        Need(src.Container!=1000,"uniform should start unequipped");
        var worn=inventory.SingleOrDefault(x=>x.Container==1000 && x.Slot==slot)?.ItemId ?? 0;
        var move=s.InventoryOperate(Op(),new InventoryRequest(worn==0 ? "move" : "exchange",src.Container,src.Slot,
            SrcItem:item,DstContainer:1000,DstSlot:slot,DstItem:worn));
        Need(move.Result.Accepted,"equip uniform "+item+": "+move.Result.Reason);
    }
    const int patrol=66540,centurion=1006709;
    RouteOffer(s,job,trial,patrol,1006531,"patrol offer",resume);
    void MissingUniform()
    {
        var denied=s.QuestEmote(Op(),patrol,centurion,59);
        Need(!denied.Accepted && denied.Reason=="disguise-not-equipped" && Active(patrol).Seq==1,"require both uniform slots");
    }
    MissingUniform();
    bool headFirst=order.IndexOf('a')<order.IndexOf('g');
    EquipUniform(headFirst?6223:6224,headFirst?2:3);
    MissingUniform();
    EquipUniform(headFirst?6224:6223,headFirst?3:2);
    s=Reopen();
    var gear=s.GetInventorySnapshot(Op()).Slots.Where(x=>x.Container==1000).ToDictionary(x=>x.Slot,x=>x.ItemId);
    Need(gear.GetValueOrDefault(2)==6223 && gear.GetValueOrDefault(3)==6224,"uniform persisted");
    No(s.QuestTalk(Op(),patrol,centurion),"talk cannot replace salute");
    No(s.QuestEmote(Op(),patrol,1006531,59),"wrong salute target");
    No(s.QuestEmote(Op(),patrol,centurion,11),"wrong salute gesture");
    Need(Active(patrol).Seq==1,"salute pending");
    Yes(s.QuestEmote(Op(),patrol,centurion,59),"imperial salute");
    No(s.QuestEmote(Op(),patrol,centurion,59),"duplicate salute");
    s=Reopen();
    Need(Active(patrol).Seq==2,"salute persisted");
    No(s.QuestInteract(Op(),patrol,2002329,4302067,0,2000771),"bait alone cannot clear battle");
    var station=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{});
    var gate=new QuestHost(s,_=>Op(),_=>{}){StationBattleEnter=station.BattleEnter};
    void Probe(int item,int obj,int row,string reason)
    {
        var msg=new JsonObject{["type"]="quest-op",["op"]="battle-enter",["questId"]=patrol,["questBattleId"]=63,
            ["eobj"]=obj,["instance"]=row};
        if(item!=0) msg["eventItem"]=item;
        var reply=JsonSerializer.SerializeToNode(gate.Handle(msg))!;
        Need(!(bool)reply["accepted"]! && (string?)reply["reason"]==reason && Active(patrol).Seq==2,"bait gate "+reply);
    }
    Probe(0,2002329,4302067,"patrol-item-or-site");
    Probe(2000766,2002329,4302067,"patrol-item-or-site");
    Probe(2000771,2002328,4302067,"patrol-item-or-site");
    Probe(2000771,2002329,4302068,"patrol-item-or-site");
    Probe(2000771,2002329,4302067,"quest-battle-data-incomplete");
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    QuestBattleSpot? launch=null;
    (string?,QuestBattleSpot) Enter(QuestBattleInstanceDef def,StoryQuestBattle story,bool comp,QuestBattleSpot spot)
    {
        launch=spot;
        return (null,spot);
    }

    // Script failure outcomes before injecting one synthetic victory.
    void Outcomes(int battleId,int quest,int seq,int next,Func<QuestBattleInstanceHost> make,
        Action<StationTrial> enter,Action<StationTrial> verify,Action<StationTrial>? busy=null)
    {
        foreach(string expected in new[]{"lost","abandoned","timeout","won"})
        {
            string label="QB"+battleId;
            var fight=make();
            var stationHost=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=fight};
            verify(stationHost);
            Need(fight.TakePendingEnter()==null && Active(quest).Seq==seq,label+" check only");
            launch=null;
            enter(stationHost);
            Need(Active(quest).Seq==seq && fight.TakePendingEnter()!=null && fight.TakePendingEnter()==null,label+" pending");
            busy?.Invoke(stationHost);
            var result=fight.Result(expected)!.Value;
            bool won=expected=="won";
            Need(result.Quest.Count==(won?1:0) && result.Quest.All(x=>x.Accepted),label+" outcome");
            Need(fight.Result("won")==null && launch!=null && Active(quest).Seq==(won?next:seq),
                label+" duplicate or advancement");
            VerifyFortReturn(fight,battleId,launch!);
            s=Reopen();
            Need(Active(quest).Seq==(won?next:seq),label+" persisted stage");
        }
    }

    QuestBattleInstanceHost Make63()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==308 && def.HostTerritoryId==156 && def.Cfc==357 && def.LevelSync==50 &&
                def.PromptScene==12 && story.Enemies.Count()==9 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,3}),"QB63 adapted waves");
            return Enter(def,story,comp,new QuestBattleSpot(156,-169.839,14.135,-609.446,0.5));
        }
    };
    var st=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=Make63()};
    No(s.QuestComplete(Op(),patrol,1006555,-1),"QB63 early reward");
    No(st.BattleCheck(patrol,63,1006553,2002329,4302067),"QB63 stray actor");
    No(st.BattleEnter(patrol,63,0,2002329,4302067),"QB63 no item");
    Outcomes(63,patrol,2,255,Make63,
        h=>Yes(h.BattleEnter(patrol,63,0,2002329,4302067,2000771),"QB63 enter"),
        h=>Yes(h.BattleCheck(patrol,63,0,2002329,4302067),"QB63 check"),
        h=>No(h.BattleEnter(patrol,63,0,2002329,4302067,2000771),"QB63 busy"));
    s=Reopen();
    Need(Active(patrol).Seq==255,"QB63 victory persisted");
    No(s.QuestComplete(Op(),patrol,1006531,-1),"QB63 wrong report");
    s=CheckedReport(s,trial,patrol,1006555,-1,"QB63 report",resume);
    var done=Reopen().GetQuestSnapshot(Op()).Completed;
    Need(done.Contains(66537) && done.Contains(uniform) && done.Contains(patrol),"patrol saved");
    const int core=66541, mechanic=1006557;
    s=Reopen();
    No(s.QuestAccept(Op(),core,1006530),"guide cannot issue core");
    RouteOffer(s,job,trial,core,1006555,"core offer",resume);
    No(s.QuestHandOver(Op(),core,mechanic),"early core");
    Yes(s.QuestTalk(Op(),core,mechanic),"core request");
    Need(Active(core).Seq==2 && Active(core).Counters.GetValueOrDefault("UI8BH")==0,"no core before guild");
    Yes(s.QuestTalk(Op(),core,1004093),"guild supplies core");
    s=Reopen();
    Need(Active(core).Seq==3 && Active(core).Counters.GetValueOrDefault("UI8BH")==1,"core retained");
    No(s.QuestTalk(Op(),core,mechanic),"core requires trade");
    No(s.QuestHandOver(Op(),core,1006530),"wrong recipient");
    Yes(s.QuestHandOver(Op(),core,mechanic),"deliver core");
    No(s.QuestHandOver(Op(),core,mechanic),"duplicate core");
    s=Reopen();
    Need(Active(core).Seq==4 && Active(core).Counters.GetValueOrDefault("UI8BH")==0,"core delivered once");
    s.AttachTravel(rides);
    s.AttachQuestRange(ranges);
    var beforeRide=s.TravelSync(Op());
    var start=new System.Numerics.Vector3(-57.716f,3.801f,-636.662f);
    var context=new TravelCtx(156,false);
    TravelOutcome Ride()=>s.BoardWorkshopRide(Op(),1006559,context,start);
    Need(!s.Mount(Op(),14,context).Accepted,"event mount not permanent");
    Need(!s.BoardWorkshopRide(Op(),1006559,new TravelCtx(156,true),start).Accepted &&
         !s.BoardWorkshopRide(Op(),1006559,context,start+new System.Numerics.Vector3(10,0,0)).Accepted &&
         !s.BoardWorkshopRide(Op(),1006560,context,start).Accepted,"ride gate");
    No(s.QuestTalk(Op(),core,1006559),"no talk shortcut");
    Need(Ride() is {Accepted:true,Mounted:14} && Active(core).Seq==5 && !Ride().Accepted,"ride starts once");
    System.Numerics.Vector3[] stops=[new(-169.7473f,14.21898f,-610.08f),new(-227.0037f,13.91891f,-669.4964f),new(-66.02948f,3.733638f,-633.1479f)];
    for(int index=0;index<3;index++)
    {
        int row=4322856+index;
        var point=stops[index];
        No(s.QuestTalk(Op(),core,1006559),"no talk through ride");
        No(s.QuestRange(Op(),core,4322856+(index+1)%3,156,point),"out of order");
        No(s.QuestRange(Op(),core,row,155,point),"wrong field");
        No(s.QuestRange(Op(),core,row,156,point+new System.Numerics.Vector3(3,0,0)),"ride radius");
        No(s.QuestRange(Op(),core,row,156,point+new System.Numerics.Vector3(0,2,0)),"ride height");
        if(index==1) Need(s.TravelSync(Op()).Mounts.SequenceEqual(beforeRide.Mounts),"session reset");
        else Need(s.Dismount(Op()).Accepted,"ride interruption");
        No(s.QuestRange(Op(),core,row,156,point),"cannot walk");
        Need(Ride().Accepted && Active(core).Seq==5+index,"resume same checkpoint");
        var checkpoint=new QuestHost(s,_=>Op(),_=>{}){CurrentTerritory=()=>156,FieldPosition=()=>point};
        var reply=JsonSerializer.SerializeToNode(checkpoint.Handle(new JsonObject
            {["type"]="quest-op",["op"]="range",["questId"]=core,["levelRow"]=row}))!;
        Need((bool)reply["accepted"]! && Active(core).Seq==6+index,"ride checkpoint "+reply);
        No(s.QuestRange(Op(),core,row,156,point),"duplicate checkpoint");
    }
    Need(!s.Dismount(Op()).Accepted && !Ride().Accepted && s.TravelSync(Op()).Mounts.SequenceEqual(beforeRide.Mounts),"end ride");
    s=Reopen();
    Yes(s.QuestTalk(Op(),core,1006559),"ride report");
    No(s.QuestEmote(Op(),core,1006559,41),"welcome target");
    No(s.QuestEmote(Op(),core,1006561,59),"wrong gesture on armor");
    Yes(s.QuestEmote(Op(),core,1006561,41),"welcome armor");
    Need(Active(core).Seq==10,"before QB64");
    QuestBattleInstanceHost Make64()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==309 && def.HostTerritoryId==156 && def.Cfc==358 && def.LevelSync==50 &&
                def.PromptScene==44 && story.Enemies.Count()==4 && story.Enemies.Select(x=>x.Wave).Distinct().Count()==1,"QB64 adapted wave");
            return Enter(def,story,comp,new QuestBattleSpot(156,-60.117,3.081,-641.34,0.5));
        }
    };
    var host64=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=Make64()};
    No(s.QuestTalk(Op(),core,1006560),"QB64 no talk bypass");
    No(s.QuestComplete(Op(),core,1006555,-1),"QB64 early report");
    No(host64.BattleEnter(core,64,1006559,0,0),"QB64 wrong actor");
    No(host64.BattleEnter(core,63,1006560,0,0),"QB64 wrong battle");
    Outcomes(64,core,10,255,Make64,
        h=>Yes(h.BattleEnter(core,64,1006560,0,0),"QB64 enter"),
        h=>Yes(h.BattleCheck(core,64,1006560,0,0),"QB64 check"));
    s=Reopen();
    No(s.QuestComplete(Op(),core,1006530,-1),"QB64 guide cannot reward");
    s=CheckedReport(s,trial,core,1006555,-1,"QB64 report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(core),"QB64 persisted");
    const int escape=66057, officer=1007611, biggs=1006562, cid=1007537;
    RouteOffer(s,job,trial,escape,1006555,"escape offer",resume);
    void RemoveUniform(int item,int slot)
    {
        var used=s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId!=0).Select(x=>(x.Container,x.Slot)).ToHashSet();
        var empty=InvContainers.Bags.SelectMany(bag=>Enumerable.Range(0,InvContainers.BagSize).Select(i=>(bag,i)))
            .First(cell=>!used.Contains(cell));
        Need(s.InventoryOperate(Op(),new InventoryRequest("move",1000,slot,SrcItem:item,
            DstContainer:empty.bag,DstSlot:empty.i)).Result.Accepted,"remove uniform");
    }
    RemoveUniform(6223,2);
    No(s.QuestTalk(Op(),escape,cid),"no helmet");
    EquipUniform(6223,2);
    RemoveUniform(6224,3);
    No(s.QuestTalk(Op(),escape,cid),"no jacket");
    EquipUniform(6224,3);
    Yes(s.QuestTalk(Op(),escape,cid),"escape disguised");
    No(s.QuestEmote(Op(),escape,officer,59),"officer before guards");
    int intel=0;
    foreach(char ch in order)
    {
        int guard=1006567+"agm".IndexOf(ch);
        No(s.QuestTalk(Op(),escape,guard),"talk cannot replace guard salute");
        No(s.QuestEmote(Op(),escape,guard,41),"guard wrong gesture");
        Yes(s.QuestEmote(Op(),escape,guard,59),"guard salute");
        No(s.QuestEmote(Op(),escape,guard,59),"duplicate guard");
        s=Reopen();
        if (++intel<3)
        {
            var progress=Active(escape);
            Need(progress.Seq==2 && progress.Counters.GetValueOrDefault("UI8AH")==intel,"intel count");
            foreach(var (letter,flag) in new[]{('a',"UI8BL"),('g',"UI8AL"),('m',"UI8BH")})
                Need(progress.Counters.GetValueOrDefault(flag)==(order.IndexOf(letter)<intel?1:0),"intel flag "+flag);
        }
    }
    Need(Active(escape).Seq==3 && Active(escape).Counters.GetValueOrDefault("UI8BH")==0,"guard flag is not key");
    No(s.QuestHandOver(Op(),escape,biggs),"key not received");
    RemoveUniform(6223,2);
    No(s.QuestEmote(Op(),escape,officer,59),"no helmet for officer");
    EquipUniform(6223,2);
    Yes(s.QuestEmote(Op(),escape,officer,59),"receive key");
    No(s.QuestEmote(Op(),escape,officer,59),"no second key");
    s=Reopen();
    Need(Active(escape).Seq==4 && Active(escape).Counters.GetValueOrDefault("UI8BH")==1,"key persisted");
    No(s.QuestHandOver(Op(),escape,cid),"wrong key recipient");
    No(s.QuestTalk(Op(),escape,biggs),"key requires trade");
    Yes(s.QuestHandOver(Op(),escape,biggs),"deliver key");
    No(s.QuestHandOver(Op(),escape,biggs),"duplicate key");
    s=Reopen();
    Need(Active(escape).Seq==5 && Active(escape).Counters.GetValueOrDefault("UI8BH")==0,"key spent");
    const int tower=2002376, door=4305420, minfilia=1006573;
    QuestBattleInstanceHost Make65()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens("companions"))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==305 && def.HostTerritoryId==156 && def.Cfc==352 && def.LevelSync==50 &&
                def.PromptScene==35 && story.Enemies.Count()==21 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,15}),"QB65 adapted waves");
            return Enter(def,story,comp,new QuestBattleSpot(335,-427.737,-0.763,-273.819,0.5));
        }
    };
    var host65=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=Make65()};
    No(s.QuestInteract(Op(),escape,tower,door),"tower cannot bypass battle");
    No(s.QuestRoomArrival(Op(),escape,130),"tower no early arrival");
    No(host65.BattleEnter(escape,65,1006531,0,0),"tower wrong actor");
    No(host65.BattleEnter(escape,65,0,tower,door+1),"tower wrong placement");
    No(host65.BattleEnter(escape,64,0,tower,door),"tower wrong battle");
    Outcomes(65,escape,5,6,Make65,
        h=>Yes(h.BattleEnter(escape,65,0,tower,door),"QB65 enter"),
        h=>Yes(h.BattleCheck(escape,65,0,tower,door),"QB65 check"));
    s=Reopen();
    No(s.QuestComplete(Op(),escape,minfilia,-1),"arrival before report");
    No(s.QuestRoomArrival(Op(),escape,335),"no report at tower");
    Yes(s.QuestRoomArrival(Op(),escape,130),"airship landing");
    No(s.QuestRoomArrival(Op(),escape,130),"landing once");
    No(s.QuestComplete(Op(),escape,cid,-1),"wrong report");
    // Return the earned uniform to the bag and restore the same owned
    // equipment. No items, levels or knowledge of a later quest are granted.
    {
        foreach(var (slot,item) in new[]{(2,6223),(3,6224)})
        {
            if(!originalSlots.TryGetValue(slot,out var old)) { RemoveUniform(item,slot); continue; }
            var stored=s.GetInventorySnapshot(Op()).Slots.First(x=>x.Container!=1000 && x.Quantity>0 &&
                x.ItemId==old.ItemId && x.Hq==old.Hq && x.Condition==old.Condition);
            var move=s.InventoryOperate(Op(),new InventoryRequest("exchange",stored.Container,stored.Slot,
                SrcItem:old.ItemId,DstContainer:1000,DstSlot:slot,DstItem:item));
            Need(move.Result.Accepted,"restore uniform slot "+slot+" "+move.Result.Reason);
        }
        s=Reopen();
        var bag=s.GetInventorySnapshot(Op()).Slots;
        Need(bag.Count(x=>x.Quantity>0 && x.Container!=1000 && x.ItemId is 6223 or 6224)==2,"uniform returned to inventory");
    }
    const int council=66058,usher=1001821,sandsLeader=1006690;
    No(s.QuestAccept(Op(),council,minfilia),"council before escape report");
    s=CheckedReport(s,trial,escape,minfilia,-1,"escape report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(escape),"escape saved");
    s=Reopen();
    No(s.QuestAccept(Op(),council,sandsLeader),"wrong Minfilia");
    RouteOffer(s,job,trial,council,minfilia,"council accepted",resume);
    No(s.QuestComplete(Op(),council,sandsLeader,-1),"meeting pending");
    No(s.QuestTalk(Op(),council,minfilia),"wrong usher");
    Yes(s.QuestTalk(Op(),council,usher),"meeting");
    s=Reopen();
    Need(Active(council).Seq==255,"meeting persisted");
    No(s.QuestComplete(Op(),council,minfilia,-1),"old Minfilia");
    s=CheckedReport(s,trial,council,sandsLeader,-1,"council report",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(council),"council saved");
    Console.WriteLine($"PASS council {job} {order} ride=3 salutes=3 landing=130 restored=1");
}
var ranges=QuestRangeTable.Load(root);
var rides=TravelCatalog.Load(Path.Combine(root,"data/original-client/travel"));
var table=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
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
        service.GrantCareerExperience(Op(),job,Enumerable.Range(1,45).Sum(RunService.CareerExperienceToNext));
        var order=SpeechOrders()[i%6];
        service.QuestGrant(Op(),[66522]);
        No(service.QuestAccept(Op(),66540,1006531),"missing both prerequisites");
        var equipped=CheckImperialUniform(job,order,catalog,ranges,Resume);
        No(equipped.QuestAccept(Op(),66540,1006531),"missing 66537");
        equipped.QuestGrant(Op(),[66537]);
        CheckFortEscape(job,order,catalog,table,equipped,ranges,rides,Resume);
        var snap=Resume().GetQuestSnapshot(Op());
        Need(new[]{66538,69407,66540,66541,66057,66058}.All(q=>snap.Completed.Contains(q)) && !snap.Active.Any(),"progress after reload");
    }
    finally {current?.Dispose();}
}
Console.WriteLine($"PASS {jobs.Length} jobs, {asserts} checks, {reloads} store opens");
return 0;
}
catch(Exception e) { Console.Error.WriteLine(e); return 1; }
