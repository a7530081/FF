using System.Numerics;
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

// No Program.Main, Serve, listener, existing character, privileged battle event, or supplied save path.
if (args.Length is <2 or >3 || args.Length==3 && args[2] is not ("control" or "success" or "wipe") || args[1]!="source" && !System.Text.RegularExpressions.Regex.IsMatch(args[1],"^v2-[a-z0-9_-]{8}$"))
    throw new InvalidDataException("use check.ps1 [-Stage <stage>] [-Case control|success|wipe|all]");
var root=Path.GetFullPath(args[0]);
var output=new DirectoryInfo(Environment.CurrentDirectory);
if (output.Parent?.FullName!=Path.GetFullPath(Path.Combine(root,"work/e27/suite/results")) ||
    !output.Name.StartsWith("thunder-host-",StringComparison.Ordinal) ||
    !Guid.TryParseExact(output.Name["thunder-host-".Length..],"N",out _) ||
    output.Attributes.HasFlag(FileAttributes.ReparsePoint) || output.Parent.Attributes.HasFlag(FileAttributes.ReparsePoint))
    throw new InvalidDataException("expected a private suite directory");
var stage=args[1];
var mode=args.Length==3?args[2]:"control";
bool phased=mode!="control",preventClear=mode=="wipe";
var manifest=stage=="source" ? null :
    JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/e27/suite",stage,"package/manifest.json")))
        ?? throw new InvalidDataException("missing stage manifest");
var hashes=new SortedDictionary<string,string>();
foreach(var name in new[]{"OriginalFront","Server","Runs","Combat","Geometry"})
{
    var component=Assembly.Load("Reimagined."+name);
    var file="Reimagined."+name+".dll";
    if (!string.Equals(component.Location,Path.Combine(AppContext.BaseDirectory,file),StringComparison.OrdinalIgnoreCase))
        throw new InvalidDataException("unexpected host assembly "+file);
    using var bytes=File.OpenRead(component.Location);
    var digest=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes)).ToLowerInvariant();
    if (manifest!=null && !string.Equals(digest,(string?)manifest["sha256"]?[file],StringComparison.OrdinalIgnoreCase))
        throw new InvalidDataException("unexpected host digest "+file);
    hashes.Add(file,digest);
}
var path=Path.Combine(output.FullName,"fixture-"+Guid.NewGuid().ToString("N"));
if (Directory.Exists(path) || File.Exists(path)) throw new InvalidDataException("fixture exists");
Directory.CreateDirectory(path);
var saved=Console.Out;
using var log=new StreamWriter(Path.Combine(path,"host.log")) { AutoFlush=true };
Console.SetOut(log);
foreach (var key in Environment.GetEnvironmentVariables().Keys.OfType<string>().Where(k=>k.StartsWith("OF_")))
    Environment.SetEnvironmentVariable(key,null);
foreach (var flag in new[]{"EXPANSION_TERRAIN","DUTY","DUTY_COMBAT","DUTY_DIFFICULTY","DUTY_ITEM_SYNC",
    "SCENES_NEW","QUEST_RANGE","QUEST_RANGE_FALLBACK","QUEST_VARS","QUEST_ALLOW_HANDOVER","DUTY_COMPANION_DODGE"})
    Environment.SetEnvironmentVariable("OF_"+flag,"1");
Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69421");
if(phased) Environment.SetEnvironmentVariable("OF_THUNDER_PHASES","1");
const string actor="fresh-thunder", job="THM";
const int quest=69421;
int checks=0;
long serial=0;
Operation Op()=>new("thunder-host-"+ ++serial,Bridge.Owner,actor);
void Need(bool ok,string message)
{
    if (!ok) throw new InvalidDataException(message);
    checks++;
}
T Read<T>(Bridge h,string key)=>(T)typeof(Bridge).GetField(key,BindingFlags.Instance|BindingFlags.NonPublic)!.GetValue(h)!;
Bridge Open(int territory)
{
    var settings=new Args(root,path,0,territory,true,0,false,"Thunder trial",false,ClientTimed:false,NativeMove:false)
        {ExplicitTerritory=true};
    var h=new Bridge(settings){QuestTrialIds=QuestTrial.FromEnvironment()};
    h.Load();
    h.Drain();
    h.Handle(new JsonObject { ["type"]="hello" });
    var entered=h.Drain().Select(v=>JsonNode.Parse(v)!).Single(m=>(string?)m["type"]=="entered");
    Need(h.CharacterId==actor && (int?)entered["territory"]==territory && (int?)entered["level"]==51 &&
        (string?)entered["jobId"]==job,"entry "+entered.ToJsonString()[..Math.Min(150,entered.ToJsonString().Length)]);
    h.Handle(new JsonObject { ["type"]="ready" });
    h.Drain();
    return h;
}
JsonObject Ask(Bridge host,string type,JsonObject body,string response)
{
    long ctx=++serial;
    body["type"]=type;
    body["ctx"]=ctx;
    host.Handle(body);
    var reply=host.Drain().Select(v=>JsonNode.Parse(v)!.AsObject()).Single(m=>
        (string?)m["type"]==response && (m["ctx"]==null || (long?)m["ctx"]==ctx));
    return reply;
}
static bool Ok(JsonObject reply) => (bool?)reply["accepted"]==true;
void Accept(JsonObject reply) => Need(Ok(reply),"refused "+reply.ToJsonString());
void Place(Bridge h,Vector3 site)
{
    // This is an explicit position fixture. NPC access checks and range adjudication are live.
    h.StudyPlaceRulesPlayer(site);
    Need(h.StudyPlayerFeet() is {} feet && Vector3.Distance(feet,site)<2f,"position "+site);
}
string Local(string file)=>Path.Combine(root,"data/original-client",file);

try
{
    var folder=Local("duties");
    var review=DutyCatalog.Load(folder,false,thunderTrial:true).Duties[77];
    Need(review is {ThunderCombat:null,ThunderObservation:not null,FieldFinalOnly:true},"observation-only catalogue");
    bool rejected=false;
    try { DutyCatalog.Load(folder,false,thunderTrial:true,thunderCombat:true); }
    catch(InvalidDataException) { rejected=true; }
    Need(rejected,"mixed candidate and combat catalogue");
    var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
    var itemFile=Local("items/items.json");
    var items=ItemCatalog.Load(itemFile);
    var shops=ShopCatalog.Load(Local("items/shops.json"),itemFile);
    shops.RegisterWeapons(items,skills);
    using var npcs=JsonDocument.Parse(File.ReadAllBytes(Local("npcs/397.json")));
    var npc=npcs.RootElement.GetProperty("npcs").EnumerateArray().Single(n=>n.GetProperty("enpcBaseId").GetInt32()==1011228);
    Need(npc.GetProperty("instanceId").GetInt32()==5787344 && npc.GetProperty("spawn").GetProperty("policy").GetString()=="standing","merchant");
    var pos=npc.GetProperty("position");
    var cart=new List<(int Slot,int Shop,int Index,int Item,int Price)>();
    foreach(int slot in new[]{0,2,3,4,6,7})
    {
        int shopId=slot==0 ? 262520 : 262522;
        var shop=shops.Find(shopId)!;
        Need(shop.QuestGate==null && npc.GetProperty("handlers").EnumerateArray().Any(h=>
            h.GetProperty("kind").GetString()=="GilShop" && h.GetProperty("handlerId").GetInt32()==shopId &&
            h.GetProperty("shopId").GetInt32()==shopId),"shop "+shopId);
        var piece=shop.Items.Select((v,index)=>(index,v.Price,row:items.Find(v.Item)!))
            .Where(i=>i.Price>0 && i.row.ItemLevel==115 && i.row.LevelEquip<=51 && items.UsableBy(i.row,job) &&
                i.row.Slots.SequenceEqual(new[]{slot}) && i.row.TwoHanded==(slot==0))
            .OrderBy(i=>i.Price).ThenBy(i=>i.index).First();
        cart.Add((slot,shopId,piece.index,piece.row.Id,piece.Price));
    }
    long budget=cart.Sum(c=>c.Price);
    var profiles=Path.Combine(path,"careers.json");
    Need(!File.Exists(profiles),"new character only");
    using (var prepare=new RunService(skills,profiles,CombatCapabilities.Supports,saveMode:SaveMode.Deferred){OriginalKitRuns=true})
    {
        prepare.CreateCharacter(Op(),job);
        prepare.GrantCareerExperience(Op(),job,Enumerable.Range(1,50).Sum(RunService.CareerExperienceToNext));
        prepare.AttachItems(items,StarterData.Load(root));
        Need(prepare.ChangeGil(Op(),budget-prepare.GetInventorySnapshot(Op()).Gil).Result.Accepted,"budget");
    }

    using (var h=Open(397))
    {
        Need(!Read<DutyHost>(h,"dutyHost").Catalog.Duties.ContainsKey(77),"trial off");
        Place(h,new(pos[0].GetSingle()+1,pos[1].GetSingle(),pos[2].GetSingle()));
        JsonObject Inventory()=>Ask(h,"inv-sync",new(),"inv");
        Need((long?)Inventory()["gil"]==budget,"budget at merchant");
        const int set=InvContainers.Equipped;
        long left=budget;
        foreach(var (slot,shop,index,item,price) in cart)
        {
            var purchase=Ask(h,"shop-op",new(){["op"]="buy",["qty"]=1,["shopId"]=shop,["index"]=index,["item"]=item},"shop-result");
            Accept(purchase);
            left-=price;
            Need((int?)purchase["item"]==item && (long?)purchase["total"]==price && (long?)purchase["gil"]==left,"purchase "+item);
            var bag=Inventory()["slots"]!.AsArray();
            var source=bag.Single(p=>(int?)p!["item"]==item)!;
            var old=bag.SingleOrDefault(p=>(int?)p!["c"]==set && (int?)p["s"]==slot);
            Accept(Ask(h,"inv-op",new(){["op"]=old==null?"move":"exchange",["srcC"]=(int)source["c"]!,
                ["srcS"]=(int)source["s"]!,["srcItem"]=item,["srcQ"]=1,["dstC"]=set,["dstS"]=slot,
                ["dstItem"]=(int?)old?["item"]??0},"inv-result"));
        }
        var bagEnd=Read<RunService>(h,"runs").GetInventorySnapshot(Op());
        Need(bagEnd.Gil==0 && bagEnd.ItemLevel==67 && cart.All(c=>bagEnd.Slots.Any(s=>s.Container==set &&
            s.Slot==c.Slot && s.ItemId==c.Item && s.Quantity==1)),"i67 on new character");
        saved.WriteLine($"PASS trial off, fresh 51 {job}, merchant 1011228, 6 shop + equip transactions, i67, spent {budget} gil");
    }

    Environment.SetEnvironmentVariable("OF_DUTY_THUNDER_TRIAL","1");
    using var bridge=Open(152);
    var fields=Read<FieldWorlds>(bridge,"fields");
    var runs=Read<RunService>(bridge,"runs");
    var host=Read<DutyHost>(bridge,"dutyHost");
    Need(host.Catalog.Duties.GetValueOrDefault(77) is {ThunderCombat:not null,ThunderObservation:null} &&
         host.CanEnterField(host.Catalog.Duties[77]),"missing combat registration");
    Need(runs.GetInventorySnapshot(Op()).ItemLevel==67,"equipment persistence");
    JsonObject Duty(string operation,JsonObject? body=null)
    {
        var m=body??new();
        m["op"]=operation; m["cfc"]=77; m["territory"]=374; m["instanceContentRow"]=20022;
        return Ask(bridge,"duty-op",m,"duty-result");
    }
    JsonObject Quest(string op,int seq,int scene,int npcId=0,int placement=0) =>
        Ask(bridge,"quest-op",new(){["questId"]=quest,["op"]=op,["seq"]=seq,["scene"]=scene,["npc"]=npcId,
            ["instance"]=placement,["territory"]=152,["result"]=1,["choice"]=-1,
            ["listener"]=op switch {"range"=>5000000,"scene-finished"=>5020000,_=>npcId},
            ["levelRow"]=op=="range" ? 8361398 : 0,["cfcId"]=op=="duty-cleared" ? 77 : 0},"quest-result");
    Career Career()=>runs.GetCharacter(Bridge.Owner,actor).Career;
    QuestProgress Step()=>Career().ClientQuests!.Active[quest];
    void Ready()
    {
        bridge.Handle(new JsonObject {["type"]="ready"});
        bridge.Drain();
    }
    Need(!host.Unlocked().Contains(77) && !Ok(Duty("register")),"no premature unlock");
    runs.QuestGrant(Op(),[66984]); // setup prerequisite only; no 69421 or battle result is granted
    Vector3 issuer=new(22.887f,-3.774f,211.170f);
    Place(bridge,issuer); Accept(Quest("accept",0,1,1009097,4841613));
    Need(!Ok(Quest("talk",1,2,1009098,4867981)) && Step().Seq==1,"remote NPC");
    Place(bridge,new(262.721f,-8.996f,-77.906f)); Accept(Quest("talk",1,2,1009098,4867981));
    Place(bridge,new(193.598f,-22.343f,-399.890f)); Accept(Quest("talk",2,4,1033555,8361396));
    Place(bridge,new(106.883f,-27.519f,-366.368f)); Accept(Quest("talk",3,6,1009119,4841604));
    Need(!Ok(Quest("range",4,12,0,8361398)) && !Ok(Duty("register")) && Step().Seq==4,"remote range");
    var trigger=new Vector3(197.866f,-27.612f,-221.861f);
    var approach=FieldTerritory.Stand(fields.Territories[152].Map.Collision,trigger)
        ?? throw new InvalidDataException("no floor near 8361398");
    Need(Math.Abs(approach.Y-trigger.Y)<=4 && Vector3.Distance(approach,trigger)<=5,"approach outside cylinder");
    Place(bridge,approach); Accept(Quest("range",4,12,0,8361398));
    Need(host.Unlocked().Contains(77) && Step() is {Seq:5,ThunderArrived:true},"range unlock");
    saved.WriteLine("PASS quest 69421 accept, 3 talks, local range 8361398, finder 77 unlock");
    var spawns=fields.Territories[374].Spawns;
    var target=spawns.Single(m=>m.InstanceId==4712010);
    var guards=spawns.Where(m=>m!=target).ToArray();
    Need(guards.Length==(phased?3:0) && guards.All(g=>g is {BNpcBaseId:2989,BNpcNameId:2833,Template:{IsBoss:false,Attacks:[{ActionId:2282}]}}),
        "unexpected guardian definitions");
    var ids=guards.Select(g=>g.InstanceId).ToArray();
    if(phased)
    {
        Need(ids.SequenceEqual([907729891L,907729892L,907729893L]),"guardian ids");
        var phaseInfo=typeof(FieldWorlds).GetMethod("ThunderPhaseManifest",BindingFlags.Static|BindingFlags.NonPublic)!;
        var details=JsonSerializer.SerializeToNode(phaseInfo.Invoke(null,[fields.Territories[374]]))!;
        Need((int?)details["trigger"]==60 && (int?)details["judgment"]==2279 &&
            details["guardians"]!.AsArray().Select(g=>(long)g!["site"]!).SequenceEqual(ids) &&
            details["guardians"]!.AsArray().All(g=>(bool?)g!["held"]==true && (int?)g!["baseId"]==2989 &&
                (int?)g!["nameId"]==2833 && g!["actions"]!.AsArray().Count==1 && (int?)g!["actions"]![0]==2282),
            "host phase manifest");
    }
    DutySession Enter()
    {
        Accept(Duty("register"));
        var started=Duty("commence"); Accept(started);
        Ready();
        var active=host.Active!;
        Need(bridge.InDutyWorld && fields.TerritoryOf(actor)==374 && fields.PartyAlive(actor)==(8,8) &&
            DutyParty.HasFullParty(active.Party,8) && active.Instance==Step().ThunderInstance && active.Phase==DutyPhase.Entered &&
            fields.DirectorMobs(actor).Single(m=>m.InstanceId==4712010) is {InstanceId:4712010,Dead:false,Held:false,Percent:100},"initial live roster");
        if(phased) Need(fields.DirectorMobs(actor).Count(g=>ids.Contains(g.InstanceId) && g.Held && g.Dead)==3 &&
            fields.ReleasePlacements(actor,ids,active.StartedTick)==0,"early guardian release");
        return active;
    }
    JsonObject Raw()=>Duty("event",new(){["kind"]="boss-down",["bnpcName"]=2832});
    var first=Enter();
    Need(!Ok(Raw()) && !Ok(Quest("duty-cleared",5,0)) && !first.DirectorCleared(first.Instance,374,20022) &&
        host.OnInstanceDefeat(374,2832,false,first.StartedTick,4712010,2987)==null &&
        !first.ThunderDefeatObserved && !first.ThunderFieldCleared && Step().Seq==5,"spoofed clear");
    Accept(Duty("abandon")); Ready();
    Need(!bridge.InDuty && !bridge.InDutyWorld && fields.TerritoryOf(actor)==152 && !host.Cleared.Contains(77) &&
        Step().Seq==5 && !Ok(Quest("scene-finished",6,18,0,374)),"abandon without progress");
    // Spatial survey only. These are reported samples rather than spawn anchors.
    using (var raw=JsonDocument.Parse(File.ReadAllBytes(Local("duties/cfc-77.json"))))
    {
        var samples=raw.RootElement.GetProperty("observedOnlyNames").EnumerateArray().Single(g=>
            g.GetProperty("bnpcBase").GetInt32()==2989 && g.GetProperty("bnpcNameId").GetInt32()==2833)
            .GetProperty("samples").EnumerateArray().Select(p=>new Vector3(p[0].GetSingle(),p[1].GetSingle(),p[2].GetSingle())).Distinct();
        var geometry=fields.Territories[374].Map.Collision;
        var eye=1.4f*Vector3.UnitY;
        foreach (var point in samples)
        {
            var floor=FieldTerritory.Stand(geometry,point);
            var result=floor is {} stand ? $"distance={Vector3.Distance(point,stand):F3}m sight={geometry.World.HasLineOfSight(stand+eye,target.Home+eye)}" : "none";
            saved.WriteLine($"OBS 2989 {point} {result}");
        }
    }
    int tps=CombatWorld.TicksPerSecond;
    void Approach(int i)
    {
        if (!bridge.DutyInCombat && i%6==0 && i<6*tps)
        {
            var progress=Math.Min(1,(i+6)/(3.0*tps));
            bridge.Handle(new JsonObject{["type"]="pos",["x"]=5.0262*(1-progress),["y"]=75.0,
                ["z"]=16.0393-12*progress,["rot"]=Math.PI});
        }
    }
    var session=Enter();
    Need(target.Template.MaxHealth==349520,"expected the local eight-player estimate");
    Need(session.Instance!=first.Instance && !Ok(Duty("leave",new(){["instance"]=first.Instance})),"stale instance");
    saved.WriteLine($"PASS 152 > 374 > 152 abandon, spoof and stale session denied, re-entered with 8/8, HP {target.Template.MaxHealth}");
    int ticks=0,awards=0,updates=0;
    bool combat=false,wounded=false;
    int shieldTicks=0,guardStart=-1,guardEnd=-1,judgedAt=-1;
    int judgmentCount=0,drainTicks=0;
    string? judgmentInstance=null;
    var judgmentTargets=new HashSet<string>();
    var origins=new HashSet<string>();
    var casts=new Dictionary<int,double>();
    var resolved=new HashSet<int>();
    // The field publishes wipes immediately. The bridge batches visual effects every other tick.
    while(ticks<360*tps && session.Phase==DutyPhase.Entered &&
        (session.Wipes==0 || preventClear && judgedAt==-1 && ++drainTicks<=3))
    {
        Approach(ticks);
        bridge.Tick();
        ++ticks;
        if (fields.EngageFailures.Count>0) throw new InvalidDataException(fields.EngageFailures[^1]);
        if (!combat && ticks>10*tps) throw new InvalidDataException("engagement not started");
        foreach(var line in bridge.Drain())
        {
            if (!line.Contains("duty-result") && !line.Contains("quest-update") &&
                !line.Contains("2274") && !line.Contains("2275") && !line.Contains("2446") && !line.Contains("2279") && !line.Contains("2282")) continue;
            var result=JsonNode.Parse(line)!;
            if ((string?)result["type"]=="duty-result" && (string?)result["action"]=="award")
            {
                Need((int?)result["cfc"]==77 && (bool?)result["firstClear"]==true &&
                    (long?)result["exp"]==host.ClearExp.GetValueOrDefault(77) &&
                    (long?)result["gil"]==session.Duty.ClearGil,"wrong award");
                awards++;
            }
            if ((string?)result["type"]=="quest-update") updates++;
            var src=(string?)result["source"];
            if ((int?)result["actionId"] is (2446 or 2274 or 2275 or 2279 or 2282) and int id &&
                (id==2282 ? guards.Any(g=>g.Id==src) : src==target.Id))
            {
                if ((string?)result["type"]=="cast")
                {
                    casts[id]=(double)result["castSeconds"]!;
                    if(id==2279) { judgmentCount++; judgmentInstance=(string?)result["instance"]; }
                }
                if ((string?)result["type"]=="effect")
                {
                    resolved.Add(id);
                    if(id==2279)
                    {
                        if(judgmentInstance==null || (string?)result["instance"]!=judgmentInstance ||
                            (string?)result["target"] is not {} recipient || !judgmentTargets.Add(recipient))
                            throw new InvalidDataException("orphan or duplicate judgment effect");
                        judgedAt=ticks;
                    }
                    if(id==2282) origins.Add(src!);
                }
            }
        }
        combat|=bridge.DutyInCombat;
        var roster=fields.DirectorMobs(actor);
        var pct=roster.Single(m=>m.InstanceId==4712010).Percent;
        int live=roster.Count(g=>ids.Contains(g.InstanceId) && !g.Dead && !g.Held);
        if(live>0)
        {
            if (guardStart==-1)
            {
                guardStart=ticks;
                Need(live==3 && roster.Count(g=>ids.Contains(g.InstanceId) && g.Engaged)==3,"incomplete release");
                Need(!Ok(Raw()) && !Ok(Quest("duty-cleared",5,0)) && Step().Seq==5,"guardian bypass");
                if(preventClear)
                {
                    var world=(CombatWorld)typeof(FieldWorlds).GetMethod("WorldOf", BindingFlags.Instance|BindingFlags.NonPublic)!.Invoke(fields,[actor])!;
                    var members=world.Snapshot().Actors;
                    Need(members.Count==8 && members.All(a=>world.SetOutputScale(a.Id,parity:.1,condition:.1)),"negative fixture scale");
                }
                saved.WriteLine($"WAVE released t={ticks/(double)tps:F2} hp={pct:F3}, adds={live}, negative={preventClear}");
            }
            if(Math.Abs(pct-60)>.001 || awards!=0 || updates!=0) throw new InvalidDataException($"guardian bypass hp {pct}");
            shieldTicks++;
        }
        else if(guardStart>=0 && guardEnd==-1 && roster.Count(g=>ids.Contains(g.InstanceId) && g.Dead && !g.Held)==3)
        {
            guardEnd=ticks;
            saved.WriteLine($"WAVE defeated t={ticks/(double)tps:F2} hp={pct:F3}");
        }
        if(ticks%tps==0)
        {
            wounded|=pct>0 && pct<100;
            if(ticks%(20*tps)==0) saved.WriteLine($"combat t={ticks/tps} hp={pct:F1}% alive={fields.PartyAlive(actor).Alive}");
        }
    }
    saved.WriteLine($"combat t={ticks/(double)tps:F1}s, awards={awards}, updates={updates}, wipes={session.Wipes} casts={JsonSerializer.Serialize(casts)} effects={string.Join(',',resolved)}");
    if(phased)
    {
        saved.WriteLine($"WAVE shield ticks={shieldTicks}, guards start={guardStart} end={guardEnd}, judgment={judgedAt}, counts={judgmentCount} targets={judgmentTargets.Count} origins={origins.Count}");
        Need(guardStart>0 && shieldTicks>tps && judgmentCount==1 && judgmentTargets.Count==8 && judgedAt>guardStart &&
            Math.Abs(casts[2279]-3)<.02 && Math.Abs(casts[2282]-3)<.02 &&
            origins.Count==3 && !fields.KillEvents.Any(k=>k.TerritoryId==374 && k.BNpcNameId!=2832),"phase cycle");
        if(preventClear)
        {
            Need(guardEnd<0 && session.Wipes==1 && awards==0 && updates==0 && Step().Seq==5 &&
                !host.Cleared.Contains(77) && !session.ThunderFieldCleared && !Ok(Raw()),"incorrect wipe credit");
            Need(fields.DirectorMobs(actor).Count(g=>ids.Contains(g.InstanceId) && g.Held && g.Dead)==3,"uncleared adds after wipe");
            Need(fields.PartyAlive(actor)==(0,8),"missing real party wipe");
            // This test uses --auto-engage for the fight. The entrance is only 16 m from the
            // leader, so explicitly turn it off before verifying the idle state after recovery.
            bridge.Handle(new JsonObject{["type"]="command",["name"]="auto off"});
            Need(bridge.Drain().Any(line=>line.Contains("\"auto\":false")),"stop auto-engage on wipe");
            bool revived=false;
            for(int i=0;i<8*tps && !revived;i++)
            {
                bridge.Tick();
                foreach(var line in bridge.Drain())
                {
                    if(line.Contains("quest-update") || line.Contains("\"award\"")) throw new InvalidDataException("progress during wipe reset");
                    if(line.Contains("duty wipe restart")) revived=true;
                }
            }
            Need(revived && fields.PartyAlive(actor)==(8,8) && session.Wipes==1 && session.Phase==DutyPhase.Entered &&
                fields.DirectorMobs(actor).Single(m=>m.InstanceId==4712010) is {Dead:false,Held:false,Engaged:false,Percent:100}
                && fields.DirectorMobs(actor).Count(g=>ids.Contains(g.InstanceId) && g.Held && g.Dead)==3,
                $"wipe restart={revived} alive={fields.PartyAlive(actor)} wipes={session.Wipes} phase={session.Phase} " +
                $"leader={fields.DirectorMobs(actor).Single(m=>m.InstanceId==4712010)}");
            Accept(Duty("abandon")); Ready();
            Need(!bridge.InDuty && fields.TerritoryOf(actor)==152 && !host.Cleared.Contains(77) && Step().Seq==5,"wipe exit");
            File.WriteAllText("summary-wipe.json",JsonSerializer.Serialize(new { stage, mode, assemblyHashes=hashes,
                checks, shieldTicks,guardStart,guardEnd,judgedAt,judgmentCount,targets=judgmentTargets.Count,awards,updates,wipes=session.Wipes,revived,client=false }));
            saved.WriteLine($"PASS {checks} checks, wipe with guardians alive, zero grants, held on reset, abandoned");
            return;
        }
        Need(guardEnd>guardStart && judgedAt>=guardEnd && judgedAt<ticks,"judgment bypass");
    }
    Need(casts.Count==(phased?5:3) && casts[2446]==0 && casts[2274]==0 && Math.Abs(casts[2275]-3)<.02 &&
        resolved.SetEquals(phased?[2446,2274,2275,2279,2282]:[2446,2274,2275]),"incomplete skill cycle");
    Need(combat && wounded && session is {Phase:DutyPhase.Cleared,ThunderFieldCleared:true,ThunderDefeatObserved:false} &&
        fields.DirectorMobs(actor).Single(m=>m.InstanceId==4712010) is {Dead:true,Percent:0} && awards==1 && updates==1 &&
        Step() is {Seq:6,ThunderReturned:false} && host.Cleared.Contains(77),"active battle did not grant one clear");
    Need(!Ok(Raw()) && !Ok(Quest("duty-cleared",5,0)) && !Ok(Quest("scene-finished",6,18,0,374)) &&
        Step().Seq==6,"duplicate or early result");
    var exit=Duty("leave"); Accept(exit); Ready();
    Need((int?)exit["returnTerritory"]==152 && !bridge.InDuty && !bridge.InDutyWorld &&
        fields.TerritoryOf(actor)==152 && host.Active==null && !host.Unlocked().Contains(77) &&
        bridge.StudyPlayerFeet() is {} returned && Vector3.Distance(returned,approach)<1 &&
        !Ok(Quest("scene-finished",6,17,0,374)),"return to origin");
    Accept(Quest("scene-finished",6,18,0,374));
    Need(Step() is {Seq:255,ThunderReturned:true} && !Ok(Quest("scene-finished",6,18,0,374)),"one scene result");
    Place(bridge,issuer); Accept(Quest("complete",255,20,1009097,4841613));
    Need(Career().ClientQuests!.Completed.Contains(quest) && Career().RewardedQuestIds.Contains(quest) &&
        !Ok(Quest("complete",255,20,1009097,4841613)),"one quest reward");
    runs.Flush();
    var snapshot=Path.Combine(path,"reopen.json");
    File.Copy(profiles,snapshot,overwrite:false);
    using var verify=new RunService(skills,snapshot);
    var reopened=verify.GetCharacter(Bridge.Owner,actor).Career;
    Need(reopened.ClientQuests!.Completed.Contains(quest) && !reopened.ClientQuests.Active.ContainsKey(quest) &&
        reopened.RewardedQuestIds.Contains(quest) && reopened.Gil==Career().Gil,"durable reward");
    File.WriteAllText(phased?"summary-success.json":"summary.json",JsonSerializer.Serialize(new {
        mode,shieldTicks,guardStart,guardEnd,judgedAt,judgmentCount,targets=judgmentTargets.Count,origins,
        stage,release=(string?)manifest?["release"],assemblyHashes=hashes,checks,quest,cfc=77,territory=374,
        shop=1011228,purchases=cart.Count,spent=budget,itemLevel=67,party=8,
        hp=target.Template.MaxHealth,seconds=ticks/(double)tps,awards,updates,wipes=session.Wipes,casts,
        effects=resolved.Order(),returnedTo=152,reported=true,reopened=true,client=false
    },new JsonSerializerOptions { WriteIndented=true }));
    saved.WriteLine($"PASS {checks} checks; authoritative field death, one award, scene 18, report, reopened fresh fixture");
}
catch(Exception error)
{
    saved.WriteLine("FAIL "+error);
    saved.WriteLine(Path.GetFileName(path));
    Environment.ExitCode=1;
}
finally {Console.SetOut(saved);}
