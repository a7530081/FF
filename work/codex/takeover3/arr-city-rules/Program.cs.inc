// Isolated rules experiment, derived from QuestTrial.Checks and IntroTour.Checks.
// One synthetic character per permutation. No grants, no event or scene simulation.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;
using static Reimagined.Runs.StationObjectives;

// Surface failures in suite logs without an unhandled-exception dialog in workers or parent.
try
{
if(args.Length==3 && args[2]=="--uldah-stone")
{
    StoneFieldCheck.Run(Path.GetFullPath(args[0]),Path.GetFullPath(args[1]));
    return;
}

if(args.Length==3 && args[2]=="--uldah-ore")
{
    OreFieldCheck.Run(Path.GetFullPath(args[0]),Path.GetFullPath(args[1]));
    return;
}

if(args.Length==3 && args[2]=="--limsa-ship")
{
    ShipPartsCheck.Run(Path.GetFullPath(args[0]),Path.GetFullPath(args[1]));
    return;
}

// Each pair runs in its own process: the test changes environment switches and uses a private synthetic store.
string[][] jobPairs=[["GLA","LNC"],["PGL","ARC"],["THM","CNJ"]];
string[] orders=["agm","amg","gam","gma","mag","mga"];
var copperJobs=new[]{("PGL",66209),("MRD",66210),("CNJ",66210),("GLA",66209),("THM",66209),("ACN",66210),("ARC",66210),("LNC",66210)};
bool parallelCopper=args.Length==3 && args[2]=="--parallel-copperbell";
int copperWorker=0,copperWorkers=1;
if(args.Length==5 && args[2]=="--copperbell-worker")
{
    copperWorker=int.Parse(args[3]);
    copperWorkers=int.Parse(args[4]);
    if(copperWorkers is <1 or >4 || copperWorker<0 || copperWorker>=copperWorkers)
        throw new ArgumentException("invalid copperbell partition");
    args=[args[0],args[1],"--copperbell"];
}
bool parallelLimsa=args.Length==3 && args[2]=="--parallel-limsa";
int limsaOffset=0,limsaStride=1;
if(args.Length==4 && args[2]=="--limsa-sample")
{
    if(!int.TryParse(args[3],out limsaOffset) || limsaOffset is <0 or >=12)
        throw new ArgumentException("expected continuous sample 0..11");
    limsaStride=12;
    args=[args[0],args[1],"--limsa-continuous"];
}
if(args.Length==5 && args[2]=="--limsa-worker")
{
    limsaOffset=int.Parse(args[3]);
    limsaStride=int.Parse(args[4]);
    if(limsaStride is <1 or >4 || limsaOffset<0 || limsaOffset>=limsaStride)
        throw new ArgumentException("invalid continuous partition");
    args=[args[0],args[1],"--limsa-continuous"];
}
bool parallelFrost=args.Length==3 && args[2] is "--parallel-frost" or "--parallel-frost-alt";
int frostOffset=0,frostStride=1;
if(args.Length==5 && args[2] is "--frost-worker" or "--frost-alt-worker")
{
    frostOffset=int.Parse(args[3]);
    frostStride=int.Parse(args[4]);
    if(frostStride is <1 or >4 || frostOffset<0 || frostOffset>=frostStride)
        throw new ArgumentException("invalid frost partition");
    args=[args[0],args[1],args[2]=="--frost-worker"?"--frost":"--frost-alt"];
}
if(parallelLimsa || parallelFrost || parallelCopper || args.Length==3 && args[2]=="--parallel-cities")
{
    // Each field worker owns its terrain and synthetic saves. Limit concurrency on smaller hosts.
    var count=parallelCopper || parallelLimsa ? (int)Math.Clamp(Math.Min(Environment.ProcessorCount/4,
        GC.GetGCMemoryInfo().TotalAvailableMemoryBytes/(7L<<30)),1,4) : jobPairs.Length;
    // Two independent halves run concurrently. Budget cores and memory for both.
    if(parallelFrost) count=(int)Math.Clamp(Math.Min(Environment.ProcessorCount/8,
        GC.GetGCMemoryInfo().TotalAvailableMemoryBytes/(14L<<30)),1,4);
    var workers=Enumerable.Range(0,count).Select(async index=>
    {
        var exe=Environment.ProcessPath ?? throw new InvalidOperationException("missing host");
        var start=new System.Diagnostics.ProcessStartInfo(exe)
        {
            UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true
        };
        if(Path.GetFileNameWithoutExtension(exe).Equals("dotnet",StringComparison.OrdinalIgnoreCase))
            start.ArgumentList.Add(typeof(Program).Assembly.Location);
        start.ArgumentList.Add(args[0]);
        start.ArgumentList.Add(args[1]);
        if(parallelFrost) start.ArgumentList.Add(args[2]=="--parallel-frost"?"--frost-worker":"--frost-alt-worker");
        if(parallelCopper) start.ArgumentList.Add("--copperbell-worker");
        if(parallelLimsa) start.ArgumentList.Add("--limsa-worker");
        start.ArgumentList.Add(index.ToString());
        if(parallelLimsa || parallelCopper || parallelFrost) start.ArgumentList.Add(count.ToString());
        using var child=System.Diagnostics.Process.Start(start) ?? throw new InvalidOperationException("city worker");
        var output=child.StandardOutput.ReadToEndAsync();
        await child.WaitForExitAsync();
        return (index,Pid:child.Id,child.ExitCode,Log:await output);
    }).ToArray();
    var results=Task.WhenAll(workers).GetAwaiter().GetResult();
    foreach(var result in results) Console.Write(result.Log);
    var failures=results.Where(r=>r.ExitCode!=0).Select(r=>$"#{r.index} pid {r.Pid} exit {r.ExitCode}").ToArray();
    if(failures.Length!=0)
        throw new InvalidOperationException($"{args[2]} workers failed ({count} total): {string.Join(", ",failures)}");
    if(parallelLimsa)
    {
        var matrix=new[]{"MRD","ACN"}.SelectMany(job=>orders.Select(order=>job+" "+order)).ToArray();
        foreach(var worker in results)
        {
            var seen=worker.Log.Split('\n').Where(line=>line.StartsWith("PASS route-complete ",StringComparison.Ordinal))
                .Select(line=>line["PASS route-complete ".Length..].Trim());
            if(!seen.SequenceEqual(matrix.Where((_,i)=>i%count==worker.index)))
                throw new InvalidDataException("unexpected continuous routes for worker "+worker.index);
        }
        Console.WriteLine($"PASS {matrix.Length} continuous routes in {count} isolated workers");
        return;
    }
    if(parallelFrost)
    {
        var expected=copperJobs.Skip(args[2]=="--parallel-frost"?0:4).Take(4).Select(pair=>pair.Item1);
        var seen=results.SelectMany(r=>r.Log.Split('\n')).Where(line=>line.StartsWith("PASS frost-end ",StringComparison.Ordinal))
            .Select(line=>line.Trim().Split(' ')[2]);
        if(!seen.Order().SequenceEqual(expected.Order()))
            throw new InvalidDataException("missing or duplicate Frost route");
        Console.WriteLine($"PASS four full Frost routes in {count} isolated workers");
        return;
    }
    if(parallelCopper)
    {
        string[] seen=results.SelectMany(r=>r.Log.Split('\n')).Where(line=>line.StartsWith("PASS route-end ",StringComparison.Ordinal))
            .Select(line=>line.Trim().Split(' ')[2]).ToArray();
        if(!seen.Order().SequenceEqual(copperJobs.Select(pair=>pair.Item1).Order()))
            throw new InvalidDataException("missing or duplicate Copperbell route");
        Console.WriteLine($"PASS {seen.Length} full routes in {count} isolated workers");
        return;
    }
    var receipts=results.SelectMany(r=>r.Log.Split('\n'))
        .Where(line=>line.StartsWith("PASS IC5060 receipt ",StringComparison.Ordinal))
        .Select(line=>line.Trim().Split(' ')[3]);
    var attempts=jobPairs.SelectMany(pair=>orders.Select(order=>pair[0]+"-"+order));
    if(!receipts.Order().SequenceEqual(attempts.Order()))
        throw new InvalidDataException("missing or duplicate IC5060 settlement");
    var actual=new HashSet<(string,string)>();
    foreach(var result in results)
    {
        foreach(var line in result.Log.Split('\n').Where(x=>x.StartsWith("{\"job\":",StringComparison.Ordinal)))
        {
            using var doc=JsonDocument.Parse(line);
            if(!actual.Add((doc.RootElement.GetProperty("job").GetString()!,doc.RootElement.GetProperty("order").GetString()!)))
                throw new InvalidDataException("duplicate city case");
        }
    }
    if(!actual.SetEquals(jobPairs.SelectMany(p=>p).SelectMany(j=>orders.Select(o=>(j,o)))) ||
        actual.Count!=36) throw new InvalidDataException("incomplete city run");
    Console.WriteLine("PASS 36 rules-only cases, reloads and synthetic kill credits");
    return;
}
bool forestOnly=args.Length==3 && args[2]=="--forest";
bool limsaEnvoyOnly=args.Length==3 && args[2]=="--limsa-envoy";
bool limsaLightOnly=args.Length==3 && args[2]=="--limsa-light";
bool limsaBattleOnly=args.Length==3 && args[2] is "--limsa-continuous" or "--limsa-qb29" or "--limsa-qb24" or "--limsa-qb36" or "--uldah-cookie" or "--uldah-captain" or "--uldah-shadow" or "--sastasha" or "--tam-tara" or "--copperbell" or "--recovery" or "--burial" or "--camp-rescue" or "--disguise" or "--exchange" or "--ifrit" or "--speeches" or "--companies" or "--milkroot" or "--contact" or "--forest-sites" or "--mushrooms" or "--supply" or "--claxio" or "--tavern" or "--keepsake" or "--wine" or "--survey" or "--pursuit" or "--toto" or "--letter" or "--beacon" or "--ambush" or "--wilred" or "--floating" or "--join" or "--chase" or "--white-trail" or "--mission" or "--crystal-theft" or "--inquiry" or "--caravan" or "--scouts" or "--gates" or "--underground" or "--unrest" or "--uprising" or "--frost" or "--frost-alt";
var selectedJobs=args.Length==2 || limsaEnvoyOnly || limsaLightOnly || limsaBattleOnly || args[2]=="--qb37-hold" ? null : forestOnly ? jobPairs.Select(p=>p[1]).ToArray() : jobPairs[int.Parse(args[2])];
var root = Path.GetFullPath(args[0]);
var tmp = Path.GetFullPath(args[1]);
if (!tmp.StartsWith(Path.Combine(root, "work", "e27", "suite", "results") + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
    || Path.GetFileName(tmp) != "tmp") throw new ArgumentException("Expected suite scratch path.");
if (!limsaEnvoyOnly && !limsaBattleOnly && !limsaLightOnly) OreCheck.Run(root);
var sandbox = Directory.CreateDirectory(Path.Combine(tmp, "cities-" + Guid.NewGuid().ToString("N"))).FullName;
var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
shops.RegisterWeapons(items,skills);
var towns = OpeningData.Load(root).ToDictionary(t => t.OpeningTerritory, t => t.CityTerritory);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
var plain = QuestCatalog.Load(original);
var oldTable = IntroTourTable.Load(root);
void Need(bool b, string why) { if (!b) throw new InvalidDataException(why); }
int token = 0;
Operation Op() => new("city-" + ++token,"test-owner","test-character");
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

int[] forestIds=[4278548,4278551,4278555], forestBases=[55,61,64], forestNames=[57,58,61];
Reimagined.Server.TerritoryCatalog manorMaps;
if(limsaLightOnly)
{
    // Synthetic previous quest, level, kit and approach. The quest spawn, combat and kill event are real field rules.
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    string[] lightKeys=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
        "OF_QUEST_EVENT_ENEMIES","OF_QUEST_ALLOW_HANDOVER"];
    var oldLight=lightKeys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in lightKeys) Environment.SetEnvironmentVariable(k,"1");
        const int qLight=65939;
        const string whoLight="test-character";
        var lightCatalog=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"light"),[qLight],Console.WriteLine),original);
        Need(lightCatalog.Find(qLight)?.IsTrial==true && plain.Find(qLight)==null,"lighthouse trial only");
        foreach(string lightJob in new[]{"MRD","ACN"})
        {
            var light=Fresh(lightJob,lightCatalog,null);
            RouteLevel(light,lightJob,10);
            var lightKit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=10 &&
                x.ItemLevel<=10 && x.AllowedJobs.Contains(lightJob) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
                .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
            var lightMain=lightKit.Single(x=>x.Slot=="weapon");
            foreach(var gear in lightKit.Where(x=>!lightMain.OccupiedSlots.Contains(x.Slot!)))
            {
                light.GrantEquipment(Op(),gear.Id);
                light.Equip(Op(),gear.AsEquipment());
            }
            int lightZone=138;
            var lightTravel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
                Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
            var lightWorld=new Reimagined.Server.FieldWorlds(manorMaps,light,skills,lightTravel,
                skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                id=>id==138?Path.Combine(root,"data/original-client/spawns/138.json"):null)
                { ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
                  NonceSource=()=>"light-"+lightJob };
            var cageSpot=Reimagined.Server.FieldTerritory.Stand(manorMaps.FieldMaps[138].Collision,
                new(602.5024f,28.9768f,361.0436f),1.5f,6f) ?? throw new InvalidDataException("missing lighthouse ground");
            var lightFeet=System.Numerics.Vector3.Zero;
            var lightHost=new QuestHost(light,_=>Op(),Console.WriteLine,spawns=>{
                lightWorld.SetQuestSpawns(whoLight,spawns,true);
                Need(!lightWorld.QuestSpawnIssues.Any(),string.Join(",",lightWorld.QuestSpawnIssues));
            }) {StationEventEnemies=true,CurrentTerritory=()=>lightZone,FieldPosition=()=>lightFeet};
            lightHost.AttachNest(root,()=>lightWorld.QuestMonsters(whoLight).Select(m=>m.Id),lighthouse:true);
            QuestEntry ProgressLight()=>light.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==qLight);
            JsonNode RequestLight(string op,int npc=0,int stage=0,int obj=0,int site=0,int scene=0,int item=0,
                int result=1,bool cancelled=false,int count=1,int choice=0)
            {
                var message=new JsonObject { ["type"]="quest-op",["questId"]=qLight,["op"]=op,["npc"]=npc,["seq"]=stage,
                    ["eobj"]=obj,["instance"]=site,["scene"]=scene,["result"]=result,["cancelled"]=cancelled,["choice"]=choice };
                if(op=="hand-over")
                    message["items"]=new JsonArray(new JsonObject { ["eventItemId"]=item,["count"]=count });
                else if(item!=0) message["eventItem"]=item;
                return JsonSerializer.SerializeToNode(lightHost.Handle(message))!;
            }
            bool OkayLight(JsonNode r)=>(bool?)r["accepted"]==true;
            bool CageLight(int site=3929792,int item=2000343,int result=1,bool cancelled=false)=>
                OkayLight(RequestLight("interact",0,2,2001260,site,2,item,result,cancelled));
            bool FireLight(int site=3929797,int result=1,bool cancelled=false)=>
                OkayLight(RequestLight("interact",0,3,2001261,site,9,0,result,cancelled));
            bool TradeLight(int result=1,int count=1,bool cancelled=false,int item=2000344)=>
                OkayLight(RequestLight("hand-over",1003246,4,0,3921240,11,item,result,cancelled,count));
            Need(!OkayLight(RequestLight("accept",1003245)),"lighthouse requires 65938");
            light.QuestGrant(Op(),[65938]);
            Need(OkayLight(RequestLight("accept",1003245)) && OkayLight(RequestLight("talk",1003246,1)) &&
                ProgressLight().Seq==2 && ProgressLight().Counters.GetValueOrDefault("UI8BH")==1,"cage granted");
            Need(!CageLight(),"cage too distant");
            lightFeet=cageSpot;
            lightZone=128;
            Need(!CageLight(),"cage outside 138");
            lightZone=138;
            Need(!CageLight(item:0) && !CageLight(item:2000344) && !CageLight(site:3929797) &&
                 !CageLight(result:0) && !CageLight(cancelled:true) && !FireLight() && ProgressLight().Seq==2,
                 "no credit for incorrect, early or cancelled cage");
            var lightFighter=light.GetCharacter("test-owner",whoLight).Career;
            long lightTick=1;
            lightWorld.EnterAt(lightFighter,138,cageSpot,0,lightTick);
            Need(CageLight() && !CageLight() && ProgressLight().Seq==3 &&
                 ProgressLight().Counters.GetValueOrDefault("UI8BH")==0,"place cage once");
            Need(!FireLight(site:3929792) && !FireLight(result:0) && !FireLight(cancelled:true) &&
                lightWorld.QuestMonsters(whoLight).Count==0,"no spawn before valid interaction");
            Need(FireLight() && !FireLight(),"lighthouse activation only once");
            var bomb=lightWorld.QuestMonsters(whoLight).Single();
            Need(QuestHost.TryEventIdentity(bomb.Id,out var bq,out var bs,out var br) &&
                (bq,bs,br,bomb.BNpcNameId)==(qLight,3,3929855,963),"lighthouse bomb identity");
            lightHost.RefreshSpawns();
            Need(lightWorld.QuestMonsters(whoLight).Single().Id==bomb.Id &&
                !lightHost.OnEnemyDefeated(963,"ambient").Any() &&
                !lightHost.OnEnemyDefeated(963,"stale",bomb.Id+"0").Any() && ProgressLight().Seq==3,"no ambient or stale credit");
            int lightSeen=0;
            bool lightCredited=false;
            while(lightTick<60*180 && !lightCredited)
            {
                lightWorld.Tick(++lightTick);
                if(lightTick%30==2 && lightWorld.View(lightFighter,lightTick)!.Monsters.Any(m=>m.Id==bomb.Id))
                    lightWorld.Command(lightFighter,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=bomb.Id}),lightTick,out _);
                foreach(var death in lightWorld.KillEvents.Skip(lightSeen).ToArray())
                {
                    lightSeen++;
                    if(death.MonsterId!=bomb.Id) continue;
                    string key=death.MonsterId+"-"+death.Generation;
                    Need(lightHost.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                        lightHost.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==0,"lighthouse kill once");
                    lightCredited=true;
                }
            }
            Need(ProgressLight().Seq==4 && ProgressLight().Counters.GetValueOrDefault("UI8BL")==1 &&
                lightWorld.QuestMonsters(whoLight).Count==0,"defeat yields the lighthouse event item "+lightJob);
            lightWorld.Leave(whoLight,"finished",lightTick);
            Need(!TradeLight(),"handover too distant");
            lightFeet=new(443.2539f,14.6452f,452.8686f);
            Need(!TradeLight(count:2) && !TradeLight(item:2000343) && !TradeLight(result:0) &&
                !TradeLight(cancelled:true) && ProgressLight().Seq==4 &&
                ProgressLight().Counters.GetValueOrDefault("UI8BL")==1,"cancelled or invalid handover keeps item");
            Need(TradeLight() && !TradeLight() && ProgressLight().Seq==5 && ProgressLight().Counters.GetValueOrDefault("UI8BL")==0 && OkayLight(RequestLight("talk",1003245,5)) &&
                ProgressLight().Seq==255,"lighthouse delivery and debrief");
            Need(!OkayLight(RequestLight("complete",1001000,255)),"return to Limsa required");
            lightZone=128;
            var paidLight=RequestLight("complete",1001000,255,choice:lightJob=="MRD"?0:1);
            Need(OkayLight(paidLight) && (long?)paidLight["reward"]?["gil"]==101 && (long?)paidLight["reward"]?["exp"]>0 &&
                !OkayLight(RequestLight("complete",1001000,255)),"lighthouse one reward");
            var ship=Fresh(lightJob,plain,null,true);
            Need(ship.GetQuestSnapshot(Op()).Completed.Contains(qLight),"lighthouse persisted");
            No(ship.QuestAccept(Op(),65948,1002238),"shipyard previous");
            Yes(ship.QuestAccept(Op(),65942,1001000),"shipyard departure");
            No(ship.QuestComplete(Op(),65942,1002274,0),"wrong shipyard receiver");
            var choice=lightJob=="MRD"?0:1;
            Yes(ship.QuestComplete(Op(),65942,1002238,choice),"shipyard arrival");
            Yes(ship.QuestAccept(Op(),65948,1002238),"shipwright offer");
            Yes(ship.QuestComplete(Op(),65948,1002274,choice),"shipwright report");
            var afterShip=Fresh(lightJob,plain,null,true).GetQuestSnapshot(Op());
            Need(new[]{65939,65942,65948}.All(id=>afterShip.Completed.Contains(id)),"shipyard persisted");
            Console.WriteLine($"PASS {lightJob} 65939 -> 65942 -> 65948 rules and reload");
            Console.WriteLine($"PASS 65939 {lightJob} field bomb={bomb.Id} tick={lightTick} delivery gil=101 reload");
        }
    }
    finally { foreach(var (k,v) in oldLight) Environment.SetEnvironmentVariable(k,v); }
    return;
}

if(limsaEnvoyOnly)
{
    // Synthetic prerequisites and approach positions. The flight callback persists the town;
    // the normal receipt, inventory, quest and return-fare logic must carry the rest.
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var flights=TravelCatalog.Load(Path.Combine(root,"data/original-client/travel"));
    string[] keys=["OF_ROOM_WARP","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE",
                   "OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_QUEST_VARS_SEED"];
    var previous=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        QuestCatalog EnvoyCatalog(string suffix)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"envoy-"+suffix),[66082,66043,66064],Console.WriteLine),original);
        foreach(var key in keys)
        {
            Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_SEED"?"off":"0");
            var disabled=EnvoyCatalog(key);
            Need(disabled.Find(66082)==null && disabled.Find(66043)==null && disabled.Find(66064)==null,"envoy gate "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
        var cat82=EnvoyCatalog("both");
        var desk82=RoomWarpHost.Load(root);
        var guide82=new RoomWarpState(129,new(9.193f,20.981f,-15.184f),false,false,false,false,false,new HashSet<int>{66081});
        Need(desk82.AdmiralEntry(guide82,0,2,manorMaps,66082) is {Ok:true,Record:{DestTerritory:198,PopRange:4146949}},
             "66082 guide to issuer");
        Need(!desk82.AdmiralEntry(guide82,1,2,manorMaps,66082).Ok &&
             !desk82.AdmiralEntry(guide82,0,8,manorMaps,66082).Ok &&
             !desk82.AdmiralEntry(guide82 with {CompletedQuests=new HashSet<int>()},0,2,manorMaps,66082).Ok &&
             !desk82.AdmiralEntry(guide82 with {Feet=default},0,2,manorMaps,66082).Ok,"envoy guide gates");
        foreach(var (job82,id,pick) in new[]{("MRD",66082,3026),("ACN",66082,5824),("ARC",66043,3024)})
        {
            bool sea=id==66082;
            int issuer=sea?1002694:1003027, prereq=sea?66081:65985, firstRecipient=sea?1000460:1001029;
            Need(plain.Find(id)==null && cat82.Find(id)?.IsTrial==true,"envoy isolation");
            var run82=Fresh(job82,cat82,null);
            RouteLevel(run82,job82,14);
            run82.QuestGrant(Op(),[prereq]);
            No(run82.QuestAccept(Op(),id,issuer),"flight service missing");
            desk82.AttachEnvoy(run82);
            No(run82.QuestAccept(Op(),66210,1001821),"envoy prerequisite");
            Yes(run82.QuestAccept(Op(),id,issuer),"envoy audience");
            Yes(run82.QuestTalk(Op(),id,sea?1000972:1000100),"briefing");
            Yes(run82.QuestTalk(Op(),id,sea?1002695:1000106),"first check-in");
            QuestEntry Active82()=>run82.GetQuestSnapshot(Op()).Active.Single(q=>q.Quest==id);
            void Reload82()
            {
                run82=Fresh(job82,cat82,null,true);
                desk82.AttachEnvoy(run82);
            }
            void Board82(int seq)
            {
                var leg=RunService.EnvoyLeg(id,seq)!;
                var progress=run82.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[id];
                int scene=seq==3?8:30;
                var origin=new RoomWarpState(leg.From,leg.From==132?new(7.179f,-21.938f,sea?123.765f:124.101f):new(-11.105f,92.043f,17.185f),
                    false,false,false,false,false,new HashSet<int>{prereq});
                var target=seq==7?new TownLocation(130,-17.537,83,3.712,1.71808):
                    sea?new TownLocation(132,35.113,-19,104.571,3.133):new TownLocation(128,-12.692,91.5,-7.603,2.75875);
                int attempts=0;
                bool travel=false;
                var at=origin;
                var ports=new RoomWarpPorts(()=>at,(dest,x,y,z,rot,why)=>{
                    attempts++;
                    Need(dest==target.TerritoryId && Math.Abs(x-target.X)<.001 && Math.Abs(y-target.Y)<.001 &&
                        Math.Abs(z-target.Z)<.001 && Math.Abs(rot-target.Facing)<.001,"destination "+id+"/"+seq);
                    return travel && run82.SaveTownLocation("test-owner","test-character",new TownLocation(dest,x,y,z,rot));
                },_=>throw new Exception("same zone"),_=>{},_=>{});
                QuestOutcome? Fly82(int site,int sc)=>desk82.FlyEnvoy(run82,Op(),progress,site,sc,manorMaps,ports,id);
                int plank=leg.Placement;
                No(run82.QuestInteract(Op(),id,leg.Object,plank),"click alone");
                at=origin with {Feet=default};
                Need(Fly82(plank,scene)==null,"distant boarding");
                at=origin with {InCombat=true};
                Need(Fly82(plank,scene)==null,"combat");
                at=origin with {Territory=leg.To};
                Need(Fly82(plank,scene)==null,"wrong town");
                at=origin;
                Need(Fly82(RunService.EnvoyLeg(sea?66043:66082,seq)!.Placement,scene)==null &&
                     Fly82(plank,scene-1)==null && attempts==0,"wrong plank or scene");
                Need(Fly82(plank,scene)==null && attempts==1 && Active82().Seq==seq,"arrival refused");
                No(run82.QuestEnvoyArrival(Op(),id),"no client proof");
                travel=true;
                Need(Fly82(plank,scene)?.Accepted==true && attempts==2,"confirmed flight");
                Reload82();
                var arrived=Active82();
                Need(arrived.Seq==seq+1 && arrived.Counters.GetValueOrDefault("UI8BH")==1 &&
                    arrived.Counters.GetValueOrDefault("UI8BL")== (seq==3?1:0) &&
                    run82.GetCharacter("test-owner","test-character").Career.TownLocation?.TerritoryId==leg.To,"saved flight");
                No(run82.QuestEnvoyArrival(Op(),id),"consumed proof");
                Need(Fly82(plank,scene)==null && attempts==2,"stale boarding cannot warp again");
            }
            void Letter82(int seq,int npc,int zone,int item)
            {
                if (!sea) { Yes(run82.QuestHandOver(Op(),id,npc),"forest letter"); return; }
                int location=128;
                var bridge=new QuestHost(run82,_=>Op(),_=>{}) {CurrentTerritory=()=>location};
                bool Submit(int letter,int result=1)
                {
                    var m=new JsonObject {["type"]="quest-op",["questId"]=id,["op"]="hand-over",["seq"]=seq,["npc"]=npc,
                        ["instance"]=seq==5?3854439:2621121,["scene"]=seq==5?16:42,["result"]=result,["raw"]=new JsonArray(result),
                        ["items"]=new JsonArray(new JsonObject{["eventItemId"]=letter,["count"]=1})};
                    return (bool?)JsonSerializer.SerializeToNode(bridge.Handle(m))?["accepted"]==true;
                }
                Need(!Submit(item),"wrong letter territory");
                location=zone;
                Need(!Submit(item,0) && !Submit(seq==5?2000459:2000458) && Active82().Seq==seq,"cancel and wrong letter");
                Need(Submit(item),"given letter "+seq);
            }
            Board82(3);
            Yes(run82.QuestTalk(Op(),id,sea?1002830:1002693),"first reception");
            No(run82.QuestHandOver(Op(),id,1001821),"wrong first recipient");
            Letter82(5,firstRecipient,133,2000458);
            No(run82.QuestHandOver(Op(),id,firstRecipient),"duplicate first letter");
            Reload82();
            Need(Active82().Seq==6 && Active82().Counters.GetValueOrDefault("UI8BH")==1 &&
                 Active82().Counters.GetValueOrDefault("UI8BL")==0,"one letter after reload");
            Yes(run82.QuestTalk(Op(),id,sea?1000106:1002695),"second check-in");
            Board82(7);
            Yes(run82.QuestTalk(Op(),id,1004336),"flame reception");
            No(run82.QuestComplete(Op(),id,1001821,-1),"report needs letter");
            Letter82(255,1001821,131,2000459);
            Reload82();
            var pay=run82.QuestComplete(Op(),id,1001821,-1);
            Yes(pay,"envoy reward");
            Need(pay.Reward is {Gil:286,Exp:>0} && pay.Reward.Items.Contains(new QuestRewardItemDef(6213,1)),"model");
            run82=Fresh(job82,plain,null,true);
            Need(run82.GetQuestSnapshot(Op()).Completed.Contains(id),"envoy persisted");
            Yes(run82.QuestAccept(Op(),66210,1001821),"converge");
            run82.AttachTravel(flights);
            var ticket=new TownLocation(130,-23.591,83.2,-2.275,0);
            long wallet=run82.TravelSync(Op()).Gil;
            Need(run82.CityFlight(Op(),131102,4077455,ticket,false) is {Accepted:true,Fee:120} &&
                 run82.TravelSync(Op()).Gil==wallet,"quote");
            var buy=Op();
            for(int i=0;i<2;i++)
                Need(run82.CityFlight(buy,131102,4077455,ticket,true) is {Accepted:true,Territory:128,Fee:120},"paid return");
            run82=Fresh(job82,plain,null,true);
            run82.AttachTravel(flights);
            Need(run82.TravelSync(Op()).Gil==wallet-120 && run82.TravelSync(Op()).Territory==128,"one fare");
            No(run82.QuestComplete(Op(),66210,1000972,-1),"choice required");
            var paid=run82.QuestComplete(Op(),66210,1000972,pick);
            Yes(paid,"sea work reward");
            Need(paid.Reward is {Gil:286,Items.Count:2} && paid.Reward.Items.Contains(new QuestRewardItemDef(4570,3)) &&
                 paid.Reward.Items.Contains(new QuestRewardItemDef(pick,pick==5824?4:1)),"sea work items");
            run82=Fresh(job82,plain,null,true);
            Need(run82.GetQuestSnapshot(Op()).Completed.Contains(66210),"sea work persisted");
            No(run82.QuestComplete(Op(),66210,1000972,pick),"double claim");
            Console.WriteLine($"PASS {id} {job82} two arrivals and letters, 6213, single fare 120, 66210 choice {pick}, reload");
        }
    }
    finally {foreach(var (key,value) in previous) Environment.SetEnvironmentVariable(key,value);}
    return;
}

(QuestCatalog catalog,JsonNode?[] rows) OpeningFixture()
{
    var dutyDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
    var dutyRows=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
        ["quests"]!.AsArray().Where(x=>(int)x!["questId"]! is 65781 or 66213 or 66196).ToArray();
    Need(dutyRows.Length==3,"three opening duties");
    foreach(var row in dutyRows) dutyDoc["quests"]!.AsArray().Add(row!.DeepClone());
    var dutyPath=Path.Combine(sandbox,"opening-duties.json");
    File.WriteAllText(dutyPath,dutyDoc.ToJsonString());
    var dutyTrial=QuestCatalog.LoadTrial(dutyPath,original);
    return (dutyTrial,dutyRows);
}
if(limsaBattleOnly && args[2]=="--unrest")
{
    for(int i=0;i<4;i++) UnrestRun("PGL",i,true);
    return;
}
if(limsaBattleOnly && args[2] is "--frost" or "--frost-alt")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    Need(manorMaps.FieldMaps.ContainsKey(155),"Frost requires field 155. Check state/conversion-cache/territories before replay.");
    int variant=args[2]=="--frost" ? 0 : 4;
    int end=variant+4;
    for(variant+=frostOffset;variant<end;variant+=frostStride)
    {
        var pair=copperJobs[variant];
        FrostRun(pair.Item1,variant);
        UniformsRun(pair.Item1,variant);
        ScribeRun(pair.Item1,variant);
        FourthRun(pair.Item1,variant);
        TraitorRun(pair.Item1,variant);
        StrikeRun(pair.Item1,variant);
        SnowRun(pair.Item1,variant);
        HarriersRun(pair.Item1,variant);
        CouncilRun(pair.Item1,variant);
        ScholarRun(pair.Item1,variant);
        IceRun(pair.Item1,variant);
        MarshalRun(pair.Item1,variant);
        PillarsRun(pair.Item1,variant);
        MarketRun(pair.Item1,variant);
        CrateRun(pair.Item1,variant);
        TowerRun(pair.Item1,variant);
        InterceptRun(pair.Item1,variant);
        RiftRun(pair.Item1,variant);
        OathRun(pair.Item1,variant);
        CrossroadsRun(pair.Item1,variant);
        BridgeRun(pair.Item1,variant);
        Search65956Run(pair.Item1,variant);
        ForkRun(pair.Item1,variant);
        BanquetRun(pair.Item1,variant);
        HopeRun(pair.Item1);
        GatewayRun(pair.Item1,variant);
        Console.WriteLine($"PASS frost-end {pair.Item1}");
    }
    return;
}
if(limsaBattleOnly && args[2]=="--uprising")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    for(int i=0;i<3;i++) UprisingRun("PGL",i,true);
    return;
}
if(limsaBattleOnly && args[2]=="--underground")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    int variant=0;
    foreach(var pair in copperJobs) UndergroundRun(pair.Item1,variant++);
    return;
}
if(limsaBattleOnly && args[2]=="--gates")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    for(int i=0;i<4;i++) GatesRun("PGL",i,true);
    return;
}
if(limsaBattleOnly && args[2]=="--scouts")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    for(int i=0;i<4;i++) ScoutsRun("PGL",i,true);
    return;
}
if(limsaBattleOnly && args[2]=="--caravan")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    for(int i=0;i<4;i++) WatchRun("PGL",i,true,true);
    return;
}
if(limsaBattleOnly && args[2]=="--inquiry")
{
    for(int i=0;i<6;i++) InquiryRun("PGL",i,true);
    return;
}
if(limsaBattleOnly && args[2]=="--crystal-theft")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    for(int i=0;i<3;i++) WatchRun("PGL",i,true,false);
    return;
}
if(limsaBattleOnly && args[2]=="--mission")
{
    var missions=MissionCatalog();
    for(int pick=0;pick<4;pick++) MissionRun("PGL",missions,pick,true);
    return;
}
if(limsaBattleOnly && args[2]=="--white-trail")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    WhiteTrailBatch();
    return;
}
if(limsaBattleOnly && args[2]=="--chase")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    CastrumChecks.Check();
    ChaseBatch();
    return;
}
if(limsaBattleOnly && args[2]=="--join")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=JoinCatalog(false);
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,28);
        No(start.QuestAccept(Op(),66335,1006240),"both required");
        int first=i%2==0?66322:66323;
        start.QuestGrant(Op(),[first]);
        Need(start.QuestAccept(Op(),66335,1006240).Reason=="prerequisite","one branch is insufficient");
        start.QuestGrant(Op(),[first==66322?66323:66322]);
        JoinRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--floating")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=FloatingCatalog(false);
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,28);
        No(start.QuestAccept(Op(),69399,1006688),"return required");
        start.QuestGrant(Op(),[66319]);
        FloatingRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--wilred")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=WilredCatalog(false);
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,27);
        No(start.QuestAccept(Op(),66318,1006215),"ambush required");
        start.QuestGrant(Op(),[66314]);
        WilredRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--ambush")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=AmbushCatalog(false);
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,27);
        No(start.QuestAccept(Op(),66311,1000332),"beacon required");
        start.QuestGrant(Op(),[66310]);
        AmbushRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--beacon")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=BeaconCatalog(false);
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,25);
        No(start.QuestAccept(Op(),66292,1006196),"letter required");
        start.QuestGrant(Op(),[66284]);
        BeaconRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--letter")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=LetterCatalog(false);
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,24);
        No(start.QuestAccept(Op(),66280,1000580),"toto required");
        start.QuestGrant(Op(),[66045,66279]);
        LetterRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--toto")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=TotoCatalog(false);
    var ops=new BridgeOperations();
    var first=ops.Next("toto-registration","owner","character");
    var second=ops.Next("toto-registration","owner","character");
    var restart=new BridgeOperations().Next("toto-registration","owner","character");
    Need(first.Id!=second.Id && first.Id!=restart.Id && first.OwnerId==restart.OwnerId &&
        first.CharacterId==restart.CharacterId && ops.Next(new string('x',150),"owner","character").Id.Length<=110,
        "bridge keys unique after restart with room for derived keys");
    int i=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,24);
        No(start.QuestAccept(Op(),66050,1000590),"pursuit required");
        start.QuestGrant(Op(),[69398]);
        TotoRun(job,cat,i++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--pursuit")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=PursuitCatalog(false);
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,23);
        No(start.QuestAccept(Op(),69398,1000590),"missing survey");
        start.QuestGrant(Op(),[66274]);
        PursuitRun(job,cat);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--survey")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=SurveyCatalog(false);
    SurveyOrders();
    int index=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,23);
        No(start.QuestAccept(Op(),66274,1000590),"missing friendship");
        start.QuestGrant(Op(),[66273]);
        SurveyRun(job,cat,index++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--wine")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    Environment.SetEnvironmentVariable("OF_WINE",null);
    var legacy=Fresh("PGL",plain,null);
    RouteLevel(legacy,"PGL",23);
    legacy.QuestGrant(Op(),[69396]);
    Yes(legacy.QuestAccept(Op(),69397,1006193),"default wine");
    Need(legacy.QuestKill(Op(),28).Any(e=>e.Quest==69397),"default kill unchanged");
    var cat=WineCatalog(false);
    var rules=new QuestRules(cat);
    var q=cat.Find(69397)!;
    var log=new ClientQuestLog{Completed=[69396]};
    Need(rules.AcceptBlock(log,q,"PGL",23,2)==null,"wine available");
    log.Active[66270]=new QuestProgress{Slot=1,Seq=1};
    Need(rules.AcceptBlock(log,q,"PGL",23,2)!=null,"old wine quest active");
    int index=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,23);
        No(start.QuestAccept(Op(),69397,1006193),"missing keepsake");
        start.QuestGrant(Op(),[69396]);
        WineRun(job,cat,index++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--keepsake")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    Environment.SetEnvironmentVariable("OF_KEEPSAKE",null);
    var legacy=Fresh("PGL",plain,null);
    RouteLevel(legacy,"PGL",23);
    legacy.QuestGrant(Op(),[69395]);
    Yes(legacy.QuestAccept(Op(),69396,1000590),"default keepsake");
    Yes(legacy.QuestTalk(Op(),69396,1003272),"default dialogue unchanged");
    var cat=KeepsakeCatalog(false);
    var rules=new QuestRules(cat);
    var q=cat.Find(69396)!;
    var log=new ClientQuestLog{Completed=[69395]};
    Need(rules.AcceptBlock(log,q,"PGL",23,2)==null,"keepsake available");
    log.Active[66269]=new QuestProgress{Slot=1,Seq=1};
    Need(rules.AcceptBlock(log,q,"PGL",23,2)!=null,"old keepsake quest active");
    int index=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,23);
        No(start.QuestAccept(Op(),69396,1000590),"missing tavern");
        start.QuestGrant(Op(),[69395]);
        KeepsakeRun(job,cat,index++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--tavern")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    Environment.SetEnvironmentVariable("OF_TAVERN",null);
    var legacy=Fresh("PGL",plain,null);
    RouteLevel(legacy,"PGL",22);
    legacy.QuestGrant(Op(),[66261]);
    Yes(legacy.QuestAccept(Op(),69395,1000590),"default tavern");
    Yes(legacy.QuestTalk(Op(),69395,1002934),"default dialogue unchanged");
    var cat=TavernCatalog(false);
    var rules=new QuestRules(cat);
    var q=cat.Find(69395)!;
    var log=new ClientQuestLog{Completed=[66261]};
    Need(rules.AcceptBlock(log,q,"PGL",22,2)==null,"tavern available");
    log.Active[66262]=new QuestProgress{Slot=1,Seq=1};
    Need(rules.AcceptBlock(log,q,"PGL",22,2)!=null,"old tavern quest active");
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,22);
        No(start.QuestAccept(Op(),69395,1000590),"missing elder");
        start.QuestGrant(Op(),[66261]);
        TavernRun(job,cat);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--claxio")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=ClaxioCatalog(false);
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,22);
        No(start.QuestAccept(Op(),66260,1000580),"missing supply");
        start.QuestGrant(Op(),[66255]);
        ClaxioRun(job,cat);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--supply")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=SupplyCatalog(false);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,21);
        No(start.QuestAccept(Op(),66255,1000580),"missing mushrooms");
        start.QuestGrant(Op(),[69394]);
        SupplyRun(job,cat,n++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--mushrooms")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=MushroomCatalog(false);
    MushroomOrders(cat);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,21);
        No(start.QuestAccept(Op(),69394,1006675),"missing dances");
        start.QuestGrant(Op(),[69393]);
        MushroomRun(job,cat,n++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--forest-sites")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    CheckForestSites();
    return;
}
if(limsaBattleOnly && args[2]=="--contact")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=ContactCatalog(false);
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
        for(int i=0;i<6;i++)
        {
            var start=Fresh(job,cat,null);
            RouteLevel(start,job,21);
            No(start.QuestAccept(Op(),66251,1000540),"missing milkroot");
            start.QuestGrant(Op(),[66246]);
            ContactRun(job,cat,i);
        }
    return;
}
if(limsaBattleOnly && args[2]=="--milkroot")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=MilkrootCatalog(false);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,20);
        No(start.QuestAccept(Op(),66246,1000540),"missing greetings");
        start.QuestGrant(Op(),[66216+n%3,66219+n%3]);
        CheckHawthorne(job,SpeechOrders()[n++%6]);
        MilkrootRun(job,cat);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--companies")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=CompanyCatalog(false);
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
        for(int i=0;i<3;i++)
        {
            var start=Fresh(job,cat,null);
            RouteLevel(start,job,20);
            No(start.QuestAccept(Op(),66216,1004884),"missing speeches");
            start.QuestGrant(Op(),[66047]);
            CompanyRun(job,cat,i);
        }
    return;
}
if(limsaBattleOnly && args[2]=="--speeches")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=SpeechCatalog(false);
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
        foreach(var order in SpeechOrders())
        {
            var start=Fresh(job,cat,null);
            RouteLevel(start,job,20);
            No(start.QuestAccept(Op(),66047,1005116),"missing Ifrit");
            start.QuestGrant(Op(),[65879]);
            Environment.SetEnvironmentVariable(QuestVars.AdvanceSwitch,order.StartsWith('g')?"keep":null);
            SpeechRun(job,cat,order);
        }
    return;
}
#if ARR_COMBINED
if(limsaBattleOnly && args[2]=="--limsa-continuous")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    Need(manorMaps.RegisterInstance(1045,"w1fa","Ifrit"),"Ifrit terrain");
    Need(manorMaps.RegisterInstance(1039,"f1r1","Toto-Rak"),"Toto terrain");
    Need(manorMaps.RegisterInstance(1040,"f1d2","Haukke Manor"),"continuous manor terrain");
    Need(File.Exists(Path.Combine(root,"data/original-client/duties/cfc-8.json")) &&
        File.Exists(Path.Combine(root,"data/original-client/spawns/encounters/1041.json")) &&
        !File.Exists(Path.Combine(root,"data/original-client/spawns/1041.json")) &&
        manorMaps.RegisterInstance(1041,"s1d2","Brayflox"),"continuous Bray data or terrain");
    var continuousBray=LoadBrayProbe();
    var continuousTitan=LoadTitanProbe();
    var continuousStone=LoadStone11Probe();
    var continuousWind=LoadWind58Probe();
    var riderRanges=QuestRangeTable.Load(root);
    int completed=0;
    int rc=LimsaReplay.Run(args,limsaOffset,limsaStride,(job,catalog,reopen)=>{
        IfritRun(job,catalog,reopen);
    },(job,catalog,reopen,order,index)=>{
        SpeechRun(job,catalog,order,reopen);
        CompanyRun(job,catalog,index,reopen);
    },(job,catalog,reopen,order)=>{
        CheckHawthorne(job,order,reopen);
        MilkrootRun(job,catalog,reopen);
        ContactRun(job,catalog,Array.IndexOf(SpeechOrders(),order),reopen);
    },(job,catalog,reopen,index)=>{
        MushroomRun(job,catalog,index%8,reopen);
        SupplyRun(job,catalog,index%8,reopen);
        ClaxioRun(job,catalog,reopen);
    },(job,catalog,reopen,index)=>{
        TavernRun(job,catalog,reopen);
        KeepsakeRun(job,catalog,index,reopen);
        WineRun(job,catalog,index,reopen);
    },(job,catalog,reopen,index)=>{
        SurveyRun(job,catalog,index%8,reopen);
        PursuitRun(job,catalog,reopen);
        TotoRun(job,catalog,index%8,reopen);
    },(job,service)=>WearOwnedRewards(service,job,"WILRED"),(job,catalog,reopen,index)=>{
        LetterRun(job,catalog,index,reopen);
        BeaconRun(job,catalog,index,reopen);
        AmbushRun(job,catalog,index%8,reopen);
        WilredRun(job,catalog,index,reopen);
    },(job,catalog,reopen,index)=>{
        FloatingRun(job,catalog,index,reopen);
        JoinRun(job,catalog,index,reopen);
    },(job,catalog,reopen,order,sample)=>{
        CheckWindmill(job,order,catalog,reopen);
        CheckCoast(job,catalog,reopen);
        CheckEgg(job,catalog,reopen);
        CheckDesert(job,order,catalog,reopen);
        CheckBray(job,order,catalog,continuousBray,reopen);
        CheckVineyard(job,order,catalog,reopen);
        CheckCoastFeast(job,order,catalog,reopen);
        CheckTitan(job,order,catalog,continuousTitan,reopen);
        CheckSands(job,catalog,reopen);
        CheckFuneral(job,order,catalog,reopen);
        CheckInvestigation(job,order,catalog,reopen,sample);
        CheckRider(job,order,catalog,riderRanges,reopen,sample);
        CheckCargo(job,order,catalog,riderRanges,reopen);
        CheckHouses(job,order,catalog,reopen,sample);
        CheckSteelVigil(job,order,catalog,reopen);
        CheckRosaries(job,order,catalog,reopen);
    },(job,catalog,reopen,order,equip)=>{
        // Rows filters opt-in battles at read time, after this route has enabled QB60 and QB61.
        var inquestBindings=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
        Need(inquestBindings.TryGetValue(66448,out var qb60) && qb60.QuestBattleId==60,"continuous QB60 binding");
        var s=reopen();
        WearOwnedRewards(s,job);
        equip(s);
        CheckInquest(job,order,catalog,inquestBindings,reopen);
        CheckMeals(job,order,catalog,reopen);
        CheckSnow(job,order,catalog,riderRanges,reopen);
        // The Coerthas merchant sells these two weapons without a quest gate.
        // Buy using only the route balance. Verify the receipt is idempotent.
        var buyer=reopen();
        var (line,weapon,cost)=job=="MRD"?(1,1781,7725):(13,2169,6635);
        var gil=buyer.GetInventorySnapshot(Op()).Gil;
        var purchase=Op();
        var receipt=buyer.ShopBuy(purchase,262286,line,1);
        Need(receipt.Accepted && receipt.Item==weapon && receipt.Total==cost && receipt.GilAfter==gil-cost &&
            buyer.ShopBuy(purchase,262286,line,1).GilAfter==gil-cost,$"merchant {job} gil={gil} {receipt.Reason}");
        var armed=reopen();
        WearOwnedRewards(armed,job,"SNOW");
        var worn=reopen().GetInventorySnapshot(Op());
        Need(worn.Gil==gil-cost && worn.Slots.Count(x=>x.ItemId==weapon && x.Quantity>0)==1 &&
            worn.Slots.Any(x=>x.Container==InvContainers.Equipped && x.Slot==0 && x.ItemId==weapon) &&
            reopen().GetCharacter("test-owner","test-character").Career.Equipment.GetValueOrDefault("weapon")=="item."+weapon,
            "merchant equipped "+weapon);
        equip(armed);
        Console.WriteLine($"PASS weapon {job} {order} shop=262286 item={weapon} cost={cost} replay=1");
        CheckLetter(job,order,catalog,reopen);
        Need(inquestBindings.TryGetValue(66477,out var qb61) && qb61.QuestBattleId==61,"continuous QB61 binding");
        CheckDragonTrial(job,order,catalog,inquestBindings,reopen);
        CheckStone11(job,order,catalog,continuousStone,reopen);
        CheckCrystals(job,order,catalog,reopen);
        Need(inquestBindings.TryGetValue(66503,out var qb86) && qb86.QuestBattleId==86,"continuous QB86 binding");
        var atFire=reopen();
        WearOwnedRewards(atFire,job,"CAMPFIRE");
        equip(atFire);
        CheckCampfire(job,order,catalog,inquestBindings,reopen);
        CheckGuardian(job,order,catalog,reopen);
        var atWind=reopen();
        WearOwnedRewards(atWind,job,"WIND");
        equip(atWind);
        CheckWind58(job,order,catalog,continuousWind,reopen);
        completed++;
    });
    Need(rc==0 && completed==12/limsaStride,"continuous replay incomplete "+completed);
    return;
}
#endif
if(limsaBattleOnly && args[2]=="--ifrit")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=IfritCatalog(false);
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,20);
        No(start.QuestAccept(Op(),65879,1005116),"missing exchange");
        start.QuestGrant(Op(),[66045,65808]);
        IfritRun(job,cat);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--exchange")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var cat=RecoveryCatalog(false);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,19);
        No(start.QuestAccept(Op(),65808,1005116),"missing disguise");
        start.QuestGrant(Op(),[66045,66110]);
        ExchangeRun(job,cat,n++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--disguise")
{
    var cat=RecoveryCatalog(false);
    CheckOutfitCapacity(cat);
    int index=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,cat,null);
        RouteLevel(start,job,19);
        start.EnableDisguiseTrial();
        No(start.QuestAccept(Op(),66110,1003929),"missing leaflet");
        start.QuestGrant(Op(),[66158]);
        DisguiseRun(job,cat,index++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--camp-rescue")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var camp=RecoveryCatalog(false);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,camp,null);
        RouteLevel(start,job,19);
        No(start.QuestAccept(Op(),66157,1003929),"missing burial");
        start.QuestGrant(Op(),[66156]);
        EquipTrialKit(start,job,17);
        CampRun(job,camp,n++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--burial")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var pilot=RecoveryCatalog(false);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,pilot,null);
        RouteLevel(start,job,18);
        No(start.QuestAccept(Op(),66156,1003929),"missing interviews");
        start.QuestGrant(Op(),[66155]);
        BurialRun(job,pilot,n++);
    }
    return;
}
if(limsaBattleOnly && args[2]=="--recovery")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    var rec=RecoveryCatalog(false);
    int n=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
    {
        var start=Fresh(job,rec,null);
        RouteLevel(start,job,18);
        No(start.QuestAccept(Op(),66154,1003929),"missing 66046");
        start.QuestGrant(Op(),[66045,66046]);
        EquipTrialKit(start,job,17);
        RecoveryRun(job,rec,n++);
    }
    return;
}
if(limsaBattleOnly && (args[2] is "--sastasha" or "--tam-tara" or "--copperbell"))
{
    bool copper=args[2]=="--copperbell";
    bool chain=copper || args[2]=="--tam-tara";
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    Need(manorMaps.RegisterInstance(1036,"s1d1","Sastasha"),"Sastasha terrain");
    Environment.SetEnvironmentVariable("OF_DUTY","1");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
    Environment.SetEnvironmentVariable("OF_DUTY_COMBAT","0");
    if(chain) Need(manorMaps.RegisterInstance(1037,"f1d1","Tam-Tara"),"Tam-Tara terrain");
    if(copper)
    {
        Need(manorMaps.RegisterInstance(1038,"w1d1","Copperbell"),"Copperbell terrain");
        Need(manorMaps.QuestBattleHost(66196,44,274,130)==manorMaps.Maps[130] &&
            manorMaps.QuestBattleHost(66196,44,273,130)==null && manorMaps.QuestBattleHost(66196,43,274,130)==null &&
            !manorMaps.FieldMaps.ContainsKey(130),"town isolation");
        Environment.SetEnvironmentVariable("OF_QB44","1");
        Environment.SetEnvironmentVariable("OF_QB_PROMPT","1");
        Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
        Environment.SetEnvironmentVariable("OF_QB_BIND",null);
        Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
    }
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",copper?"65781,66213,66196":chain?"65781,66213":"65781");
    QuestCatalog Trial4(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    var disabled=Trial4("off");
    Need(plain.Find(65781)==null && disabled.Find(65781)==null && disabled.Find(66213)==null && disabled.Find(66196)==null,"combat required");
    Environment.SetEnvironmentVariable("OF_DUTY_COMBAT","1");
    if(copper)
    {
        Environment.SetEnvironmentVariable("OF_QB44","0");
        Need(Trial4("no44").Find(66196)==null,"no duty without follow-up");
        Environment.SetEnvironmentVariable("OF_QB44","1");
    }
    var cat4=Trial4("on");
    if(copper) Need(plain.Find(66196)==null && cat4.Find(66196) is {IsTrial:true} q3 &&
        cat4.ServedFor(q3,"instance-duty") && cat4.Battles.Served(66196),"Copperbell trial");
    if(chain) Need(plain.Find(66213)==null && cat4.Find(66213) is {IsTrial:true} q2 &&
        cat4.ServedFor(q2,"instance-duty"),"Tam-Tara trial");
    Need(cat4.Find(65781) is {IsTrial:true} q4 && cat4.ServedFor(q4,"instance-duty"),"Sastasha trial");
    var extension=copper?JoinCatalog(true):null;
    for(int routeIndex=copperWorker;routeIndex<copperJobs.Length;routeIndex+=copperWorkers)
    {
        // Preserve the serial route index for speech order, company, dance and gathering.
        var (job4,prior)=copperJobs[routeIndex];
        var run4=Fresh(job4,cat4,null);
        RouteLevel(run4,job4,18);
        No(run4.QuestAccept(Op(),65781,1000972),"missing sea work");
        run4.QuestGrant(Op(),[prior]);
        No(run4.QuestAccept(Op(),66213,1000100),"missing forest work");
        No(run4.QuestAccept(Op(),66196,1001353),"missing desert work");
        CheckFirstDungeon(job4,cat4,4);
        if(chain) CheckFirstDungeon(job4,cat4,2);
        if(copper)
        {
            CheckFirstDungeon(job4,cat4,3);
            RecoveryRun(job4,extension!,routeIndex);
            IfritRun(job4,extension!);
            SpeechRun(job4,extension!,SpeechOrders()[routeIndex%6]);
            CompanyRun(job4,extension!,routeIndex%3);
            CheckHawthorne(job4,SpeechOrders()[routeIndex%6]);
            MilkrootRun(job4,extension!);
            ContactRun(job4,extension!,routeIndex%6);
            MushroomRun(job4,extension!,routeIndex);
            SupplyRun(job4,extension!,routeIndex);
            ClaxioRun(job4,extension!);
            TavernRun(job4,extension!);
            KeepsakeRun(job4,extension!,routeIndex);
            WineRun(job4,extension!,routeIndex);
            SurveyRun(job4,extension!,routeIndex);
            PursuitRun(job4,extension!);
            TotoRun(job4,extension!,routeIndex);
            LetterRun(job4,extension!,routeIndex);
            BeaconRun(job4,extension!,routeIndex);
            AmbushRun(job4,extension!,routeIndex);
            WilredRun(job4,extension!,routeIndex);
            FloatingRun(job4,extension!,routeIndex);
            JoinRun(job4,extension!,routeIndex);
            Console.WriteLine($"PASS route-end {job4} index={routeIndex}");
        }
    }
    if(chain && copperWorker==0)
    {
        Environment.SetEnvironmentVariable("OF_QB44","1");
        var (legacy,_)=OpeningFixture();
        var fixture=Fresh("GLA",legacy,oldTable);
        fixture.QuestGrant(Op(),[66209]);
        CheckDuties("GLA",QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json")),legacy);
        Console.WriteLine("PASS legacy three-duty fixture through QB44");
    }
    return;
}

if(limsaBattleOnly && args[2]=="--uldah-shadow")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    foreach(var k in new[]{"OF_QB_PROMPT","OF_DUTY","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED",
        "OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_ROOM_WARP"})
        Environment.SetEnvironmentVariable(k,"1");
    Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66087,66088,66064");
    Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    var file38=Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json");
    QuestCatalog Trial38(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    Environment.SetEnvironmentVariable("OF_QB38","0");
    Need(Trial38("off").Find(66087)==null && !QuestBattleInstanceDef.Load(file38).ContainsKey(66087),"shadow off");
    Environment.SetEnvironmentVariable("OF_QB38","1");
    var cat38=Trial38("on");
    var def38=QuestBattleInstanceDef.Load(file38)[66087];
    Need(cat38.Find(66087) is {IsTrial:true} && cat38.Battles.Served(66087),"shadow served");
    Need(plain.Find(66087)==null && cat38.Find(66087)?.Step(3)?.QuestBattleId==38 &&
        def38 is {QuestBattleId:38,HostTerritoryId:141,TerritoryTypeId:271,Cfc:336,LevelSync:18,
            PromptSeq:2,BattleSeq:3,PromptScene:8,RequestKind:10,AllBound:true,Enemies.Count:16,ScriptAllies.Count:5} &&
        def38.ScriptWaves.Select(w=>w.Count).SequenceEqual([6,6,1,1,2]) &&
        def38.ScriptWaves.SelectMany(w=>w).Order().SequenceEqual(def38.Enemies.Select(e=>e.Param).Order()) &&
        def38.Enemies.All(e=>e.Param.StartsWith("INIT_POP_",StringComparison.Ordinal)) &&
        def38.ScriptWaves[3].Single()=="INIT_POP_1ST_BOSS" &&
        def38.ScriptWaves[4].SequenceEqual(["INIT_POP_2ND_01","INIT_POP_2ND_02"]),"QB38 offline layout");
    var doors38=RoomWarpHost.Load(root);
    var guard38=new RoomWarpState(131,new(-123.859f,40,95.409f),false,false,false,false,false,new HashSet<int>{66164});
    Need(manorMaps.Maps[210].Pops.TryGetValue(4087066,out var pop38) &&
        System.Numerics.Vector3.Distance(pop38.Position,new(-.018f,-.2f,5.685f))<.01f,"QB38 inside landing");
    Need(doors38.Resolve(guard38 with {Territory=210,Feet=new(.031f,.929f,10.156f)},131085,4107990,manorMaps)
        is {Ok:true,Record:{DestTerritory:131,PopRange:4107979}},"QB38 exit");
    bool Door38(RoomWarpState state,int seq=1,int scene=3,int npc=1004005,long site=4094111)=>
        doors38.ShadowEntry(state,seq,scene,manorMaps,npc,site) is {Ok:true,Record:{DestTerritory:210,PopRange:4087066}};
    Need(Door38(guard38) && Door38(guard38,255,11),"shadow guard door "+
        doors38.ShadowEntry(guard38,1,3,manorMaps,1004005,4094111));
    Need(!Door38(guard38,2) && !Door38(guard38,255) && !Door38(guard38,1,11) &&
        !Door38(guard38,npc:1004002) && !Door38(guard38,site:4094112),"shadow guard mismatch");
    foreach(var bad in new[]{guard38 with {InCombat=true},guard38 with {InDuty=true},guard38 with {Mounted=true},
        guard38 with {ZonePending=true},guard38 with {Territory=210},guard38 with {Feet=default},
        guard38 with {CompletedQuests=new HashSet<int>{66164,66087}},guard38 with {CompletedQuests=new HashSet<int>()}})
        Need(!Door38(bad),"blocked guard");
    foreach(var job38 in new[]{"GLA","PGL","THM"})
    {
        var runs38=Fresh(job38,cat38,null);
        runs38.GrantCareerExperience(Op(),job38,Enumerable.Range(1,13).Sum(RunService.CareerExperienceToNext));
        runs38.QuestGrant(Op(),[66164]);
        Yes(runs38.QuestAccept(Op(),66087,1001353),"shadow accept");
        No(runs38.QuestHandOver(Op(),66087,1004005),"wrong shadow recipient");
        No(runs38.QuestTalk(Op(),66087,1004002),"no skipped letter");
        var bridge38=new QuestHost(runs38,_=>Op(),_=>{}){CurrentTerritory=()=>210};
        bool Handle38(JsonObject msg)=>(bool?)JsonSerializer.SerializeToNode(bridge38.Handle(msg))?["accepted"]==true;
        var letter38=new JsonObject {["type"]="quest-op",["op"]="hand-over",["questId"]=66087,
            ["npc"]=1004002,["instance"]=4094165,["scene"]=4,["seq"]=1,["raw"]=new JsonArray(1),
            ["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000398,["count"]=1})};
        letter38["cancelled"]=true;
        Need(!Handle38(letter38) && Seq38()==1,"cancel shadow letter");
        letter38["cancelled"]=false;
        Need(Handle38(letter38) && !Handle38(letter38) && Seq38()==2,"shadow letter once");
        No(runs38.QuestInteract(Op(),66087,2001427,3978247),"no skipped prompt");
        Need(!Handle38(new JsonObject{["type"]="quest-op",["op"]="battle-result",["questId"]=66087,
            ["questBattleId"]=38,["won"]=true}) && Seq38()==2,"no fake shadow win");
        int Seq38()=>runs38.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66087).Seq;
        Func<string>? fight38=null;
        var origin38=new TownLocation(141,246.949,-17.085,-131.47,0);
        int source38=140;
        var host38=new QuestBattleInstanceHost(new Dictionary<int,QuestBattleInstanceDef>{{66087,def38}},cat38,
            runs38,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true, SourceTerritory=()=>source38,
            EnterWorld=(def,story,comp)=>
            {
                Need(story.Allies.Count==5 && !comp,"QB38 allies");
                fight38=StageWaves(runs38,job38,def,story,comp,origin38);
                return (null,new QuestBattleSpot(141,origin38.X,origin38.Y,origin38.Z,0));
            }
        };
        var st38=new StationTrial(new(false,StationTrial.BattleInstance),cat38,runs38,_=>Op(),Console.WriteLine){Instance=host38};
        No(st38.BattleEnter(66087,38,0,2001427,3978247),"wrong shadow zone");
        source38=141;
        foreach(var invalid in new[]{"seq=early","noenemies"})
        {
            var blocked=new QuestBattleInstanceHost(new Dictionary<int,QuestBattleInstanceDef>{{66087,def38}},cat38,
                runs38,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(invalid))
                {DutyOn=()=>true,SourceTerritory=()=>141};
            var negative=new StationTrial(new(false,StationTrial.BattleInstance),cat38,runs38,_=>Op(),Console.WriteLine){Instance=blocked};
            Need(negative.BattleCheck(66087,38,0,2001427,3978247).Reason=="wrong-shadow-prompt","reject "+invalid);
        }
        Need(Seq38()==2 && fight38==null && host38.TakePendingEnter()==null,"shadow refusal unchanged");
        No(st38.BattleCheck(66087,38,0,2001427,3978248),"wrong shadow site");
        Yes(st38.BattleCheck(66087,38,0,2001427,3978247),"shadow check");
        var retry38=new QuestBattleInstanceHost(new Dictionary<int,QuestBattleInstanceDef>{{66087,def38}},cat38,
            runs38,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,SourceTerritory=()=>141,
            EnterWorld=(_,_,_)=>(null,new QuestBattleSpot(141,origin38.X,origin38.Y,origin38.Z,0))
        };
        var retryStation38=new StationTrial(new(false,StationTrial.BattleInstance),cat38,runs38,_=>Op(),Console.WriteLine){Instance=retry38};
        foreach(var reason in new[]{"lost","timeout","abandoned","won"})
        {
            Yes(retryStation38.BattleEnter(66087,38,0,2001427,3978247),"shadow retry");
            if(reason=="won") Environment.SetEnvironmentVariable("OF_QB38","0");
            Need(retry38.TakePendingEnter()!=null && retry38.Result(reason)!.Value.Quest.Count==0 &&
                retry38.Result("won")==null && retry38.Return()!=null && Seq38()==2,"refused shadow result "+reason);
            Environment.SetEnvironmentVariable("OF_QB38","1");
        }
        Yes(st38.BattleEnter(66087,38,0,2001427,3978247),"shadow enter");
        Need(Seq38()==2 && host38.TakePendingEnter()!=null && fight38!=null,"wait for win");
        var result38=fight38!();
        var applied38=host38.Result(result38)!.Value;
        Need(result38=="won" && applied38.Quest.Count==1 && applied38.Quest.All(a=>a.Accepted) && Seq38()==255 &&
            host38.Return()!=null && host38.Return()==null,"QB38 win and return "+job38);
        runs38=Fresh(job38,cat38,null,true);
        Yes(runs38.QuestComplete(Op(),66087,1004003,-1),"shadow report");
        No(runs38.QuestComplete(Op(),66087,1004003,-1),"shadow paid once");
        CheckDinner(job38,cat38);
        CheckBanquet(job38,cat38);
        CheckUldahEnvoy(job38,cat38);
        Console.WriteLine($"PASS QB38 offline {job38} five waves, 16 deaths, 5 allies, report and 66177/66088");
    }
    return;
}
if(limsaBattleOnly && args[2]=="--uldah-captain")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    CaptainFieldCheck.Run(root,tmp,StageWaves);
    return;
}
if(limsaBattleOnly && args[2]=="--uldah-cookie")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    CookieFieldCheck.Run(root,tmp,StageWaves);
    return;
}
if(limsaBattleOnly && args[2]=="--limsa-qb36")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    const int id=66080, actor=1003283, site=4102420, receiver=1003282;
    string[] keys=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT","OF_QB_BIND",
                   "OF_QB_WIRE","OF_QB36","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS_SEED","OF_ROOM_WARP"];
    var previous=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys)
            Environment.SetEnvironmentVariable(k,k switch {"OF_QUEST_BATTLE"=>"instance","OF_QB_BIND" or "OF_QB_WIRE"=>"",_=>"1"});
        QuestCatalog Trial36(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,name),[id],Console.WriteLine),original);
        foreach(var key in keys.Where(k=>k!="OF_ROOM_WARP"))
        {
            var on=Environment.GetEnvironmentVariable(key);
            Environment.SetEnvironmentVariable(key,key switch {"OF_QB_BIND"=>"strict","OF_QB_WIRE"=>"seq=early","OF_QUEST_VARS_SEED"=>"off",_=>"0"});
            Need(Trial36("without-"+key).Find(id)==null,"QB36 unsafe "+key);
            Environment.SetEnvironmentVariable(key,on);
        }
        var cat=Trial36("qb36");
        Need(cat.Find(id)?.IsTrial==true && plain.Find(id)==null,"QB36 isolated");
        QuestCatalog DinnerCatalog(string suffix)=>QuestCatalog.LoadTrial(
            QuestTrial.Resolve(original,root,Path.Combine(sandbox,"dinner-"+suffix),[66081],Console.WriteLine),original);
        Environment.SetEnvironmentVariable("OF_ROOM_WARP","0");
        Need(DinnerCatalog("off").Find(66081)==null,"no entry without room support");
        Environment.SetEnvironmentVariable("OF_ROOM_WARP","1");
        var dinner=DinnerCatalog("on");
        Need(dinner.Find(66081)?.IsTrial==true && plain.Find(66081)==null,"dinner trial only");
        var rooms=RoomWarpHost.Load(root);
        var door=new RoomWarpState(129,new(9.193f,20.981f,-15.184f),false,false,false,false,false,new HashSet<int>{66226});
        Need(!rooms.AdmiralEntry(door,1,8,manorMaps).Ok && !rooms.AdmiralEntry(door,255,4,manorMaps).Ok &&
            !rooms.AdmiralEntry(door with {Feet=default},255,8,manorMaps).Ok &&
            !rooms.AdmiralEntry(door with {InCombat=true},255,8,manorMaps).Ok &&
            !rooms.AdmiralEntry(door with {ZonePending=true},255,8,manorMaps).Ok,"dinner access checks");
        var table36=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
        foreach(var job36 in new[]{"MRD","ACN"})
        {
            var run36=Fresh(job36,cat,null);
            QuestEntry Active36()=>run36.GetQuestSnapshot(Op()).Active.Single(q=>q.Quest==id);
            RouteLevel(run36,job36,14);
            No(run36.QuestAccept(Op(),id,1000972),"tattoo prerequisite");
            run36.QuestGrant(Op(),[66225]);
            Yes(run36.QuestAccept(Op(),id,1000972),"QB36 offer");
            Need(Active36().Seq==1 && Active36().Counters.GetValueOrDefault("UI8BH")==1,"letter seeded");
            int zone36=138;
            var bridge36=new QuestHost(run36,_=>Op(),_=>{}) {CurrentTerritory=()=>zone36};
            bool Letter(int item=2000519,int qty=1,int instance=4102426,bool cancel=false,int scene=2)
            {
                var msg=new JsonObject {["type"]="quest-op",["op"]="hand-over",["questId"]=id,["npc"]=receiver,
                    ["seq"]=1,["scene"]=scene,["result"]=1,["cancelled"]=cancel,["instance"]=instance,
                    ["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=qty})};
                return (bool?)JsonSerializer.SerializeToNode(bridge36.Handle(msg))?["accepted"]==true;
            }
            Need(!Letter(),"letter in wrong zone");
            zone36=128;
            Need(!Letter(cancel:true) && !Letter(scene:3) && !Letter(0) && !Letter(qty:2) && !Letter(instance:4102420)
                && Active36().Counters.GetValueOrDefault("UI8BH")==1,"invalid letter");
            Need(Letter() && !Letter(),"deliver once");
            run36=Fresh(job36,cat,null,true);
            Need(Active36().Seq==2 && Active36().Counters.GetValueOrDefault("UI8BH")==0,"letter consumed");
            No(run36.QuestTalk(Op(),id,actor),"no bypass");
            No(run36.QuestBattleResult(Op(),id,24,true),"wrong battle");
            Func<string>? fight=null;
            var launch=new TownLocation(138,668.055,7.298,533.165,0);
            var host36=new QuestBattleInstanceHost(table36,cat,run36,_=>Op(),Console.WriteLine,
                QuestBattleInstanceHost.ParseTokens(job36=="MRD"?"companions":""))
            {
                DutyOn=()=>true,SourceTerritory=()=>zone36,
                EnterWorld=(_,_,_)=>(null,new QuestBattleSpot(138,launch.X,launch.Y,launch.Z,0))
            };
            var station36=new StationTrial(new(false,StationTrial.BattleInstance),cat,run36,_=>Op(),Console.WriteLine){Instance=host36};
            No(station36.BattleCheck(id,36,actor,0,site),"wrong zone");
            zone36=138;
            No(station36.BattleEnter(id,36,receiver,0,4102426),"letter is not entry");
            No(station36.BattleEnter(id,36,actor,0,site+1),"wrong site");
            Yes(station36.BattleCheck(id,36,actor,0,site),"briefing");
            Need(host36.TakePendingEnter()==null && Active36().Seq==2,"check only");
            foreach(var reason in new[]{"lost","timeout","abandoned"})
            {
                Yes(station36.BattleEnter(id,36,actor,0,site),"retry "+reason);
                Need(host36.TakePendingEnter()!=null && host36.Result(reason)!.Value.Quest.Count==0 &&
                     host36.Result("won")==null && host36.Return()!=null && Active36().Seq==2,"retry unchanged");
            }
            host36.EnterWorld=(def,story,comp)=>{
                Need(!comp && story.Allies.Count==5 && story.Enemies.Count==16 &&
                    story.Enemies.All(e=>!e.Param.Contains("NOTAR")) && story.Waves.Count==5,"QB36 actors");
                fight=StageWaves(run36,job36,def,story,comp,launch);
                return (null,new QuestBattleSpot(138,launch.X,launch.Y,launch.Z,launch.Facing));
            };
            Yes(station36.BattleEnter(id,36,actor,0,site),"enter");
            Need(host36.TakePendingEnter()!=null && Active36().Seq==2 && fight!=null,"victory required");
            var result=fight!();
            var credit=host36.Result(result)!.Value;
            var back=JsonSerializer.SerializeToElement(host36.Return());
            Need(back.GetProperty("returnTerritory").GetInt32()==138 && host36.Return()==null && host36.Result(result)==null,"return once");
            Need(result=="won" && credit.Quest.Single() is {Accepted:true, Entry.Seq:255} && Active36().Seq==255,
                $"QB36 {job36} result={result}");
            var reward=run36.QuestComplete(Op(),id,receiver,-1);
            Need(reward.Accepted && reward.Reward is {Gil:220,Exp:>0} &&
                reward.Reward.Items.Contains(new QuestRewardItemDef(4427,1)),"ring");
            No(run36.QuestComplete(Op(),id,receiver,-1),"double claim");
            var next36=Fresh(job36,plain,null,true);
            Need(next36.GetQuestSnapshot(Op()).Completed.Contains(id),"persisted");
            Yes(next36.QuestAccept(Op(),66226,receiver),"invitation");
            Yes(next36.QuestTalk(Op(),66226,1000972),"Baderon");
            Yes(next36.QuestTalk(Op(),66226,1003355),"outfitter");
            var boots=next36.QuestComplete(Op(),66226,1000972,-1);
            Need(boots.Accepted && boots.Reward is {Gil:230,Exp:>0} &&
                 boots.Reward.Items.Contains(new QuestRewardItemDef(3760,1)),"boots");
            Need(Fresh(job36,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(66226),"invitation persisted");
            Console.WriteLine($"PASS QB36 {job36} 280 to 138, ring and boots, gil=220+230, 66226 reload");
            var guest=Fresh(job36,dinner,null,true);
            SlotChange Shoes()=>guest.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==3760);
            var bag=Shoes();
            Need(bag.Container!=1000 && bag.Quantity==1,"actual shoes in bag");
            Yes(guest.QuestAccept(Op(),66081,1000972),"dinner");
            Need(guest.QuestTalk(Op(),66081,1001029).Reason=="dinner-shoes-not-equipped","bag only");
            void SwapShoes(int container,int slot)
            {
                var src=Shoes();
                var res=guest.InventoryOperate(Op(),new InventoryRequest("exchange",src.Container,src.Slot,
                    SrcItem:3760,DstContainer:container,DstSlot:slot));
                Need(res.Result.Accepted,"shoes exchange "+res.Result.Reason);
            }
            SwapShoes(1000,7);
            SwapShoes(bag.Container,bag.Slot);
            No(guest.QuestTalk(Op(),66081,1001029),"boots removed");
            SwapShoes(1000,7);
            guest=Fresh(job36,dinner,null,true);
            Need(Shoes() is {Container:1000,Slot:7},"boots equipped after reload");
            No(guest.QuestTalk(Op(),66081,1003355),"not the guide");
            Yes(guest.QuestTalk(Op(),66081,1001029),"admission");
            No(guest.QuestTalk(Op(),66081,1001029),"duplicate");
            var stage=guest.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66081).Seq;
            var inside=rooms.AdmiralEntry(door,stage,8,manorMaps);
            Need(inside.Ok && inside.Record is {DestTerritory:198,PopRange:4146949},"admiral entry "+inside.Reason);
            var exit=rooms.Find(131123,4179320)!;
            Need(rooms.Resolve(door with {Territory=198,Feet=exit.Position},131123,4179320,manorMaps).Ok,"walk out");
            var dinnerPay=guest.QuestComplete(Op(),66081,1002694,-1);
            Need(dinnerPay.Accepted && dinnerPay.Reward is {Gil:319,Exp:>0},"admiral reward");
            guest=Fresh(job36,plain,null,true);
            Need(guest.GetQuestSnapshot(Op()).Completed.Contains(66081) && Shoes().Container==1000,"dinner persisted");
            Console.WriteLine($"PASS 66081 {job36} boots, room 198, exit, gil=319 reload");
        }
    }
    finally {foreach(var (k,v) in previous) Environment.SetEnvironmentVariable(k,v);}
    return;
}

if(limsaBattleOnly && args[2]=="--limsa-qb24")
{
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    string[] keys=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT","OF_QB_BIND","OF_QB_WIRE","OF_QB24"];
    var previous=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys)
            Environment.SetEnvironmentVariable(k,k switch {"OF_QUEST_BATTLE"=>"instance","OF_QB_BIND" or "OF_QB_WIRE"=>"",_=>"1"});
        const int id=65950, captain=1002237, site=3766655;
        QuestCatalog Trial24(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,name),[id],Console.WriteLine),original);
        foreach(var key in keys)
        {
            var on=Environment.GetEnvironmentVariable(key);
            Environment.SetEnvironmentVariable(key,key switch {"OF_QB_BIND"=>"strict","OF_QB_WIRE"=>"seq=early",_=>"0"});
            Need(Trial24("without-"+key).Find(id)==null,"QB24 unsafe "+key);
            Environment.SetEnvironmentVariable(key,on);
        }
        var cat24=Trial24("qb24");
        Need(cat24.Find(id)?.IsTrial==true && plain.Find(id)==null,"QB24 isolated");
        var dir24=Path.Combine(root,"data/original-client/quest-battles");
        var table24=QuestBattleInstanceDef.Load(Path.Combine(dir24,"instance-bindings.json"));
        foreach(var job24 in new[]{"MRD","ACN"})
        foreach(var support in new[]{false,true})
        {
            var run24=Fresh(job24,cat24,null);
            QuestEntry Active24()=>run24.GetQuestSnapshot(Op()).Active.Single(q=>q.Quest==id);
            RouteLevel(run24,job24,14);
            run24.QuestGrant(Op(),[65949]);
            Yes(run24.QuestAccept(Op(),id,captain),"QB24 offer");
            int first=support?1002229:1002240;
            Yes(run24.QuestTalk(Op(),id,first),"first guard");
            Need(Active24().Seq==1 && Active24().Counters.GetValueOrDefault(support?"UI8AL":"UI8BH")==1,"individual guard counter");
            No(run24.QuestTalk(Op(),id,first),"duplicate guard");
            No(run24.QuestTalk(Op(),id,1002651),"early pirate");
            run24=Fresh(job24,cat24,null,true);
            Yes(run24.QuestTalk(Op(),id,support?1002240:1002229),"second guard");
            Need(Active24().Seq==2,"pirate");
            Func<string>? fight=null;
            var launch=new TownLocation(135,167.559,14.096,683.925,0);
            int zone24=135;
            var host24=new QuestBattleInstanceHost(table24,cat24,run24,_=>Op(),Console.WriteLine,
                QuestBattleInstanceHost.ParseTokens(support?"companions":""))
            {
                DutyOn=()=>true,SourceTerritory=()=>zone24,
                WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir24,qb),
                EnterWorld=(def,story,comp)=>{
                    Need(!comp && story.Allies.Count==2 && story.Enemies.Count==13 && story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual([4,5,4]),"QB24 three waves");
                    fight=StageWaves(run24,job24,def,story,comp,launch);
                    return (null,new QuestBattleSpot(135,launch.X,launch.Y,launch.Z,launch.Facing));
                }
            };
            var station24=new StationTrial(new(false,StationTrial.BattleInstance),cat24,run24,_=>Op(),Console.WriteLine){Instance=host24};
            No(station24.BattleEnter(id,24,1002651,0,3961746),"pirate cannot start QB24");
            Yes(run24.QuestTalk(Op(),id,1002651),"pirate departs");
            Need(Active24().Seq==3 && Active24().Counters.GetValueOrDefault("UI8AL")==0,"captain prompt unlocked");
            No(run24.QuestTalk(Op(),id,captain),"no prompt bypass");
            No(run24.QuestBattleResult(Op(),id,29,true),"wrong battle");
            No(run24.QuestBattleResult(Op(),id,24,false),"loss grants nothing");
            Need(Active24().Seq==3,"loss leaves prompt");
            zone24=134;
            No(station24.BattleCheck(id,24,captain,0,site),"wrong zone");
            zone24=135;
            No(station24.BattleEnter(id,24,0,2001730,4234827),"prop");
            No(station24.BattleEnter(id,24,captain,0,site+1),"wrong site");
            Yes(station24.BattleCheck(id,24,captain,0,site),"captain");
            Need(fight==null && host24.TakePendingEnter()==null && Active24().Seq==3,"check no changes");
            var enterWorld24=host24.EnterWorld;
            host24.EnterWorld=(_,_,_)=>(null,new QuestBattleSpot(135,launch.X,launch.Y,launch.Z,0));
            foreach(var reason24 in new[]{"lost","timeout","abandoned"})
            {
                Yes(station24.BattleEnter(id,24,captain,0,site),"retry "+reason24);
                Need(host24.TakePendingEnter()!=null && host24.Result(reason24)!.Value.Quest.Count==0 &&
                     host24.Result("won")==null && host24.Return()!=null && Active24().Seq==3,"retry unchanged");
            }
            host24.EnterWorld=enterWorld24;
            Yes(station24.BattleEnter(id,24,captain,0,site),"enter");
            Need(host24.TakePendingEnter()!=null && Active24().Seq==3 && fight!=null,"victory required");
            var result=fight!();
            var credit=host24.Result(result)!.Value;
            var back=JsonSerializer.SerializeToElement(host24.Return());
            Need(back.GetProperty("returnTerritory").GetInt32()==135 && host24.Return()==null && host24.Result(result)==null,"return once");
            Need(result=="won" && credit.Quest.Single() is {Accepted:true, Entry.Seq:4} && Active24().Seq==4,
                $"QB24 {job24} support={support} result={result}");
            Yes(run24.QuestTalk(Op(),id,1002238),"debrief");
            var reward24=run24.QuestComplete(Op(),id,captain,-1);
            Need(reward24.Accepted && reward24.Reward is {Gil:212,Exp:>0},"QB24 reward");
            No(run24.QuestComplete(Op(),id,captain,-1),"double claim");
            var next24=Fresh(job24,plain,null,true);
            Need(next24.GetQuestSnapshot(Op()).Completed.Contains(id),"persisted");
            Yes(next24.QuestAccept(Op(),66225,captain),"tattoo");
            No(next24.QuestComplete(Op(),66225,captain,-1),"wrong receiver");
            var report24=next24.QuestComplete(Op(),66225,1000972,-1);
            Need(report24.Accepted && report24.Reward is {Gil:239,Exp:>0},"tattoo reward");
            Need(Fresh(job24,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(66225),"tattoo persisted");
            Console.WriteLine($"PASS QB24 {job24} requestedCompanions={support} scriptAllies=2 territory=249 return=135 gil=212 exp={reward24.Reward!.Exp} reload");
        }
    }
    finally { foreach(var (k,v) in previous) Environment.SetEnvironmentVariable(k,v); }
    return;
}

if(limsaBattleOnly)
{
    // Only the prerequisite, route level, equipment and approach positions are synthetic.
    // Success must come from the field simulation and both result adapters.
    manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
    string[] keys29=["OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT","OF_QB_BIND","OF_QB_WIRE"];
    var previous29=keys29.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys29)
            Environment.SetEnvironmentVariable(k,k switch {"OF_QUEST_BATTLE"=>"instance","OF_QB_BIND" or "OF_QB_WIRE"=>"",_=>"1"});
        var catalog29=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"limsa-qb29"),[66005],Console.WriteLine),original);
        Need(catalog29.Find(66005)?.IsTrial==true && plain.Find(66005)==null,"QB29 trial registration");
        var dir29=Path.Combine(root,"data/original-client/quest-battles");
        var data29=QuestBattleInstanceDef.Load(Path.Combine(dir29,"instance-bindings.json"));
        foreach(var job29 in new[]{"MRD","ACN"})
        foreach(var companions29 in new[]{false,true})
        {
            var s29=Fresh(job29,catalog29,null);
            int Seq29()=>s29.GetQuestSnapshot(Op()).Active.Single(q=>q.Quest==66005).Seq;
            RouteLevel(s29,job29,9);
            s29.QuestGrant(Op(),[66004]);
            Yes(s29.QuestAccept(Op(),66005,1002626),"QB29 offer");
            foreach(var npc29 in new[]{1002633,1002645,1002646})
                Yes(s29.QuestTalk(Op(),66005,npc29),"QB29 briefing");
            Need(Seq29()==4,"QB29 prompt");
            Func<string>? fight29=null;
            var launch29=new TownLocation(134,-34.8364,10.8796,-432.1203,-1.23); // actor 3949674
            var host29=new QuestBattleInstanceHost(data29,catalog29,s29,_=>Op(),Console.WriteLine,
                QuestBattleInstanceHost.ParseTokens(companions29?"companions":""))
            {
                DutyOn=()=>true,SourceTerritory=()=>134,
                WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir29,qb),
                EnterWorld=(def,story,comp)=>{
                    Need(def.TerritoryTypeId==272 && def.HostTerritoryId==134 && def.Cfc==333 && def.LevelSync==13 &&
                        comp==companions29 && def.AllBound && story.Enemies.Count==1 &&
                        story.Enemies.Single() is {LevelId:4082418,BNpcBaseId:549,BNpcNameId:30},"QB29 bound golem");
                    fight29=StageWaves(s29,job29,def,story,comp,launch29);
                    return (null,new QuestBattleSpot(134,launch29.X,launch29.Y,launch29.Z,launch29.Facing));
                }
            };
            var station29=new StationTrial(new(false,StationTrial.BattleInstance),catalog29,s29,_=>Op(),Console.WriteLine){Instance=host29};
            No(station29.BattleCheck(66005,29,1002648,0,3949676),"QB29 wrong actor");
            Yes(station29.BattleCheck(66005,29,1002647,0,3949674),"QB29 check");
            Need(fight29==null && host29.TakePendingEnter()==null && Seq29()==4,"QB29 check unchanged");
            Yes(station29.BattleEnter(66005,29,1002647,0,3949674),"QB29 enter");
            Need(host29.TakePendingEnter()!=null && Seq29()==4 && fight29!=null,"QB29 pending");
            var outcome29=fight29!();
            var credit29=host29.Result(outcome29)!.Value;
            var back29=JsonSerializer.SerializeToElement(host29.Return());
            Need(back29.GetProperty("returnTerritory").GetInt32()==134 &&
                back29.GetProperty("x").GetDouble()==launch29.X && back29.GetProperty("y").GetDouble()==launch29.Y &&
                back29.GetProperty("z").GetDouble()==launch29.Z && back29.GetProperty("rot").GetDouble()==launch29.Facing &&
                host29.Return()==null && host29.Result(outcome29)==null,"QB29 return exactly once");
            Need(outcome29=="won" && credit29.Quest.Count==1 && credit29.Quest.All(x=>x.Accepted && x.Entry is {Quest:66005,Seq:6}) && Seq29()==6,
                $"QB29 {job29} companions={companions29} outcome={outcome29}");
            Yes(s29.QuestTalk(Op(),66005,1002626),"QB29 debrief");
            Yes(s29.QuestTalk(Op(),66005,1002626),"QB29 instructions");
            Need(Seq29()==255,"QB29 Baderon report");
            var pay29=s29.QuestComplete(Op(),66005,1000972,-1);
            Yes(pay29,"QB29 reward");
            Need(pay29.Reward is {Gil:177,Exp:>0},"QB29 rewarded");
            No(s29.QuestComplete(Op(),66005,1000972,-1),"QB29 duplicate reward");
            Need(Fresh(job29,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(66005),"QB29 persisted");
            Console.WriteLine($"PASS QB29 {job29} companions={companions29} territory=272 return=134 gil=177 exp={pay29.Reward!.Exp} reload");
        }
    }
    finally { foreach(var (k,v) in previous29) Environment.SetEnvironmentVariable(k,v); }
    Console.WriteLine("PASS 4 Limsa QB29 field battles, trial credit, return and rewards");
    return;
}

Need(plain.Find(66207)==null && plain.Battles.ByQuest.ContainsKey(66086), "review changed catalog");
var merged = QuestTrial.Resolve(original,root,Path.Combine(sandbox,"catalog"),[66207],Console.WriteLine);
var trial = QuestCatalog.LoadTrial(merged,original);
Need(trial.Find(66207) is { Trade: not null, Vars: not null } &&
    trial.Battles.ByQuest.ContainsKey(66086) && trial.QuestExp!=null && plain.QuestExp!=null,"missing trial sidecar");
Need(trial.Quests.Keys.Except(plain.Quests.Keys).SequenceEqual(new[]{66207}) &&
    !plain.Quests.Keys.Except(trial.Quests.Keys).Any(),"unexpected trial delta");

// Local test catalog only. Keep the original zero-quantity ToDo, object and rewards.
// The ordinary kill table has no counter and must not be used for this compound objective.
var baseDoc=JsonNode.Parse(File.ReadAllBytes(merged))!.AsObject();
var oreDef=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
    ["quests"]!.AsArray().Single(x=>(int)x!["questId"]! == 65843)!.DeepClone();
var oreStep=oreDef["steps"]!.AsArray().Single(x=>(int)x!["seq"]! == 1)!;
Need((string)oreStep["type"]! == "kill" && oreStep["kills"]!.AsArray().Count == 3,"review ore source");
oreStep["type"]="station-proof";
oreStep["kills"]=new JsonArray();
baseDoc["quests"]!.AsArray().Add(oreDef);
var orePath=Path.Combine(sandbox,"ore-catalog.json");
File.WriteAllText(orePath,baseDoc.ToJsonString());
var oreTrial=QuestCatalog.LoadTrial(orePath,original);
Need(trial.Find(65843)==null && oreTrial.Find(65843)!=null,"isolated ore catalog");

var cookie=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/trial/65856.json")))!;
baseDoc["quests"]!.AsArray().Add(cookie);
var cookiePath=Path.Combine(sandbox,"cookie-catalog.json");
File.WriteAllText(cookiePath,baseDoc.ToJsonString());
var cookieTrial=QuestCatalog.LoadTrial(cookiePath,original);
Need(cookieTrial.Find(65856)?.Trade!=null && !cookieTrial.Battles.ByQuest[65856].Waive,"QB18 candidate only");

// The source has three repeated eventEnemy rows. Validate the independent placements
// and replace only the synthetic catalog's ordinary kill step, never the base table.
var stone=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-data-3/66039.json")))!;
var quarry=stone["steps"]!.AsArray().Single(x=>(int)x!["seq"]! == 1)!;
Need((string)quarry["type"]! == "kill" && (int)quarry["todos"]![0]!["qty"]! == 2 &&
     (int)quarry["todos"]![0]!["counterMax"]! == 3 &&
     quarry["e27EnemyRows"]!.AsArray().Select(x=>((int)x!["levelRow"]!,(int)x["object"]!,(int)x["territoryId"]!))
       .SequenceEqual([(3952090,187,140),(3952281,187,140),(3952286,187,140)]),"review malachite sources");
quarry["type"]="station-proof";
quarry["kills"]=new JsonArray();
baseDoc["quests"]!.AsArray().Add(stone);
var stonePath=Path.Combine(sandbox,"stone-catalog.json");
File.WriteAllText(stonePath,baseDoc.ToJsonString());
var stoneTrial=QuestCatalog.LoadTrial(stonePath,original);
var recoveryDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var recoveryRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-cap-4/66154.json")))!;
var recoveryStep=recoveryRow["steps"]![1]!;
Need((string)recoveryStep["type"]! == "kill" && (int)recoveryStep["seq"]! == 1,"review recovery source");
var sites=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/npcs/145.json")))!["npcs"]!.AsArray();
for(int i=0;i<3;i++)
{
    var site=sites.Single(x=>(int)x!["instanceId"]! == 3975199+i)!;
    Need((int)site["enpcBaseId"]! == 1003942+i && site["spawn"]!["questIds"]!.AsArray().Any(q=>(int)q! == 66154)
        && site["handlers"]!.AsArray().Any(h=>(int?)h!["questId"] == 66154),"recovery site binding");
}
recoveryStep["type"]="station-proof";
recoveryStep["kills"]=new JsonArray();
recoveryDoc["quests"]!.AsArray().Add(recoveryRow);
var recoveryPath=Path.Combine(sandbox,"recovery-catalog.json");
File.WriteAllText(recoveryPath,recoveryDoc.ToJsonString());
var recoveryTrial=QuestCatalog.LoadTrial(recoveryPath,original);
Need(plain.Find(66154)==null && recoveryTrial.Find(66154)?.Vars!=null,"isolated recovery catalog");
Need(cookieTrial.Find(66039)==null && stoneTrial.Find(66039)?.Vars!=null,"isolated malachite catalog");

var baronPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"baron"),[69389],Console.WriteLine);
var baronTrial=QuestCatalog.LoadTrial(baronPath,original);
Need(baronTrial.Quests.Keys.Except(plain.Quests.Keys).SequenceEqual([69389]) &&
     baronTrial.Find(69389)?.Step(1)?.Kills is [{EventLevelRow:4142933,BNpcNameId:328}],"baron trial identity");

var shadowDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var shadowRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-cap-3/66087.json")))!["definition"]!.DeepClone();
shadowDoc["quests"]!.AsArray().Add(shadowRow);
var shadowPath=Path.Combine(sandbox,"shadow.json");
File.WriteAllText(shadowPath,shadowDoc.ToJsonString());
var shadowCat=QuestCatalog.LoadTrial(shadowPath,original);
var shadowDef=QuestBattleInstanceDef.Load(Path.Combine(root,"work/codex/takeover3/arr-city-rules/qb38-open.json"))[66087];
Need(!shadowDef.Waive && !shadowDef.AllBound && shadowDef.Enemies.Count==34 && plain.Find(66087)==null,"QB38 stays offline");

// Verify all six legs against the original ToDo placements and the next target city.
var envoyDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var envoyRows=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
    ["quests"]!.AsArray().Where(x=>(int)x!["questId"]! is 66043 or 66064 or 66082).ToArray();
Need(envoyRows.Length==3,"three envoy definitions");
foreach(var row in envoyRows)
{
    var id=(int)row!["questId"]!;
    var copy=row.DeepClone();
    JsonNode Step(int n)=>copy["steps"]!.AsArray().Single(x=>(int)x!["seq"]! == n)!;
    foreach(int n in new[]{3,7})
    {
        var leg=RunService.EnvoyLeg(id,n)!;
        var step=Step(n);
        var point=step["targetEobj"]!.AsArray().Single(x=>x!["levelRow"]!=null)!;
        Need((string)step["type"]! == "wait-at-location" && (int)point["territoryId"]! == leg.From &&
            (int)point["levelRow"]! == leg.Placement && (int)point["eobjId"]! == leg.Object &&
            (int)Step(n-1)["targetEnpc"]![0]!["territoryId"]! == leg.From &&
            (int)Step(n+1)["targetEnpc"]![0]!["territoryId"]! == leg.To,"leg source and destination");
        step["targetEobj"]=new JsonArray(point.DeepClone());
        step["type"]="envoy-flight";
    }
    Need((string)Step(5)["type"]! == "investigate","appraisal source");
    Step(5)["type"]="deliver-item";
    Step(5)["targetEobj"]=new JsonArray();
    envoyDoc["quests"]!.AsArray().Add(copy);
}
var envoyPath=Path.Combine(sandbox,"envoy.json");
File.WriteAllText(envoyPath,envoyDoc.ToJsonString());
var envoyCat=QuestCatalog.LoadTrial(envoyPath,original);

var dutyData=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"));
var burialDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var burialRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
    ["quests"]!.AsArray().Single(x=>(int)x!["questId"]! == 66156)!;
burialDoc["quests"]!.AsArray().Add(burialRow.DeepClone());
var burialPath=Path.Combine(sandbox,"burial.json");
File.WriteAllText(burialPath,burialDoc.ToJsonString());
var burialTrial=QuestCatalog.LoadTrial(burialPath,original);
Need(plain.Find(66156)==null && burialTrial.Find(66156)?.Vars!=null,"isolated burial trial");
var rescueDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var rescueRows=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
    ["quests"]!.AsArray().Where(x=>(int)x!["questId"]! is 66157 or 66158).ToArray();
var rescueStep=rescueRows.Single(x=>(int)x!["questId"]! == 66157)!["steps"]![2]!;
Need((string)rescueStep["type"]! == "kill" && rescueStep["kills"]!.AsArray().Select(x=>
    ((int)x!["eventEnemy"]!["levelRow"]!, (int)x["bnpcBaseId"]!, (int)x["bnpcNameId"]!))
    .Order().SequenceEqual([(4102012,18,1218),(4102013,19,1219)]),"rescue pair");
var trigger=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/range-triggers.json")))!
    ["rows"]!.AsArray().Single(x=>(int)x!["questId"]! == 66157)!;
Need((int)trigger["seq"]! == 2 && (int)trigger["territory"]! == 145 && (int)trigger["levelRow"]! == 4102016,
    "rescue trigger");
var ourcen=sites.Single(x=>(int)x!["enpcBaseId"]! == 1003975)!;
Need((int)ourcen["instanceId"]! == 4102002 && ourcen["spawn"]!["questIds"]!.AsArray().Any(x=>(int)x! == 66157),
    "rescue actor");
var leaflet=sites.Parent!["eobjs"]!.AsArray().Single(x=>(int)x!["eobjBaseId"]! == 2001410)!;
Need((int)leaflet["instanceId"]! == 3975264 && (string)leaflet["layer"]! == "QST_SUBWIL_114","leaflet layout");
rescueStep["type"]="station-proof";
rescueStep["kills"]=new JsonArray();
foreach(var row in rescueRows) rescueDoc["quests"]!.AsArray().Add(row!.DeepClone());
var rescuePath=Path.Combine(sandbox,"rescue.json");
File.WriteAllText(rescuePath,rescueDoc.ToJsonString());
var rescueTrial=QuestCatalog.LoadTrial(rescuePath,original);
Need(plain.Find(66157)==null && plain.Find(66158)==null && rescueTrial.Find(66158)?.Vars!=null,"rescue trial only");
var disguiseDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var disguiseRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
    ["quests"]!.AsArray().Single(x=>(int)x!["questId"]! == 66110)!;
disguiseDoc["quests"]!.AsArray().Add(disguiseRow.DeepClone());
var disguisePath=Path.Combine(sandbox,"disguise.json");
File.WriteAllText(disguisePath,disguiseDoc.ToJsonString());
var disguiseTrial=QuestCatalog.LoadTrial(disguisePath,original);
Need(plain.Find(66110)==null && disguiseTrial.Find(66110)?.Vars!=null,"isolated disguise catalog");


var (dutyTrial,dutyRows)=OpeningFixture();

// The ambush and the Ifrit duty have separate completion signals. Keep the disputed trigger isolated.
var ifritDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var ifritRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-cap-1/65879.json")))!;
var ifritSteps=ifritRow["steps"]!.AsArray();
Need(ifritSteps.Select(x=>(int)x!["seq"]!).SequenceEqual([0,1,2,3,4,5,255]) &&
    (string)ifritSteps[2]!["type"]! == "wait-at-location" && (string)ifritSteps[4]!["type"]! == "quest-battle" &&
    (int)ifritRow["instances"]![0]!["cfcId"]! == 56,"review 65879 stages");
ifritSteps[2]!["type"]="quest-battle";
ifritSteps[2]!["questBattleId"]=45;
ifritSteps[4]!["type"]="instance-entry";
ifritSteps[4]!["dutyClearCfcId"]=56;
ifritDoc["quests"]!.AsArray().Add(ifritRow.DeepClone());
var ifritPath=Path.Combine(sandbox,"ifrit.json");
File.WriteAllText(ifritPath,ifritDoc.ToJsonString());
var ifritTrial=QuestCatalog.LoadTrial(ifritPath,original);
var ambushBindings=QuestBattleInstanceDef.Load(Path.Combine(root,"work/codex/takeover3/arr-city-rules/qb45-trial.json"));
Need(plain.Find(65879)==null && ambushBindings.Count==1 && dutyData.Duties[56].UnlockQuest==65879,"isolated Ifrit trial");

var speechDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var speechRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-data-4/66047.json")))!;
var speechStep=speechRow["steps"]![2]!;
Need(speechStep["targetEnpc"]!.AsArray().Single()!["levelRow"]!.GetValue<int>()==4054953 &&
    speechStep["targetEobj"]!.AsArray().Select(x=>((int)x!["territoryId"]!,(int)x["levelRow"]!))
        .Order().SequenceEqual([(131,4106943),(133,4106969)]),"speech placements");
speechDoc["quests"]!.AsArray().Add(speechRow.DeepClone());
var speechPath=Path.Combine(sandbox,"speeches.json");
File.WriteAllText(speechPath,speechDoc.ToJsonString());
var speechTrial=QuestCatalog.LoadTrial(speechPath,original);
Need(plain.Find(66047)==null && speechTrial.Find(66047)?.Vars!=null,"isolated speeches");

var branches=new[]{
    (Id:66216,Battle:46,Issuer:1004884,Officer:1002394,Crew:1004886,Site:4126725,Range:4126642,Zone:152,Territory:277),
    (Id:66217,Battle:48,Issuer:1004885,Officer:1002388,Crew:1004888,Site:4126875,Range:4126868,Zone:135,Territory:279),
    (Id:66218,Battle:47,Issuer:1004883,Officer:1002391,Crew:1004887,Site:4126792,Range:4126799,Zone:140,Territory:278)};
var companyDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var companyDefs=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
    ["quests"]!.AsArray();
var companyRanges=QuestRangeTable.Load(root);
var rideCatalog=TravelCatalog.Load(Path.Combine(root,"data/original-client/travel"));
var companyBindings=QuestBattleInstanceDef.Load(Path.Combine(root,"work/codex/takeover3/arr-city-rules/qb-company-trial.json"));
foreach(var b in branches)
{
    var record=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/story/msq/quests/{b.Id}.json")))!;
    Need(record["requirements"]!["questLock"]!.AsArray().Select(x=>(int)x!).Order()
        .SequenceEqual(branches.Where(x=>x.Id!=b.Id).Select(x=>x.Id)),"company quest locks");
    var row=companyDefs.Single(x=>(int)x!["questId"]! == b.Id)!.DeepClone();
    var step=row["steps"]![2]!;
    var crew=step["targetEnpc"]!.AsArray().Single()!;
    Need((int)crew["enpcBaseId"]! == b.Crew && (int)crew["levelRow"]! == b.Site &&
        (int)crew["territoryId"]! == b.Zone && (string)step["type"]! == "talk" &&
        companyRanges.Find(b.Id,b.Range).Single() is { Seq:2, Counter:"UI8BH", Threshold:1, ServerEffect:"set-counter" },
        "crew and rescue area");
    step["type"]="quest-battle";
    step["questBattleId"]=b.Battle;
    companyDoc["quests"]!.AsArray().Add(row);
    Need(plain.Find(b.Id)==null && plain.Find(b.Id+3)!.Previous.SequenceEqual([b.Id]),"company follow-up");
}
var companyPath=Path.Combine(sandbox,"companies.json");
File.WriteAllText(companyPath,companyDoc.ToJsonString());
var companyTrial=QuestCatalog.LoadTrial(companyPath,original);

void CheckCompanies(string job,string order)
{
    var b=branches["agm".IndexOf(order[0])];
    int id=b.Id, qb=b.Battle;
    var s=Fresh(job,companyTrial,oldTable,true);
    s.AttachQuestRange(companyRanges);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
    void OtherBranches()
    {
        foreach(var other in branches.Where(o=>o.Id!=id))
        {
            Need(s.QuestAccept(Op(),other.Id,other.Issuer).Reason=="company-quest-locked","exclusive company");
            No(s.QuestAccept(Op(),other.Id+3,other.Officer),"no cross-company prerequisite credit");
        }
    }
    Yes(s.QuestAccept(Op(),id,b.Issuer),"rescue offer");
    OtherBranches();
    No(s.QuestRange(Op(),id,b.Range),"briefing first");
    Yes(s.QuestTalk(Op(),id,b.Officer),"airship briefing");
    No(s.QuestBattleResult(Op(),id,qb,true),"no win without range");
    No(s.QuestRange(Op(),id,branches.First(o=>o.Id!=id).Range),"wrong crash site");
    foreach(string outcome in new[]{"lost","won"})
    {
        var battle=new QuestBattleInstanceHost(companyBindings,companyTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==b.Territory && def.HostTerritoryId==b.Zone &&
                    def.QuestBattleId==qb && story.Enemies.Count()==9,"nine rescue enemies");
                return (null,new QuestBattleSpot(b.Zone,1,2,3,0));
            }
        };
        var st=new StationTrial(StationTrial.Parse(null,"instance",""),companyTrial,s,_=>Op(),_=>{}) {Instance=battle};
        if(outcome=="lost")
        {
            No(st.BattleCheck(id,qb,b.Crew,0,b.Site),"not at crash site");
            var range=s.QuestRange(Op(),id,b.Range);
            Yes(range,"crash site");
            Need(range.Entry!.Counters["UI8BH"]==1 && Seq()==2,"range does not finish rescue");
        }
        No(s.QuestRange(Op(),id,b.Range),"repeat crash site");
        No(s.QuestTalk(Op(),id,b.Crew),"talk alone does not win");
        No(st.BattleEnter(id,qb,b.Issuer,0,b.Site),"issuer is not crew");
        No(st.BattleEnter(id,qb,b.Crew,0,b.Range),"range is not NPC placement");
        Yes(st.BattleCheck(id,qb,b.Crew,0,b.Site),"rescue prompt");
        Yes(st.BattleEnter(id,qb,b.Crew,0,b.Site),"rescue entry");
        Need(battle.TakePendingEnter()!=null && Seq()==2,"rescue pending");
        var result=battle.Result(outcome)!.Value;
        Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted),"rescue result");
        Need(battle.Return()!=null,"return from rescue");
        s=Fresh(job,companyTrial,oldTable,true);
        s.AttachQuestRange(companyRanges);
        Need(Seq()==(outcome=="won"?255:2),"rescue persistence");
    }
    Yes(s.QuestComplete(Op(),id,b.Officer,-1),"report rescue");
    s=Fresh(job,companyTrial,oldTable,true);
    OtherBranches();
    Yes(s.QuestAccept(Op(),id+3,b.Officer),"matching follow-up");
    Yes(s.QuestComplete(Op(),id+3,1005012,-1),"company follow-up report");
    var snap=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(snap.Completed.Contains(id) && snap.Completed.Contains(id+3) && snap.Active.Count==0,"company persisted");
    var prev=Environment.GetEnvironmentVariable("OF_E27_GC");
    try
    {
        Environment.SetEnvironmentVariable("OF_E27_GC",null);
        Need(QuestRules.InitialCompany(snap.Completed)==0,"company switch off");
        Environment.SetEnvironmentVariable("OF_E27_GC","1");
        int membership=QuestRules.InitialCompany(snap.Completed);
        Need(membership==(id==66216?2:id==66217?1:3),"company after reload");
        var inventory=new InventoryRules(items);
        foreach(var (cap,company) in new[]{(2715,2),(2716,1),(2717,3)})
        {
            var bag=new ClientInventory();
            Need(inventory.Add(bag,cap,1).Accepted,"sample company cap");
            var src=bag.All().Single();
            var move=new InventoryRequest("move",src.Container,src.Slot,SrcItem:cap,DstContainer:1000,DstSlot:2);
            var worn=inventory.Apply(bag,move,new EquipContext(job,20,GrandCompany:membership));
            Need(company==membership ? worn.Accepted && bag.Get(1000,2)?.ItemId==cap :
                !worn.Accepted && worn.Reason=="grand-company-restricted" && bag.Get(1000,2)==null,"company gear restriction");
        }
        Need(QuestRules.InitialCompany([id])==0 && QuestRules.InitialCompany([id+3])==0 &&
            QuestRules.InitialCompany([66216,66219,66217,66220])==0,"no partial or ambiguous company");
    }
    finally { Environment.SetEnvironmentVariable("OF_E27_GC",prev); }
}

var sylphDoc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
var supplyRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-cap-1/66255.json")))!;
var supplyStep=supplyRow["steps"]![3]!;
Need((string)supplyStep["type"]! == "kill" && supplyStep["kills"]!.AsArray().Select(x=>
    ((int)x!["eventEnemy"]!["levelRow"]!,(int)x["bnpcBaseId"]!,(int)x["bnpcNameId"]!))
    .Order().SequenceEqual([(4278151,1895,58),(4278153,1896,59),(4278162,1897,60),(4278167,1898,61)]),"supply enemies");
Need(companyRanges.Find(66255,4289786).Single() is {Seq:3,Territory:152,ServerEffect:"none"},"supply range");
supplyStep["type"]="station-proof";
supplyStep["kills"]=new JsonArray();
sylphDoc["quests"]!.AsArray().Add(supplyRow);
var mushroomRow=companyDefs.Single(x=>(int)x!["questId"]! ==69394)!;
sylphDoc["quests"]!.AsArray().Add(mushroomRow.DeepClone());
var mushroomSites=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/npcs/152.json")))!
    ["eobjs"]!.AsArray();
for(int i=0;i<3;i++)
{
    var point=mushroomSites.Single(x=>(int)x!["eobjBaseId"]! ==2001913+i)!;
    Need((int)point["instanceId"]! ==4268626+i && (string)point["layer"]! == "QST_GaiUsa104","mushroom layout");
}
Need(mushroomSites.Single(x=>(int)x!["instanceId"]! ==4268643)!["eobjBaseId"]!.GetValue<int>()==2001918 &&
    mushroomSites.Single(x=>(int)x!["instanceId"]! ==4289810)!["eobjBaseId"]!.GetValue<int>()==2002280,"supply layout");
var rootRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-order-4/66246.json")))!;
var liquid=rootRow["steps"]![2]!;
Need((string)liquid["type"]! == "kill" && liquid["kills"]!.AsArray().Single() is { } beast &&
    (int)beast["bnpcNameId"]! ==33 && (int)beast["bnpcBaseId"]! ==33 &&
    (int)beast["eventEnemy"]!["levelRow"]! ==4277224,"milkroot enemy");
liquid["type"]="station-proof";
liquid["kills"]=new JsonArray();
sylphDoc["quests"]!.AsArray().Add(rootRow);
sylphDoc["quests"]!.AsArray().Add(companyDefs.Single(x=>(int)x!["questId"]! ==66251)!.DeepClone());
var claxio=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-data-2/66260.json")))!["definition"]!.DeepClone();
var rescue=claxio["steps"]![3]!;
Need((int)rescue["interactions"]![0]!["startsQuestBattle"]!["questBattleId"]! ==57,"Claxio scene");
rescue["type"]="quest-battle";
rescue["questBattleId"]=57;
sylphDoc["quests"]!.AsArray().Add(claxio);
var claxioDef=QuestBattleInstanceDef.Load(Path.Combine(root,"work/codex/takeover3/arr-city-rules/qb57-trial.json"))[66260];
var tavern=sylphDoc["quests"]!.AsArray().Single(x=>(int)x!["questId"]! ==69395)!["steps"]![1]!;
var drunk=tavern["targetEnpc"]!.AsArray().Single()!;
var tavernLua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/scenes/69395.json")))!;
Need((int)drunk["territoryId"]! ==153 && (int)drunk["levelRow"]! ==3767183 &&
    (int)tavernLua["defines"]!["ITEM0"]!["value"]! ==2003006 &&
    tavernLua["scenes"]!.AsArray().Single(x=>(int)x!["scene"]! ==2)!["steps"]!.AsArray()
        .Any(x=>(string?)x!["method"]=="Inventory"),"tavern item and placement");
tavern["type"]="station-proof";
var surveyRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-cap-2/66274.json")))!;
var surveyLua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/scenes/66274.json")))!;
var surveyStep=surveyRow["steps"]![1]!;
var surveyTodo=surveyStep["todos"]![0]!;
var total=surveyLua["hooks"]!["GetTodoArgs"]!["steps"]![1]!["args"]!;
Need((int)total[1]! ==5 && ((string)total[0]!["expr"]!).Contains("GetQuestUI8AH") &&
    (int)surveyTodo["counterMax"]! ==5 && (int)surveyTodo["qty"]! ==0,"survey threshold");
for(int i=0;i<5;i++)
{
    var site=surveyStep["targetEobj"]![i]!;
    Need((int)site["levelRow"]! ==4268899+i && (int)site["territoryId"]! ==153 &&
        (int)site["eobjId"]! ==2001949+i && (int)surveyLua["defines"]!["EOBJECT"+i]!["value"]! ==2001949+i,"survey site");
    if(i>=2)
    {
        string flag=new[]{"UI8AL","UI8BH","UI8BL"}[i-2];
        Need(surveyLua["hooks"]!["IsAcceptEvent"]!["steps"]!.AsArray().Any(x=>
            (string?)x!["condition"] is string c && c.Contains("and p3 == EOBJECT"+i+" and 1 <= p1:GetQuest"+flag)
            && (bool)x["args"]![0]! ==false),"survey flags");
    }
}

for(int i=0;i<3;i++)
{
    var enemy=surveyStep["kills"]![i]!;
    var place=enemy["eventEnemy"]!["placement"]!;
    Need((int)place["levelId"]! ==forestIds[i] && (int)place["territoryId"]! ==153 &&
        (int)place["object"]! ==forestBases[i] && (int)enemy["bnpcNameId"]! ==forestNames[i] &&
        (int)surveyLua["defines"]!["ENEMY"+i]!["value"]! ==forestIds[i],"survey enemy");
    double Distance(JsonNode? site)=>Enumerable.Range(0,3).Sum(k=>Math.Pow((double)site!["position"]![k]!-(double)place["position"]![k]!,2));
    var nearest=surveyStep["targetEobj"]!.AsArray().OrderBy(Distance).First();
    Need((int)nearest!["eobjId"]! ==(i==0?2001949:2001950) && Distance(nearest)<64,"survey proximity");
}
surveyTodo["qty"]=5;
surveyStep["type"]="station-proof";
surveyStep["kills"]=new JsonArray();
sylphDoc["quests"]!.AsArray().Add(surveyRow);
var chaseRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-data-6/69398.json")))!["definition"]!.DeepClone();
var pursuit=chaseRow["steps"]![2]!;
var pursuitGuard=pursuit["kills"]!.AsArray().Single()!;
Need((int)pursuitGuard["eventEnemy"]!["levelRow"]! ==4293402 && (int)pursuitGuard["bnpcBaseId"]! ==62 &&
    (int)pursuitGuard["bnpcNameId"]! ==59 && (string)pursuit["type"]! =="kill","first pursuit enemy");
pursuit["type"]="station-proof";
pursuit["kills"]=new JsonArray();
chaseRow["steps"]![4]!["type"]="quest-battle";
chaseRow["steps"]![4]!["questBattleId"]=13;
sylphDoc["quests"]!.AsArray().Add(chaseRow);
var chaseDef=QuestBattleInstanceDef.Load(Path.Combine(root,"work/codex/takeover3/arr-city-rules/qb13-trial.json"))[69398];
// Use the trial catalogue and the original front's actual encounter loader without changing any spawns.
var dutyRoot=Path.Combine(root,"data/original-client/duties");
var manorContract=JsonNode.Parse(File.ReadAllBytes(Path.Combine(dutyRoot,"result-contracts/6.json")))!;
Need(!dutyData.Duties.ContainsKey(6) && manorContract["finalDeathBinding"]==null &&
    (int)manorContract["clearSequence"]!.AsArray().Single()! ==2 &&
    (int)manorContract["objectives"]![1]!["territories"]![0]! ==148,"unregistered manor, return listener");
var praetorium=DutyCatalog.Load(dutyRoot,false,praetoriumTrial:true,ultimaTrial:true);
Need(!dutyData.Duties.ContainsKey(830),"Ultima opt-in only");
Need(!dutyData.Duties.ContainsKey(16) && !praetorium.Duties.ContainsKey(15),"Praetorium opt-in only");
var castrumCatalog=DutyCatalog.Load(dutyRoot,false,castrumTrial:true);
var manorCatalog=DutyCatalog.Load(dutyRoot,true);
manorMaps=Reimagined.Server.TerritoryCatalog.Load(root,false);
if (args.Length==3 && args[2]=="--qb37-hold")
{
    var dir37=Path.Combine(root,"data/original-client/quest-battles");
    var def37=QuestBattleInstanceDef.Load(Path.Combine(dir37,"instance-bindings.json"))[66086];
    var story37=QuestBattleInstanceHost.Story(def37,"bound",QuestBattleInstanceHost.FileWaves(dir37,37));
    var run37=Fresh("PGL",plain,oldTable);
    var field37=new Reimagined.Server.FieldWorlds(manorMaps,run37,skills,
        new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
            Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json"))),
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[])
        {ClientLoadingHold=false,AutoAttacks=false};
    var actor37=run37.GetCharacter("test-owner","test-character").Career;
    field37.LevelSync[270]=8;
    field37.StartQuestBattleInstance(actor37,story37,manorMaps.FieldMaps[141],new TownLocation(141,201.10,14.21,536.91,0),22889,false);
    // Live scene hold 22931..30878. Neither loading nor the intro advances combat.
    field37.Tick(22931); // FinishZoning before the director starts the intro
    foreach(long t in new long[]{30879,30880,39900})
    {
        // The live host polls View during the hold, keeping the session active without advancing combat.
        Need(field37.View(actor37,t-1)?.QuestBattle?.SecondsSinceDamage is >=0 and <=0.1,"held clock");
        field37.Tick(t);
        var battle=field37.View(actor37,t)!.QuestBattle!;
        Need(battle.Outcome==null && battle.SecondsSinceDamage is >=0 and <=0.1 && battle.Wave==1,"QB37 hold "+t);
    }
    Console.WriteLine("PASS QB37 after 132s intro and second hold, still on wave 1");
    return;
}

Need(manorMaps.RegisterInstance(1043,"w1d4","Castrum"),"Castrum terrain");
var fortEntrance=castrumCatalog.Duties[15].Entrance!;
Need(Reimagined.Server.FieldTerritory.Stand(manorMaps.FieldMaps[1043].Collision,
    new((float)fortEntrance[0],(float)fortEntrance[1],(float)fortEntrance[2]))!=null,"Castrum arrival floor");
Need(manorMaps.RegisterInstance(1040,"f1d2","Haukke Manor"),"manor collision");
Need(manorMaps.RegisterInstance(1041,"s1d2","Brayflox"),"Bray collision");
var titanProbe=LoadTitanProbe();
(DutyCatalog Catalog,Reimagined.Server.FieldTerritory Field,DutyBoss CandidateBoss) LoadTitanProbe()
{
    var folder=Path.Combine(root,"data/original-client/duties");
    Need(File.Exists(Path.Combine(folder,"cfc-57.json")) &&
        !File.Exists(Path.Combine(root,"data/original-client/spawns/1046.json")),"Titan trial data");
    Need(manorMaps.RegisterInstance(1046,"s1fa","Titan") && manorMaps.FieldMaps[1046].Pops.Count==0,"Titan arena with no pop ranges");
    var titanPath=Path.Combine(root,"data/original-client/spawns/encounters/1046.json");
    var titanRows=JsonNode.Parse(File.ReadAllBytes(titanPath))!;
    DutyBoss Candidate()=>DutyCatalog.TitanCandidate(JsonSerializer.SerializeToElement(titanRows));
    var titanBoss=Candidate();
    var titanCatalog=DutyCatalog.Load(folder,false,false,titanBoss);
    var titanField=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1046],root,[],datasetPath:titanPath);
    var titanTargets=titanField.Spawns.Where(x=>x.BNpcNameId==1801).OrderBy(x=>x.InstanceId).ToArray();
    Need(!DutyCatalog.Load(folder).Duties.ContainsKey(57) && titanBoss.RequiredSpawn==(4039257L,246) &&
        titanTargets.Select(t=>(t.InstanceId,t.BNpcBaseId)).SequenceEqual([(4039257L,246),(4145900L,434)]),"Titan candidates");
    var titanSession=new DutySession(titanCatalog.Duties[57],1,DutyParty.Plan(4,"tank")!,(139,0,0,0,0));
    Need(titanSession.Enter(1)==null && titanSession.BossDown(1801)!=null && titanSession.BossDown(1801,4145900,434)!=null &&
        titanSession.BossDown(1801,4039257,434)!=null && titanSession.BossDown(1804,4249552,1444)!=null &&
        titanSession.Phase==DutyPhase.Entered && titanSession.BossesDown.Count==0 &&
        titanSession.BossDown(1801,4039257,246)==null && titanSession.Phase==DutyPhase.Cleared,"Titan identity gates");
    void RejectTitan(JsonNode row,string key,int replacement)
    {
        var old=row[key]!.DeepClone();
        row[key]=replacement;
        try { Candidate(); throw new Exception("accepted uncertain Titan "+key); }
        catch(InvalidDataException) { }
        finally { row[key]=old; }
    }
    var titanGroups=titanRows["ambient"]!.AsArray().Where(x=>x!["bnpcName"]!["id"]!["value"]!.GetValue<int>()==1801)
        .OrderBy(x=>x!["bnpcBase"]!["value"]!.GetValue<int>()).ToArray();
    RejectTitan(titanGroups[1]!["x_arr"]!["bnpcBaseSheet"]!["value"]!,"rank",2);
    RejectTitan(titanGroups[0]!["x_arr"]!["bnpcBaseSheet"]!["value"]!,"modelChara",480);
    RejectTitan(titanGroups[1]!["points"]![0]!,"instanceId",4039257);
    Console.WriteLine($"Titan arena spawns={titanField.Spawns.Count} candidate={titanBoss.RequiredSpawn}");
    var ground57=Reimagined.Server.FieldTerritory.Stand(titanField.Map.Collision,new System.Numerics.Vector3(0,0,24));
    Need(ground57 is {} floor57 && Math.Abs(floor57.Y)<1,"Titan entry ground "+ground57);
    Need(DutyCatalog.TitanHeld().SetEquals(titanTargets.Where(t=>titanBoss.RequiredSpawn!=(t.InstanceId,t.BNpcBaseId))
        .Select(t=>t.InstanceId)),"Titan held placements");
    return (titanCatalog,titanField,titanBoss);
}
Need(manorMaps.RegisterInstance(1047,"r1fa","Garuda"),"Garuda arena collision");
var garudaPath=Path.Combine(root,"data/original-client/spawns/encounters/1047.json");
var garudaRows=JsonNode.Parse(File.ReadAllBytes(garudaPath))!;
DutyBoss WindCandidate()=>DutyCatalog.GarudaCandidate(JsonSerializer.SerializeToElement(garudaRows));
var windBoss=WindCandidate();
var windCatalog=DutyCatalog.Load(dutyRoot,false,garudaTrial:windBoss);
var windArena=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1047],root,[],datasetPath:garudaPath);
var windTargets=windArena.Spawns.Where(x=>x.BNpcNameId==1644).OrderBy(x=>x.InstanceId).ToArray();
Need(!dutyData.Duties.ContainsKey(58) && !windCatalog.Duties.ContainsKey(57) &&
    windTargets.Select(x=>(x.InstanceId,x.BNpcBaseId)).SequenceEqual([(4246177L,239),(4246419L,1570)]),"Garuda same-name placements");
Need(manorMaps.RegisterGarudaStaging() && manorMaps.Maps.ContainsKey(331) && !manorMaps.FieldMaps.ContainsKey(331) &&
    QuestTrial.AfterStepMove(root,66055,1) is { Territory:331,PopRange:4313619 } && QuestTrial.AfterStepMove(root,66055,2)==null,"Garuda staging");
var windDuty=windCatalog.Duties[58];
var windEntry=windDuty.Entrance!;
using(var markers58=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"state/conversion-cache/territories/r1fa/scene/markers.json"))))
{
    var marker=markers58.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray()
        .Single(x=>x.GetProperty("InstanceId").GetInt32()==4247837);
    Need(marker.GetProperty("nativeData").GetProperty("BoundInstanceId").GetInt32()==4246117 &&
        marker.GetProperty("position").EnumerateArray().Select(x=>x.GetDouble()).SequenceEqual(windEntry),"Garuda adapted entry source");
}
var windFloor=Reimagined.Server.FieldTerritory.Stand(windArena.Map.Collision,new((float)windEntry[0],(float)windEntry[1],(float)windEntry[2]));
Need(windFloor is {} ground58 && Math.Abs(ground58.Y-windEntry[1])<1,"Garuda adapted entry ground");
var windRun=new DutySession(windDuty,1,DutyParty.Plan(4,"tank")!,(331,0,0,0,0));
Need(windRun.Enter(1)==null && windRun.BossDown(1644)!=null && windRun.BossDown(1644,4246419,1570)!=null &&
    windRun.BossDown(1644,4246177,1570)!=null && windRun.BossDown(1644,4246419,239)!=null &&
    windRun.Phase==DutyPhase.Entered && windRun.BossesDown.Count==0 &&
    windRun.BossDown(1644,4246177,239)==null && windRun.Phase==DutyPhase.Cleared &&
    windRun.BossDown(1644,4246177,239)!=null,"Garuda exact placement and single clear");
var windGroups=garudaRows["ambient"]!.AsArray().Where(x=>x!["bnpcName"]!["id"]!["value"]!.GetValue<int>()==1644)
    .OrderBy(x=>x!["bnpcBase"]!["value"]!.GetValue<int>()).ToArray();
void RejectWind(JsonNode row,string key,int replacement)
{
    var old=row[key];
    row[key]=replacement;
    try { WindCandidate(); throw new Exception("accepted uncertain Garuda "+key); }
    catch(InvalidDataException) { }
    finally { row[key]=old; }
}
RejectWind(garudaRows["territory"]!,"territoryType",331);
RejectWind(windGroups[1]!["x_arr"]!["bnpcBaseSheet"]!["value"]!,"rank",2);
RejectWind(windGroups[0]!["x_arr"]!["bnpcBaseSheet"]!["value"]!,"modelChara",480);
RejectWind(windGroups[0]!["points"]![0]!,"instanceId",4246178);
Console.WriteLine($"Garuda arena spawns={windArena.Spawns.Count} candidate={windBoss.RequiredSpawn} floor={windFloor}");
var stone11Probe=LoadStone11Probe();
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
var brayProbe=LoadBrayProbe();
(DutyCatalog Catalog,Reimagined.Server.FieldSpawn[] Bosses) LoadBrayProbe()
{
    var folder=Path.Combine(root,"data/original-client/duties");
    var brayCatalog=DutyCatalog.Load(folder,false,true);
    var brayField=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1041],root,[],
        datasetPath:Path.Combine(root,"data/original-client/spawns/encounters/1041.json"));
    var brayBosses=brayField.Spawns.Where(x=>x.BNpcNameId==1279).OrderBy(x=>x.InstanceId).ToArray();
    Need(!DutyCatalog.Load(folder).Duties.ContainsKey(8) && !brayCatalog.Duties.ContainsKey(6) &&
        brayBosses.Select(x=>(x.InstanceId,x.BNpcBaseId)).SequenceEqual([(3977791L,428),(3977798L,429),(3992822L,989)]),
        "three Bray placements");
    var brayExit=brayCatalog.Duties[8].Exit!;
    double ExitDistance(Reimagined.Server.FieldSpawn x)=>System.Numerics.Vector3.Distance(x.Home,
        new((float)brayExit[0],(float)brayExit[1],(float)brayExit[2]));
    Need(ExitDistance(brayBosses[0])<20 && brayBosses.Skip(1).All(x=>ExitDistance(x)>200),"upper chamber");
    Console.WriteLine($"Bray field {brayField.Spawns.Count} exit distances {string.Join(",",brayBosses.Select(ExitDistance))}");
    return (brayCatalog,brayBosses);
}
var manorField=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1040],root,[],
    datasetPath:Path.Combine(root,"data/original-client/spawns/encounters/1040.json"));
var manorBoss=manorField.Spawns.Single(x=>x.BNpcNameId==422);
Need(manorBoss.InstanceId==3632938 && manorBoss.BNpcBaseId==255 &&
    manorField.Spawns.Count(x=>x.InstanceId==manorBoss.InstanceId)==1,"unique manor boss placement");
Console.WriteLine($"manor field spawns={manorField.Spawns.Count} final={manorBoss.BNpcNameId}/{manorBoss.BNpcBaseId}/{manorBoss.InstanceId}");
Need(manorCatalog.Duties[6].UnlockQuest==66337 && manorCatalog.Duties[6].Bosses.Single() is {Role:"final",BNpcNameId:422},"candidate manor name");
var manorRow=companyDefs.Single(x=>(int)x!["questId"]! ==66337)!.DeepClone();
var manorSteps=manorRow["steps"]!;
var manorListener=manorSteps[3]!["interactions"]!.AsArray().Single()!;
Need((int)manorListener["actorId"]! ==5020000 && (int)manorListener["headScene"]! ==4 &&
    (bool)manorListener["hasCutscene"]!,"manor listener");
manorSteps[2]!["dutyClearCfcId"]=6;
manorSteps[3]!["type"]="station-proof";
manorSteps[3]!["dutyClearCfcId"]=0;
sylphDoc["quests"]!.AsArray().Add(manorRow);
var totoRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/e27-gap-order-3/66050.json")))!["definition"]!.DeepClone();
foreach(var (quest,seq,npc,scene) in new[]{(65781,3,1004472,5),(66213,1,1004612,2),(66196,2,1002285,3),(66050,1,1000393,2),(66337,1,2001999,3)})
{
    var row=quest==66050?totoRow:quest==66337?manorRow:dutyRows.Single(x=>(int)x!["questId"]! ==quest)!;
    var lua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/story/scenes/{quest}.json")))!;
    Need(row["steps"]![seq]!["interactions"]!.AsArray().Any(x=>(int)x!["actorId"]! ==npc && (int)x["headScene"]! ==scene) &&
        lua["scenes"]!.AsArray().Single(x=>(int)x!["scene"]! ==scene)!["steps"]!.AsArray()
            .Any(x=>(string?)x!["method"]=="LogMessageContentOpen"),"dungeon unlock evidence "+quest);
    if(quest==66337)
        Need(lua["scenes"]!.AsArray().Single(x=>(int)x!["scene"]! ==4)!["steps"]!.AsArray()
            .Where(x=>(string?)x!["method"]=="PlayCutScene").Select(x=>(int)x!["cutsceneIds"]![0]!).SequenceEqual([370]),
            "manor post-duty cutscene");
    if(quest==66050)
        Need(lua["scenes"]!.AsArray().Single(x=>(int)x!["scene"]! ==4)!["steps"]!.AsArray()
            .Where(x=>(string?)x!["method"]=="PlayCutScene").Select(x=>(int)x!["cutsceneIds"]![0]!).SequenceEqual([240,241,373]),
            "Toto-Rak post-duty cutscenes");
}
var afterToto=totoRow["steps"]![3]!;
var listener=afterToto["interactions"]!.AsArray().Single()!;
Need((string)afterToto["type"]! =="instance-entry" && (int)listener["actorId"]! ==5020000 &&
    (int)listener["headScene"]! ==4 && (bool)listener["hasCutscene"]!,"Toto-Rak listener");
afterToto["type"]="station-proof";
sylphDoc["quests"]!.AsArray().Add(totoRow);
foreach(int quest in new[]{66280,66282})
{
    var row=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/original-client/quests/e27-blk-msq-missing/{quest}.json")))!;
    var evidence=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/story/msq/quests/{quest}.json")))!;
    var lua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/story/scenes/{quest}.json")))!;
    Need((int)evidence["requirements"]!["previousQuests"]![0]!["id"]! ==(quest==66280?66279:66280),"forest prerequisite");
    var step=row["steps"]![quest==66280?1:2]!;
    if(quest==66280)
    {
        var range=step["eventRange"]!;
        Need((string)step["type"]! =="use-emote" && (int)range["territoryId"]! ==152 &&
            (int)range["levelRow"]! ==4323294 && (int)lua["defines"]!["EVENTRANGE0"]!["value"]! ==4323294 &&
            (int)lua["defines"]!["ITEM0"]!["value"]! ==2000596,"lookout range and letter");
    }
    else
    {
        var arrival=step["interactions"]!.AsArray().Single()!;
        Need((string)step["type"]! =="enter-area" && (int)arrival["territoryTypeId"]! ==212 &&
            (int)arrival["headScene"]! ==3 && (int)lua["scenes"]!.AsArray().Single(x=>(int)x!["scene"]! ==3)!
                ["steps"]!.AsArray().Single(x=>(string?)x!["method"]=="PlayCutScene")!["cutsceneIds"]![0]! ==96,"Sands scene");
    }
    step["type"]="station-proof";
    sylphDoc["quests"]!.AsArray().Add(row);
}
var beaconRow=companyDefs.Single(x=>(int)x!["questId"]! ==66292)!.DeepClone();
var beaconStep=beaconRow["steps"]![1]!;
var beaconEnemy=beaconStep["kills"]!.AsArray().Single()!;
var beaconLua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/scenes/66292.json")))!;
Need(new[]{"EOBJECT0","ENEMY0","ITEM0","ITEM1"}.Select(k=>(int)beaconLua["defines"]![k]!["value"]!)
    .SequenceEqual([2001965,4279981,2000604,2000935]) &&
    (int)beaconEnemy["eventEnemy"]!["levelRow"]! ==4279981 && (int)beaconEnemy["bnpcBaseId"]! ==363 &&
    (int)beaconEnemy["bnpcNameId"]! ==1997 && (int)beaconEnemy["eventEnemy"]!["placement"]!["territoryId"]! ==145 &&
    (int)beaconRow["steps"]![2]!["interactions"]![0]!["tradeItems"]![0]!["eventItemId"]! ==2000935,"beacon evidence");
Need(beaconStep["targetEobj"]!.AsArray().Select(x=>((int)x!["eobjId"]!,(int)x["levelRow"]!,(int)x["territoryId"]!))
    .Distinct().Single()==(2001965,4269998,145),"one beacon placement");
beaconStep["type"]="station-proof";
beaconStep["kills"]=new JsonArray();
sylphDoc["quests"]!.AsArray().Add(beaconRow);
foreach(var (quest,seq,zone,actor,site,scene) in new[]{(66311,3,153,1006679,4255747,3),(66314,1,146,1006228,4253223,2)})
{
    var row=companyDefs.Single(x=>(int)x!["questId"]! ==quest)!.DeepClone();
    var lua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/story/scenes/{quest}.json")))!;
    var npcs=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,$"data/original-client/npcs/{zone}.json")))!["npcs"]!.AsArray();
    var npc=npcs.Single(x=>(int)x!["enpcBaseId"]! ==actor && (int)x["instanceId"]! ==site)!;
    var step=row["steps"]![seq]!;
    Need((string)step["type"]! =="kill" && (int)step["interactions"]![0]!["headScene"]! ==scene &&
        lua["scenes"]!.AsArray().Single(x=>(int)x!["scene"]! ==scene)!["steps"]!.AsArray()
            .Any(x=>(string?)x!["method"]=="ScenarioMessage"),"ambush cue");
    var expected=quest==66311?new[]{(4278416,1909,2001)}:new[]{(4279871,2257,1984),(4279874,2258,1984)};
    Need(step["kills"]!.AsArray().Count==expected.Length,"ambush size");
    for(int i=0;i<expected.Length;i++)
    {
        var k=step["kills"]![i]!;
        var placement=k["eventEnemy"]!["placement"]!;
        Need(((int)placement["levelId"]!,(int)placement["object"]!,(int)k["bnpcNameId"]!)==expected[i] &&
            (int)placement["territoryId"]! ==zone && (int)lua["defines"]!["ENEMY"+i]!["value"]! ==expected[i].Item1 &&
            Enumerable.Range(0,3).Sum(j=>Math.Pow((double)npc["position"]![j]!-(double)placement["position"]![j]!,2))<100,
            "nearby ambush placement");
    }
    step["type"]="station-proof";
    step["kills"]=new JsonArray();
    sylphDoc["quests"]!.AsArray().Add(row);
}
var wilredRow=companyDefs.Single(x=>(int)x!["questId"]! ==66318)!.DeepClone();
var clues=wilredRow["steps"]![1]!;
var wilredLua=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/story/scenes/66318.json")))!;
string[] clueFlags=["UI8AL","UI8BH","UI8BL","UI8CH","UI8CL"];
int[] clueIds=[1006225,1007616,1007617,2001980,2001981], clueSites=[4253205,4322405,4322409,4272326,4272327];
int[] clueItems=[0,0,0,2000974,2000973];
var clueTotal=wilredLua["hooks"]!["GetTodoArgs"]!["steps"]![1]!["args"]!;
Need((int)clueTotal[1]! ==5 && ((string)clueTotal[0]!["expr"]!).Contains("GetQuestUI8AH") &&
    (int)clues["todos"]![0]!["counterMax"]! ==5,"five clues");
for(int i=0;i<5;i++)
{
    var key=i<3?"ACTOR"+(i+1):"EOBJECT"+(i-3);
    Need((int)wilredLua["defines"]![key]!["value"]! ==clueIds[i] &&
        wilredLua["hooks"]!["IsAcceptEvent"]!["steps"]!.AsArray().Any(x=>
            (string?)x!["condition"] is string c && c.Contains("and p3 == "+key+" and 1 <= p1:GetQuest"+clueFlags[i]) &&
            (bool)x["args"]![0]! ==false),"clue flag "+key);
    if(i<3) continue;
    var obj=clues["targetEobj"]!.AsArray().Single(x=>(int)x!["eobjId"]! ==clueIds[i])!;
    obj["levelRow"]=clueSites[i];
    obj["territoryId"]=146;
}
var evidenceTrade=wilredRow["steps"]![2]!["interactions"]!.AsArray().Single(x=>(int)x!["actorId"]! ==1006215)!;
Need((bool)evidenceTrade["handsOverItems"]! && evidenceTrade["tradeItems"]!.AsArray()
    .Select(x=>(int)x!["eventItemId"]!).Order().SequenceEqual([2000973,2000974]),"both evidence items");
clues["type"]="station-proof";
clues["todos"]![0]!["qty"]=5;
wilredRow["steps"]![3]!["type"]="quest-battle";
wilredRow["steps"]![3]!["questBattleId"]=58;
sylphDoc["quests"]!.AsArray().Add(wilredRow);
var wilredDef=QuestBattleInstanceDef.Load(Path.Combine(root,"work/codex/takeover3/arr-city-rules/qb58-trial.json"))[66318];
foreach(int id in new[]{66322,66323,66335})
{
    Need(plain.Find(id)==null,"floating trial only");
    var row=companyDefs.Single(x=>(int)x!["questId"]! ==id)!.DeepClone();
    var steps=row["steps"]!;
    var first=steps[1]!;
    first["type"]="station-proof";
    first["kills"]=new JsonArray();
    if(id==66323)
    {
        var todo=steps[2]!["todos"]![0]!;
        Need((int)todo["counterMax"]! ==5 && (string?)todo["counter"]=="UI8AH","five crystals");
        todo["qty"]=5;
        var fragments=steps[3]!["interactions"]![0]!["tradeItems"]!.AsArray();
        Need((int)fragments[0]!["eventItemId"]! ==2000616 && (int)fragments[1]!["eventItemId"]! ==2000617,"fragment identities");
        fragments.RemoveAt(0);
        fragments[0]!["count"]=5;
    }
    if(id==66335)
    {
        Need((int)first["targetEnpc"]![0]!["enpcBaseId"]! ==1007541,"body NPC identity");
        first["targetEobj"]=new JsonArray();
    }
    sylphDoc["quests"]!.AsArray().Add(row);
}
var sylphPath=Path.Combine(sandbox,"sylph.json");
File.WriteAllText(sylphPath,sylphDoc.ToJsonString());
var sylphTrial=QuestCatalog.LoadTrial(sylphPath,original);
Need(plain.Find(66246)==null && plain.Find(66251)==null && sylphTrial.Find(66246)?.Vars!=null,"isolated sylph trial");

void CheckMushroomOrders()
{
    var rules=new QuestRules(sylphTrial);
    var q=sylphTrial.Find(69394)!;
    Need(plain.Find(69394)==null && q.Vars?.At(2)?.Status=="sheet-counted","mixed objective trial");
    IEnumerable<string> Orders(string rest)
    {
        if(rest.Length==0) yield return "";
        for(int i=0;i<rest.Length;i++)
            foreach(string suffix in Orders(rest.Remove(i,1))) yield return rest[i]+suffix;
    }
    var tested=new HashSet<string>();
    foreach(var permutation in Orders("012AB"))
    {
        var log=new ClientQuestLog();
        var p=rules.Accept(log,q,1).Progress;
        Need(rules.Talk(log,q,1000584).Ok && p.Seq==2,"mushroom briefing");
        int count=0;
        foreach(char action in permutation)
        {
            if(action=='A' || action=='B')
            {
                int enemy=action=='A'?223:2157;
                Need(rules.Kill(log,enemy).Count==1 && rules.Kill(log,enemy).Count==0,"one kill per species");
            }
            else
            {
                int i=action-'0';
                Need(rules.Interact(log,q,2001913+i,4268626+i).Ok &&
                    !rules.Interact(log,q,2001913+i,4268626+i).Ok,"one credit per mushroom site");
            }
            Need(p.Seq==(++count==5?255:2),"mixed credit order "+permutation);
        }
        Need(p.Counters["UI8BH"]==3 && p.Credited==null,"report inventory after mixed objectives");
        tested.Add(permutation);
    }
    Need(tested.Count==120,"all mixed objective orders");
    Console.WriteLine("PASS 120 mushroom action orders");
}

Proof SurveyAction(int action,int ordinal)
{
    var context=new Stage(1,8,66274,1,153);
    int i=action-5;
    return action<5 ? new(context,ordinal,true,ActionKind.Search,action,2001949+action,4268899+action) :
        new(context,ordinal,true,ActionKind.Defeat,i,forestBases[i],forestIds[i],forestNames[i],Life:80+i);
}

void SurveyOrders()
{
    var history=new List<Proof>();
    int complete=0;
    void Visit(int mask)
    {
        if(mask==255) {complete++;return;}
        for(int i=0;i<8;i++)
        {
            if((mask & (1<<i))!=0) continue;
            var p=SurveyAction(i,history.Count+1);
            history.Add(p);
            var view=Project(p.Context,history,true);
            bool allowed=i<5 || (mask & (i==5?1:2))!=0;
            Need(view.Supported==allowed,"survey ordering");
            if(allowed)
            {
                int next=mask|(1<<i);
                int seen=(next&28) | ((next&32)!=0?1:0) | ((next&192)==192?2:0);
                Need(view.Seen==seen && view.ThresholdReached==(next==255) &&
                    view.AL+2*view.BH+4*view.BL==(seen>>2),"survey counters");
                Visit(next);
            }
            history.RemoveAt(history.Count-1);
        }
    }
    Visit(0);
    Need(complete==6720,"survey permutations");
}

void CheckSurvey(string job,string order)
{
    const int id=66274,npc=1000590;
    var s=Fresh(job,sylphTrial,oldTable,true);
    var accept=Op();
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    QuestOutcome Send(Proof proof)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,proof);
        return s.QuestStationReceipt(Op(),id);
    }
    Yes(s.QuestAccept(accept,id,npc),"forest survey");
    No(Send(SurveyAction(5,1)),"before investigation");
    No(Send(SurveyAction(0,1) with {Instance=4268900}),"wrong survey placement");
    No(Send(SurveyAction(0,1) with {Confirmed=false}),"cancel investigation");
    int[] sequence=order.Select(x=>"agm".IndexOf(x)+2).ToArray();
    int[] route=job switch {
        "GLA"=>[0,1,..sequence,5,6,7],
        "PGL"=>[1,7,0,6,5,..sequence],
        _=>[..sequence,0,5,1,7,6]};
    int n=0, count=0, pair=0;
    long used=0;
    foreach(int a in route)
    {
        var p=SurveyAction(a,++n);
        if(a>=5)
        {
            No(s.QuestEventEnemyKill(Op(),id,p.Instance,p.Name),"no direct enemy bypass");
            No(Send(p with {Name=999}),"wrong enemy");
            if(used!=0) No(Send(p with {Life=used}),"duplicate life");
            used=p.Life;
        }
        if(a is 2 or 3 or 4 or 5 || (a>=6 && ++pair==2)) count++;
        var r=Send(p);
        Yes(r,"survey action");
        Need(r.Entry!.Seq==(n==8?255:1),"five sites");
        if(n<8)
        {
            Need(r.Entry.Counters["UI8AH"]==count,"survey total");
            No(Send(p with {Ordinal=n+1}),"duplicate survey");
            No(s.QuestComplete(Op(),id,npc,0),"unfinished survey");
        }
        if(n==4) {s=Fresh(job,sylphTrial,oldTable,true);Attach();}
    }
    Yes(s.QuestComplete(Op(),id,npc,0),"survey report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"survey reload");
}

Proof Clue(int i,int ordinal)=>new(new Stage(1,15,66318,1,146),ordinal,true,
    i<3?ActionKind.Talk:ActionKind.Recover,i,clueIds[i],clueSites[i],Item:clueItems[i]);

void CheckClueOrders()
{
    int tested=0;
    var log=new List<Proof>();
    void Visit(int mask)
    {
        if(mask==31){tested++;return;}
        for(int i=0;i<5;i++)
        {
            var proof=Clue(i,log.Count+1);
            log.Add(proof);
            var v=Project(proof.Context,log,true);
            int next=mask|(1<<i);
            if(next==mask) Need(!v.Supported,"duplicate clue");
            else
            {
                Need(v.Supported && v.Seen==next && v.ThresholdReached==(next==31) &&
                    v.AL+2*v.BH+4*v.BL==(next&7),"clue projection");
                Visit(next);
            }
            log.RemoveAt(log.Count-1);
        }
    }
    Visit(0);
    Need(tested==120,"clue orders");
}

RunService CheckedReport(RunService service,QuestCatalog catalog,int id,int npc,int choice,string label,Func<RunService>? resume)
{
    var before=resume==null?null:service.GetInventorySnapshot(Op());
    Yes(service.QuestComplete(Op(),id,npc,choice),label);
    if(resume==null) return service;
    var saved=resume();
    CheckSavedReward(saved,catalog,id,before!,choice);
    No(saved.QuestComplete(Op(),id,npc,choice),"duplicate report "+id);
    Console.WriteLine($"PASS saved report {id} choice={choice}");
    return saved;
}

void CheckCoastFeast(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    var s=Reopen();
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    Yes(s.QuestAccept(Op(),66391,1006676),"coastFeast");
    No(s.QuestInteract(Op(),66391,2002598,4331560),"meal too early");
    Yes(s.QuestTalk(Op(),66391,1006314),"dancer");
    No(s.QuestInteract(Op(),66391,2002078,4331560),"incidental object");
    No(s.QuestInteract(Op(),66391,2002598,4331561),"wrong table");
    Yes(s.QuestInteract(Op(),66391,2002598,4331560),"meal");
    No(s.QuestTalk(Op(),66391,1006313),"incidental guest");
    int[] guests=[1006266,1006317,1006316,1006318,1006319];
    var sequence=order.Select(x=>"agm".IndexOf(x)).ToArray();
    var route=sequence.Select(i=>guests[i]).Concat(guests.Skip(3)).ToArray();
    if(job=="THM" || (resume!=null && job=="ACN")) Array.Reverse(route);
    for(int i=0;i<5;i++)
    {
        No(s.QuestComplete(Op(),66391,1006676,-1),"too soon");
        Yes(s.QuestTalk(Op(),66391,route[i]),"guest "+route[i]);
        s=Reopen();
        if(i<4)
        {
            No(s.QuestTalk(Op(),66391,route[i]),"duplicate guest");
            Need(Active(66391).Seq==3 && Active(66391).Counters["UI8AH"]==i+1,"guest count");
        }
    }
    s=CheckedReport(s,trial,66391,1006676,-1,"coastFeast report",resume);
    Yes(s.QuestAccept(Op(),66392,1006266),"whistle");
    foreach(int i in sequence)
    {
        No(s.QuestComplete(Op(),66392,1006341,-1),"early whistle report");
        No(s.QuestInteract(Op(),66392,2002083+i,4293527+(i+1)%3),"wrong whistle");
        Yes(s.QuestInteract(Op(),66392,2002083+i,4293527+i),"whistle site");
        s=Reopen();
        No(s.QuestInteract(Op(),66392,2002083+i,4293527+i),"duplicate whistle");
    }
    s=CheckedReport(s,trial,66392,1006341,-1,"Riol",resume);
    Need((resume==null?Fresh(job,plain,oldTable,true):resume()).GetQuestSnapshot(Op()).Completed.Contains(66392),"whistle persisted");
    if(resume!=null) Console.WriteLine($"PASS feast {job} {order} guests={string.Join(",",route)} whistles={string.Join(",",sequence)}");
}

void CheckVineyard(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    var s=Reopen();
    const int coast=1006266,wine=1006305,forest=1006312;
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    void Reload()=>s=Reopen();
    void Report(int id,int npc)
    {
        No(s.QuestComplete(Op(),id,npc,-1),"trade before report "+id);
        Yes(s.QuestHandOver(Op(),id,npc),"wine handover "+id);
        if(resume!=null) Reload();
        s=CheckedReport(s,trial,id,npc,-1,"wine report "+id,resume);
    }
    Yes(s.QuestAccept(Op(),69402,coast),"wine pairing");
    Report(69402,wine);
    Yes(s.QuestAccept(Op(),66376,wine),"wine aroma");
    Yes(s.QuestTalk(Op(),66376,1006306),"aroma talk");
    s=CheckedReport(s,trial,66376,wine,-1,"aroma report",resume);
    Yes(s.QuestAccept(Op(),66379,wine),"legend");
    int first=order[0]<order[1]?1006308:1006309;
    Yes(s.QuestTalk(Op(),66379,first),"first story");
    Reload();
    Need(Active(66379).Seq==1 && Active(66379).Counters["UI8AL"]==1,"one story");
    No(s.QuestTalk(Op(),66379,first),"duplicate story");
    No(s.QuestComplete(Op(),66379,wine,0),"both witnesses");
    Yes(s.QuestTalk(Op(),66379,first==1006308?1006309:1006308),"second story");
    s=CheckedReport(s,trial,66379,wine,0,"legend report",resume);
    Yes(s.QuestAccept(Op(),66381,wine),"forest man");
    Yes(s.QuestTalk(Op(),66381,1006311),"forest directions");
    Report(66381,forest);
    Yes(s.QuestAccept(Op(),66382,forest),"insect noise");
    for(int i=1;i<=5;i++)
    {
        QuestEntry kill;
        if(resume==null) kill=s.QuestKill(Op(),396).Single(x=>x.Quest==66382);
        else
        {
            var swarmHost=new QuestHost(s,_=>Op(),_=>{});
            ForestFight(s,job,136,396,(_,_)=>swarmHost,false,137,i-1);
            Reload();
            kill=Active(66382);
        }
        Need(i==5?kill.Seq==255:kill.Seq==1 && kill.Counters["UI8AL"]==i,"five swarms");
    }
    s=CheckedReport(s,trial,66382,forest,-1,"swarms report",resume);
    Yes(s.QuestAccept(Op(),66384,forest),"friendship");
    int count=0;
    foreach(char ch in order)
    {
        int i="agm".IndexOf(ch), obj=2002059+i,site=4293291+i;
        No(s.QuestInteract(Op(),66384,obj,site+1),"wrong fruit placement");
        No(s.QuestHandOver(Op(),66384,wine),"fruit count short");
        Yes(s.QuestInteract(Op(),66384,obj,site),"distinct fruit");
        Reload();
        No(s.QuestInteract(Op(),66384,obj,site),"duplicate fruit");
        var e=Active(66384);
        count++;
        Need(count<3?e.Seq==1 && e.Counters["UI8CH"]==count && e.Counters["UI8AH"]==count:
            e.Seq==255 && e.Counters["UI8BH"]==3,"coconut count");
    }
    Report(66384,wine);
    Yes(s.QuestAccept(Op(),66386,wine),"destiny");
    Yes(s.QuestHandOver(Op(),66386,forest),"first exchange");
    Reload();
    Need(Active(66386).Seq==2 && Active(66386).Counters["UI8BH"]==0 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==66386),"await monster");
    No(s.QuestEventEnemyKill(Op(),66386,4293297,2002),"no early credit");
    No(s.QuestInteract(Op(),66386,2002062,4293297),"wrong waiting site");
    Yes(s.QuestInteract(Op(),66386,2002062,4293296),"wait for monster");
    Reload();
    var monster=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==66386);
    Need(monster is {TerritoryId:137,LayoutInstanceId:4293297,BNpcNameId:2002,BNpcBaseId:1910},"vineyard monster");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true};
    Need(host.OnEnemyDefeated(2002,"ambient").Count==0,"ambient vineyard kill");
    if(resume!=null) CoastFieldDeath(s,job,host,monster);
    else Need(host.OnEnemyDefeated(2002,"vine","q"+monster.Key+".1").Count==1,"vineyard credit");
    Reload();
    var trade=Active(66386);
    Need(trade.Seq==3 && trade.Counters.GetValueOrDefault("UI8AL")==0 && trade.Counters["UI8BH"]==1,"ITEM1 before exchange");
    No(s.QuestHandOver(Op(),66386,coast),"wrong trade");
    Yes(s.QuestHandOver(Op(),66386,wine),"second exchange");
    Need(Active(66386).Seq==255 && Active(66386).Counters["UI8BH"]==1,"ITEM2 after exchange");
    Report(66386,coast);
    Need((resume==null?Fresh(job,plain,oldTable,true):resume()).GetQuestSnapshot(Op()).Completed.Contains(66386),"wine chain persisted");
}

// Offline characters only. Skip grinding when the next MSQ has a higher entry level.
void RouteLevel(RunService service,string job,int target)
{
    int level=service.GetQuestSnapshot(Op()).Level;
    if(level>=target) return;
    service.GrantCareerExperience(Op(),job,Enumerable.Range(level,target-level).Sum(RunService.CareerExperienceToNext));
    Need(service.GetQuestSnapshot(Op()).Level>=target,"synthetic route level");
}

void CheckLetter(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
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
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"letter persisted");
}

void CheckSnow(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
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
        if(resume!=null) CoastFieldDeath(s,job,host,mobs["agm".IndexOf(ch)]);
        else Need(host.OnEnemyDefeated(46,"snow"+ch,key).Count==1 && host.OnEnemyDefeated(46,"dup"+ch,key).Count==0,"snow credit");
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
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"snow persisted");
}

void CheckMeals(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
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
    if(resume!=null)
    {
        CoastFieldDeath(s,job,host,mob);
        s=Reopen();
    }
    else Need(host.OnEnemyDefeated(2060,"newt",key).Count==1 &&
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
    s=Reopen(true);
    RouteOffer(s,job,trial,69405,1006461,"Cid offer",resume);
    for(int i=1;i<=3;i++)
    {
        QuestEntry e;
        if(resume==null) e=s.QuestKill(Op(),114).Single(x=>x.Quest==69405);
        else
        {
            var iceHost=new QuestHost(s,_=>Op(),_=>{});
            ForestFight(s,job,132,114,(_,_)=>iceHost,false,155,i-1);
            s=Reopen();
            e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==69405);
        }
        Need(e.Seq==(i==3?255:1) && e.Counters["UI8BH"]==i,"ice sprite collection");
    }
    if(resume!=null) Console.WriteLine($"PASS ice {job} {order} zone=155 kills=3 saved=3");
    No(s.QuestComplete(Op(),69405,1006461,-1),"Cid before trade");
    Yes(s.QuestHandOver(Op(),69405,1006461),"Cid trade");
    s=CheckedReport(s,trial,69405,1006461,-1,"Cid reward",resume);
    if(resume==null) RouteLevel(s,job,40);
    RouteOffer(s,job,trial,66474,1006461,"inquisitor offer",resume);
    var targets=new[]{1006466,1006441,1006448,1007585};
    var visits=order.Select(ch=>targets["agm".IndexOf(ch)]).ToList();
    visits.Insert(job=="GLA"?0:job=="THM"?2:3,targets[3]);
    foreach(int npc in visits)
    {
        No(s.QuestComplete(Op(),66474,1006467,-1),"inquisitor early report");
        Yes(s.QuestTalk(Op(),66474,npc),"inquisitor talk");
        s=Reopen(true);
        No(s.QuestTalk(Op(),66474,npc),"inquisitor repeat");
    }
    s=CheckedReport(s,trial,66474,1006467,-1,"inquisitor report",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(66474),"inquisitor persisted");
}

void CheckGuardian(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    const int id=69406,hedyn=1006710,site=4300667,obj=2002195;
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,43);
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
    if(resume!=null) CoastFieldDeath(s,job,host,mob);
    else Need(host.OnEnemyDefeated(1982,"guardian",key).Count==1 &&
        host.OnEnemyDefeated(1982,"duplicate",key).Count==0,"guardian encounter");
    s=Reopen();
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==1 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"guardian crystal");
    No(s.QuestComplete(Op(),id,hedyn,-1),"guardian trade first");
    Yes(s.QuestHandOver(Op(),id,hedyn),"guardian trade");
    s=CheckedReport(s,trial,id,hedyn,-1,"guardian report",resume);
    if(resume==null) s=Reopen(true);
    RouteOffer(s,job,trial,66511,hedyn,"Enterprise offer",resume);
    No(s.QuestComplete(Op(),66511,1006492,0),"Enterprise trade first");
    Yes(s.QuestHandOver(Op(),66511,1006492),"Enterprise trade");
    s=CheckedReport(s,trial,66511,1006492,"agm".IndexOf(order[0]),"Enterprise reward",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(66511),"Enterprise saved");
}

// Exercise the companion trial with a level-appropriate test kit. Stage beside each target.
// The full walk-graph coverage probe is optional and separate from the combat assertions.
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

Func<string> StageWaves(RunService s,string job,QuestBattleInstanceDef def,StoryQuestBattle story,bool companions,TownLocation? origin=null)
    => StageWithEquipment(s,job,def,story,companions,origin,true);

Func<string> StageWithEquipment(RunService s,string job,QuestBattleInstanceDef def,StoryQuestBattle story,bool companions,TownLocation? origin,bool issueKit,int attempt=1)
{
    var hp=issueKit?null:JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/level-health.json")))!["maxHp"]!;
    int Health(string key,int lv)=>hp![key]?.AsArray() is {} row?(int)row[Math.Clamp(lv,1,row.Count)-1]!:1000;
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    var world=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[])
        {ClientLoadingHold=false,AutoAttacks=true,
         // Continuous characters use the defaults from OriginalFront's field initialization.
         LevelHealth=issueKit?null:Health,NaturalRegen=!issueKit,OriginalCastMovement=!issueKit,SpecRotations=!issueKit,
         LegacyFieldLoot=issueKit,CompanionOpenOnPlayerCast=!issueKit,CompanionFormation=!issueKit,
         EngageSameGround=!issueKit,NonceSource=()=>"waves-"+job+"-"+def.QuestBattleId+(def.QuestBattleId==58 || (!issueKit && (def.QuestBattleId is 61 or 86 || def.QuestBattleId==45 && attempt>1))?"-"+Op().Id:"")};
    world.LevelSync[def.TerritoryTypeId]=def.LevelSync;
    const string who="test-character";
    int level=Math.Min(s.GetQuestSnapshot(Op()).Level,def.QuestLevel);
    if(issueKit) EquipTrialKit(s,job,level);
    var career=s.GetCharacter("test-owner",who).Career;
    var launch=origin ?? new TownLocation(def.HostTerritoryId,1,2,3,.5);
    long tick=1;
    var arena=manorMaps.QuestBattleHost(def.QuestId,def.QuestBattleId,def.TerritoryTypeId,def.HostTerritoryId)
        ?? throw new InvalidDataException("missing battle arena "+def.QuestBattleId);
    world.StartQuestBattleInstance(career,story,arena,launch,tick,companions);
    return ()=>
    {
        var label=$"QB{def.QuestBattleId} {job}";
        if(Environment.GetEnvironmentVariable("ARR_WAVE_PATHS")=="1")
        {
            var routes=world.WaitQuestBattleRoutes(who,TimeSpan.FromSeconds(300));
            Need(routes.Missing.Count==0,label+" missing paths "+routes.Missing.Count+" "+world.RegionsDebug(who)+" at "+routes.Missing.FirstOrDefault());
        }
        HashSet<int> seen=[];
        long waveStarted=0;
        string? target=null;
        while(tick<60*300 && world.QuestBattleOutcome(who)==null)
        {
            world.Tick(++tick);
            if(tick%15!=2 || world.QuestBattleOutcome(who)!=null) continue;
            var field=world.View(career,tick)!;
            var view=field.QuestBattle!;
            if(def.QuestBattleId==60 && world.InquestReady(who))
            {
                Need(world.QuestBattleEnemiesAlive(who)==0 && seen.Count==4,"pickup too early");
                var rose=Reimagined.Server.FieldTerritory.Stand(manorMaps.FieldMaps[155].Collision,Reimagined.Server.InquestPickup.Position);
                world.Relocate(who,rose!.Value,0,tick);
                Need(!world.TakeInquestPickup(who,2002279,4285064,tick) && world.TakeInquestPickup(who,2002279,4285063,tick)
                    && !world.TakeInquestPickup(who,2002279,4285063,tick),"rosary once");
                continue;
            }
            if(def.QuestBattleId is 46 or 47 or 48 && tick==2)
                Need(!companions && field.Companions.Count==3 && story.Allies.Count==3,"three scripted rescue allies");
            if(def.QuestBattleId==58 && tick==2)
                Need(field.Companions.Count==5 && world.QuestBattleIssues.Count==0,"QB58 allies and spawns");
            if(def.QuestBattleId==13 && def.ScriptAllies.Count>0)
                Need(!companions && field.Companions.Count==(view.Wave==1?2:5),"QB13 ally count "+field.Companions.Count+" "+string.Join(",",world.QuestBattleIssues));
            if(def.QuestBattleId==57 && tick==2)
                Need(!companions && field.Companions.Count==2 && story.Allies.Count==2,"QB57 two scripted allies");
            if(def.QuestBattleId==45 && tick==2)
                Need(!companions && field.Companions.Count==4 && story.Allies.Count==4,"QB45 four scripted allies");
            if(def.QuestBattleId==38)
                Need(field.Companions.Count==(view.Wave==5?5:4),"QB38 ally count "+field.Companions.Count+" "+string.Join(",",world.QuestBattleIssues));
            if(def.QuestBattleId==39)
                Need(field.Companions.Count==1,"QB39 party "+field.Companions.Count+" "+string.Join(",",world.QuestBattleIssues));
            if(def.QuestBattleId==12)
                Need(field.Companions.Count==(view.Wave==4?6:4),"QB12 party "+field.Companions.Count+" "+string.Join(",",world.QuestBattleIssues));
            if(seen.Add(view.Wave))
            {
                waveStarted=tick;
                Need(view.Enemies.Where(x=>x.Wave==view.Wave).All(x=>x.State!="not-spawned"),label+" missing wave actor");
            }
            var candidates=view.Enemies.Where(x=>x.Wave==view.Wave && x.State!="dead");
            // Focus weakened enemies in the continuous pursuit and rescue using visible HP.
            if(!issueKit && def.QuestBattleId is 13 or 58 or 60 or 61 or 86)
                candidates=candidates.OrderBy(x=>field.Monsters.FirstOrDefault(m=>m.Id==x.MonsterId)?.Health ?? int.MaxValue);
            if(!issueKit && def.QuestBattleId is 58 or 61 or 86 && attempt==3)
                candidates=candidates.OrderByDescending(x=>field.Monsters.FirstOrDefault(m=>m.Id==x.MonsterId)?.TargetId==field.Self.Id);
            // QB61 already engages the party. Let the first attackers approach instead of
            // moving straight to a distant enemy and leaving the healer behind.
            bool holdLine=!issueKit && def.QuestBattleId is 61 or 86 && tick-waveStarted<60*(attempt==1?12:6);
            if(holdLine)
                candidates=candidates.OrderBy(x=>{
                    var foe=field.Monsters.FirstOrDefault(m=>m.Id==x.MonsterId);
                    if(foe==null) return double.MaxValue;
                    var dx=foe.X-field.Self.X;
                    var dz=foe.Z-field.Self.Z;
                    return dx*dx+dz*dz;
                });
            // The rescue reinforcements start downhill. Approach the high side first.
            var mob=def.QuestBattleId==62
                ? candidates.OrderByDescending(x=>story.Enemies.Single(e=>e.Param==x.Param).Y).FirstOrDefault()
                : candidates.FirstOrDefault();
            if(mob==null || (mob.MonsterId==target && tick%300!=2)) continue;
            var live=field.Monsters.FirstOrDefault(x=>x.Id==mob.MonsterId);
            var e=story.Enemies.Single(x=>x.Param==mob.Param);
            var position=new System.Numerics.Vector3((float)(live?.X??e.X),(float)(live?.Y??e.Y),(float)(live?.Z??e.Z));
            var collision=arena.Collision;
            var offset=(job=="THM" || (!issueKit && job=="ACN")) ? ((tick/300)%4) switch
            {
                0=>new System.Numerics.Vector3(3,0,0), 1=>new System.Numerics.Vector3(0,0,3),
                2=>new System.Numerics.Vector3(-3,0,0), _=>new System.Numerics.Vector3(0,0,-3)
            } : System.Numerics.Vector3.Zero;
            // Hold casting distance on the approach side instead of following into melee.
            if(!issueKit && def.QuestBattleId is 58 or 86 && job=="ACN")
            {
                var away=new System.Numerics.Vector3((float)field.Self.X-position.X,0,(float)field.Self.Z-position.Z);
                if(away.LengthSquared()>0.01f)
                {
                    float range=attempt switch {1=>14f,2=>12f,_=>10f};
                    if(mob.MonsterId==target && live!=null && live.Health==live.MaxHealth) range=7f;
                    offset=System.Numerics.Vector3.Normalize(away)*range;
                }
            }
            var floor=Reimagined.Server.FieldTerritory.Stand(collision,position+offset,1.5f,2f)
                ?? Reimagined.Server.FieldTerritory.Stand(collision,position,1.5f,6f);
            if(floor==null) continue;
            if(!holdLine) world.Relocate(who,floor.Value,0,tick);
            if(live==null) continue;
            if(holdLine)
            {
                double dx=live.X-field.Self.X,dz=live.Z-field.Self.Z;
                const double range=Reimagined.Server.FieldWorlds.TargetRadius;
                if(dx*dx+dz*dz>range*range) continue;
            }
            if(world.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.MonsterId}),tick,out _))
                target=mob.MonsterId;
        }
        var outcome=world.QuestBattleOutcome(who);
        var dead=world.View(career,tick)!.QuestBattle!.Enemies.Count(x=>x.State=="dead");
        string log=$"{label} field={outcome} waves={seen.Count}/{story.Waves.Count} dead={dead}/{story.Enemies.Count} tick={tick} companions={companions} kit={(issueKit?level.ToString():"none")} target={target}";
        if(!issueKit && def.QuestBattleId==86)
        {
            var snapshot=world.View(career,tick)!;
            Console.Error.WriteLine($"CAMPFIRE {job} attempt={attempt} castHolds={world.FormationCastHolds} self={snapshot.Self.Health} party={string.Join(",",snapshot.Companions.Select(c=>c.Health))} issues={world.QuestBattleIssues.Count} {log}");
            Need(world.QuestBattleIssues.Count==0,"QB86 issues "+string.Join(",",world.QuestBattleIssues));
        }
        if(!issueKit && def.QuestBattleId==61)
        {
            var snapshot=world.View(career,tick)!;
            Console.Error.WriteLine($"DRAGON {job} attempt={attempt} self={snapshot.Self.Health} party={string.Join(",",snapshot.Companions.Select(c=>c.Health))} issues={world.QuestBattleIssues.Count} {log}");
            Need(world.QuestBattleIssues.Count==0,"QB61 field issues "+string.Join(",",world.QuestBattleIssues));
        }
        if(!issueKit && def.QuestBattleId==60)
        {
            var state60=world.View(career,tick)!;
            Console.Error.WriteLine($"INQUEST {job} self={state60.Self.Health} party={string.Join(",",state60.Companions.Select(c=>c.Health))} issues={world.QuestBattleIssues.Count}");
        }
        if(!issueKit && def.QuestBattleId==58 && seen.Count>0)
        {
            var last=world.View(career,tick)!;
            log+=$" attempt={attempt} self={last.Self.Health} party={string.Join(",",last.Companions.Select(c=>c.Health))} issues={world.QuestBattleIssues.Count}";
            Console.Error.WriteLine(log);
        }
        else Console.WriteLine(log);
        Need(outcome!=null && (outcome!="won" || seen.Count==story.Waves.Count && dead==story.Enemies.Count),log);
        tick+=600;
        var result=world.TakeFinishedQuestBattles(tick).Single();
        Need(result.Outcome==outcome && result.Launch==launch && !world.TakeFinishedQuestBattles(tick).Any(),label+" return");
        world.Leave(who,"quest-return",tick,launch);
        return result.Outcome;
    };
}

void CheckCampfire(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66503, fire=2002189, site=4300218;
    var s=Reopen();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    Func<string>? finish=null;
    bool stage=false;
    int attempt=0;
    QuestBattleInstanceHost MakeBattle()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(resume!=null || order=="agm"?"companions":""))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==330 && def.HostTerritoryId==138 && def.Cfc==379 && def.LevelSync==46 &&
                def.PromptScene==9 && story.Enemies.Count()==22 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,3,4,3,3,3}),"QB86 adapted waves");
            if(stage) finish=StageWithEquipment(s,job,def,story,comp,null,issueKit:resume==null,attempt:attempt);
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
    foreach(string outcome in new[]{"lost","abandoned","timeout"}.Concat(Enumerable.Repeat("won",resume==null?1:3)))
    {
        stage=(resume!=null || order=="agm") && outcome=="won";
        if(stage) attempt++;
        Yes(st.BattleEnter(id,86,0,fire,site),"QB86 enter");
        Need(Seq()==3 && battle.TakePendingEnter()!=null,"QB86 pending");
        var observed=stage ? finish!() : outcome;
        bool retry=resume!=null && stage && observed=="lost";
        Need(observed==outcome || retry,$"QB86 {job} {observed}");
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(observed=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB86 outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(observed=="won"?4:3),"QB86 retry");
        if(observed=="won") break;
        if(resume!=null)
        {
            s=Reopen();
            Need(Seq()==3,"QB86 non-win persisted");
            No(s.QuestComplete(Op(),id,1006497,-1),"QB86 reward before retry");
            battle=MakeBattle();
            st=MakeStation();
            Yes(st.BattleCheck(id,86,0,fire,site),"QB86 retry prompt");
            if(retry) Console.WriteLine($"RETRY campfire {job} {order} failed={attempt} saved=3");
        }
    }
    s=Reopen();
    Need(Seq()==4,$"QB86 no persisted victory after {attempt} attempts {job} {order}");
    Yes(s.QuestTalk(Op(),id,1007716),"ship graveyard");
    Yes(s.QuestTalk(Op(),id,1006503),"lighthouse");
    No(s.QuestComplete(Op(),id,1006497,-1),"need jar");
    Yes(s.QuestHandOver(Op(),id,1006497),"deliver jar");
    s=CheckedReport(s,trial,id,1006497,-1,"song report",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"QB86 persisted");
    if(resume!=null) Console.WriteLine($"PASS campfire {job} {order} saved=4 handover=1");
}

void CheckRescue62Trial(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table)
{
    const int id=66519, wedge=1006520, npc=1006525;
    var s=Fresh(job,trial,oldTable,true);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    Func<string>? finish=null;
    bool stage=false;
    var battle=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(order=="agm"?"companions":""))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==304 && def.HostTerritoryId==155 && def.Cfc==351 && def.LevelSync==48 &&
                def.PromptScene==3 && story.Enemies.Count()==17 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{4,6,7}),"QB62 adapted waves");
            if(stage) finish=StageWaves(s,job,def,story,comp);
            return (null,new QuestBattleSpot(155,1,2,3,0.5));
        }
    };
    var st=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=battle};
    Yes(s.QuestAccept(Op(),id,wedge),"QB62 offer");
    No(st.BattleCheck(id,62,npc,0,0),"QB62 before Ignace");
    Yes(s.QuestTalk(Op(),id,1006522),"QB62 Ignace");
    No(s.QuestTalk(Op(),id,npc),"QB62 no talk bypass");
    No(s.QuestComplete(Op(),id,wedge,-1),"QB62 no early reward");
    No(st.BattleEnter(id,62,1006524,0,0),"QB62 secondary prompt unverified");
    No(st.BattleEnter(id,62,wedge,0,0),"QB62 wrong actor");
    No(st.BattleEnter(id,60,npc,0,0),"QB62 wrong battle");
    Yes(st.BattleCheck(id,62,npc,0,0),"QB62 check");
    Need(Seq()==2 && battle.TakePendingEnter()==null,"QB62 check only");
    foreach(string outcome in new[]{"lost","abandoned","timeout","won"})
    {
        stage=order=="agm" && outcome=="won";
        Yes(st.BattleEnter(id,62,npc,0,0),"QB62 enter");
        Need(Seq()==2 && battle.TakePendingEnter()!=null,"QB62 pending");
        var observed=stage ? finish!() : outcome;
        Need(observed==outcome,$"QB62 {job} {observed}");
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB62 outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(outcome=="won"?255:2),"QB62 retry");
    }
    s=Fresh(job,trial,oldTable,true);
    Need(Seq()==255,"QB62 victory persisted");
    No(s.QuestComplete(Op(),id,1006522,-1),"QB62 wrong report");
    Yes(s.QuestComplete(Op(),id,wedge,-1),"QB62 reward");
    No(s.QuestComplete(Op(),id,wedge,-1),"QB62 no duplicate reward");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"QB62 saved");
}

void CheckDragonTrial(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66477, knight=1006444, npc=1006469;
    var s=Reopen();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    Func<string>? finish=null;
    bool stage=false;
    int attempt=0;
    QuestBattleInstanceHost MakeBattle()=>new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(resume!=null || order=="agm"?"companions":""))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==302 && def.HostTerritoryId==155 && def.Cfc==344 && def.LevelSync==44 &&
                def.PromptScene==2 && story.Enemies.Count()==10 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{4,2,3,1}),"QB61 adapted waves");
            if(stage) finish=StageWithEquipment(s,job,def,story,comp,null,issueKit:resume==null,attempt:attempt);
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
    foreach(string outcome in new[]{"lost","abandoned","timeout"}.Concat(Enumerable.Repeat("won",resume==null?1:3)))
    {
        stage=(resume!=null || order=="agm") && outcome=="won";
        if(stage) attempt++;
        Yes(st.BattleEnter(id,61,npc,0,0),"QB61 enter");
        Need(Seq()==1 && battle.TakePendingEnter()!=null,"QB61 pending");
        var observed=stage ? finish!() : outcome;
        bool retry=resume!=null && stage && observed=="lost";
        Need(observed==outcome || retry,$"QB61 {job} {observed}");
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(observed=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB61 outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(observed=="won"?255:1),"QB61 retry");
        if(observed=="won") break;
        if(resume!=null)
        {
            s=Reopen();
            Need(Seq()==1,"QB61 non-win persisted");
            No(s.QuestComplete(Op(),id,1006467,-1),"QB61 reward before retry");
            battle=MakeBattle();
            st=MakeStation();
            Yes(st.BattleCheck(id,61,npc,0,0),"QB61 retry prompt");
            if(retry) Console.WriteLine($"RETRY dragon {job} {order} failed={attempt} saved=1");
        }
    }
    s=Reopen();
    Need(Seq()==255,$"QB61 no persisted victory after {attempt} attempts {job} {order}");
    No(s.QuestComplete(Op(),id,knight,-1),"QB61 wrong report");
    s=CheckedReport(s,trial,id,1006467,-1,"QB61 reward",resume);
    if(resume==null) No(s.QuestComplete(Op(),id,1006467,-1),"QB61 no duplicate reward");
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"QB61 saved");
    if(resume!=null) Console.WriteLine($"PASS dragon {job} {order} rejected=lost,abandoned,timeout saved=255");
}

// Replay the player's ordinary inventory operations, using only rewards already owned.
void WearOwnedRewards(RunService s,string job,string checkpoint="INQUEST")
{
    var before=s.GetInventorySnapshot(Op());
    var level=before.Level;
    var eligible=skills.NativeItems.Where(x=>x.Slot!=null && x.RequiredLevel<=level &&
        x.AllowedJobs.Contains(job)).Select(x=>x.SourceItemId).ToHashSet();
    foreach(int slot in new[]{0,2,3,4,6,7,8,9,10,11,12})
    {
        var bag=s.GetInventorySnapshot(Op()).Slots;
        var equipped=bag.FirstOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
        int old=equipped==null?-1:items.Find(equipped.ItemId)?.ItemLevel??0;
        foreach(var piece in bag.Where(x=>x.Quantity>0 && x.Container!=InvContainers.Equipped &&
            InvContainers.Movable(x.Container) && eligible.Contains(x.ItemId) &&
            items.Find(x.ItemId) is {} row && row.Slots.Contains(slot) && row.ItemLevel>old)
            .OrderByDescending(x=>items.Find(x.ItemId)!.ItemLevel))
        {
            var change=new InventoryRequest(equipped==null?"move":"exchange",piece.Container,piece.Slot,
                SrcItem:piece.ItemId,DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:equipped?.ItemId??0);
            if(s.InventoryOperate(Op(),change).Result.Accepted) break;
        }
    }
    var after=s.GetInventorySnapshot(Op());
    string Bag(InventorySnapshot snap)=>string.Join(",",snap.Slots.Where(x=>x.Quantity>0)
        .Select(x=>$"{x.ItemId}/{x.Quantity}/{x.Hq}/{x.Condition}").Order());
    Need(after.Job==job && before.Gil==after.Gil && Bag(before)==Bag(after),checkpoint+" owned equipment conservation");
    Console.Error.WriteLine($"{checkpoint} gear {job} ilvl={before.ItemLevel}->{after.ItemLevel} owned-only");
}

void CheckInquest(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table,Func<RunService>? resume=null)
{
    const int id=66448, knight=1006384, npc=1006416;
    var s=resume==null?Fresh(job,trial,oldTable,true):resume();
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    Func<string>? finish=null;
    bool stage=false;
    var battle=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(resume!=null || order=="agm"?"companions":""))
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
            if(stage) finish=StageWithEquipment(s,job,def,story,comp,null,issueKit:resume==null);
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
        stage=(resume!=null || order=="agm") && outcome=="won";
        Yes(st.BattleEnter(id,60,npc,0,0),"inquest enter");
        Need(Seq()==3 && battle.TakePendingEnter()!=null,"inquest pending");
        var observed=stage ? finish!() : outcome;
        Need(observed==outcome,$"QB60 {job} {observed}");
        var result=battle.Result(observed)!.Value;
        Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted),"inquest outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(outcome=="won"?255:3),"inquest retry");
    }
    if(resume!=null)
    {
        s=resume();
        Need(Seq()==255,"inquest result after reload");
    }
    s=CheckedReport(s,trial,id,knight,-1,"inquest reward",resume);
    if(resume==null) s=Fresh(job,plain,oldTable,true);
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
        if(resume==null) s=Fresh(job,plain,oldTable,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(qid),"post-inquest persisted");
    }
    if(resume!=null) Console.WriteLine($"PASS inquest {job} {order} field=True through=66460");
}

void CheckRosaries(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66447, knight=1006384, driver=1006413;
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,knight,"clues offer",resume);
    Yes(s.QuestTalk(Op(),id,1006412),"clues inquiry");
    Yes(s.QuestTalk(Op(),id,driver),"clues permission");
    No(s.QuestInteract(Op(),id,2002137,0),"clues scenery");
    int count=0,items=0;
    foreach(char ch in order)
    {
        int i="agm".IndexOf(ch),obj=2002139+i,site=4293141+i;
        No(s.QuestHandOver(Op(),id,driver),"clues incomplete search");
        No(s.QuestInteract(Op(),id,obj,site+1),"clues wrong crate");
        Yes(s.QuestInteract(Op(),id,obj,site),"clues inspection");
        s=Reopen();
        No(s.QuestInteract(Op(),id,obj,site),"clues repeat");
        if(i<2) items++;
        var a=Active();
        if(++count<3) Need(a.Seq==3 && a.Counters["UI8AH"]==count && a.Counters["UI8CH"]==items &&
            a.Counters[new[]{"UI8BH","UI8BL","UI8AL"}[i]]==1,"clues progress");
        else Need(a.Seq==4 && a.Counters["UI8BH"]==2,"clues both rosaries");
    }
    No(s.QuestHandOver(Op(),id,knight),"clues show first");
    Yes(s.QuestHandOver(Op(),id,driver),"clues show pair");
    s=Reopen();
    Need(Active().Seq==255 && Active().Counters["UI8BH"]==2,"clues returned pair");
    No(s.QuestComplete(Op(),id,knight,-1),"clues trade first");
    Yes(s.QuestHandOver(Op(),id,knight),"clues deliver");
    if(resume!=null)
    {
        s=Reopen();
        QuestProgress Pending()=>s.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[id];
        Need(Pending().ReportTradeConfirmed==knight && Active().Counters["UI8BH"]==2,"clues delivery persisted");
        var confirmed=JsonSerializer.Serialize(Pending());
        var before=JsonSerializer.Serialize(s.GetInventorySnapshot(Op()));
        Yes(s.QuestHandOver(Op(),id,knight),"reopen clues reward");
        s=Reopen();
        Need(JsonSerializer.Serialize(Pending())==confirmed && JsonSerializer.Serialize(s.GetInventorySnapshot(Op()))==before,
            "clues reopened reward changed progress or inventory");
    }
    s=CheckedReport(s,trial,id,knight,-1,"clues reward",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"clues persisted");
    if(resume!=null)
    {
        var paid=JsonSerializer.Serialize(s.GetInventorySnapshot(Op()));
        No(s.QuestHandOver(Op(),id,knight),"clues trade after payment");
        Need(JsonSerializer.Serialize(Reopen().GetInventorySnapshot(Op()))==paid,"clues payment changed");
        Console.WriteLine($"PASS clues {job} {order} crates={count} pair={items} reopen=unchanged");
    }
}

void CheckSteelVigil(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66446, knight=1006384, francel=1006407;
    var s=Reopen();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,knight,"vigil offer",resume);
    foreach(int actor in Enumerable.Range(francel,4)) No(s.QuestTalk(Op(),id,actor),"vigil warning");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155};
    var mob=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id);
    Need(mob is {LayoutInstanceId:4293113,BNpcBaseId:1904},"vigil placement");
    var key="q"+mob.Key+".1";
    No(s.QuestEventEnemyKill(Op(),id,4293113,0),"vigil missing name");
    Need(host.OnEnemyDefeated(1991,"ambient").Count==0 && host.OnEnemyDefeated(1989,"mismatch",key).Count==0 &&
        Active().Seq==1,"vigil identity");
    if(resume!=null) CoastFieldDeath(s,job,host,mob);
    else Need(host.OnEnemyDefeated(1991,"aevis",key).Count==1 &&
        host.OnEnemyDefeated(1991,"duplicate",key).Count==0,"vigil encounter");
    s=Reopen();
    Need(Active().Seq==2 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"vigil after battle");
    int count=0;
    foreach(char ch in order)
    {
        int npc=1006408+"agm".IndexOf(ch);
        No(s.QuestTalk(Op(),id,francel),"vigil reminder");
        No(s.QuestComplete(Op(),id,knight,-1),"vigil early report");
        Yes(s.QuestTalk(Op(),id,npc),"vigil rescue");
        s=Reopen();
        No(s.QuestTalk(Op(),id,npc),"vigil repeat");
        if(++count<3) Need(Active().Seq==2 && Active().Counters["UI8AL"]==count,"vigil one credit per rescue");
        else Need(Active().Seq==3,"vigil all rescued");
    }
    No(s.QuestComplete(Op(),id,knight,-1),"vigil Francel pending");
    Yes(s.QuestTalk(Op(),id,francel),"vigil Francel");
    if(resume!=null)
    {
        s=Reopen();
        Need(Active().Seq==255,"vigil report ready after reload");
    }
    s=CheckedReport(s,trial,id,knight,-1,"vigil report",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"vigil persisted");
    if(resume!=null) Console.WriteLine($"PASS vigil {job} {order} rescues={count}");
}

void CheckHouses(string job,string order,QuestCatalog trial,Func<RunService>? resume=null,int sample=0)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66426, houses=66433, knight=1006384;
    var s=Reopen();
    QuestEntry Active(int q)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    No(s.QuestAccept(Op(),houses,knight),"houses locked");
    RouteOffer(s,job,trial,id,1006382,"Carilleaut offer",resume);
    No(s.QuestTalk(Op(),id,knight),"password wrong actor");
    Need(Active(id).Counters.GetValueOrDefault("UI8BH")==0,"no letter yet");
    Yes(s.QuestTalk(Op(),id,1006383),"Francel conversation");
    s=Reopen();
    Need(Active(id).Seq==255 && Active(id).Counters["UI8BH"]==1,"letter persisted");
    No(s.QuestComplete(Op(),id,knight,4),"invalid letter reward");
    int choice=resume==null?("agm".IndexOf(order[0])+(job=="GLA"?0:1))%4:sample%4;
    s=CheckedReport(s,trial,id,knight,choice,"deliver without trade",resume);
    s=Reopen(true);
    RouteOffer(s,job,trial,houses,knight,"four houses",resume);
    var visits=new[]{(1006395,"UI8AL"),(1006396,"UI8BH"),(1006377,"UI8BL")};
    var seen=new HashSet<int>();
    foreach(var ch in order)
    {
        int npc=visits["agm".IndexOf(ch)].Item1;
        No(s.QuestComplete(Op(),houses,knight,-1),"inquiries pending");
        Yes(s.QuestTalk(Op(),houses,npc),"house interview");
        seen.Add(npc);
        s=Reopen(true);
        No(s.QuestTalk(Op(),houses,npc),"house repeat");
        var a=Active(houses);
        if(seen.Count<3)
            Need(a.Seq==1 && visits.All(v=>a.Counters.GetValueOrDefault(v.Item2)==(seen.Contains(v.Item1)?1:0)),"distinct interviews");
        else Need(a.Seq==255,"three interviews");
    }
    s=CheckedReport(s,trial,houses,knight,-1,"houses report",resume);
    if(resume!=null) Console.WriteLine($"PASS houses {job} {order} choice={choice} visits={seen.Count}");
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(houses),"houses persisted");
}

void CheckCargo(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    const int id=66425,npc=1006380;
    var s=Reopen();
    s.AttachQuestRange(ranges);
    var pos=new System.Numerics.Vector3(4.62f,206.33f,465.75f);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155,FieldPosition=()=>pos};
    var host=Host();
    RouteOffer(s,job,trial,id,npc,"cargo offer",resume);
    No(s.QuestRange(Op(),id,4290068,155,pos+new System.Numerics.Vector3(0,5,0)),"cargo height");
    No(s.QuestRange(Op(),id,4290068,155,pos+new System.Numerics.Vector3(7,0,0)),"cargo radius");
    No(s.QuestEventEnemyKill(Op(),id,4290078,1989),"cargo dormant");
    var sites=new[]{(2002261,4291275,"UI8CH"),(2002111,4290066,"UI8CL"),(2002110,4290065,"UI8DH")};
    int count=0;
    foreach(char ch in order)
    {
        var (obj,site,item)=sites["agm".IndexOf(ch)];
        No(s.QuestInteract(Op(),id,obj,site+1),"cargo wrong placement");
        No(s.QuestHandOver(Op(),id,npc),"cargo missing");
        if(ch=='a')
        {
            Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"cargo asleep");
            Need((bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
                {["type"]="quest-op",["op"]="range",["questId"]=id,["levelRow"]=4290068}))!["accepted"]!,"cargo range");
            No(s.QuestRange(Op(),id,4290068,155,pos),"cargo duplicate range");
            var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
            Need(mobs.Length==3,"cargo enemies");
            for(int i=0;i<3;i++)
            {
                No(s.QuestInteract(Op(),id,obj,site),"cargo guarded");
                var key="q"+mobs[i].Key+".1";
                if(resume!=null)
                {
                    CoastFieldDeath(s,job,host,mobs[i]);
                    s=Reopen();
                    s.AttachQuestRange(ranges);
                    host=Host();
                    var remaining=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).Select(x=>x.LayoutInstanceId).Order();
                    Need(remaining.SequenceEqual(mobs.Skip(i+1).Select(x=>x.LayoutInstanceId)),"cargo survivors after reload");
                }
                else Need(host.OnEnemyDefeated(1989,"cargo"+i,key).Count==1 && host.OnEnemyDefeated(1989,"dup"+i,key).Count==0,"cargo distinct");
                var a=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
                Need(a.Seq==1 && a.Counters["UI8BL"]==i+1 && a.Counters.GetValueOrDefault("UI8AH")==count,"cargo separate counts");
            }
        }
        Yes(s.QuestInteract(Op(),id,obj,site),"cargo object");
        s=Reopen();
        s.AttachQuestRange(ranges);
        host=Host();
        No(s.QuestInteract(Op(),id,obj,site),"cargo repeat");
        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        if(++count<3) Need(e.Seq==1 && e.Counters["UI8AH"]==count && e.Counters[item]==1,"cargo progress");
        else Need(e.Seq==255 && new[]{"UI8BH","UI8BL","UI8CH"}.All(k=>e.Counters[k]==1),"cargo ready");
    }
    No(s.QuestComplete(Op(),id,npc,-1),"cargo premature report");
    Yes(s.QuestHandOver(Op(),id,npc),"cargo delivery");
    s=CheckedReport(s,trial,id,npc,-1,"cargo complete",resume);
    if(resume!=null) Console.WriteLine($"PASS cargo {job} {order} guarded={order.IndexOf('a')}");
}

// Synthetic routes can stand in for grinding only after an actual level refusal.
void RouteOffer(RunService s,string job,QuestCatalog catalog,int id,int npc,string label,Func<RunService>? resume)
{
    var offer=s.QuestAccept(Op(),id,npc);
    if(resume!=null && !offer.Accepted && offer.Reason=="level")
    {
        int level=s.GetQuestSnapshot(Op()).Level;
        int required=catalog.Find(id)!.Level;
        Need(level<required,"unexpected level refusal "+id);
        Console.WriteLine($"ASSIST level job={job} quest={id} from={level} to={required}");
        RouteLevel(s,job,required);
        offer=s.QuestAccept(Op(),id,npc);
    }
    Yes(offer,label);
}

void CheckRider(string job,string order,QuestCatalog trial,QuestRangeTable ranges,Func<RunService>? resume=null,int sample=0)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66422, rider=1006731;
    var s=Reopen();
    s.AttachQuestRange(ranges);
    int zone=154;
    var pos=new System.Numerics.Vector3(50.788f,234.915f,348.784f);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>pos};
    var host=Host();
    bool Enter()=> (bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["op"]="range",["questId"]=id,["levelRow"]=4289908}))!["accepted"]!;
    RouteOffer(s,job,trial,id,1006372,"rider offer",resume);
    Need(!Enter(),"wrong zone");
    zone=155;
    var center=pos;
    pos.X+=4;
    Need(!Enter(),"outside radius");
    pos=center;
    pos.Y+=4;
    Need(!Enter(),"outside height");
    pos=center;
    No(s.QuestRange(Op(),id,4289908),"no host position");
    No(s.QuestTalk(Op(),id,rider),"rider before range");
    No(s.QuestEventEnemyKill(Op(),id,4289901,1989),"before encounter");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id) && Enter() && !Enter(),"rider activation once");
    var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
    Need(mobs.Length==2 && mobs[0] is {LayoutInstanceId:4289901,BNpcBaseId:724} &&
        mobs[1] is {LayoutInstanceId:4289905,BNpcBaseId:725},"rider enemies");
    if(order[0]>order[1]) Array.Reverse(mobs);
    Need(host.OnEnemyDefeated(1989,"ambient").Count==0,"ambient excluded");
    for(int i=0;i<2;i++)
    {
        No(s.QuestTalk(Op(),id,rider),"rider pending");
        var key="q"+mobs[i].Key+".1";
        if(resume!=null) CoastFieldDeath(s,job,host,mobs[i]);
        else Need(host.OnEnemyDefeated(1988,"wrong"+i,key).Count==0 && host.OnEnemyDefeated(1989,"hit"+i,key).Count==1 &&
            host.OnEnemyDefeated(1989,"again"+i,key).Count==0,"rider identity");
        s=Reopen();
        s.AttachQuestRange(ranges);
        host=Host();
        if(i==0) Need(s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id).LayoutInstanceId==mobs[1].LayoutInstanceId,"wrong rider survivor");
        var a=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need(a.Seq==1 && a.Counters["UI8AL"]==i+1 && s.QuestFieldSpawns(Op()).Count(x=>x.QuestId==id)==1-i,"rider survived reload");
    }
    Yes(s.QuestTalk(Op(),id,rider),"rider rescued");
    Yes(s.QuestTalk(Op(),id,1006372),"rider report");
    Yes(s.QuestTalk(Op(),id,1006376),"observatory stairs");
    s=CheckedReport(s,trial,id,1006377,-1,"rider complete",resume);
    s=Reopen(true);
    RouteOffer(s,job,trial,66423,1006378,"Durendaire offer",resume);
    Yes(s.QuestTalk(Op(),66423,1006379),"Durendaire inquiry");
    Yes(s.QuestTalk(Op(),66423,1006378),"Durendaire return");
    s=CheckedReport(s,trial,66423,1006380,resume==null?("agm".IndexOf(order[0])+(job=="GLA"?0:1))%4:sample%4,"Durendaire reward",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(66423),"Durendaire persisted");
    if(resume!=null) Console.WriteLine($"PASS rider {job} {order} first={mobs[0].LayoutInstanceId} choice={sample%4}");
}

void CheckInvestigation(string job,string order,QuestCatalog trial,Func<RunService>? resume=null,int sample=0)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66054,marques=1006672,iliud=1006355;
    var s=Reopen();
    QuestEntry State()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    RouteOffer(s,job,trial,id,marques,"investigation offer",resume);
    Need(State().Counters.GetValueOrDefault("UI8BH")==0 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"no early ambush");
    No(s.QuestEventEnemyKill(Op(),id,4296987,1988),"before search");
    No(s.QuestInteract(Op(),id,2002105,4296987),"wrong site");
    Yes(s.QuestInteract(Op(),id,2002105,4296977),"search chapel");
    s=Reopen();
    No(s.QuestInteract(Op(),id,2002105,4296977),"repeat search");
    var spy=s.QuestFieldSpawns(Op()).Single(x=>x.QuestId==id);
    Need(spy is {TerritoryId:145,LayoutInstanceId:4296987,BNpcNameId:1988,BNpcBaseId:1902},"investigation identity");
    No(s.QuestEventEnemyKill(Op(),id,4296987,0),"missing identity");
    No(s.QuestEventEnemyKill(Op(),id,4296987,1989),"wrong identity");
    var host=new QuestHost(s,_=>Op(),_=>{}){StationEventEnemies=true};
    Need(host.OnEnemyDefeated(1988,"ambient").Count==0,"investigation ambient");
    if(resume!=null) CoastFieldDeath(s,job,host,spy);
    else Need(host.OnEnemyDefeated(1988,"investigation","q"+spy.Key+".1").Count==1,"investigation field credit");
    s=Reopen();
    Need(State().Seq==2 && State().Counters["UI8BH"]==1 && !s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"after ambush");
    No(s.QuestHandOver(Op(),id,iliud),"briefing first");
    Yes(s.QuestTalk(Op(),id,marques),"ambush report");
    Need(State().Seq==255 && State().Counters["UI8BH"]==1,"item persists");
    No(s.QuestComplete(Op(),id,iliud,0),"trade first");
    Yes(s.QuestHandOver(Op(),id,iliud),"give evidence");
    s=Reopen();
    s=CheckedReport(s,trial,id,iliud,"agm".IndexOf(order[0]),"investigation reward",resume);
    s=Reopen(true);
    RouteOffer(s,job,trial,66419,iliud,"airship offer",resume);
    Yes(s.QuestTalk(Op(),66419,1002780),"airship heading");
    s=CheckedReport(s,trial,66419,1006371,-1,"airship report",resume);
    RouteOffer(s,job,trial,66420,1006371,"mountain offer",resume);
    s=CheckedReport(s,trial,66420,1006372,resume==null?("agm".IndexOf(order[0])+(job=="GLA"?0:1))%4:sample%4,"observatory",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(66420),"observatory persisted");
}

void CheckFuneral(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66412,driver=1006362,eline=1003958;
    var s=Reopen();
    QuestEntry State()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    int Count(string key)=>State().Counters.GetValueOrDefault(key);
    RouteOffer(s,job,trial,id,eline,"funeral offer",resume);
    Yes(s.QuestTalk(Op(),id,1006361),"merchant");
    foreach(var seq in new[]{2,4})
    {
        var route=order.Select(x=>(seq==2?1006345:1006349)+"agm".IndexOf(x)).ToList();
        int index=resume==null?("agm".IndexOf(order[0])+(job=="GLA"?0:job=="THM"?1:2))%4:
            (Array.IndexOf(SpeechOrders(),order)+(job=="ACN"?6:0))%4;
        route.Insert(index,seq==2?1006348:1006344);
        No(s.QuestTalk(Op(),id,seq==2?1006344:1006345),"wrong trip");
        No(s.QuestTalk(Op(),id,driver),"driver cannot count");
        for(int i=0;i<4;i++)
        {
            No(s.QuestHandOver(Op(),id,driver),"short load");
            Yes(s.QuestTalk(Op(),id,route[i]),"distinct pickup "+route[i]);
            s=Reopen();
            No(s.QuestTalk(Op(),id,route[i]),"duplicate pickup");
            if(i==3) break;
            Need(State().Seq==seq && Count(seq==2?"UI8AL":"UI8AH")==i+1,"pickup total");
            int special=index<=i?1:0;
            Need(seq==2?Count("UI8BH")==i+1:Count("UI8CL")==special && Count("UI8DH")==i+1-special,"pickup types");
        }
        Need(State().Seq==seq+1 && Count("UI8BH")== (seq==2?4:1) && Count("UI8BL")== (seq==2?0:3),"driver load");
        No(s.QuestHandOver(Op(),id,eline),"wrong destination");
        Yes(s.QuestHandOver(Op(),id,driver),"give load");
        s=Reopen();
        Need(State().Seq==(seq==2?4:255),"load persisted "+seq);
        No(s.QuestHandOver(Op(),id,driver),"duplicate delivery");
        if(resume!=null) Console.WriteLine($"PASS load {job} {order} trip={seq} pickups={string.Join(",",route)}");
    }
    s=CheckedReport(s,trial,id,eline,-1,"funeral report",resume);
    s=Reopen(true);
    RouteOffer(s,job,trial,66414,eline,"return offer",resume);
    Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66414).Counters["UI8BH"]==1,"return item");
    No(s.QuestComplete(Op(),66414,eline,0),"handover before reward");
    Yes(s.QuestHandOver(Op(),66414,1000580),"return item to sylphs");
    s=Reopen(true);
    s=CheckedReport(s,trial,66414,eline,"agm".IndexOf(order[0]),"return report",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(66414),"return persisted");
}

void CheckSands(string job,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66053;
    var s=Reopen();
    int zone=212;
    var host=new QuestHost(s,_=>Op(),_=>{}) { CurrentTerritory=()=>zone };
    bool Arrive()=> (bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["op"]="room-arrival",["questId"]=id,["territory"]=212}))!["accepted"]!;
    RouteOffer(s,job,trial,id,1006343,"Sands offer",resume);
    Need(!Arrive(),"briefing required");
    Yes(s.QuestTalk(Op(),id,1003281),"Sands briefing");
    zone=128;
    Need(!Arrive(),"ignore supplied territory");
    No(s.QuestInteract(Op(),id,5020000,0),"territory is not an object");
    No(s.QuestTalk(Op(),id,1007686),"resident cannot advance");
    zone=212;
    Need(Arrive() && !Arrive(),"Sands arrival once");
    s=Reopen();
    host=new QuestHost(s,_=>Op(),_=>{}) { CurrentTerritory=()=>zone };
    Need(!Arrive(),"Sands duplicate after reload");
    No(s.QuestComplete(Op(),id,1006355,-1),"investigation required");
    Yes(s.QuestTalk(Op(),id,1007467),"Sands investigation");
    s=CheckedReport(s,trial,id,1006355,-1,"Sands report",resume);
    s=Reopen(true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"Sands persisted");
    const int watch=69403,marques=1006672,smith=1033920,eline=1003958;
    void Stock(int seq,int bh,int bl,int ch)
    {
        s=Reopen(true);
        var current=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==watch);
        Need(current.Seq==seq && current.Counters.GetValueOrDefault("UI8BH")==bh &&
            current.Counters.GetValueOrDefault("UI8BL")==bl && current.Counters.GetValueOrDefault("UI8CH")==ch,
            "watch inventory "+seq);
    }
    RouteOffer(s,job,trial,watch,marques,"watch offer",resume);
    Stock(1,0,0,1);
    No(s.QuestHandOver(Op(),watch,marques),"tools not bought");
    Yes(s.QuestHandOver(Op(),watch,smith),"give pouch");
    Stock(2,1,1,0);
    No(s.QuestHandOver(Op(),watch,smith),"second pouch");
    Yes(s.QuestHandOver(Op(),watch,marques),"deliver tools");
    Stock(255,1,0,0);
    No(s.QuestComplete(Op(),watch,eline,-1),"watch trade required");
    Yes(s.QuestHandOver(Op(),watch,eline),"deliver watch");
    Stock(255,1,0,0);
    s=CheckedReport(s,trial,watch,eline,-1,"watch report",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(watch),"watch persisted");
}

void CheckTitan(string job,string order,QuestCatalog trial,
    (DutyCatalog Catalog,Reimagined.Server.FieldTerritory Field,DutyBoss CandidateBoss) probe,Func<RunService>? resume=null)
{
    const int id=66393;
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    var (titanCatalog,titanField,candidate)=probe;
    var boss=titanField.Spawns.Single(t=>t.BNpcNameId==1801 && candidate.RequiredSpawn==(t.InstanceId,t.BNpcBaseId));
    var s=Reopen();
    var host=new DutyHost(titanCatalog,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            (139,382.58,25.278,-138.997,0.0));
    });
    long tick=0;
    JsonNode Duty(string op)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=57},++tick))!;
    var quests=new QuestHost(s,_=>Op(),_=>{});
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(quests.OnDutyAward(57,host.Active))!["accepted"]!;
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    Yes(s.QuestAccept(Op(),id,1006341),"Titan offer");
    Need((string?)Duty("register")["reason"]=="duty-locked","Titan early registration");
    No(s.QuestInteract(Op(),id,2002086,4293685),"wrong crystal");
    Yes(s.QuestInteract(Op(),id,2002086,4293686),"Titan crystal");
    No(s.QuestInteract(Op(),id,2002086,4293686),"duplicate crystal");
    Need(!Credit() && Seq()==2 && (string?)Duty("register")["action"]=="ready","Titan ready");
    var enter=Duty("commence");
    Need((int)enter["territory"]! ==1046 && enter["party"]!.AsArray().Count==4 &&
        (double)enter["z"]! ==24 && !Credit(),"Titan arrival");
    var raw=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="duty-op",["op"]="event",
        ["kind"]="boss-down",["bnpcName"]=1801,["placement"]=4039257,["baseId"]=246},++tick))!;
    Need((string?)raw["reason"]=="titan-placement-required","raw Titan credit");
    foreach(var t in titanField.Spawns.Where(x=>x.InstanceId!=boss.InstanceId))
    {
        var rejected=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(1046,t.BNpcNameId,false,++tick,t.InstanceId,t.BNpcBaseId));
        if(t.BNpcNameId==boss.BNpcNameId)
            Need((bool?)rejected?["accepted"]==false && (string?)rejected?["reason"]=="titan-placement-required",
                "Titan alternate placement "+t.InstanceId);
        else Need(rejected==null,"Titan unrelated spawn "+t.InstanceId);
    }
    Need(host.OnInstanceDefeat(1046,1802,false,++tick,0,1507)==null &&
        host.OnInstanceDefeat(1046,1801,true,++tick,4039257,246)==null &&
        host.OnInstanceDefeat(1041,1801,false,++tick,4039257,246)==null &&
        !Credit() && Seq()==2 && host.Active?.Phase==DutyPhase.Entered && host.Active.BossesDown.Count==0,"Titan still fighting");
    object? result=null;
    Need(host.Active!.BossDown(boss.BNpcNameId)!=null,"Titan rejects name only");
    void Defeat(long site,int nameId,int basis) =>
        result=host.OnInstanceDefeat(1046,nameId,false,++tick,site,basis);
    if(resume!=null || order=="agm") FightTrial(s,job,host.Active!,20002,DutyCatalog.TitanHeld(),Defeat,continuousDungeon:resume!=null);
    else Defeat(boss.InstanceId,boss.BNpcNameId,boss.BNpcBaseId);
    var award=JsonSerializer.SerializeToNode(result)!;
    Need((string?)award["action"]=="award" && (int)award["cfc"]! ==57 && Credit() && !Credit() && Seq()==255,"Titan single clear");
    Need(host.OnInstanceDefeat(1046,boss.BNpcNameId,false,++tick,boss.InstanceId,boss.BNpcBaseId)==null,
        "duplicate Titan death");
    var exit=Duty("leave");
    Need((int)exit["returnTerritory"]! ==139 && (double)exit["x"]! ==382.58 &&
        (double)exit["y"]! ==25.278 && (double)exit["z"]! ==-138.997 && (double)exit["rot"]! ==0 &&
        host.Active==null && !Credit() && (string?)Duty("leave")["reason"]=="not-in-duty","Titan return");
    s=Reopen();
    Need(Seq()==255,"Titan clear persisted");
    No(s.QuestComplete(Op(),id,1006341,-1),"Titan wrong recipient");
    s=CheckedReport(s,trial,id,1006343,-1,"Titan report",resume);
    Need((resume==null?Fresh(job,plain,oldTable,true):resume()).GetQuestSnapshot(Op()).Completed.Contains(id),"Titan persisted");
    Console.WriteLine($"PASS Titan {job} {order} field={resume!=null || order=="agm"} candidate={boss.InstanceId}/{boss.BNpcBaseId} return=139");
}

void CheckCrystals(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    var s=Reopen();
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    int choice=Array.IndexOf(new[]{"agm","amg","gam"},order)+1;
    void Trade(int q,int npc,int reward)
    {
        No(s.QuestComplete(Op(),q,npc,reward),"before trade "+q);
        Yes(s.QuestHandOver(Op(),q,npc),"hand over "+q);
        s=CheckedReport(s,trial,q,npc,reward,"report "+q,resume);
    }
    RouteOffer(s,job,trial,66489,1006492,"airship offer",resume);
    s=CheckedReport(s,trial,66489,1006493,choice,"airship report",resume);
    RouteOffer(s,job,trial,66491,1006493,"student offer",resume);
    Trade(66491,1006495,choice);
    const int id=66492;
    RouteOffer(s,job,trial,id,1006495,"crystal offer",resume);
    foreach(var (seq,obj,site,item) in new[]{(1,2002327,4299848,2000742),(2,2002501,4335308,2000837)})
    {
        s=Reopen();
        var a=Active(id);
        Need(a.Seq==seq && a.Counters["UI8BH"]==1 && a.Counters.GetValueOrDefault("UI8BL")==2-seq,"crystal tools");
        No(s.QuestInteract(Op(),id,obj,site),"menu alone");
        No(s.QuestInteract(Op(),id,obj,site,eventItem:seq==1?2000837:2000742),"wrong tool");
        No(s.QuestInteract(Op(),id,obj,seq==1?4335308:4299848,eventItem:item),"wrong site");
        Yes(s.QuestInteract(Op(),id,obj,site,eventItem:item),"use tool");
        No(s.QuestInteract(Op(),id,obj,site,eventItem:item),"duplicate use");
    }
    Need(Active(id).Seq==3 && Active(id).Counters["UI8BH"]==1,"one heavy jar");
    No(s.QuestTalk(Op(),id,1006495),"jar required");
    Yes(s.QuestHandOver(Op(),id,1006495),"show jar");
    s=Reopen();
    Need(Active(id).Seq==255 && Active(id).Counters["UI8BH"]==1,"keep jar");
    Trade(id,1006493,choice);
    RouteOffer(s,job,trial,66495,1006493,"Aleport",resume);
    Trade(66495,1006497,choice);
    if(resume==null) RouteLevel(s,job,42);
    void Survey(int q,int npc,int[] actors)
    {
        RouteOffer(s,job,trial,q,npc,"survey "+q,resume);
        int n=0;
        foreach(char key in order)
        {
            int actor=actors["agm".IndexOf(key)];
            Yes(s.QuestTalk(Op(),q,actor),"ask "+actor);
            No(s.QuestTalk(Op(),q,actor),"duplicate "+actor);
            if(++n==1) s=Reopen();
            Need(Active(q).Seq==(n==3?255:1),"distinct interviews "+q);
        }
        s=CheckedReport(s,trial,q,npc,-1,"survey report "+q,resume);
    }
    Survey(66496,1006497,[1006498,1006499,1006500]);
    RouteOffer(s,job,trial,66497,1006497,"ghost offer",resume);
    Yes(s.QuestTalk(Op(),66497,1006502),"keeper");
    Yes(s.QuestTalk(Op(),66497,1006497),"recipient");
    Need(Active(66497).Counters["UI8BH"]==1,"keeper feather");
    Yes(s.QuestHandOver(Op(),66497,1006501),"exchange");
    Trade(66497,1006497,-1);
    RouteOffer(s,job,trial,66498,1006497,"ferry offer",resume);
    Yes(s.QuestTalk(Op(),66498,1007640),"ferry");
    Yes(s.QuestTalk(Op(),66498,1007540),"island");
    Trade(66498,1006503,-1);
    Survey(66499,1006503,[1006506,1007639,1006505]);
    var done=Reopen(true).GetQuestSnapshot(Op()).Completed;
    Need(new[]{66489,66491,66492,66495,66496,66497,66498,66499}.All(done.Contains),"crystal chain saved");
    if(resume!=null) Console.WriteLine($"PASS crystals {job} {order} tools=2 surveys=2 through=66499");
}

// Geometry replay only. Use one directed graph for the detour around the second arena.
// Carry forward the mover result, including on descents. Never snap to a waypoint.
static void WalkCastrum(Reimagined.Combat.TerritoryCollision terrain,System.Numerics.Vector3[] stops)
{
    var graph=Reimagined.Geometry.PcbDerivedWalkGraph.Flood(terrain.Mover,
        stops.Select(p=>p+System.Numerics.Vector3.UnitY*.5f).ToArray(),out var starts,maxRadius:145,workers:4);
    var path=new List<int>();
    var feet=stops[0];
    for(int leg=1;leg<stops.Length;leg++)
    {
        if(!graph.TryFindPath(starts[leg-1],starts[leg],new(),path,graph.NodeCount))
            throw new InvalidDataException($"Castrum route missing at leg {leg}");
        foreach(var n in path)
        {
            var dest=graph.NodePosition(n);
            for(int j=0;j<25;j++)
            {
                var delta=dest-feet;
                delta.Y=0;
                var length=delta.Length();
                if(length<.005f) break;
                feet=terrain.Mover.Move(feet,delta*(Math.Min(length,.05f)/length)).Position;
            }
            for(int k=0;k<30 && feet.Y>dest.Y+.01f;k++)
                feet=terrain.Mover.Settle(feet,.05f).Position;
            if(System.Numerics.Vector3.Distance(feet,dest)>.15f)
                throw new InvalidDataException($"Castrum blocked at {feet}, expected {dest}");
        }
        if(System.Numerics.Vector3.Distance(feet,stops[leg])>.5f)
            throw new InvalidDataException($"Castrum missed endpoint {leg}");
        Console.WriteLine($"IC15 walk leg={leg} nodes={path.Count} end={feet}");
    }
}

void FightTrial(RunService s,string job,DutySession run,int content,HashSet<long> held,Action<long,int,int> recordKill,bool continuousDungeon=false)
{
    var territoryId=run.Duty.Territory;
    var entrance=run.Duty.Entrance!;
    var earlyDungeon=territoryId is 1036 or 1037 or 1038 or 1039 or 1045 || (continuousDungeon && territoryId is 1040 or 1041 or 1042 or 1046 or 1047);
    var hp=earlyDungeon?JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/level-health.json")))!["maxHp"]!:null;
    int Health(string jobKey,int level)=>hp![jobKey]!.AsArray() is {} levels?(int)levels[Math.Clamp(level,1,levels.Count)-1]!:1000;
    var nonce=content==20003 && continuousDungeon?"wind-test-"+Op().Id:content==11 && continuousDungeon?"vigil-test-"+Op().Id:content==20002 && continuousDungeon?"titan-test-"+Op().Id:content==8 && continuousDungeon?"bray-test-"+Op().Id:content==6?"manor-test-"+Op().Id:content==15?"castrum-test":"praet-test";
    long clock=3;
    // Stage at each arena with the same encounter roster as the opt-in host.
    // No encounter order, navigation or native director completion is inferred.
    const string actor="test-character";
    Career Fighter()=>s.GetCharacter("test-owner",actor).Career;
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    var world=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        id=>id==territoryId?Path.Combine(root,"data/original-client/spawns/encounters/"+territoryId+".json"):null)
        {ClientLoadingHold=false,NonceSource=()=>nonce,AutoAttacks=true,CompanionFormation=earlyDungeon,CompanionOpenOnPlayerCast=earlyDungeon,
         EngageSameGround=earlyDungeon,SpecRotations=earlyDungeon,OriginalCastMovement=earlyDungeon,NaturalRegen=earlyDungeon,LevelHealth=earlyDungeon?Health:null};
    var spawns=world.Territories[territoryId].Spawns;
    var targets=run.Duty.Bosses.Where(b=>!earlyDungeon || b.Role=="final").Select(b=>(b.RequiredSpawn!.Value.Instance,b.BNpcNameId,b.RequiredSpawn.Value.Base)).ToArray();
    foreach(var (site,nameId,baseId) in targets)
        Need(spawns.Count(x=>x.InstanceId==site && x.BNpcNameId==nameId && x.BNpcBaseId==baseId)==1,"Duty missing "+site);
    world.HeldPlacements[territoryId]=held;
    world.InstanceFinalBosses[territoryId]=run.Duty.Bosses.Where(x=>x.Role=="final").Select(x=>x.BNpcNameId).ToHashSet();
    world.LevelSync[territoryId]=run.Duty.LevelSync;
    Need(world.ArriveByClient(Fighter(),territoryId,new((float)entrance[0],(float)entrance[1],(float)entrance[2]),0,++clock,deferDutyParty:true),"Duty field arrival");
    var allies=string.Join(",",DutyHost.FillParty(run.Party,job).Where(x=>!x.Slot.Player).Select(x=>x.Job));
    var living=world.LivingMonsters(actor);
    Need(living.Count==spawns.Count(x=>!held.Contains(x.InstanceId)) && targets.All(t=>living.Any(x=>x.InstanceId==t.Instance)!=held.Contains(t.Instance)),"Duty full roster");
    if(territoryId is 1040 or 1042 or 1045 or 1046 or 1047)
        Need(living.Count(x=>x.BNpcNameId==targets.Single().BNpcNameId)==1,"one active trial boss");
    Console.WriteLine($"IC{content} {job} allies={allies} active={living.Count}");
    var from=new System.Numerics.Vector3((float)entrance[0],(float)entrance[1],(float)entrance[2]);
    Need(world.Command(Fighter(),Op(),"territory-companions",JsonSerializer.SerializeToElement(
        new {enabled=true,jobs=allies}),clock,out _) && world.PartyAlive(actor).Members==4,"Duty party world");
    var actual=world.View(Fighter(),clock)!.Companions.Select(x=>x.JobId).Order().ToArray();
    Need(actual.SequenceEqual(allies.Split(',').Order()),"Duty party mismatch "+string.Join(",",actual));
    Console.WriteLine($"IC{content} actual party {job} {string.Join(",",actual)}");
    if(territoryId==1036)
    {
        SastashaWalk.Check(world,Fighter(),ref clock);
        Need(!world.LivingMonsters(actor).Any(m=>m.InstanceId==3978771) &&
            world.ReleasePlacements(actor,[3978771],++clock)==1,"Sastasha staged final release");
    }
    var stops=targets.Select(t=>spawns.Single(x=>x.InstanceId==t.Item1).Home).Prepend(from).ToArray();
    if(territoryId==1043) Need(Math.Abs(stops[^1].Y-72)<.01,"Duty final must be on the remake floor");
    if(territoryId==1043 && job=="GLA" && Environment.GetEnvironmentVariable("ARR_CAS_WALK")=="1")
        WalkCastrum(manorMaps.FieldMaps[territoryId].Collision,stops);
    foreach(var (site,nameId,baseId) in targets)
    {
        var mob=spawns.Single(x=>x.InstanceId==site);

        world.Relocate(actor,mob.Home,0,++clock);
        world.Tick(++clock);
        Need(world.Command(Fighter(),Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),clock,out _),"Duty engage");
        long deadline=clock+60*180;
        while(clock<deadline && world.DutyWipes.Count==0)
        {
            world.Tick(++clock);
            if(clock%30==0 && !world.LivingMonsters(actor).Any(x=>x.InstanceId==site)) break;
        }
        if(territoryId==1036)
        {
            var snapshot4=world.View(Fighter(),clock)!;
            Console.WriteLine($"Sastasha party {snapshot4.Self.Health} {string.Join(",",snapshot4.Companions.Select(c=>$"{c.JobId} {c.Health} {c.X} {c.Z}"))} fight={snapshot4.InCombat} foe={snapshot4.Monsters.FirstOrDefault(m=>m.Id==mob.Id)} failures={string.Join(",",world.EngageFailures.TakeLast(2))}");
        }
        Need(world.View(Fighter(),clock)!.RecentKills.Any(k=>k.MonsterId==mob.Id && k.BNpcNameId==nameId && k.TerritoryId==territoryId),
            $"Duty kill missing {site} wipes={world.DutyWipes.Count} tick={clock}");
        if (site==4305689)
        {
            Need(run.ExpectedUltima(nameId,site,baseId) && world.OpenUltimaRoom(actor,++clock) &&
                !world.OpenUltimaRoom(actor,clock),"second arena opens once");
            var checkpoint=world.UltimaCheckpoint(actor)!.Value;
            var who=world.View(Fighter(),clock)!.Self;
            Need(Math.Abs(who.X-checkpoint.X)<.01 && Math.Abs(who.Y-checkpoint.Y)<.01 &&
                Math.Abs(who.Z-checkpoint.Z)<.01 && world.LivingMonsters(actor).Single().InstanceId==4305719,"second arena arrival");
        }
        if(earlyDungeon)
        {
            var dead=world.DefeatedSpawn(actor,mob.Id) ?? throw new InvalidDataException("missing field death");
            recordKill(dead.InstanceId,dead.BNpcNameId,dead.BNpcBaseId);
        }
        else recordKill(mob.InstanceId,mob.BNpcNameId,mob.BNpcBaseId);
        Console.WriteLine($"IC{content} isolated party defeat {site}/{baseId}/{nameId} tick={clock}");
    }
    world.Leave(actor,"probe-exit",++clock,new TownLocation(run.Launch.Territory,run.Launch.X,run.Launch.Y,run.Launch.Z,run.Launch.Rot));

}

void CheckUniform(string job,string order,QuestCatalog trial,IReadOnlyDictionary<int,QuestBattleInstanceDef> table)
{
    const int salute=66538,uniform=69407,giver=1006552,smith=1006988;
    var s=Fresh(job,trial,oldTable,true);
    s.AttachQuestRange(companyRanges);
    var pos=new System.Numerics.Vector3(-502.741f,-2.016f,-470.709f);
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    No(s.QuestAccept(Op(),uniform,giver),"salute first");
    Yes(s.QuestAccept(Op(),salute,1006531),"salute offer");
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
        s=Fresh(job,trial,oldTable,true);
        Need(Active(salute).Counters["UI8AL"]==++i,"salute retained");
    }
    No(s.QuestInteract(Op(),salute,2002546,4325071),"hidden patrol");
    Yes(s.QuestInteract(Op(),salute,2002238,4300142),"observe salute");
    Yes(s.QuestComplete(Op(),salute,1006531,-1),"salute report");
    Yes(s.QuestAccept(Op(),uniform,giver),"uniform offer");
    No(s.QuestHandOver(Op(),uniform,giver),"missing gear");
    Need(!s.QuestKill(Op(),57).Any(x=>x.Quest==uniform),"patrol cannot drop gear");
    foreach(char ch in order) s.QuestKill(Op(),1811+"agm".IndexOf(ch));
    Need(Active(uniform).Seq==1 && Active(uniform).Counters["UI8BL"]==3 && Active(uniform).Counters["UI8CH"]==0,"three coats");
    foreach(int mob in new[]{1809,1810,1809}) s.QuestKill(Op(),mob);
    Need(Active(uniform).Seq==2,"three helmets");
    No(s.QuestHandOver(Op(),uniform,smith),"inspection first");
    Yes(s.QuestHandOver(Op(),uniform,giver),"inspection");
    Yes(s.QuestHandOver(Op(),uniform,smith),"repair");
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestComplete(Op(),uniform,giver,-1),"trade before reward");
    Yes(s.QuestHandOver(Op(),uniform,giver),"return repaired pair");
    var result=s.QuestComplete(Op(),uniform,giver,-1);
    Yes(result,"uniform report");
    Need(result.Reward!.Items.Select(x=>x.ItemId).Order().SequenceEqual([6223,6224]),"uniform reward pair");
    No(s.QuestComplete(Op(),uniform,giver,-1),"no duplicate pair");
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
    RouteLevel(s,job,46);
    Yes(s.QuestAccept(Op(),patrol,1006531),"patrol offer");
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
    s=Fresh(job,trial,oldTable,true);
    var gear=s.GetInventorySnapshot(Op()).Slots.Where(x=>x.Container==1000).ToDictionary(x=>x.Slot,x=>x.ItemId);
    Need(gear.GetValueOrDefault(2)==6223 && gear.GetValueOrDefault(3)==6224,"uniform persisted");
    No(s.QuestTalk(Op(),patrol,centurion),"talk cannot replace salute");
    No(s.QuestEmote(Op(),patrol,1006531,59),"wrong salute target");
    No(s.QuestEmote(Op(),patrol,centurion,11),"wrong salute gesture");
    Need(Active(patrol).Seq==1,"salute pending");
    Yes(s.QuestEmote(Op(),patrol,centurion,59),"imperial salute");
    No(s.QuestEmote(Op(),patrol,centurion,59),"duplicate salute");
    s=Fresh(job,trial,oldTable,true);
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
    var battle=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==308 && def.HostTerritoryId==156 && def.Cfc==357 && def.LevelSync==50 &&
                def.PromptScene==12 && story.Enemies.Count()==9 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,3}),"QB63 adapted waves");
            return (null,new QuestBattleSpot(156,-169.839,14.135,-609.446,0.5));
        }
    };
    var st=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=battle};
    No(s.QuestComplete(Op(),patrol,1006555,-1),"QB63 early reward");
    No(st.BattleCheck(patrol,63,1006553,2002329,4302067),"QB63 stray actor");
    No(st.BattleEnter(patrol,63,0,2002329,4302067),"QB63 no item");
    Yes(st.BattleCheck(patrol,63,0,2002329,4302067),"QB63 check");
    Need(battle.TakePendingEnter()==null,"QB63 check only");
    foreach(string outcome in new[]{"lost","abandoned","timeout","won"})
    {
        Yes(st.BattleEnter(patrol,63,0,2002329,4302067,2000771),"QB63 enter");
        Need(Active(patrol).Seq==2 && battle.TakePendingEnter()!=null,"QB63 pending");
        No(st.BattleEnter(patrol,63,0,2002329,4302067,2000771),"QB63 busy");
        var battleResult=battle.Result(outcome)!.Value;
        Need(battleResult.Quest.Count==(outcome=="won"?1:0) && battleResult.Quest.All(x=>x.Accepted),"QB63 outcome");
        Need(battle.Result("won")==null && battle.Return()!=null && Active(patrol).Seq==(outcome=="won"?255:2),"QB63 retry");
    }
    s=Fresh(job,trial,oldTable,true);
    Need(Active(patrol).Seq==255,"QB63 victory persisted");
    No(s.QuestComplete(Op(),patrol,1006531,-1),"QB63 wrong report");
    Yes(s.QuestComplete(Op(),patrol,1006555,-1),"QB63 report");
    No(s.QuestComplete(Op(),patrol,1006555,-1),"QB63 duplicate report");
    var done=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed;
    Need(done.Contains(66537) && done.Contains(uniform) && done.Contains(patrol),"patrol saved");
    const int core=66541, mechanic=1006557;
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestAccept(Op(),core,1006530),"guide cannot issue core");
    Yes(s.QuestAccept(Op(),core,1006555),"core offer");
    No(s.QuestHandOver(Op(),core,mechanic),"early core");
    Yes(s.QuestTalk(Op(),core,mechanic),"core request");
    Need(Active(core).Seq==2 && Active(core).Counters.GetValueOrDefault("UI8BH")==0,"no core before guild");
    Yes(s.QuestTalk(Op(),core,1004093),"guild supplies core");
    s=Fresh(job,trial,oldTable,true);
    Need(Active(core).Seq==3 && Active(core).Counters.GetValueOrDefault("UI8BH")==1,"core retained");
    No(s.QuestTalk(Op(),core,mechanic),"core requires trade");
    No(s.QuestHandOver(Op(),core,1006530),"wrong recipient");
    Yes(s.QuestHandOver(Op(),core,mechanic),"deliver core");
    No(s.QuestHandOver(Op(),core,mechanic),"duplicate core");
    s=Fresh(job,trial,oldTable,true);
    Need(Active(core).Seq==4 && Active(core).Counters.GetValueOrDefault("UI8BH")==0,"core delivered once");
    s.AttachTravel(rideCatalog);
    s.AttachQuestRange(companyRanges);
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
    s=Fresh(job,trial,oldTable,true);
    Yes(s.QuestTalk(Op(),core,1006559),"ride report");
    No(s.QuestEmote(Op(),core,1006559,41),"welcome target");
    No(s.QuestEmote(Op(),core,1006561,59),"wrong gesture on armor");
    Yes(s.QuestEmote(Op(),core,1006561,41),"welcome armor");
    Need(Active(core).Seq==10,"before QB64");
    var defense=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==309 && def.HostTerritoryId==156 && def.Cfc==358 && def.LevelSync==50 &&
                def.PromptScene==44 && story.Enemies.Count()==4 && story.Enemies.Select(x=>x.Wave).Distinct().Count()==1,"QB64 adapted wave");
            return (null,new QuestBattleSpot(156,-60.117,3.081,-641.34,0.5));
        }
    };
    var host64=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=defense};
    No(s.QuestTalk(Op(),core,1006560),"QB64 no talk bypass");
    No(s.QuestComplete(Op(),core,1006555,-1),"QB64 early report");
    No(host64.BattleEnter(core,64,1006559,0,0),"QB64 wrong actor");
    No(host64.BattleEnter(core,63,1006560,0,0),"QB64 wrong battle");
    Yes(host64.BattleCheck(core,64,1006560,0,0),"QB64 check");
    Need(defense.TakePendingEnter()==null,"QB64 check only");
    foreach(string outcome in new[]{"lost","abandoned","timeout","won"})
    {
        Yes(host64.BattleEnter(core,64,1006560,0,0),"QB64 enter");
        Need(Active(core).Seq==10 && defense.TakePendingEnter()!=null,"QB64 pending");
        var award=defense.Result(outcome)!.Value;
        Need(award.Quest.Count==(outcome=="won"?1:0) && award.Quest.All(x=>x.Accepted),"QB64 outcome");
        Need(defense.Result("won")==null && defense.Return()!=null && Active(core).Seq==(outcome=="won"?255:10),"QB64 retry");
    }
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestComplete(Op(),core,1006530,-1),"QB64 guide cannot reward");
    Yes(s.QuestComplete(Op(),core,1006555,-1),"QB64 report");
    No(s.QuestComplete(Op(),core,1006555,-1),"QB64 duplicate report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(core),"QB64 persisted");
    const int escape=66057, officer=1007611, biggs=1006562, cid=1007537;
    Yes(s.QuestAccept(Op(),escape,1006555),"escape offer");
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
        s=Fresh(job,trial,oldTable,true);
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
    s=Fresh(job,trial,oldTable,true);
    Need(Active(escape).Seq==4 && Active(escape).Counters.GetValueOrDefault("UI8BH")==1,"key persisted");
    No(s.QuestHandOver(Op(),escape,cid),"wrong key recipient");
    No(s.QuestTalk(Op(),escape,biggs),"key requires trade");
    Yes(s.QuestHandOver(Op(),escape,biggs),"deliver key");
    No(s.QuestHandOver(Op(),escape,biggs),"duplicate key");
    s=Fresh(job,trial,oldTable,true);
    Need(Active(escape).Seq==5 && Active(escape).Counters.GetValueOrDefault("UI8BH")==0,"key spent");
    const int tower=2002376, door=4305420, minfilia=1006573;
    var siege=new QuestBattleInstanceHost(table,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==305 && def.HostTerritoryId==156 && def.Cfc==352 && def.LevelSync==50 &&
                def.PromptScene==35 && story.Enemies.Count()==21 &&
                story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,15}),"QB65 adapted waves");
            return (null,new QuestBattleSpot(335,-427.737,-0.763,-273.819,0.5));
        }
    };
    var host65=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=siege};
    No(s.QuestInteract(Op(),escape,tower,door),"tower cannot bypass battle");
    No(s.QuestRoomArrival(Op(),escape,130),"tower no early arrival");
    No(host65.BattleEnter(escape,65,1006531,0,0),"tower wrong actor");
    No(host65.BattleEnter(escape,65,0,tower,door+1),"tower wrong placement");
    No(host65.BattleEnter(escape,64,0,tower,door),"tower wrong battle");
    Yes(host65.BattleCheck(escape,65,0,tower,door),"QB65 check");
    Need(siege.TakePendingEnter()==null,"QB65 check only");
    foreach(string outcome in new[]{"lost","abandoned","timeout","won"})
    {
        Yes(host65.BattleEnter(escape,65,0,tower,door),"QB65 enter");
        Need(Active(escape).Seq==5 && siege.TakePendingEnter()!=null,"QB65 pending");
        var award=siege.Result(outcome)!.Value;
        Need(award.Quest.Count==(outcome=="won"?1:0) && award.Quest.All(x=>x.Accepted),"QB65 outcome");
        Need(siege.Result("won")==null && siege.Return()!=null && Active(escape).Seq==(outcome=="won"?6:5),"QB65 retry");
    }
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestComplete(Op(),escape,minfilia,-1),"arrival before report");
    No(s.QuestRoomArrival(Op(),escape,335),"no report at tower");
    Yes(s.QuestRoomArrival(Op(),escape,130),"airship landing");
    No(s.QuestRoomArrival(Op(),escape,130),"landing once");
    No(s.QuestComplete(Op(),escape,cid,-1),"wrong report");
    const int council=66058,usher=1001821,sandsLeader=1006690;
    No(s.QuestAccept(Op(),council,minfilia),"council before escape report");
    Yes(s.QuestComplete(Op(),escape,minfilia,-1),"escape report");
    No(s.QuestComplete(Op(),escape,minfilia,-1),"escape duplicate");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(escape),"escape saved");
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestAccept(Op(),council,sandsLeader),"wrong Minfilia");
    Yes(s.QuestAccept(Op(),council,minfilia),"council accepted");
    No(s.QuestComplete(Op(),council,sandsLeader,-1),"meeting pending");
    No(s.QuestTalk(Op(),council,minfilia),"wrong usher");
    Yes(s.QuestTalk(Op(),council,usher),"meeting");
    s=Fresh(job,trial,oldTable,true);
    Need(Active(council).Seq==255,"meeting persisted");
    No(s.QuestComplete(Op(),council,minfilia,-1),"old Minfilia");
    Yes(s.QuestComplete(Op(),council,sandsLeader,-1),"council report");
    No(s.QuestComplete(Op(),council,sandsLeader,-1),"duplicate council report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(council),"council saved");
    const int west=70057,liaison=1006578,adalbert=1006633;
    s=Fresh(job,trial,oldTable,true);
    RouteLevel(s,job,49);
    No(s.QuestAccept(Op(),west,minfilia),"west wrong Minfilia");
    Yes(s.QuestAccept(Op(),west,sandsLeader),"west accept");
    No(s.QuestTalk(Op(),west,adalbert),"west briefing required");
    Yes(s.QuestTalk(Op(),west,liaison),"west briefing");
    var early=Op();
    Need(s.ReplayCastrum5060(early,CastrumChecks.Trace(early)).Reason=="wrong-stage" &&
        Active(west).Seq==2,"west no complete trace at seq2");
    Yes(s.QuestTalk(Op(),west,adalbert),"west approach");
    No(s.QuestInteract(Op(),west,2002252,4301817),"west no click victory");
    No(s.QuestRoomArrival(Op(),west,140),"west premature landing");
    No(s.QuestBattleResult(Op(),west,865,true),"west CFC is not content");
    string westAttempt=job+"-"+order;
    No(s.QuestBattleResult(Op(),west,5060,true),"west raw win refused");
    void RejectWest(string reason, Func<CastrumPhaseRules.Observation[],CastrumPhaseRules.Observation[]> change)
    {
        var op=Op();
        var rejected=s.ReplayCastrum5060(op,change(CastrumChecks.Trace(op)));
        Need(!rejected.Accepted && rejected.Reason==reason && Active(west).Seq==3,
            $"west expected {reason}, got {rejected.Reason}");
    }
    RejectWest("invalid-observation",t=>{t[1]=t[1] with {Attempt="other"};return t;});
    RejectWest("invalid-observation",t=>{t[1]=t[1] with {Content=865};return t;});
    RejectWest("invalid-sequence",t=>{t[2]=t[1];return t;});
    RejectWest("invalid-observation",t=>{t[2]=t[2] with {Add=t[1].Add};return t;});
    RejectWest("unfinished",t=>t[..^1]);
    RejectWest("events-after-end",t=>[..t,t[^1] with {Serial=t.Length+1}]);
    RejectWest("battle-lost",t=>{t[^1]=t[^1] with {Alive=false};return t;});
    s=Fresh(job,trial,oldTable,true);
    Need(Active(west).Seq==3,"west retry persisted");
    var westOp=Op();
    var trace=CastrumChecks.Trace(westOp);
    Yes(s.ReplayCastrum5060(westOp,trace),"west offline phase result");
    var repeated=Op();
    No(s.ReplayCastrum5060(repeated,CastrumChecks.Trace(repeated)),"west already advanced");
    Console.WriteLine($"PASS IC5060 phase replay {westAttempt} failure and retry");
    No(s.QuestBattleResult(Op(),west,5060,true),"west duplicate result");
    s=Fresh(job,trial,oldTable,true);
    Need(Active(west).Seq==4,"west landing persisted");
    Yes(s.ReplayCastrum5060(westOp,trace),"west same receipt after reload");
    try
    {
        s.ReplayCastrum5060(westOp,CastrumChecks.Trace(westOp,false));
        throw new InvalidDataException("west accepted altered receipt");
    }
    catch(RuleException e) when(e.Code=="operation-conflict") {}
    Need(Active(west).Seq==4,"west replay did not advance landing");
    Console.WriteLine($"PASS IC5060 receipt {westAttempt} persisted replay and conflict");
    No(s.QuestComplete(Op(),west,liaison,-1),"west return required");
    No(s.QuestRoomArrival(Op(),west,1049),"west still in arena");
    Yes(s.QuestRoomArrival(Op(),west,140),"west return");
    No(s.QuestRoomArrival(Op(),west,140),"west duplicate return");
    No(s.QuestComplete(Op(),west,adalbert,-1),"west wrong recipient");
    No(s.QuestComplete(Op(),west,liaison,-1),"west needs reward choice");
    No(s.QuestComplete(Op(),west,liaison,4),"west reward out of bounds");
    var westChoice=("agm".IndexOf(order[0])+(job=="GLA"?0:1))%4;
    Yes(s.QuestComplete(Op(),west,liaison,westChoice),"west report");
    No(s.QuestComplete(Op(),west,liaison,westChoice),"west duplicate reward");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(west),"west saved");
    const int road=66573,morale=69408,contact=1006638,leader=1006647,reporter=1006646;
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestAccept(Op(),morale,contact),"road still pending");
    Yes(s.QuestAccept(Op(),road,liaison),"road offer");
    No(s.QuestComplete(Op(),road,liaison,-1),"road wrong contact");
    Yes(s.QuestComplete(Op(),road,contact,-1),"road to northern Thanalan");
    Yes(s.QuestAccept(Op(),morale,contact),"morale offer");
    No(s.QuestEmote(Op(),morale,1006648,30),"no morale before orders");
    Yes(s.QuestTalk(Op(),morale,leader),"morale briefing");
    No(s.QuestEmote(Op(),morale,leader,30),"morale wrong target");
    int encouraged=0;
    foreach(char letter in order)
    {
        int soldier=1006648+"agm".IndexOf(letter);
        No(s.QuestTalk(Op(),morale,soldier),"talk cannot encourage");
        No(s.QuestEmote(Op(),morale,soldier,59),"salute cannot encourage");
        Yes(s.QuestEmote(Op(),morale,soldier,30),"encourage");
        s=Fresh(job,trial,oldTable,true);
        No(s.QuestEmote(Op(),morale,soldier,30),"no repeated encouragement");
        if (++encouraged<3)
            Need(Active(morale).Seq==2 && Active(morale).Counters.GetValueOrDefault("UI8AL")==encouraged,"morale persisted count");
    }
    Need(Active(morale).Seq==255,"morale report ready");
    No(s.QuestComplete(Op(),morale,reporter,-1),"morale reward required");
    Yes(s.QuestComplete(Op(),morale,reporter,westChoice),"morale reward");
    No(s.QuestComplete(Op(),morale,reporter,westChoice),"morale duplicate");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(morale),"morale saved");
    const int fort=69409,raubahn=1006657;
    s=Fresh(job,trial,oldTable,true);
    RouteLevel(s,job,50);
    Yes(s.QuestAccept(Op(),fort,reporter),"Castrum offer");
    bool FortOpen()=>DutyHost.UnlockQuests(s.GetQuestSnapshot(Op())).Contains(fort);
    var castrum=new DutyHost(castrumCatalog,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,job=="GLA"?"tank":"damage",snap.Level,DutyHost.UnlockQuests(snap).ToList(),(147,-294.79,88,-225.148,0.0));
    });
    long clock15=0;
    JsonNode FortOp(string op)=>JsonSerializer.SerializeToNode(castrum.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=15},++clock15))!;
    Need(!FortOpen() && (string?)FortOp("register")["reason"]=="duty-locked","Castrum locked before briefing");
    No(s.QuestDutyCleared(Op(),15),"Castrum no early advance");
    Yes(s.QuestTalk(Op(),fort,raubahn),"Castrum briefing");
    Need(FortOpen() && Active(fort).Seq==2,"Castrum unlocked");
    No(s.QuestTalk(Op(),fort,raubahn),"Castrum no reminder clear");
    No(s.QuestDutyCleared(Op(),16),"Castrum wrong duty");
    Need((string?)FortOp("register")["action"]=="ready" && (int)FortOp("commence")["territory"]! ==1043 &&
        (int)FortOp("abandon")["returnTerritory"]! ==147 && Active(fort).Seq==2,"Castrum abandon");
    Need((string?)FortOp("register")["action"]=="ready","Castrum retry");
    var fortSession=castrum.Active!;
    int serial15=fortSession.Instance;
    var party15=fortSession.Party;
    var fortHost=new QuestHost(s,_=>Op(),_=>{});
    bool FortCredit()=> (bool)JsonSerializer.SerializeToNode(fortHost.OnDutyAward(15,fortSession))!["accepted"]!;
    Need(!fortSession.DirectorCleared(serial15,1043,15) && !FortCredit(),"Castrum must enter");
    Need((string?)FortOp("commence")["action"]=="enter" && party15.Count==4 && party15.Count(x=>x.Player)==1,"Castrum party");
    Need(fortSession.BossDown(2118,4302710,1438)=="castrum-result-required" &&
        fortSession.BossDown(2118,4249676,2027)=="castrum-result-required" &&
        fortSession.BossDown(2118,4302710,14542)=="castrum-result-required" &&
        fortSession.BossesDown.Count==0 && !FortCredit(),"Castrum ambiguous deaths");
    Need(!fortSession.DirectorCleared(serial15+1,1043,15) && !fortSession.DirectorCleared(serial15,1044,15) &&
        !fortSession.DirectorCleared(serial15,1043,16) && !FortCredit(),"Castrum foreign result");
    Need(!(bool)JsonSerializer.SerializeToNode(fortHost.Handle(new JsonObject
        {["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=15}))!["accepted"]!,"Castrum raw clear refused");
    No(s.QuestComplete(Op(),fort,raubahn,westChoice),"Castrum incomplete");
    int paid15=0;
    castrum.StoreClear=(_,_,_)=>paid15++;
    var raw15=JsonSerializer.SerializeToNode(castrum.Handle(new JsonObject
        {["type"]="duty-op",["op"]="event",["kind"]="boss-down",["bnpcName"]=2118},++clock15))!;
    Need((string?)raw15["reason"]=="castrum-placement-required" &&
        castrum.OnInstanceDefeat(1043,2118,false,clock15,4249676,2027)==null &&
        castrum.OnInstanceDefeat(1043,2118,false,clock15,4302710,14542)==null &&
        castrum.OnInstanceDefeat(1044,557,false,clock15,4248226,1882)==null &&
        castrum.OnInstanceDefeat(1043,557,true,clock15,4248226,1882)==null && fortSession.BossesDown.Count==0,"Castrum invalid events");
    void Record15(long site,int nameId,int baseId)
    {
        var msg=JsonSerializer.SerializeToNode(castrum.OnInstanceDefeat(1043,nameId,false,++clock15,site,baseId))!;
        bool done15=fortSession.BossesDown.Count==3;
        Need((string?)msg["action"]==(done15?"award":"state") &&
            castrum.OnInstanceDefeat(1043,nameId,false,clock15,site,baseId)==null &&
            paid15==(done15?1:0) && (done15 || (!FortCredit() && Active(fort).Seq==2)),"Castrum field result");
    }
    if(order=="agm") FightTrial(s,job,fortSession,15,[DutyCatalog.CastrumAlternate],Record15);
    else foreach(var key15 in order)
    {
        var target15=fortSession.Duty.Bosses["agm".IndexOf(key15)];
        var spawn15=target15.RequiredSpawn!.Value;
        Record15(spawn15.Instance,target15.BNpcNameId,spawn15.Base);
    }
    Need(paid15==1 && !fortSession.DirectorCleared(serial15,1043,15) &&
        FortCredit() && !FortCredit() && Active(fort).Seq==255,"Castrum three unique deaths clear once");
    Need((int)FortOp("leave")["returnTerritory"]! ==147 && castrum.Active==null && !FortCredit(),"Castrum exit");
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestComplete(Op(),fort,reporter,westChoice),"Castrum wrong recipient");
    No(s.QuestComplete(Op(),fort,raubahn,-1),"Castrum choose reward");
    Yes(s.QuestComplete(Op(),fort,raubahn,westChoice),"Castrum report");
    No(s.QuestComplete(Op(),fort,raubahn,westChoice),"Castrum duplicate report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(fort),"Castrum persisted");
    const int last=70058,pilot=1006668,shadow=1039201,finalLeader=1006692;
    s=Fresh(job,trial,oldTable,true);
    Yes(s.QuestAccept(Op(),last,raubahn),"final offer");
    bool PraetoriumOpen()=>DutyHost.UnlockQuests(s.GetQuestSnapshot(Op())).Contains(last);
    bool UltimaOpen()=>DutyHost.UltimaUnlocked(s.GetQuestSnapshot(Op()));
    Need(!PraetoriumOpen() && !UltimaOpen(),"no early unlock");
    No(s.QuestDutyCleared(Op(),16),"briefing first");
    Yes(s.QuestTalk(Op(),last,pilot),"airship briefing");
    Need(PraetoriumOpen() && !UltimaOpen(),"only Praetorium");
    foreach(var (seq,cfc,zone,ic,minutes) in new[]{(2,16,1044,86,120),(4,830,1048,20082,60)})
    {
        var duty=praetorium.Duties[cfc];
        int launch=cfc==16?147:1053;
        var finaleHost=new DutyHost(praetorium,s,_=>Op(),_=>{},()=>
            (job,job=="GLA"?"tank":"damage",50,DutyHost.UnlockQuests(s.GetQuestSnapshot(Op())).ToList(),(launch,-115.185,47.372,28.674,0.0)));
        finaleHost.FinaleLanding=(stage,code,src)=>{
            if(manorMaps.FinaleReturn(stage,code,src) is not {} landing) return null;
            var p=landing.Pop.Position;
            return (landing.Territory,p.X,p.Y,p.Z,landing.Pop.Facing);
        };
        long clock16=0;
        JsonNode Op16(string op)=>JsonSerializer.SerializeToNode(finaleHost.Handle(new JsonObject
            {["type"]="duty-op",["op"]=op,["cfc"]=cfc},++clock16))!;
        Need((string?)Op16("register")["action"]=="ready" && (int)Op16("commence")["territory"]! ==zone &&
            (int)Op16("abandon")["returnTerritory"]! ==launch && Active(last).Seq==seq,"finale abandon "+cfc);
        Need((string?)Op16("register")["action"]=="ready" && (string?)Op16("commence")["action"]=="enter","finale retry "+cfc);
        var session=finaleHost.Active!;
        var handler=new QuestHost(s,_=>Op(),_=>{});
        bool Award(int id)=>(bool)JsonSerializer.SerializeToNode(handler.OnDutyAward(id,session))!["accepted"]!;
        int other=cfc==16?830:16;
        Need(Active(last).Seq==seq && session.Phase==DutyPhase.Entered && !Award(cfc),"entered without clear");
        No(s.QuestDutyCleared(Op(),other),"wrong duty order");
        No(s.QuestBattleResult(Op(),last,5061,true),"no solo skip");
        No(s.QuestRoomArrival(Op(),last,1053),"no early return");
        Need(!session.DirectorCleared(seq,zone,cfc) && !session.DirectorCleared(seq,zone+1,ic) &&
            !session.DirectorCleared(seq+1,zone,ic) && session.BossDown(1)=="director-result-required","wrong result");
        if(cfc==16)
        {
            Need(finaleHost.OnInstanceDefeat(zone,2134,false,clock16,4329522,1972)==null &&
                finaleHost.OnInstanceDefeat(zone,2136,false,clock16,4329501,410)==null &&
                finaleHost.OnInstanceDefeat(zone,2136,false,clock16,4312515,2032)==null &&
                finaleHost.OnInstanceDefeat(zone,2136,false,clock16,4305650,14453)==null &&
                finaleHost.OnInstanceDefeat(zone,2135,true,clock16,4305469,1437)==null &&
                finaleHost.OnInstanceDefeat(1048,2135,false,clock16,4305469,1437)==null,"Praetorium placement guards");
            void Record16(long site,int nameId,int baseId)
            {
                var msg=JsonSerializer.SerializeToNode(finaleHost.OnInstanceDefeat(zone,nameId,false,++clock16,site,baseId))!;
                Need((string?)msg["action"]==(session.BossesDown.Count==3?"award":"state") &&
                    finaleHost.OnInstanceDefeat(zone,nameId,false,clock16,site,baseId)==null,"Praetorium credit once");
                if(session.BossesDown.Count<3) Need(!Award(cfc),"no partial credit");
            }
            if(order=="agm") FightTrial(s,job,session,ic,DutyCatalog.PraetoriumHeld(),Record16);
            else foreach(var key in order)
            {
                var boss16=duty.Bosses["agm".IndexOf(key)];
                var loc=boss16.RequiredSpawn!.Value;
                Record16(loc.Instance,boss16.BNpcNameId,loc.Base);
            }
        }
        else
        {
            object? Hit(long site,int basis)=>finaleHost.OnInstanceDefeat(zone,2137,false,++clock16,site,basis);
            Need(!session.DirectorCleared(session.Instance,zone,ic) && Hit(4305719,1975)==null &&
                Hit(4305689,1975)==null && Hit(4305689,14592)==null &&
                finaleHost.OnInstanceDefeat(zone,2137,true,clock16,4305689,1974)==null &&
                finaleHost.OnInstanceDefeat(1044,2137,false,clock16,4305689,1974)==null,"Ultima wrong order");
            void Record830(long site,int nameId,int basis)
            {
                var answer=JsonSerializer.SerializeToNode(Hit(site,basis))!;
                Need(nameId==2137 && Hit(site,basis)==null,"Ultima credit once");
                if(site==4305689)
                    Need((string?)answer["action"]=="state" && session.UltimaSecondPhase && session.BossesDown.Count==0 &&
                        !session.DirectorCleared(session.Instance,zone,ic) && !Award(cfc),"Ultima no early award");
                else Need((string?)answer["action"]=="award" && session.BossesDown.SetEquals([2137]),"Ultima final award once");
            }
            if(order=="agm") FightTrial(s,job,session,ic,[4305719],Record830);
            else { Record830(4305689,2137,1974); Record830(4305719,2137,1975); }
        }
        Need(!Award(other) && Award(cfc) && !Award(cfc),"distinct duty result");
        Need((int)Op16("leave")["returnTerritory"]! ==1053,"finale return "+cfc);
        Need(!Award(cfc),"stale result");
        s=Fresh(job,trial,oldTable,true);
        Need(Active(last).Seq==seq+1 && UltimaOpen()==(seq==4),"return pending");
        No(s.QuestRoomArrival(Op(),last,zone),"not at staging");
        Yes(s.QuestRoomArrival(Op(),last,1053),"staging");
        No(s.QuestRoomArrival(Op(),last,1053),"no duplicate staging");
        Need(UltimaOpen(),"Ultima available after first return");
    }
    No(s.QuestTalk(Op(),last,shadow),"talk cannot win");
    No(s.QuestBattleResult(Op(),last,5060,true),"wrong solo");
    No(s.QuestBattleResult(Op(),last,5061,false),"solo retry");
    var soloHost=new QuestHost(s,_=>Op(),_=>{});
    Need(!(bool)JsonSerializer.SerializeToNode(soloHost.Handle(new JsonObject{["type"]="quest-op",
        ["op"]="battle-result",["questId"]=last,["questBattleId"]=5061,["won"]=true}))!["accepted"]!,"raw win refused");
    Need(Active(last).Seq==6,"must win");
    var trial5061=table[last] with {Enemies=[]};
    var roster5061=new Dictionary<int,QuestBattleInstanceDef>{{last,trial5061}};
    int source5061=1053;
    var arena5061=new QuestBattleInstanceHost(roster5061,trial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(job=="GLA"?"":"companions"))
    {
        DutyOn=()=>true, SourceTerritory=()=>source5061,
        EnterWorld=(_,_,_)=>throw new InvalidOperationException("no empty finale")
    };
    var entry5061=new StationTrial(StationTrial.Parse(null,"instance",""),trial,s,_=>Op(),_=>{}) {Instance=arena5061};
    string? Probe5061(int npc,int instance)=>entry5061.BattleCheck(last,5061,npc,0,instance).Reason;
    Need(Probe5061(1006669,9164247)=="wrong-finale-placement" && Probe5061(shadow,9164248)=="wrong-finale-placement","solo placement");
    source5061=1052;
    Need(Probe5061(shadow,9164247)=="wrong-finale-placement","solo wrong side");
    source5061=1053;
    roster5061[last]=trial5061 with {Cfc=830};
    Need(Probe5061(shadow,9164247)=="wrong-finale-content","solo wrong duty");
    roster5061[last]=trial5061;
    Need(Probe5061(shadow,9164247)=="quest-battle-enemies-unbound" &&
        entry5061.BattleEnter(last,5061,shadow,0,9164247).Reason=="quest-battle-enemies-unbound" &&
        arena5061.TakePendingEnter()==null && Active(last).Seq==6,"no unbound entry");
    if(order=="agm")
    {
        Need(table[last].Enemies is [{LevelRow:4305720,BNpcBaseId:1976,BNpcNameId:2143,Boss:true}],"legacy boss");
        var pop=manorMaps.Maps[1053].Pops[9163577];
        var start5061=pop.Position;
        roster5061[last]=table[last];
        var travel5061=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
            Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
        int attemptSeed=0;
        var fields5061=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel5061,
            skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[]){ClientLoadingHold=false,NonceSource=()=>"arr5061-"+job+"-"+attemptSeed++};
        fields5061.LevelSync[1052]=50;
        var launch=new TownLocation(1053,start5061.X,start5061.Y,start5061.Z,pop.Facing);
        const string who="test-character";
        long tick=1;
        arena5061.EnterWorld=(def,story,companions)=>{
            Need(!companions && def.TerritoryTypeId==1052,"solo only");
            fields5061.StartQuestBattleInstance(s.GetCharacter("test-owner",who).Career,story,manorMaps.FieldMaps[1044],launch,tick,false);
            return (null,new QuestBattleSpot(1053,start5061.X,start5061.Y,start5061.Z,pop.Facing));
        };
        bool soloWon=false;
        for(int attempt=0;attempt<3 && !soloWon;attempt++)
        {
            if(attempt==2)
            {
                // Only the isolated retry receives a level-50 loadout, never alter combat stats directly.
                var kit=skills.NativeItems.Where(x=>x.Slot is not null and not "soul" && x.RequiredLevel<=50 &&
                    x.ItemLevel<=130 && x.AllowedJobs.Contains(job) && (x.OccupiedSlots.Count==0 || x.Slot=="weapon"))
                    .GroupBy(x=>x.Slot).Select(g=>g.OrderByDescending(x=>x.ItemLevel).ThenBy(x=>x.SourceItemId).First()).ToArray();
                Need(kit.Any(x=>x.Slot=="weapon"),"no retry weapon "+job);
                var main=kit.Single(x=>x.Slot=="weapon");
                kit=kit.Where(x=>!main.OccupiedSlots.Contains(x.Slot!)).ToArray();
                foreach(var item in kit)
                {
                    s.GrantEquipment(Op(),item.Id);
                    s.Equip(Op(),item.AsEquipment());
                }
                Console.WriteLine($"5061 {job} synthetic retry gear {string.Join(",",kit.Select(x=>x.SourceItemId))}");
            }
            Yes(entry5061.BattleEnter(last,5061,shadow,0,9164247),"solo enter");
            Need(arena5061.TakePendingEnter()!=null && arena5061.TakePendingEnter()==null,"one entry");
            fields5061.Tick(++tick);
            Need(fields5061.QuestBattleEnemiesAlive(who)==1 && fields5061.QuestBattleOutcome(who)==null,"live solo enemy");
            if(attempt==0)
                Need(fields5061.EndQuestBattle(who,"abandoned",++tick),"abandon");
            else
            {
                var route=fields5061.WaitQuestBattleRoutes(who,TimeSpan.FromSeconds(10));
                Need(route.Missing.Count==0,$"solo path {job}: {route.Missing.Count} missing in {route.Ms}ms, first {route.Missing.FirstOrDefault()}");
                var fighter=s.GetCharacter("test-owner",who).Career;
                Need(fighter.AutoBattle && fields5061.Command(fighter,Op(),"field-engage",
                    JsonSerializer.SerializeToElement(new {targetId="qb5061.legacy4305720"}),tick,out _),"solo target");
                long until=tick+60*180;
                while(tick<until && fields5061.QuestBattleOutcome(who)==null) fields5061.Tick(++tick);
                Need(fields5061.QuestBattleOutcome(who) is "won" or "lost",
                    $"solo {job} outcome={fields5061.QuestBattleOutcome(who)} tick={tick}");
            }
            string expected=fields5061.QuestBattleOutcome(who)!;
            soloWon=expected=="won";
            Need(!soloWon || fields5061.QuestBattleEnemiesAlive(who)==0,"victory requires kill");
            Console.WriteLine($"5061 {job} attempt {attempt} {expected} at {tick}");
            tick+=600;
            var result5061=fields5061.TakeFinishedQuestBattles(tick).Single();
            Need(result5061.Outcome==expected && result5061.Launch==launch && !fields5061.TakeFinishedQuestBattles(tick).Any(),"one return");
            fields5061.Leave(who,"solo-return",tick,launch);
            var applied=arena5061.Result(result5061.Outcome);
            Need(applied!=null && applied.Value.Quest.Count==(expected=="won"?1:0) && arena5061.Result("won")==null,"one result");
            Need(arena5061.Return()!=null && arena5061.Return()==null && Active(last).Seq==(expected=="won"?7:6),"solo retry or return");
        }
        Need(soloWon,"solo retry failed "+job);
        Console.WriteLine($"5061 {job} legacy spawn, abandon and field victory and return at tick {tick}");
    }
    else Yes(s.QuestBattleResult(Op(),last,5061,true),"synthetic solo win");
    No(s.QuestBattleResult(Op(),last,5061,true),"duplicate solo");
    s=Fresh(job,trial,oldTable,true);
    No(s.QuestComplete(Op(),last,finalLeader,-1),"return first");
    No(s.QuestRoomArrival(Op(),last,1053),"wrong last landing");
    Yes(s.QuestRoomArrival(Op(),last,212),"Sands return");
    int ItemCount(int id)=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==id).Sum(x=>x.Quantity);
    int mountKeys=ItemCount(6008),fantasia=ItemCount(6221);
    const int dawn=66711,dawnMinfilia=1006693,alphinaud=1007722;
    No(s.QuestAccept(Op(),dawn,dawnMinfilia),"2.1 locked before 70058 report");
    Yes(s.QuestComplete(Op(),last,finalLeader,-1),"final report");
    No(s.QuestComplete(Op(),last,finalLeader,-1),"duplicate final report");
    s=Fresh(job,plain,oldTable,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(last) && ItemCount(6008)==mountKeys+1 &&
        ItemCount(6221)==fantasia+1,"both rewards once after reload");
    // Continue with the same character and default catalog. No completion grants.
    Yes(s.QuestAccept(Op(),dawn,dawnMinfilia),"2.1 after finale reload");
    int[] speakers=[1007533,1007534,1007531,1007530,1007478];
    int shift=westChoice;
    if(order[1]>order[2]) Array.Reverse(speakers);
    for(int visit=0;visit<speakers.Length;visit++)
    {
        int speaker=speakers[(visit+shift)%speakers.Length];
        No(s.QuestComplete(Op(),dawn,alphinaud,westChoice),"2.1 needs five distinct talks");
        Yes(s.QuestTalk(Op(),dawn,speaker),"2.1 interview "+speaker);
        if(visit==2) s=Fresh(job,plain,oldTable,true);
        No(s.QuestTalk(Op(),dawn,speaker),"2.1 no repeat interview");
        Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==dawn).Seq==(visit==4?255:1),"2.1 interview threshold");
    }
    No(s.QuestComplete(Op(),dawn,alphinaud,-1),"2.1 needs reward choice");
    Yes(s.QuestComplete(Op(),dawn,alphinaud,westChoice),"2.1 report");
    s=Fresh(job,plain,oldTable,true);
    No(s.QuestComplete(Op(),dawn,alphinaud,westChoice),"2.1 no duplicate reward");
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(dawn),"2.1 persisted");
    Console.WriteLine($"PASS 70058->66711 {job} {order} reward={westChoice}");
    ChaseBatch(job,westChoice);
}

void CheckRelays(string job,string order,QuestCatalog trial)
{
    const int id=66537,cid=1006535,meter=2000766;
    var s=Fresh(job,trial,oldTable,true);
    RouteLevel(s,job,45);
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    QuestOutcome Scan(int i)=>s.QuestInteract(Op(),id,2002230+i,4300103+i,0,meter);
    void Count(int n)=>Need(Active().Seq==1 && Active().Counters.GetValueOrDefault("UI8AH")==n,"relay count "+n);
    int[] Pending()=>s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).Select(x=>(int)x.LayoutInstanceId).Order().ToArray();
    void Kill(int row)
    {
        Yes(s.QuestEventEnemyKill(Op(),id,row,46),"relay death");
        No(s.QuestEventEnemyKill(Op(),id,row,46),"duplicate death");
        s=Fresh(job,trial,oldTable,true);
    }
    Yes(s.QuestAccept(Op(),id,cid),"meter issued");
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
    Yes(s.QuestComplete(Op(),id,cid,-1),"relay report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"relay saved");
}

void CheckMarsh(string job,string order,QuestCatalog trial)
{
    const int id=66522;
    var s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),66520,1006528),"fort offer");
    No(s.QuestComplete(Op(),66520,1006531,-1),"fort briefing first");
    Yes(s.QuestTalk(Op(),66520,1006530),"fort briefing");
    Yes(s.QuestComplete(Op(),66520,1006531,-1),"fort report");
    s=Fresh(job,trial,oldTable,true);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>156};
    var host=Host();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    Yes(s.QuestAccept(Op(),id,1006531),"marsh offer");
    No(s.QuestInteract(Op(),id,2002201,4301946),"marsh swapped placement");
    No(s.QuestInteract(Op(),id,2002202,4301936),"marsh swapped object");
    No(s.QuestEventEnemyKill(Op(),id,4301976,43),"marsh before search");
    Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==id),"marsh dormant");
    Yes(s.QuestInteract(Op(),id,2002201,4301936),"marsh search");
    No(s.QuestInteract(Op(),id,2002201,4301936),"marsh repeat");
    var mobs=s.QuestFieldSpawns(Op()).Where(x=>x.QuestId==id).OrderBy(x=>x.LayoutInstanceId).ToArray();
    Need(mobs.Length==4 && mobs[0].LayoutInstanceId==4301976 && mobs[1].LayoutInstanceId==4301980 &&
        mobs[2].LayoutInstanceId==4301981 && mobs[3].LayoutInstanceId==4301983 &&
        mobs.All(x=>x.BNpcBaseId==43),"marsh distinct spawns");
    No(s.QuestEventEnemyKill(Op(),id,4301982,43),"marsh unrelated");
    No(s.QuestEventEnemyKill(Op(),id,4301976,0),"marsh name required");
    int count=0;
    foreach(char ch in order.Insert(job=="GLA"?0:job=="PGL"?2:3,"x"))
    {
        No(s.QuestInteract(Op(),id,2002202,4301946),"marsh guarded");
        var key="q"+mobs["agmx".IndexOf(ch)].Key+".1";
        Need(host.OnEnemyDefeated(43,"ambient"+ch).Count==0 && host.OnEnemyDefeated(42,"wrong"+ch,key).Count==0 &&
            host.OnEnemyDefeated(43,"marsh"+ch,key).Count==1 && host.OnEnemyDefeated(43,"dup"+ch,key).Count==0,"marsh credit");
        s=Fresh(job,trial,oldTable,true);
        host=Host();
        count++;
        Need(Active().Seq==(count==4?2:1) && s.QuestFieldSpawns(Op()).Count(x=>x.QuestId==id)==4-count,"marsh retained");
    }
    No(s.QuestInteract(Op(),id,2002201,4301936),"marsh cleared");
    No(s.QuestTalk(Op(),id,1006534),"marsh listen first");
    Yes(s.QuestInteract(Op(),id,2002202,4301946),"marsh listen");
    No(s.QuestInteract(Op(),id,2002202,4301946),"marsh only once");
    Yes(s.QuestTalk(Op(),id,1006534),"marsh Alphinaud");
    Yes(s.QuestComplete(Op(),id,1006535,-1),"marsh Cid");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"marsh saved");
}

void CheckCave(string job,string order,QuestCatalog trial)
{
    const int id=66518,site=4301773,obj=2002265;
    var s=Fresh(job,trial,oldTable,true);
    QuestHost Host()=>new(s,_=>Op(),_=>{}){StationEventEnemies=true,CurrentTerritory=()=>155};
    var host=Host();
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    Yes(s.QuestAccept(Op(),id,1006520),"cave offer");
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
        mobs[2].LayoutInstanceId==4301778 && mobs.All(x=>x.BNpcBaseId==305),"cave distinct spawns");
    No(s.QuestEventEnemyKill(Op(),id,4301777,236),"cave missing row");
    No(s.QuestEventEnemyKill(Op(),id,4301775,0),"cave name required");
    int count=0;
    foreach(char ch in order)
    {
        No(s.QuestComplete(Op(),id,1006520,-1),"cave premature");
        var key="q"+mobs["agm".IndexOf(ch)].Key+".1";
        Need(host.OnEnemyDefeated(236,"ambient"+ch).Count==0 && host.OnEnemyDefeated(235,"wrong"+ch,key).Count==0 &&
            host.OnEnemyDefeated(236,"cave"+ch,key).Count==1 && host.OnEnemyDefeated(236,"dup"+ch,key).Count==0,"cave credit");
        s=Fresh(job,trial,oldTable,true);
        host=Host();
        count++;
        Need(Active().Seq==(count==3?255:2) && s.QuestFieldSpawns(Op()).Count(x=>x.QuestId==id)==3-count,"cave retained");
    }
    Yes(s.QuestComplete(Op(),id,1006520,-1),"cave report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"cave saved");
}

void CheckFootprints(string job,string order,QuestCatalog snow)
{
    var s=Fresh(job,plain,oldTable,true);
    RouteLevel(s,job,44);
    int choice="agm".IndexOf(order[0]);
    No(s.QuestAccept(Op(),66514,1007473),"spark first");
    Yes(s.QuestAccept(Op(),66056,1006730),"spark");
    No(s.QuestComplete(Op(),66056,1006730,choice),"wrong Alphinaud");
    Yes(s.QuestComplete(Op(),66056,1007630,choice),"Sands reward");
    Yes(s.QuestAccept(Op(),66514,1007473),"counterattack");
    Yes(s.QuestComplete(Op(),66514,1006380,choice),"observatory");
    Yes(s.QuestAccept(Op(),66516,1006380),"letter");
    No(s.QuestComplete(Op(),66516,1006518,choice),"letter missing");
    No(s.QuestHandOver(Op(),66516,1006518),"wrong recipient");
    Yes(s.QuestHandOver(Op(),66516,1006517),"letter received");
    No(s.QuestHandOver(Op(),66516,1006517),"duplicate letter");
    Yes(s.QuestComplete(Op(),66516,1006518,choice),"letter reward");
    s=Fresh(job,snow,oldTable,true);
    Yes(s.QuestAccept(Op(),66517,1006518),"snow offer");
    int[] sites=[4301694,4301697,4301701,4301704,4301713];
    for(int i=0;i<sites.Length;i++)
    {
        if(i==2) s=Fresh(job,snow,oldTable,true);
        int obj=2002196+i;
        No(s.QuestInteract(Op(),66517,2002681+i,4358197+i),"snow incidental");
        No(s.QuestInteract(Op(),66517,obj,sites[(i+1)%5]),"snow wrong site");
        No(s.QuestInteract(Op(),66517,2002196+(i+1)%5,sites[(i+1)%5]),"snow wrong order");
        Yes(s.QuestInteract(Op(),66517,obj,sites[i]),"snow step "+i);
        No(s.QuestInteract(Op(),66517,obj,sites[i]),"snow repeat");
    }
    No(s.QuestComplete(Op(),66517,1006521,-1),"snow talk first");
    Yes(s.QuestTalk(Op(),66517,1006519),"under bridge");
    Yes(s.QuestComplete(Op(),66517,1006521,-1),"snow report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(66517),"snow saved");
}

(DutyCatalog Catalog,Reimagined.Server.FieldSpawn[] Targets) LoadWind58Probe()
{
    Need(manorMaps.RegisterInstance(1047,"r1fa","Garuda"),"Garuda arena collision");
    var garudaPath=Path.Combine(root,"data/original-client/spawns/encounters/1047.json");
    var garudaRows=JsonNode.Parse(File.ReadAllBytes(garudaPath))!;
    DutyBoss WindCandidate()=>DutyCatalog.GarudaCandidate(JsonSerializer.SerializeToElement(garudaRows));
    var windBoss=WindCandidate();
    var windCatalog=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,garudaTrial:windBoss);
    var windArena=Reimagined.Server.FieldTerritory.Load(manorMaps.FieldMaps[1047],root,[],datasetPath:garudaPath);
    var windTargets=windArena.Spawns.Where(x=>x.BNpcNameId==1644).OrderBy(x=>x.InstanceId).ToArray();
    Need(!DutyCatalog.Load(Path.Combine(root,"data/original-client/duties")).Duties.ContainsKey(58) && !windCatalog.Duties.ContainsKey(57) &&
        windTargets.Select(x=>(x.InstanceId,x.BNpcBaseId)).SequenceEqual([(4246177L,239),(4246419L,1570)]),"Garuda same-name placements");
    Need(manorMaps.RegisterGarudaStaging() && manorMaps.Maps.ContainsKey(331) && !manorMaps.FieldMaps.ContainsKey(331) &&
        QuestTrial.AfterStepMove(root,66055,1) is { Territory:331,PopRange:4313619 } && QuestTrial.AfterStepMove(root,66055,2)==null,"Garuda staging");
    var windDuty=windCatalog.Duties[58];
    var windEntry=windDuty.Entrance!;
    using(var markers58=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"state/conversion-cache/territories/r1fa/scene/markers.json"))))
    {
        var marker=markers58.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray()
            .Single(x=>x.GetProperty("InstanceId").GetInt32()==4247837);
        Need(marker.GetProperty("nativeData").GetProperty("BoundInstanceId").GetInt32()==4246117 &&
            marker.GetProperty("position").EnumerateArray().Select(x=>x.GetDouble()).SequenceEqual(windEntry),"Garuda adapted entry source");
    }
    var windFloor=Reimagined.Server.FieldTerritory.Stand(windArena.Map.Collision,new((float)windEntry[0],(float)windEntry[1],(float)windEntry[2]));
    Need(windFloor is {} ground58 && Math.Abs(ground58.Y-windEntry[1])<1,"Garuda adapted entry ground");
    return (windCatalog,windTargets);
}

void CheckWind58(string job,string order,QuestCatalog trial,
    (DutyCatalog Catalog,Reimagined.Server.FieldSpawn[] Targets) probe,Func<RunService>? resume=null)
{
    var (catalog58,targets58)=probe;
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66055,npc=1007690;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,44);
    var host=new DutyHost(catalog58,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,job is "GLA" or "MRD"?"tank":"damage",snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            (331,-110.703,6.36321,-36.2384,0.0));
    });
    long tick=0;
    JsonNode Duty(string op)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=58},++tick))!;
    var quests=new QuestHost(s,_=>Op(),_=>{});
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(quests.OnDutyAward(58,host.Active))!["accepted"]!;
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    RouteOffer(s,job,trial,id,1006492,"Garuda offer",resume);
    Need((string?)Duty("register")["reason"]=="duty-locked","Garuda locked");
    Yes(s.QuestTalk(Op(),id,npc),"Garuda open");
    No(s.QuestTalk(Op(),id,npc),"Garuda reminder");
    No(s.QuestRoomArrival(Op(),id,130),"no early landing");
    No(s.QuestDutyCleared(Op(),8),"wrong dungeon");
    void Enter()
    {
        Need((string?)Duty("register")["action"]=="ready","Garuda ready");
        var enter=Duty("commence");
        Need((int)enter["territory"]! ==1047 && enter["party"]!.AsArray().Count==4,"Garuda party");
    }
    Enter();
    Need(!Credit() && (int)Duty("abandon")["returnTerritory"]! ==331 && Seq()==2,"Garuda abandoned");
    Enter();
    var raw=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="duty-op",["op"]="event",
        ["kind"]="boss-down",["bnpcName"]=1644},++tick))!;
    Need((string?)raw["reason"]=="garuda-placement-required","no raw wind credit");
    Need(host.OnInstanceDefeat(1047,1644,true,++tick,4246177,239)==null &&
        host.OnInstanceDefeat(1041,1644,false,++tick,4246177,239)==null &&
        host.OnInstanceDefeat(1047,1644,false,++tick,4246177,1570)==null &&
        host.OnInstanceDefeat(1047,1644,false,++tick,4246419,239)==null && !Credit(),"wrong wind identity");
    void Defeat(long site,int nameId,int basis)
    {
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(1047,nameId,false,++tick,site,basis))!;
        Need((string?)award["action"]=="award" && Credit() && !Credit() && Seq()==3 &&
            host.OnInstanceDefeat(1047,nameId,false,++tick,site,basis)==null,"Garuda one award");
    }
    Need(host.Active!.BossDown(targets58[0].BNpcNameId)!=null && !Credit(),"Garuda no name-only result");
    if(resume!=null || order=="agm") FightTrial(s,job,host.Active!,20003,DutyCatalog.GarudaHeld(),Defeat,continuousDungeon:resume!=null);
    else Defeat(targets58[0].InstanceId,targets58[0].BNpcNameId,targets58[0].BNpcBaseId);
    var exit=Duty("leave");
    Need((int)exit["returnTerritory"]! ==130 && (double)exit["x"]! ==-40.7974 && !Credit(),"Garuda airship");
    s=Reopen();
    Need(Seq()==3,"Garuda saved award");
    No(s.QuestComplete(Op(),id,1006730,0),"Garuda no early report");
    No(s.QuestRoomArrival(Op(),id,331),"Garuda wrong arrival");
    Yes(s.QuestRoomArrival(Op(),id,130),"Garuda arrival");
    No(s.QuestRoomArrival(Op(),id,130),"Garuda arrival once");
    Need(Seq()==255,"Garuda report ready");
    s=CheckedReport(s,trial,id,1006730,0,"Garuda report",resume);
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"Garuda persisted");
    if(resume==null) return;
    Console.WriteLine($"PASS Wind58 {job} {order} field=True return=130 award=1");
    int choice="agm".IndexOf(order[0]);
    No(s.QuestAccept(Op(),66514,1007473),"spark first");
    RouteOffer(s,job,trial,66056,1006730,"spark",resume);
    No(s.QuestComplete(Op(),66056,1006730,choice),"wrong Alphinaud");
    s=CheckedReport(s,trial,66056,1007630,choice,"Sands reward",resume);
    RouteOffer(s,job,trial,66514,1007473,"counterattack",resume);
    s=CheckedReport(s,trial,66514,1006380,choice,"observatory",resume);
    Need(Reopen().GetQuestSnapshot(Op()).Completed.Contains(66514),"observatory saved");
}

void CheckStone11(string job,string order,QuestCatalog trial,
    (DutyCatalog Catalog,Reimagined.Server.FieldSpawn Ice) probe,Func<RunService>? resume=null)
{
    var (stone11Catalog,ice)=probe;
    RunService Reopen(bool usePlain=false)=>resume==null?Fresh(job,usePlain?plain:trial,oldTable,true):resume();
    const int id=66488,npc=1006490;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,41);
    var host=new DutyHost(stone11Catalog,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,job is "GLA" or "MRD"?"tank":"damage",snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            (155,-673.193,205.96,-515.764,0.0));
    });
    long tick=0;
    JsonNode Duty(string op)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=11},++tick))!;
    var quests=new QuestHost(s,_=>Op(),_=>{});
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(quests.OnDutyAward(11,host.Active))!["accepted"]!;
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
        Need((string?)Duty("register")["action"]=="ready","Vigil ready");
        var enter=Duty("commence");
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
    if(resume!=null || order=="agm") FightTrial(s,job,host.Active!,11,DutyCatalog.VigilHeld(),Defeat,continuousDungeon:resume!=null);
    else Defeat(ice.InstanceId,ice.BNpcNameId,ice.BNpcBaseId);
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
    Need(Reopen(true).GetQuestSnapshot(Op()).Completed.Contains(id),"Vigil persisted");
    if(resume!=null) Console.WriteLine($"PASS Stone11 {job} {order} field=True return=132 award=1");
}

void CheckBray(string job,string order,QuestCatalog trial,
    (DutyCatalog Catalog,Reimagined.Server.FieldSpawn[] Bosses) probe,Func<RunService>? resume=null)
{
    const int id=66368,bray=1006268,npc=1006266;
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    var (brayCatalog,brayBosses)=probe;
    var s=Reopen();
    var host=new DutyHost(brayCatalog,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            (137,-334.596,69.696,153.814,0.0));
    });
    long tick=0;
    JsonNode Duty(string op)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=op,["cfc"]=8},++tick))!;
    var quests=new QuestHost(s,_=>Op(),_=>{});
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(quests.OnDutyAward(8,host.Active))!["accepted"]!;
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    Yes(s.QuestAccept(Op(),id,npc),"cheese offer");
    Need((string?)Duty("register")["reason"]=="duty-locked","before cheese briefing");
    Yes(s.QuestTalk(Op(),id,1006267),"cheese directions");
    Need(!host.Unlocked().Contains(8),"before content open");
    Yes(s.QuestTalk(Op(),id,bray),"content open");
    No(s.QuestTalk(Op(),id,bray),"reminder cannot clear");
    No(s.QuestDutyCleared(Op(),6),"wrong duty");
    Need((string?)Duty("register")["action"]=="ready","Bray ready");
    var enter=Duty("commence");
    Need((int)enter["territory"]! ==1041 && enter["party"]!.AsArray().Count==4,"Bray party");
    Need(!Credit() && Seq()==3,"no premature credit");
    var raw=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="duty-op",["op"]="event",
        ["kind"]="boss-down",["bnpcName"]=1279},++tick))!;
    Need((string?)raw["reason"]=="bray-placement-required","no raw boss credit");
    foreach(var other in brayBosses.Skip(1))
        Need(host.OnInstanceDefeat(1041,1279,false,++tick,other.InstanceId,other.BNpcBaseId)==null,"same name in lower area");
    var final=brayBosses[0];
    Need(host.OnInstanceDefeat(1041,1279,true,++tick,final.InstanceId,428)==null &&
        host.OnInstanceDefeat(1040,1279,false,++tick,final.InstanceId,428)==null &&
        host.OnInstanceDefeat(1041,1279,false,++tick,final.InstanceId,14533)==null &&
        host.OnInstanceDefeat(1041,1279,false,++tick)==null && Seq()==3,"wrong Bray identity");
    object? result=null;
    Need(host.Active!.BossDown(final.BNpcNameId)!=null,"Bray rejects name only");
    void Defeat(long site,int nameId,int basis) =>
        result=host.OnInstanceDefeat(1041,nameId,false,++tick,site,basis);
    if(resume!=null || order=="agm") FightTrial(s,job,host.Active!,8,[],Defeat,continuousDungeon:resume!=null);
    else Defeat(final.InstanceId,final.BNpcNameId,final.BNpcBaseId);
    var award=JsonSerializer.SerializeToNode(result)!;
    Need((string?)award["action"]=="award" && (int)award["cfc"]! ==8 && Credit() && !Credit() && Seq()==4 &&
        host.OnInstanceDefeat(1041,1279,false,++tick,final.InstanceId,428)==null,"one Bray award");
    var exit=Duty("leave");
    Need((int)exit["returnTerritory"]! ==137 && (double)exit["x"]! ==-334.596 &&
        (double)exit["y"]! ==69.696 && (double)exit["z"]! ==153.814 && (double)exit["rot"]! ==0 &&
        host.Active==null && !Credit() && (string?)Duty("leave")["reason"]=="not-in-duty","Bray return");
    s=Reopen();
    Need(Seq()==4,"Bray credit after reload");
    No(s.QuestHandOver(Op(),id,npc),"debrief first");
    Yes(s.QuestTalk(Op(),id,bray),"get cheese");
    Need(Seq()==255 && s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Counters["UI8BH"]==1,"one cheese");
    No(s.QuestComplete(Op(),id,npc,0),"cheese trade first");
    Yes(s.QuestHandOver(Op(),id,npc),"cheese delivery");
    s=Reopen();
    // A cancelled reward can be reopened. The second confirmation must not debit again.
    // QuestRules.View exposes trade confirmations only for a subset of quests.
    QuestProgress Pending()=>s.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[id];
    var confirmed=Pending();
    Need(confirmed.Seq==255 && confirmed.ReportTradeConfirmed==npc,"Bray delivery persisted");
    var before=s.GetInventorySnapshot(Op());
    Yes(s.QuestHandOver(Op(),id,npc),"reopen cheese reward");
    s=Reopen();
    Need(JsonSerializer.Serialize(Pending())==JsonSerializer.Serialize(confirmed) &&
        JsonSerializer.Serialize(s.GetInventorySnapshot(Op()))==JsonSerializer.Serialize(before),
        "reopening Bray reward changed quest or inventory");
    Yes(s.QuestComplete(Op(),id,npc,0),"cheese report");
    s=Reopen();
    CheckSavedReward(s,trial,id,before,0);
    var paid=s.GetInventorySnapshot(Op());
    No(s.QuestHandOver(Op(),id,npc),"delivery after cheese reward");
    No(s.QuestComplete(Op(),id,npc,0),"duplicate cheese reward");
    Need(JsonSerializer.Serialize(Reopen().GetInventorySnapshot(Op()))==JsonSerializer.Serialize(paid),
        "duplicate Bray reward changed inventory");
    Need((resume==null?Fresh(job,plain,oldTable,true):resume()).GetQuestSnapshot(Op()).Completed.Contains(id),"cheese persisted");
    Console.WriteLine($"PASS Bray {job} {order} field={resume!=null || order=="agm"} return=137");
}

void CheckDesert(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    RunService ReopenPlain()=>resume==null?Fresh(job,plain,oldTable,true):resume();
    const int npc=1004917;
    var s=Reopen();
    foreach(var (id,seq,obj,site,item,wait,spot,level,name,baseId) in new[]{
        (66357,1,2002044,4293183,2000643,2002045,4293184,4293187,1977,1889),
        (66358,2,2002046,4293189,2000645,2002576,4330140,4293190,1978,1890)})
    {
        List<StoryQuestSpawn> group=[];
        QuestHost Host()=>new QuestHost(s,_=>Op(),_=>{},list=>group=list.Where(x=>x.QuestId==id).ToList()){StationEventEnemies=true};
        var host=Host();
        void Reload(){s=Reopen();host=Host();host.RefreshSpawns();}
        void Check(int expected,int qty)
        {
            var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
            Need(e.Seq==expected && e.Counters.GetValueOrDefault("UI8BH")==qty,"desert item "+id+" seq "+expected);
        }
        Yes(s.QuestAccept(Op(),id,npc),"desert offer "+id);
        if(id==66358)
        {
            Check(1,0);
            No(s.QuestInteract(Op(),id,obj,site,eventItem:item),"cannot place before bait kill");
            if(resume==null) Need(host.OnEnemyDefeated(307,"bait").Count==1,"obtain bait");
            else ForestFight(s,job,356,307,(_,_)=>host,false,146);
        }
        Reload();
        Check(seq,1);
        No(s.QuestInteract(Op(),id,obj,site,eventItem:2000636),"wrong bait");
        No(s.QuestInteract(Op(),id,wait,spot),"wait before bait");
        Yes(s.QuestInteract(Op(),id,obj,site,eventItem:item),"place desert bait");
        Reload();
        Check(seq+1,0);
        Need(group.Count==0,"no early spawn");
        No(s.QuestEventEnemyKill(Op(),id,level,name),"wait before defeat");
        Yes(s.QuestInteract(Op(),id,wait,spot),"wait at site");
        Reload();
        Need(group.Single() is {TerritoryId:146} target && target.LayoutInstanceId==level &&
            target.BNpcNameId==name && target.BNpcBaseId==baseId,"desert spawn");
        No(s.QuestHandOver(Op(),id,npc),"no item before kill");
        Need(host.OnEnemyDefeated(name,"wrong").Count==0,"ambient desert kill");
        if(resume!=null) CoastFieldDeath(s,job,host,group.Single());
        else Need(host.OnEnemyDefeated(name,"event","q"+group.Single().Key+".1").Count==1,"desert kill");
        Need(group.Count==0,"desert spawn removed");
        Reload();
        Check(255,1);
        No(s.QuestComplete(Op(),id,npc,0),"must trade first");
        Yes(s.QuestHandOver(Op(),id,npc),"desert trade");
        var before=s.GetInventorySnapshot(Op());
        int choice="agm".IndexOf(order[0]);
        Yes(s.QuestComplete(Op(),id,npc,choice),"desert choice");
        Reload();
        CheckSavedReward(s,trial,id,before,choice);
        No(s.QuestComplete(Op(),id,npc,choice),"duplicate desert reward");
    }
    s=ReopenPlain();
    Yes(s.QuestAccept(Op(),66367,npc),"wine offer");
    Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66367).Counters["UI8BH"]==1,"one wine");
    No(s.QuestComplete(Op(),66367,1006266,0),"must hand wine over");
    Yes(s.QuestHandOver(Op(),66367,1006266),"wine trade");
    var priorWine=s.GetInventorySnapshot(Op());
    Yes(s.QuestComplete(Op(),66367,1006266,0),"wine report");
    s=ReopenPlain();
    CheckSavedReward(s,trial,66367,priorWine,0);
    No(s.QuestComplete(Op(),66367,1006266,0),"duplicate wine reward");
    Need(ReopenPlain().GetQuestSnapshot(Op()).Completed.Contains(66367),"wine persisted");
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

void CheckEgg(string job,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    RunService ReopenPlain()=>resume==null?Fresh(job,plain,oldTable,true):resume();
    const int id=69401,npc=1006279;
    var s=Reopen();
    List<StoryQuestSpawn> group=[];
    QuestHost Host()=>new QuestHost(s,_=>Op(),_=>{},list=>group=list.Where(x=>x.QuestId==id).ToList()){StationEventEnemies=true};
    var host=Host();
    void Reload(){s=Reopen();host=Host();host.RefreshSpawns();}
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    Yes(s.QuestAccept(Op(),id,npc),"egg offer");
    Reload();
    Need(group.Count==0,"no tortoise on acceptance");
    No(s.QuestEventEnemyKill(Op(),id,4292977,34),"no premature credit");
    No(s.QuestInteract(Op(),id,2002043,4292962),"unmarked egg");
    No(s.QuestInteract(Op(),id,2002574,4330015),"early pickup");
    No(s.QuestInteract(Op(),id,2002646,4330015),"wrong layer");
    Yes(s.QuestInteract(Op(),id,2002646,4335236),"search egg");
    Reload();
    Need(group is [{LayoutInstanceId:4292977,TerritoryId:153,BNpcNameId:34,BNpcBaseId:1888}] && Seq()==1,"one tortoise");
    No(s.QuestInteract(Op(),id,2002646,4335236),"already searched");
    Need(host.OnEnemyDefeated(34,"ambient").Count==0 && Seq()==1,"ambient tortoise");
    var key="q"+group.Single().Key+".1";
    if(resume!=null) CoastFieldDeath(s,job,host,group.Single());
    else Need(host.OnEnemyDefeated(34,"egg",key).Count==1,"quest tortoise");
    Need(Seq()==2 && group.Count==0,"tortoise removed");
    Reload();
    No(s.QuestHandOver(Op(),id,npc),"no automatic egg");
    No(s.QuestInteract(Op(),id,2002646,4335236),"stale search");
    No(s.QuestInteract(Op(),id,2002043,4292962),"unmarked pickup");
    No(s.QuestInteract(Op(),id,2002574,4335236),"overlapping search site");
    Yes(s.QuestInteract(Op(),id,2002574,4330015),"collect egg");
    Reload();
    Need(Seq()==3 && s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Counters["UI8BH"]==1,"one egg");
    No(s.QuestInteract(Op(),id,2002574,4330015),"second egg");
    No(s.QuestHandOver(Op(),id,1004917),"wrong egg recipient");
    No(s.QuestComplete(Op(),id,1004917,0),"trade first");
    Yes(s.QuestHandOver(Op(),id,npc),"egg delivery");
    Reload();
    Need(Seq()==255,"egg report ready");
    var before=s.GetInventorySnapshot(Op());
    Yes(s.QuestComplete(Op(),id,1004917,0),"egg report");
    Reload();
    CheckSavedReward(s,trial,id,before,0);
    No(s.QuestComplete(Op(),id,1004917,0),"duplicate egg reward");
    Need(ReopenPlain().GetQuestSnapshot(Op()).Completed.Contains(id),"egg persistence");
}

void CheckCoast(string job,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    RunService ReopenPlain()=>resume==null?Fresh(job,plain,oldTable,true):resume();
    const int id=66348,npc=1006266;
    var s=Reopen();
    List<StoryQuestSpawn> group=[];
    QuestHost Host()=>new QuestHost(s,_=>Op(),_=>{},list=>group=list.Where(x=>x.QuestId==id).ToList()){StationEventEnemies=true};
    var host=Host();
    void Reload(){s=Reopen();host=Host();host.RefreshSpawns();}
    void Slot(int seq,int qty)
    {
        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need(e.Seq==seq && e.Counters["UI8BH"]==qty,"coast slot "+seq);
    }
    bool Click(int obj,int site,int item=0)=> (bool)JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="quest-op",["ctx"]=0L,["op"]="interact",["questId"]=id,
         ["eobj"]=obj,["instance"]=site,["eventItem"]=item}))!["accepted"]!;
    Yes(s.QuestAccept(Op(),id,npc),"coast offer");
    Slot(1,1);
    Need(!Click(2002035,4291559) && !Click(2002035,4291559,2000637) &&
        !Click(2002035,4334884,2000636) && !Click(2002639,4334884),"wrong coast item or site");
    Need(Click(2002035,4291559,2000636),"place bait");
    Reload();
    Slot(2,0);
    Need(group.Count==0 && !Click(2002638,4334883) && !Click(2002035,4291559,2000636),"wait before spawn");
    No(s.QuestEventEnemyKill(Op(),id,4292674,1976),"premature kill");
    Need(Click(2002639,4334884) && !Click(2002639,4334884),"wait once");
    Reload();
    Slot(2,0);
    Need(group is [{LayoutInstanceId:4292674,TerritoryId:137,BNpcNameId:1976,BNpcBaseId:1887}],"toad placement");
    var actor="q"+group.Single().Key+".1";
    No(s.QuestHandOver(Op(),id,npc),"no early trade");
    Need(host.OnEnemyDefeated(1976,"ambient").Count==0 &&
        host.OnEnemyDefeated(1976,"wrong-site","qq66348.2.4292675.1").Count==0,"wrong toad");
    if(resume!=null) CoastFieldDeath(s,job,host,group.Single());
    else Need(host.OnEnemyDefeated(1976,"toad",actor).Count==1,"toad defeat");
    Need(group.Count==0,"toad removed");
    Reload();
    Slot(255,1);
    No(s.QuestComplete(Op(),id,npc,-1),"trade before reward");
    Yes(s.QuestHandOver(Op(),id,npc),"toad trade");
    Reload();
    var before=s.GetInventorySnapshot(Op());
    Yes(s.QuestComplete(Op(),id,npc,-1),"coast report");
    Reload();
    CheckSavedReward(s,trial,id,before);
    No(s.QuestComplete(Op(),id,npc,-1),"duplicate coast reward");
    s=ReopenPlain();
    Yes(s.QuestAccept(Op(),66350,npc),"delicacies");
    Yes(s.QuestComplete(Op(),66350,1006279,-1),"delicacies report");
    Need(ReopenPlain().GetQuestSnapshot(Op()).Completed.Contains(66350),"coast persisted");
}

void FinishWindmillArrival(RunService s)
{
    Yes(s.QuestTalk(Op(),66052,1003281),"Limsa briefing");
    Yes(s.QuestComplete(Op(),66052,1006264,-1),"windmill arrival");
}

void CheckWindmill(string job,string order,QuestCatalog trial,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,trial,oldTable,true):resume();
    RunService ReopenPlain()=>resume==null?Fresh(job,plain,oldTable,true):resume();
    var s=Reopen();
    if(resume==null)
    {
        Yes(s.QuestAccept(Op(),66052,1006688),"enemy of Limsa");
        FinishWindmillArrival(s);
    }
    else Need(s.GetQuestSnapshot(Op()).Completed.Contains(66052),"missing windmill arrival");
    foreach(int id in new[]{66345,66346})
    {
        bool rats=id==66345;
        int site=rats?4286266:4286899, obj=rats?2002033:2002034;
        int[] rows=rats?[4291274,4291279,4291283,4291284,4291285]:[4291318];
        List<StoryQuestSpawn> group=[];
        QuestHost Host()=>new QuestHost(s,_=>Op(),_=>{},list=>group=list.Where(x=>x.QuestId==id).ToList()){StationEventEnemies=true};
        var host=Host();
        Yes(s.QuestAccept(Op(),id,1006264),"windmill offer");
        host.RefreshSpawns();
        Need(group.Count==0,"no ambush until search");
        No(s.QuestEventEnemyKill(Op(),id,rows[0],rats?417:1986),"before search");
        No(s.QuestInteract(Op(),id,obj,site+1),"wrong investigation site");
        var result=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="quest-op",["op"]="interact",
            ["ctx"]=0L,["questId"]=id,["eobj"]=obj,["instance"]=site}))!;
        Need((bool)result["accepted"]! && group.All(x=>x.TerritoryId==135 && x.TodoIndex==1) &&
            group.Select(x=>x.LayoutInstanceId).Order().SequenceEqual(rows.Select(x=>(long)x)) &&
            group.Select(x=>(x.X,x.Z)).Distinct().Count()==rows.Length,"windmill enemy group");
        No(s.QuestInteract(Op(),id,obj,site),"repeat search");
        No(s.QuestEventEnemyKill(Op(),id,rows[0],0),"no unnamed kills");
        Need(host.OnEnemyDefeated(rats?417:1986,"ambient").Count==0,"ambient kill");
        int remaining=rows.Length;
        foreach(var spawn in (order[0]<order[1]?group.AsEnumerable():group.AsEnumerable().Reverse()).ToArray())
        {
            No(s.QuestComplete(Op(),id,1006264,rats?-1:0),"all enemies required");
            if(resume!=null) CoastFieldDeath(s,job,host,spawn);
            else
            {
                var actor="q"+spawn.Key+".1";
                Need(host.OnEnemyDefeated(9999,actor+"wrong",actor).Count==0,"wrong name");
                Need(host.OnEnemyDefeated(spawn.BNpcNameId,actor,actor).Count==1,"event credit");
                Need(host.OnEnemyDefeated(spawn.BNpcNameId,actor+"repeat",actor).Count==0,"one per placement");
            }
            remaining--;
            if(remaining==3){s=Reopen(); host=Host(); host.RefreshSpawns();}
            Need(group.Count==remaining && !group.Contains(spawn),"only survivors");
        }
        var before=s.GetInventorySnapshot(Op());
        Yes(s.QuestComplete(Op(),id,1006264,rats?-1:0),"windmill reward");
        s=Reopen();
        CheckSavedReward(s,trial,id,before,rats?-1:0);
        No(s.QuestComplete(Op(),id,1006264,rats?-1:0),"duplicate windmill reward");
    }
    s=ReopenPlain();
    Yes(s.QuestAccept(Op(),66347,1006264),"windmill keeper");
    Yes(s.QuestTalk(Op(),66347,1006265),"keeper talk");
    Yes(s.QuestComplete(Op(),66347,1006266,-1),"Costa del Sol");
    Need(ReopenPlain().GetQuestSnapshot(Op()).Completed.Contains(66347),"coast reload");
}

void CheckLily(string job,QuestCatalog trial)
{
    const int id=66336,report=1006263;
    var s=Fresh(job,trial,oldTable,true);
    Yes(s.QuestAccept(Op(),id,1002780),"button offer");
    int[] actors=[1000100,1000146,1000248,report];
    for(int i=0;i<actors.Length;i++)
    {
        s=Fresh(job,trial,oldTable,true);
        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need(e.Seq==(i==3?255:i+1) && e.Counters["UI8BH"]==1,"one button per interview");
        No(s.QuestTalk(Op(),id,actors[i]),"must show button");
        No(s.QuestHandOver(Op(),id,actors[(i+1)%4]),"other recipient");
        No(s.QuestComplete(Op(),id,report,-1),"interview or final handover missing");
        Yes(s.QuestHandOver(Op(),id,actors[i]),"show button");
        if(i<3) No(s.QuestHandOver(Op(),id,actors[i]),"stale interview");
    }
    s=Fresh(job,trial,oldTable,true);
    Yes(s.QuestComplete(Op(),id,report,-1),"button report after reload");
    No(s.QuestComplete(Op(),id,report,-1),"button already rewarded");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"button persistence");
}

void CheckFloating(string job,string order)
{
    const int search=66322,rock=66323,body=66335;
    var s=Fresh(job,sylphTrial,oldTable,true);
    var accepts=new[]{search,rock,body}.ToDictionary(x=>x,x=>Op());
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    void Reload(){s=Fresh(job,sylphTrial,oldTable,true); Attach();}
    QuestOutcome Send(Proof p)
    {
        var a=accepts[p.Context.Quest];
        receipt=new(a.OwnerId,a.CharacterId,a.Id,p);
        return s.QuestStationReceipt(Op(),p.Context.Quest);
    }
    No(s.QuestAccept(Op(),rock,1006241),"no receipt source");
    Attach();
    Yes(s.QuestAccept(accepts[rock],rock,1006241),"rock offer");
    Yes(s.QuestAccept(accepts[search],search,1006242),"search offer");
    var stage=new Stage(1,31,search,1,154);
    var inspect=new Proof(stage,1,true,ActionKind.Search,0,2001982,4273283);
    var death=new Proof(stage,2,true,ActionKind.Defeat,1,1899,4285321,1985,Life:51);
    No(Send(death with {Ordinal=1}),"pre-spawn");
    No(Send(inspect with {Confirmed=false}),"search cancelled");
    Yes(Send(inspect),"search site");
    Reload();
    No(Send(death with {Life=0}),"no death evidence");
    No(Send(death with {Instance=4299601}),"another enemy");
    Yes(Send(death),"defeat after search");
    var use=new Proof(stage with {Quest=rock},1,true,ActionKind.UseOnObject,0,2001983,4273290,Item:2000616);
    No(s.QuestInteract(Op(),rock,2001983,4273290),"requires use");
    No(Send(use with {Confirmed=false}),"cancel item selection");
    No(Send(use with {Item=2000617}),"fragment is not usable");
    Yes(Send(use),"rock use");
    No(Send(use),"no second use");
    int[] levels=[4273291,4273292,4273293,4273294,4273296];
    int n=0;
    foreach(int i in order[0]<order[1]?Enumerable.Range(0,5):Enumerable.Range(0,5).Reverse())
    {
        if(n==2) Reload();
        No(s.QuestHandOver(Op(),rock,1006241),"missing crystals");
        No(s.QuestInteract(Op(),rock,2001984+i),"missing placement");
        No(s.QuestInteract(Op(),rock,2001984+i,levels[(i+1)%5]),"wrong crystal");
        var result=s.QuestInteract(Op(),rock,2001984+i,levels[i]);
        Yes(result,"one crystal");
        n++;
        var e=result.Entry!;
        Need(n<5 ? e.Seq==2 && e.Counters["UI8AH"]==n && e.Counters["UI8DL"]==n &&
            e.Counters.GetValueOrDefault("UI8DH")==0 : e.Seq==255 && e.Counters["UI8BL"]==5 &&
            e.Counters.GetValueOrDefault("UI8BH")==0,"fragment credit");
        No(s.QuestInteract(Op(),rock,2001984+i,levels[i]),"duplicate crystal");
    }
    No(s.QuestComplete(Op(),rock,1006241,-1),"trade first");
    Yes(s.QuestHandOver(Op(),rock,1006241),"five crystals");
    foreach(int id in order[1]<order[2]?new[]{rock,search}:new[]{search,rock})
    {
        Reload();
        Need(s.QuestAccept(Op(),body,1006240).Reason=="prerequisite","both reports needed");
        Yes(s.QuestComplete(Op(),id,id==rock?1006241:1006242,-1),"village report");
    }
    Reload();
    Yes(s.QuestAccept(accepts[body],body,1006240),"both reports persisted");
    var zone=stage with {Quest=body};
    var enter=new Proof(zone,1,true,ActionKind.EnterRange,0,5000000,4299594);
    var ambush=new Proof(zone,2,true,ActionKind.Defeat,1,182,4299601,207,Life:52);
    var find=new Proof(zone,3,true,ActionKind.Recover,2,1007541,4300021,Item:2000861,Life:52);
    No(Send(enter with {Instance=4300021}),"npc is not range");
    Yes(Send(enter),"approach");
    No(Send(find with {Ordinal=2}),"early recovery");
    Yes(Send(ambush),"ambush");
    Reload();
    No(Send(find with {Life=51}),"different encounter");
    No(s.QuestHandOver(Op(),body,1002780),"missing body");
    No(Send(find with {Target=2002462,Instance=4311912}),"untargetable object");
    Yes(Send(find),"recover");
    No(s.QuestComplete(Op(),body,1002780,-1),"body trade required");
    Yes(s.QuestHandOver(Op(),body,1002780),"hand over body");
    Yes(s.QuestComplete(Op(),body,1002780,-1),"investigation report");
    Reload();
    Need(accepts.Keys.All(id=>s.GetQuestSnapshot(Op()).Completed.Contains(id)),"floating persistence");
}

void CheckMedrod(string job,QuestCatalog trial)
{
    var s=Fresh(job,trial,oldTable,true);
    const int id=69399,npc=1006240;
    Yes(s.QuestAccept(Op(),66319,1006215),"swift return");
    Yes(s.QuestComplete(Op(),66319,1006688,-1),"return to Minfilia");
    Yes(s.QuestAccept(Op(),id,1006688),"mystery offer");
    Yes(s.QuestTalk(Op(),id,1007417),"Noraxia");
    No(s.QuestEmote(Op(),id,npc,35),"no pre-credit");
    Yes(s.QuestTalk(Op(),id,npc),"Medrod frightened");
    No(s.QuestComplete(Op(),id,npc,-1),"soothe before reward");
    var host=new QuestHost(s,_=>Op(),_=>{});
    Need(host.OnEmote(35,"1007417")==null && host.OnEmote(11,"1006240")==null &&
        host.OnEmote(35,null)==null,"wrong emote or target");
    No(s.QuestComplete(Op(),id,npc,-1),"still frightened");
    var answer=JsonSerializer.SerializeToNode(host.OnEmote(35,"1006240"))!["entry"]!;
    Need((int)answer["seq"]! ==255 && (bool)answer["reportEmoteConfirmed"]!,"targeted soothe");
    Need(host.OnEmote(35,"1006240")==null,"one soothe");
    s=Fresh(job,trial,oldTable,true);
    var sync=JsonSerializer.SerializeToNode(new QuestHost(s,_=>Op(),_=>{}).Sync())!;
    Need((bool)sync["active"]!.AsArray().Single(x=>(int)x!["quest"]! ==id)!["reportEmoteConfirmed"]!,"soothe reload");
    Yes(s.QuestComplete(Op(),id,npc,-1),"Medrod reward");
    No(s.QuestComplete(Op(),id,npc,-1),"no duplicate reward");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),69400,1006241),"Ziz offer");
    for(int i=1;i<=3;i++)
    {
        var e=s.QuestKill(Op(),224).Single(x=>x.Quest==69400);
        Need(e.Seq==(i==3?255:1),"Ziz count");
    }
    Yes(s.QuestComplete(Op(),69400,1006241,-1),"Ziz report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(69400),"Ziz persistence");
}

void CheckWilred(string job,string order)
{
    const int id=66318,elder=1006215,npc=1006230,site=4253834;
    var s=Fresh(job,sylphTrial,oldTable,true);
    var accept=Op();
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    Yes(s.QuestAccept(accept,id,elder),"investigation offer");
    No(Send(Clue(0,1) with {Target=1007635}),"Bertliana is not an interview target");
    No(Send(Clue(3,1) with {Item=2000973}),"wrong evidence");
    No(Send(Clue(4,1) with {Instance=4272326}),"wrong placement");
    No(Send(Clue(3,1) with {Confirmed=false}),"cancel search");
    var interviews=order.Select(c=>"agm".IndexOf(c)).ToList();
    interviews.Insert(job=="GLA"?0:2,3);
    interviews.Insert(job=="THM"?0:4,4);
    int mask=0,n=0;
    foreach(int i in interviews)
    {
        var answer=Send(Clue(i,++n));
        Yes(answer,"find clue");
        mask|=1<<i;
        if(n==5) break;
        Need(Seq()==1 && answer.Entry!.Counters["UI8AH"]==n &&
            Enumerable.Range(0,5).All(j=>answer.Entry.Counters[clueFlags[j]]==((mask>>j)&1)),"clue flags");
        No(Send(Clue(i,n+1)),"repeat clue");
        No(s.QuestHandOver(Op(),id,elder),"incomplete evidence");
        if(n==3){s=Fresh(job,sylphTrial,oldTable,true);Attach();}
    }
    Need(Seq()==2,"ready to deliver");
    No(s.QuestHandOver(Op(),id,npc),"wrong recipient");
    No(s.QuestBattleResult(Op(),id,58,true),"before delivery");
    Yes(s.QuestHandOver(Op(),id,elder),"map and dagger");
    No(s.QuestTalk(Op(),id,npc),"no QB58 bypass");
    var table=new Dictionary<int,QuestBattleInstanceDef>{{id,wilredDef}};
    QuestBattleInstanceHost Host(string tokens)=>new(table,sylphTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(tokens))
    {
        DutyOn=()=>true,
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==306 && def.Cfc==353 && def.HostTerritoryId==146 &&
                story.Enemies.Count()==16,"QB58 instance");
            return (null,new QuestBattleSpot(146,1,2,3,0));
        }
    };
    StationTrial Trial(QuestBattleInstanceHost h)=>new(StationTrial.Parse(null,"instance",""),sylphTrial,s,_=>Op(),_=>{}) {Instance=h};
    Need(Trial(Host("")).BattleCheck(id,58,npc,0,site).Reason=="quest-battle-disabled","QB58 disabled");
    table[id]=wilredDef with {Waive=true};
    Need(Trial(Host("")).BattleCheck(id,58,npc,0,site).Reason=="quest-battle-enemies-unbound","QB58 name gate");
    foreach(string outcome in new[]{"lost","won"})
    {
        var battle=Host("names=candidate");
        var st=Trial(battle);
        No(st.BattleEnter(id,58,1007635,0,4328978),"not scene 12 speaker");
        No(st.BattleEnter(id,58,npc,0,4253223),"old Wilred placement");
        Yes(st.BattleEnter(id,58,npc,0,site),"QB58 entry");
        Need(battle.TakePendingEnter()!=null && Seq()==3,"QB58 pending");
        var r=battle.Result(outcome)!.Value;
        Need(r.Quest.Count==(outcome=="won"?1:0) && r.Quest.All(x=>x.Accepted),"QB58 result");
        Need(battle.Result("won")==null && battle.Return()!=null,"QB58 return");
        s=Fresh(job,sylphTrial,oldTable,true);
        Need(Seq()==(outcome=="won"?255:3),"QB58 reload");
    }
    Yes(s.QuestComplete(Op(),id,elder,0),"QB58 report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"investigation persisted");
}

void CheckAmbushes(string job,string order)
{
    var s=Fresh(job,sylphTrial,oldTable,true);
    var accept=Op();
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),p.Context.Quest);
    }
    Yes(s.QuestAccept(accept,66311,1000332),"missing friend");
    Yes(s.QuestTalk(Op(),66311,1006219),"Albreda");
    Yes(s.QuestTalk(Op(),66311,1000332),"search assignment");
    var rescue=new Stage(1,13,66311,3,153);
    var goblin=new Proof(rescue,2,true,ActionKind.Defeat,1,1909,4278416,2001,Life:101);
    No(Send(goblin with {Ordinal=1}),"before contact");
    Yes(Send(new Proof(rescue,1,true,ActionKind.Talk,0,1006679,4255747)),"find the missing man");
    No(s.QuestTalk(Op(),66311,1006679),"cannot talk past goblin");
    No(Send(goblin with {Instance=4255747}),"not a monster placement");
    Yes(Send(goblin),"goblin defeated");
    No(s.QuestComplete(Op(),66311,1000332,0),"speak after rescue");
    Yes(s.QuestTalk(Op(),66311,1006679),"rescued friend");
    Yes(s.QuestComplete(Op(),66311,1000332,0),"rescue report");
    Yes(s.QuestAccept(Op(),66312,1000332),"return");
    No(s.QuestComplete(Op(),66312,1006215,-1),"letter required");
    Yes(s.QuestHandOver(Op(),66312,1006215),"letter");
    Yes(s.QuestComplete(Op(),66312,1006215,-1),"return report");
    Yes(s.QuestAccept(Op(),66313,1006215),"youths");
    var youths=order.Select(c=>1006221+"agm".IndexOf(c)).ToList();
    youths.Insert((Array.IndexOf(orders,order)+Array.IndexOf(new[]{"PGL","GLA","THM"},job))%4,1006224);
    int n=0;
    foreach(int youth in youths)
    {
        var talk=s.QuestTalk(Op(),66313,youth);
        Yes(talk,"youth");
        Need(talk.Entry!.Seq==(++n==4?255:1),"four interviews");
        No(s.QuestTalk(Op(),66313,youth),"duplicate youth");
    }
    Yes(s.QuestComplete(Op(),66313,1006215,0),"interviews report");
    accept=Op();
    Yes(s.QuestAccept(accept,66314,1006226),"Wilred offer");
    var stage=new Stage(1,14,66314,1,146);
    var meet=new Proof(stage,1,true,ActionKind.Talk,0,1006228,4253223);
    No(Send(meet with {Confirmed=false}),"unfinished talk");
    Yes(Send(meet),"Wilred ambush");
    var a=new Proof(stage,2,true,ActionKind.Defeat,1,2257,4279871,1984,Life:102);
    var b=new Proof(stage,2,true,ActionKind.Defeat,2,2258,4279874,1984,Life:103);
    if(order[0]>order[1]) (a,b)=(b,a);
    No(Send(a with {Instance=b.Instance}),"same name does not prove identity");
    Yes(Send(a),"first attacker");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(s.QuestTalk(Op(),66314,1006228),"second attacker still present");
    No(Send(a with {Ordinal=3,Life=104}),"same placement again");
    No(Send(b with {Ordinal=3,Life=a.Life}),"reused life");
    Yes(Send(b with {Ordinal=3}),"second attacker");
    Yes(s.QuestTalk(Op(),66314,1006228),"Wilred after ambush");
    Yes(s.QuestComplete(Op(),66314,1006215,0),"Wilred report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(66314),"ambush reload");
}

void CheckBeacon(string job,string order)
{
    const int id=66292, merchant=1006196;
    var s=Fresh(job,sylphTrial,oldTable,true);
    var accept=Op();
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    No(s.QuestAccept(Op(),id,merchant),"unconfigured beacon");
    Attach();
    Yes(s.QuestAccept(accept,id,merchant),"beacon offer");
    var stage=new Stage(1,12,id,1,145);
    var light=new Proof(stage,1,true,ActionKind.Ignite,0,2001965,4269998,Item:2000604);
    var death=new Proof(stage,2,true,ActionKind.Defeat,1,363,4279981,1997,Life:921);
    var loot=death with {Kind=ActionKind.Recover,Ordinal=3,Item=2000935};
    No(Send(death with {Ordinal=1}),"before beacon");
    No(Send(light with {Confirmed=false}),"cancel ignition");
    No(Send(light with {Item=2000935}),"amulet is not fuel");
    No(Send(light with {Instance=4279981}),"enemy is not beacon");
    Yes(Send(light),"ignite");
    No(Send(light with {Ordinal=2}),"already lit");
    No(s.QuestEventEnemyKill(Op(),id,4279981,1997),"no direct kill bypass");
    No(Send(death with {Life=0}),"no enemy life");
    No(Send(death with {Instance=4279982}),"wrong enemy placement");
    No(Send(loot with {Ordinal=2}),"early amulet");
    Yes(Send(death),"ambush defeat");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(s.QuestHandOver(Op(),id,merchant),"no amulet yet");
    No(Send(loot with {Life=922}),"wrong corpse");
    No(Send(loot with {Item=2000604}),"fuel is not amulet");
    No(Send(loot with {Context=stage with {Attempt=13}}),"wrong attempt");
    Yes(Send(loot),"recover amulet");
    No(Send(loot),"duplicate amulet");
    No(s.QuestComplete(Op(),id,merchant,-1),"trade before report");
    Yes(s.QuestHandOver(Op(),id,merchant),"amulet handover");
    Yes(s.QuestComplete(Op(),id,merchant,-1),"beacon report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),66293,merchant),"Little Ala Mhigo");
    Yes(s.QuestTalk(Op(),66293,1006211),"Little Ala Mhigo briefing");
    Yes(s.QuestComplete(Op(),66293,1006215,-1),"Gundobald");
    Yes(s.QuestAccept(Op(),66297,1006217),"three deliveries");
    int n=0;
    foreach(char c in order)
    {
        int soldier=1006702+"agm".IndexOf(c);
        var result=s.QuestHandOver(Op(),66297,soldier);
        Yes(result,"soldier delivery");
        Need(result.Entry!.Seq==(++n==3?255:1),"all soldiers required");
        No(s.QuestHandOver(Op(),66297,soldier),"repeat delivery");
        if(n==2) s=Fresh(job,plain,oldTable,true);
    }
    Yes(s.QuestComplete(Op(),66297,1006217,0),"soldier report");
    Yes(s.QuestAccept(Op(),66298,1006217),"soil");
    Yes(s.QuestComplete(Op(),66298,1006688,0),"soil report");
    Yes(s.QuestAccept(Op(),66299,1006688),"resistance");
    Yes(s.QuestTalk(Op(),66299,1007418),"resistance talk");
    Yes(s.QuestComplete(Op(),66299,1006219,-1),"resistance report");
    Yes(s.QuestAccept(Op(),66301,1000332),"forest spirits");
    No(s.QuestTalk(Op(),66301,1000327),"interviews in order");
    Yes(s.QuestTalk(Op(),66301,1006219),"Albreda");
    Yes(s.QuestTalk(Op(),66301,1000327),"second interview");
    Yes(s.QuestComplete(Op(),66301,1000332,-1),"forest spirits report");
    Yes(s.QuestAccept(Op(),66310,1000332),"antelope horns");
    for(int i=1;i<=4;i++)
    {
        var op=Op();
        var hit=s.QuestKill(op,4).Single(x=>x.Quest==66310);
        Need(hit.Seq==(i==4?2:1) && s.QuestKill(op,4).Single().Seq==hit.Seq,"four horns");
        if(i==2) s=Fresh(job,plain,oldTable,true);
    }
    No(s.QuestHandOver(Op(),66310,1000590),"wrong first delivery");
    Yes(s.QuestHandOver(Op(),66310,1000332),"horn delivery");
    Yes(s.QuestHandOver(Op(),66310,1000590),"Buscarron delivery");
    No(s.QuestComplete(Op(),66310,1006680,0),"final trade required");
    Yes(s.QuestHandOver(Op(),66310,1006680),"apothecary delivery");
    Yes(s.QuestComplete(Op(),66310,1006680,0),"apothecary report");
    var snapshot=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(new[]{id,66293,66297,66298,66299,66301,66310}.All(snapshot.Completed.Contains),"beacon route reload");
}

void CheckForestReturn(string job,string order)
{
    var s=Fresh(job,sylphTrial,oldTable,true);
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    var accept=Op();
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),p.Context.Quest);
    }
    No(s.QuestAccept(Op(),66280,1000580),"gift first");
    Yes(s.QuestAccept(Op(),66279,1000590),"gift offer");
    No(s.QuestComplete(Op(),66279,1000576,0),"gift required");
    Yes(s.QuestHandOver(Op(),66279,1000576),"rose oil");
    Yes(s.QuestComplete(Op(),66279,1000576,0),"gift report");
    const string tradeFlag="OF_QUEST_REPORT_TRADE";
    var tradeBefore=Environment.GetEnvironmentVariable(tradeFlag);
    try
    {
        Environment.SetEnvironmentVariable(tradeFlag,"0");
        Need(s.QuestAccept(Op(),66280,1000580).Reason=="station-not-configured","disabled letter trade");
    }
    finally { Environment.SetEnvironmentVariable(tradeFlag,tradeBefore); }
    Yes(s.QuestAccept(accept,66280,1000580),"Ramuh briefing");
    var look=new Proof(new Stage(1,10,66280,1,152),1,true,ActionKind.EmoteInRange,22,5010000,4323294);
    No(Send(look with {Kind=ActionKind.EnterRange}),"arrival alone");
    No(Send(look with {Slot=11}),"dance is not lookout");
    No(Send(look with {Instance=4323366}),"todo marker");
    No(Send(look with {Target=2001957,Instance=4269047}),"not a click");
    No(s.QuestEmote(Op(),66280,1000580,22),"not an NPC emote");
    Yes(Send(look),"lookout at marked range");
    No(Send(look),"duplicate lookout");
    try
    {
        Environment.SetEnvironmentVariable(tradeFlag,"0");
        No(s.QuestComplete(Op(),66280,1000168,-1),"disabled trade cannot skip letter");
    }
    finally { Environment.SetEnvironmentVariable(tradeFlag,tradeBefore); }
    No(s.QuestComplete(Op(),66280,1000168,-1),"letter required");
    No(s.QuestHandOver(Op(),66280,1000580),"wrong letter receiver");
    Yes(s.QuestHandOver(Op(),66280,1000168),"sylph letter");
    Yes(s.QuestComplete(Op(),66280,1000168,-1),"Ramuh report");
    accept=Op();
    Yes(s.QuestAccept(accept,66282,1000168),"return offer");
    var entry=new Proof(new Stage(1,11,66282,2,212),1,true,ActionKind.EnterTerritory,0,5020000,212);
    var film=entry with {Ordinal=2,Kind=ActionKind.SceneFinished,Slot=3,Instance=96};
    No(Send(entry),"talk to Tataru first");
    Yes(s.QuestTalk(Op(),66282,1003785),"Tataru");
    No(Send(film with {Ordinal=1}),"entry required");
    No(Send(entry with {Context=entry.Context with {Zone=140}}),"outside Sands");
    Yes(Send(entry),"Sands entry");
    No(s.QuestComplete(Op(),66282,1006688,-1),"need scene");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(Send(film with {Instance=240}),"wrong movie");
    No(Send(film with {Confirmed=false}),"scene open");
    Yes(Send(film),"Sands scene");
    var report=s.QuestComplete(Op(),66282,1006688,-1);
    Yes(report,"Minfilia report");
    Need(report.Reward!.Items.Single(i=>i.ItemId==30362).Count==33,"Vesper Bay tickets");
    No(s.QuestComplete(Op(),66282,1006688,-1),"no duplicate tickets");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),66283,1006688),"next quest available");
    Yes(s.QuestTalk(Op(),66283,1004576),"Swift");
    Yes(s.QuestComplete(Op(),66283,1006196,-1),"bridge report");
    Yes(s.QuestAccept(Op(),66284,1006196),"merchant interviews");
    int count=0;
    foreach(char c in order)
    {
        int merchant=1006204+"agm".IndexOf(c);
        var talk=s.QuestTalk(Op(),66284,merchant);
        Yes(talk,"merchant");
        Need(talk.Entry!.Seq==(++count==3?255:1),"all three merchants required");
        No(s.QuestTalk(Op(),66284,merchant),"duplicate interview");
    }
    Yes(s.QuestComplete(Op(),66284,1006196,-1),"merchant report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(66284),"bridge persisted");
}

void CheckForestDuty(string job,bool manor,string order)
{
    int id=manor?66337:66050, issuer=manor?1006263:1000590, cfc=manor?6:1;
    int territory=manor?1040:1039, finalName=manor?422:444, outside=manor?148:153;
    var s=Fresh(job,sylphTrial,oldTable,true);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    var accept=Op();
    QuestOutcome Send(Proof proof)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,proof);
        return s.QuestStationReceipt(Op(),id);
    }
    long tick=0;
    var host=new DutyHost(manor?manorCatalog:dutyData,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,job=="GLA"?"tank":"damage",snap.Level,DutyHost.UnlockQuests(snap).ToList(),
            manor?(148,-576.115,68.156,69.422,0.0):(153,-89.464,3.305,-168.898,0.0));
    });
    JsonNode Duty(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=name,["cfc"]=cfc,["answer"]=answer},++tick))!;
    var scene=new Proof(new Stage(1,9,id,3,outside),1,true,ActionKind.SceneFinished,4,5020000,territory);
    No(s.QuestAccept(Op(),id,issuer),"no configured scene reader");
    Attach();
    Yes(s.QuestAccept(accept,id,issuer),"forest duty offer");
    Need((string?)Duty("register")["reason"]=="duty-locked","forest duty briefing needed");
    No(s.QuestDutyCleared(Op(),cfc),"no early clear");
    if(manor)
    {
        No(s.QuestInteract(Op(),id,2001999),"missing gate placement");
        No(s.QuestInteract(Op(),id,2001999,4273866),"wrong gate");
        Yes(s.QuestInteract(Op(),id,2001999,4273865),"manor gate");
    }
    else Yes(s.QuestTalk(Op(),id,1000393),"forest duty unlock");
    No(Send(scene),"no scene before clear");
    No(s.QuestDutyCleared(Op(),2),"wrong dungeon");
    Need((string?)Duty("register")["action"]=="ready","forest duty ready");
    Need((bool)Duty("commence","withdraw")["accepted"]! && host.Active==null && Seq()==2,"withdraw");
    Need((string?)Duty("register")["action"]=="ready","forest duty requeue");
    var enter=Duty("commence");
    Need((int)enter["territory"]! ==territory && enter["party"]!.AsArray().Count==4,"forest duty party");
    Need(host.OnInstanceDefeat(1038,finalName,false,++tick)==null && host.OnInstanceDefeat(territory,finalName,true,++tick)==null &&
        host.OnInstanceDefeat(territory,101,false,++tick)==null && Seq()==2,"invalid final");
    if(manor)
    {
        var raw=JsonSerializer.SerializeToNode(host.Handle(new JsonObject {["type"]="duty-op",["op"]="event",
            ["kind"]="boss-down",["bnpcName"]=422},++tick));
        Need((string?)raw!["reason"]=="manor-placement-required" &&
            host.OnInstanceDefeat(1040,422,false,++tick)==null &&
            host.OnInstanceDefeat(1040,422,false,++tick,3632938,14504)==null &&
            host.OnInstanceDefeat(1040,422,false,++tick,3632939,255)==null &&
            host.OnInstanceDefeat(1040,422,true,++tick,3632938,255)==null && Seq()==2,"manor identity");
    }
    object? Final()=>host.OnInstanceDefeat(territory,finalName,false,++tick,
        manor?manorBoss.InstanceId:0,manor?manorBoss.BNpcBaseId:0);
    object? result=null;
    if(manor && order=="agm")
    {
        Need(host.Active!.BossDown(finalName)!=null,"manor rejects name only");
        FightTrial(s,job,host.Active!,6,[],(site,nameId,basis)=>
            result=host.OnInstanceDefeat(territory,nameId,false,++tick,site,basis));
    }
    else result=Final();
    var award=JsonSerializer.SerializeToNode(result)!;
    Need((string?)award["action"]=="award" && (int)award["cfc"]! ==cfc && host.Active?.Phase==DutyPhase.Cleared,"forest duty final");
    var quests=new QuestHost(s,_=>Op(),_=>{});
    JsonNode Credit()=>JsonSerializer.SerializeToNode(quests.Handle(new JsonObject
        {["type"]="quest-op",["ctx"]=0L,["op"]="duty-cleared",["cfcId"]=(int)award["cfc"]!}))!;
    Need((bool)Credit()["accepted"]! && Seq()==3 && !(bool)Credit()["accepted"]! &&
        Final()==null,"one forest duty clear");
    var exit=Duty("leave");
    Need((string?)exit["action"]=="return" && (int)exit["returnTerritory"]! ==outside &&
        (double)exit["x"]! ==(manor?-576.115:-89.464) && host.Active==null,"Shroud return");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    Need(Seq()==3 && host.Unlocked().Contains(cfc),"awaiting post-duty scene");
    No(s.QuestComplete(Op(),id,manor?1006688:issuer,manor?-1:0),"cannot skip scene receipt");
    No(Send(scene with {Confirmed=false}),"scene unfinished");
    No(Send(scene with {Slot=3}),"wrong scene");
    No(Send(scene with {Target=1000393}),"wrong listener");
    No(Send(scene with {Instance=1038}),"wrong instance");
    Yes(Send(scene),"confirmed scene");
    No(Send(scene),"duplicate scene");
    if(manor)
    {
        Need(Seq()==4,"manor debrief required");
        No(s.QuestComplete(Op(),id,1006688,-1),"no early report");
        Yes(s.QuestTalk(Op(),id,1006263),"manor debrief");
    }
    Need(Seq()==255,"forest duty report ready");
    Yes(s.QuestComplete(Op(),id,manor?1006688:issuer,manor?-1:0),"forest duty report");
    s=Fresh(job,plain,oldTable,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && host.Unlocked().Contains(cfc),"forest duty persisted");
}

void CheckPursuit(string job)
{
    const int id=69398,actor=1006201,finalNpc=1006203;
    var s=Fresh(job,sylphTrial,oldTable,true);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    var accept=Op();
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    Yes(s.QuestAccept(accept,id,1000590),"pursuit offer");
    var talk=new Proof(new Stage(1,9,id,2,153),1,true,ActionKind.Talk,0,actor,4250811);
    var kill=new Proof(talk.Context,2,true,ActionKind.Defeat,1,62,4293402,59,Life:71);
    No(Send(talk),"before first sighting");
    Yes(s.QuestTalk(Op(),id,1006199),"first sighting");
    No(Send(kill with {Ordinal=1}),"no premature kill");
    No(Send(talk with {Instance=4250774}),"wrong pursuit placement");
    Yes(Send(talk),"call the guard");
    Need(Seq()==2,"must defeat guard");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(s.QuestTalk(Op(),id,actor),"no guard bypass");
    No(Send(kill with {Instance=4293092}),"QB13 enemy is not field enemy");
    No(Send(kill with {Life=0}),"no defeat evidence");
    Yes(Send(kill),"field defeat");
    No(Send(kill),"no repeated defeat");
    var table=new Dictionary<int,QuestBattleInstanceDef>{{id,chaseDef with {Waive=true}}};
    QuestBattleInstanceHost Host()=>new(table,sylphTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true,
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==232 && def.Cfc==311 && def.HostTerritoryId==153 &&
                story.Enemies.Count()==8,"QB13 instance");
            return (null,new QuestBattleSpot(153,1,2,3,0));
        }
    };
    StationTrial Trial(QuestBattleInstanceHost h)=>new(StationTrial.Parse(null,"instance",""),sylphTrial,s,_=>Op(),_=>{}) {Instance=h};
    Need(Seq()==3,"pursuit interview");
    No(Trial(Host()).BattleEnter(id,13,actor,0,4250811),"legacy seq3");
    Yes(s.QuestTalk(Op(),id,actor),"pursuit continuation");
    No(s.QuestTalk(Op(),id,finalNpc),"no QB13 bypass");
    table[id]=chaseDef;
    Need(Trial(Host()).BattleCheck(id,13,finalNpc,0,4250774).Reason=="quest-battle-disabled","QB13 closed");
    table[id]=chaseDef with {Waive=true};
    foreach(string outcome in new[]{"lost","won"})
    {
        var battle=Host();
        var st=Trial(battle);
        No(st.BattleEnter(id,13,actor,0,4250811),"previous actor");
        Yes(st.BattleEnter(id,13,finalNpc,0,4250774),"QB13 enter");
        Need(battle.TakePendingEnter()!=null && Seq()==4,"pending QB13");
        var r=battle.Result(outcome)!.Value;
        Need(r.Quest.Count==(outcome=="won"?1:0) && r.Quest.All(x=>x.Accepted),"QB13 result");
        Need(battle.Result("won")==null && battle.Return()!=null,"QB13 return");
        s=Fresh(job,sylphTrial,oldTable,true);
        Need(Seq()==(outcome=="won"?255:4),"QB13 reload");
    }
    Yes(s.QuestComplete(Op(),id,1000590,-1),"pursuit report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"pursuit reload");
}

void CheckTavern(string job)
{
    const int id=69395, barkeep=1000590, trader=1006193;
    var s=Fresh(job,sylphTrial,oldTable,true);
    Yes(s.QuestAccept(Op(),66261,1000580),"chief");
    No(s.QuestTalk(Op(),66261,1000734),"ranch second");
    Yes(s.QuestTalk(Op(),66261,1000168),"Adders");
    Yes(s.QuestTalk(Op(),66261,1000734),"ranch");
    Yes(s.QuestComplete(Op(),66261,barkeep,-1),"chief report");
    RunService.StationReceipt? receipt=null;
    s.AttachStationReceipts((op,qid)=>receipt,true);
    var accept=Op();
    Yes(s.QuestAccept(accept,id,barkeep),"tavern offer");
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    var use=new Proof(new Stage(1,7,id,1,153),1,true,ActionKind.UseOnNpc,0,1002934,3767183,Item:2003006);
    No(s.QuestTalk(Op(),id,1002934),"opening inventory is not item use");
    No(Send(use with {Confirmed=false}),"cancel");
    No(Send(use with {Target=1002935}),"wrong drunk");
    No(Send(use with {Instance=0}),"missing placement");
    No(Send(use with {Item=2000571}),"wrong quest item");
    No(s.QuestComplete(Op(),id,barkeep,-1),"before use");
    var used=Send(use);
    Yes(used,"tavern use");
    Need(Project(use.Context,[use],true) is {AL:1,ThresholdReached:true} && used.Entry!.Seq==255 && !used.Entry.Counters.ContainsKey("UI8AL"),"tavern objective");
    No(Send(use),"duplicate use");
    s=Fresh(job,sylphTrial,oldTable,true);
    Yes(s.QuestComplete(Op(),id,barkeep,-1),"tavern report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),69396,barkeep),"keepsake");
    Yes(s.QuestTalk(Op(),69396,1003272),"market");
    No(s.QuestTalk(Op(),69396,1001208),"trade required");
    Yes(s.QuestHandOver(Op(),69396,1001208),"deliver");
    Yes(s.QuestTalk(Op(),69396,1007721),"docks");
    Yes(s.QuestTalk(Op(),69396,1003393),"Aleport");
    No(s.QuestComplete(Op(),69396,trader,0),"before keepsake");
    Yes(s.QuestHandOver(Op(),69396,trader),"keepsake delivery");
    Yes(s.QuestComplete(Op(),69396,trader,0),"keepsake report");
    Yes(s.QuestAccept(Op(),69397,trader),"wine");
    Need(!s.QuestKill(Op(),33).Any(x=>x.Quest==69397),"not a coeurl");
    for(int i=1;i<=3;i++)
    {
        var death=Op();
        var e=s.QuestKill(death,28).Single(x=>x.Quest==69397);
        Need(e.Seq==(i==3?255:1) && s.QuestKill(death,28).Single().Seq==e.Seq,"coeurl count");
    }
    Yes(s.QuestHandOver(Op(),69397,trader),"wine ingredients");
    Yes(s.QuestComplete(Op(),69397,trader,-1),"wine report");
    Yes(s.QuestAccept(Op(),66273,trader),"friendship");
    Yes(s.QuestHandOver(Op(),66273,barkeep),"friendship delivery");
    Yes(s.QuestComplete(Op(),66273,barkeep,0),"friendship report");
    var snapshot=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(new[]{66261,id,69396,69397,66273}.All(snapshot.Completed.Contains),"tavern reload");
}

void CheckClaxio(string job)
{
    const int id=66260, npc=1002998, site=3853930, elder=1000580;
    var s=Fresh(job,sylphTrial,oldTable,true);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
    Yes(s.QuestAccept(Op(),id,elder),"Claxio offer");
    Yes(s.QuestTalk(Op(),id,1002937),"Claxio witness");
    var table=new Dictionary<int,QuestBattleInstanceDef>{{id,claxioDef}};
    QuestBattleInstanceHost Host(string tokens)=>new(table,sylphTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(tokens))
    {
        DutyOn=()=>true,
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==303 && def.Cfc==350 && def.HostTerritoryId==152 &&
                 story.Enemies.Count()==11,"Claxio instance");
            return (null,new QuestBattleSpot(152,1,2,3,0));
        }
    };
    StationTrial Trial(QuestBattleInstanceHost h)=>new(StationTrial.Parse(null,"instance",""),sylphTrial,s,_=>Op(),_=>{}) {Instance=h};
    var strict=Trial(Host(""));
    table[id]=claxioDef with {Waive=true};
    No(Trial(Host("names=candidate")).BattleEnter(id,57,elder,0,1146516),"no legacy seq2 entry");
    Yes(s.QuestTalk(Op(),id,elder),"Claxio search");
    No(s.QuestTalk(Op(),id,npc),"no dialogue bypass");
    No(s.QuestComplete(Op(),id,elder,-1),"before rescue");
    Need(strict.BattleCheck(id,57,npc,0,site).Reason=="quest-battle-enemies-unbound","Claxio name gate");
    table[id]=claxioDef;
    Need(strict.BattleCheck(id,57,npc,0,site).Reason=="quest-battle-disabled","Claxio closed");
    table[id]=claxioDef with {Waive=true};
    foreach(string outcome in new[]{"lost","won"})
    {
        var battle=Host("names=candidate");
        var st=Trial(battle);
        No(st.BattleEnter(id,57,elder,0,1146516),"elder is not Claxio");
        No(st.BattleEnter(id,57,0,2002270,0),"not a web");
        Yes(st.BattleEnter(id,57,npc,0,site),"Claxio enter");
        Need(Seq()==3 && battle.TakePendingEnter()!=null,"Claxio pending");
        var r=battle.Result(outcome)!.Value;
        Need(r.Quest.Count==(outcome=="won"?1:0) && r.Quest.All(x=>x.Accepted),"Claxio result");
        Need(battle.Result("won")==null && battle.Return()!=null,"Claxio return");
        s=Fresh(job,sylphTrial,oldTable,true);
        Need(Seq()==(outcome=="won"?255:3),"Claxio reload");
    }
    Yes(s.QuestComplete(Op(),id,elder,-1),"Claxio report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"Claxio persistence");
}

void CheckSupply(string job,string order)
{
    const int id=66255,npc=1000580;
    var s=Fresh(job,sylphTrial,oldTable,true);
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    var accept=Op();
    Yes(s.QuestAccept(accept,id,npc),"supply request");
    int[] villagers=[1000585,1000277,1000553,1000545];
    var stage=new Stage(1,6,id,3,152);
    QuestOutcome Send(Proof proof)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,proof);
        return s.QuestStationReceipt(Op(),id);
    }
    var range=new Proof(stage,1,true,ActionKind.EnterRange,0,0,4289786);
    int[] sequence=order.Select(c=>"agm".IndexOf(c)).Append(3).ToArray();
    if(job=="PGL") Array.Reverse(sequence);
    int n=0;
    foreach(int i in sequence)
    {
        var answer=s.QuestTalk(Op(),id,villagers[i]);
        Yes(answer,"witness");
        Need(answer.Entry!.Seq==(++n==4?2:1),"four witnesses");
        No(s.QuestTalk(Op(),id,villagers[i]),"repeat witness");
    }
    No(Send(range),"before Komuxio");
    Yes(s.QuestTalk(Op(),id,npc),"mark site");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(Send(range with {Instance=4268643}),"box is not range");
    No(s.QuestEventEnemyKill(Op(),id,4278151,58),"no direct kill bypass");
    Yes(Send(range),"forest site");
    var find=new Proof(stage,6,true,ActionKind.Recover,0,2001918,4268643,Item:2000578);
    int[] places=[4278151,4278153,4278162,4278167];
    n=1;
    foreach(int i in sequence)
    {
        var death=new Proof(stage,++n,true,ActionKind.Defeat,i,1895+i,places[i],58+i,Life:31+i);
        No(Send(find with {Ordinal=n}),"no early list");
        No(Send(death with {Instance=places[(i+1)%4]}),"crossed enemy");
        if(n>2) No(Send(death with {Life=31+sequence[0]}),"reused life");
        Yes(Send(death),"forest enemy");
        if(n==3){s=Fresh(job,sylphTrial,oldTable,true); Attach();}
        No(Send(death with {Ordinal=n+1,Life=99}),"duplicate enemy");
    }
    No(s.QuestHandOver(Op(),id,npc),"no list from kills alone");
    No(Send(find with {Target=2002280,Instance=4289810}),"untargetable neighbour");
    No(Send(find with {Confirmed=false}),"no recovery");
    var supply=Send(find);
    Yes(supply,"supply list");
    Need(supply.Entry!.Seq==255 && supply.Entry.Counters["UI8BH"]==1,"one supply list");
    No(s.QuestComplete(Op(),id,npc,0),"list handover required");
    Yes(s.QuestHandOver(Op(),id,npc),"deliver list");
    Yes(s.QuestComplete(Op(),id,npc,0),"supply report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"supply persisted");
}

void CheckMushrooms(string job,string order)
{
    const int id=69394;
    var s=Fresh(job,sylphTrial,oldTable,true);
    Yes(s.QuestAccept(Op(),id,1006675),"forest friend");
    Yes(s.QuestTalk(Op(),id,1000584),"forest objectives");
    No(s.QuestInteract(Op(),id,2001913,4268627),"crossed mushroom site");
    No(s.QuestInteract(Op(),id,2001914),"missing mushroom site");
    int n=0;
    void Kill(int enemy)
    {
        var result=s.QuestKill(Op(),enemy).Single(x=>x.Quest==id);
        Need(result.Seq==(++n==5?255:2) && !s.QuestKill(Op(),enemy).Any(x=>x.Quest==id),"species count");
    }
    int before=job=="GLA"?2:job=="THM"?1:0;
    if(before>0) Kill(223);
    if(before==2) Kill(2157);
    int collected=0;
    foreach(char c in order)
    {
        int i="agm".IndexOf(c);
        var get=s.QuestInteract(Op(),id,2001913+i,4268626+i);
        Yes(get,"collect mushroom");
        var e=get.Entry!;
        Need(e.Seq==(++n==5?255:2),"still missing kills or mushrooms");
        collected++;
        if(n<5) Need(e.Counters["UI8AL"]==collected && e.Counters["UI8CH"]==collected,"mushroom quantity");
        s=Fresh(job,sylphTrial,oldTable,true);
        No(s.QuestInteract(Op(),id,2001913+i,4268626+i),"repeat after reload");
        if(n<5) No(s.QuestHandOver(Op(),id,1000580),"missing objective");
    }
    if(before==0) Kill(223);
    if(before<2) Kill(2157);
    No(s.QuestComplete(Op(),id,1000580,-1),"must hand over three mushrooms");
    Yes(s.QuestHandOver(Op(),id,1000580),"three mushrooms");
    Yes(s.QuestComplete(Op(),id,1000580,-1),"forest friend report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"forest persisted");
}

void CheckSylph(string job,string order)
{
    const int id=66246, giver=1000540;
    var s=Fresh(job,sylphTrial,oldTable,true);
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    var accept=Op();
    Yes(s.QuestAccept(accept,id,giver),"milkroot request");
    var stage=new Stage(1,5,id,2,152);
    QuestOutcome Send(Proof proof)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,proof);
        return s.QuestStationReceipt(Op(),id);
    }
    var use=new Proof(stage,1,true,ActionKind.ApplyLiquid,0,2001902,4268415,Item:2000571);
    var death=new Proof(stage,2,true,ActionKind.Defeat,1,33,4277224,33,Life:91);
    var drop=death with {Ordinal=3,Kind=ActionKind.Recover,Item=2000831};
    No(Send(use),"before Rosa");
    var start=s.QuestTalk(Op(),id,1000766);
    Yes(start,"Rosa");
    Need(start.Entry!.Counters["UI8BH"]==1 && start.Entry.Counters["UI8BL"]==0,"liquid only");
    No(s.QuestInteract(Op(),id,2001902,4268415),"object alone");
    No(Send(death with {Ordinal=1}),"no defeat before use");
    No(Send(use with {Item=2000831}),"wrong consumable");
    No(Send(use with {Instance=4277224}),"wrong site");
    var used=Send(use);
    Yes(used,"use liquid");
    Need(used.Entry!.Counters["UI8BH"]==0,"consumed liquid");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(Send(use with {Ordinal=2}),"duplicate use");
    No(Send(drop with {Ordinal=2}),"drop before death");
    No(s.QuestEventEnemyKill(Op(),id,4277224,33),"bypass recovery");
    No(Send(death with {Life=0}),"missing life");
    Yes(Send(death),"confirmed defeat");
    No(s.QuestHandOver(Op(),id,giver),"no root yet");
    s=Fresh(job,sylphTrial,oldTable,true);
    Attach();
    No(Send(drop with {Confirmed=false}),"unconfirmed drop");
    No(Send(drop with {Life=92}),"other life");
    var got=Send(drop);
    Yes(got,"milkroot");
    Need(got.Entry!.Seq==255 && got.Entry.Counters["UI8BH"]==0 && got.Entry.Counters["UI8BL"]==1,"only root");
    No(Send(drop),"duplicate drop");
    No(s.QuestComplete(Op(),id,giver,-1),"trade first");
    Yes(s.QuestHandOver(Op(),id,giver),"root trade");
    Yes(s.QuestComplete(Op(),id,giver,-1),"root report");

    Yes(s.QuestAccept(Op(),66251,giver),"first contact");
    Yes(s.QuestTalk(Op(),66251,1006188),"travel briefing");
    No(s.QuestEmote(Op(),66251,1000580,11),"need to greet");
    Yes(s.QuestTalk(Op(),66251,1000580),"Komuxio");
    No(s.QuestEmote(Op(),66251,1000580,10),"wrong emote");
    Yes(s.QuestEmote(Op(),66251,1000580,11),"dance");
    Yes(s.QuestComplete(Op(),66251,1000580,0),"first contact report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),69393,1006674),"three dances");
    No(s.QuestEmote(Op(),69393,1000580,11),"previous NPC");
    int count=0;
    foreach(char c in order)
    {
        int npc=new[]{1000563,1000576,1000587}["agm".IndexOf(c)];
        No(s.QuestEmote(Op(),69393,npc,10),"wrong gesture");
        var dance=s.QuestEmote(Op(),69393,npc,11);
        Yes(dance,"dance with sylph");
        Need(dance.Entry!.Seq==(++count==3?255:1),"three distinct sylphs");
        s=Fresh(job,plain,oldTable,true);
        No(s.QuestEmote(Op(),69393,npc,11),"duplicate dance");
    }
    Yes(s.QuestComplete(Op(),69393,1006674,-1),"dance report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(69393),"dance persisted");
}

void CheckHawthorne(string job,string order,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,plain,oldTable,true):resume();
    var s=Reopen();
    if(resume!=null)
    {
        No(s.QuestAccept(Op(),69392,1000168),"missing company report");
        No(s.QuestAccept(Op(),66245,1000540),"missing arrival");
    }
    Yes(s.QuestAccept(Op(),66049,1005128),"any completed company route");
    Yes(s.QuestComplete(Op(),66049,1000168,-1),"Vorsaile");
    s=Reopen();
    Yes(s.QuestAccept(Op(),69392,1000168),"nectar route");
    No(s.QuestComplete(Op(),69392,1006188,-1),"need pier briefing");
    Yes(s.QuestTalk(Op(),69392,1000257),"pier briefing");
    Yes(s.QuestComplete(Op(),69392,1006188,-1),"Hawthorne arrival");
    s=Reopen();
    const int id=66245;
    Yes(s.QuestAccept(Op(),id,1000540),"greetings");
    var heard=new HashSet<char>();
    foreach(char c in order)
    {
        int npc=new[]{1000615,1000557,1000553}["agm".IndexOf(c)];
        var talk=s.QuestTalk(Op(),id,npc);
        Yes(talk,"Hawthorne interview");
        heard.Add(c);
        s=Reopen();
        No(s.QuestTalk(Op(),id,npc),"repeated interview");
        var entry=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        if(heard.Count<3)
        {
            Need(entry.Seq==1 && entry.Counters.GetValueOrDefault("UI8AL")== (heard.Contains('a')?1:0)
                && entry.Counters.GetValueOrDefault("UI8BH")== (heard.Contains('g')?1:0)
                && entry.Counters.GetValueOrDefault("UI8BL")== (heard.Contains('m')?1:0),"three greeting flags");
            No(s.QuestComplete(Op(),id,1000540,-1),"interview incomplete");
        }
        else Need(entry.Seq==255,"three greetings");
    }
    Yes(s.QuestComplete(Op(),id,1000540,-1),"greetings report");
    var saved=Reopen().GetQuestSnapshot(Op());
    Need(new[]{66049,69392,66245}.All(saved.Completed.Contains),"Hawthorne reload");
}

void CheckSpeeches(string job,string order)
{
    const int id=66047;
    var s=Fresh(job,speechTrial,oldTable,true);
    Yes(s.QuestAccept(Op(),id,1005116),"speech offer");
    No(s.QuestTalk(Op(),id,1001029),"Tataru first");
    Yes(s.QuestTalk(Op(),id,1003785),"Tataru");
    No(s.QuestInteract(Op(),id,2001690,4106943),"wrong city");
    No(s.QuestInteract(Op(),id,2001691),"missing city placement");
    No(s.QuestTalk(Op(),id,1004885),"company representative is not a speech");
    var prior=Environment.GetEnvironmentVariable(QuestVars.CompleteSwitch);
    try
    {
        Environment.SetEnvironmentVariable(QuestVars.CompleteSwitch,"first");
        No(s.QuestTalk(Op(),id,1001029),"no single-target shortcut via NPC");
        No(s.QuestInteract(Op(),id,2001690,4106969),"no single-target shortcut via object");
    }
    finally { Environment.SetEnvironmentVariable(QuestVars.CompleteSwitch,prior); }
    QuestOutcome Hear(char c)=>c switch
    {
        'a'=>s.QuestTalk(Op(),id,1001029),
        'g'=>s.QuestInteract(Op(),id,2001690,4106969),
        'm'=>s.QuestInteract(Op(),id,2001691,4106943),
        _=>throw new InvalidDataException("order")
    };
    var heard=new HashSet<char>();
    foreach(char c in order)
    {
        var result=Hear(c);
        Yes(result,"speech "+c);
        heard.Add(c);
        s=Fresh(job,speechTrial,oldTable,true);
        No(Hear(c),"repeat speech");
        var entry=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        if(heard.Count<3)
        {
            Need(entry.Seq==2 && entry.Counters.GetValueOrDefault("UI8AL")== (heard.Contains('a')?1:0)
                && entry.Counters.GetValueOrDefault("UI8BH")== (heard.Contains('g')?1:0)
                && entry.Counters.GetValueOrDefault("UI8BL")== (heard.Contains('m')?1:0),"independent speech flags");
            No(s.QuestComplete(Op(),id,1005122,-1),"missing speech");
        }
        else Need(entry.Seq==255,"all speeches");
    }
    No(s.QuestComplete(Op(),id,1005116,-1),"different receiver");
    Yes(s.QuestComplete(Op(),id,1005122,-1),"speech report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"speech persistence");
}

// Exercise the field and the existing mixed objective definition without registering
// the quest in the live catalog. This test does not claim client gathering scenes.
void CheckForestSites()
{
    const int id=69394,zone=152;
    const string job="PGL";
    Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
    Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","1");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS","1");
    var doc=JsonNode.Parse(File.ReadAllBytes(original))!.AsObject();
    var row=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/definitions-e25d.json")))!
        ["quests"]!.AsArray().Single(r=>(int)r!["questId"]! ==id)!;
    doc["quests"]!.AsArray().Add(row.DeepClone());
    var file=Path.Combine(sandbox,"forest-sites.json");
    File.WriteAllText(file,doc.ToJsonString());
    var cat=QuestCatalog.LoadTrial(file,original);
    var s=Fresh(job,cat,null);
    RouteLevel(s,job,21);
    EquipTrialKit(s,job,21);
    s.QuestGrant(Op(),[69393]);
    Yes(s.QuestAccept(Op(),id,1006675),"forest sites offer");
    Yes(s.QuestTalk(Op(),id,1000584),"forest sites briefing");
    var map=manorMaps.FieldMaps[zone];
    var host=new QuestHost(s,_=>Op(),Console.WriteLine);
    foreach(var (basis,name) in new[]{(7,7),(7,2157),(179,223)})
        ForestFight(s,job,basis,name,(_,_)=>host,false);
    var objects=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/npcs/152.json")))!["eobjs"]!.AsArray();
    for(int i=0;i<3;i++)
    {
        int obj=2001913+i,site=4268626+i;
        var placed=objects.Single(x=>(int)x!["instanceId"]! ==site)!;
        var p=placed["position"]!;
        var point=new System.Numerics.Vector3((float)p[0]!, (float)p[1]!, (float)p[2]!);
        var floor=Reimagined.Server.FieldTerritory.Stand(map.Collision,point,1.5f,5f);
        Need((int)placed["eobjBaseId"]! ==obj && (string)placed["layer"]! =="QST_GaiUsa104" &&
            floor!=null && System.Numerics.Vector3.Distance(floor.Value,point)<6,"red mushroom "+site);
        No(s.QuestInteract(Op(),id,obj,4268626+(i+1)%3),"wrong mushroom");
        Yes(s.QuestInteract(Op(),id,obj,site),"pick mushroom");
        s=Fresh(job,cat,null,true);
        No(s.QuestInteract(Op(),id,obj,site),"duplicate mushroom");
        Console.WriteLine($"PASS mushroom {site} floor={floor}");
    }
    Yes(s.QuestHandOver(Op(),id,1000580),"forest delivery");
    Yes(s.QuestComplete(Op(),id,1000580,-1),"forest report");
    Need(Fresh(job,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(id),"forest report persisted");
}

void ForestFight(RunService s,string job,int basis,int name,
    Func<Reimagined.Server.FieldWorlds,System.Numerics.Vector3,QuestHost> bind,bool trial,int zone=152,int position=0)
{
    const string actor="test-character";
    var map=manorMaps.FieldMaps[zone];
    var path=Path.Combine(root,$"data/original-client/spawns/{zone}.json");
    var area=Reimagined.Server.FieldTerritory.Load(map,root,[],datasetPath:path);
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    var matches=area.Spawns.Where(m=>m.BNpcBaseId==basis && m.BNpcNameId==name).OrderBy(m=>m.InstanceId).ToArray();
    Need(matches.Length>0,"no grounded forest target "+name);
    if(zone==139) Need(matches.Length>=3,"not enough grounded coeurls");
    if(zone==155 && basis==132 && name==114)
        Need(matches.Take(3).Select(m=>m.InstanceId).Distinct().Count()==3,"three distinct grounded ice sprites");
    if(zone==137 && name==396)
        Need(matches.Take(5).Select(m=>m.InstanceId).Distinct().Count()==5,"five distinct grounded swarms");
    var target=matches[position%matches.Length];
    var field=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        z=>z==zone?path:null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"mushrooms-"+name+"-"+Op().Id};
    var career=s.GetCharacter("test-owner",actor).Career;
    long tick=1;
    field.EnterAt(career,zone,target.Home,0,tick);
    while(tick<60*180 && !field.KillEvents.Any(k=>k.MonsterId==target.Id))
    {
        field.Tick(++tick);
        if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==target.Id))
            field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=target.Id}),tick,out _);
    }
    var death=field.KillEvents.SingleOrDefault(k=>k.MonsterId==target.Id);
    Need(death!=null && death.BNpcNameId==name && death.TerritoryId==zone,"field death "+name);
    var key=target.Id+"-"+death!.Generation;
    var host=bind(field,target.Home);
    Need(!trial || !host.OnEnemyDefeated(name,key+"x",target.Id).Any(),"invalid death key");
    var updates=host.OnEnemyDefeated(name,key,target.Id);
    Need(updates.Count==(name==7?0:1) && !host.OnEnemyDefeated(name,key,target.Id).Any(),"field credit "+name);
    field.Leave(actor,"forest-sites",tick);
    Console.WriteLine($"PASS forest {basis}/{name} grounded={matches.Length} site={target.InstanceId} credit={updates.Count}");
}

QuestCatalog MissionCatalog()
{
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69415");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"mission-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","0");
    Need(Read("off").Find(69415)==null && plain.Find(69415)==null,"mission off");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
    var cat=Read("on");
    Need(cat.Find(69415) is {IsTrial:true},"mission trial");
    var log=new ClientQuestLog();
    log.Completed.Add(69414);
    log.Active.Add(66881,new QuestProgress {Seq=1});
    var rules=new QuestRules(cat);
    Need(rules.AcceptBlock(log,cat.Find(69415)!,"PGL",50,2)=="legacy-mission-active","legacy active blocks mission");
    log.Active.Clear();
    log.Completed.Add(66881);
    Need(rules.AcceptBlock(log,cat.Find(69415)!,"PGL",50,2)==null,"completed legacy allowed");
    return cat;
}

void MissionRun(string job,QuestCatalog cat,int choice,bool isolated)
{
    var s=Fresh(job,cat,null,!isolated);
    if(isolated)
    {
        RouteLevel(s,job,50);
        No(s.QuestAccept(Op(),69415,1007724),"needs 69414");
        s.QuestGrant(Op(),[69414]);
    }
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(69414),"mission handoff");
    int zone=351;
    var feet=new System.Numerics.Vector3(1.043f,-2,-45.766f);
    QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
    {
        CurrentTerritory=()=>zone,TownPosition=()=>zone==351?feet:null,FieldPosition=()=>zone==140?feet:null
    };
    var host=Host();
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int site,int scene,int pick=-1,bool cancel=false)
    {
        var reply=JsonSerializer.SerializeToNode(host.Handle(new JsonObject{["type"]="quest-op",["op"]=op,
            ["questId"]=69415,["seq"]=seq,["npc"]=npc,["instance"]=site,["scene"]=scene,
            ["result"]=1,["choice"]=pick,["cancelled"]=cancel}));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    Need(!Send("accept",0,1007724,4498513,0,cancel:true) && Send("accept",0,1007724,4498513,0),"mission accept");
    zone=140;
    Need(!Send("talk",1,1008595,4620020,2),"mission distance");
    feet=new(79.611f,46.311f,-251.668f);
    Need(!Send("talk",1,1008595,4620020,3) && Send("talk",1,1008595,4620020,2),"mission first");
    s=Fresh(job,cat,null,true);
    host=Host();
    feet=new(59.617f,45.145f,-215.9f);
    Need(!Send("talk",2,1002058,3629824,4) && Send("talk",2,1002058,3629823,4),"mission Fufulupa");
    feet=new(57.693f,44.999f,-220.918f);
    bool Pay(int pick,int scene=7)=>Send("complete",255,1008597,4620221,scene,pick);
    Need(!Pay(-1) && !Pay(4) && !Pay(choice,5) && !Pay(choice,6) && Pay(choice),"mission report");
    int expected=new[]{6237,6238,6239,5825}[choice];
    Need((long?)reward?["gil"]==1220 && reward?["items"] is JsonArray {Count:1} grants &&
        (int?)grants[0]?["item"]==expected && (int?)grants[0]?["qty"]==(choice==3?2:1) &&
        (bool?)reward?["loot"]?["accepted"]==true,"mission reward "+reward);
    s=Fresh(job,plain,null,true);
    host=Host();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(69415) && !Pay(choice),"mission persisted");
    Console.WriteLine($"PASS Mission {job} choice={choice} isolated={isolated}");
}

void WhiteTrailBatch()
{
    string[] gates=["OF_WHITE_TRAIL","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66728");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"trail-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
    {
        var old=Environment.GetEnvironmentVariable(key);
        Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
        Need(Read(key).Find(66728)==null,"unsafe WhiteTrail "+key);
        Environment.SetEnvironmentVariable(key,old);
    }
    var cat=Read("on");
    Need(plain.Find(66728)==null && cat.Find(66728) is {IsTrial:true},"WhiteTrail opt-in");
    int index=0;
    foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
        WhiteTrailRun(job,cat,index++);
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
    if(q is 66425 or 69406)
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

void InquiryRun(string job,int index,bool isolated)
{
    const int q=66883;
    string[] gates=["OF_INQUIRY","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER",
        "OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66883");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"inquiry-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(isolated && index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe inquiry "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read("on");
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"inquiry opt-in");
        var s=Fresh(job,cat,null,!isolated);
        if(isolated)
        {
            RouteLevel(s,job,50);
            No(s.QuestAccept(Op(),q,1008597),"needs 66882");
            s.QuestGrant(Op(),[66882]);
        }
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66882),"theft to inquiry");
        int zone=140;
        var feet=new System.Numerics.Vector3(57.693f,44.999f,-220.918f);
        var ranges=QuestRangeTable.Load(root);
        QuestHost Host()
        {
            s.AttachQuestRange(ranges);
            return new(s,_=>Op(),Console.WriteLine)
            {
                InquiryTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone==140?feet:null,
                TownPosition=()=>zone is 130 or 131?feet:null
            };
        }
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int choice=-1,bool cancel=false,int item=0,int qty=1)
        {
            var m=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=stage,["npc"]=npc,
                ["instance"]=site,["scene"]=scene,["result"]=1,["choice"]=choice,["cancelled"]=cancel};
            if(op=="range"){m["listener"]=5000000;m["levelRow"]=site;}
            if(op=="hand-over")
            {
                m["eventItem"]=item;
                m["raw"]=new JsonArray(1);
                m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=qty});
            }
            var reply=JsonSerializer.SerializeToNode(host.Handle(m));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        void Talk(int step,int npc,int site,int scene,System.Numerics.Vector3 pos)
        {
            feet=pos;
            Need(!Send("talk",step,npc,site,scene,cancel:true) && !Send("talk",step,npc,site,scene+1) &&
                Send("talk",step,npc,site,scene) && !Send("talk",step,npc,site,scene),"inquiry talk "+step);
        }
        Need(!Send("accept",0,1008597,4620221,0,cancel:true) && Send("accept",0,1008597,4620221,0),"inquiry offer");
        Talk(1,1008600,4620866,2,new(-516.321f,14.934f,-370.45f));
        Reload();
        zone=131;
        bool Reach(int site=4663959)=>Send("range",2,0,site,4);
        feet=new(-20.829f,27.892f,77.591f);
        Need(!Reach() && !Reach(4663960),"lower floor and marker");
        var center=new System.Numerics.Vector3(-22.45782f,39.92665f,84.0106f);
        feet=center+new System.Numerics.Vector3(-1.552914f,0,5.795555f)*1.01f;
        Need(!Reach(),"outside short rotated axis");
        feet=center+new System.Numerics.Vector3(0,6.1f,0);
        Need(!Reach(),"above gate");
        feet=center+new System.Numerics.Vector3(7.727406f,0,2.070552f)*.96f+
            new System.Numerics.Vector3(-1.552914f,0,5.795555f)*.96f;
        zone=130;
        Need(!Reach(),"wrong town");
        zone=131;
        Need(!Reach(4663960) && Reach() && !Reach(),"inside rotated corner");
        zone=130;
        Talk(3,1008604,4620867,9,new(34.803f,7.2f,-93.913f));
        Talk(4,1008608,4620898,13,new(33.201f,7.187f,-95.381f));
        Talk(5,1001353,3146810,16,new(21.073f,7.45f,-78.782f));
        zone=131;
        Reload();
        Need(Entry().Seq==6 && Entry().Vars.Take(3).SequenceEqual([0,1,16]),"inquiry inventory "+string.Join(",",Entry().Vars));
        foreach(var first in index%2==0 ? new[]{true,false} : new[]{false,true})
        {
            int npc=first?1001966:1001968,site=first?3642870:3642872,item=first?2001202:2001203;
            feet=first?new(126.757f,3.983f,-83.848f):new(136.095f,3.983f,-67.857f);
            bool Give(int delta=0,int count=1,bool cancelled=false)=>Send("hand-over",6,npc,site,first?20:22,
                cancel:cancelled,item:item+delta,qty:count);
            No(s.QuestHandOver(Op(),q,npc),"unverified delivery");
            Need(!Give(first?1:-1) && !Give(count:2) && !Give(cancelled:true) && Give(),"delivery "+npc);
            Reload();
            Need(!Give(),"no second delivery");
            if(first==(index%2==0))
                Need(Entry().Seq==6 && Entry().Vars.Take(3).SequenceEqual(first?new[]{0,16,16}:new[]{1,1,0}),
                    "only one delivered "+string.Join(",",Entry().Vars));
        }
        Need(Entry().Seq==7 && Entry().Vars.Take(3).All(v=>v==0),"delivery clear");
        zone=130;
        Talk(7,1001353,3146810,27,new(21.073f,7.45f,-78.782f));
        Talk(8,1008608,4620898,31,new(33.201f,7.187f,-95.381f));
        zone=131;
        feet=new(-18.254f,36.01f,57.967f);
        int pick=index%4;
        bool Pay(int option,int scene=37)=>Send("complete",255,1008616,4620632,scene,option);
        Need(!Pay(pick,35) && !Pay(pick,36) && !Pay(-1) && !Pay(4) && Pay(pick),"inquiry report");
        Need(reward?["items"] is JsonArray {Count:1} grants && (int?)grants[0]?["item"]==new[]{5736,5766,5750,5824}[pick] &&
            (int?)grants[0]?["qty"]==3 && (bool?)reward?["loot"]?["accepted"]==true,"inquiry loot");
        Reload();
        Need(!Pay(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"inquiry persisted");
        s=Fresh(job,plain,null,true);
        Yes(s.QuestAccept(Op(),69416,1008616),"refuge");
        Yes(s.QuestTalk(Op(),69416,1008700),"refuge talk");
        Yes(s.QuestComplete(Op(),69416,1008623,pick),"refuge report");
        Yes(s.QuestAccept(Op(),69417,1008623),"children");
        Yes(s.QuestTalk(Op(),69417,1008639),"children first");
        Yes(s.QuestTalk(Op(),69417,1008628),"children second");
        int[] kids=[1008635,1008636,1008637];
        if(index%2==1) Array.Reverse(kids);
        for(int n=0;n<3;n++)
        {
            int npc=kids[(index/2+n)%3];
            No(s.QuestComplete(Op(),69417,1008639,0),"missing child");
            Yes(s.QuestTalk(Op(),69417,npc),"child "+npc);
            s=Fresh(job,plain,null,true);
            No(s.QuestTalk(Op(),69417,npc),"child twice");
            var child=s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==69417);
            Need(n==2?child.Seq==255:child.Seq==3 && child.Vars[0]==n+1,"child progress");
        }
        Yes(s.QuestComplete(Op(),69417,1008639,index%3),"children report");
        Need(Fresh(job,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(69417),"children persisted");
        Console.WriteLine($"PASS Inquiry {job} order={index%2} reward={pick} children through 69417 isolated={isolated}");
    }
    finally { foreach(var (key,value) in env) Environment.SetEnvironmentVariable(key,value); }
}

// This is a separate checkpoint. It MUST NOT turn a simulated CFC 72 result into live quest credit.
void UprisingRun(string job,int variant,bool isolated)
{
    const int q=69419;
    string[] keys=["OF_UPRISING","OF_QUEST_EVENT_ENEMIES","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69419");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"uprising-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(isolated && variant==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe uprising "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read("on");
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"uprising opt-in");
        var s=Fresh(job,cat,null,!isolated);
        if(isolated)
        {
            RouteLevel(s,job,50);
            No(s.QuestAccept(Op(),q,1009049),"storm required");
            s.QuestGrant(Op(),[66979]);
        }
        const string actor="test-character";
        EquipTrialKit(s,job,50);
        int zone=141;
        var start=new System.Numerics.Vector3(187.569f,-1,-302.911f);
        var feet=start;
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true)){
            UprisingTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            UprisingCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]};
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(int stage,int scene,int choice=-1,bool cancel=false)
        {
            bool leader=stage is 0 or 255;
            var req=new JsonObject{["type"]="quest-op",["op"]=stage==0?"accept":stage==255?"complete":"talk",
                ["questId"]=q,["seq"]=stage,["npc"]=leader?1009049:1009050,["instance"]=leader?4841545:4841623,
                ["scene"]=scene,["choice"]=choice,["result"]=1,["cancelled"]=cancel};
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        Need(!Send(0,0,cancel:true) && Send(0,0),"uprising offer");
        Reload();
        Need(!Send(1,2) && !s.QuestFieldSpawns(Op()).Any(),"remote contact");
        var point=new System.Numerics.Vector3(57.42f,-5.29f,-1.266f);
        feet=point;
        zone=140;
        Need(!Send(1,2),"wrong zone");
        zone=141;
        Need(!Send(1,15) && !Send(1,2,cancel:true) && Send(1,2),"contact");
        Reload();
        Need(!Send(1,2) && !Send(2,15),"already engaged");
        int[] rows=[4841637,4841638,4841640,4841641,4841642,4841643,4841644];
        int[] names=[2868,2868,2868,2868,2868,2869,2870];
        int[] bases=[2852,2852,3114,3115,3115,3116,3117];
        var pending=rows.ToList();
        if(variant%2==1) pending.Reverse();
        while(pending.Count>0)
        {
            var mobs=s.QuestFieldSpawns(Op());
            Need(Entry().Seq==1 && Entry().Counters["uprisingKills"]==7-pending.Count &&
                mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(pending.Order()),"pending "+pending.Count);
            int row=pending[0],i=Array.IndexOf(rows,row);
            var mob=mobs.Single(m=>m.LayoutInstanceId==row);
            Need(mob.BNpcBaseId==bases[i] && mob.BNpcNameId==names[i],"identity "+row);
            feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
            field=WesternWorld(s,job,141);
            var dead=ConfirmFieldDeath(s,field,host,job,feet,q,1,row,mob.BNpcNameId,141);
            field=null;
            pending.RemoveAt(0);
            Reload();
            Need(!host.OnEnemyDefeated(mob.BNpcNameId,"stale",dead).Any(),"stale death");
        }
        feet=point;
        Need(Entry().Seq==2 && !s.QuestFieldSpawns(Op()).Any() && !Send(2,2) && Send(2,15),"post-fight");
        Reload();
        feet=start;
        int pick=variant%3;
        int[] rewards=[7339,7349,5825];
        Need(Entry().Seq==255 && !Send(255,21) && !Send(255,21,3) && Send(255,21,pick),"report");
        Need((long?)reward?["gil"]==1200 && (int?)reward?["items"]?[0]?["item"]==rewards[pick] &&
            (int?)reward?["items"]?[0]?["qty"]==(pick==2?2:1),"award "+reward);
        Reload();
        Need(!Send(255,21,pick),"duplicate");
        Console.WriteLine($"PASS Uprising {job} seven kills choice {pick}");
        if(isolated) return;
        cat=plain;
        Reload();
        void Next(int id,int giver,int[] contacts,int receiver,int[] choices)
        {
            Yes(s.QuestAccept(Op(),id,giver),"accept "+id);
            Reload();
            foreach(int npc in contacts)
            {
                No(s.QuestComplete(Op(),id,receiver,0),"early "+id);
                Yes(s.QuestTalk(Op(),id,npc),"talk "+npc);
                Reload();
            }
            No(s.QuestComplete(Op(),id,receiver,-1),"missing choice");
            int index=variant%choices.Length;
            var r=s.QuestComplete(Op(),id,receiver,index);
            Yes(r,"reward "+id);
            Need(r.Reward?.Gil==0 && r.Reward.Items is [var item] && item.ItemId==choices[index] &&
                item.Count==(item.ItemId==5825?2:1),"item "+id);
            Reload();
            No(s.QuestComplete(Op(),id,receiver,index),"duplicate "+id);
        }
        Next(69420,1009049,[1009055,1009056,1009175],1004576,[7302,7318,7328,5825]);
        Next(66982,1004576,[],1001821,[7338,7348,5825]);
        Next(66983,1009057,[],1008579,[7300,7316,7326,5825]);
        Next(66984,1008579,[1000168,1003027],1009097,[7336,7346,5825]);
        Console.WriteLine($"PASS follow-up {job} through 66984");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void UnrestRun(string job,int variant,bool isolated)
{
    const int q=66979;
    string[] keys=["OF_UNREST","OF_QUEST_EMOTE","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66979");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"unrest-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(isolated && variant==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe unrest "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read("on");
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"unrest opt-in");
        var s=Fresh(job,cat,null,!isolated);
        if(isolated)
        {
            RouteLevel(s,job,50);
            No(s.QuestAccept(Op(),q,1008623),"storm required");
            s.QuestGrant(Op(),[66978]);
        }
        int zone=130;
        int[] npc=[1008623,1008700,1004576,1001484,1001605,1006359,1009049,1009049];
        int[] id=[4620907,4620906,4101490,2464927,3955852,4264496,4841545,4841545];
        int[] scene=[0,2,3,4,6,9,13,16],seq=[0,1,2,3,3,4,5,255];
        System.Numerics.Vector3[] spots=[new(24.895f,6.973f,-80.022f),new(-132.516f,4.074f,-111.922f),
            new(-141.637f,4.1f,-114.663f),new(93.248f,.341f,-272.572f),new(94.488f,.32f,-272.576f),
            new(177.219f,-1,-317.835f),new(187.569f,-1,-302.911f)];
        var feet=spots[0];
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){UnrestTrial=true,CurrentTerritory=()=>zone,
            TownPosition=()=>zone==130?feet:null,FieldPosition=()=>zone==141?feet:null};
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? response=null;
        bool Send(int n,int pick=-1,int? sc=null,int? instance=null,bool cancel=false)
        {
            var op=n==0?"accept":n==7?"complete":"talk";
            var m=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["npc"]=npc[n],["seq"]=seq[n],
                ["scene"]=sc??scene[n],["instance"]=instance??id[n],["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            response=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)response?["accepted"]==true;
        }
        foreach(int n in new[]{0,1,2})
        {
            feet=spots[n];
            Need(!Send(n,cancel:true) && !Send(n,sc:scene[n]+1) && Send(n),"unrest city "+n+" "+response);
            Reload();
        }
        int first=3+variant%2,second=7-first;
        feet=spots[first];
        Need(!Send(first),"outside field");
        zone=141;
        Need(!Send(first,instance:id[second]) && !Send(first,sc:scene[first]+1) && Send(first),"guard one "+response);
        Reload();
        Need(Entry().Seq==3 && Entry().Vars[0]==1 && Entry().Counters["guardMask"]==(1<<(first-3)) &&
            !Send(first) && !Send(first,sc:scene[first]+1),"one unique guard");
        feet=spots[5];
        Need(!Send(5) && !Send(second),"missing guard and too far");
        feet=spots[second];
        Need(Send(second),"guard two");
        Reload();
        feet=spots[5];
        Need(Entry().Seq==4 && Send(5),"guard report");
        feet=spots[6];
        Need(host.OnEmote(35,"1009049")==null && Send(6),"trembling man");
        Reload();
        int pick=variant%4;
        No(s.QuestComplete(Op(),q,1009049,pick),"missing emote");
        Need(!Send(7,pick) && host.OnEmote(35,null)==null && host.OnEmote(35,"1006359")==null &&
            host.OnEmote(11,"1009049")==null,"targeted soothe only");
        feet=spots[5];
        Need(host.OnEmote(35,"1009049")==null,"distant emote");
        feet=spots[6];
        Need(host.OnEmote(35,"1009049")!=null && host.OnEmote(35,"1009049")==null,"one soothe");
        Reload();
        Need(Entry().Seq==255 && Entry().ReportEmoteConfirmed && Entry().Counters["soothed"]==1,"soothe persisted");
        Need(!Send(7,pick,15) && !Send(7,pick,17) && !Send(7,pick,cancel:true) && !Send(7) && !Send(7,4) &&
            Send(7,pick),"unrest choice "+response);
        Need((long?)response?["reward"]?["gil"]==517 && response?["reward"]?["items"] is JsonArray {Count:1} loot &&
            (int?)loot[0]?["item"]==new[]{7303,7319,7329,5825}[pick] && (int?)loot[0]?["qty"]==(pick==3?2:1),"unrest reward "+response);
        Reload();
        Need(!Send(7,pick) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"unrest once");
        Console.WriteLine($"PASS Unrest {job} through 66979 guard={first} choice={pick} isolated={isolated}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void UndergroundRun(string job,int variant)
{
    const int q=66898, giver=1001029, recipient=1008694;
    var keys=new[]{"OF_UNDERGROUND","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"};
    var old=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        var cat=QuestCatalog.Load(original);
        var s=Fresh(job,cat,null);
        RouteLevel(s,job,50);
        int territory=129;
        var feet=new System.Numerics.Vector3(9.193f,20.981f,-15.184f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>territory,TownPosition=()=>feet};
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? response=null;
        bool Send(string op,int scene,int count=1,int item=2001216,bool cancel=false)
        {
            var offer=op=="accept";
            var m=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["npc"]=offer?giver:recipient,
                ["seq"]=offer?0:255,["scene"]=scene,["instance"]=offer?4054953:4629228,["choice"]=-1,["result"]=1,["cancelled"]=cancel};
            if(op=="hand-over")
            {
                m["raw"]=new JsonArray(1);m["eventItem"]=item;
                m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
            }
            response=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)response?["accepted"]==true;
        }
        Need(!Send("accept",0),"missing Leviathan");
        s.QuestGrant(Op(),[66897]);
        No(s.QuestAccept(Op(),66899,1008696),"no letter yet");
        foreach(var k in keys.Skip(1))
        {
            Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_SEED"?"off":"0");
            No(s.QuestAccept(Op(),q,giver),"disabled "+k);
            Environment.SetEnvironmentVariable(k,"1");
        }
        Need(!Send("accept",0,cancel:true) && Send("accept",0),"letter offer "+response);
        Reload();
        Need(Entry().Seq==255 && Entry().Vars[1]==16 && !Send("hand-over",2),"letter seed and range");
        feet=new(-117.259f,10,154.761f);territory=128;
        Need(!Send("hand-over",2),"wrong territory");
        territory=129;
        No(s.QuestHandOver(Op(),q,recipient),"untyped trade");
        No(s.QuestHandOver(Op(),q,recipient,2001215),"different event item");
        Need(!Send("complete",3) && !Send("hand-over",2,2) && !Send("hand-over",2,cancel:true) &&
            !Send("hand-over",2,item:2001215) && !Send("hand-over",3) && Send("hand-over",2),"letter trade "+response);
        Reload();
        Need(Entry().Vars[1]==0 && Entry().ReportTradeConfirmed==recipient && !Send("hand-over",2),"trade persisted");
        Environment.SetEnvironmentVariable("OF_UNDERGROUND","0");
        No(s.QuestComplete(Op(),q,recipient,-1),"no switch bypass");
        Environment.SetEnvironmentVariable("OF_UNDERGROUND","1");
        Need(!Send("complete",3,cancel:true) && Send("complete",3),"report "+response);
        Need((long?)response?["reward"]?["gil"]==1517 && response?["reward"]?["items"] is JsonArray {Count:1} rewards &&
            (int?)rewards[0]?["item"]==31696 && (int?)rewards[0]?["qty"]==1,"coffer "+response);
        Reload();
        Need(!Send("complete",3),"no duplicate");
        void Reward(int id,int npc,int gil,int[] choices)
        {
            int pick=variant%choices.Length;
            No(s.QuestComplete(Op(),id,npc,-1),"missing choice");
            No(s.QuestComplete(Op(),id,npc,choices.Length),"bad choice");
            var result=s.QuestComplete(Op(),id,npc,pick);
            Yes(result,"reward "+id);
            Need(result.Reward?.Gil==gil && result.Reward.Items is [var item] && item.ItemId==choices[pick] &&
                item.Count==(item.ItemId==5825?2:1),"reward mismatch "+id);
            Reload();
            No(s.QuestComplete(Op(),id,npc,pick),"duplicate "+id);
        }
        Yes(s.QuestAccept(Op(),66899,1008696),"accept 66899");
        Reload();
        Reward(66899,1008579,7000,[7301,7317,7327,5825]);
        Yes(s.QuestAccept(Op(),66978,1008579),"accept 66978");
        No(s.QuestComplete(Op(),66978,1008623,0),"missing talk");
        Yes(s.QuestTalk(Op(),66978,1009239),"talk 66978");
        Reload();
        Reward(66978,1008623,658,[7337,7347,5825]);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66978),"persisted");
        Console.WriteLine($"PASS Underground {job} synthetic 66897 through 66978 variant={variant}");
        UnrestRun(job,variant,false);
        UprisingRun(job,variant,false);
    }
    finally {foreach(var kv in old) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void ScholarRun(string job,int index)
{
    const int id=65618;
    string[] keys=["OF_SCHOLAR","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65618");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"scholar-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe scholar "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"scholar opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(69423),"missing 69423");
        int zone=351;
        var office=new System.Numerics.Vector3(.8385f,-1.9957f,-45.6557f);
        var place=new System.Numerics.Vector3(83.1757f,31.2094f,-741.1638f);
        var feet=office;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            ScholarTrial=true,CurrentTerritory=()=>zone,
            TownPosition=()=>zone==351?feet:null,FieldPosition=()=>zone==156?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        JsonNode? reply=null;
        bool Send(int seq,int scene,int previous=0,int pick=-1,int offset=0,int action=12,bool cancel=false,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",1=>"interact",2=>"talk",_=>"complete"},
                ["questId"]=id,["seq"]=seq,["npc"]=seq switch{1=>0,2=>1010039,_=>1010147},
                ["instance"]=(seq switch{1=>5035253,2=>5035260,_=>5034809})+offset,["scene"]=scene,
                ["choice"]=pick,["cancelled"]=cancel,["result"]=result};
            if(seq==1){req["eobj"]=2004661;req["eventAction"]=action;}
            if(previous!=0) req["previousScene"]=previous;
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        Need(!Send(0,0,cancel:true) && !Send(0,0,offset:1) && Send(0,0),"scholar accept "+reply);
        Reload();
        Need(Entry().Seq==1 && Entry().Vars[0]==0 && !Send(255,16,15),"scholar initial");
        feet=place;
        Need(!Send(1,3),"scholar wrong map");
        zone=156;
        feet=place+new System.Numerics.Vector3(20,0,0);
        Need(!Send(1,3),"scholar distant");
        feet=place;
        No(s.QuestInteract(Op(),id,2004661,5035253),"scholar missing wait");
        Need(!Send(1,3,action:1) && !Send(1,3,offset:1) && !Send(1,2) &&
            !Send(1,3,cancel:true) && !Send(1,3,result:0) && !Send(2,9),"scholar invalid wait");
        Reload();
        Need(Entry().Seq==1 && Send(1,3),"scholar wait "+reply);
        Reload();
        Need(Entry().Seq==2 && !Send(1,3),"scholar duplicate wait");
        feet=new(83.8274f,31.216f,-744.6278f);
        Need(!Send(2,9,offset:1) && !Send(2,9,cancel:true) && !Send(2,10) && Send(2,9),"scholar talk "+reply);
        Reload();
        Need(Entry().Seq==255 && !Send(2,9) && !Send(255,16,15),"scholar before return");
        feet=office;
        zone=351;
        No(s.QuestComplete(Op(),id,1010147,-1),"scholar missing transition");
        Need(!Send(255,15) && !Send(255,16) && !Send(255,16,14) && !Send(255,16,15,1) &&
            !Send(255,16,15,cancel:true) && !Send(255,16,15,result:0),"scholar invalid handoff");
        Reload();
        Need(Entry().Seq==255 && Send(255,16,15),"scholar report "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==658 && reward?["items"] is JsonArray {Count:1} awards &&
            (int?)awards[0]?["item"]==9335 && (int?)awards[0]?["qty"]==1,"scholar reward "+reward);
        Reload();
        Need(!Send(255,16,15) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"duplicate scholar report");
        Console.WriteLine($"PASS Scholar {job} through 65618 wait and paired report");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void MarshalRun(string job,int index)
{
    const int id=65624;
    string[] keys=["OF_MARSHAL","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65624");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"marshal-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe marshal "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"marshal opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65623),"missing 65623");
        int zone=351;
        var feet=new System.Numerics.Vector3(.992f,-1.996f,-45.701f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            MarshalTrial=true,CurrentTerritory=()=>zone,
            FieldPosition=()=>zone==147?feet:null,TownPosition=()=>zone==147?null:feet
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,int choice=-1,bool cancel=false,int previous=0,int[]? answer=null,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",3=>"battle-check",255=>"complete",_=>"talk"},
                ["questId"]=id,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,["choice"]=choice,
                ["cancelled"]=cancel,["result"]=result};
            if(seq==3) req["questBattleId"]=101;
            if(previous!=0) req["previousScene"]=previous;
            if(answer!=null) req["raw"]=JsonSerializer.SerializeToNode(answer);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,int npc,int row,int scene)
        {
            Need(!Send(seq,npc,row,scene,cancel:true) && !Send(seq,npc,row+1,scene) &&
                !Send(seq,npc,row,scene+1) && Send(seq,npc,row,scene),"marshal stage "+seq+" "+reply);
            Reload();
            Need(!Send(seq,npc,row,scene),"marshal duplicate "+seq);
        }
        Visit(0,1008969,4725177,0);
        feet=new(-1.997f,0,-7.116f);
        Visit(1,1010045,5041832,2);
        zone=147;
        feet=new(47.301f,4,453.974f);
        Visit(2,1010533,5110417,5);
        feet=new(-140.095f,58.325f,-82.053f);
        var def=Marshal101.Load(root);
        var hits=def.Waves.SelectMany(w=>index%2==0?w:w.Reverse()).Select((e,i)=>new RunService.DuelObservation(i+1,410,false,e.Param)).ToArray();
        bool Prompt()=>Send(3,1010046,5041818,6,answer:[1]);
        QuestOutcome Run(RunService.DuelObservation[] events)=>s.ReplayMarshal101(Op(),def,147,1010046,5041818,6,true,events);
        No(s.QuestTalk(Op(),id,1010046),"marshal skip");
        No(s.QuestComplete(Op(),id,1010063,-1),"marshal early claim");
        Need(Seq()==3 && hits.Length==33 && !Send(3,1010046,5041818,6,answer:[0]) && Prompt() && !Prompt(),"marshal consent "+reply);
        Reload();
        No(Run(hits),"marshal stale prompt");
        if(index==0)
        {
            void Reject(params RunService.DuelObservation[] events)
            {
                Need(Prompt(),"marshal retry "+reply);
                No(Run(events),"marshal invalid receipt");
                Need(Seq()==3,"marshal progress leaked");
            }
            Reject(hits[..^1]);
            Reject(hits[0],hits[0]);
            Reject(hits[^1]);
            Reject(hits[0] with {Defeated="INIT_POP_COMPANION_ILBERD"});
            Reject(hits[0] with {Zone=147});
            Reject(hits[0],hits[1] with {Seconds=0});
            Reject(new RunService.DuelObservation(1,410,true,null));
            Reject(hits[0] with {Seconds=1800});
            Reject([..hits,hits[0]]);
        }
        Need(Prompt(),"marshal confirm "+reply);
        Yes(Run(hits),"marshal clear");
        Reload();
        feet=new(-207.556f,71.613f,-132.501f);
        bool Finish(int previous)=>Send(255,1010063,5041822,12,previous:previous,answer:[1,0]);
        Need(Seq()==255 && !Finish(0) && Finish(11),"marshal reward "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==2000 && reward?["items"] is JsonArray {Count:1} items &&
            (int?)items[0]?["item"]==31701 && (int?)items[0]?["qty"]==1,"marshal award "+reward);
        Reload();
        Need(!Finish(11) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"marshal duplicate");
        cat=plain;
        Reload();
        Yes(s.QuestAccept(Op(),65625,1010063),"follow offer");
        Reload();
        var result=s.QuestComplete(Op(),65625,1008969,-1);
        Yes(result,"follow report");
        Need(result.Reward is {Gil:7000} r && r.Items.Count==0,"follow reward");
        Reload();
        No(s.QuestComplete(Op(),65625,1008969,-1),"follow duplicate");
        Console.WriteLine($"PASS Marshal {job} through 65625");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void PillarsRun(string job,int index)
{
    const int id=65899;
    string[] keys=["OF_PILLARS","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65899");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"pillars-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe pillars "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"pillars opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65625),"missing 65625");
        int zone=351;
        var feet=new System.Numerics.Vector3(.992f,-1.996f,-45.701f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            PillarsTrial=true,CurrentTerritory=()=>zone,
            FieldPosition=()=>zone==145?feet:null,TownPosition=()=>zone==145?null:feet
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,int choice=-1,bool cancel=false,int previous=-1,int[]? answer=null,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",255=>"complete",_=>"talk"},
                ["questId"]=id,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,["choice"]=choice,
                ["cancelled"]=cancel,["result"]=result};
            if(previous>=0) req["previousScene"]=previous;
            if(answer!=null) req["raw"]=JsonSerializer.SerializeToNode(answer);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        bool Offer()=>Send(0,1008969,4725177,1,previous:0,answer:[1]);
        void Clear(int cfc)
        {
            s.AttachStore(new StoreCatalog([],[],new Dictionary<int,StoreUnlockDef>()));
            s.StoreAwardDuty(Op(),"trial",50,cfc,"synthetic-"+cfc);
            Reload();
        }
        int[] cfcs=[59,60,61];
        int last=index%3;
        Need(!Offer(),"no credit history");
        Clear(79);
        Clear(20004);
        Clear(cfcs[(last+1)%3]);
        Clear(cfcs[(last+1)%3]);
        Clear(cfcs[(last+2)%3]);
        Need(!Offer(),"missing "+cfcs[last]);
        No(s.QuestAccept(Op(),id,1008969),"incomplete history");
        Clear(cfcs[last]);
        Need(!Send(0,1008969,4725177,0) && !Send(0,1008969,4725177,1) &&
            !Send(0,1008969,4725177,1,previous:0,answer:[]) && !Send(0,1008969,4725177,1,previous:0,answer:[0]) &&
            !Send(0,1008969,4725177,1,answer:[1]) && !Send(0,1008969,4725177,1,previous:0,cancel:true,answer:[1]) && Offer(),"pillars accept "+reply);
        Reload();
        Need(Seq()==1 && !Offer(),"pillars active");
        Clear(59);
        Need(Seq()==1 && !Send(1,1010844,5580789,3),"unexpected advance or distant talk");
        feet=new(3.067f,.01f,-4.288f);
        Need(!Send(1,1010844,5580789,4) && !Send(1,1010844,5580788,3) && !Send(1,1010844,5580789,3,answer:[1])
            && Send(1,1010844,5580789,3,answer:[]),"pillars talk "+reply);
        Reload();
        Need(Seq()==255 && !Send(1,1010844,5580789,3),"pillars duplicate");
        feet=new(-17.218f,-10.015f,-18.482f);
        bool Finish()=>Send(255,1010845,5572612,6,answer:[1,0]);
        Need(!Finish(),"pillars zone");
        zone=145;
        Need(!Send(255,1010845,5572612,6,answer:[0,0]) && !Send(255,1010845,5572612,7,answer:[1,0])
            && Finish(),"pillars reward "+reply);
        Need((long?)reply?["reward"]?["gil"]==802 && reply?["reward"]?["items"] is JsonArray {Count:0},"pillars gil "+reply);
        Reload();
        Need(!Finish() && s.GetQuestSnapshot(Op()).Completed.Contains(id),"duplicate pillars award");
        Console.WriteLine($"PASS Pillars {job} through 65899 last={cfcs[last]}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void CouncilRun(string job,int index)
{
    const int id=65614;
    string[] keys=["OF_COUNCIL","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65614");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"council-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe council "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"council opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65613),"missing 65613");
        int zone=155;
        var feet=new System.Numerics.Vector3(229.48f,221.973f,347.31f);
        var plaza=new System.Numerics.Vector3(-156.981f,4,-20.171f);
        var door=new System.Numerics.Vector3(-159.387f,4.03f,-4.094f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            CouncilTrial=true,CurrentTerritory=()=>zone,
            FieldPosition=()=>zone==155?feet:null,TownPosition=()=>zone==155?null:feet
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,int choice=-1,bool cancel=false,int previous=0,int[]? answer=null,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",255=>"complete",_=>"talk"},
                ["questId"]=id,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,["choice"]=choice,
                ["cancelled"]=cancel,["result"]=result};
            if(previous!=0) req["previousScene"]=previous;
            if(answer!=null) req["raw"]=JsonSerializer.SerializeToNode(answer);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,int npc,int row,int scene)
        {
            Need(!Send(seq,npc,row,scene,cancel:true) && !Send(seq,npc,row+1,scene) &&
                !Send(seq,npc,row,scene+1) && Send(seq,npc,row,scene),"council stage "+seq+" "+reply);
            Reload();
            Need(!Send(seq,npc,row,scene),"council duplicate "+seq);
        }
        Visit(0,1010191,5040743,0);
        Visit(1,1010191,5040743,2);
        feet=plaza;
        Need(!Send(2,1009130,4867572,4),"wrong town");
        zone=133;
        Visit(2,1009130,4867572,4);
        bool Admit(int[]? raw,int previous=6,int scene=7,bool cancel=false,int result=1)=>
            Send(3,1000460,3854439,scene,cancel:cancel,previous:previous,answer:raw,result:result);
        Need(!Admit([1]),"distant doorman");
        feet=door;
        No(s.QuestTalk(Op(),id,1000460),"council direct talk");
        Need(!Admit(null) && !Admit([]) && !Admit([0]) && !Admit([2]) && !Admit([1,0]) &&
            !Admit([1],previous:5) && !Admit([1],scene:6) && !Admit([1],cancel:true) && !Admit([1],result:0),"council no consent");
        Reload();
        Need(Seq()==3 && Admit([1]),"council confirmation "+reply);
        Reload();
        Need(Seq()==4 && !Admit([1]),"council stale confirmation");
        feet=plaza;
        Need(!Send(4,1009130,4867572,4),"earlier plaza scene");
        Visit(4,1009130,4867572,10);
        zone=132;
        feet=new(-50.95f,-3.464f,20.584f);
        int pick=index%4;
        int[] options=[7295,7305,7311,5825];
        bool Finish(int choice)=>Send(255,1010010,5054069,11,choice);
        Need(Seq()==255 && !Finish(-1) && !Finish(4) && Finish(pick),"council report "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==1101 && reward?["items"] is JsonArray {Count:2} awards &&
            awards.Any(v=>(int?)v?["item"]==9334 && (int?)v?["qty"]==1) &&
            awards.Any(v=>(int?)v?["item"]==options[pick] && (int?)v?["qty"]==(pick==3?2:1)),"council award "+reward);
        Reload();
        Need(!Finish(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"council duplicate award");
        cat=plain;
        Reload();
        No(s.QuestAccept(Op(),69423,1010018),"missing 69422");
        void Follow(int q,int issuer,int[] npcs,int receiver,int choice,int gil)
        {
            Yes(s.QuestAccept(Op(),q,issuer),"accept "+q);
            foreach(int npc in npcs)
            {
                Reload();
                No(s.QuestComplete(Op(),q,receiver,choice),"early "+q);
                Yes(s.QuestTalk(Op(),q,npc),"talk "+npc);
                No(s.QuestTalk(Op(),q,npc),"repeated "+npc);
            }
            Reload();
            if(choice>=0) No(s.QuestComplete(Op(),q,receiver,-1),"choose "+q);
            var outcome=s.QuestComplete(Op(),q,receiver,choice);
            Yes(outcome,"complete "+q);
            int[] gear=[7321,7331,7341,5825];
            Need(outcome.Reward is {} r && r.Gil==gil &&
                (q==69423?r.Items.Count==0:r.Items.Count==2 && r.Items.Any(a=>a.ItemId==9330 && a.Count==1) &&
                r.Items.Any(a=>a.ItemId==gear[pick] && a.Count==(pick==3?2:1))),"award "+q);
            Reload();
            No(s.QuestComplete(Op(),q,receiver,choice),"duplicate "+q);
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(q),"missing completion "+q);
        }
        Follow(69422,1010010,[1010017,1010018,1010012],1010018,pick,658);
        Follow(69423,1010018,[1010020,1010037,1010038,1009987],1010147,-1,1025);
        Console.WriteLine($"PASS Council {job} through 69423 choice={pick}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

// Synthetic journey acknowledgements only. Scene chains and transit rows remain live hypotheses.
void GatewayRun(string job,int index)
{
    int[] ids=[67116,67117,67118,67119];
    string[] keys=["OF_HW_GATEWAY","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_SCENES_NEW"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE")
        .ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",ids));
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"gateway-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                var disabled=Read(key);
                Need(ids.All(id=>disabled.Find(id)==null),"unsafe gateway "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(ids.All(id=>plain.Find(id)==null && cat.Find(id) is {IsTrial:true}),"gateway opt-in");
        Need(syntheticFile!=null,"Gateway requires the character from HopeRun (65964).");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65964),"gateway prerequisite");
        int zone=0;
        var feet=System.Numerics.Vector3.Zero;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            HwGatewayTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone is 155 or 397?feet:null,
            TownPosition=()=>zone is 395 or 418 or 419 or 433?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        int Seq(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
        void Visit(int id,int seq,int area,int npc,int row,int scene,System.Numerics.Vector3 pos,int next,
            int dest=0,int listener=0)
        {
            zone=area;feet=pos;
            var label=$"HW {job} {id}/{seq}";
            int[] opts=id switch {67117=>[10670,10712,10754,10838,5825],67118=>[10796,10880,10922,5825],_=>[]};
            int pick=opts.Length==0?-1:index%opts.Length;
            var before=seq==255?s.GetInventorySnapshot(Op()):null;
            int CountReward(InventorySnapshot snap)=>snap.Slots.Where(x=>x.ItemId==opts[pick] && x.Hq==(opts[pick]!=5825)).Sum(x=>x.Quantity);
            JsonNode? reply=null;
            bool Send(Action<JsonObject>? change=null)
            {
                var m=new JsonObject{["type"]="quest-op",["questId"]=id,["npc"]=npc,["instance"]=row,
                    ["op"]=seq==0?"accept":seq==255?"complete":dest!=0?"scene-finished":"talk",
                    ["seq"]=seq,["scene"]=scene,["result"]=1,["raw"]=new JsonArray()};
                if(seq==0){m["previousScene"]=scene-1;m["raw"]=new JsonArray(1);}
                if(dest!=0) m["listenerRow"]=listener;
                if(seq==255)
                {
                    if(id==67116)m["previousScene"]=15;
                    m["choice"]=pick;m["raw"]=new JsonArray(1,Math.Max(pick,0));
                }
                change?.Invoke(m);
                reply=JsonSerializer.SerializeToNode(host.Handle(m));
                return (bool?)reply?["accepted"]==true;
            }
            if(seq!=0)Need(Seq(id)==seq,label+" saved stage");
            if(seq==0 && id<67119)No(s.QuestAccept(Op(),id+1,id switch {67116=>1013036,67117=>1012323,_=>1012328}),label+" skipped prerequisite");
            Need(!Send(m=>m["seq"]=seq+1) && !Send(m=>m["instance"]=0) &&
                !Send(m=>m["scene"]=scene+1) && !Send(m=>m["cancelled"]=true) &&
                !Send(m=>m["result"]=0),label+" bad request");
            zone=0;Need(!Send(),label+" wrong area");zone=area;
            feet=new(999,999,999);Need(!Send(),label+" far");feet=pos;
            if(seq==0) Need(!Send(m=>m["raw"]=new JsonArray(0)),label+" declined");
            if(seq==255)
                Need(!Send(m=>m["choice"]=opts.Length) && !Send(m=>m["raw"]=new JsonArray(1,opts.Length+1)),
                    label+" wrong reward");
            if(dest!=0)
            {
                var token=s.HwJourney(Op(),id);
                Need(!string.IsNullOrEmpty(token),label+" departure token");
                zone=dest;
                Need(!host.HwGatewayArrival(id,token!),label+" arrived before dispatch");
                zone=area;
                Need(!Send(m=>m["listenerRow"]=listener+1) && !Send(m=>m["op"]="talk"),label+" false transit");
                Need(Send(),label+" dispatch "+reply);
                Reload();
                Need(Seq(id)==seq && !host.HwGatewayArrival(id,token!) && !Send(),label+" pending transit");
                zone=dest;
                Need(!host.HwGatewayArrival(id,Guid.NewGuid().ToString("N")) && Seq(id)==seq &&
                    host.HwGatewayArrival(id,token!),label+" destination acknowledgement");
                Reload();
                Need(Seq(id)==next && !host.HwGatewayArrival(id,token!),label+" repeated arrival");
                return;
            }
            Need(Send(),label+" request "+reply);
            if(seq==255)
            {
                var reward=reply?["reward"];
                Need((long?)reward?["gil"]==(id==67116?799:517) && reward?["items"] is JsonArray list &&
                    (pick<0?list.Count==0:list.Count==1 && (int?)list[0]?["item"]==opts[pick] &&
                    (int?)list[0]?["qty"]==(opts[pick]==5825?5:1)),label+" payout "+reward);
            }
            Reload();
            Need(!Send() && (seq==255?s.GetQuestSnapshot(Op()).Completed.Contains(id):Seq(id)==next),label+" replay");
            if(before!=null)
            {
                var after=s.GetInventorySnapshot(Op());
                Need(after.Gil-before.Gil==(id==67116?799:517),label+" persisted gil");
                if(pick>=0) Need(CountReward(after)-CountReward(before)==(opts[pick]==5825?5:1),label+" persisted item/HQ");
            }
        }
        Visit(67116,0,395,1010925,5579171,1,new(-1.408f,.015f,-.052f),1);
        Visit(67116,1,395,1012308,5851848,2,new(-3.099f,0,2.832f),2);
        Visit(67116,2,155,1012309,5851901,5,new(-163.878f,304.154f,-333.052f),3);
        Visit(67116,3,155,1012309,5851901,8,new(-163.878f,304.154f,-333.052f),4,418,6);
        Visit(67116,4,418,1012310,5851858,12,new(-10.266f,1.279f,83.425f),255);
        Visit(67116,255,419,1012313,5851870,16,new(15.617f,16.007f,-6.487f),0);
        Visit(67117,0,433,1013036,5852953,2,new(-.212f,0,7.355f),1);
        Visit(67117,1,419,1012316,5853005,7,new(12.156f,16.01f,-6.99f),2);
        Visit(67117,2,419,1012317,5853030,13,new(-4.349f,27.754f,-148.272f),3);
        Visit(67117,3,419,1012180,5840614,19,new(-174.169f,-12.556f,-21.556f),255);
        Visit(67117,255,418,1012323,5853039,26,new(-50.19f,8.059f,15.481f),0);
        Visit(67118,0,418,1012323,5853039,1,new(-50.19f,8.059f,15.481f),1);
        Visit(67118,1,418,1011192,5581899,7,new(88.396f,15.091f,31.296f),2);
        Visit(67118,2,433,1013033,5852947,14,new(.004f,.022f,3.727f),255);
        Visit(67118,255,433,1013036,5852953,19,new(-.212f,0,7.355f),0);
        Visit(67119,0,433,1012328,5853072,1,new(1.755f,.003f,-9.747f),1);
        Visit(67119,1,418,1012331,5857233,2,new(-163.428f,2.171f,-5.488f),2);
        Visit(67119,2,418,1012331,5857233,4,new(-163.428f,2.171f,-5.488f),3,397,2);
        Visit(67119,3,397,1012333,5856573,7,new(481.431f,225.002f,793.149f),255);
        Visit(67119,255,397,1011231,5787359,8,new(503.105f,217.945f,790.249f),0);
        Console.WriteLine($"PASS Gateway {job} 67116-67119 choices={index%5},{index%4} synthetic arrivals; scenes/transit OPEN");
    }
    finally{foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void HopeRun(string job)
{
    const int q=65964;
    var s=Fresh(job,plain,null,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(65963),"hope prerequisite");
    var ops=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/hope-ops.json")))!;
    JsonNode? reply=null;
    bool Send(string action,int? npc=null)
    {
        var req=ops[action]!.DeepClone().AsObject();
        if(npc.HasValue) req["npc"]=npc.Value;
        var host=new QuestHost(s,_=>Op(),Console.WriteLine);
        reply=JsonSerializer.SerializeToNode(host.Handle(req));
        return (bool?)reply?["accepted"]==true;
    }
    Need(!Send("complete") && !Send("accept",1010928) && Send("accept"),"hope offer "+reply);
    s=Fresh(job,plain,null,true);
    Need(s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q).Seq==255,"hope saved");
    Need(!Send("accept") && !Send("complete",1010928) && !Send("complete",1006384) &&
        Send("complete"),"hope report "+reply);
    Need((long?)reply?["reward"]?["gil"]==10000 && reply?["reward"]?["items"] is JsonArray {Count:0},
        "hope reward "+reply);
    s=Fresh(job,plain,null,true);
    Need(!Send("complete") && !Send("accept") && s.GetQuestSnapshot(Op()).Completed.Contains(q),
        "hope repeated award");
    Console.WriteLine($"PASS Hope {job} through 65964 registered scenes, credits unverified");
}

void ForkRun(string job,int index)
{
    const string actor="test-character";
    int[] ids=[65957,65958,65959,65960];
    string[] gates=["OF_FORK65956","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(",",ids));
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"fork-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                var disabled=Read(key);
                Need(ids.Where(id=>key!="OF_QUEST_EVENT_ENEMIES" || id is 65958 or 65959)
                    .All(id=>disabled.Find(id)==null),"unsafe fork "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(ids.All(id=>plain.Find(id)==null && cat.Find(id) is {IsTrial:true}),"fork opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65956),"fork requires 65956");
        int zone=351;
        var feet=new System.Numerics.Vector3(.97f,-1.996f,-45.6f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            ForkTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,
            TownPosition=()=>zone is 129 or 351?feet:null,FieldPosition=()=>zone is 134 or 137 or 153?feet:null,
            ForkCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        int pick=index%3;
        int[] items=[7060,7059,5825];
        string? lastDeath=null;
        void Visit(int id,int seq,int area,int target,int instance,int scene,System.Numerics.Vector3 position,
            int gil=0,params (int row,int baseId,int name)[] enemies)
        {
            bool obj=target>=2000000,watch=enemies.Length>0;
            int action=obj?(id==65957?41:56):0;
            int choice=id==65960 && seq==255?pick:-1;
            string verb=seq==0?"accept":seq==255?"complete":obj?"interact":"talk";
            string label=$"fork {id} seq {seq}";
            JsonNode? reply=null;
            bool Send(Action<JsonObject>? change=null)
            {
                var req=new JsonObject{["type"]="quest-op",["op"]=verb,["questId"]=id,["seq"]=seq,["npc"]=obj?0:target,
                    ["instance"]=instance,["scene"]=scene,["result"]=1,["raw"]=new JsonArray()};
                if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
                if(obj)
                {
                    req["eventAction"]=action;
                    req["eobj"]=target;
                    if(!watch) req["previousScene"]=scene-1;
                }
                if(seq==255){req["choice"]=choice;req["raw"]=new JsonArray(1,Math.Max(choice,0));}
                change?.Invoke(req);
                reply=JsonSerializer.SerializeToNode(host.Handle(req));
                return (bool?)reply?["accepted"]==true;
            }
            feet=position;zone=140;
            Need(!Send(),label+" wrong territory");
            zone=area;
            Need(!Send(r=>r["instance"]=0) && !Send(r=>r["cancelled"]=true) &&
                !Send(r=>r["scene"]=99) && !Send(r=>r["result"]=0),label+" invalid site");
            if(seq==0) Need(!Send(r=>r["raw"]=new JsonArray(0)),label+" declined");
            if(seq==255)
                Need(!Send(r=>r["choice"]=3) && !Send(r=>r["raw"]=new JsonArray(1,(Math.Max(choice,0)+1)%3)),
                    label+" wrong reward");
            if(obj)
            {
                No(s.QuestInteract(Op(),id,target,instance,action),label+" direct interaction");
                Need(!Send(r=>r["eventAction"]=0) && !Send(r=>r["eobj"]=2005121),label+" unrelated object");
                feet=position+new System.Numerics.Vector3(20,0,0);
                Need(!Send(),label+" remote object");
                feet=position;
                if(watch)
                {
                    int warning=id==65958?6:seq==4?7:seq==7?18:29;
                    Need(!Send(r=>r["scene"]=warning) && !s.QuestFieldSpawns(Op()).Any(),label+" warning only");
                }
                else Need(!Send(r=>r.Remove("previousScene")) && !Send(r=>r["scene"]=scene-1),label+" empty handler");
            }
            Need(Send(),label+" refused "+reply);
            if(seq==255)
            {
                var reward=reply?["reward"];
                Need((long?)reward?["gil"]==gil && reward?["items"] is JsonArray list &&
                    (choice<0 ? list.Count==0 : list.Count==1 && (int?)list[0]?["item"]==items[pick] &&
                    (int?)list[0]?["qty"]==(pick==2?1:2)),label+" payout "+reward);
            }
            Reload();
            Need(!Send(),label+" duplicate");
            if(seq==255)
            {
                Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),label+" saved");
                return;
            }
            if(!watch) return;
            int count=enemies.Length;
            var order=Enumerable.Range(0,count).Select(i=>enemies[(index+(index<5?i:count-i))%count]).ToArray();
            for(int i=0;i<count;i++)
            {
                var e=Entry(id);
                Need(e.Seq==seq && e.Counters["forkStarted"]==1 && e.Counters["forkKills"]==i,label+" counter "+i);
                var pending=s.QuestFieldSpawns(Op());
                Need(pending.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(order.Skip(i).Select(k=>k.row).Order()),
                    label+" pending "+i);
                var (row,baseId,name)=order[i];
                var mob=pending.Single(m=>m.LayoutInstanceId==row);
                Need(mob.BNpcBaseId==baseId && mob.BNpcNameId==name && mob.TerritoryId==area,label+" identity "+row);
                if(lastDeath!=null) Need(!host.OnEnemyDefeated(name,"stale",lastDeath).Any(),label+" stale kill");
                feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                field=WesternWorld(s,job,area);
                lastDeath=ConfirmFieldDeath(s,field,host,job,feet,id,seq,row,name,area);
                field=null;
                Reload();
                Need(!host.OnEnemyDefeated(name,"repeat",lastDeath).Any(),label+" duplicate death");
            }
            Need(Entry(id).Seq==seq+1 && !s.QuestFieldSpawns(Op()).Any(),label+" cleared");
        }
        void Left()
        {
            Visit(65957,0,351,1010897,5579058,1,new(.97f,-1.996f,-45.6f));
            Visit(65957,1,129,1010980,5583441,2,new(-341.646f,-2.374f,10.709f));
            Visit(65957,2,129,1000909,2470123,4,new(-326.361f,12.894f,10.001f));
            Visit(65957,3,134,2005073,5583562,6,new(-1.0158f,29.5842f,172.9643f));
            Visit(65957,4,134,1010981,5584030,8,new(124.748f,45.749f,135.769f));
            Visit(65957,255,129,1000909,2470123,10,new(-326.361f,12.894f,10.001f),961);
            Visit(65958,0,129,1011020,5583524,1,new(-329.061f,12.9f,12.043f));
            Visit(65958,1,137,1010982,5584440,3,new(570.184f,20.672f,490.637f));
            Visit(65958,2,137,1010983,5584457,4,new(594.781f,8.987f,601.77f));
            Visit(65958,3,137,2005064,5584487,-1,new(603.0166f,8.9875f,577.6779f),0,(5584488,3660,3340));
            Visit(65958,4,137,1010983,5584457,10,new(594.781f,8.987f,601.77f));
            Visit(65958,255,351,1010897,5579058,11,new(.97f,-1.996f,-45.6f),1343);
        }
        void Right()
        {
            Visit(65959,0,351,1010897,5579058,1,new(.97f,-1.996f,-45.6f));
            Visit(65959,1,351,1011615,5607560,2,new(-1.328f,0,-2.67f));
            Visit(65959,2,153,1010984,5607522,4,new(-207.429f,20.869f,360.091f));
            Visit(65959,3,153,1010985,5607523,5,new(-223.684f,12.288f,48.017f));
            Visit(65959,4,153,2005065,5607524,-1,new(-225.2611f,13.1565f,56.9193f),0,
                (5607525,23,23),(5607526,23,23),(5607527,23,23));
            Visit(65959,5,153,1010985,5607523,15,new(-223.684f,12.288f,48.017f));
            Visit(65959,6,153,1010986,5607528,16,new(122.954f,24.535f,169.744f));
            Visit(65959,7,153,2005066,5607529,-1,new(109.6946f,24.1667f,174.7848f),0,
                (5607530,130,3342),(5607531,130,3342),(5607534,24,24));
            Visit(65959,8,153,1010986,5607528,26,new(122.954f,24.535f,169.744f));
            Visit(65959,9,153,1010987,5607535,27,new(-355.221f,.667f,459.374f));
            Visit(65959,10,153,2005067,5607536,-1,new(-338.4287f,-.0673f,453.4875f),0,
                (5607537,305,236),(5607538,305,236),(5607540,305,236),(5607541,305,236),(5607542,305,236));
            Visit(65959,11,153,1010987,5607535,41,new(-355.221f,.667f,459.374f));
            Visit(65959,255,153,1010984,5607522,42,new(-207.429f,20.869f,360.091f),1351);
            Visit(65960,0,153,1010984,5607522,1,new(-207.429f,20.869f,360.091f));
            Visit(65960,1,153,1010988,5607545,2,new(618.402f,22.507f,105.638f));
            Visit(65960,2,153,2005068,5607547,4,new(604.6053f,24.0559f,105.1297f));
            Visit(65960,255,351,1010897,5579058,6,new(.97f,-1.996f,-45.6f),930);
        }
        void Locked()=>Need(s.QuestAccept(Op(),65961,1010897) is {Accepted:false,Reason:"prerequisite"},"fork early join");
        Locked();
        bool leftFirst=index%2==0;
        if(leftFirst) Left(); else Right();
        cat=plain;Reload();Locked();
        cat=Read(job+"-second");Reload();
        if(leftFirst) Right(); else Left();
        cat=plain;Reload();
        Need(ids.All(s.GetQuestSnapshot(Op()).Completed.Contains),"fork reports persisted");
        Yes(s.QuestAccept(Op(),65961,1010897),"join both branches");
        Reload();
        No(s.QuestComplete(Op(),65961,1010897,-1),"wrong join receiver");
        var paid=s.QuestComplete(Op(),65961,1010992,-1);
        Yes(paid,"join report");
        Need(paid.Reward is {Gil:877,Items.Count:0},"join payout");
        Reload();
        No(s.QuestComplete(Op(),65961,1010992,-1),"double join payout");
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65961),"join persists");
        Console.WriteLine($"PASS Fork {job} through 65961 leftFirst={leftFirst} rows=12 reward={items[pick]}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void BanquetRun(string job,int index)
{
    const int first=65962,second=65963;
    string[] keys=["OF_BANQUET","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_SCENES_NEW","OF_QUEST_EOBJ",
        "OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE")
        .ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65962,65963");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"banquet-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(first)==null,"unsafe banquet "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        foreach(var id in new[]{first,second})
            Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"banquet opt-in "+id);
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65961),"both branches required");
        int zone=131;
        var feet=new System.Numerics.Vector3(-6.136f,30,19.162f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            BanquetTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone is 141 or 155?feet:null,
            TownPosition=()=>zone is 130 or 131?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        JsonNode? reply=null;
        bool Send(int id,int seq,Action<JsonObject>? change=null,bool trade=false)
        {
            var (npc,row,scene,obj,action)=(id,seq) switch
            {
                (first,0)=>(1010992,5608162,1,0,0),
                (first,1)=>(1001353,3146810,6,0,0),
                (first,2)=>(0,5608173,8,2005069,12),
                (first,3)=>(0,5608174,12,2005070,13),
                (first,4)=>(0,5572886,16,2005072,20),
                (first,255)=>(1001353,3146810,trade?19:20,0,0),
                (second,0)=>(1001353,3146810,2,0,0),
                (second,1)=>(1010997,5608170,4,0,0),
                (second,2)=>(1010998,5608517,8,0,0),
                (second,255)=>(1006384,4261335,10,0,0),
                _=>throw new ArgumentOutOfRangeException(nameof(seq))
            };
            string op=trade?"hand-over":seq==255?"complete":seq==0?"accept":obj!=0?"interact":"talk";
            var m=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=id,["seq"]=seq,
                ["npc"]=npc,["instance"]=row,["scene"]=scene,["result"]=1,["raw"]=new JsonArray()};
            if(seq==0){m["previousScene"]=id==first?0:1;m["raw"]=new JsonArray(1);}
            if(id==second && seq==1){m["previousScene"]=3;m["confirmed"]=true;}
            if(id==second && seq==2) m["previousScene"]=7;
            if(obj!=0){m["eobj"]=obj;m["eventAction"]=action;}
            if(trade)
            {
                m["eventItem"]=2001545;
                m["items"]=new JsonArray(new JsonObject{["eventItemId"]=2001545,["count"]=1});
                m["raw"]=new JsonArray(1);
            }
            else if(seq==255)
            {
                m["choice"]=-1;m["raw"]=new JsonArray(1,0);
                if(id==first) m["previousScene"]=19;
            }
            change?.Invoke(m);
            reply=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int id,int seq,int next)
        {
            Need(!Send(id,seq,r=>r["instance"]=0) && !Send(id,seq,r=>r["cancelled"]=true) &&
                !Send(id,seq,r=>r["result"]=0),"banquet rejected invalid site "+id+"/"+seq);
            Need(Send(id,seq),"banquet stage "+id+"/"+seq+" "+reply);
            Reload();
            Need(Entry(id).Seq==next && !Send(id,seq),"banquet repeated stage "+id+"/"+seq);
        }
        void Report(int id,long gil)
        {
            Need(!Send(id,255,r=>r["choice"]=0) && !Send(id,255,r=>r["raw"]=new JsonArray(0,0)) &&
                Send(id,255),"banquet report "+id+" "+reply);
            Need((long?)reply?["reward"]?["gil"]==gil && reply?["reward"]?["items"] is JsonArray {Count:0},
                "banquet pay "+reply);
            Reload();
            Need(!Send(id,255) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"banquet double claim "+id);
        }
        No(s.QuestAccept(Op(),second,1001353),"banquet premature");
        Visit(first,0,1);
        zone=130;feet=new(21.073f,7.45f,-78.782f);
        Visit(first,1,2);
        zone=141;feet=new(-289.149f,22.817f,-56.655f);
        No(s.QuestInteract(Op(),first,2005069,5608173,12),"banquet direct wait");
        Need(!Send(first,3) && !Send(first,2,r=>r["instance"]=5608174) &&
            !Send(first,2,r=>r["eventAction"]=13),"banquet distinct waits");
        Visit(first,2,3);
        Need(!Send(first,3,r=>r["scene"]=15) && !Send(first,3,r=>r["eobj"]=2005071),"banquet bystander");
        Visit(first,3,4);
        feet=new(-289.697f,22.835f,-56.298f);
        Need(!Send(first,4,r=>r["scene"]=18) && !Send(first,4,r=>r["eventAction"]=0),"banquet pickup");
        Visit(first,4,255);
        int Held()=>Entry(first).Counters.GetValueOrDefault("UI8BH");
        zone=130;feet=new(21.073f,7.45f,-78.782f);
        bool Trade(Action<JsonObject>? change=null)=>Send(first,255,change,true);
        Need(Held()==1 && !Send(first,255) && !Trade(r=>r["cancelled"]=true) &&
            !Trade(r=>r["items"]![0]!["eventItemId"]=2001546) && !Trade(r=>r["items"]![0]!["count"]=2) &&
            !Trade(r=>r.Remove("items")) && Held()==1,"banquet invalid trade");
        Need(Trade(),"banquet trade "+reply);
        Reload();
        Need(Held()==0 && !Trade(),"banquet consumed");
        Report(first,869);
        Need(!Send(second,0,r=>r["previousScene"]=0),"banquet missing offer scene");
        Visit(second,0,1);
        zone=131;feet=new(-22.334f,38.01f,83.423f);
        Need(!Send(second,1,r=>r["scene"]=5),"banquet aside");
        Need(!Send(second,1,r=>r.Remove("confirmed")) && !Send(second,1,r=>r["confirmed"]=false),
            "banquet confirmation required");
        Visit(second,1,2);
        zone=141;feet=new(78.421f,-.636f,-166.331f);
        Need(!Send(second,2,r=>r["previousScene"]=6),"banquet wrong transition");
        Visit(second,2,255);
        Need(!Send(second,255),"banquet wrong report territory");
        zone=155;feet=new(263.6f,303.1f,-199.969f);
        Report(second,1502);
        Console.WriteLine($"PASS Banquet {job} through 65963 two waits, pickup and trade");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void Search65956Run(string job,int index)
{
    const int q=65956;
    string[] gates=["OF_SEARCH65956","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65956");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"search65956-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe search65956 "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"search65956 opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(70127),"bridge required");
        int zone=351;
        var feet=new System.Numerics.Vector3(.97f,-1.996f,-45.6f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            Search65956Trial=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone==156?feet:null,
            TownPosition=()=>zone is 131 or 351?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reply=null;
        bool Send(int seq,Action<JsonObject>? change=null)
        {
            var (action,npc,row,scene)=seq switch
            {
                0=>("accept",1010897,5579058,1),
                1=>("interact",0,5607483,3),
                2=>("talk",1011612,5607515,5),
                3=>("talk",1010979,5607484,6),
                255=>("complete",1008969,4725177,7),
                _=>throw new ArgumentOutOfRangeException(nameof(seq))
            };
            var req=new JsonObject{["type"]="quest-op",["op"]=action,["questId"]=q,["seq"]=seq,["npc"]=npc,
                ["instance"]=row,["scene"]=scene,["result"]=1,["raw"]=new JsonArray()};
            if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
            if(seq==1){req["eventAction"]=41;req["eobj"]=2005060;}
            if(seq==255){req["choice"]=-1;req["raw"]=new JsonArray(1,0);}
            change?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,int next)
        {
            Need(!Send(seq,r=>r["instance"]=0) && !Send(seq,r=>r["cancelled"]=true) &&
                !Send(seq,r=>r["result"]=0),"search invalid "+seq);
            Need(Send(seq),"search advance "+seq+" "+reply);
            Reload();
            Need(Entry().Seq==next && !Send(seq),"search duplicate "+seq);
        }
        Need(!Send(0,r=>r["raw"]=new JsonArray(0)) && !Send(0,r=>r["instance"]=4725177),"search offer");
        Visit(0,1);
        No(s.QuestInteract(Op(),q,2005060,5607483,41),"search direct");
        No(s.Search65956Scene(Op(),2005060,5607483,41,2),"search empty scene");
        Need(!Send(1),"search distant");
        feet=new(-4.12f,.018f,-9.618f);
        Need(!Send(1,r=>r["scene"]=2) && !Send(1,r=>r["eventAction"]=0) &&
            !Send(1,r=>r["eobj"]=2005061),"search object");
        Visit(1,2);
        feet=new(7.736f,-.015f,-8.408f);
        Need(!Send(2,r=>r["scene"]=4),"search aside");
        Visit(2,3);
        feet=new(27.0432f,32.4125f,-697.3525f);
        Need(!Send(3),"search wrong territory");
        zone=156;
        Need(!Send(3,r=>r["instance"]=5607483),"search wrong placement");
        Visit(3,255);
        zone=351;feet=new(.992f,-1.996f,-45.701f);
        Need(!Send(255,r=>{r["npc"]=1010897;r["instance"]=5579058;}) && !Send(255,r=>r["scene"]=8) &&
            !Send(255,r=>r["choice"]=0) && !Send(255,r=>r["raw"]=new JsonArray(0,0)) &&
            Send(255),"search report "+reply);
        Need((long?)reply?["reward"]?["gil"]==517 && reply?["reward"]?["items"] is JsonArray {Count:0},"search reward "+reply);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"search duplicate award");
        Console.WriteLine($"PASS Search65956 {job} through 65956 object 5607483 and NPC 5607484");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void OathRun(string job,int index)
{
    const int q=65965;
    string[] gates=["OF_OATH","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_FLOWERS").Append("OF_QUEST_ALLOW_HANDOVER").Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65965");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"oath-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe oath "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"oath opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65905),"rift required");
        int zone=351;
        var feet=new System.Numerics.Vector3(-.046f,-1.999f,-42.252f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            OathTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone==156?feet:null,
            TownPosition=()=>zone is 131 or 351?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reply=null;
        bool Send(int seq,Action<JsonObject>? alter=null)
        {
            var req=new JsonObject {["type"]="quest-op",["questId"]=q,["seq"]=seq,["result"]=1};
            var (name,npc,instance,scene)=seq switch
            {
                0=>("accept",1011000,5580856,1),
                1=>("interact",0,5580959,7),
                255=>("complete",1010897,5579058,13),
                _=>throw new ArgumentOutOfRangeException(nameof(seq))
            };
            req["op"]=name;req["npc"]=npc;req["instance"]=instance;req["scene"]=scene;
            if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
            if(seq==1){req["previousScene"]=6;req["eobj"]=2005045;req["eventAction"]=0;}
            if(seq==255){req["choice"]=-1;req["raw"]=new JsonArray(1,0);}
            alter?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        No(s.QuestAccept(Op(),65906,1010897),"flowers before oath");
        Need(!Send(0,r=>r["raw"]=new JsonArray(0)) && !Send(0,r=>r["cancelled"]=true) && Send(0),"oath offer "+reply);
        Reload();
        Need(Entry().Seq==1 && !Send(255) && !Send(1),"oath premature report");
        No(s.QuestInteract(Op(),q,2005045,5580959,0),"oath direct");
        No(s.OathScene(Op(),2005045,5580959,6,6),"oath unfinished");
        zone=156;feet=new(-145.4104f,43.656f,-188.6168f);
        Need(!Send(1),"oath outside object");
        feet=new(-146.4104f,43.656f,-188.6168f);
        Need(!Send(1,r=>r["instance"]=0) && !Send(1,r=>r["previousScene"]=5) &&
            !Send(1,r=>r["cancelled"]=true) && !Send(1,r=>r["result"]=0) && Send(1),"oath interaction "+reply);
        Reload();
        Need(Entry().Seq==255 && !Send(1) && !Send(255),"oath return");
        zone=351;feet=new(.97f,-1.996f,-45.6f);
        Need(!Send(255,r=>r["scene"]=14) && !Send(255,r=>r["choice"]=0) &&
            !Send(255,r=>r["raw"]=new JsonArray(0,0)) && Send(255),"oath report "+reply);
        Need((long?)reply?["reward"]?["gil"]==7000 && reply?["reward"]?["items"] is JsonArray {Count:0},"oath reward "+reply);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"oath repeated award");

        Environment.SetEnvironmentVariable("OF_FLOWERS","1");
        Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","1");
        cat=plain;Reload();
        void Start(int id,int npc)=>Yes(s.QuestAccept(Op(),id,npc),"start "+id);
        void Talk(int id,int npc)=>Yes(s.QuestTalk(Op(),id,npc),"talk "+id+" "+npc);
        void Finish(int id,int npc,int gil)
        {
            Reload();
            var paid=s.QuestComplete(Op(),id,npc,-1);
            Yes(paid,"report "+id);
            Need(paid.Reward is {Items.Count:0} pay && pay.Gil==gil,"reward "+id);
            Reload();
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"persist "+id);
            No(s.QuestComplete(Op(),id,npc,-1),"double reward "+id);
        }
        void Interview(int id,int first,int receiver)
        {
            for(int i=0;i<4;i++)
            {
                int person=first+(index+(index<4?i:4-i))%4;
                No(s.QuestComplete(Op(),id,receiver,-1),"incomplete interviews");
                Talk(id,person);
                Reload();
                No(s.QuestTalk(Op(),id,person),"duplicate interview");
            }
        }
        Start(65906,1010897);Talk(65906,1010903);
        var ops=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/flowers-ops.json")))!;
        foreach(var (stage,npc,item) in new[]{(2,1001304,2001546),(3,1010929,2001547)})
        {
            bool Trade(Action<JsonObject>? change=null)
            {
                var request=ops[stage.ToString()]!.DeepClone().AsObject();
                change?.Invoke(request);
                reply=JsonSerializer.SerializeToNode(host.Handle(request));
                return (bool?)reply?["accepted"]==true;
            }
            Reload();
            No(s.QuestHandOver(Op(),65906,npc),"empty delivery");
            No(s.QuestHandOver(Op(),65906,npc,4003093-item),"wrong delivery");
            Environment.SetEnvironmentVariable("OF_FLOWERS","0");
            try {No(s.QuestHandOver(Op(),65906,npc),"flag change");}
            finally {Environment.SetEnvironmentVariable("OF_FLOWERS","1");}
            Need(!Trade(r=>r["cancelled"]=true) && !Trade(r=>r["raw"]=new JsonArray(0)) &&
                !Trade(r=>r.Remove("items")) && !Trade(r=>r["items"]![0]!["count"]=2) &&
                !Trade(r=>r["items"]!.AsArray().Add(new JsonObject {["eventItemId"]=4003093-item})),"bad flowers");
            Reload();
            var entry=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65906);
            Need(entry.Seq==stage && entry.Counters.GetValueOrDefault("UI8BH")==1 &&
                entry.Counters.GetValueOrDefault("UI8BL")==0,"flower inventory "+stage);
            Need(Trade(),"trade "+stage+" "+reply);
            Need(!Trade(),"trade replay");
        }
        Finish(65906,1010930,658);
        Start(65907,1010930);Talk(65907,1010931);Interview(65907,1010939,1010951);Finish(65907,1010951,617);
        Start(65908,1010951);Talk(65908,1006384);Talk(65908,1009974);Finish(65908,1010953,767);
        Start(65909,1010953);Finish(65909,1010896,517);
        Start(65927,1010896);Talk(65927,1010911);Talk(65927,1006530);Talk(65927,1010954);
        Interview(65927,1010955,1010961);Finish(65927,1010961,901);
        Console.WriteLine($"PASS Oath {job} through 65927 two trades and two groups of four interviews");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void CrateRun(string job,int index)
{
    const int q=65901;
    string[] gates=["OF_CRATE","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65901");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"crate-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe crate "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"crate opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65900),"market required");
        int zone=145;
        var feet=new System.Numerics.Vector3(192.4271f,-27.4823f,199.3513f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            CrateTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>zone==145?feet:null,
            TownPosition=()=>zone is 131 or 351?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        var ops=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/crate-ops.json")))!;
        JsonNode? reply=null;
        bool Send(int seq,Action<JsonObject>? alter=null)
        {
            var req=ops[seq.ToString()]!.DeepClone().AsObject();
            alter?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,int next)
        {
            int current=zone;
            zone=156;
            Need(!Send(seq),"crate wrong territory "+seq);
            zone=current;
            Need(!Send(seq,r=>r["instance"]=0) && !Send(seq,r=>r["cancelled"]=true) &&
                !Send(seq,r=>r["scene"]=8) && !Send(seq,r=>r["result"]=0),"crate invalid site "+seq);
            Need(Send(seq),"crate stage "+seq+" "+reply);
            Reload();
            Need(Entry().Seq==next && !Send(seq),"crate duplicate "+seq);
        }
        int Held()=>Entry().Counters.GetValueOrDefault("UI8BH");
        Need(!Send(0,r=>r["raw"]=new JsonArray(0)) && !Send(0,r=>r.Remove("previousScene")),"crate offer");
        Visit(0,1);
        Need(Held()==0,"crate before pickup");
        feet=new(192.9429f,-27.0728f,203.6034f);
        Need(!Send(1,r=>{r["instance"]=5581764;r["eobj"]=2005114;r["scene"]=6;}) &&
            !Send(1,r=>r["eventAction"]=1) && !Send(1,r=>r["instance"]=5581764),"crate passive object");
        feet=new(192.9044f,-26.6516f,203.6162f);
        Visit(1,2);
        Need(Held()==1,"crate single pickup");
        No(s.QuestHandOver(Op(),q,1010850),"crate no receipt");
        No(s.QuestHandOver(Op(),q,1010850,2001498),"crate no scene");
        No(s.QuestTalk(Op(),q,1010853),"crate skipped delivery");
        zone=131;
        Need(!Send(2),"crate far delivery");
        feet=new(53.33f,9.995f,-10.208f);
        Need(!Send(2,r=>r["scene"]=9) && !Send(2,r=>r.Remove("previousScene")) &&
            !Send(2,r=>r["raw"]=new JsonArray(0)) && !Send(2,r=>r.Remove("items")) &&
            !Send(2,r=>r["items"]![0]!["count"]=2) && !Send(2,r=>r["items"]![0]!["eventItemId"]=2001499) &&
            !Send(2,r=>r["eventItem"]=2001499) && !Send(2,r=>r["cancelled"]=true),"crate malformed trade");
        Reload();
        Need(Entry().Seq==2 && Held()==1,"crate retained on refusal");
        Visit(2,3);
        Need(Held()==0,"crate consumed");
        feet=new(137.255f,4,-20.554f);
        Visit(3,255);
        feet=new(-3.666f,.015f,-7.018f);
        Need(!Send(255),"crate report territory");
        zone=351;
        Need(!Send(255,r=>r["choice"]=0) && !Send(255,r=>r["raw"]=new JsonArray(0,0)) &&
            !Send(255,r=>r["scene"]=17) && Send(255),"crate report "+reply);
        Need((long?)reply?["reward"]?["gil"]==1077 && reply?["reward"]?["items"] is JsonArray {Count:0},"crate reward "+reply);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"crate repeated award");
        Console.WriteLine($"PASS Crate {job} through 65901 pickup=1 delivery=1");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void CrossroadsRun(string job,int index)
{
    const int q=65954;
    const string actor="test-character";
    string[] gates=["OF_CROSSROADS","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65954");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"crossroads-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe crossroads "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"crossroads opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65927),"65927 required");
        int zone=156;
        var feet=new System.Numerics.Vector3(33.28f,20.493f,-655.177f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            CrossroadsTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,TownPosition=()=>zone==131?feet:null,FieldPosition=()=>zone!=131?feet:null,
            CrossroadsCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reply=null;
        bool Send(int seq,Action<JsonObject>? alter=null)
        {
            var (action,npc,instance,scene)=seq switch
            {
                0=>("accept",1010961,5607157,1),
                1=>("talk",1009057,4852225,2),
                2=>("talk",1009057,4852225,6),
                3=>("talk",1006454,4262396,8),
                4=>("range",0,5607357,-1),
                5=>("range",0,5607356,-1),
                255=>("complete",1006454,4262396,52),
                _=>throw new ArgumentOutOfRangeException(nameof(seq))
            };
            var req=new JsonObject {["type"]="quest-op",["questId"]=q,["seq"]=seq,["result"]=1,
                ["op"]=action,["npc"]=npc,["instance"]=instance,["scene"]=scene};
            if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
            if(seq==255){req["choice"]=-1;req["raw"]=new JsonArray(1,0);}
            if(action=="range"){req["listener"]=5000000;req["levelRow"]=instance;}
            alter?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,System.Numerics.Vector3 pos)
        {
            feet=pos;
            int correct=zone;zone=146;
            Need(!Send(seq),"crossroads wrong territory "+seq);
            zone=correct;
            Need(!Send(seq,r=>r["instance"]=0) && !Send(seq,r=>r["cancelled"]=true) &&
                !Send(seq,r=>r["scene"]=27) && !Send(seq,r=>r["result"]=0),"crossroads invalid site "+seq);
            Need(Send(seq),"crossroads stage "+seq+" "+reply);
            Reload();
            Need(!Send(seq),"crossroads duplicate "+seq);
        }
        Need(!Send(0,r=>r["raw"]=new JsonArray(0)) && !Send(0,r=>r.Remove("previousScene")),"crossroads offer");
        Visit(0,feet);
        zone=131;
        Visit(1,new(-25.488f,38.01f,83.374f));
        Need(!Send(2,r=>r["scene"]=2),"crossroads stale talk at same NPC");
        Visit(2,feet);
        zone=155;
        var receiver=new System.Numerics.Vector3(-168.823f,304.154f,-328.642f);
        Visit(3,receiver);
        var placements=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/quests/trial/65954.json")))!
            ["trial"]!["eventEnemies"]!.AsArray().Select(x=>x!["eventEnemy"]!["placement"]!).ToDictionary(x=>(int)x["levelId"]!);
        Need(placements.Count==12,"crossroads distinct placements");
        int[][] rows=[[5607264,5607265,5607266,5607269,5607271,5607272],[5607212,5607213,5607214,5607215,5607216,5607217]];
        int[][] bases=[[387,387,387,3659,3659,3659],[398,398,398,398,398,3658]];
        int[][] names=[[637,637,637,3339,3339,3339],[1849,1849,1849,1849,1849,3337]];
        System.Numerics.Vector3[] triggers=[new(-496.698f,206.365f,-363.696f),new(126.146f,374.197f,-652.674f)];
        string? oldDeath=null;
        for(int phase=0;phase<2;phase++)
        {
            int seq=phase+4;
            var order=Enumerable.Range(0,6).Select(i=>(index+phase+(index<6?i:6-i))%6).ToArray();
            feet=triggers[1-phase];
            Need(Entry().Seq==seq && !s.QuestFieldSpawns(Op()).Any() && !Send(seq),"crossroads distant trigger");
            feet=triggers[phase];
            Need(!Send(seq,r=>r["listener"]=5010000) && !Send(seq,r=>r["scene"]=phase==0?10:28) &&
                !Send(seq,r=>r["levelRow"]=phase==0?5607356:5607357),"crossroads invalid trigger");
            feet=triggers[phase]+new System.Numerics.Vector3(6.2f,0,0);
            Need(!Send(seq),"crossroads outside radius "+seq);
            feet=triggers[phase]+new System.Numerics.Vector3(0,6.2f,0);
            Need(!Send(seq),"crossroads other elevation "+seq);
            Visit(seq,triggers[phase]);
            if(phase==1)
                Need(oldDeath!=null && !host.OnEnemyDefeated(637,"previous",oldDeath).Any(),"crossroads previous squad");
            for(int i=0;i<6;i++)
            {
                feet=receiver;
                Need(!Send(255),"crossroads early report");
                var e=Entry();
                Need(e.Seq==seq && e.Counters["crossroadsStarted"]==1 && e.Counters["crossroadsKills"]==i,
                    $"crossroads progress {seq} {i}");
                var pending=s.QuestFieldSpawns(Op());
                Need(pending.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(order.Skip(i).Select(k=>rows[phase][k]).Order()),
                    $"crossroads pending {seq} {i}");
                int k=order[i],row=rows[phase][k],name=names[phase][k];
                var mob=pending.Single(m=>m.LayoutInstanceId==row);
                Need(mob.BNpcBaseId==bases[phase][k] && mob.BNpcNameId==name,"crossroads identity "+row);
                var placement=placements[row];
                var pos=placement["position"]!;
                Need(mob.TerritoryId==(int)placement["territoryId"]! && mob.X==(double)pos[0]! &&
                    mob.Y==(double)pos[1]! && mob.Z==(double)pos[2]! && mob.Yaw==(double)placement["yaw"]!,
                    "crossroads placement "+row);
                feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                field=WesternWorld(s,job,155);
                string dead=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,name,155);
                if(phase==0 && k==1) oldDeath=dead;
                field=null;
                Reload();
                Need(!host.OnEnemyDefeated(name,"stale",dead).Any(),"crossroads replayed defeat");
            }
            Need(Entry().Seq==(phase==0?5:255) && !s.QuestFieldSpawns(Op()).Any(),"crossroads clear "+seq);
        }
        feet=receiver;
        Need(!Send(255,r=>r["scene"]=8) && !Send(255,r=>r["choice"]=0) &&
            !Send(255,r=>r["raw"]=new JsonArray(0,0)) && Send(255),"crossroads report "+reply);
        Need((long?)reply?["reward"]?["gil"]==2000 && reply?["reward"]?["items"] is JsonArray {Count:0},"crossroads reward "+reply);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"crossroads duplicate reward");
        Console.WriteLine($"PASS Crossroads {job} through 65954 6+6 distinct rows order={index}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void InterceptRun(string job,int index)
{
    const int q=65904;
    const string actor="test-character";
    string[] gates=["OF_INTERCEPT","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65904");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"intercept-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe intercept "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"intercept opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(69424),"69424 required");
        int zone=147;
        var feet=new System.Numerics.Vector3(-29.937f,46.965f,32.56f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            InterceptTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            InterceptCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        var ops=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/intercept-ops.json")))!;
        JsonNode? reply=null;
        bool Send(int seq,Action<JsonObject>? alter=null)
        {
            var req=ops[seq.ToString()]!.DeepClone().AsObject();
            alter?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,System.Numerics.Vector3 pos)
        {
            feet=pos;
            zone=146;
            Need(!Send(seq),"intercept wrong territory "+seq);
            zone=147;
            Need(!Send(seq,r=>r["instance"]=0) && !Send(seq,r=>r["cancelled"]=true) &&
                !Send(seq,r=>r["scene"]=8) && !Send(seq,r=>r["result"]=0),"intercept invalid site "+seq);
            Need(Send(seq),"intercept stage "+seq+" "+reply);
            Reload();
            Need(!Send(seq),"intercept duplicate "+seq);
        }
        Need(!Send(0,r=>r["raw"]=new JsonArray(0)) && !Send(0,r=>r.Remove("previousScene")),"intercept offer");
        var leader=feet;
        Visit(0,leader);
        Visit(1,new(-72.124f,47,-8.849f));
        feet=new(-133.928f,59.647f,-94.225f);
        Need(!Send(2,r=>r["scene"]=16) && !Send(2,r=>r["scene"]=20),"intercept ambient");
        Visit(2,feet);
        int[][] rows=[[5589314,5589315,5589318],[5589325,5589332,5654263]];
        int[][] bases=[[55,3566,64],[62,3566,3657]];
        int[][] names=[[53,3118,61],[59,3118,3335]];
        System.Numerics.Vector3[] triggers=[new(-257.42f,61.712f,-65.808f),new(-265.662f,84.268f,-178.491f)];
        string? oldDeath=null;
        for(int phase=0;phase<2;phase++)
        {
            int seq=phase+3;
            var order=Enumerable.Range(0,3).Select(i=>(index+phase+(index%6<3?i:3-i))%3).ToArray();
            feet=triggers[1-phase];
            Need(Entry().Seq==seq && !s.QuestFieldSpawns(Op()).Any() && !Send(seq),"intercept distant trigger");
            feet=triggers[phase];
            Need(!Send(seq,r=>r["listener"]=5010000) && !Send(seq,r=>r["scene"]=phase==0?21:27) &&
                !Send(seq,r=>r["levelRow"]=phase==0?5584276:5584274),"intercept invalid trigger");
            feet=triggers[phase]+new System.Numerics.Vector3(6.2f,0,0);
            Need(!Send(seq),"intercept outside radius "+seq);
            feet=triggers[phase]+new System.Numerics.Vector3(0,3.6f,0);
            Need(!Send(seq),"intercept other elevation "+seq);
            Visit(seq,triggers[phase]);
            if(phase==1)
                Need(oldDeath!=null && !host.OnEnemyDefeated(3118,"previous",oldDeath).Any(),"intercept previous squad");
            for(int i=0;i<3;i++)
            {
                feet=new(-110.363f,64.86f,-127.259f);
                Need(!Send(5),"intercept early report");
                var e=Entry();
                Need(e.Seq==seq && e.Counters["interceptStarted"]==1 && e.Counters["interceptKills"]==i,
                    $"intercept progress {seq} {i}");
                var pending=s.QuestFieldSpawns(Op());
                Need(pending.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(order.Skip(i).Select(k=>rows[phase][k]).Order()),
                    $"intercept pending {seq} {i}");
                int k=order[i],row=rows[phase][k],name=names[phase][k];
                var mob=pending.Single(m=>m.LayoutInstanceId==row);
                Need(mob.BNpcBaseId==bases[phase][k] && mob.BNpcNameId==name,"intercept identity "+row);
                feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                field=WesternWorld(s,job,147);
                string dead=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,name,147);
                if(phase==0 && k==1) oldDeath=dead;
                field=null;
                Reload();
                Need(!host.OnEnemyDefeated(name,"stale",dead).Any(),"intercept replayed defeat");
            }
            Need(Entry().Seq==seq+1 && !s.QuestFieldSpawns(Op()).Any(),"intercept clear "+seq);
        }
        Visit(5,new(-110.363f,64.86f,-127.259f));
        feet=leader;
        Need(Entry().Seq==255 && !Send(255,r=>r["choice"]=0) && !Send(255,r=>r["raw"]=new JsonArray(0,0)) &&
            Send(255),"intercept report "+reply);
        Need((long?)reply?["reward"]?["gil"]==758 && reply?["reward"]?["items"] is JsonArray {Count:0},"intercept reward "+reply);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"intercept duplicate reward");
        Console.WriteLine($"PASS Intercept {job} through 65904 3+3 distinct rows order={index%6}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void MarketRun(string job,int index)
{
    const int q=65900;
    const string actor="test-character";
    string[] gates=["OF_MARKET","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65900");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"market-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe market "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"market opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65899),"pillars required");
        int zone=145;
        var feet=new System.Numerics.Vector3(-17.218f,-10.015f,-18.482f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            MarketTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            MarketCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        var ops=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/market-ops.json")))!;
        JsonNode? reply=null;
        bool Send(int seq,Action<JsonObject>? alter=null)
        {
            var req=ops[seq.ToString()]!.DeepClone().AsObject();
            alter?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,System.Numerics.Vector3 pos)
        {
            feet=pos;
            zone=146;
            Need(!Send(seq),"market wrong territory "+seq);
            zone=145;
            Need(!Send(seq,r=>r["instance"]=0) && !Send(seq,r=>r["cancelled"]=true) &&
                !Send(seq,r=>r["scene"]=8) && !Send(seq,r=>r["result"]=0),"market invalid site "+seq);
            Need(Send(seq),"market stage "+seq+" "+reply);
            Reload();
            Need(!Send(seq),"market duplicate "+seq);
        }
        Need(!Send(0,r=>r["raw"]=new JsonArray(0)) && !Send(0,r=>r.Remove("previousScene")),"market offer");
        Visit(0,feet);
        Visit(1,new(349.11f,23.12f,103.83f));
        Need(!s.QuestFieldSpawns(Op()).Any() && !Send(2),"market distant trigger");
        Visit(2,new(333.6079f,-11.1239f,141.5884f));
        int[] bases=[363,372,364,2844];
        var order=Enumerable.Range(0,4).Select(i=>5589283+((index+(index<4?i:4-i))%4)).ToArray();
        var wait=new System.Numerics.Vector3(199.7179f,-14.7115f,162.4899f);
        var report=new System.Numerics.Vector3(192.4271f,-27.4823f,199.3513f);
        for(int i=0;i<4;i++)
        {
            feet=wait;
            Need(!Send(3),"market early wait");
            feet=report;
            Need(!Send(255),"market early report");
            var e=Entry();
            Need(e.Seq==2 && e.Counters["marketStarted"]==1 && e.Counters["marketKills"]==i,"market progress "+i);
            var pending=s.QuestFieldSpawns(Op());
            Need(pending.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(order.Skip(i).Order()),"market remaining "+i);
            int row=order[i],name=row==5589286?3333:3332;
            var mob=pending.Single(m=>m.LayoutInstanceId==row);
            Need(mob.BNpcBaseId==bases[row-5589283] && mob.BNpcNameId==name,"market identity");
            feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
            field=WesternWorld(s,job,145);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,2,row,name,145);
            field=null;
            Reload();
            Need(!host.OnEnemyDefeated(name,"stale",dead).Any(),"market replayed defeat");
        }
        Need(Entry().Seq==3 && !s.QuestFieldSpawns(Op()).Any(),"market clear");
        feet=wait;
        Need(!Send(3,r=>r["eventAction"]=1) && !Send(3,r=>r["eobj"]=2005107),"market wrong wait");
        Visit(3,wait);
        feet=report;
        Need(Entry().Seq==255 && !Send(255,r=>r["choice"]=0) && !Send(255,r=>r["raw"]=new JsonArray(0,0)) &&
            !Send(255,r=>r["scene"]=9) && Send(255),"market report "+reply);
        Need((long?)reply?["reward"]?["gil"]==958 && reply?["reward"]?["items"] is JsonArray {Count:0},"market reward "+reply);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"market duplicate reward");
        Console.WriteLine($"PASS Market {job} through 65900 rows={string.Join(",",order)}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void HarriersRun(string job,int index)
{
    const int q=65613,leader=1009996;
    const string actor="test-character";
    string[] gates=["OF_HARRIERS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65613");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"harriers-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe harriers "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"harriers opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65611),"snow required");
        int zone=155;
        var post=new System.Numerics.Vector3(-902.586f,229.206f,-9.69f);
        var feet=post;
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            HarriersTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            HarriersCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,bool cancel=false,int action=1,int pick=-1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",3=>"interact",5=>"range",255=>"complete",_=>"talk"},
                ["questId"]=q,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,["choice"]=pick,
                ["cancelled"]=cancel,["result"]=1};
            if(seq==3){req["eobj"]=2004657;req["eventAction"]=action;}
            if(seq==5){req["listener"]=5000000;req["levelRow"]=row;}
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        void Visit(int seq,int npc,int row,int scene,System.Numerics.Vector3 pos)
        {
            feet=pos;
            zone=156;
            Need(!Send(seq,npc,row,scene),"harriers zone "+seq);
            zone=155;
            Need(!Send(seq,npc,row+1,scene) && !Send(seq,npc,row,scene,true) &&
                !Send(seq,npc,row,scene+1) && Send(seq,npc,row,scene),"harriers stage "+seq+" "+reply);
            Reload();
            Need(!Send(seq,npc,row,scene),"harriers replay "+seq);
        }
        Visit(0,leader,5036018,0,post);
        Visit(1,1009997,5036019,5,new(-897.185f,230.426f,-17.502f));
        Visit(2,1010148,5040252,8,new(-427.115f,235.946f,-119.768f));
        Need(!Send(3,0,5040259,12),"distant footprint");
        feet=new(-395.285f,239.6124f,343.8315f);
        Need(!Send(3,0,5040259,12,action:2),"wrong search action");
        Visit(3,0,5040259,12,feet);
        Visit(4,1010149,5040285,19,new(-302.052f,233.102f,406.058f));
        Need(!s.QuestFieldSpawns(Op()).Any() && !Send(5,0,5040702,25),"no distant ambush");
        Visit(5,0,5040702,25,new(-190.0512f,220.8322f,438.9562f));
        int[] order=index%2==0?[5040708,5040710]:[5040710,5040708];
        var rescue=new System.Numerics.Vector3(-190.11f,221.134f,438.86f);
        for(int i=0;i<2;i++)
        {
            feet=rescue;
            Need(!Send(6,1010150,5040289,33),"harriers early talk");
            var e=Entry();
            Need(e.Seq==5 && e.Counters["harriersStarted"]==1 && e.Counters["harriersKills"]==i && e.Vars[0]==0,
                "harriers progress "+i);
            var pending=s.QuestFieldSpawns(Op());
            Need(pending.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(order.Skip(i).Order()),"harriers rows "+i);
            int row=order[i];
            var mob=pending.Single(m=>m.LayoutInstanceId==row);
            Need(mob.BNpcBaseId==(row==5040708?726:3122) && mob.BNpcNameId==3182,"harriers identity");
            feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
            field=WesternWorld(s,job,155);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,5,row,3182,155);
            field=null;
            Reload();
            Need(!host.OnEnemyDefeated(3182,"old",dead).Any(),"harriers stale death");
        }
        Need(Entry().Seq==6 && !s.QuestFieldSpawns(Op()).Any(),"harriers cleared");
        Visit(6,1010150,5040289,33,rescue);
        Visit(7,1010151,5040290,36,new(158.74f,222.4f,302.998f));
        feet=new(229.48f,221.973f,347.31f);
        Need(!Send(255,1010191,5040743,41,pick:1) && Send(255,1010191,5040743,41),"harriers report "+reply);
        Need((long?)reply?["reward"]?["gil"]==799,"harriers reward "+reply);
        Reload();
        Need(!Send(255,1010191,5040743,41) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"harriers duplicate");
        Console.WriteLine($"PASS Harriers {job} through 65613 first={order[0]}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void CheckRegisteredResult(RunService service,int cfc,int territory,int content,int candidate,Func<int> seq,Func<bool> back,
    Func<int,DutySession> attempt,Action reload,Func<DutySession,bool> register,Func<DutySession,int,int,QuestOutcome> clear,Action enter,int clearSeq=4)
{
    Need(seq()==clearSeq && !back(),$"CFC {cfc} no result");
    No(service.QuestDutyCleared(Op(),cfc),$"CFC {cfc} bare notice");
    var foreign=attempt(101);
    Need(foreign.Enter(1)==null && !foreign.DirectorCleared(101,territory,content) && !register(foreign),$"CFC {cfc} foreign");
    var withdrawn=attempt(102);
    Need(register(withdrawn) && withdrawn.Leave()==null,$"CFC {cfc} withdraw");
    No(clear(withdrawn,territory,102),$"CFC {cfc} withdrawn");
    var stale=attempt(103);
    Need(register(stale) && stale.Enter(3)==null && stale.DirectorCleared(103,territory,content),$"CFC {cfc} old result");
    reload();
    var badRoster=attempt(107);
    badRoster.Party[1]=badRoster.Party[1] with {Slot=0};
    Need(!register(badRoster),"duplicate slot at registration");
    var changed=attempt(108);
    Need(register(changed) && changed.Enter(5)==null && changed.DirectorCleared(108,territory,content),"late roster change");
    changed.Party.RemoveAt(0);
    No(clear(changed,territory,108),"short party before applying result");
    var malformed=attempt(104);
    Need(register(malformed) && malformed.Enter(4)==null,"party fixture");
    malformed.Party.RemoveAt(0);
    Need(!malformed.DirectorCleared(104,territory,content),"short party");
    var duplicate=attempt(105);
    Need(register(duplicate) && duplicate.Enter(5)==null,"slot fixture");
    duplicate.Party[1]=duplicate.Party[1] with {Slot=0};
    Need(!duplicate.DirectorCleared(105,territory,content),"duplicate party slot");
    var wrongRole=attempt(106);
    Need(register(wrongRole) && wrongRole.Enter(6)==null,"role fixture");
    wrongRole.Party[0]=wrongRole.Party[0] with {Role="damage"};
    Need(!wrongRole.DirectorCleared(106,territory,content),"invalid party roles");
    var run=attempt(103);
    Need(register(run) && run.Enter(10)==null && run.Wipe()==null,$"CFC {cfc} retry");
    No(clear(stale,territory,103),$"CFC {cfc} reused instance, old registration");
    enter();
    Need(!run.DirectorCleared(103,territory+1,content) && !run.DirectorCleared(103,territory,content+1) &&
        !run.DirectorCleared(102,territory,content) && run.BossDown(candidate)!=null,$"CFC {cfc} invalid signal");
    No(clear(run,territory,103),$"CFC {cfc} wipe");
    if(cfc!=content) Need(!run.DirectorCleared(103,territory,cfc),"content id required");
    Need(run.DirectorCleared(103,territory,content) && !run.DirectorCleared(103,territory,content),$"CFC {cfc} simulated director");
    No(clear(run,territory,102),$"CFC {cfc} wrong session");
    No(clear(run,155,103),$"CFC {cfc} wrong territory");
    Yes(clear(run,territory,103),$"CFC {cfc} clear");
    No(clear(run,territory,103),$"CFC {cfc} replay");
    Need(run.Leave()==null && seq()==clearSeq+1,$"CFC {cfc} leave");
    reload();
}

void IceRun(string job,int index)
{
    const int q=65620;
    string[] keys=["OF_ICE","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_DUTY","OF_DUTY_COMBAT"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65620");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"ice-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe ice "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        var dir=Path.Combine(root,"data/original-client/duties");
        var contracts=new DutyQuestResults(Path.Combine(dir,"result-contracts"));
        Need(!DutyCatalog.Load(dir).Duties.ContainsKey(79) && plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"ice opt-in");
        var duty=DutyCatalog.Load(dir,false,iceTrial:true).Duties[79];
        Need(duty.Entrance is [9.7177,0.0,14.5224],"ice entrance candidate changed");
        var s=Fresh(job,cat,null,true);
        s.AttachIceResults(contracts);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65618),"scholar required");
        int zone=351;
        bool outside=true;
        var feet=new System.Numerics.Vector3(.992f,-1.996f,-45.701f);
        var receiver=new System.Numerics.Vector3(-905.73f,229.267f,-10.147f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            IceTrial=true,IceOutsideDuty=()=>outside,CurrentTerritory=()=>zone,TownPosition=()=>zone==351?feet:null,FieldPosition=()=>zone==155?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);s.AttachIceResults(contracts);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,bool cancel=false,int pick=-1,int previous=0)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",5=>"scene-finished",255=>"complete",_=>"talk"},
                ["questId"]=q,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,
                ["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            if(previous!=0) req["previousScene"]=previous;
            if(seq==5) req["listener"]=5020000;
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        DutySession Attempt(int id)=>new(duty,id,DutyParty.Plan(8,job switch{"GLA" or "MRD"=>"tank","CNJ"=>"healer",_=>"damage"})!,
            (155,-916.655,229.328,-6.394,0));
        bool Back()=>Send(5,0,377,12);
        bool Report()=>Send(255,1010042,5036060,13);
        Need(!Send(0,1008969,4725177,0,true) && Send(0,1008969,4725177,0),"ice accept "+reply);
        Reload();
        Need(!s.RegisterIce(Op(),Attempt(100)) && !Send(1,1009996,5036018,3,previous:2),"ice early");
        zone=155;
        feet=new(-902.586f,229.206f,-9.69f);
        No(s.QuestTalk(Op(),q,1009996),"ice skip scene");
        Need(!Send(1,1009996,5036018,2) && !Send(1,1009996,5036018,3) && !Send(1,1009996,5036018,3,previous:1) &&
            !Send(1,1009996,5036018,3,true,previous:2) && Send(1,1009996,5036018,3,previous:2),"ice briefing "+reply);
        Reload();
        Need(Seq()==2 && !Send(1,1009996,5036018,3,previous:2) && !Send(2,1009996,5036018,3) &&
            Send(2,1009996,5036018,5),"ice briefing 2 "+reply);
        Reload();
        Need(!s.RegisterIce(Op(),Attempt(100)) && !Send(3,1010054,5041719,7),"ice before unlock");
        feet=new(-916.655f,229.328f,-6.394f);
        Need(!Send(3,1010054,5041719,7,true) && Send(3,1010054,5041719,7),"ice unlock "+reply);
        Reload();
        Need(duty.TotalPlayers==8 && Attempt(100).Party.Count==8,"ice party");
        CheckRegisteredResult(s,79,377,20024,2994,Seq,Back,Attempt,Reload,
            run=>s.RegisterIce(Op(),run),(run,t,n)=>s.IceClear(Op(),run,t,n),
            ()=>{outside=false;zone=duty.Territory;});
        Need(!Back(),"ice inside");
        zone=155;
        Need(!Back(),"ice still in duty");
        outside=true;
        feet=receiver;
        Need(!Report() && !Send(5,0,1062,12) && !Send(5,0,377,12,true) && Back(),"ice return "+reply);
        Reload();
        Need(Seq()==255 && !Back() && !Send(255,1010042,5036060,13,pick:1) && Report(),"ice award "+reply);
        Need((long?)reply?["reward"]?["gil"]==3108,"ice gil "+reply);
        Reload();
        Need(!Report() && s.GetQuestSnapshot(Op()).Completed.Contains(q),"duplicate ice");
        cat=plain;
        Reload();
        No(s.QuestAccept(Op(),65623,1009976),"ice follow-up order");
        Yes(s.QuestAccept(Op(),65622,1010042),"silver offer");
        No(s.QuestTalk(Op(),65622,1006384),"silver wrong order");
        Yes(s.QuestTalk(Op(),65622,1009984),"silver first");
        Reload();
        No(s.QuestComplete(Op(),65622,1007603,-1),"silver early");
        Yes(s.QuestTalk(Op(),65622,1006384),"silver second");
        void Finish(int id,int npc,int gil)
        {
            var result=s.QuestComplete(Op(),id,npc,-1);
            Yes(result,"ice follow-up "+id);
            Need(result.Reward is {} r && r.Gil==gil && r.Items.Count==0,"follow-up award "+id);
            Reload();
            No(s.QuestComplete(Op(),id,npc,-1),"duplicate "+id);
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"ice missing "+id);
        }
        Finish(65622,1007603,758);
        Yes(s.QuestAccept(Op(),65623,1009976),"clouds offer");
        Reload();
        Finish(65623,1008969,760);
        Console.WriteLine($"PASS Ice {job} through 65623 simulated director, eight slots");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void BridgeRun(string job,int index)
{
    const int q=70127;
    string[] keys=["OF_BRIDGE5063","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","70127");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"bridge-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe bridge "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        (int Objective,string Kind)[] script=[
            (34801,"wave-cleared"),(34802,"dragon-engaged"),(34803,"wave-cleared"),
            (34804,"dragon-engaged"),(34805,"wave-cleared"),(34806,"barrier-held"),
            (34808,"evasion-ended"),(34809,"regrouped"),(34810,"dragon-defeated")];
        BridgeEvent Event(string id,int i)=>new(id,script[i].Objective,script[i].Kind,10+i,true,i==8?14943:0);
        if(index==0)
        {
            const string id="bridge-test";
            var defense=BridgeDefense.Start(id);
            for(int i=0;i<script.Length;i++)
            {
                var ev=Event(id,i);
                Need(defense.Objective==ev.Objective && !defense.Won && !defense.Failed,"bridge phase "+i);
                Need(defense.Step(ev with {RunId="wrong"})==null &&
                    defense.Step(Event(id,(i+1)%script.Length))==null &&
                    defense.Step(ev with {Kind="invalid"})==null,"bridge invalid event "+i);
                if(i>0) Need(defense.Step(ev with {ElapsedSeconds=1})==null,"bridge reversed clock");
                if(i==8) Need(defense.Step(ev with {EnemyBase=9020})==null,"bridge small model");
                foreach(var stop in new[]{ev with {AlliesAlive=false},ev with {ElapsedSeconds=3600},
                    ev with {Kind="defeat",EnemyBase=0}})
                {
                    var ended=defense.Step(stop);
                    Need(ended is {Failed:true,Won:false} && ended.Step(ev)==null,"bridge loss at "+i);
                }
                defense=defense.Step(ev)??throw new Exception("bridge rejected "+i);
                Need(defense.Step(ev)==null,"bridge duplicate "+i);
            }
            Need(defense.Won && !defense.Failed,"bridge simulated defense");
        }
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"bridge opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65954),"crossroads required");
        int zone=155;
        bool outside=true;
        var feet=new System.Numerics.Vector3(-168.823f,304.154f,-328.642f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            BridgeTrial=true,BridgeOutsideDuty=()=>outside,CurrentTerritory=()=>zone,FieldPosition=()=>zone==155?feet:null,
            TownPosition=()=>zone==351?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q).Seq;
        JsonNode? reply=null;
        int pick=index%2;
        int[] choices=[5717,5722];
        bool Send(int seq,Action<JsonObject>? change=null)
        {
            var (action,npc,row,scene)=seq switch
            {
                0=>("accept",1006454,4262396,1),
                1=>("talk",1006454,4262396,2),
                2=>("scene-finished",0,1068,-1),
                3=>("talk",1010978,5607325,10),
                255=>("complete",1010897,5579058,23),
                _=>throw new ArgumentOutOfRangeException(nameof(seq))
            };
            var req=new JsonObject{["type"]="quest-op",["op"]=action,["questId"]=q,["seq"]=seq,["npc"]=npc,
                ["instance"]=row,["scene"]=scene,["result"]=1,["raw"]=new JsonArray()};
            if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
            if(seq==1) req["confirmed"]=true;
            if(seq==2){req["listener"]=5020000;req["flag1"]=false;}
            if(seq==255){req["choice"]=pick;req["raw"]=new JsonArray(1,pick);}
            change?.Invoke(req);
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        Need(!Send(0,r=>r["cancelled"]=true) && !Send(0,r=>r["raw"]=new JsonArray(0)) &&
            Send(0),"bridge offer "+reply);
        Reload();
        Need(Seq()==1 && !Send(2) && !Send(1,r=>r.Remove("confirmed")) &&
            !Send(1,r=>r["confirmed"]=false) && !Send(1,r=>r["cancelled"]=true) &&
            !Send(1,r=>r["scene"]=3) && s.BridgeRun(Op())==null,"bridge prompt");
        No(s.QuestBattleResult(Op(),q,5063,true),"bridge generic victory");
        No(s.QuestDutyCleared(Op(),885),"bridge generic duty victory");
        No(s.QuestTalk(Op(),q,1006454),"bridge generic talk");
        Need(Send(1),"bridge start "+reply);
        string first=s.BridgeRun(Op())??throw new Exception("bridge missing run");
        Need(!Send(1) && !Send(2),"bridge repeated prompt");
        zone=1068;outside=false;
        QuestOutcome Step(BridgeEvent ev)=>s.BridgeStep(Op(),1068,5063,ev);
        No(s.BridgeStep(Op(),155,5063,Event(first,0)),"bridge wrong territory");
        No(s.BridgeStep(Op(),1068,5061,Event(first,0)),"bridge wrong content");
        No(Step(Event(first,8)),"bridge early victory");
        for(int i=0;i<index;i++) Yes(Step(Event(first,i)),"bridge first attempt "+i);
        Yes(Step(Event(first,index) with {AlliesAlive=false}),"bridge allies exhausted");
        Reload();
        Need(Seq()==1 && s.BridgeRun(Op())==null,"bridge defeat persists");
        zone=155;outside=true;
        Need(!Send(2) && Send(1),"bridge retry "+reply);
        string retry=s.BridgeRun(Op())??throw new Exception("bridge retry missing");
        Need(first!=retry,"bridge reused run");
        zone=1068;outside=false;
        for(int i=0;i<script.Length;i++)
        {
            No(Step(Event(first,i)),"bridge previous run "+i);
            var current=Event(retry,i);
            if(i==8) No(Step(current with {EnemyBase=9020}),"bridge decoy");
            Yes(Step(current),"bridge event "+i);
            No(Step(current),"bridge replay "+i);
            if(i==3) Reload();
            Need(Seq()==(i==8?2:1),"bridge stage "+i);
        }
        Reload();
        No(s.QuestDutyCleared(Op(),885),"bridge generic duty return");
        Need(Seq()==2 && !Send(2),"bridge inside");
        zone=155;
        Need(!Send(2),"bridge still in duty");
        zone=156;outside=true;
        Need(!Send(2),"bridge wrong return territory");
        zone=155;
        Need(!Send(2,r=>r.Remove("flag1")) && !Send(2,r=>r["flag1"]=true) &&
            !Send(2,r=>r["listener"]=5010000) && !Send(2,r=>r["instance"]=155) &&
            !Send(2,r=>r["cancelled"]=true) && Send(2),"bridge return "+reply);
        Reload();
        Need(Seq()==3 && !Send(2) && !Send(3),"bridge duplicate arrival or distant NPC");
        feet=new(-157.559f,304.154f,-314.532f);
        Need(!Send(3,r=>r["scene"]=9) && Send(3),"bridge talk "+reply);
        zone=351;feet=new(.97f,-1.996f,-45.6f);
        Reload();
        Need(Seq()==255 && !Send(255,r=>r["choice"]=2) && !Send(255,r=>r["raw"]=new JsonArray(1,1-pick)) &&
            !Send(255,r=>r["cancelled"]=true) && Send(255),"bridge report "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==3306 && reward?["items"] is JsonArray {Count:1} items &&
            (int?)items[0]?["item"]==choices[pick] && (int?)items[0]?["qty"]==1,"bridge reward "+reward);
        Reload();
        Need(!Send(255) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"bridge duplicate award");
        Console.WriteLine($"PASS Bridge {job} through 70127 simulated defeat at {index}, retry, return, reward={choices[pick]}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void RiftRun(string job,int index)
{
    const int q=65905;
    string[] keys=["OF_RIFT","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_DUTY","OF_DUTY_COMBAT"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65905");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"rift-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe rift "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        var dir=Path.Combine(root,"data/original-client/duties");
        var contracts=new DutyQuestResults(Path.Combine(dir,"result-contracts"));
        Need(!DutyCatalog.Load(dir).Duties.ContainsKey(84) && plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"rift opt-in");
        var duty=DutyCatalog.Load(dir,false,riftTrial:true).Duties[84];
        Need(duty.Entrance is [-.0646,0,21.7049],"rift entrance candidate changed");
        var s=Fresh(job,cat,null,true);
        s.AttachRiftResults(contracts);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65904),"intercept required");
        int zone=147;
        bool outside=true;
        var feet=new System.Numerics.Vector3(-29.937f,46.965f,32.56f);
        var receiver=new System.Numerics.Vector3(-.046f,-1.999f,-42.252f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            RiftTrial=true,RiftOutsideDuty=()=>outside,CurrentTerritory=()=>zone,FieldPosition=()=>zone==147?feet:null,
            TownPosition=()=>zone==351?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);s.AttachRiftResults(contracts);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,bool cancel=false,int pick=-1,int? raw=null)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",2 or 4=>"scene-finished",255=>"complete",_=>"talk"},
                ["questId"]=q,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,
                ["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
            if(seq==255) req["raw"]=new JsonArray(1,raw??pick);
            if(seq is 2 or 4) req["listener"]=5020000;
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        DutySession Attempt(int id)=>new(duty,id,DutyParty.Plan(8,job switch{"GLA" or "MRD"=>"tank","CNJ"=>"healer",_=>"damage"})!,
            (351,-.046,-1.999,-42.252,0));
        bool Back()=>Send(4,0,426,-1);
        bool First()=>Send(2,0,351,-1);
        int pick=index%3;
        int[] choices=[5667,5672,5677];
        bool Report()=>Send(255,1011000,5580856,18,pick:pick);
        Need(!Send(0,1006646,4269938,1,true) && !Send(0,1006646,4269938,0) &&
            Send(0,1006646,4269938,1),"rift offer "+reply);
        Reload();
        Need(!Send(1,1010879,5579267,2),"rift distant");
        feet=new(136.37f,31.995f,16.098f);
        Need(Seq()==1 && !Send(1,1010879,5579267,3) && Send(1,1010879,5579267,2),"rift first talk "+reply);
        Reload();
        Need(Seq()==2 && !First() && !s.RegisterRift(Op(),Attempt(101)),"rift before arrival");
        No(s.RiftArrival(Op(),147),"rift wrong destination");
        No(s.RiftScene(Op(),351),"rift return before first arrival");
        zone=351;
        feet=receiver;
        Need(!Back() && !Report() && !Send(2,0,426,-1) && !Send(2,0,351,7) &&
            !Send(2,0,351,-1,true) && First(),"rift first arrival "+reply);
        Reload();
        Need(Seq()==3 && !First() && !Report(),"rift duplicate arrival");
        var wrongStart=new DutySession(duty,109,DutyParty.Plan(8,"damage")!,(147,-.046,-1.999,-42.252,0));
        Need(!s.RegisterRift(Op(),wrongStart),"rift wrong departure zone");
        CheckRegisteredResult(s,84,426,20029,3287,Seq,Back,Attempt,Reload,
            run=>s.RegisterRift(Op(),run),(run,t,n)=>s.RiftClear(Op(),run,t,n),
            ()=>{outside=false;zone=duty.Territory;},clearSeq:3);
        Need(!Back(),"rift inside");
        zone=351;
        Need(!Back(),"rift still in duty");
        outside=true;
        No(s.RiftArrival(Op(),351),"rift first arrival reused");
        No(s.RiftScene(Op(),147),"rift wrong return");
        Need(!First() && !Report() && !Send(4,0,351,-1) && !Send(4,0,426,7) &&
            !Send(4,0,426,-1,true) && Back(),"rift return "+reply);
        Reload();
        Need(Seq()==255 && !Back() && !First() && !Send(255,1011000,5580856,18) &&
            !Send(255,1011000,5580856,18,pick:3) && !Send(255,1011000,5580856,18,pick:pick,raw:(pick+1)%3) &&
            Report(),"rift award "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==2064 && reward?["items"] is JsonArray {Count:1} items &&
            (int?)items[0]?["item"]==choices[pick] && (int?)items[0]?["qty"]==1,"rift reward "+reward);
        Reload();
        Need(!Report() && s.GetQuestSnapshot(Op()).Completed.Contains(q),"rift duplicate award");
        Console.WriteLine($"PASS Rift {job} through 65905 first 351 simulated CFC 84 return 351 reward={choices[pick]}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void TowerRun(string job,int index)
{
    const int q=65902;
    string[] keys=["OF_TOWER","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_DUTY","OF_DUTY_COMBAT"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65902");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"tower-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe tower "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        var dir=Path.Combine(root,"data/original-client/duties");
        var contracts=new DutyQuestResults(Path.Combine(dir,"result-contracts"));
        Need(!DutyCatalog.Load(dir).Duties.ContainsKey(32) && plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"tower opt-in");
        var duty=DutyCatalog.Load(dir,false,towerTrial:true).Duties[32];
        Need(duty.Entrance is [294.4057,3.3326,-157.8643],"tower entrance candidate changed");
        var s=Fresh(job,cat,null,true);
        s.AttachTowerResults(contracts);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65901),"crate required");
        int zone=351;
        bool outside=true;
        var feet=new System.Numerics.Vector3(-3.666f,.015f,-7.018f);
        var receiver=new System.Numerics.Vector3(336.376f,-27.809f,-369.724f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            TowerTrial=true,TowerOutsideDuty=()=>outside,CurrentTerritory=()=>zone,FieldPosition=()=>zone==156?feet:null,
            TownPosition=()=>zone==351?feet:null
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);s.AttachTowerResults(contracts);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,bool cancel=false,int pick=-1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",4=>"scene-finished",255=>"complete",_=>"talk"},
                ["questId"]=q,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,
                ["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            if(seq==0){req["previousScene"]=0;req["raw"]=new JsonArray(1);}
            if(seq==255) req["raw"]=new JsonArray(1,0);
            if(seq==4) req["listener"]=5020000;
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        DutySession Attempt(int id)=>new(duty,id,DutyParty.Plan(4,job switch{"GLA" or "MRD"=>"tank","CNJ"=>"healer",_=>"damage"})!,
            (156,336.376,-27.809,-369.724,0));
        bool Back()=>Send(4,0,1063,20);
        bool Report()=>Send(255,1010858,5578527,32);
        No(s.QuestAccept(Op(),69424,1010858),"tower follow-up too soon");
        Need(!Send(0,1010891,5579029,1,true) && !Send(0,1010891,5579029,0) &&
            Send(0,1010891,5579029,1),"tower offer "+reply);
        void Talk(int seq,int npc,int row,int scene,System.Numerics.Vector3 pos)
        {
            Reload();
            Need(Seq()==seq && !s.RegisterTower(Op(),Attempt(100)),"tower early "+seq);
            feet=pos;
            Need(!Send(seq,npc,row+1,scene) && !Send(seq,npc,row,scene,true) && !Send(seq,npc,row,scene+1) &&
                Send(seq,npc,row,scene),"tower talk "+seq+" "+reply);
            Need(!Send(seq,npc,row,scene),"tower duplicate "+seq);
        }
        Talk(1,1008969,4725177,6,new(.992f,-1.996f,-45.701f));
        zone=156;
        Talk(2,1010881,5572581,11,receiver);
        Reload();
        Need(!Send(3,1010881,5572581,19) && !Send(5,1010881,5572581,21),"tower premature scene");
        CheckRegisteredResult(s,32,1063,32,3374,Seq,Back,Attempt,Reload,
            run=>s.RegisterTower(Op(),run),(run,t,n)=>s.TowerClear(Op(),run,t,n),
            ()=>{outside=false;zone=duty.Territory;},clearSeq:3);
        Need(!Back(),"tower inside");
        zone=156;
        Need(!Back(),"tower active duty");
        outside=true;
        Need(!Send(5,1010881,5572581,21) && !Send(4,0,1062,20) && !Send(4,0,1063,19) &&
            !Send(4,0,1063,20,true) && Back(),"tower arrival "+reply);
        Reload();
        Need(!Back(),"tower repeated arrival");
        Talk(5,1010881,5572581,21,receiver);
        zone=351;
        Talk(6,1010857,5578855,25,new(2.571f,-1.999f,-41.99f));
        feet=new(-1.907f,0,-3.098f);
        Need(Seq()==255 && !Send(255,1010858,5578527,32,pick:0) && Report(),"tower award "+reply);
        Need((long?)reply?["reward"]?["gil"]==2486 && reply?["reward"]?["items"] is JsonArray {Count:0},"tower gil "+reply);
        Reload();
        Need(!Report() && s.GetQuestSnapshot(Op()).Completed.Contains(q),"tower duplicate award");
        cat=plain;
        Reload();
        Yes(s.QuestAccept(Op(),69424,1010858),"69424 offer");
        foreach(int npc in new[]{1010890,1010860,1010858,1010861})
        {
            Reload();
            No(s.QuestComplete(Op(),69424,1006646,-1),"69424 early");
            Yes(s.QuestTalk(Op(),69424,npc),"69424 talk "+npc);
            No(s.QuestTalk(Op(),69424,npc),"69424 duplicate "+npc);
        }
        Reload();
        var outcome=s.QuestComplete(Op(),69424,1006646,-1);
        Yes(outcome,"69424 report");
        Need(outcome.Reward is {Gil:1019} reward && reward.Items.Count==0,"69424 reward");
        Reload();
        No(s.QuestComplete(Op(),69424,1006646,-1),"69424 duplicate award");
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(69424),"69424 persisted");
        Console.WriteLine($"PASS Tower {job} through 69424 simulated CFC 32, return 156");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void SnowRun(string job,int index)
{
    const int q=65611;
    string[] keys=["OF_SNOW","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_DUTY","OF_DUTY_COMBAT"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65611");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"snow-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(q)==null,"unsafe snow "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        var dir=Path.Combine(root,"data/original-client/duties");
        var contracts=new DutyQuestResults(Path.Combine(dir,"result-contracts"));
        Need(!DutyCatalog.Load(dir).Duties.ContainsKey(27) && plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"snow opt-in");
        var duty=DutyCatalog.Load(dir,false,snowTrial:true).Duties[27];
        Need(duty.Entrance is [116.4167,-9.6654,114.2408],"snow entrance candidate changed");
        var s=Fresh(job,cat,null,true);
        s.AttachSnowResults(contracts);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65610),"strike required");
        int zone=155;
        bool outside=true;
        var feet=new System.Numerics.Vector3(-432.944f,233.448f,-199.634f);
        var receiver=new System.Numerics.Vector3(-902.586f,229.206f,-9.69f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine)
        {
            SnowTrial=true,SnowOutsideDuty=()=>outside,CurrentTerritory=()=>zone,FieldPosition=()=>feet
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);s.AttachSnowResults(contracts);host=Host();}
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q).Seq;
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,bool cancel=false,int pick=-1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",5=>"scene-finished",255=>"complete",_=>"talk"},
                ["questId"]=q,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,
                ["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            if(seq==5) req["listener"]=5020000;
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        DutySession Attempt(int id)=>new(duty,id,DutyParty.Plan(4,job switch{"GLA" or "MRD"=>"tank","CNJ"=>"healer",_=>"damage"})!,
            (155,-916.655,229.328,-6.394,0));
        bool Back()=>Send(5,0,1062,26);
        bool Report()=>Send(255,1009996,5036018,27);
        Need(!Send(0,1006444,4261568,0,true) && Send(0,1006444,4261568,0),"snow offer "+reply);
        void Talk(int seq,int npc,int row,int scene,System.Numerics.Vector3 pos)
        {
            Reload();
            Need(Seq()==seq && !s.RegisterSnow(Op(),Attempt(100)) && !Send(seq,npc,row,scene),"snow early "+seq);
            feet=pos;
            Need(!Send(seq,npc,row+1,scene) && !Send(seq,npc,row,scene,true) && !Send(seq,npc,row,scene+1) &&
                Send(seq,npc,row,scene),"snow talk "+seq+" "+reply);
            Need(!Send(seq,npc,row,scene),"snow duplicate");
        }
        Talk(1,1010001,5036005,2,new(-915.221f,229.357f,-3.159f));
        Talk(2,1009996,5036018,8,receiver);
        Talk(3,1010054,5041719,14,new(-916.655f,229.328f,-6.394f));
        Reload();
        CheckRegisteredResult(s,27,1062,27,3038,Seq,Back,Attempt,Reload,
            run=>s.RegisterSnow(Op(),run),(run,t,n)=>s.SnowClear(Op(),run,t,n),
            ()=>{outside=false;zone=duty.Territory;});
        Need(!Back(),"snow still inside");
        zone=155;
        Need(!Back(),"snow still in duty");
        outside=true;
        feet=receiver;
        Need(!Report() && !Send(5,0,1063,26) && !Send(5,0,1062,26,true) && Back(),"snow return "+reply);
        Reload();
        Need(Seq()==255 && !Back() && !Send(255,1009996,5036018,27,pick:1) && Report(),"snow award "+reply);
        Need((long?)reply?["reward"]?["gil"]==2908,"snow gil "+reply);
        Reload();
        Need(!Report() && s.GetQuestSnapshot(Op()).Completed.Contains(q),"snow duplicate award");
        Console.WriteLine($"PASS Snow {job} through 65611 simulated director, no live combat");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void StrikeRun(string job,int index)
{
    const int q=65610,leader=1006444;
    const string actor="test-character";
    string[] gates=["OF_STRIKE","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65610");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"strike-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe strike "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"strike opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65605),"traitor required");
        int zone=155;
        var post=new System.Numerics.Vector3(-432.944f,233.448f,-199.634f);
        var feet=post;
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            StrikeTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            StrikeCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reply=null;
        bool Send(int scene,int site=4261568,bool cancel=false,int action=1,int item=2001470,int qty=1,int pick=-1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=scene switch {0=>"accept",2=>"range",19=>"interact",21=>"hand-over",_=>"complete"},
                ["questId"]=q,["seq"]=scene switch {0=>0,2=>1,19=>2,_=>255},["npc"]=scene is 2 or 19?0:leader,
                ["instance"]=site,["scene"]=scene,["choice"]=pick,["result"]=1,["cancelled"]=cancel};
            if(scene==2){req["listener"]=5000000;req["levelRow"]=site;}
            if(scene==19){req["eobj"]=2005002;req["eventAction"]=action;}
            if(scene==21){
                req["eventItem"]=item;
                req["raw"]=new JsonArray(1);
                req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=qty});
            }
            reply=JsonSerializer.SerializeToNode(host.Handle(req));
            return (bool?)reply?["accepted"]==true;
        }
        bool Search()=>Send(19,5391928);
        Need(!Send(0,cancel:true) && Send(0),"strike accept "+reply);
        Reload();
        Need(!s.QuestFieldSpawns(Op()).Any() && !Send(2,5099943),"early strike");
        feet=new(-382.3148f,230.8272f,306.4164f);
        zone=156;
        Need(!Send(2,5099943),"strike wrong zone");
        zone=155;
        Need(!Send(2,5099944) && !Send(2,5099943,true) && Send(2,5099943),"strike range "+reply);
        Reload();
        Need(!Send(2,5099943) && !Search(),"duplicate range or early search");
        int[][] waves=[[5034793,5034794,5034795],[5034803,5034804]];
        int kills=0;
        for(int wave=0;wave<2;wave++)
        {
            var pending=waves[wave].ToList();
            if(index%2!=0) pending.Reverse();
            while(pending.Count>0)
            {
                var e=Entry();
                Need(e.Seq==1 && e.Counters["strikeWave"]==wave+1 && e.Counters["strikeKills"]==kills &&
                    e.Vars[0]==0,"strike wave "+wave+" "+kills);
                var mobs=s.QuestFieldSpawns(Op());
                Need(mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(pending.Order()),"strike rows "+kills);
                int row=pending[0];
                var mob=mobs.Single(m=>m.LayoutInstanceId==row);
                Need(mob.BNpcBaseId==(row switch {5034793 or 5034803=>724,5034794=>726,_=>725}) && mob.BNpcNameId==3182,"strike identity");
                feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                field=WesternWorld(s,job,155);
                string dead=ConfirmFieldDeath(s,field,host,job,feet,q,1,row,3182,155);
                field=null;
                pending.RemoveAt(0);
                kills++;
                Reload();
                Need(!host.OnEnemyDefeated(3182,"old",dead).Any(),"stale strike");
            }
        }
        Need(Entry().Seq==2 && !s.QuestFieldSpawns(Op()).Any(),"strike cleared");
        feet=post;
        Need(!Search(),"far search");
        feet=new(-381.763f,230.826f,303.58f);
        Need(!Send(19,5391929) && !Send(19,5391928,true) && !Send(19,5391928,action:2) && Search(),"strike search "+reply);
        Reload();
        Need(!Search() && Entry().Seq==255 && Entry().Vars[1]==16 && !Send(21),"strike parchment");
        feet=post;
        Need(!Send(22) && !Send(21,item:2001471) && !Send(21,qty:2) && !Send(21,cancel:true) && Send(21),"strike trade "+reply);
        Reload();
        Need(Entry().Vars[1]==0 && !Send(21) && !Send(22,pick:1) && Send(22),"strike report "+reply);
        Need((long?)reply?["reward"]?["gil"]==658,"strike gil "+reply);
        Reload();
        Need(!Send(22) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"strike duplicate");
        Console.WriteLine($"PASS Strike {job} through 65610 kills={kills}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void TraitorRun(string job,int index)
{
    const int id=65605;
    string[] keys=["OF_TRAITOR","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65605");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"traitor-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe traitor "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"traitor opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65598),"missing 65598");
        int zone=155;
        var post=new System.Numerics.Vector3(-432.944f,233.448f,-199.634f);
        var feet=post;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){TraitorTrial=true,CurrentTerritory=()=>zone,
            FieldPosition=()=>feet};
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        JsonNode? reply=null;
        bool Send(int seq,int row,int scene,int obj=0,int action=0,int pick=-1,bool cancel=false)
        {
            var m=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",255=>"complete",_=>"interact"},
                ["questId"]=id,["seq"]=seq,["npc"]=obj==0?1006444:0,["instance"]=row,["scene"]=scene,["choice"]=pick,
                ["result"]=1,["cancelled"]=cancel,["eobj"]=obj,["eventAction"]=action};
            reply=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)reply?["accepted"]==true;
        }
        Need(!Send(0,4261568,0,cancel:true) && Send(0,4261568,0),"traitor accept "+reply);
        Reload();
        int[] rows=[5033626,5033627,5033628,5033631],scenes=[4,12,17,22];
        System.Numerics.Vector3[] positions=[new(-440.63f,211,-263.625f),new(-451.892f,221.661f,-149.273f),
            new(-345.134f,254.43f,-95.375f),new(-386.191f,270.476f,77.653f)];
        for(int i=0;i<4;i++)
        {
            int seq=i+1,row=rows[i],obj=2004652+i,scene=scenes[i],action=i==3?41:12;
            Need(!Send(seq,row,scene,obj,action),"distant observation");
            feet=positions[i];
            zone=156;
            Need(!Send(seq,row,scene,obj,action),"wrong map");
            zone=155;
            Need(!Send(seq,row+1,scene,obj,action) && !Send(seq,row,scene,obj+1,action) &&
                !Send(seq,row,scene-1,obj,action) && !Send(seq,row,scene,obj,action==12?41:12) &&
                !Send(seq,row,scene,obj,action,cancel:true),"invalid observation "+seq);
            No(s.QuestInteract(Op(),id,obj,row),"action required");
            Need(Send(seq,row,scene,obj,action),"observation "+seq+" "+reply);
            Reload();
            Need(!Send(seq,row,scene,obj,action) &&
                s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq==(i==3?255:seq+1),"saved observation");
        }
        feet=post;
        int pick=index%4;
        int[] prizes=[7324,7334,7344,5825];
        bool Finish(int choice)=>Send(255,4261568,25,pick:choice);
        Need(!Finish(-1) && !Finish(4) && Finish(pick),"traitor report "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==517 && reward?["items"] is JsonArray {Count:2} awards &&
            awards.Any(v=>(int?)v?["item"]==9331 && (int?)v?["qty"]==1) &&
            awards.Any(v=>(int?)v?["item"]==prizes[pick] && (int?)v?["qty"]==(pick==3?2:1)),"traitor award "+reward);
        Reload();
        Need(!Finish(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"duplicate");
        Console.WriteLine($"PASS Traitor {job} through 65605 choice={pick}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void ScribeRun(string job,int index)
{
    const int id=65588;
    string[] keys=["OF_SCRIBE","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65588");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"scribe-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe scribe "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"scribe opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66996),"missing 2.3 completion");
        int zone=351;
        var feet=new System.Numerics.Vector3(.992f,-1.996f,-45.701f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){ScribeTrial=true,CurrentTerritory=()=>zone,
            TownPosition=()=>feet};
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        JsonNode? reply=null;
        bool Send(int seq,int npc,int row,int scene,int choice=-1,bool cancel=false)
        {
            var m=new JsonObject{["type"]="quest-op",["op"]=seq switch{0=>"accept",255=>"complete",_=>"talk"},
                ["questId"]=id,["seq"]=seq,["npc"]=npc,["instance"]=row,["scene"]=scene,["choice"]=choice,
                ["result"]=1,["cancelled"]=cancel};
            reply=JsonSerializer.SerializeToNode(host.Handle(m));
            return (bool?)reply?["accepted"]==true;
        }
        var rules=new QuestRules(cat);
        Need(rules.AcceptBlock(new ClientQuestLog(),cat.Find(id)!,job,50,0)=="prerequisite","2.3 required");
        Need(!Send(0,1008969,4725177,0,cancel:true) && Send(0,1008969,4725177,0),"scribe accept "+reply);
        Reload();
        feet=new(31.547f,-1.022f,-.805f);
        Need(!Send(1,1010078,5033980,3) && Send(1,1010078,5033980,2),"first briefing "+reply);
        Reload();
        Need(!Send(2,1009959,5041518,6),"distant contact");
        feet=new(3.525f,-.015f,-4.427f);
        Need(!Send(2,1009959,5041518,4) && !Send(2,1009959,5041518,6,cancel:true) &&
            !Send(2,1009959,5041519,6) && Send(2,1009959,5041518,6),"scene 6 "+reply);
        Reload();
        feet=new(-132.516f,4.074f,-111.922f);
        bool Finish(int choice)=>Send(255,1008700,4620906,9,choice);
        int pick=index%4;
        int[] prizes=[7296,7306,7312,5825];
        Need(!Finish(pick),"wrong city");
        zone=130;
        Need(!Finish(-1) && !Finish(4) && Finish(pick),"scribe reward "+reply);
        var reward=reply?["reward"];
        Need((long?)reward?["gil"]==901 && (int?)reward?["items"]?[0]?["item"]==prizes[pick] &&
            (int?)reward?["items"]?[0]?["qty"]==(pick==3?2:1),"scribe award "+reward);
        Reload();
        Need(!Finish(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"scribe duplicate");
        Console.WriteLine($"PASS Scribe {job} through 65588 choice={pick}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void UniformsRun(string job,int index)
{
    const int id=66996,item=2001315;
    string[] keys=["OF_UNIFORMS","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS_SEED"];
    var env=keys.Append("OF_QUEST_TRIAL").Append("OF_QUEST_VARS_COMPLETE").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66996");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"uniforms-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var k in keys.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(k);
                Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(k).Find(id)==null,"unsafe uniforms "+k);
                Environment.SetEnvironmentVariable(k,old);
            }
        var cat=Read(job);
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true},"uniforms opt-in");
        if(index==0)
        {
            var rules=new QuestRules(cat);
            var def=cat.Find(id)!;
            // Every subset of the eight deliveries, then every possible next recipient.
            for(int given=0;given<255;given++)
            for(int target=0;target<8;target++)
            {
                var log=new ClientQuestLog();
                log.Completed.Add(66995);
                rules.Accept(log,def,3);
                Need(rules.Talk(log,def,1008997).Ok,"uniform setup");
                for(int i=0;i<8;i++)
                    if((given&(1<<i))!=0) Need(rules.HandOver(log,def,1009141+i,item).Ok,"subset setup");
                var p=log.Active[id];
                int before=QuestRules.View(id,p).Counters["uniformMask"];
                Need(before==given,"subset mismatch");
                bool fresh=(given&(1<<target))==0;
                var result=rules.HandOver(log,def,1009141+target,item);
                Need(result.Ok==fresh,"unique volunteer");
                int after=given|(1<<target);
                int n=System.Numerics.BitOperations.PopCount((uint)after);
                var entry=QuestRules.View(id,p);
                Need(n==8 ? entry.Seq==3 && entry.Vars[1]==0 :
                    entry.Seq==2 && entry.Counters["uniformMask"]==after &&
                    entry.Vars[0]==n && entry.Vars[1]==(8-n)*16,"delivery balance");
            }
            Console.WriteLine("PASS Uniforms 2040 partial-set transitions");
        }
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66995),"missing frost report");
        int zone=156;
        var feet=new System.Numerics.Vector3(21.927f,20.747f,-682.063f);
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){UniformsTrial=true,CurrentTerritory=()=>zone,
            TownPosition=()=>zone==351?feet:null,FieldPosition=()=>zone==156?feet:null};
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
        JsonNode? reward=null;
        bool Send(int seq,int npc,int site,int scene,int choice=-1,int count=1,int eventItem=item,int raw=1,bool cancel=false)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=seq switch {0=>"accept",2=>"hand-over",255=>"complete",_=>"talk"},
                ["questId"]=id,["seq"]=seq,["npc"]=npc,["instance"]=site,["scene"]=scene,
                ["result"]=1,["choice"]=choice,["cancelled"]=cancel};
            if(seq==2)
            {
                req["eventItem"]=eventItem;
                req["items"]=new JsonArray(new JsonObject{["eventItemId"]=eventItem,["count"]=count});
                req["raw"]=new JsonArray(raw);
            }
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        Need(Send(0,1006530,4264514,0),"uniforms accept");
        Reload();
        Need(Entry().Seq==1 && Entry().Vars[1]==0,"no uniforms before briefing");
        zone=351;
        feet=new(-5.844f,.503f,-9.608f);
        Need(Send(1,1008997,4725669,2),"issue uniforms");
        Reload();
        System.Numerics.Vector3[] positions=[new(22.184f,32.412f,-711.421f),new(22.396f,29.024f,-735.445f),
            new(86.809f,28.348f,-625.935f),new(20.63f,28.621f,-688.358f),new(55.85f,25.575f,-703.65f),
            new(47.817f,31.164f,-744.968f),new(41.159f,20.495f,-650.439f),new(71.12f,33.067f,-698.332f)];
        int mask=0;
        for(int n=0;n<8;n++)
        {
            int i=(index+(index%2==0?n:7*n))%8;
            int npc=1009141+i,site=4867622+i,scene=4+3*i;
            var e=Entry();
            Need(e.Seq==2 && e.Counters["uniformMask"]==mask && e.Vars[0]==n && e.Vars[1]==(8-n)*16,"uniform ledger "+n);
            feet=positions[i];
            zone=351;
            Need(!Send(2,npc,site,scene),"wrong territory");
            zone=156;
            Need(!Send(2,npc,site,scene,count:2) && !Send(2,npc,site,scene,eventItem:item+1) &&
                !Send(2,npc,site,scene,raw:0) && !Send(2,npc,site,scene+2) &&
                !Send(2,npc,site,scene,cancel:true) && !Send(2,npc,site+1,scene),"invalid handover");
            Need(Send(2,npc,site,scene),"handover "+i);
            mask|=1<<i;
            Reload();
            Need(!Send(2,npc,site,scene),"already delivered");
        }
        Need(Entry().Seq==3 && !Entry().Counters.ContainsKey("uniformMask") && Entry().Vars[1]==0,"issued all");
        zone=351;
        feet=new(2.918f,-1.999f,-42.13f);
        Need(Send(3,1009021,4853161,29),"uniform report");
        Reload();
        feet=new(.992f,-1.996f,-45.701f);
        int pick=index%4;
        int[] prizes=[7320,7330,7340,5825];
        bool Finish(int choice)=>Send(255,1008969,4725177,40,choice);
        Need(!Finish(-1) && !Finish(4) && Finish(pick),"uniform reward");
        Need((long?)reward?["gil"]==7000 && (int?)reward?["items"]?[0]?["item"]==prizes[pick] &&
            (int?)reward?["items"]?[0]?["qty"]==(pick==3?2:1),"uniform award "+reward);
        Reload();
        Need(!Finish(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"uniform duplicate");
        Console.WriteLine($"PASS Uniforms {job} through 66996 choice={pick}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void FourthRun(string job,int index)
{
    const int q=65589,leader=1009961;
    const string actor="test-character";
    string[] gates=["OF_FOURTH","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","65589");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"fourth-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe fourth "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read(job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"fourth opt-in");
        var s=Fresh(job,cat,null,true);
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(65588),"scribe required");
        int zone=130;
        var feet=new System.Numerics.Vector3(-131.884f,4.1f,-109.636f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            FourthTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,TownPosition=()=>zone==156?null:feet,FieldPosition=()=>zone==156?feet:null,
            FourthCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int choice=-1,bool cancel=false,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=stage,["npc"]=npc,
                ["instance"]=site,["scene"]=scene,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
            if(op=="range"){req["listener"]=5000000;req["levelRow"]=site;}
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        void Talk(int stage,int npc,int row,int scene,System.Numerics.Vector3 pos)
        {
            feet=pos;
            Need(!Send("talk",stage,npc,row,scene,cancel:true) && !Send("talk",stage,npc,row+1,scene) &&
                Send("talk",stage,npc,row,scene),"fourth talk "+stage);
            Reload();
            Need(!Send("talk",stage,npc,row,scene),"stale "+stage);
        }
        Need(!Send("accept",0,leader,5046210,0,cancel:true) && Send("accept",0,leader,5046210,0),"fourth offer");
        Reload();
        zone=351;
        var office=new System.Numerics.Vector3(31.547f,-1.022f,-.805f);
        Talk(1,1010078,5033980,2,office);
        zone=156;
        Talk(2,1009962,5045511,4,new(-354.604f,-15.981f,-477.409f));
        int[] ranges=[5045803,5045922,5046024,5046034], scenes=[10,17,21,25];
        System.Numerics.Vector3[] centers=[new(-455.717f,-4.11f,-302.543f),new(-464.604f,-3.217f,-231.871f),
            new(-541.609f,-1.737f,-294.172f),new(-600.231f,-3.217f,-397.547f)];
        int[][] rows=[[5045805,5045806,5045807],[5045957,5045960,5045961],[5046029,5046030,5046031],
            [5046037,5046039,5046040,5046042,5046043]];
        int[][] bases=[[61,62,63],[3566,64,63],[3566,3566,55],[61,62,55,64,64]];
        int[][] orders=[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]];
        int mask=0;
        var rescue=new System.Numerics.Vector3(-455.868f,-4.099f,-302.719f);
        foreach(int group in orders[index%6].Prepend(0))
        {
            int seq=group==0?3:4;
            int done=System.Numerics.BitOperations.PopCount((uint)mask);
            bool Reach(int g)=>Send("range",seq,0,ranges[g],scenes[g]);
            Need(!s.QuestFieldSpawns(Op()).Any(),"fourth dormant");
            feet=centers[group]+new System.Numerics.Vector3(6.2f,0,0);
            Need(!Reach(group),"outside range");
            feet=centers[group];
            Need(Reach(group),"trigger "+group);
            Reload();
            Need(!Reach(group),"duplicate trigger");
            if(seq==4)
            {
                int other=group%3+1;
                feet=centers[other];
                Need(!Reach(other),"overlapping patrol");
            }
            var pending=rows[group].ToList();
            if(index%2!=0) pending.Reverse();
            while(pending.Count>0)
            {
                var e=Entry();
                int killed=rows[group].Length-pending.Count;
                Need(e.Seq==seq && e.Counters["fourthRange"]==ranges[group] &&
                    e.Counters["fourthKills"]==killed && e.Counters["fourthMask"]==mask &&
                    e.Vars[0]==(seq==3?killed:done*16),"progress "+group+" "+killed);
                if(seq==3)
                {
                    feet=rescue;
                    Need(!Send("talk",3,1009966,5045552,12),"early rescue");
                }
                var mobs=s.QuestFieldSpawns(Op());
                Need(mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(pending.Order()),"pending "+group);
                int row=pending[0];
                var mob=mobs.Single(m=>m.LayoutInstanceId==row);
                int b=bases[group][Array.IndexOf(rows[group],row)];
                int name=b switch {3566=>3179,55=>1809,61=>1810,62=>1811,63=>1812,64=>1813,_=>0};
                Need(mob.BNpcBaseId==b && mob.BNpcNameId==name,"identity "+row);
                feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                field=WesternWorld(s,job,156);
                string dead=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,name,156);
                field=null;
                pending.RemoveAt(0);
                Reload();
                Need(!host.OnEnemyDefeated(name,"old",dead).Any(),"stale fourth death");
            }
            if(seq==3)
            {
                Need(Entry().Seq==3 && Entry().Vars[0]==3,"rescue still required");
                Talk(3,1009966,5045552,12,rescue);
            }
            else
            {
                mask|=1<<(group-1);
                feet=centers[group];
                Need(!Reach(group),"cleared patrol");
            }
        }
        Need(Entry().Seq==5 && !s.QuestFieldSpawns(Op()).Any(),"patrols cleared");
        Talk(5,1009112,5404448,39,new(-355.446f,-16.03f,-477.025f));
        zone=351;
        feet=office;
        int pick=index%4;
        int[] prizes=[7322,7332,7342,5825];
        bool Finish(int choice)=>Send("complete",255,1010078,5033980,40,choice);
        Need(!Finish(-1) && !Finish(4) && Finish(pick),"fourth report");
        Need((long?)reward?["gil"]==2000 && (int?)reward?["items"]?[0]?["item"]==prizes[pick] &&
            (int?)reward?["items"]?[0]?["qty"]==(pick==3?2:1),"fourth award "+reward);
        Reload();
        Need(!Finish(pick),"duplicate report");
        cat=plain;
        Reload();
        void Next(int id,int giver,int[] talks,int receiver,int gil,int[] choices)
        {
            Yes(s.QuestAccept(Op(),id,giver),"accept "+id);
            foreach(int npc in talks)
            {
                No(s.QuestComplete(Op(),id,receiver,pick),"too soon");
                Yes(s.QuestTalk(Op(),id,npc),"talk "+npc);
                Reload();
            }
            No(s.QuestComplete(Op(),id,receiver,-1),"choice required");
            var report=s.QuestComplete(Op(),id,receiver,pick);
            Yes(report,"award "+id);
            Need(report.Reward is {} r && r.Gil==gil && r.Items.Count==(id==65590?2:1) &&
                (id!=65590 || r.Items.Any(a=>a.ItemId==9333 && a.Count==1)) &&
                r.Items.Any(a=>a.ItemId==choices[pick] && a.Count==(pick==3?2:1)),"reward "+id);
            Reload();
            No(s.QuestComplete(Op(),id,receiver,pick),"duplicate "+id);
        }
        Next(65590,1010078,[1008969,1006384],1007603,901,[7297,7307,7313,5825]);
        Next(65593,1009976,[1006384,1009979,1009982],1009977,658,[7323,7333,7343,5825]);
        Next(65598,1009977,[],1006444,517,[7298,7308,7314,5825]);
        Console.WriteLine($"PASS Fourth {job} through 65598 order={string.Join(",",orders[index%6])} choice={pick}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void FrostRun(string job,int index)
{
    const int q=66995,leader=1006384;
    const string actor="test-character";
    string[] gates=["OF_FROST","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_THUNDER_REPLAY").Append("OF_RECRUITMENT").Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66995");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"frost-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe frost "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        Environment.SetEnvironmentVariable("OF_RECRUITMENT","1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66993,66995");
        var cat=Read("on-"+job);
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"frost opt-in");
        // Use the same isolated QB89 candidate as StationTrial, never the production catalog.
        var source=Path.Combine(root,"data/original-client/quests/e27-gap-data-4/66992.json");
        var copy=Path.Combine(sandbox,"duel-frost-"+job+".json");
        File.WriteAllText(copy,JsonSerializer.Serialize(new {quests=new[]{JsonNode.Parse(File.ReadAllBytes(source))}}));
        var duel=QuestCatalog.LoadTrial(copy,original).Find(66992)! with {IsTrial=true};
        cat=cat.WithIsolatedTrial(duel);
        var thunderSource=Path.Combine(root,"data/original-client/quests/definitions-e25d.json");
        using var native=JsonDocument.Parse(File.ReadAllBytes(thunderSource));
        var thunderRow=native.RootElement.GetProperty("quests").EnumerateArray().Single(v=>v.GetProperty("questId").GetInt32()==69421);
        var thunderCopy=Path.Combine(sandbox,"thunder-"+job+".json");
        File.WriteAllText(thunderCopy,JsonSerializer.Serialize(new {quests=new[]{thunderRow}}));
        Need(cat.Find(69421)==null,"thunder isolated only");
        cat=cat.WithIsolatedTrial(QuestCatalog.LoadTrial(thunderCopy,original).Find(69421)! with {IsTrial=true});
        var s=Fresh(job,cat,null);
        RouteLevel(s,job,50);
        EquipTrialKit(s,job,50);
        No(s.QuestAccept(Op(),q,leader),"frost prerequisite");
        // Previous boundary only. Earn 69421 via the existing eight-person result contract.
        No(s.QuestAccept(Op(),66989,1009097),"requires thunder");
        Environment.SetEnvironmentVariable("OF_THUNDER_REPLAY","1");
        No(s.QuestAccept(Op(),69421,1009097),"requires 66984");
        s.QuestGrant(Op(),[66984]);
        Environment.SetEnvironmentVariable("OF_THUNDER_REPLAY","0");
        No(s.QuestAccept(Op(),69421,1009097),"thunder off");
        Environment.SetEnvironmentVariable("OF_THUNDER_REPLAY","1");
        var dutyDir=Path.Combine(root,"data/original-client/duties");
        var contracts=new DutyQuestResults(Path.Combine(dutyDir,"result-contracts"));
        var thunderDutyRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(dutyDir,"cfc-77.json")))!["duty"]!;
        Need((int)thunderDutyRow["cfc"]! ==77 && (int)thunderDutyRow["territoryType"]! ==374 && (int)thunderDutyRow["instanceContentRow"]! ==20022 &&
            (int)thunderDutyRow["totalPlayers"]! ==8 && (int)thunderDutyRow["unlock"]!["msqQuest"]!["id"]! ==69421,"thunder source");
        var duty=new DutyDef(77,"offline",374,8,(int)thunderDutyRow["levelRequired"]!,(int)thunderDutyRow["levelSync"]!,
            (int)thunderDutyRow["timeLimitMin"]!,69421,[],[],null,null,0);
        DutySession Attempt(int instance)=>new(duty,instance,DutyParty.Plan(8,job switch
            {"GLA" or "MRD"=>"tank","CNJ"=>"healer",_=>"damage"})!,(152,197.866,-27.612,-221.861,0));
        var thunderRanges=QuestRangeTable.Load(root);
        void Attach(){s.AttachThunderResults(contracts);s.AttachQuestRange(thunderRanges);}
        void Restart(){s=Fresh(job,cat,null,true);Attach();}
        int ThunderSeq()=>s.GetQuestSnapshot(Op()).Active.Single(v=>v.Quest==69421).Seq;
        Attach();
        Yes(s.QuestAccept(Op(),69421,1009097),"thunder offer");
        No(s.QuestTalk(Op(),69421,1009119),"thunder order");
        foreach(int who in new[]{1009098,1033555,1009119}) Yes(s.QuestTalk(Op(),69421,who),"thunder talk "+who);
        Restart();
        var center=new System.Numerics.Vector3(197.866f,-27.612f,-221.861f);
        Need(ThunderSeq()==4 && !s.RegisterThunder(Op(),Attempt(99)),"thunder before range");
        No(s.QuestRange(Op(),69421,8361398),"thunder missing feet");
        No(s.QuestRange(Op(),69421,8361398,374,center),"thunder wrong map");
        No(s.QuestRange(Op(),69421,8361398,152,center+new System.Numerics.Vector3(14,0,0)),"thunder outside");
        Yes(s.QuestRange(Op(),69421,8361398,152,center),"thunder range");
        No(s.QuestRange(Op(),69421,8361398,152,center),"thunder duplicate range");
        Restart();
        CheckRegisteredResult(s,77,374,20022,1,ThunderSeq,()=>s.ThunderReturn(Op(),152).Accepted,Attempt,
            Restart,run=>s.RegisterThunder(Op(),run),(run,t,n)=>s.ThunderClear(Op(),run,t,n),()=>{},5);
        No(s.QuestComplete(Op(),69421,1009097,-1),"thunder missing return");
        No(s.ThunderReturn(Op(),374),"thunder inside");
        Yes(s.ThunderReturn(Op(),152),"thunder return");
        Restart();
        No(s.ThunderReturn(Op(),152),"thunder duplicate return");
        Yes(s.QuestComplete(Op(),69421,1009097,-1),"thunder report");
        No(s.QuestComplete(Op(),69421,1009097,-1),"thunder duplicate report");
        Restart();
        Console.WriteLine($"PASS thunder {job} synthetic 66984, simulated 20022, return 152, 69421 reported");
        int zone=155;
        var start=new System.Numerics.Vector3(263.6f,303.1f,-199.969f);
        var feet=start;
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            FrostTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            FrostCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int choice=-1,bool cancel=false,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=stage,["npc"]=npc,
                ["instance"]=site,["scene"]=scene,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
            if(op=="range"){req["listener"]=5000000;req["levelRow"]=site;}
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        Yes(s.QuestAccept(Op(),66989,1009097),"after Ramuh");
        Yes(s.QuestTalk(Op(),66989,1003027),"briefing");
        Yes(s.QuestTalk(Op(),66989,1009096),"report");
        Yes(s.QuestComplete(Op(),66989,1008969,-1),"66989");
        Reload();
        Yes(s.QuestAccept(Op(),66992,1008969),"duel");
        Yes(s.QuestTalk(Op(),66992,1008980),"briefing");
        var battle=QuestBattleDef.Load(Path.Combine(root,"data/original-client/quest-battles/89.json"));
        Yes(s.ReplayDuel89(Op(),battle,156,1009282,4759661,4,true,
            [new(1,379,false,"INIT_POP_1ST_01"),new(2,379,false,"INIT_POP_2ST_01")]),"adapted duel");
        Reload();
        Yes(s.QuestComplete(Op(),66992,1009021,index%3),"duel award");
        Yes(s.QuestAccept(Op(),66993,1009021),"recruit");
        foreach(var step in cat.Find(66993)!.Steps.Where(st=>st.Type=="talk"))
        {
            foreach(int npc in step.TargetNpcs.Skip(index%step.TargetNpcs.Count).Concat(step.TargetNpcs.Take(index%step.TargetNpcs.Count)))
                Yes(s.QuestTalk(Op(),66993,npc),"recruit "+npc);
            Reload();
        }
        Yes(s.QuestComplete(Op(),66993,1009021,-1),"recruit award");
        Yes(s.QuestAccept(Op(),66994,1008969),"66994");
        Yes(s.QuestTalk(Op(),66994,1006530),"66994 talk");
        Yes(s.QuestComplete(Op(),66994,leader,-1),"66994 award");
        Reload();
        Need(!Send("accept",0,leader,4261335,0,cancel:true) && Send("accept",0,leader,4261335,0),"frost offer");
        void Talk(int stage,int npc,int row,int scene,System.Numerics.Vector3 pos)
        {
            feet=pos;
            Need(!Send("talk",stage,npc,row,scene,cancel:true) && !Send("talk",stage,npc,row+1,scene) &&
                Send("talk",stage,npc,row,scene),"frost talk "+stage);
            Reload();
            Need(!Send("talk",stage,npc,row,scene),"stale "+stage);
        }
        var post=new System.Numerics.Vector3(-432.944f,233.448f,-199.634f);
        Talk(1,1006444,4261568,2,post);
        Talk(2,1009081,4867875,4,new(-413.903f,225,-298.294f));
        bool Reach()=>Send("range",3,0,4867918,6);
        Need(!Reach() && !s.QuestFieldSpawns(Op()).Any(),"no distant ambush");
        var centre=new System.Numerics.Vector3(-701.4115f,224.2313f,-31.6625f);
        feet=centre;
        zone=156;
        Need(!Reach(),"wrong map");
        zone=155;
        feet=centre+new System.Numerics.Vector3(7.6f,0,0);
        Need(!Reach(),"outside radius");
        feet=centre;
        Need(!Send("range",3,0,4867919,6) && Reach(),"range");
        Reload();
        Need(!Reach(),"repeated range");
        int[] rows=index%2==0?[4867904,4867905]:[4867905,4867904];
        for(int i=0;i<2;i++)
        {
            var mobs=s.QuestFieldSpawns(Op());
            Need(Entry().Seq==3 && Entry().Counters["frostStarted"]==1 &&
                Entry().Counters["frostKills"]==i && Entry().Vars[0]==i &&
                mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(rows.Skip(i).Order()),"pending frost "+i);
            int row=rows[i];
            var mob=mobs.Single(m=>m.LayoutInstanceId==row);
            Need(mob.BNpcNameId==2875 && mob.BNpcBaseId==3119+row-4867904,"frost actor");
            feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
            field=WesternWorld(s,job,155);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,3,row,2875,155);
            field=null;
            Reload();
            Need(!host.OnEnemyDefeated(2875,"old",dead).Any(),"duplicate frost");
        }
        Need(Entry().Seq==4 && !s.QuestFieldSpawns(Op()).Any(),"ambush resolved");
        var cavalry=new System.Numerics.Vector3(-868.126f,226.169f,8.141f);
        Talk(4,1009087,4867906,18,cavalry);
        Talk(5,1009087,4867906,29,cavalry);
        Talk(6,1006444,4261568,39,post);
        Talk(7,leader,4261335,49,start);
        zone=156;
        feet=new(21.927f,20.747f,-682.063f);
        int pick=index%4;
        int[] choices=[7294,7304,7310,5825];
        bool Finish(int choice)=>Send("complete",255,1006530,4264514,51,choice);
        Need(!Finish(-1) && !Finish(4) && Finish(pick),"frost report");
        Need((long?)reward?["gil"]==827 && (int?)reward?["items"]?[0]?["item"]==choices[pick] &&
            (int?)reward?["items"]?[0]?["qty"]==(pick==3?2:1),"frost award "+reward);
        Reload();
        Need(!Finish(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"one award");
        Console.WriteLine($"PASS Frost {job} from synthetic 66984 through 66995, choice {pick}");
    }
    finally {foreach(var kv in env) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
}

void GatesRun(string job,int index,bool isolated)
{
    const int q=66895,leader=1006614;
    const string actor="test-character";
    string[] gates=["OF_GATES","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66895");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"gates-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(isolated && index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe gates "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read("on");
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"gates opt-in");
        var s=Fresh(job,cat,null,!isolated);
        if(isolated)
        {
            RouteLevel(s,job,50);
            EquipTrialKit(s,job,50);
            No(s.QuestAccept(Op(),q,leader),"gates without scouts");
            s.QuestGrant(Op(),[66894]);
        }
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66894),"gates requires scouts");
        int zone=138;
        var start=new System.Numerics.Vector3(65.9025f,-3.1251f,61.447f);
        var feet=start;
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            GatesTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            GatesCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int choice=-1,bool cancel=false,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=stage,["npc"]=npc,
                ["instance"]=site,["scene"]=scene,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
            if(op=="range"){req["listener"]=5000000;req["levelRow"]=site;}
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        Need(!Send("accept",0,leader,4266613,0,cancel:true) && Send("accept",0,leader,4266613,0),"gates offer");
        Reload();
        int[] ranges=[4628666,4628667,4628668,4628669,4628672];
        int[] scenes=[2,5,15,20,32];
        System.Numerics.Vector3[] centers=[new(-235.494f,-41.723f,-234.434f),new(-204.723f,-42,-248.499f),
            new(-241.603f,-42,-305.382f),new(-193.873f,-41.34f,-319.894f),new(-296.694f,-41.715f,-329.537f)];
        int[][] layouts=[[4628675,4628676],[4628678,4628679],[4628680,4628681,4628682,4628683],
            [4628684,4628685,4628687,4628688],[4628692,4628693,4628694]];
        int[] bases=[2890,2890,2892,2892,2896];
        for(int seq=1;seq<=3;seq++)
        {
            int branch=seq==1 ? index%2 : seq==2 ? 2+index/2%2 : 4;
            bool Reach(int i)=>Send("range",seq,0,ranges[i],scenes[i]);
            Need(Entry().Seq==seq && Entry().Counters["gateRange"]==0 && !s.QuestFieldSpawns(Op()).Any(),"gates dormant "+seq);
            feet=centers[branch]+new System.Numerics.Vector3(0,4,0);
            Need(!Reach(branch),"gates vertical");
            feet=centers[branch];zone=140;
            Need(!Reach(branch),"gates zone");
            zone=138;
            Need(!Send("range",seq,0,ranges[branch],scenes[branch]+1) &&
                !Send("range",seq,0,ranges[branch],scenes[branch],cancel:true) && Reach(branch) && !Reach(branch),"gates range "+branch);
            Reload();
            if(seq<3)
            {
                feet=centers[branch^1];
                Need(!Reach(branch^1),"cannot switch branch");
            }
            var pending=layouts[branch].ToList();
            if((index+seq)%2==0) pending.Reverse();
            while(pending.Count>0)
            {
                Need(Entry().Seq==seq && Entry().Counters["gateRange"]==ranges[branch] &&
                    Entry().Counters["gateKills"]==layouts[branch].Length-pending.Count,"gates restore");
                var mobs=s.QuestFieldSpawns(Op());
                Need(mobs.Select(m=>(int)m.LayoutInstanceId).Order().SequenceEqual(pending.Order()),"gates pending");
                int row=pending[0];
                var mob=mobs.Single(m=>m.LayoutInstanceId==row);
                Need(mob.BNpcBaseId==bases[branch]+Array.IndexOf(layouts[branch],row),"gate enemy base");
                feet=new((float)mob.X,(float)mob.Y,(float)mob.Z);
                field=WesternWorld(s,job,138);
                string death=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,mob.BNpcNameId,138);
                field=null;
                pending.RemoveAt(0);
                Reload();
                Need(!host.OnEnemyDefeated(mob.BNpcNameId,"stale",death).Any(),"old gate death");
            }
        }
        Need(Entry().Seq==4 && !s.QuestFieldSpawns(Op()).Any(),"gate clearance");
        feet=new(-404.834f,-32.810f,-297.225f);
        Need(!Send("talk",4,1008698,4628697,44) && Send("talk",4,1008706,4628697,43),"rendezvous");
        Reload();
        bool Pay(int choice)=>Send("complete",255,1008803,4629167,50,choice:choice);
        int option=index%3;
        Need(Entry().Seq==255 && !Pay(option),"report location");
        feet=new(-418.905f,-35.721f,-400.5f);
        Need(!Pay(-1) && !Pay(3) && Pay(option),"gates choice");
        Need((long?)reward?["gil"]==2283 && reward?["items"] is JsonArray {Count:1} loot &&
            (int?)loot[0]?["item"]==new[]{6250,6251,5825}[option] && (int?)loot[0]?["qty"]==(option==2?2:1) &&
            (bool?)reward?["loot"]?["accepted"]==true,"gates rewards "+reward);
        Reload();
        Need(!Pay(option) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"gate payment once");
        s=Fresh(job,plain,null,true);
        Yes(s.QuestAccept(Op(),66896,1008803),"leviathan briefing offer");
        foreach(int npc in new[]{1002694,1008679,1008692})
        {
            No(s.QuestComplete(Op(),66896,1008693,-1),"briefing premature report");
            Yes(s.QuestTalk(Op(),66896,npc),"briefing "+npc);
            s=Fresh(job,plain,null,true);
        }
        Yes(s.QuestComplete(Op(),66896,1008693,-1),"briefing complete");
        s=Fresh(job,plain,null,true);
        No(s.QuestComplete(Op(),66896,1008693,-1),"duplicate briefing");
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66896),"briefing persisted");
        Console.WriteLine($"PASS Gates {job} through 66896 route={index%4} isolated={isolated}");
    }
    finally { foreach(var (key,value) in env) Environment.SetEnvironmentVariable(key,value); }
}

void ScoutsRun(string job,int index,bool isolated)
{
    const int q=66894,leader=1006614;
    const string actor="test-character";
    string[] gates=["OF_SCOUTS","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66894");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"scouts-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(isolated && index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe scouts "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read("on");
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"scouts opt-in");
        var rules=new QuestRules(cat);
        var prior=new ClientQuestLog();
        prior.Completed.Add(66892);
        prior.Active.Add(66893,new QuestProgress{Seq=1});
        Need(rules.AcceptBlock(prior,cat.Find(q)!,job,50,2)!=null,"active 66893");
        prior.Active.Clear();
        prior.Completed.Add(66893);
        Need(rules.AcceptBlock(prior,cat.Find(q)!,job,50,2)==null,"finished 66893");
        var s=Fresh(job,cat,null,!isolated);
        if(isolated)
        {
            RouteLevel(s,job,50);
            EquipTrialKit(s,job,50);
            No(s.QuestAccept(Op(),q,leader),"scouts without leaders");
            s.QuestGrant(Op(),[66892]);
        }
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66892),"scouts requires leaders");
        int zone=138;
        var start=new System.Numerics.Vector3(65.9025f,-3.1251f,61.447f);
        var feet=start;
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            ScoutsTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
            ScoutsCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int item=0,int count=2,int choice=-1,bool cancel=false,int result=1)
        {
            var req=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=stage,["npc"]=npc,
                ["instance"]=site,["scene"]=scene,["eventItem"]=item,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
            if(op=="range"){req["listener"]=5000000;req["levelRow"]=site;}
            if(op=="hand-over")
            {
                req["raw"]=new JsonArray(result);
                req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
            }
            var reply=JsonSerializer.SerializeToNode(host.Handle(req));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        bool Medicine(int item=2001214,int site=4628572,int result=1)=>Send("interact",1,1008683,site,3,item,result:result);
        bool Reach(int site=4628585,bool cancel=false)=>Send("range",2,0,site,5,cancel:cancel);
        bool Recover(int n,int scene=-1)=>Send("talk",3,1008684+n,4628578+n,scene);
        bool Trade(int item=2001215,int count=2,bool cancel=false)=>Send("hand-over",255,leader,4266613,16,item,count,cancel:cancel);
        bool Pay(int pick)=>Send("complete",255,leader,4266613,17,choice:pick);
        Need(!Send("accept",0,leader,4266613,0,cancel:true) && Send("accept",0,leader,4266613,0),"scouts offer");
        Reload();
        Need(Entry().Vars[1]==16 && !Medicine(),"one dose, wrong position");
        No(s.QuestTalk(Op(),q,1008683),"talk cannot heal");
        feet=new(-208.4368f,-38.9905f,-113.2972f);
        Need(!Medicine(2001215) && !Medicine(site:4628595) && !Medicine(result:0) && Medicine() && !Medicine(),"medicine once");
        Reload();
        Need(Entry().Seq==2 && Entry().Vars[1]==0 && Entry().Counters["scoutsStarted"]==0 && !Reach(),"range dormant");
        feet=new(-450.853f,-41.902f,-238.767f);
        zone=140;
        Need(!Reach(),"scouts wrong zone");
        zone=138;
        Need(!Reach(4628601) && !Reach(cancel:true) && !s.QuestFieldSpawns(Op()).Any() && Reach() && !Reach(),"scouts range");
        Reload();
        var pending=new List<int>{4628586,4628587,4628588};
        if(index%2==1) pending.Reverse();
        if(index%4>=2) (pending[0],pending[1])=(pending[1],pending[0]);
        while(pending.Count>0)
        {
            Need(Entry().Seq==2 && Entry().Counters["scoutsStarted"]==1 &&
                Entry().Counters["scoutsKills"]==3-pending.Count && Entry().Vars[0]==0,"scout battle counters");
            feet=new(-451.753f,-41.982f,-237.718f);
            Need(!Recover(0) && !Send("talk",2,1008684,4628578,10),"no early recovery");
            var desired=s.QuestFieldSpawns(Op());
            Need(desired.Select(d=>(int)d.LayoutInstanceId).Order().SequenceEqual(pending.Order()) &&
                desired.All(d=>d.BNpcNameId==2677 && d.BNpcBaseId==2861+d.LayoutInstanceId-4628586),"scout pending");
            int row=pending[0];
            var spawn=desired.Single(d=>d.LayoutInstanceId==row);
            feet=new((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
            field=WesternWorld(s,job,138);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,2,row,2677,138);
            field=null;
            pending.RemoveAt(0);
            Reload();
            Need(!host.OnEnemyDefeated(2677,"stale",dead).Any(),"stale scout death");
        }
        Need(Entry().Seq==3 && Entry().Counters["scoutsMask"]==0 && !s.QuestFieldSpawns(Op()).Any(),"scouts clear");
        int first=index%2;
        foreach(int n in new[]{first,1-first})
        {
            feet=n==0 ? new(-451.7528f,-41.9822f,-237.7178f) : new(-450.3203f,-41.8309f,-240.1302f);
            No(s.QuestTalk(Op(),q,1008684+n),"raw recovery");
            Need(!Recover(n,10+n) && !Send("talk",3,1008684+n,4628579-n,-1) && Recover(n),"unique recovery "+n);
            Reload();
            Need(!Recover(n),"no duplicate recovery");
            if(n==first) Need(Entry().Seq==3 && Entry().Counters["scoutsMask"]==(1<<n) &&
                Entry().Vars.Take(2).SequenceEqual([1,16]),"first recovery persisted");
        }
        Need(Entry().Seq==255 && Entry().Vars[1]==32 && !Trade(),"two bodies, wrong site");
        feet=start;
        No(s.QuestHandOver(Op(),q,leader),"raw scout trade");
        int option=index%4;
        Need(!Pay(option) && !Trade(count:1) && !Trade(2001214) && !Trade(cancel:true) && Trade(),"trade pair");
        Reload();
        Need(Entry().ReportTradeConfirmed==leader && Entry().Vars[1]==0 && !Trade(),"trade once");
        Need(!Pay(-1) && !Pay(4) && Pay(option),"scouts choice");
        int chosen=new[]{6247,6248,6249,5825}[option];
        Need((long?)reward?["gil"]==1502 && reward?["items"] is JsonArray {Count:2} loot &&
            loot.Any(x=>(int?)x?["item"]==7059 && (int?)x?["qty"]==5) &&
            loot.Any(x=>(int?)x?["item"]==chosen && (int?)x?["qty"]==(option==3?2:1)) &&
            (bool?)reward?["loot"]?["accepted"]==true,"scouts rewards "+reward);
        Reload();
        Need(!Pay(option) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"scouts paid once");
        Console.WriteLine($"PASS Scouts {job} through 66894 option={option} isolated={isolated}");
    }
    finally { foreach(var (key,value) in env) Environment.SetEnvironmentVariable(key,value); }
}

void WatchRun(string job,int index,bool isolated,bool caravan)
{
    int q=caravan?66888:66882,previous=caravan?69417:69415;
    const int seq=2;
    const string actor="test-character";
    string[] gates=[caravan?"OF_CARAVAN":"OF_CRYSTAL_THEFT","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW",
        "OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_VARS_SEED"];
    var env=gates.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in gates) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",q.ToString());
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"watch-"+q+"-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(isolated && index==0)
            foreach(var key in gates.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(q)==null,"unsafe crystal "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read("on");
        Need(plain.Find(q)==null && cat.Find(q) is {IsTrial:true},"crystal opt-in");
        var s=Fresh(job,cat,null,!isolated);
        if(isolated)
        {
            RouteLevel(s,job,50);
            EquipTrialKit(s,job,50);
            No(s.QuestAccept(Op(),q,caravan?1008639:1008597),"needs "+previous);
            s.QuestGrant(Op(),[previous]);
        }
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(previous),"requires "+previous);
        int zone=140;
        var feet=new System.Numerics.Vector3(57.693f,44.999f,-220.918f);
        Reimagined.Server.FieldWorlds? field=null;
        QuestHost Host()=>new(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {
            CrystalTheftTrial=!caravan,CaravanTrial=caravan,StationEventEnemies=true,CurrentTerritory=()=>zone,
            FieldPosition=()=>zone==140?feet:null,TownPosition=()=>zone==130?feet:null,
            CaravanCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
            CrystalTheftCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
        };
        var host=Host();
        void Reload(){s=Fresh(job,cat,null,true);host=Host();}
        QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
        JsonNode? reward=null;
        bool Send(string op,int stage,int npc,int site,int scene,int choice=-1,bool cancel=false,int obj=0)
        {
            var reply=JsonSerializer.SerializeToNode(host.Handle(new JsonObject{["type"]="quest-op",["op"]=op,
                ["questId"]=q,["seq"]=stage,["npc"]=npc,["instance"]=site,["scene"]=scene,["eobj"]=obj,
                ["result"]=1,["choice"]=choice,["cancelled"]=cancel}));
            reward=reply?["reward"];
            return (bool?)reply?["accepted"]==true;
        }
        if(caravan)
        {
            var old=new ClientQuestLog();
            old.Completed.Add(69417);
            old.Active.Add(66887,new QuestProgress{Seq=1});
            var rules=new QuestRules(cat);
            Need(rules.AcceptBlock(old,cat.Find(q)!,job,50,2)!=null,"active legacy conflict");
            old.Active.Clear();
            old.Completed.Add(66887);
            Need(rules.AcceptBlock(old,cat.Find(q)!,job,50,2)==null,"completed legacy compatible");
            bool Spot(int obj=2003573,int site=4622363,bool cancel=false)=>Send("interact",2,0,site,10,cancel:cancel,obj:obj);
            bool Driver()=>Send("talk",3,1008640,4622378,17);
            bool Reward(int pick)=>Send("complete",255,1008623,4620907,26,pick);
            feet=new(-497.943f,19.051f,-354.741f);
            Need(!Send("accept",0,1008639,4622302,0,cancel:true) && Send("accept",0,1008639,4622302,0),"caravan offer");
            feet=new(-388.676f,22.995f,-350.931f);
            Need(!Send("talk",1,1008640,4622201,3) && Send("talk",1,1008632,4622201,3) && !Spot(),"first driver");
            Reload();
            feet=new(184.656f,52.146f,29.071f);
            zone=141;
            Need(!Spot(),"wrong zone");
            zone=140;
            Need(!Spot(2003570,4677129) && !Spot(2003570,4677130) && !Spot(site:4677130) &&
                !Spot(cancel:true) && !s.QuestFieldSpawns(Op()).Any() && Spot() && !Spot(),"unique lookout");
            Reload();
            feet=new(126.199f,49.265f,-173.212f);
            Need(!Driver() && Entry().Seq==2 && Entry().Counters["caravanStarted"]==1,"requires field death");
            var target=s.QuestFieldSpawns(Op()).Single();
            Need((target.LayoutInstanceId,target.BNpcBaseId,target.BNpcNameId)==(4622373,2848,2672),"eye identity");
            feet=new((float)target.X,(float)target.Y,(float)target.Z);
            Need(Math.Abs(target.X-194.879)<.01 && Math.Abs(target.Y-52.368)<.01 && Math.Abs(target.Z-18.414)<.01,"eye Level coordinates");
            field=WesternWorld(s,job);
            string eye=ConfirmFieldDeath(s,field,host,job,feet,q,seq,4622373,2672);
            field=null;
            Reload();
            Need(!host.OnEnemyDefeated(2672,"stale",eye).Any() && Entry().Seq==3 && !s.QuestFieldSpawns(Op()).Any(),"no stale eye");
            feet=new(126.199f,49.265f,-173.212f);
            Need(!Send("talk",3,1008632,4622378,17) && !Send("talk",3,1008640,4622378,18)
                && Driver() && !Driver() && !Reward(0),"second driver");
            Reload();
            zone=130;
            feet=new(24.895f,6.973f,-80.022f);
            int option=index%4;
            Need(!Reward(-1) && !Reward(4) && Reward(option),"caravan payment");
            Need((long?)reward?["gil"]==1220 && reward?["items"] is JsonArray {Count:1} loot &&
                (int?)loot[0]?["item"]==new[]{6242,6243,6244,5825}[option] && (int?)loot[0]?["qty"]==(option==3?2:1)
                && (bool?)reward?["loot"]?["accepted"]==true,"caravan loot");
            Reload();
            Need(!Reward(option) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"caravan persisted");
            s=Fresh(job,plain,null,true);
            Yes(s.QuestAccept(Op(),69418,1008623),"settlers");
            foreach(int npc in new[]{1006530,1008659,1008547})
            {
                No(s.QuestComplete(Op(),69418,1008554,-1),"settlers early");
                Yes(s.QuestTalk(Op(),69418,npc),"settlers "+npc);
                s=Fresh(job,plain,null,true);
            }
            Yes(s.QuestComplete(Op(),69418,1008554,-1),"settlers report");
            Yes(s.QuestAccept(Op(),66892,1008542),"leaders");
            Yes(s.QuestTalk(Op(),66892,1002694),"leaders talk");
            No(s.QuestComplete(Op(),66892,1006614,-1),"leaders missing choice");
            Yes(s.QuestComplete(Op(),66892,1006614,index%3),"leaders report");
            s=Fresh(job,plain,null,true);
            No(s.QuestComplete(Op(),66892,1006614,index%3),"leaders paid once");
            Need(s.GetQuestSnapshot(Op()).Completed.Contains(66892),"leaders persisted");
            Console.WriteLine($"PASS Caravan {job} through 66892 option={option} isolated={isolated}");
            return;
        }
        bool Watch(int obj=2003561,int site=4620227,bool cancel=false)=>Send("interact",2,0,site,7,cancel:cancel,obj:obj);
        bool Speak()=>Send("talk",3,1008598,4620226,11);
        bool Pay(int pick)=>Send("complete",255,1002058,3629823,14,pick);
        Need(!Send("accept",0,1008597,4620221,0,cancel:true) && Send("accept",0,1008597,4620221,0),"theft offer");
        feet=new(59.617f,45.145f,-215.9f);
        Need(!Send("talk",1,1002058,3629823,4) && Send("talk",1,1002058,3629823,3) && !Watch(),"theft briefing");
        feet=new(175.079f,52.658f,-51.644f);
        zone=141;
        Need(!Watch(),"wrong watch zone");
        zone=140;
        Need(!Watch(2003562,4620228) && !Watch(site:4620228) && !Watch(cancel:true) &&
            !s.QuestFieldSpawns(Op()).Any() && Watch() && !Watch(),"one watch");
        Reload();
        var pending=new List<int>{4620255,4620256,4620257,4620258};
        if(index%2==1) pending.Reverse();
        if(index%4>=2) (pending[1],pending[2])=(pending[2],pending[1]);
        while(pending.Count>0)
        {
            feet=new(140.471f,55.323f,-33.043f);
            Need(!Speak() && Entry().Seq==seq && Entry().Counters["theftStarted"]==1 &&
                Entry().Counters["theftKills"]==4-pending.Count && Entry().Vars[0]==0,"theft count");
            var desired=s.QuestFieldSpawns(Op());
            Need(desired.Select(d=>(int)d.LayoutInstanceId).Order().SequenceEqual(pending.Order()) &&
                desired.All(d=>d.BNpcNameId==2670 && d.BNpcBaseId==(d.LayoutInstanceId<=4620256?2853:2877)),"theft pending");
            var row=pending[0];
            var spawn=desired.Single(d=>d.LayoutInstanceId==row);
            feet=new((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
            field=WesternWorld(s,job);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,2670);
            field=null;
            pending.RemoveAt(0);
            Reload();
            Need(!host.OnEnemyDefeated(2670,"stale",dead).Any() &&
                Entry().Seq==(pending.Count==0?3:2),"theft unique placement");
        }
        feet=new(140.471f,55.323f,-33.043f);
        Need(Speak() && !Speak() && !Pay(0),"theft witness");
        Reload();
        feet=new(59.617f,45.145f,-215.9f);
        int choice=index%3;
        Need(!Pay(-1) && !Pay(3) && Pay(choice),"theft payment");
        int expected=new[]{6240,6241,5825}[choice];
        Need((long?)reward?["gil"]==939 && reward?["items"] is JsonArray {Count:1} grants &&
            (int?)grants[0]?["item"]==expected && (int?)grants[0]?["qty"]==(choice==2?2:1) &&
            (bool?)reward?["loot"]?["accepted"]==true,"theft loot");
        Reload();
        Need(!Pay(choice) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"theft persisted");
        Console.WriteLine($"PASS CrystalTheft {job} four field kills choice={choice} isolated={isolated}");
    }
    finally { foreach(var (key,value) in env) Environment.SetEnvironmentVariable(key,value); }
}

void WhiteTrailRun(string job,QuestCatalog cat,int index)
{
    const int q=66728;
    const string actor="test-character";
    var s=Fresh(job,cat,null);
    RouteLevel(s,job,50);
    EquipTrialKit(s,job,50);
    No(s.QuestAccept(Op(),66727,1006751),"needs 66726");
    s.QuestGrant(Op(),[66726]); // Isolated start, not a live escort or an actual King clear.
    Yes(s.QuestAccept(Op(),66727,1006751),"accept 66727");
    No(s.QuestComplete(Op(),66727,1006693,-1),"missing report");
    Yes(s.QuestTalk(Op(),66727,1003027),"council");
    s=Fresh(job,cat,null,true);
    Yes(s.QuestComplete(Op(),66727,1006693,-1),"return 66727");
    No(s.QuestComplete(Op(),66727,1006693,-1),"duplicate 66727");
    No(s.QuestAccept(Op(),69414,1006693),"no skipping 66728");
    int zone=212;
    var start=new System.Numerics.Vector3(39.315f,1.215f,.823f);
    var feet=start;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        WhiteTrailTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,
        FieldPosition=()=>zone==140?feet:null,TownPosition=()=>zone==212?feet:null,
        WhiteTrailCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Fresh(job,cat,null,true);host=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int place,int scene,bool cancel=false,int result=1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=place,["scene"]=scene,["result"]=result,["choice"]=-1,["cancelled"]=cancel};
        if(op=="range"){req["listener"]=5000000;req["levelRow"]=place;}
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Report()=>Send("complete",255,1006693,4497337,34);
    bool Stranger()=>Send("talk",7,1007751,4504923,30);
    Need(!Send("accept",0,1006693,4497337,0,true) && Send("accept",0,1006693,4497337,0),"trail offer");
    feet=new(-2.823f,-3,-56.225f);
    Need(!Send("talk",1,1007478,4330030,3) && Send("talk",1,1007478,4330030,2),"Urianger");
    zone=140;
    int total=0;
    foreach(var (seq,range,scene,centre,rows) in new (int,int,int,System.Numerics.Vector3,(int row,int name)[])[]{
        (2,4502916,4,new(-459.174f,24.43f,-371.367f),[]),
        (3,4502918,9,new(-470.731f,22.712f,-439.574f),[(4502922,692),(4502923,692),(4502924,692)]),
        (4,4502919,14,new(-386.752f,30.223f,-500.925f),[(4502925,693)]),
        (5,4502920,19,new(-367.219f,16.521f,-628.392f),[(4502927,694),(4502928,694)]),
        (6,4502921,24,new(-327.528f,14.765f,-782.975f),[(4502929,695),(4502930,695),(4502931,697),(4502932,697)])})
    {
        bool Reach(int offset=0,bool cancel=false)=>Send("range",seq,0,range+offset,scene,cancel);
        Reload();
        Need(Entry().Seq==seq && !s.QuestFieldSpawns(Op()).Any(),"dormant "+seq);
        feet=centre+new System.Numerics.Vector3(10,0,0);
        Need(!Reach(),"far "+seq);
        feet=centre;
        Need(!Reach(1) && !Reach(cancel:true) && !Stranger() && Reach() && !Reach(),"one trigger "+seq);
        Reload();
        if(seq==2){Need(Entry().Seq==3,"opening");continue;}
        var pending=rows.ToList();
        if(index%2==1) pending.Reverse();
        while(pending.Count>0)
        {
            Need(Entry().Counters.GetValueOrDefault("UI8AL")==rows.Length-pending.Count &&
                Entry().Vars[0]==rows.Length-pending.Count,"trail counter "+seq);
            var desired=s.QuestFieldSpawns(Op());
            Need(Entry().Seq==seq && desired.Select(d=>((int)d.LayoutInstanceId,d.BNpcNameId)).Order()
                .SequenceEqual(pending.Order()),"pending "+seq+" "+pending.Count);
            var (row,name)=pending[0];
            var spawn=desired.Single(d=>d.LayoutInstanceId==row);
            feet=new((float)spawn.X,(float)spawn.Y,(float)spawn.Z);
            field=WesternWorld(s,job);
            string dead=ConfirmFieldDeath(s,field,host,job,feet,q,seq,row,name);
            field=null;
            pending.RemoveAt(0);
            total++;
            Reload();
            Need(!host.OnEnemyDefeated(name,"stale",dead).Any() &&
                Entry().Seq==(pending.Count==0?seq+1:seq),"single progress "+row);
        }
    }
    feet=new(-325.185f,14.694f,-784.359f);
    Need(total==10 && Stranger() && !Stranger() && !Report(),"stranger");
    zone=212;
    feet=start;
    Need(Report() && (long?)reward?["gil"]==2642 && !Report(),"trail paid once");
    s=Fresh(job,plain,null,true);
    Yes(s.QuestAccept(Op(),69414,1006693),"69414 accept");
    No(s.QuestHandOver(Op(),69414,1010954),"wrong manual recipient");
    Yes(s.QuestHandOver(Op(),69414,1007478),"manual");
    s=Fresh(job,plain,null,true);
    No(s.QuestHandOver(Op(),69414,1007478),"manual once");
    Yes(s.QuestTalk(Op(),69414,1010954),"Tataru");
    Yes(s.QuestComplete(Op(),69414,1007724,-1),"Rising Stones");
    No(s.QuestComplete(Op(),69414,1007724,-1),"69414 once");
    Need(Fresh(job,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(69414),"69414 persisted");
    Console.WriteLine($"PASS WhiteTrail {job} after synthetic 66726, 66727 -> 10 field kills -> 69414");
    MissionRun(job,MissionCatalog(),index%4,false);
    WatchRun(job,index,false,false);
    InquiryRun(job,index,false);
    WatchRun(job,index,false,true);
    ScoutsRun(job,index,false);
    GatesRun(job,index,false);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66728");
}

void ChaseBatch(string? continuing=null,int routeIndex=0)
{
    string[] flags=["OF_CHASE","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_RANGE",
        "OF_QUEST_RANGE_FALLBACK","OF_QUEST_VARS_SEED"];
    var allFlags=flags.Concat(new[]{"OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"}).ToArray();
    var saved=allFlags.Append("OF_QUEST_VARS_COMPLETE").Append("OF_QUEST_TRIAL").ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in allFlags) Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","69410");
        QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"chase-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
        if(continuing==null)
            foreach(var key in flags.Append("OF_QUEST_VARS_COMPLETE"))
            {
                var old=Environment.GetEnvironmentVariable(key);
                Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":key=="OF_QUEST_VARS_SEED"?"off":"0");
                Need(Read(key).Find(69410)==null,"unsafe Chase "+key);
                Environment.SetEnvironmentVariable(key,old);
            }
        var cat=Read("on");
        Need(plain.Find(69410)==null && cat.Find(69410) is {IsTrial:true},"Chase opt-in");
        if(continuing!=null) { ChaseRun(continuing,cat,routeIndex); return; }
        int index=0;
        foreach(var job in new[]{"PGL","MRD","CNJ","GLA","THM","ACN","ARC","LNC"})
        {
            var start=Fresh(job,cat,null);
            RouteLevel(start,job,50);
            No(start.QuestAccept(Op(),69410,1006693),"needs 66711");
            start.QuestGrant(Op(),[66711]);
            ChaseRun(job,cat,index++);
        }
    }
    finally { foreach(var (key,value) in saved) Environment.SetEnvironmentVariable(key,value); }
}

void ChaseRun(string job,QuestCatalog cat,int index)
{
    const int search=69410;
    const string actor="test-character";
    var s=Fresh(job,cat,null,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(66711),"Dawn persisted");
    EquipTrialKit(s,job,50);
    int zone=212;
    var feet=new System.Numerics.Vector3(39.315f,1.215f,.823f);
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        ChaseTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,
        FieldPosition=()=>zone==137?feet:null,TownPosition=()=>zone==212?feet:null,
        ChaseCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Fresh(job,cat,null,true);host=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==search);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int place,int scene,int choice=-1,bool cancel=false,int result=1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=search,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=place,["scene"]=scene,["result"]=result,["choice"]=choice,["cancelled"]=cancel};
        if(op=="range") req["listener"]=5000000;
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Search(int place=8308399)=>Send("range",5,0,place,8);
    bool Rescue()=>Send("talk",6,1007738,4500963,13);
    bool Report(int choice)=>Send("complete",255,1007752,4497680,14,choice);
    Need(!Send("accept",0,1006693,4497337,0,cancel:true) && Send("accept",0,1006693,4497337,0),"chase offer");
    feet=new(2.515f,0,4.593f);
    Need(Send("talk",1,1007722,4497327,2),"briefing");
    zone=137;
    feet=new(619.017f,23.885f,455.121f);
    Need(!Send("talk",2,1032973,4258385,4) && Send("talk",2,1006273,4258385,3),"landing");
    int mask=0;
    foreach(int slot in index%2==0?new[]{0,1}:new[]{1,0})
    {
        feet=slot==0?new(-116.561f,86.052f,-5.846f):new(-25.841f,71.754f,-36.776f);
        bool Ask(int delta=0)=>Send("talk",3,slot==0?1006309:1006306,(slot==0?4258213:4258196)+delta,5+slot);
        Need(!Ask(1) && Ask() && !Ask(),"Chase interview "+slot);
        mask|=1<<slot;
        Reload();
        var e=Entry();
        Need(mask==3?e.Seq==4:e.Seq==3 && e.Counters["chaseMask"]==mask && e.Vars[0]==1 && !Ask(),"interviews persisted");
    }
    feet=new(10.635f,71.478f,-16.595f);
    Need(Send("talk",4,1006305,4258062,7) && !Search() && Entry().Counters["chaseStarted"]==0,"dormant chase");
    var centre=new System.Numerics.Vector3(26.998f,54.107f,486.18f);
    feet=centre+new System.Numerics.Vector3(5.4f,0,5.4f);
    Need(!Search(),"outside cylinder radius");
    feet=centre+new System.Numerics.Vector3(0,2.1f,0);
    Need(!Search(),"above cylinder");
    feet=centre;
    zone=138;
    Need(!Search(),"wrong territory");
    zone=137;
    Need(!Search(4500972) && !Rescue() && !Send("talk",5,1007738,4500963,8) &&
        s.QuestFieldSpawns(Op()).Count==0 && Search() && !Search(),"range trigger once");
    Reload();
    Need(!Rescue() && Entry().Counters["chaseStarted"]==1 && s.QuestFieldSpawns(Op()).Count==1,"enemy survives reload");
    feet=new(24.234f,53.235f,487.526f);
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==137?Path.Combine(root,"data/original-client/spawns/137.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"chase-"+job+"-"+Op().Id};
    field=World();
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0 && !Search(),string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single();
    Need(QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row) &&
        (q,step,row,mob.BNpcNameId)==(search,5,4500980,687),"enemy identity");
    No(s.QuestEventEnemyKill(Op(),search,row,687),"direct kill");
    Need(!host.OnEnemyDefeated(687,"ambient").Any() && !host.OnEnemyDefeated(687,"wrong",mob.Id+"0").Any() &&
        !host.OnEnemyDefeated(687,"live",mob.Id).Any() && !host.OnEnemyDefeated(34,"wrong-name",mob.Id).Any() && Entry().Seq==5,"no unrelated kills");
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
            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    Need(killed && Entry().Seq==6 && field.QuestMonsters(actor).Count==0,"Chase field death "+job);
    field.Leave(actor,"chase-return",tick);
    field=null;
    Reload();
    feet=new(29.142f,54.013f,484.966f);
    Need(!Search() && Rescue() && !Rescue() && Entry().Seq==255 && !Report(0),"rescued");
    feet=new(-35.09f,70.345f,4.057f);
    int choice=index%4;
    Need(!Report(-1) && !Report(4) && Report(choice) && (long?)reward?["gil"]==2642 &&
        !Report(choice),"chase reward once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(search),"chase persisted");
    foreach(var (id,issuer,targets,receiver) in new (int,int,int[],int)[]{
        (69411,1007739,[],1006693),(69412,1006693,[1006693],1006530),
        (69413,1006530,[1003785,1006693],1000168),(66725,1000168,[1003027],1000692)})
    {
        s=Fresh(job,plain,null,true);
        Yes(s.QuestAccept(Op(),id,issuer),"post-Chase accept "+id);
        foreach(int npc in targets)
        {
            No(s.QuestComplete(Op(),id,receiver,choice),"no skipped interview "+id);
            Yes(s.QuestTalk(Op(),id,npc),"post-Chase interview "+id);
        }
        if(id==69412)
        {
            No(s.QuestComplete(Op(),id,receiver,choice),"require relocation proposal");
            No(s.QuestHandOver(Op(),id,issuer),"wrong relocation recipient");
            Yes(s.QuestHandOver(Op(),id,receiver),"deliver relocation proposal");
            s=Fresh(job,plain,null,true);
            // A confirmed delivery must survive reload without another handover.
        }
        No(s.QuestComplete(Op(),id,receiver,-1),"reward selection "+id);
        Yes(s.QuestComplete(Op(),id,receiver,choice),"post-Chase report "+id);
        No(s.QuestComplete(Op(),id,receiver,choice),"no duplicate "+id);
    }
    Need(Fresh(job,plain,null,true).GetQuestSnapshot(Op()).Completed.Contains(66725),"Mog persisted");
    Console.WriteLine($"PASS Chase {job} order={index%2} choice={choice} through 66725");
}

QuestCatalog JoinCatalog(bool chain)
{
    Need(manorMaps.RegisterInstance(1040,"f1d2","Haukke Manor"),"manor terrain");
    if(chain) FloatingCatalog(true);
    string[] keys=["OF_FLOATING","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_DUTY_MANOR_TRIAL","OF_DUTY",
        "OF_DUTY_COMBAT","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
        "OF_QUEST_EVENT_ENEMIES","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS_SEED"];
    foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
    var prior=chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"66322,66323,";
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",prior+"66335,66336,66337");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"join-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var (gate,id) in new[]{("OF_FLOATING",66335),("OF_QUEST_RANGE_FALLBACK",66335),("OF_DUTY_MANOR_TRIAL",66337),
            ("OF_DUTY",66337),("OF_DUTY_COMBAT",66337),("OF_QUEST_EOBJ",66337),("OF_QUEST_REPORT_TRADE",66336)})
        {
            Environment.SetEnvironmentVariable(gate,"0");
            Need(Read(gate).Find(id)==null,"unsafe join "+gate);
            Environment.SetEnvironmentVariable(gate,"1");
        }
    var cat=Read("on");
    Need(new[]{66335,66336,66337}.All(i=>plain.Find(i)==null && cat.Find(i) is {IsTrial:true}) &&
        cat.Find(66052)!=null,"join trial");
    return cat;
}

void JoinRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int search=66335,lily=66336,elder=1002780;
    const string actor="test-character";
    int zone=154;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,28);
    if(resume==null) EquipTrialKit(s,job,28);
    var feet=new System.Numerics.Vector3(14.392f,-44.866f,262.683f);
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        JoinTrial=true,ManorTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,
        FieldPosition=()=>zone==154?feet:null,TownPosition=()=>feet,
        JoinCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Entry(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    bool Send(int id,string op,int seq,int npc,int site,int scene,int item=0,int count=1,bool cancel=false)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["result"]=1,["choice"]=-1,["cancelled"]=cancel};
        if(op=="range") req["listener"]=5000000;
        if(op=="hand-over")
        {
            req["raw"]=new JsonArray(1);
            req["eventItem"]=item;
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
        }
        return (bool?)JsonSerializer.SerializeToNode(host.Handle(req))?["accepted"]==true;
    }
    bool Search(int site=4299594,bool cancel=false)=>Send(search,"range",1,0,site,2,cancel:cancel);
    bool Find(int target=1007541,int site=4300021,bool cancel=false)=>Send(search,"talk",1,target,site,3,cancel:cancel);
    bool Trade(int count=1)=>Send(search,"hand-over",255,elder,3656535,7,2000861,count);
    Need(Send(search,"accept",0,1006240,4256812,0) && !Search(),"investigation after both reports");
    feet=new(-302.319f,-51.323f,330.458f);
    Need(!Find() && !Search(4300021) && !Search(cancel:true) && Search() && !Search(),"range trigger once");
    Reload();
    Need(!Find() && Entry(search).Counters["joinStarted"]==1 && s.QuestFieldSpawns(Op()).Count==1,"join survivor");
    feet=new(-302.16f,-49.999f,330.56f);
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==154?Path.Combine(root,"data/original-client/spawns/154.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"join-"+job+"-"+Op().Id};
    field=World();
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0 && !Search(),string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single();
    Need(QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row) &&
        (q,step,row,mob.BNpcNameId)==(search,1,4299601,207),"enemy identity");
    No(s.QuestEventEnemyKill(Op(),search,row,207),"direct kill");
    Need(!host.OnEnemyDefeated(207,"ambient").Any() && !host.OnEnemyDefeated(207,"wrong",mob.Id+"0").Any() &&
        !host.OnEnemyDefeated(207,"live",mob.Id).Any() && !host.OnEnemyDefeated(34,"wrong-name",mob.Id).Any() && Entry(search).Seq==1,"no unrelated kills");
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
            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    Need(killed && Entry(search).Seq==1 && Entry(search).Vars[0]==1,"investigation defeat "+job);
    field.Leave(actor,"join-reload",tick);
    field=null;
    Reload();
    feet=new(-302.8289f,-51.7673f,331.2139f);
    Need(!Search() && !Find(2002462,4311912) && !Find(cancel:true) && Find() && !Find(),"only ACTOR1 recovers");
    Reload();
    Need(Entry(search).Seq==255 && Entry(search).Vars[1]==16 && !Trade(),"item after recovery");
    feet=new(-89.799f,-45.335f,195.88f);
    Need(!Trade(2) && Trade() && !Trade(),"recover once");
    Reload();
    Need(!Trade() && Send(search,"complete",255,elder,3656535,8) && Send(lily,"accept",0,elder,3656535,0),"lily handoff");
    int[] actors=[1000100,1000146,1000248,1006263],sites=[1140490,1141124,1141267,4258824];
    System.Numerics.Vector3[] points=[new(23.85f,-8,115.923f),new(49.805f,-1.466f,51.759f),
        new(143.081f,14.25f,-250.719f),new(36.83f,16.352f,-334.585f)];
    for(int k=0;k<4;k++)
    {
        int stage=k==3?255:k+1;
        zone=k<2?132:133;
        feet=points[k];
        Reload();
        bool Show(int count=1)=>Send(lily,"hand-over",stage,actors[k],sites[k],2*k+2,2000630,count);
        Need(Entry(lily).Seq==stage && Entry(lily).Vars[1]==16 && !Show(2) && Show() && !Show(),"show button "+k);
    }
    Reload();
    var before=s.GetInventorySnapshot(Op());
    Need(Entry(lily).Vars[1]==0 && Send(lily,"complete",255,1006263,4258824,9),"lily reward");
    Reload();
    CheckSavedReward(s,cat,lily,before);
    ManorRun(job,cat,index,resume);
}

void ManorRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66337,issuer=1006263,desk=4258824,contact=2001999,gate=4273865;
    const int cfc=6,territory=1040,nameId=422,placement=3632938,basisId=255;
    var s=Reopen();
    int zone=133;
    long tick=0;
    var office=new System.Numerics.Vector3(36.83f,16.352f,-334.585f);
    var door=new System.Numerics.Vector3(-576.115f,68.156f,69.422f);
    var feet=office;
    var duties=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),true);
    var sessionOps=new BridgeOperations();
    Operation SessionOp(string kind)=>sessionOps.Next(kind,"test-owner","test-character");
    DutyHost NewHost()=>new DutyHost(duties,s,SessionOp,Console.WriteLine,()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),(zone,(double)feet.X,(double)feet.Y,(double)feet.Z,1.5));
    });
    var host=NewHost();
    QuestHost Bridge()=>new QuestHost(s,SessionOp,Console.WriteLine){ManorTrial=true,ManorOutsideDuty=()=>host.Active==null,CurrentTerritory=()=>zone,FieldPosition=()=>zone==148?feet:null,TownPosition=()=>feet};
    var bridge=Bridge();
    void Reload(){s=Reopen();bridge=Bridge();}
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    JsonNode Send(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=name,["cfc"]=cfc,["answer"]=answer,["kind"]="boss-down",["bnpcName"]=nameId},++tick))!;
    bool Scene(string op,int seq,int npc,int site,int scene,int choice=-1,bool cancel=false,int listener=0)
    {
        var req=new JsonObject {["type"]="quest-op",["op"]=op,["seq"]=seq,["questId"]=id,["npc"]=op=="interact"?0:npc,["eobj"]=op=="interact"?npc:0,
            ["instance"]=site,["scene"]=scene,["choice"]=choice,["listener"]=listener,["cancelled"]=cancel,["result"]=1};
        var reply=JsonSerializer.SerializeToNode(bridge.Handle(req));

        return (bool?)reply?["accepted"]==true;
    }
    bool Returned(int listener=5020000,int arena=territory,bool cancel=false)=>Scene("scene-finished",3,0,arena,4,cancel:cancel,listener:listener);
    bool Report(bool cancel=false)=>Scene("complete",255,1006688,4259223,6,-1,cancel);
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(bridge.OnDutyAward(cfc,host.Active))!["accepted"]!;
    Need(!Scene("accept",0,issuer,desk,0,cancel:true) && Scene("accept",0,issuer,desk,0),"Manor offer");
    Need((string?)Send("register")["reason"]=="duty-locked" && !Scene("interact",1,contact,gate,3),"briefing required");
    zone=148;
    feet=door;
    Need(!Scene("interact",1,contact,gate+1,3) && Scene("interact",1,contact,gate,3) &&
        !Returned() && Seq()==2,"Manor briefing");
    Need(!Credit() && !(bool)JsonSerializer.SerializeToNode(bridge.Handle(new JsonObject
        {["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=cfc}))!["accepted"]!,"no direct clear");
    Need((string?)Send("register")["action"]=="ready" && (bool)Send("commence","withdraw")["accepted"]! &&
        host.Active==null && Seq()==2,"withdraw");
    void Enter()
    {
        Need((string?)Send("register")["action"]=="ready","Manor ready");
        var entered=Send("commence");
        zone=territory;
        Need((int)entered["territory"]! ==territory && entered["party"]!.AsArray().Count==4 && !Credit(),"Manor start");
    }
    Enter();
    Need((int)Send("abandon")["returnTerritory"]! ==148 && Seq()==2,"Manor abandon");
    zone=148;
    Enter();
    Need(!(bool)Send("event")["accepted"]! &&
        host.OnInstanceDefeat(territory,nameId,true,++tick,placement,basisId)==null &&
        host.OnInstanceDefeat(1037,nameId,false,++tick,placement,basisId)==null &&
        host.OnInstanceDefeat(territory,nameId,false,++tick,placement+1,basisId)==null &&
        host.OnInstanceDefeat(territory,nameId,false,++tick,placement,14504)==null &&
        host.Active!.BossDown(nameId)!=null && !Credit() && Seq()==2,"reject unverified Manor final");
    FightTrial(s,job,host.Active!,cfc,[],(site,name,basis)=>{
        Need(site==placement && name==nameId && basis==basisId,"Manor exact final");
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(territory,name,false,++tick,site,basis));
        Need((string?)award?["action"]=="award" && Credit() && !Credit() && Seq()==3,"Manor award once");
    },continuousDungeon:resume!=null);
    Need(!Returned() && !Report(),"no return from inside");
    zone=148;
    Need(!Returned(),"exit first");
    zone=territory;
    if(index==7)
    {
        // Simulate a disconnect after the persisted clear but before a leave request.
        Reload();
        sessionOps=new BridgeOperations();
        host=NewHost();
        zone=148;
        Need(!Returned(),"no unrecorded return");
        bridge.OnManorLogin(s.GetCharacter("test-owner","test-character").Career.ClientQuests?.Active.GetValueOrDefault(id));
        zone=territory;
    }
    else
    {
        Need((int)Send("leave")["returnTerritory"]! ==148 && host.Active==null && !Credit(),"Manor exit");
        if(index%2==0) Reload();
    }
    Need(!Returned(),"wrong zone");
    zone=148;
    Need(!Returned(0) && !Returned(arena:1039) && !Returned(cancel:true) &&
        Returned() && !Returned() && Seq()==4,"Manor scene once");
    Reload();
    Need(!Scene("talk",4,issuer,desk,5),"remote debrief");
    zone=133;
    feet=office;
    Need(Scene("talk",4,issuer,desk,5) && !Report(),"Manor debrief");
    zone=212;
    feet=new(39.315f,1.215f,.823f);
    var before=s.GetInventorySnapshot(Op());
    Need(!Report(cancel:true) && Report() && !Report(),"Manor reward once");
    Reload();
    CheckSavedReward(s,cat,id,before);
    if(s.GetQuestSnapshot(Op()).Level<30)
        Need(s.QuestAccept(Op(),66052,1006688).Reason=="level","Limsa level gate");
    if(resume==null) RouteLevel(s,job,30);
    Yes(s.QuestAccept(Op(),66052,1006688),"handoff to Limsa");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Active.Count(x=>x.Quest==66052)==1,"persisted Limsa handoff");
    if(resume!=null)
    {
        FinishWindmillArrival(s);
        Reload();
        Need(s.GetQuestSnapshot(Op()).Completed.Contains(66052),"windmill arrival persisted");
        No(s.QuestComplete(Op(),66052,1006264,-1),"windmill duplicate arrival");
    }
    Console.WriteLine($"PASS Manor {job} investigation, four interviews, CFC6, 66052");
}

QuestCatalog FloatingCatalog(bool chain)
{
    if(chain) WilredCatalog(true);
    string[] gates=["OF_FLOATING","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
        "OF_QUEST_EVENT_ENEMIES","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var key in gates.Append("OF_QUEST_VARS_SEED").Append("OF_QUEST_EMOTE")) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
    var prior=chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"";
    QuestCatalog Read(string label,string ids="66322,66323")
    {
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",prior+"69399,"+ids);
        return QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"floating-"+label),
            QuestTrial.FromEnvironment(),Console.WriteLine),original);
    }
    if(!chain)
    {
        void Disabled(QuestCatalog c,string why)=>Need(c.Find(66322)==null && c.Find(66323)==null,"floating requires "+why);
        foreach(var flag in gates.Append("OF_QUEST_VARS_SEED").Append("OF_QUEST_VARS_COMPLETE"))
        {
            var old=Environment.GetEnvironmentVariable(flag);
            Environment.SetEnvironmentVariable(flag,flag=="OF_QUEST_VARS_COMPLETE"?"first":"off");
            Disabled(Read(flag),flag);
            Environment.SetEnvironmentVariable(flag,old);
        }
        Disabled(Read("only22","66322"),"both 22");
        Disabled(Read("only23","66323"),"both 23");
    }
    var cat=Read("on");
    Need(plain.Find(66322)==null && plain.Find(66323)==null && cat.Find(66322) is {IsTrial:true} &&
        cat.Find(66323) is {IsTrial:true} && cat.Find(69399)!=null && cat.Find(69400)!=null,"village catalog");
    return cat;
}

void FloatingRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int search=66322,rock=66323,medrod=1006240;
    const string actor="test-character";
    int zone=154;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,28);
    if(resume==null) EquipTrialKit(s,job,28);
    var left=new System.Numerics.Vector3(16.41f,-44.866f,264.572f);
    var right=new System.Numerics.Vector3(17.369f,-44.866f,262.75f);
    var feet=left;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        FloatingTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        FloatingCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Entry(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    bool Send(int id,string op,int seq,int target,int site,int scene,int item=0,int count=1,bool cancel=false,int result=1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=op=="interact"?0:target,
            ["eobj"]=op=="interact"?target:0,["instance"]=site,["scene"]=scene,["result"]=result,["choice"]=-1,["cancelled"]=cancel};
        if(item!=0) req["eventItem"]=item;
        if(op=="hand-over")
        {
            req["raw"]=new JsonArray(1);
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
        }
        return (bool?)JsonSerializer.SerializeToNode(host.Handle(req))?["accepted"]==true;
    }
    bool Offer(int id)=>id==search?Send(id,"accept",0,1006242,4256814,0):Send(id,"accept",0,1006241,4256813,0);
    bool Report(int id)=>id==search?Send(id,"complete",255,1006242,4256814,4):Send(id,"complete",255,1006241,4256813,15);
    bool Trade(int item=2000617,int count=5,bool cancel=false)=>Send(rock,"hand-over",255,1006241,4256813,14,item,count,cancel);
    Yes(s.QuestAccept(Op(),69399,1006688),"mystery after 66319");
    Yes(s.QuestTalk(Op(),69399,1007417),"Noraxia");
    Yes(s.QuestTalk(Op(),69399,medrod),"Medrod");
    No(s.QuestComplete(Op(),69399,medrod,-1),"soothe needed");
    Need(host.OnEmote(35,"1007417")==null && host.OnEmote(11,"1006240")==null &&
        host.OnEmote(35,"1006240")!=null && host.OnEmote(35,"1006240")==null,"soothe once");
    Reload();
    Yes(s.QuestComplete(Op(),69399,medrod,-1),"mystery report");
    Yes(s.QuestAccept(Op(),69400,1006241),"Ziz");
    for(int k=0;k<3;k++)
    {
        Need(!Offer(search) && !Offer(rock),"no early fork");
        ForestFight(s,job,179,224,(_,where)=>{feet=where;return host;},false,zone,k);
        Reload();
        Need(Entry(69400).Seq==(k==2?255:1),"Ziz count");
        feet=left;
    }
    Need(!Offer(search) && !Offer(rock),"report before fork");
    Yes(s.QuestComplete(Op(),69400,1006241,-1),"Ziz report");
    foreach(int id in index%2==0?new[]{search,rock}:new[]{rock,search})
    {
        feet=id==search?left:right;
        Need(Offer(id) && !Offer(id),"both offers "+id);
    }
    Reload();
    bool Search(int site=4273283,bool cancel=false)=>Send(search,"interact",1,2001982,site,3,cancel:cancel);
    bool Use(int item=2000616,bool cancel=false)=>Send(rock,"interact",1,2001983,4273290,2,item,cancel:cancel);
    Need(!Search() && !Use(),"remote denial");
    feet=new(-260.087f,-56.362f,307.612f);
    zone=153;
    Need(!Search(),"wrong zone");
    zone=154;
    Need(!Search(4273290) && !Search(cancel:true) && Search() && !Search(),"search once");
    Reload();
    Need(Entry(search).Counters["floatingStarted"]==1 && s.QuestFieldSpawns(Op()).Count==1,"surviving enemy");
    feet=new(-264.121f,-54.659f,316.463f);
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==154?Path.Combine(root,"data/original-client/spawns/154.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"floating-"+job+"-"+Op().Id};
    field=World();
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0 && !Search(),string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single();
    Need(QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row) &&
        (q,step,row,mob.BNpcNameId)==(search,1,4285321,1985),"enemy identity");
    No(s.QuestEventEnemyKill(Op(),search,row,1985),"direct kill");
    Need(!host.OnEnemyDefeated(1985,"ambient").Any() && !host.OnEnemyDefeated(1985,"wrong",mob.Id+"0").Any() &&
        !host.OnEnemyDefeated(1985,"live",mob.Id).Any() && !host.OnEnemyDefeated(34,"wrong-name",mob.Id).Any() && Entry(search).Seq==1,"no unrelated kills");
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
            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    Need(killed && field.QuestMonsters(actor).Count==0 && Entry(search).Seq==255,"event death "+job);
    field.Leave(actor,"floating-return",tick);
    field=null;
    Reload();
    feet=new(-222.713f,-65.899f,396.869f);
    Need(!Use(2000617) && !Use(cancel:true) && Use() && !Use(),"rock activation");
    Reload();
    int[] rows=[4273291,4273292,4273293,4273294,4273296], scenes=[4,5,6,12,13];
    System.Numerics.Vector3[] points=[new(-230.325f,-66.797f,388.95f),new(-233.001f,-66.451f,378.973f),
        new(-219.715f,-65.904f,383.352f),new(-217.951f,-65.179f,376.332f),new(-217.956f,-66.062f,389.942f)];
    int mask=0;
    for(int n=0;n<5;n++)
    {
        int i=(index+n*(index%2==0?1:4))%5;
        feet=points[i];
        bool Pick(int delta=0)=>Send(rock,"interact",2,2001984+i,rows[i]+delta,scenes[i]);
        Need(!Pick(20) && Pick() && !Pick(),"crystal "+i);
        mask|=1<<i;
        Reload();
        var e=Entry(rock);
        Need(n==4?e.Seq==255 && e.Vars[1]==5:e.Seq==2 && e.Vars[3]==n+1 && e.Counters["crystalMask"]==mask &&
            !Pick(),"crystal persistence "+n);
    }
    feet=right;
    Need(!Report(rock) && !Trade(2000616) && !Trade(count:4) && !Trade(cancel:true) && Entry(rock).Vars[1]==5 &&
        Trade() && !Trade(),"trade five once");
    Reload();
    Need(Entry(rock).ReportTradeConfirmed==1006241 && Entry(rock).Vars[1]==0 && !Trade(),"no repeat trade");
    foreach(int id in index%4<2?new[]{rock,search}:new[]{search,rock})
    {
        feet=id==search?left:right;
        if(cat.Find(66335)!=null)
            Need(s.QuestAccept(Op(),66335,1006240).Reason=="prerequisite","join requires both reports");
        var before=s.GetInventorySnapshot(Op());
        Need(Report(id) && !Report(id),"village report "+id);
        Reload();
        CheckSavedReward(s,cat,id,before);
    }
    Need(new[]{69399,69400,search,rock}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"both reports");
    Console.WriteLine($"PASS Floating {job} Medrod, Ziz, search and five crystals");
}

QuestCatalog WilredCatalog(bool chain)
{
    if(chain) AmbushCatalog(true);
    string[] keys=["OF_QB58","OF_DUTY","OF_QB_PROMPT","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ",
        "OF_QUEST_EOBJ_SPAWN","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_VARS_SEED"];
    foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_QB58_NAMES","candidate");
    Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66318");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"wilred-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var (k,v) in keys.Select(k=>(k,"off")).Concat(new[]{("OF_QB58_NAMES","off"),("OF_QUEST_BATTLE","off"),
            ("OF_QUEST_VARS_COMPLETE","first"),("OF_QB_BIND","strict"),("OF_QB_WIRE","seq=early"),("OF_QB_WIRE","noenemies")}))
        {
            var old=Environment.GetEnvironmentVariable(k);
            Environment.SetEnvironmentVariable(k,v);
            Need(Read(k+v).Find(66318)==null,"unsafe QB58 "+k+"="+v);
            Environment.SetEnvironmentVariable(k,old);
        }
    var cat=Read("on");
    Need(plain.Find(66318)==null && cat.Find(66318) is {IsTrial:true} && cat.Battles.Served(66318),"QB58 trial");
    return cat;
}

void WilredRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66318,elder=1006215,desk=4251866,npc=1006230,site=4253834;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,27);
    var office=new System.Numerics.Vector3(-227.317f,26.168f,-352.97f);
    var feet=office;
    int zone=146;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine)
        {WilredTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Host();
    void Reload(){s=Reopen();bridge=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    bool Send(string op,int seq,int person,int place,int scene,bool cancel=false,int choice=-1,int qb=0,int second=2000973)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["seq"]=seq,["op"]=op,["npc"]=op=="interact"?0:person,
            ["eobj"]=op=="interact"?person:0,["instance"]=place,["scene"]=scene,["cancelled"]=cancel,["questBattleId"]=qb,["choice"]=choice,["result"]=1};
        if(op=="hand-over")
        {
            req["raw"]=new JsonArray(1);
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000974,["count"]=1},
                new JsonObject{["eventItemId"]=second,["count"]=1});
        }
        return (bool?)JsonSerializer.SerializeToNode(bridge.Handle(req))?["accepted"]==true;
    }
    int[] actors=[1006225,1007616,1007617,2001980,2001981];
    int[] rows=[4253205,4322405,4322409,4272326,4272327];
    System.Numerics.Vector3[] points=[new(-83.8252f,39.4024f,-333.684f),new(-98.7632f,26.161f,-341.3015f),
        new(-114.7645f,39.4834f,-339.6938f),new(-202.2278f,28.1428f,-318.5016f),new(-78.9349f,26.476f,-350.0878f)];
    bool Trade(int second=2000973,bool cancel=false)=>Send("hand-over",2,elder,desk,10,cancel,second:second);
    Need(!Send("accept",0,elder,desk,0,true) && Send("accept",0,elder,desk,0) && !Trade(),"investigation start");
    int mask=0;
    foreach(int n in Enumerable.Range(0,5).Select(j=>(index+j*(index%2==0?1:4))%5))
    {
        bool Visit(int delta=0,bool cancel=false)=>Send(n<3?"talk":"interact",1,actors[n],rows[n]+delta,n+2,cancel);
        feet=points[n];
        zone=145;
        Need(!Visit(),"wrong clue zone");
        zone=146;
        Need(!Visit(1) && !Visit(cancel:true) && Visit() && !Visit(),"distinct clue "+n);
        mask|=1<<n;
        Reload();
        var e=Entry();
        if(mask!=31)
        {
            Need(e.Seq==1 && e.Counters["wilredMask"]==mask && e.Vars[3]==
                (((mask&8)!=0?1:0)+((mask&16)!=0?16:0)) && !Visit(),"persisted clues "+mask);
        }
    }
    Need(Entry().Seq==2 && Entry().Vars[1]==17 && !Trade(),"two items required");
    feet=office;
    Need(!Trade(2000974) && !Trade(cancel:true) && Entry().Vars[1]==17 && Trade() && !Trade(),"both items once");
    Reload();
    Need(Entry().Seq==3 && Entry().Vars[1]==0,"evidence cleared");
    No(s.QuestBattleResult(Op(),id,58,true),"QB58 needs instance");
    feet=new(34.9148f,3.397f,-343.6931f);
    var launch=new TownLocation(zone,feet.X,feet.Y,feet.Z,0);
    var defs=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    if(resume!=null)
    {
        var inventory=s.GetInventorySnapshot(Op()).Slots;
        int currentLevel=s.GetQuestSnapshot(Op()).Level;
        var eligible=skills.NativeItems.Where(x=>x.Slot!=null && x.AllowedJobs.Contains(job) &&
            x.RequiredLevel<=currentLevel && inventory.Any(y=>y.ItemId==x.SourceItemId && y.Quantity>0));
        Console.Error.WriteLine($"QB58 gear {job} worn={string.Join(",",inventory.Where(x=>x.Container==InvContainers.Equipped).Select(x=>x.ItemId))} eligible={string.Join(",",eligible.Select(x=>x.SourceItemId).Distinct().Order())}");
    }
    int attempt=0;
    string[] probes=["missing-ally","missing-enemy","timeout","abandoned"];
    foreach(var result in probes.Concat(Enumerable.Repeat("fight",resume==null?1:3)))
    {
        if(result=="fight") attempt++;
        Func<string>? finish=null;
        var battle=new QuestBattleInstanceHost(defs,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,SourceTerritory=()=>zone,WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==306 && def.Cfc==353 && def.LevelSync==31 && def.HostTerritoryId==146 &&
                    def.QuestBattleId==58 && story.Enemies.Count==16 && story.Allies.Count==5 &&
                    story.ProtectedAllyLevelRow==4251863 && story.Allies.Any(a=>a.LevelId==4251863) && !comp &&
                    story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,5,5}),"Wilred arena");
                if(result=="missing-ally")
                    finish=StageWithEquipment(s,job,def,story with {Allies=story.Allies.Select(a=>a.LevelId==4251863?a with {Wave=2}:a).ToArray()},comp,launch,issueKit:resume==null);
                if(result=="missing-enemy")
                    finish=StageWithEquipment(s,job,def,story with {Enemies=story.Enemies.Select((e,n)=>n==0?e with {Y=10000}:e).ToArray()},comp,launch,issueKit:resume==null);
                if(result=="fight") finish=StageWithEquipment(s,job,def,story,comp,launch,issueKit:resume==null,attempt:attempt);
                return (null,new QuestBattleSpot(zone,launch.X,launch.Y,launch.Z,0));
            }
        };
        var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=battle};
        bridge.StationBattleCheck=station.BattleCheck;
        bridge.StationBattleEnter=station.BattleEnter;
        Need(!Send("talk",3,npc,site,13) && !Send("battle-check",3,npc,site,12,qb:58) &&
            !Send("battle-enter",3,npc,desk,13,qb:58) && !Send("battle-enter",3,npc,site,13,qb:57) &&
            Send("battle-check",3,npc,site,13,qb:58) && battle.TakePendingEnter()==null,"Wilred prompt");
        Need(Send("battle-enter",3,npc,site,13,qb:58) && battle.TakePendingEnter()!=null,"Wilred entry");
        var outcome=finish?.Invoke()??result;
        if(result.StartsWith("missing-")) Need(outcome=="lost","broken placement must not advance "+result);
        bool win=result=="fight" && outcome=="won";
        Need(result!="fight" || win || outcome is "lost" or "stalemate","QB58 unexpected outcome "+outcome+" "+job);
        var answer=battle.Result(outcome)!.Value;
        Need(answer.Quest.Count==(win?1:0) && answer.Quest.All(x=>x.Accepted) && battle.Result("won")==null,"single QB58 result");
        var ret=JsonSerializer.SerializeToNode(battle.Return())!;
        Need(battle.Return()==null && (int)ret["returnTerritory"]! ==zone && Math.Abs((double)ret["x"]!-launch.X)<.01,"Wilred return");
        Reload();
        Need(Entry().Seq==(win?255:3),"Wilred reload");
        if(win) break;
    }
    Need(Entry().Seq==255,"QB58 no victory after "+attempt+" attempts "+job);
    bool Report(int choice)=>Send("complete",255,elder,desk,22,choice:choice);
    Need(!Report(0),"remote report");
    feet=office;
    var priorReward=s.GetInventorySnapshot(Op());
    Need(!Report(-1) && Report(index%4) && !Report(index%4),"Wilred reward once");
    Reload();
    CheckSavedReward(s,cat,66318,priorReward,index%4);
    Need(!Report(0) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"Wilred durable completion");
    Yes(s.QuestAccept(Op(),66319,elder),"return after Wilred");
    Reload();
    No(s.QuestComplete(Op(),66319,elder,-1),"must return to Minfilia");
    Yes(s.QuestComplete(Op(),66319,1006688,-1),"Sands report");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(66319),"return persisted");
    Console.WriteLine($"PASS Wilred {job} QB58, retry, report");
}

QuestCatalog AmbushCatalog(bool chain)
{
    if(chain) BeaconCatalog(true);
    string[] flags=["OF_AMBUSH","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS","OF_SCENES_NEW",
        "OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var key in flags.Append("OF_QUEST_VARS_SEED")) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
    var prior=chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"";
    QuestCatalog Read(string label,string ids="66311,66314")
    {
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",prior+ids);
        return QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"ambush-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    }
    if(!chain)
    {
        void Disabled(QuestCatalog c,string label)=>Need(c.Find(66311)==null && c.Find(66314)==null,"ambush requires "+label);
        foreach(var key in flags.Append("OF_QUEST_VARS_SEED").Append("OF_QUEST_VARS_COMPLETE"))
        {
            var old=Environment.GetEnvironmentVariable(key);
            Environment.SetEnvironmentVariable(key,key=="OF_QUEST_VARS_COMPLETE"?"first":"off");
            Disabled(Read(key),key);
            Environment.SetEnvironmentVariable(key,old);
        }
        Disabled(Read("rescue","66311"),"pair");
        Disabled(Read("wilred","66314"),"pair");
    }
    var cat=Read("on");
    Need(plain.Find(66311)==null && plain.Find(66314)==null && cat.Find(66311) is {IsTrial:true} &&
        cat.Find(66314) is {IsTrial:true} && cat.Find(66312)!=null && cat.Find(66313)!=null,"two ambushes");
    return cat;
}

void AmbushRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const string actor="test-character";
    const int giver=1000332,desk=2366523,elder=1006215,table=4251866;
    int zone=153;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,27);
    if(resume==null) EquipTrialKit(s,job,27);
    var office=new System.Numerics.Vector3(207.782f,6.088f,-39.536f);
    var camp=new System.Numerics.Vector3(-227.317f,26.168f,-352.97f);
    var feet=office;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        AmbushTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        AmbushCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
        OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active(int id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    JsonNode? reward=null;
    bool Send(int id,string op,int seq,int npc,int site,int scene,int choice=-1,bool cancel=false,int count=1,int result=1)
    {
        var req=new JsonObject {["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["choice"]=choice,["cancelled"]=cancel,["result"]=result};
        if(op=="hand-over")
        {
            req["eventItem"]=2000614;
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000614,["count"]=count});
            req["raw"]=new JsonArray(result);
        }
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Accept(int id,int npc,int site)=>Send(id,"accept",0,npc,site,0);
    bool Report(int id,int npc,int site,int scene,int choice=-1,bool cancel=false)=>
        Send(id,"complete",255,npc,site,scene,choice,cancel);
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    void Fight(int id,int seq,int npc,int where,int scene,int name,int[] rows)
    {
        bool Talk(int delta=0,bool cancel=false)=>Send(id,"talk",seq,npc,where+delta,scene,cancel:cancel);
        bool Finish()=>Send(id,"talk",seq+1,npc,where,scene+1);
        var location=feet;
        Need(!Talk(1) && !Talk(cancel:true) && !Finish() && s.QuestFieldSpawns(Op()).Count==0,"contact required");
        No(s.QuestEventEnemyKill(Op(),id,rows[0],name),"premature ambush credit");
        Need(Talk() && !Talk() && !Finish() && Active(id).Seq==seq,"ambush begins once");
        Reload();
        var remaining=rows.ToHashSet();
        int mask=0;
        long tick=1;
        int seen=0;
        while(remaining.Count>0)
        {
            var target=(index%2==0?rows:rows.Reverse()).First(remaining.Contains);
            if(field==null)
            {
                field=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
                    skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                    area=>area==zone?Path.Combine(root,$"data/original-client/spawns/{zone}.json"):null)
                    {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
                    NonceSource=()=>"ambush-"+job+"-"+Op().Id};
                field.EnterAt(s.GetCharacter("test-owner",actor).Career,zone,feet,0,tick);
                host.RefreshSpawns();
                seen=0;
            }
            var state=Active(id);
            Need(state.Counters["ambushStarted"]==1 && state.Counters["ambushMask"]==mask && !Finish(),"ambush journal");
            var mobs=field.QuestMonsters(actor);
            Need(field.QuestSpawnIssues.Count==0 && mobs.Count==remaining.Count && mobs.All(m=>m.BNpcNameId==name &&
                QuestHost.TryEventIdentity(m.Id,out int q,out int stage,out int row) && q==id && stage==seq && remaining.Contains(row)),
                "survivor identity "+string.Join(",",field.QuestSpawnIssues));
            var mob=mobs.Single(m=>QuestHost.TryEventIdentity(m.Id,out _,out _,out var row) && row==target);
            foreach(var live in mobs)
            {
                Need(live.State!="Dead" && !host.OnEnemyDefeated(name,"ambient-"+live.Id).Any() &&
                    !host.OnEnemyDefeated(name,"live-"+live.Id,live.Id).Any(),"no ambient or live credit "+job+" "+live.State);
            }
            No(s.QuestEventEnemyKill(Op(),id,target,name),"no raw ambush kill");
            var career=s.GetCharacter("test-owner",actor).Career;
            bool killed=false;
            long end=tick+60*180;
            while(tick<end && !killed)
            {
                field.Tick(++tick);
                if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==mob.Id))
                    field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),tick,out _);
                foreach(var death in field.KillEvents.Skip(seen).ToArray())
                {
                    seen++;
                    if(!QuestHost.TryEventIdentity(death.MonsterId,out var qid,out var step,out var actual) ||
                        qid!=id || step!=seq) continue;
                    var key=death.MonsterId+"-"+death.Generation;
                    Need(remaining.Remove(actual) && host.OnEnemyDefeated(name,key,death.MonsterId).Count==1 &&
                        !host.OnEnemyDefeated(name,key,death.MonsterId).Any(),"one ambush death "+actual);
                    mask|=1<<Array.IndexOf(rows,actual);
                    Console.WriteLine($"Ambush credit {job} {actual} mask={mask}");
                    killed=true;
                }
            }
            Need(killed && field.QuestMonsters(actor).Count==remaining.Count &&
                Active(id).Seq==(remaining.Count==0?seq+1:seq),"field defeat "+target+" "+job);
            if(remaining.Count==0 || index%4<2)
            {
                field.Leave(actor,"ambush-reload",tick);
                field=null;
                Reload();
            }
        }
        feet=location;
        Need(!s.QuestFieldSpawns(Op()).Any() && !Talk() && Finish() && !Finish() && Active(id).Seq==255,"follow-up after ambush");
    }
    Need(Accept(66311,giver,desk),"rescue assignment");
    feet=new(193.542f,7.855f,-25.835f);
    Need(Send(66311,"talk",1,1006219,4255714,1),"Albreda");
    feet=office;
    Need(Send(66311,"talk",2,giver,desk,2),"missing friend");
    feet=new(352.5012f,-2.3455f,51.5903f);
    Fight(66311,3,1006679,4255747,3,2001,[4278416]);
    feet=office;
    Need(!Report(66311,giver,desk,5,3) && Report(66311,giver,desk,5,index%3) &&
        reward!["items"]!.AsArray().Any(x=>(int)x!["item"]! ==21800) && !Report(66311,giver,desk,5,0),"rescue reward");
    Need(Accept(66312,giver,desk) && Active(66312).Vars[1]==16,"letter issued");
    zone=146;
    feet=camp;
    bool Trade(int count=1)=>Send(66312,"hand-over",255,elder,table,2,count:count);
    Need(!Report(66312,elder,table,3) && !Trade(2) && Trade() && !Trade() &&
        !Report(66312,elder,table,3,cancel:true),"one letter");
    Reload();
    Need(Active(66312).ReportTradeConfirmed==elder && Active(66312).Vars[1]==0 && !Trade() &&
        Report(66312,elder,table,3) && (long?)reward?["gil"]==260,"delivery after reload");
    Need(Accept(66313,elder,table),"interviews");
    int[] sites=[4251884,4251887,4251956,4251957];
    System.Numerics.Vector3[] people=[new(-219.636f,26.208f,-337.779f),new(-207.167f,27.385f,-331.325f),
        new(-85.059f,26.223f,-348.483f),new(-77.721f,27.698f,-325.405f)];
    int n=0;
    foreach(char c in new[]{"0123","1230","2301","3012","3210","2103","1032","0321"}[index])
    {
        int i=c-'0';
        feet=people[i];
        bool Ask()=>Send(66313,"talk",1,1006221+i,sites[i],2+i);
        Need(Ask() && !Ask() && Active(66313).Seq==(++n==4?255:1),"interview "+i);
        if(n==2) Reload();
    }
    feet=camp;
    Need(Report(66313,elder,table,6,index%3),"interview report");
    feet=new(-225.953f,26.139f,-355.041f);
    Need(Accept(66314,1006226,4251868),"Wilred offer");
    feet=new(-194.7369f,19.02f,-557.8292f);
    Fight(66314,1,1006228,4253223,2,1984,[4279871,4279874]);
    feet=camp;
    var priorReward=s.GetInventorySnapshot(Op());
    Need(!Report(66314,elder,table,4,4) && Report(66314,elder,table,4,index%4) &&
        !Report(66314,elder,table,4,0),"Wilred reward");
    Reload();
    CheckSavedReward(s,cat,66314,priorReward,index%4);
    Need(new[]{66311,66312,66313,66314}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"ambush route persisted");
    Console.WriteLine($"PASS Ambush {job} reload={index%4<2} reverse={index%2==1}");
}

QuestCatalog BeaconCatalog(bool chain)
{
    if(chain) LetterCatalog(true);
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_SEED","1");
    string[] switches=["OF_BEACON","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
        "OF_QUEST_EVENT_ENEMIES","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var key in switches) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66292");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"beacon-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var key in switches)
        {
            Environment.SetEnvironmentVariable(key,"0");
            Need(Read(key).Find(66292)==null,"beacon requires "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    var cat=Read("on");
    Need(plain.Find(66292)==null && cat.Find(66292) is {IsTrial:true},"beacon trial");
    return cat;
}

void BeaconRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66292,giver=1006196,desk=4250571,obj=2001965,site=4269998;
    const string actor="test-character";
    int zone=145;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,25);
    if(resume==null) EquipTrialKit(s,job,25);
    var terrain=manorMaps.FieldMaps[zone].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"beacon floor missing {x},{y},{z}");
    var office=Ground(-63.951f,-20.296f,-5.112f);
    var target=Ground(313.4794f,23.1927f,-253.5662f);
    var enemy=Ground(321.976f,17.233f,-249.201f);
    var feet=office;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        BeaconTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        BeaconCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
        OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int where,int scene,int item=0,int result=1,bool cancel=false,int choice=-1)
    {
        var m=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=where,["scene"]=scene,["result"]=result,["cancelled"]=cancel,["choice"]=choice,
            ["eventItem"]=item,["eobj"]=op=="interact"?obj:0,["raw"]=new JsonArray(result)};
        if(op=="hand-over") m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=1});
        var reply=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=reply?["reward"];
        if ((bool?)reply?["accepted"]!=true) return false;
        Need((int?)reply?["questId"]==id && (string?)reply?["op"]==op,"beacon reply identity");
        if(op!="complete")
        {
            // The scene runner uses byte 1 and the trade receipt, including after relog.
            var e=reply?["entry"];
            var state=op switch { "accept"=>(1,16,0), "interact"=>(1,0,0),
                "hand-over"=>(255,0,giver), _=>throw new InvalidDataException(op) };
            Need(((int)e!["seq"]!,(int)e["vars"]![1]!,(int)e["reportTradeConfirmed"]!)==state,"beacon mirror "+op);
        }
        return true;
    }
    bool Apply(int item=2000604,int place=site,int result=1,bool cancel=false)=>Send("interact",1,0,place,2,item,result,cancel);
    bool Trade(int item=2000935,int result=1,bool cancel=false)=>Send("hand-over",255,giver,desk,4,item,result,cancel);
    bool Report(bool cancel=false,int choice=-1)=>Send("complete",255,giver,desk,5,cancel:cancel,choice:choice);
    Need(!Send("accept",0,giver,desk,0,cancel:true) && Send("accept",0,giver,desk,0),"beacon offer");
    Need(!Apply(),"remote ignition");
    Reload();
    Need(Active().Seq==1 && Active().Vars[1]==16,"fuel persisted");
    feet=target;
    zone=153;
    Need(!Apply(),"wrong zone");
    zone=145;
    Need(!Apply(2000935) && !Apply(place:4279981) && !Apply(result:0) && !Apply(cancel:true) &&
        Active().Counters["UI8BH"]==1 && s.QuestFieldSpawns(Op()).Count==0,"invalid use");
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==145?Path.Combine(root,"data/original-client/spawns/145.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"beacon-"+job+"-"+Op().Id};
    field=World();
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    Need(Apply() && !Apply() && Active().Vars[1]==0 && Active().Seq==1,"consume once");
    Need(field.QuestMonsters(actor).Count==1,"spawn on use");
    field.Leave(actor,"beacon-reload",tick);
    Reload();
    feet=enemy;
    field=World();
    career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0 && !Apply(),string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single();
    Need(QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row) &&
        (q,step,row,mob.BNpcNameId)==(id,1,4279981,1997),"enemy identity");
    No(s.QuestEventEnemyKill(Op(),id,row,1997),"direct kill");
    Need(!host.OnEnemyDefeated(1997,"ambient").Any() && !host.OnEnemyDefeated(1997,"wrong",mob.Id+"0").Any() &&
        !host.OnEnemyDefeated(1997,"live",mob.Id).Any() && !host.OnEnemyDefeated(34,"wrong-name",mob.Id).Any() && Active().Seq==1,"no unrelated kills");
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
            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    Need(killed && field.QuestMonsters(actor).Count==0 && Active().Seq==255 && Active().Vars[1]==16,"amulet drop "+job);
    field.Leave(actor,"finished",tick);
    field=null;
    Reload();
    Need(!Trade() && s.QuestFieldSpawns(Op()).Count==0,"no remote trade or respawn");
    feet=office;
    Need(!Report() && !Trade(2000604) && !Trade(result:0) && !Trade(cancel:true) && Active().Vars[1]==16,"keep amulet");
    Need(Trade() && !Trade(),"amulet consumed once");
    Reload();
    Need(Active().ReportTradeConfirmed==giver && Active().Vars[1]==0 && !Trade() && !Report(true) && !Report(choice:0),"trade persistence");
    Need(Report() && (long?)reward?["gil"]==1516 && !Report(),"reward once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"beacon completion");
    Console.WriteLine($"PASS beacon {job} field defeat tick={tick}, reload, trade and reward");
    DesertRun(job,cat,index,resume);
}

void DesertRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    var s=Reopen();
    int zone=145;
    var feet=new System.Numerics.Vector3(-63.951f,-20.296f,-5.112f);
    QuestHost Host(Reimagined.Server.FieldWorlds? field=null)=>new(s,_=>Op(),Console.WriteLine)
    {
        BeaconTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        AntelopeDeath=(monster,name,key)=>field?.KillEvents.Any(k=>k.TerritoryId==153 &&
            k.MonsterId==monster && k.BNpcNameId==name && key==monster+"-"+k.Generation)==true
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Entry(int id=66310)=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(int id,string op,int seq,int npc,int site,int scene,int choice=-1,int item=0,int count=1,bool cancel=false)
    {
        var req=new JsonObject {["type"]="quest-op",["op"]=op,["questId"]=id,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["choice"]=choice,["cancelled"]=cancel,["result"]=1};
        if(op=="hand-over")
        {
            req["eventItem"]=item;
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
            req["raw"]=new JsonArray(1);
        }
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Accept(int id,int npc,int site)=>Send(id,"accept",0,npc,site,0);
    bool Report(int id,int npc,int site,int scene,int choice=-1)=>Send(id,"complete",255,npc,site,scene,choice);
    Need(Accept(66293,1006196,4250571),"Little Ala Mhigo");
    zone=146;
    feet=new(-217.487f,26.23f,-361.237f);
    Need(Send(66293,"talk",1,1006211,4251636,2),"briefing");
    feet=new(-227.317f,26.168f,-352.97f);
    Need(Report(66293,1006215,4251866,3) && (long?)reward?["gil"]==1516,"Gundobald");
    var start=new System.Numerics.Vector3(-181.047f,28.186f,-402.018f);
    feet=start;
    Need(Accept(66297,1006217,4251812),"soldier supplies");
    System.Numerics.Vector3[] soldiers=[new(-186.126f,3.606f,-247.794f),new(-187.274f,9.14f,-133.227f),new(-174.121f,4.396f,-165.454f)];
    int delivered=0;
    foreach(char c in new[]{"012","021","102","120","201","210"}[index%6])
    {
        int i=c-'0';
        feet=soldiers[i];
        bool Deliver()=>Send(66297,"hand-over",1,1006702+i,4263950+i*7,2+i*2,item:2000607);
        Need(Deliver() && !Deliver() && Entry(66297).Seq==(++delivered==3?255:1),"soldier trade "+i);
        Reload();
    }
    feet=start;
    Need(Report(66297,1006217,4251812,8,index%3) && Accept(66298,1006217,4251812),"soil offer");
    zone=212;
    feet=new(39.315f,1.215f,.823f);
    Need(Report(66298,1006688,4259223,1,index%4),"soil report");
    if(resume==null) RouteLevel(s,job,26);
    Need(Accept(66299,1006688,4259223),"resistance offer");
    feet=new(9.7f,-3,-55.959f);
    Need(Send(66299,"talk",1,1007418,4309175,2),"resistance");
    zone=153;
    var albreda=new System.Numerics.Vector3(193.542f,7.855f,-25.835f);
    var office=new System.Numerics.Vector3(207.782f,6.088f,-39.536f);
    feet=albreda;
    Need(Report(66299,1006219,4255714,3),"Albreda");
    feet=office;
    Need(Accept(66301,1000332,2366523) && !Send(66301,"talk",2,1000327,2366517,2),"forest order");
    feet=albreda;
    Need(Send(66301,"talk",1,1006219,4255714,1),"first interview");
    feet=new(177.661f,8.926f,-42.999f);
    Need(Send(66301,"talk",2,1000327,2366517,2),"second interview");
    feet=office;
    Need(Report(66301,1000332,2366523,3),"forest spirits");
    if(resume==null) RouteLevel(s,job,27);
    if(resume==null) EquipTrialKit(s,job,27);
    Need(Accept(66310,1000332,2366523),"horns offer");
    for(int i=0;i<4;i++)
    {
        ForestFight(s,job,4,4,(field,where)=>{feet=where;return Host(field);},true,153,i);
        Reload();
        Need(Entry().Seq==(i==3?2:1) && Entry().Vars[1]==16*(i+1),"horn count "+i);
    }
    bool Trade(int seq,int npc,int place,int scene,int item,int count)=>Send(66310,"hand-over",seq,npc,place,scene,item:item,count:count);
    feet=office;
    Need(!Trade(2,1000332,2366523,2,2000612,1) && Trade(2,1000332,2366523,2,2000612,4),"four horns");
    Reload();
    Need(Entry().Seq==3 && Entry().Vars[1]==64 && Entry().ReportTradeConfirmed==0,"return four horns");
    feet=new(-165.911f,9.869f,-81.315f);
    Need(Trade(3,1000590,1146551,4,2000612,4),"Buscarron");
    Reload();
    Need(Entry().Seq==255 && Entry().Vars[1]==1 && Entry().ReportTradeConfirmed==0,"medicine only");
    feet=new(209.308f,6.104f,-39.911f);
    var priorReward=s.GetInventorySnapshot(Op());
    Need(!Report(66310,1006680,4255738,7,0) && !Trade(255,1006680,4255738,6,2000612,4) &&
        Trade(255,1006680,4255738,6,2000613,1),"single medicine");
    Reload();
    Need(Entry().Vars[1]==0 && Entry().ReportTradeConfirmed==1006680 &&
        Report(66310,1006680,4255738,7,index%4) && !Report(66310,1006680,4255738,7,index%4),"apothecary once");
    Reload();
    CheckSavedReward(s,cat,66310,priorReward,index%4);
    Need(new[]{66292,66293,66297,66298,66299,66301,66310}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"seven quest reload");
    Console.WriteLine($"PASS Desert {job} soldiers, antelopes, horns and apothecary");
}

QuestCatalog LetterCatalog(bool chain)
{
    if(chain) TotoCatalog(true);
    string[] gates=["OF_SYLPH_LETTER","OF_SCENES_NEW","OF_QUEST_EMOTE","OF_QUEST_VARS","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var k in gates.Concat(new[]{"OF_QUEST_VARS_SEED","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_RANGE"}))
        Environment.SetEnvironmentVariable(k,"1");
    var prior=chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"";
    QuestCatalog Read(string label,string ids="66280,66282")
    {
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",prior+ids);
        return QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
            Path.Combine(sandbox,"letter-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    }
    if(!chain)
    {
        void Disabled(QuestCatalog c,string label)=>Need(c.Find(66280)==null && c.Find(66282)==null,"letter needs "+label);
        foreach(var k in gates.Append("OF_QUEST_VARS_SEED"))
        {
            Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_SEED"?"off":"0");
            Disabled(Read(k),k);
            Environment.SetEnvironmentVariable(k,"1");
        }
        Disabled(Read("only80","66280"),"both 80");
        Disabled(Read("only82","66282"),"both 82");
    }
    var cat=Read("on");
    Need(plain.Find(66280)==null && plain.Find(66282)==null && cat.Find(66280) is {IsTrial:true} &&
        cat.Find(66282) is {IsTrial:true} && cat.Find(66283)!=null && cat.Find(66284)!=null,"letter and bridge");
    return cat;
}

void LetterRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int look=66280,home=66282,elder=1000580,desk=1146516,recipient=1000168,table=1141151;
    const int leader=1006688,room=4259223,bridge=1006196,post=4250571;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,24);
    int zone=152;
    var feet=new System.Numerics.Vector3(25.66f,-3.682f,209.979f);
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine){SylphLetterTrial=true,CurrentTerritory=()=>zone,TownPosition=()=>feet,FieldPosition=()=>zone is 132 or 212?null:feet};
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Entry(int id)=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(int id,string op,int seq,int npc,int site,int scene,bool cancel=false,int item=0,int count=1,int listener=0,int result=1)
    {
        var req=new JsonObject {["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["choice"]=-1,["listener"]=listener,["cancelled"]=cancel,["result"]=result};
        if(op=="hand-over")
        {
            req["eventItem"]=item;
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
            req["raw"]=new JsonArray(result);
        }
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Letter(int item=2000596,int count=1,int result=1)=>Send(look,"hand-over",255,recipient,table,7,item:item,count:count,result:result);
    bool Report(bool cancel=false)=>Send(look,"complete",255,recipient,table,8,cancel);
    bool Film(int movie=96,int marker=5020000,bool cancel=false)=>Send(home,"scene-finished",2,0,movie,3,cancel,listener:marker);
    Need(!Send(look,"accept",0,elder,desk,0,true) && Send(look,"accept",0,elder,desk,0),"letter offer");
    No(s.QuestAccept(Op(),home,recipient),"letter first");
    No(s.QuestEmote(Op(),look,elder,22),"look not a targeted emote");
    Need(host.OnEmote(22,null)==null,"remote lookout");
    var point=new System.Numerics.Vector3(190.58f,9.379f,187.755f);
    feet=point;
    zone=153;
    Need(host.OnEmote(22,null)==null,"wrong lookout zone");
    zone=152;
    feet.X+=1.1f;
    Need(host.OnEmote(22,null)==null,"outside lookout range");
    feet=point;
    Need(host.OnEmote(11,null)==null && Entry(look).Seq==1,"wrong gesture");
    Reload();
    Need(host.OnEmote(22,null)!=null && host.OnEmote(22,null)==null && Entry(look).Seq==255 &&
        Entry(look).Vars[1]==16,"lookout once and letter seeded");
    Reload();
    Need(!Letter(),"remote delivery");
    zone=132;
    feet=new(-75.481f,-.501f,-5.07f);
    Need(!Report() && !Letter(2000595) && !Letter(count:2) && !Letter(result:0) && Letter() &&
        !Letter() && !Report(true),"one letter before report");
    Reload();
    Need(!Letter() && Report() && (long?)reward?["gil"]==1201 && !Report(),"letter reward");
    Need(Send(home,"accept",0,recipient,table,0),"return offer");
    zone=212;
    Need(!host.OnSylphArrival() && !Film(),"meet Tataru first");
    zone=140;
    feet=new(-489.803f,21.489f,-381.96f);
    Need(!Send(home,"talk",1,1003785,3985699,2) && Send(home,"talk",1,1003785,3985698,2) &&
        !host.OnSylphArrival() && !Film(),"Tataru at Vesper Bay");
    var rooms=RoomWarpHost.Load(root,true);
    void Door(int row,long site)
    {
        var door=rooms.Records.Single(x=>x.WarpRow==row);
        var state=new RoomWarpState(zone,door.Position,false,false,false,false,false,s.GetQuestSnapshot(Op()).Completed.ToHashSet());
        var arrival=rooms.Resolve(state,row,door.InstanceId,manorMaps);
        Need(door.InstanceId==site && arrival.Ok && arrival.Record!.DestTerritory==212,"Sands door "+row+" "+arrival.Reason);
        zone=212;
        feet=door.Dest;
    }
    Door(131088,4148333);
    Need(!Film() && host.OnSylphArrival() && !Send(home,"complete",255,leader,room,4),"arrival before film");
    Reload();
    Need(!Film(240) && !Film(marker:5010000) && !Film(cancel:true) && Entry(home).Seq==2,"reject wrong and cancelled film");
    Need(Film() && !Film() && Entry(home).Seq==255,"scene 3 once");
    Reload();
    Door(131090,4146647);
    feet=new(39.315f,1.215f,.823f);
    Need(!Send(home,"complete",255,leader,room,4,true) && Send(home,"complete",255,leader,room,4) &&
        (long?)reward?["gil"]==1201 && (int?)reward?["items"]?[0]?["item"]==30362 &&
        (int?)reward?["items"]?[0]?["qty"]==33 && !Send(home,"complete",255,leader,room,4),"33 tickets once");
    Reload();
    Need(Send(66283,"accept",0,leader,room,0),"bridge work");
    zone=130;
    feet=new(-141.637f,4.1f,-114.663f);
    Need(Send(66283,"talk",1,1004576,4101490,1),"Swift");
    zone=145;
    var office=new System.Numerics.Vector3(-63.951f,-20.296f,-5.112f);
    feet=office;
    Need(Send(66283,"complete",255,bridge,post,2) && (long?)reward?["gil"]==1201 &&
        Send(66284,"accept",0,bridge,post,0),"merchant assignment");
    System.Numerics.Vector3[] shopsAt=[new(-29.332f,-10.5f,-7.525f),new(14.511f,-5.962f,7.458f),new(-90.929f,-29.46f,-58.846f)];
    int done=0;
    foreach(char c in new[]{"012","021","102","120","201","210"}[index%6])
    {
        int i=c-'0';
        feet=shopsAt[i];
        bool Talk()=>Send(66284,"talk",1,1006204+i,4250572+i,2+2*i);
        Need(Talk() && !Talk() && Entry(66284).Seq==(++done==3?255:1),"distinct merchants");
        Reload();
    }
    feet=office;
    Need(Send(66284,"complete",255,bridge,post,8),"bridge report");
    Reload();
    Need(new[]{look,home,66283,66284}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"letter route persisted");
    Console.WriteLine($"PASS Letter {job} lookout, letter, scene, tickets and three merchants");
}

QuestCatalog TotoCatalog(bool chain)
{
    Need(manorMaps.RegisterInstance(1039,"f1r1","Toto-Rak"),"Toto terrain");
    if(chain) PursuitCatalog(true);
    string[] gates=["OF_DUTY_TOTO_TRIAL","OF_DUTY","OF_DUTY_COMBAT","OF_SCENES_NEW"];
    foreach(var k in gates.Concat(new[]{"OF_QUEST_ALLOW_HANDOVER","OF_QUEST_REPORT_TRADE","OF_QUEST_VARS","OF_QUEST_VARS_SEED"}))
        Environment.SetEnvironmentVariable(k,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66050");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"toto-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var gate in gates)
        {
            Environment.SetEnvironmentVariable(gate,"0");
            Need(Read(gate).Find(66050)==null,"Toto needs "+gate);
            Environment.SetEnvironmentVariable(gate,"1");
        }
    var cat=Read("on");
    Need(plain.Find(66050)==null && cat.Find(66050) is {IsTrial:true} && cat.Find(66279)!=null,"Toto and gift");
    return cat;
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

void TotoRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66050,issuer=1000590,desk=1146551,contact=1000393,gate=1506869;
    const int cfc=1,territory=1039,nameId=444,placement=3446839,basisId=259;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,24);
    if(resume==null) EquipTrialKit(s,job,24);
    int zone=153;
    long tick=0;
    var office=new System.Numerics.Vector3(-165.911f,9.869f,-81.315f);
    var door=new System.Numerics.Vector3(-89.464f,3.305f,-168.898f);
    var feet=office;
    var duties=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,totoTrial:true);
    var sessionOps=new BridgeOperations();
    Operation SessionOp(string kind)=>sessionOps.Next(kind,"test-owner","test-character");
    DutyHost NewHost()=>new DutyHost(duties,s,SessionOp,Console.WriteLine,()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),(zone,(double)feet.X,(double)feet.Y,(double)feet.Z,1.5));
    });
    var host=NewHost();
    QuestHost Bridge()=>new QuestHost(s,SessionOp,Console.WriteLine){TotoTrial=true,TotoOutsideDuty=()=>host.Active==null,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Bridge();
    void Reload(){s=Reopen();bridge=Bridge();}
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    JsonNode Send(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=name,["cfc"]=cfc,["answer"]=answer,["kind"]="boss-down",["bnpcName"]=nameId},++tick))!;
    JsonNode? reward=null;
    bool Scene(string op,int seq,int npc,int site,int scene,int choice=-1,bool cancel=false,int listener=0,int quest=id,int count=1)
    {
        var req=new JsonObject {["type"]="quest-op",["op"]=op,["seq"]=seq,["questId"]=quest,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["choice"]=choice,["listener"]=listener,["cancelled"]=cancel,["result"]=1};
        if(op=="hand-over")
        {
            req["eventItem"]=2000595;
            req["items"]=new JsonArray(new JsonObject{["eventItemId"]=2000595,["count"]=count});
            req["raw"]=new JsonArray(1);
        }
        var reply=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Returned(int listener=5020000,int arena=territory,bool cancel=false)=>Scene("scene-finished",3,0,arena,4,cancel:cancel,listener:listener);
    bool Report(int choice=0,bool cancel=false)=>Scene("complete",255,issuer,desk,5,choice,cancel);
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(bridge.OnDutyAward(cfc,host.Active))!["accepted"]!;
    Need(!Scene("accept",0,issuer,desk,0,cancel:true) && Scene("accept",0,issuer,desk,0),"Toto offer");
    Need((string?)Send("register")["reason"]=="duty-locked" && !Scene("talk",1,contact,gate,2),"briefing required");
    feet=door;
    Need(!Scene("talk",1,contact,gate+1,2) && Scene("talk",1,contact,gate,2) &&
        !Returned() && Seq()==2,"Toto briefing");
    Need(!Credit() && !(bool)JsonSerializer.SerializeToNode(bridge.Handle(new JsonObject
        {["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=cfc}))!["accepted"]!,"no direct clear");
    Need((string?)Send("register")["action"]=="ready" && (bool)Send("commence","withdraw")["accepted"]! &&
        host.Active==null && Seq()==2,"withdraw");
    void Enter()
    {
        Need((string?)Send("register")["action"]=="ready","Toto ready");
        var entered=Send("commence");
        zone=territory;
        Need((int)entered["territory"]! ==territory && entered["party"]!.AsArray().Count==4 && !Credit(),"Toto start");
    }
    Enter();
    Need((int)Send("abandon")["returnTerritory"]! ==153 && Seq()==2,"Toto abandon");
    zone=153;
    Enter();
    Need(!(bool)Send("event")["accepted"]! &&
        host.OnInstanceDefeat(territory,nameId,true,++tick,placement,basisId)==null &&
        host.OnInstanceDefeat(1037,nameId,false,++tick,placement,basisId)==null &&
        host.OnInstanceDefeat(territory,nameId,false,++tick,placement+1,basisId)==null &&
        host.OnInstanceDefeat(territory,nameId,false,++tick,placement,basisId+1)==null &&
        host.Active!.BossDown(nameId)!=null && !Credit() && Seq()==2,"reject unverified Toto final");
    FightTrial(s,job,host.Active!,cfc,[],(site,name,basis)=>{
        Need(site==placement && name==nameId && basis==basisId,"Toto exact final");
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(territory,name,false,++tick,site,basis));
        Need((string?)award?["action"]=="award" && Credit() && !Credit() && Seq()==3,"Toto award once");
    });
    Need(!Returned() && !Report(),"no return from inside");
    zone=153;
    Need(!Returned(),"exit first");
    zone=territory;
    if(index==7)
    {
        // Simulate a disconnect after the persisted clear but before a leave request.
        Reload();
        sessionOps=new BridgeOperations();
        host=NewHost();
        zone=153;
        Need(!Returned(),"no unrecorded return");
        bridge.OnTotoLogin(s.GetCharacter("test-owner","test-character").Career.ClientQuests?.Active.GetValueOrDefault(id));
        zone=territory;
    }
    else
    {
        Need((int)Send("leave")["returnTerritory"]! ==153 && host.Active==null && !Credit(),"Toto exit");
        if(index%2==0) Reload();
    }
    Need(!Returned(),"wrong zone");
    zone=153;
    Need(!Returned(0) && !Returned(arena:1040) && !Returned(cancel:true) && !Report() &&
        Returned() && !Returned() && Seq()==255,"Toto scene once");
    Reload();
    No(s.QuestAccept(Op(),66279,issuer),"gift after report");
    Need(!Report(),"remote Toto report");
    feet=office;
    int choice=index%4;
    var beforeToto=s.GetInventorySnapshot(Op());
    int[] armor=[3057,3060,3062,5825],boots=[3804,3802,3806,5825];
    Need(!Report(4) && !Report(choice,true) && Report(choice) && (long?)reward?["gil"]==3032 &&
        (int?)reward?["items"]?[0]?["item"]==armor[choice] && !Report(),"Toto reward once");
    Reload();
    CheckSavedReward(s,cat,id,beforeToto,choice);
    Need(Scene("accept",0,issuer,desk,0,quest:66279),"gift offer");
    zone=152;
    feet=new(21.469f,-4.562f,221.79f);
    bool Gift()=>Scene("complete",255,1000576,1146512,3,choice,quest:66279);
    bool Trade(int count=1)=>Scene("hand-over",255,1000576,1146512,2,quest:66279,count:count);
    Need(!Gift() && !Trade(2) && Trade() && !Trade() &&
        !Scene("complete",255,1000576,1146512,3,choice,cancel:true,quest:66279),"gift trade");
    Reload();
    var beforeGift=s.GetInventorySnapshot(Op());
    Need(!Trade() && Gift() && (long?)reward?["gil"]==1201 && (int?)reward?["items"]?[0]?["item"]==boots[choice] && !Gift(),"gift reward once");
    Reload();
    Need(new[]{66050,66279}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"Toto and gift persisted");
    CheckSavedReward(s,cat,66279,beforeGift,choice);
    Console.WriteLine($"PASS Toto {job} final, return, scene, report, gift");
}

QuestCatalog PursuitCatalog(bool chain)
{
    if(chain) SurveyCatalog(true);
    foreach(var key in new[]{"OF_QB13","OF_DUTY","OF_QB_PROMPT","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EVENT_ENEMIES","OF_QUEST_VARS_SEED"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"69398");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"pursuit-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var (k,v) in new[]{("OF_QB13","0"),("OF_QUEST_EVENT_ENEMIES","0"),("OF_DUTY","0"),("OF_QB_PROMPT","0"),
            ("OF_SCENES_NEW","0"),("OF_QUEST_BATTLE","off"),("OF_QB_BIND","strict"),("OF_QB_WIRE","seq=early"),("OF_QB_WIRE","noenemies")})
        {
            var old=Environment.GetEnvironmentVariable(k);
            Environment.SetEnvironmentVariable(k,v);
            Need(Read(k+v).Find(69398)==null,"unsafe QB13 "+k+"="+v);
            Environment.SetEnvironmentVariable(k,old);
        }
    var cat=Read("on");
    Need(plain.Find(69398)==null && cat.Find(69398) is {IsTrial:true} && cat.Battles.Served(69398),"Pursuit trial");
    return cat;
}

void PursuitRun(string job,QuestCatalog cat,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=69398,giver=1000590,desk=1146551,guardNpc=1006201,spot=4250811,child=1006203,site=4250774;
    const string actor="test-character";
    int zone=153;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,23);
    if(resume==null) EquipTrialKit(s,job,23);
    var terrain=manorMaps.FieldMaps[zone].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"pursuit floor missing {x},{y},{z}");
    var office=Ground(-165.911f,9.869f,-81.315f);
    var feet=office;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        PursuitTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        PursuitCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
        OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]
    };
    var bridge=Host();
    void Reload(){s=Reopen();bridge=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    int Seq()=>Entry().Seq;
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int placement,int scene,bool cancel=false,int battle=0)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["seq"]=seq,["op"]=op,["npc"]=npc,
            ["instance"]=placement,["scene"]=scene,["cancelled"]=cancel,["questBattleId"]=battle,["choice"]=-1,["result"]=1};
        var reply=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Report(bool cancel=false)=>Send("complete",255,giver,desk,11,cancel);
    bool Sight()=>Send("talk",1,1006199,4250806,2);
    bool Call(int where=spot,bool cancel=false)=>Send("talk",2,guardNpc,where,3,cancel);
    bool Continue()=>Send("talk",3,guardNpc,spot,6);
    Need(!Send("accept",0,giver,desk,0,true) && Send("accept",0,giver,desk,0) && !Sight(),"pursuit accept");
    feet=Ground(-141.7101f,6.568f,-23.1727f);
    zone=152;
    Need(!Sight(),"wrong zone");
    zone=153;
    Need(Sight() && !Sight() && !Call(),"first sight");
    feet=Ground(-65.4647f,4.3281f,-27.2212f);
    Need(!Call(site) && !Call(cancel:true) && Call() && !Call() && Seq()==2,"single challenge");
    Reload();
    Need(Entry().Counters["pursuitStarted"]==1 && !Continue() && !Call(),"guard survives reload");
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==153?Path.Combine(root,"data/original-client/spawns/153.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"pursuit-"+job+"-"+Op().Id};
    field=World();
    feet=Ground(-69.358f,3.838f,-34.245f);
    var career=s.GetCharacter("test-owner",actor).Career;
    long tick=1;
    field.EnterAt(career,zone,feet,0,tick);
    bridge.RefreshSpawns();
    var mob=field.QuestMonsters(actor).Single();
    Need(field.QuestSpawnIssues.Count==0 && mob.BNpcNameId==59 && QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row)
        && q==id && step==2 && row==4293402,"guard identity");
    No(s.QuestEventEnemyKill(Op(),id,4293402,59),"raw pursuit kill");
    Need(!bridge.OnEnemyDefeated(59,"ambient").Any() && !bridge.OnEnemyDefeated(59,"live",mob.Id).Any(),"guard still alive");
    bool killed=false;
    int deathIndex=0;
    while(tick<60*180 && !killed)
    {
        field.Tick(++tick);
        if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==mob.Id))
            field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),tick,out _);
        foreach(var death in field.KillEvents.Skip(deathIndex).ToArray())
        {
            deathIndex++;
            if(death.MonsterId!=mob.Id) continue;
            var key=death.MonsterId+"-"+death.Generation;
            Need(bridge.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !bridge.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    field.Leave(actor,"pursuit-reload",tick);
    field=null;
    Reload();
    Need(killed && Seq()==3 && !s.QuestFieldSpawns(Op()).Any(),"guard defeat "+job);
    feet=Ground(-65.4647f,4.3281f,-27.2212f);
    Need(!Send("battle-enter",3,guardNpc,spot,8,battle:13) && Continue() && !Continue(),"interview after guard");
    Reload();
    Need(Seq()==4,"pursuit checkpoint");
    No(s.QuestBattleResult(Op(),id,13,true),"instance victory required");
    feet=Ground(32.7084f,10.6927f,-12.983f);
    var launch=new TownLocation(zone,feet.X,feet.Y,feet.Z,0);
    var defs=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    foreach(var result in new[]{"lost","timeout","abandoned","fight"})
    {
        Func<string>? finish=null;
        var battle=new QuestBattleInstanceHost(defs,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,SourceTerritory=()=>zone,WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==232 && def.Cfc==311 && def.LevelSync==27 && def.HostTerritoryId==153 &&
                    def.QuestBattleId==13 && story.Enemies.Count==8 && story.Allies.Count==5 &&
                    story.Allies.Select(a=>a.LevelId).Order().SequenceEqual(new long[]{4293097,4293098,4293125,4293126,4293127}) &&
                    story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{4,4}),"pursuit arena");
                if(result=="fight") finish=StageWithEquipment(s,job,def,story,comp,launch,issueKit:resume==null);
                return (null,new QuestBattleSpot(zone,launch.X,launch.Y,launch.Z,0));
            }
        };
        var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=battle};
        bridge.StationBattleCheck=station.BattleCheck;
        bridge.StationBattleEnter=station.BattleEnter;
        Need(!Send("talk",4,child,site,8) && !Send("battle-check",4,child,site,3,battle:13) &&
            !Send("battle-enter",4,child,desk,8,battle:13) && !Send("battle-enter",4,child,site,8,battle:14) &&
            Send("battle-check",4,child,site,8,battle:13) && battle.TakePendingEnter()==null,"Pursuit prompt");
        Need(Send("battle-enter",4,child,site,8,battle:13) && battle.TakePendingEnter()!=null,"Pursuit entry");
        bool win=result=="fight";
        var outcome=win?finish!():result;
        Need(!win || outcome=="won","QB13 outcome "+outcome+" "+job);
        var answer=battle.Result(outcome)!.Value;
        Need(answer.Quest.Count==(win?1:0) && answer.Quest.All(x=>x.Accepted) && battle.Result("won")==null,"single QB13 result");
        var ret=JsonSerializer.SerializeToNode(battle.Return())!;
        Need(battle.Return()==null && (int)ret["returnTerritory"]! ==zone && Math.Abs((double)ret["x"]!-launch.X)<.01,"pursuit return");
        Reload();
        Need(Seq()==(win?255:4),"Pursuit reload");
    }
    Need(!Report(),"remote pursuit report");
    feet=office;
    var beforePursuit=s.GetInventorySnapshot(Op());
    Need(!Report(true) && Report() && (long?)reward?["gil"]==238 && !Report(),"pursuit reward once");
    Reload();
    Need(!Report() && !Send("accept",0,giver,desk,0),"pursuit durable completion");
    CheckSavedReward(s,cat,id,beforePursuit);
}

QuestCatalog SurveyCatalog(bool chain)
{
    if(chain) WineCatalog(true);
    string[] gates=["OF_SURVEY","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES"];
    foreach(var gate in gates) Environment.SetEnvironmentVariable(gate,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66274");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"survey-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var gate in gates)
        {
            Environment.SetEnvironmentVariable(gate,"off");
            Need(Read(gate).Find(66274)==null,"survey requires "+gate);
            Environment.SetEnvironmentVariable(gate,"1");
        }
    var cat=Read("on");
    Need(plain.Find(66274)==null && cat.Find(66274) is {IsTrial:true},"survey trial");
    return cat;
}

void SurveyRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66274,giver=1000590,desk=1146551;
    const string actor="test-character";
    int zone=153;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,23);
    if(resume==null) EquipTrialKit(s,job,23);
    var terrain=manorMaps.FieldMaps[zone].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"survey floor missing {x},{y},{z}");
    var office=Ground(-165.911f,9.869f,-81.315f);
    var sites=new[]{Ground(-142.779f,14.47f,-130.114f),Ground(63.554f,13.489f,-32.334f),
        Ground(-83.329f,7.133f,-21.561f),Ground(18.723f,7.641f,-43.137f),Ground(-116.411f,11.038f,-84.978f)};
    var positions=new[]{Ground(-142.897f,12.557f,-135.642f),Ground(59.03f,13.049f,-30.984f),Ground(64.878f,13.533f,-24.776f)};
    var feet=office;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        SurveyTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        SurveyCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
        OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    int[] scenes=[3,5,6,10,11];
    JsonNode? reward=null;
    bool Send(string op,int i=0,int delta=0,bool cancel=false,int choice=-1,int result=1)
    {
        bool find=op=="interact",accept=op=="accept";
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=find?1:accept?0:255,
            ["npc"]=find?0:giver,["instance"]=find?4268899+i+delta:desk,["eobj"]=find?2001949+i:0,
            ["scene"]=find?scenes[i]:accept?0:12,["choice"]=choice,["result"]=result,["cancelled"]=cancel};
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        if(accept && !cancel && (bool?)reply?["accepted"]==true)
        {
            var counters=reply?["entry"]?["counters"];
            Need((int?)counters?["surveyMask"]==0 && (int?)counters?["surveyKills"]==0,"initial survey masks");
        }
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    Need(!Send("accept",cancel:true) && Send("accept") && !Send("interact"),"survey start");
    feet=sites[0];
    zone=152;
    Need(!Send("interact"),"wrong survey zone");
    zone=153;
    int mask=0,kills=0;
    var remaining=new HashSet<int>();
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==153?Path.Combine(root,"data/original-client/spawns/153.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"survey-"+job+"-"+Op().Id};
    string route=new[]{"01234567","17065234","23405176","10576243","41607253","30512674","20517634","10236745"}[index];
    foreach(char c in route)
    {
        int action=c-'0';
        if(action<5)
        {
            feet=sites[action];
            Need(!Send("interact",action,1) && !Send("interact",action,cancel:true) &&
                !Send("interact",action,result:0) && Send("interact",action),"survey object "+action);
            mask|=1<<action;
            if(action==0) remaining.Add(forestIds[0]);
            if(action==1){remaining.Add(forestIds[1]);remaining.Add(forestIds[2]);}
            Reload();
            Need(!Send("interact",action),"survey double use");
        }
        else
        {
            int i=action-5;
            field=World();
            feet=positions[i];
            var career=s.GetCharacter("test-owner",actor).Career;
            long tick=1;
            field.EnterAt(career,zone,feet,0,tick);
            host.RefreshSpawns();
            var mobs=field.QuestMonsters(actor);
            Need(mobs.Count==remaining.Count && field.QuestSpawnIssues.Count==0,"survey spawns "+string.Join(",",field.QuestSpawnIssues));
            foreach(var m in mobs)
                Need(QuestHost.TryEventIdentity(m.Id,out var q,out var step,out var row) && q==id && step==1 &&
                    remaining.Contains(row) && forestIds[Array.IndexOf(forestNames,m.BNpcNameId)]==row,"survey survivors");
            var mob=mobs.Single(m=>m.BNpcNameId==forestNames[i]);
            No(s.QuestEventEnemyKill(Op(),id,forestIds[i],forestNames[i]),"raw survey kill");
            Need(!host.OnEnemyDefeated(forestNames[i],"ambient").Any() && !host.OnEnemyDefeated(forestNames[i],"live",mob.Id).Any(),"no unconfirmed deaths");
            bool killed=false;
            int deathIndex=0;
            while(tick<60*180 && !killed)
            {
                field.Tick(++tick);
                if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==mob.Id))
                    field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),tick,out _);
                foreach(var death in field.KillEvents.Skip(deathIndex).ToArray())
                {
                    deathIndex++;
                    if(death.MonsterId!=mob.Id) continue;
                    var key=death.MonsterId+"-"+death.Generation;
                    Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                        !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
                    killed=true;
                }
            }
            field.Leave(actor,"survey-reload",tick);
            field=null;
            Reload();
            remaining.Remove(forestIds[i]);
            Need(killed,"survey defeat "+job+"/"+i);
            kills|=1<<i;
        }
        int seen=(mask&28)|(kills&1)|((kills&6)==6?2:0);
        var e=Active();
        Need(s.QuestFieldSpawns(Op()).Count==remaining.Count,"survey pending "+c);
        if(seen==31)
            Need(e.Seq==255 && e.Vars[0]==0 && e.Vars[1]==0,"survey done");
        else
        {
            int count=System.Numerics.BitOperations.PopCount((uint)seen);
            Need(e.Seq==1 && e.Counters.GetValueOrDefault("surveyMask")==mask &&
                e.Counters.GetValueOrDefault("surveyKills")==kills && e.Vars[0]==count*16+((seen>>2)&1) &&
                e.Vars[1]==((seen>>3)&1)*16+(seen>>4),"survey state "+job+"/"+c);
            No(s.QuestComplete(Op(),id,giver,0),"survey incomplete");
        }
    }
    int choice=index%4;
    var beforeSurvey=s.GetInventorySnapshot(Op());
    int[] rewards=[3347,3345,3343,5825];
    feet=office;
    Need(!Send("complete",choice:4) && !Send("complete",choice:choice,cancel:true) &&
        Send("complete",choice:choice) && (int?)reward?["items"]?[0]?["item"]==rewards[choice] &&
        !Send("complete",choice:choice),"survey report once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"survey persisted");
    CheckSavedReward(s,cat,id,beforeSurvey,choice);
    Console.WriteLine($"PASS survey {job} {route} five sites, three deaths, reward {rewards[choice]}");
}

QuestCatalog WineCatalog(bool chain)
{
    string[] keys=["OF_WINE","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
    var cat=chain?KeepsakeCatalog(true):QuestCatalog.Load(original);
    if(!chain)
    {
        var rules=new QuestRules(cat);
        foreach(var key in keys.Skip(1))
        {
            Environment.SetEnvironmentVariable(key,"off");
            Need(rules.AcceptBlock(new ClientQuestLog{Completed=[69396]},cat.Find(69397)!,"PGL",23,1)!=null,"unsafe wine "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    }
    return cat;
}

void WineRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int wine=69397,friend=66273,trader=1006193,shop=4250526,keeper=1000590,desk=1146551;
    int zone=139,id=wine;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,23);
    if(resume==null) EquipTrialKit(s,job,23);
    var shopPos=Reimagined.Server.FieldTerritory.Stand(manorMaps.FieldMaps[139].Collision,new(-334.035f,-.801f,148.943f),1.5f,5f)
        ?? throw new InvalidDataException("wine floor");
    var bar=Reimagined.Server.FieldTerritory.Stand(manorMaps.FieldMaps[153].Collision,new(-165.911f,9.869f,-81.315f),1.5f,5f)
        ?? throw new InvalidDataException("wine counter");
    var feet=shopPos;
    QuestHost Host(Reimagined.Server.FieldWorlds? field=null)=>new(s,_=>Op(),Console.WriteLine)
    {
        CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        WineDeath=(monster,name,key)=>field?.KillEvents.Any(k=>k.TerritoryId==139 &&
            k.MonsterId==monster && k.BNpcNameId==name && key==monster+"-"+k.Generation)==true
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    void Check(int seq,int count,int paid=0)
    {
        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need((e.Seq,e.Vars[1],e.ReportTradeConfirmed)==(seq,count*16,paid),$"wine {job} {id}: {e.Seq}/{e.Vars[1]}/{e.ReportTradeConfirmed} expected {seq}/{count*16}/{paid}");
    }
    JsonNode? reward=null;
    bool Send(string op,int item=0,int qty=1,int choice=-1,bool cancel=false,int scene=-1,int result=1)
    {
        bool start=op=="accept",trade=op=="hand-over",counter=id==friend&&!start;
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=start?0:255,
            ["npc"]=counter?keeper:trader,["instance"]=counter?desk:shop,["eventItem"]=item,
            ["scene"]=scene>=0?scene:start?0:trade?2:3,["choice"]=choice,["cancelled"]=cancel,
            ["result"]=result,["raw"]=new JsonArray(result)};
        if(trade) req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=qty});
        var reply=JsonSerializer.SerializeToNode(host.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Trade(int n,int item=2003009,bool cancel=false)=>Send("hand-over",item,n,cancel:cancel);
    bool Reward(int choice=-1,bool cancel=false)=>Send("complete",choice:choice,cancel:cancel);
    Need(!Send("accept",cancel:true) && Send("accept") && !Send("accept") && !Trade(3),"wine offer");
    No(s.QuestAccept(Op(),friend,trader),"wine first");
    Reload();
    Check(1,0);
    Need(!s.QuestKill(Op(),28).Any(e=>e.Quest==id) && !host.OnEnemyDefeated(28,"ambient").Any(),"no fabricated kills");
    for(int i=0;i<3;i++)
    {
        ForestFight(s,job,28,28,(field,pos)=>{feet=pos;return Host(field);},true,139,index+i);
        Reload();
        Check(i==2?255:1,i+1);
        Need(!Trade(3),"no field delivery");
    }
    feet=shopPos;
    Need(!Reward() && !Trade(1) && !Trade(4) && !Trade(3,2000594) && !Trade(3,cancel:true) &&
        !Send("hand-over",2003009,3,result:0),"only three whiskers");
    Check(255,3);
    Need(Trade(3) && !Trade(3),"three whiskers once");
    Reload();
    Check(255,0,trader);
    int Prize(int item)=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==item).Sum(x=>x.Quantity);
    int priorBox=Prize(31330);
    Need(!Reward(0) && !Reward(cancel:true) && Reward() && (int?)reward?["items"]?[0]?["item"]==31330 &&
        (int?)reward?["items"]?[0]?["qty"]==1 && !Reward(),"one coffer");
    id=friend;
    Reload();
    Need(Send("accept") && !Trade(1,2000594),"friendship offer");
    Reload();
    Check(255,1);
    feet=bar;
    Need(!Trade(1,2000594),"wrong territory");
    zone=153;
    int option=index%4;
    Need(!Reward(option) && !Trade(1) && !Trade(2,2000594) && !Trade(1,2000594,true),"one wine needed");
    Check(255,1);
    Need(Trade(1,2000594) && !Trade(1,2000594),"one wine delivered");
    Reload();
    Check(255,0,keeper);
    Need(!Reward() && !Reward(4) && !Reward(option,true),"reopen choice");
    Reload();
    Check(255,0,keeper);
    int[] awards=[3574,3570,3572,5824];
    int priorPrize=Prize(awards[option]);
    Need(Reward(option) && (int?)reward?["items"]?[0]?["item"]==awards[option] &&
        (int?)reward?["items"]?[0]?["qty"]==(option==3?2:1) && !Reward(option),"friendship reward");
    Reload();
    Need(new[]{wine,friend}.All(q=>s.GetQuestSnapshot(Op()).Completed.Contains(q)),"wine persistence");
    Need(Prize(31330)==priorBox+1 && Prize(awards[option])==priorPrize+(option==3?2:1),"wine saved payouts");
    Console.WriteLine($"PASS wine {job} three coeurls, coffer and friendship reward {awards[option]}");
}

QuestCatalog KeepsakeCatalog(bool chain)
{
    string[] keys=["OF_KEEPSAKE","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var key in keys) Environment.SetEnvironmentVariable(key,"1");
    var cat=chain?TavernCatalog(true):QuestCatalog.Load(original);
    if(!chain)
    {
        var rules=new QuestRules(cat);
        foreach(var key in keys.Skip(1))
        {
            Environment.SetEnvironmentVariable(key,"off");
            Need(rules.AcceptBlock(new ClientQuestLog{Completed=[69395]},cat.Find(69396)!,"PGL",23,1)!=null,"unsafe keepsake "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    }
    return cat;
}

void KeepsakeRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=69396,egg=2003007,ring=2003008;
    int zone=153;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,23);
    int[] zones=[153,129,129,129,138,139],npcs=[1000590,1003272,1001208,1007721,1003393,1006193],
        sites=[1146551,4069594,2073887,4489524,4147201,4250526],seqs=[0,1,2,3,4,255],scenes=[0,2,3,5,6,8];
    System.Numerics.Vector3[] points=[new(-165.911f,9.869f,-81.315f),new(-262.928f,16.159f,51.408f),
        new(-228.168f,15.976f,50.645f),new(-191.341f,1f,212.976f),new(305.481f,-36.342f,351.786f),new(-334.035f,-.801f,148.943f)];
    var feet=points[0];
    void Approach(int i)
    {
        zone=zones[i];
        feet=Reimagined.Server.FieldTerritory.Stand(manorMaps.Map(zone)!.Collision,points[i],1.5f,5f)
            ?? throw new InvalidDataException("keepsake floor "+sites[i]);
    }
    QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Host();
    void Reload(){s=Reopen();bridge=Host();}
    void Check(int seq,int vars,int paid=0)
    {
        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need((e.Seq,e.Vars[1],e.ReportTradeConfirmed)==(seq,vars,paid),$"keepsake {job}: {e.Seq}/{e.Vars[1]}/{e.ReportTradeConfirmed} expected {seq}/{vars}/{paid}");
    }
    JsonNode? reward=null;
    bool Send(int i,string op,int item=0,int count=1,bool cancel=false,int choice=-1,int scene=-1,int result=1,int place=0)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["seq"]=seqs[i],["op"]=op,["npc"]=npcs[i],
            ["instance"]=place==0?sites[i]:place,["scene"]=scene<0?scenes[i]:scene,["cancelled"]=cancel,["eventItem"]=item,
            ["choice"]=choice,["result"]=result,["raw"]=new JsonArray(result)};
        if(op=="hand-over") req["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
        var reply=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Report(int choice,bool cancel=false)=>Send(5,"complete",choice:choice,cancel:cancel,scene:9);
    Approach(0);
    Need(!Send(0,"accept",cancel:true) && Send(0,"accept") && !Send(0,"accept"),"keepsake offer");
    Reload();
    Check(1,1);
    Need(!Send(1,"talk"),"remote market");
    Approach(1);
    Need(!Send(1,"talk",place:sites[2]) && Send(1,"talk") && !Send(1,"talk"),"market receives egg");
    Reload();
    Check(2,17);
    Approach(2);
    Need(!Send(2,"talk") && !Send(2,"hand-over",4772) && !Send(2,"hand-over",ring) &&
        !Send(2,"hand-over",egg,count:2) && !Send(2,"hand-over",egg,cancel:true) &&
        !Send(2,"hand-over",egg,result:0),"wrong egg or cancelled");
    Reload();
    Check(2,17);
    Need(Send(2,"hand-over",egg) && !Send(2,"hand-over",egg),"only egg delivered");
    Reload();
    Check(3,16);
    Approach(3);
    Need(Send(3,"talk") && !Send(3,"talk",scene:7),"no repeat at docks");
    Reload();
    Check(4,16);
    Approach(4);
    Need(!Send(4,"talk",scene:7) && Send(4,"talk"),"Aleport scene 6");
    Reload();
    Check(255,16);
    Approach(5);
    int option=index%4;
    Need(!Report(option) && !Send(5,"hand-over",egg) && !Send(5,"hand-over",ring,count:2) &&
        !Send(5,"hand-over",ring,cancel:true),"keep earring");
    Reload();
    Check(255,16);
    Need(Send(5,"hand-over",ring) && !Send(5,"hand-over",ring),"one earring");
    Reload();
    Check(255,0,npcs[5]);
    Need(!Report(4) && !Report(-1) && !Report(option,true),"no early reward");
    Reload();
    Check(255,0,npcs[5]);
    int[] awards=[27653,2725,2719,5825];
    int Prize()=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==awards[option]).Sum(x=>x.Quantity);
    int priorPrize=Prize();
    Need(Report(option) && (int?)reward?["items"]?[0]?["item"]==awards[option] &&
        (int?)reward?["items"]?[0]?["qty"]==1 && !Report(option),"one keepsake reward "+job);
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && !Report(option) && Prize()==priorPrize+1,"keepsake persisted");
    Console.WriteLine($"PASS keepsake {job} egg, earring, reload and reward {awards[option]}");
}

QuestCatalog TavernCatalog(bool chain)
{
    Environment.SetEnvironmentVariable("OF_TAVERN","1");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS","1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_SEED","1");
    var cat=chain?ClaxioCatalog(true):QuestCatalog.Load(original);
    if(!chain)
    {
        var rules=new QuestRules(cat);
        foreach(var key in new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_VARS_SEED"})
        {
            Environment.SetEnvironmentVariable(key,"off");
            Need(rules.AcceptBlock(new ClientQuestLog{Completed=[66261]},cat.Find(69395)!,"PGL",22,1)!=null,"unsafe tavern "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    }
    return cat;
}

void TavernRun(string job,QuestCatalog cat,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=69395,giver=1000590,desk=1146551,drunk=1002934,site=3767183,bucket=2003006;
    int zone=153;
    var s=Reopen();
    var counter=new System.Numerics.Vector3(-165.9114f,9.8692f,-81.3154f);
    var target=new System.Numerics.Vector3(-164.3933f,8.3989f,-63.5893f);
    var terrain=manorMaps.FieldMaps[153].Collision;
    counter=Reimagined.Server.FieldTerritory.Stand(terrain,counter,1.5f,5f) ?? throw new InvalidDataException("tavern floor");
    target=Reimagined.Server.FieldTerritory.Stand(terrain,target,1.5f,5f) ?? throw new InvalidDataException("drunk floor");
    var feet=counter;
    QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Host();
    void Reload(){s=Reopen();bridge=Host();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int placement,int scene,int item=0,bool cancel=false,int result=1,int choice=-1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["seq"]=seq,["op"]=op,["npc"]=npc,
            ["instance"]=placement,["scene"]=scene,["cancelled"]=cancel,["eventItem"]=item,
            ["choice"]=choice,["result"]=result};
        var reply=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Accept(bool cancel=false)=>Send("accept",0,giver,desk,0,cancel:cancel);
    bool Use(int npc=drunk,int placement=site,int scene=3,int item=bucket,bool cancel=false,int result=1)=>
        Send("interact",1,npc,placement,scene,item,cancel,result);
    bool Report(bool cancel=false,int choice=-1)=>Send("complete",255,giver,desk,5,cancel:cancel,choice:choice);
    Need(!Accept(true) && Accept() && !Accept() && !Report() && !Use(),"tavern offer and range");
    Reload();
    Need(Active().Seq==1 && Active().Vars[1]==16,"one bucket after reload");
    Yes(s.QuestAbandon(Op(),id),"abandon bucket");
    Reload();
    Need(!s.GetQuestSnapshot(Op()).Active.Any(e=>e.Quest==id) && Accept() && Active().Vars[1]==16,"one replacement bucket");
    feet=target;
    zone=152;
    Need(!Use(),"wrong tavern region");
    zone=153;
    No(s.QuestTalk(Op(),id,drunk),"inventory is not use");
    Need(!Send("talk",1,drunk,site,2) && !Use(scene:2) && !Use(npc:1002935,placement:3767199) &&
        !Use(placement:3767199) && !Use(item:2003007) && !Use(cancel:true) && !Use(result:0),"invalid bucket");
    Environment.SetEnvironmentVariable("OF_TAVERN",null);
    Reload();
    No(s.QuestTalk(Op(),id,drunk),"cannot bypass after switching off");
    Environment.SetEnvironmentVariable("OF_TAVERN","1");
    Reload();
    var mode=Environment.GetEnvironmentVariable("OF_QUEST_VARS_ADVANCE");
    if(job=="PGL") Environment.SetEnvironmentVariable("OF_QUEST_VARS_ADVANCE","keep");
    Need(Active().Seq==1 && Active().Vars[1]==16 && Use() && !Use() && !Report(),"targeted use once");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_ADVANCE",mode);
    Reload();
    Need(Active().Seq==255 && Active().Vars[1]==0 && !Use(),"bucket consumed after reload");
    feet=counter;
    var before=s.GetInventorySnapshot(Op());
    Need(!Report(true) && !Report(choice:0) && Report() && (long?)reward?["gil"]==1109 &&
        (int?)reward?["items"]?[0]?["item"]==4772 && (int?)reward?["items"]?[0]?["qty"]==1 && !Report(),"egg once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && !Report(),"tavern persisted");
    var saved=s.GetInventorySnapshot(Op());
    Need(saved.Gil==before.Gil+1109 && saved.Slots.Where(x=>x.ItemId==4772).Sum(x=>x.Quantity)==
        before.Slots.Where(x=>x.ItemId==4772).Sum(x=>x.Quantity)+1,"tavern saved payout");
    Console.WriteLine($"PASS tavern {job} bucket, cancel, abandon, reload and egg");
}

QuestCatalog ClaxioCatalog(bool chain)
{
    if(chain) SupplyCatalog(true);
    foreach(var key in new[]{"OF_QB57","OF_DUTY","OF_QB_PROMPT","OF_SCENES_NEW","OF_QUEST_VARS"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_QB57_NAMES","candidate");
    Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66260");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"claxio-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var (k,v) in new[]{("OF_QB57","0"),("OF_QB57_NAMES","off"),("OF_DUTY","0"),("OF_QB_PROMPT","0"),
            ("OF_SCENES_NEW","0"),("OF_QUEST_BATTLE","off"),("OF_QB_BIND","strict"),("OF_QB_WIRE","seq=early"),("OF_QB_WIRE","noenemies")})
        {
            var old=Environment.GetEnvironmentVariable(k);
            Environment.SetEnvironmentVariable(k,v);
            Need(Read(k+v).Find(66260)==null,"unsafe QB57 "+k+"="+v);
            Environment.SetEnvironmentVariable(k,old);
        }
    var cat=Read("on");
    Need(plain.Find(66260)==null && cat.Find(66260) is {IsTrial:true} && cat.Battles.Served(66260)
        && cat.Find(66261)!=null,"Claxio trial and handoff");
    return cat;
}

void ClaxioRun(string job,QuestCatalog cat,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66260,elder=1000580,desk=1146516,child=1002998,site=3853930;
    int zone=152;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,22);
    var office=new System.Numerics.Vector3(25.66f,-3.682f,209.979f);
    var feet=office;
    QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){ClaxioTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Host();
    void Reload(){s=Reopen();bridge=Host();}
    int Seq(int quest=id)=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==quest).Seq;
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int placement,int scene,bool cancel=false,int battle=0,int q=id)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=q,["seq"]=seq,["op"]=op,["npc"]=npc,
            ["instance"]=placement,["scene"]=scene,["cancelled"]=cancel,["questBattleId"]=battle,["choice"]=-1};
        var reply=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Accept(bool cancel=false)=>Send("accept",0,elder,desk,0,cancel);
    bool Report(bool cancel=false)=>Send("complete",255,elder,desk,11,cancel);
    Need(!Accept(true) && Accept() && !Accept(),"Claxio offer");
    Reload();
    bool Brief()=>Send("talk",1,1002937,3775547,2);
    Need(!Brief() && Seq()==1,"remote witness");
    feet=new(-72.2203f,-2.5464f,187.873f);
    zone=153;
    Need(!Brief(),"wrong region");
    zone=152;
    Need(Brief() && !Brief() && Seq()==2,"Claxio witness");
    feet=office;
    Need(!Send("battle-enter",2,elder,desk,4,battle:57) && Send("talk",2,elder,desk,3) && !Report(),"no early rescue");
    Reload();
    Need(Seq()==3,"rescue checkpoint");
    No(s.QuestBattleResult(Op(),id,57,true),"instance victory required");
    feet=new(-283.9162f,12.3777f,-39.3652f);
    var launch=new TownLocation(zone,feet.X,feet.Y,feet.Z,0);
    var defs=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    foreach(var result in new[]{"lost","timeout","abandoned","fight"})
    {
        Func<string>? finish=null;
        var battle=new QuestBattleInstanceHost(defs,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,SourceTerritory=()=>zone,WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==303 && def.Cfc==350 && def.LevelSync==26 && def.HostTerritoryId==152 &&
                    def.QuestBattleId==57 && story.Enemies.Count==11 && story.Allies.Count==2 &&
                    story.Enemies.GroupBy(x=>x.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{3,5,2,1}),"Claxio arena");
                Need(story.Allies.Select(x=>x.LevelId).Order().SequenceEqual(new long[]{4255892,4255894}) &&
                    story.Enemies.Single(x=>x.LevelId==4261155).BNpcNameId==69,"QB57 candidate and allies");
                if(result=="fight") finish=StageWithEquipment(s,job,def,story,comp,launch,issueKit:resume==null);
                return (null,new QuestBattleSpot(zone,launch.X,launch.Y,launch.Z,0));
            }
        };
        var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=battle};
        bridge.StationBattleCheck=station.BattleCheck;
        bridge.StationBattleEnter=station.BattleEnter;
        Need(!Send("talk",3,child,site,4) && !Send("battle-check",3,child,site,3,battle:57) &&
            !Send("battle-enter",3,child,desk,4,battle:57) && !Send("battle-enter",3,child,site,4,battle:58) &&
            Send("battle-check",3,child,site,4,battle:57) && battle.TakePendingEnter()==null,"Claxio prompt");
        Need(Send("battle-enter",3,child,site,4,battle:57) && battle.TakePendingEnter()!=null,"Claxio entry");
        bool win=result=="fight";
        var outcome=win?finish!():result;
        Need(!win || outcome=="won","QB57 outcome "+outcome+" "+job);
        var answer=battle.Result(outcome)!.Value;
        Need(answer.Quest.Count==(win?1:0) && answer.Quest.All(x=>x.Accepted) && battle.Result("won")==null,"single QB57 result");
        var ret=JsonSerializer.SerializeToNode(battle.Return())!;
        Need(battle.Return()==null && (int)ret["returnTerritory"]! ==zone && Math.Abs((double)ret["x"]!-launch.X)<.01,"rescue return");
        Reload();
        Need(Seq()==(win?255:3),"Claxio reload");
        No(s.QuestAccept(Op(),66261,elder),"report first");
    }
    Need(!Report(),"remote rescue report");
    feet=office;
    long beforeReport=s.GetInventorySnapshot(Op()).Gil;
    Need(!Report(true) && Report() && (long?)reward?["gil"]==1624 && !Report(),"rescue reward once");
    Reload();
    Need(s.GetInventorySnapshot(Op()).Gil==beforeReport+1624,"rescue payout saved");
    Need(Send("accept",0,elder,desk,0,q:66261),"accept wandering elder");
    zone=132;
    feet=new(-75.481f,-.501f,-5.07f);
    Need(!Send("talk",2,1000734,1317444,3,q:66261) && Send("talk",1,1000168,1141151,2,q:66261),"elder first");
    Reload();
    zone=148;
    feet=new(-2.527f,-1.183f,39.972f);
    Need(Seq(66261)==2 && Send("talk",2,1000734,1317444,3,q:66261),"elder second");
    zone=153;
    feet=new(-165.911f,9.869f,-81.315f);
    bool Finish()=>Send("complete",255,1000590,1146551,4,q:66261);
    Need(Finish() && (long?)reward?["gil"]==1140 && !Finish(),"elder reward once");
    Reload();
    Need(new[]{66260,66261}.All(q=>s.GetQuestSnapshot(Op()).Completed.Contains(q)),"elder persistence");
    Need(s.GetInventorySnapshot(Op()).Gil==beforeReport+1624+1140,"elder payout saved");
    Console.WriteLine($"PASS Claxio {job} QB57, retries, report and 66261");
}

QuestCatalog SupplyCatalog(bool chain)
{
    if(chain) MushroomCatalog(true);
    string[] switches=["OF_SUPPLY","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_QUEST_EVENT_ENEMIES","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER",
        "OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"];
    foreach(var key in switches) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66255");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"supply-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var key in switches)
        {
            Environment.SetEnvironmentVariable(key,"0");
            Need(Read(key).Find(66255)==null,"supply requires "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    var cat=Read("on");
    Need(plain.Find(66255)==null && cat.Find(66255) is {IsTrial:true},"supply trial");
    return cat;
}

void SupplyRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66255,giver=1000580,desk=1146516,obj=2001918,site=4268643;
    const string actor="test-character";
    int zone=152;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,21);
    if(resume==null) EquipTrialKit(s,job,21);
    var terrain=manorMaps.FieldMaps[zone].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"supply floor missing {x},{y},{z}");
    var office=Ground(25.66f,-3.682f,209.98f);
    var box=Ground(-100.92f,-8.276f,261.43f);
    var feet=office;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        SupplyTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        SupplyCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
        OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int where,int scene,int item=0,int result=1,bool cancel=false,int choice=-1,int row=0)
    {
        var m=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=where,["scene"]=scene,["result"]=result,["cancelled"]=cancel,["choice"]=choice,
            ["eventItem"]=item,["eobj"]=op=="interact"?obj:0,["levelRow"]=row,["raw"]=new JsonArray(result)};
        if(op=="hand-over") m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=1});
        var reply=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Enter(int row=4289786)=>Send("range",3,0,0,0,row:row);
    bool Recover(int place=site,int result=1)=>Send("interact",3,0,place,8,result:result);
    bool Trade(int item=2000578)=>Send("hand-over",255,giver,desk,12,item);
    bool Report(int choice,bool cancel=false)=>Send("complete",255,giver,desk,13,choice:choice,cancel:cancel);
    int[] people=[1000585,1000277,1000553,1000545], sites=[1146521,2360718,1146486,2339532];
    var points=new[]{Ground(25.59f,-5.742f,241.65f),Ground(102.78f,8.133f,187.95f),
        Ground(-187.46f,4.44f,292.5f),Ground(-242.69f,3.56f,286.94f)};
    Need(!Send("accept",0,giver,desk,0,cancel:true) && Send("accept",0,giver,desk,0),"supply accept");
    int mask=0;
    for(int j=0;j<4;j++)
    {
        int i=(index+(index<4?j:3-j))%4;
        feet=points[i];
        bool Talk(int where)=>Send("talk",1,people[i],where,2+i);
        Need(!Talk(sites[(i+1)%4]) && Talk(sites[i]) && !Talk(sites[i]),"unique interview");
        mask|=1<<i;
        if(j==1) Reload();
        Need(Active().Seq==(j==3?2:1) && Active().Counters["supplyMask"]==mask,"supply interview state");
    }
    feet=office;
    Need(!Enter() && Send("talk",2,giver,desk,6) && !Enter(),"supply direction");
    feet=box;
    zone=153;
    Need(!Enter(),"wrong forest");
    zone=152;
    Need(!Enter(4289801) && !Recover() && Enter() && !Enter() && !Recover(),"one ambush");
    Reload();
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==152?Path.Combine(root,"data/original-client/spawns/152.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"supply-"+job+"-"+Op().Id};
    int[] rows=[4278151,4278153,4278162,4278167];
    var positions=new[]{Ground(-103.16f,-8.25f,261.12f),Ground(-103.18f,-8.04f,257.14f),
        Ground(-94.08f,-8.21f,257.88f),Ground(-107.85f,-8.35f,265.22f)};
    var remaining=rows.ToHashSet();
    for(int j=0;j<4;j++)
    {
        int i=(index+j)%4;
        field=World();
        feet=positions[i];
        var career=s.GetCharacter("test-owner",actor).Career;
        long tick=1;
        field.EnterAt(career,zone,feet,0,tick);
        host.RefreshSpawns();
        var mobs=field.QuestMonsters(actor);
        Need(mobs.Count==remaining.Count && field.QuestSpawnIssues.Count==0,"supply spawns "+string.Join(",",field.QuestSpawnIssues));
        foreach(var m in mobs)
            Need(QuestHost.TryEventIdentity(m.Id,out var q,out var step,out var row) && q==id && step==3 &&
                remaining.Contains(row) && rows[m.BNpcNameId-58]==row,"supply survivors");
        var mob=mobs.Single(m=>m.BNpcNameId==58+i);
        No(s.QuestEventEnemyKill(Op(),id,rows[i],58+i),"raw supply kill");
        Need(!host.OnEnemyDefeated(58+i,"ambient").Any() && !host.OnEnemyDefeated(58+i,"live",mob.Id).Any(),"no unconfirmed deaths");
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
                Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                    !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
                killed=true;
            }
        }
        field.Leave(actor,"supply-reload",tick);
        field=null;
        Reload();
        remaining.Remove(rows[i]);
        feet=box;
        Need(killed && Active().Seq==3 && (Active().Vars[0]&15)==j+1 &&
            s.QuestFieldSpawns(Op()).Count==remaining.Count,"supply kill "+job+"/"+rows[i]);
        if(j<3) Need(!Recover(),"early box");
    }
    feet=office;
    Need(!Recover() && !Trade(),"no remote loot");
    feet=box;
    Need(!Recover(4289810) && !Recover(result:0) && Recover() && !Recover(),"one list");
    Reload();
    Need(Active().Seq==255 && Active().Vars[1]==16 && !Trade(),"list persisted");
    feet=office;
    int choice=index%2;
    Need(!Report(choice) && !Trade(2000571) && Trade() && !Trade(),"trade once");
    Reload();
    Need(Active().ReportTradeConfirmed==giver && Active().Vars[1]==0 && !Report(2) && !Report(choice,true),"supply trade persisted");
    int RewardCount()=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==(choice==0?4552:4555)).Sum(x=>x.Quantity);
    int priorItems=RewardCount();
    long beforeReport=s.GetInventorySnapshot(Op()).Gil;
    Need(Report(choice) && (long?)reward?["gil"]==1109 && (int?)reward?["items"]?[0]?["item"]==(choice==0?4552:4555)
        && (int?)reward?["items"]?[0]?["qty"]==3 && !Report(choice),"supply reward once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && RewardCount()==priorItems+3 &&
        s.GetInventorySnapshot(Op()).Gil==beforeReport+1109,"supply completion");
    Console.WriteLine($"PASS supply {job} four witnesses, four field kills across restarts, list and reward");
}

QuestCatalog MushroomCatalog(bool chain)
{
    if(chain) ContactCatalog(true);
    string[] switches=["OF_MUSHROOMS","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER",
        "OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN"];
    foreach(var key in switches) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"69394");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"mushrooms-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var key in switches)
        {
            Environment.SetEnvironmentVariable(key,"0");
            Need(Read(key).Find(69394)==null,"forest requires "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    var cat=Read("on");
    Need(plain.Find(69394)==null && cat.Find(69394) is {IsTrial:true},"forest trial");
    return cat;
}

void MushroomState(QuestEntry e,string done)
{
    int mask=(done.Contains('a')?1:0)|(done.Contains('g')?2:0)|(done.Contains('m')?4:0);
    int count=System.Numerics.BitOperations.PopCount((uint)mask);
    int kills=(done.Contains('f')?16:0)+(done.Contains('b')?1:0);
    if(done.Length==5) Need(e.Seq==255 && e.Vars[1]==48,"three mushrooms at report "+done);
    else Need(e.Seq==2 && e.Vars[0]==count && e.Vars[1]==kills && e.Vars[2]==16*count &&
        e.Counters.GetValueOrDefault("mushroomMask")==mask,"mixed counters "+done);
}

void MushroomOrders(QuestCatalog cat)
{
    var rules=new QuestRules(cat);
    var q=cat.Find(69394)!;
    var log=new ClientQuestLog{Completed=[69393]};
    Need(rules.AcceptBlock(log,q,"PGL",21,2)==null,"forest available");
    log.Active[66254]=new QuestProgress{Slot=1,Seq=1};
    Need(rules.AcceptBlock(log,q,"PGL",21,2)!=null,"old forest quest active");
    int n=0;
    void Visit(string order)
    {
        if(order.Length<5)
        {
            foreach(char c in "agmfb") if(!order.Contains(c)) Visit(order+c);
            return;
        }
        var state=new ClientQuestLog{Completed=[69393]};
        var p=rules.Accept(state,q,2).Progress;
        Need(rules.Talk(state,q,1000584).Ok,"forest objectives");
        string done="";
        foreach(char c in order)
        {
            int i="agm".IndexOf(c);
            bool Credit()=>i<0?rules.Kill(state,c=='f'?2157:223).Count==1:
                rules.Interact(state,q,2001913+i,4268626+i).Ok;
            Need(Credit() && !Credit(),"one credit "+order+"/"+c);
            done+=c;
            MushroomState(QuestRules.View(q.Id,p),done);
        }
        n++;
    }
    Visit("");
    Need(n==120,"all five-objective permutations");
    Console.WriteLine($"PASS forest permutations {n}");
}

void MushroomRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=69394,receiver=1000580,desk=1146516;
    int zone=152;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,21);
    if(resume==null) EquipTrialKit(s,job,21);
    var map=manorMaps.FieldMaps[zone];
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(map.Collision,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"forest floor missing {x},{y},{z}");
    var feet=Ground(23.13f,-3.713f,209.79f);
    QuestHost Host(Reimagined.Server.FieldWorlds? field=null)=>new(s,_=>Op(),Console.WriteLine)
    {
        MushroomTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        MushroomDeath=(monster,name,key)=>field?.KillEvents.Any(k=>k.TerritoryId==152 &&
            k.MonsterId==monster && k.BNpcNameId==name && key==monster+"-"+k.Generation)==true
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int site,int scene,int obj=0,int result=1,bool cancel=false,
        int item=2003005,int count=3,int choice=-1)
    {
        var m=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["eobj"]=obj,["result"]=result,["cancelled"]=cancel,["choice"]=choice};
        if(op=="hand-over")
        {
            m["eventItem"]=item;
            m["raw"]=new JsonArray(result);
            m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
        }
        var r=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=r?["reward"];
        return (bool?)r?["accepted"]==true;
    }
    bool Pick(int i,int delta=0,bool cancel=false,int result=1)=>Send("interact",2,0,4268626+i+delta,
        i==2?8:3+i,2001913+i,result,cancel);
    bool Trade(int item=2003005,int count=3,bool cancel=false)=>Send("hand-over",255,receiver,desk,9,item:item,count:count,cancel:cancel);
    bool Report(bool cancel=false,int choice=-1)=>Send("complete",255,receiver,desk,10,cancel:cancel,choice:choice);
    Need(!Send("accept",0,1006675,4250368,0,cancel:true) && Send("accept",0,1006675,4250368,0),"forest offer");
    Need(!Send("talk",1,1000584,1146520,2),"remote briefing");
    feet=Ground(44.785f,-2.172f,231.861f);
    Need(Send("talk",1,1000584,1146520,2) && !Pick(0),"briefing");
    Reload();
    Need(!s.QuestKill(Op(),223).Any(x=>x.Quest==id) && !host.OnEnemyDefeated(2157,"ambient").Any(),"no direct credit");
    ForestFight(s,job,7,7,(field,pos)=>{feet=pos;return Host(field);},true);
    string done="";
    MushroomState(Active(),done);
    string order=new[]{"agmfb","gmbfa","mfagb","fbgam","bafmg","fmgba","fbmag","amgbf"}[index];
    foreach(char c in order)
    {
        int i="agm".IndexOf(c);
        if(i>=0)
        {
            feet=i switch {0=>Ground(29.321f,.873f,359.268f),1=>Ground(-32.614f,-3.773f,321.334f),
                _=>Ground(-42.427f,-8.55f,281.271f)};
            zone=153;
            Need(!Pick(i),"wrong area");
            zone=152;
            Need(!Pick(i,1) && !Pick(i,cancel:true) && !Pick(i,result:0) && Pick(i),"valid mushroom "+i);
        }
        else ForestFight(s,job,c=='f'?7:179,c=='f'?2157:223,(field,pos)=>{feet=pos;return Host(field);},true);
        done+=c;
        Reload();
        MushroomState(Active(),done);
        if(i>=0) Need(!Pick(i),"duplicate mushroom after reload");
    }
    Need(!Trade(),"cannot trade remotely");
    feet=Ground(25.66f,-3.682f,209.979f);
    Need(!Report() && !Trade(count:2) && !Trade(count:4) && !Trade(2000573) && !Trade(cancel:true) &&
        Active().Vars[1]==48 && Trade() && !Trade(),"three mushroom trade");
    Reload();
    Need(Active().ReportTradeConfirmed==receiver && Active().Vars[1]==0 && !Trade() && !Report(true) && !Report(choice:0),"one receipt");
    Reload();
    long beforeReport=s.GetInventorySnapshot(Op()).Gil;
    Need(Report() && (long?)reward?["gil"]==1285 && !Report(),"forest reward");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && s.GetInventorySnapshot(Op()).Gil==beforeReport+1285,"forest completion");
    Console.WriteLine($"PASS mushrooms {job} order={order}");
}

QuestCatalog ContactCatalog(bool chain)
{
    if(chain) MilkrootCatalog(true);
    string[] switches=["OF_CONTACT","OF_QUEST_EMOTE","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER",
        "OF_SCENES_NEW","OF_QUEST_VARS"];
    foreach(var key in switches) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66251");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"contact-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var key in switches)
        {
            Environment.SetEnvironmentVariable(key,"0");
            Need(Read(key).Find(66251)==null,"contact requires "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    var cat=Read("on");
    Need(plain.Find(66251)==null && cat.Find(66251) is {IsTrial:true},"contact trial");
    return cat;
}

void ContactRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66251,sylph=1000580,home=1146516,dances=69393;
    int zone=152,choice=index%3;
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,21);
    var terrain=manorMaps.FieldMaps[zone].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"contact floor missing {x},{y},{z}");
    var desk=Ground(-238.149f,3.544f,283.739f);
    var letter=Ground(-236.907f,3.544f,283.513f);
    var grove=Ground(25.66f,-3.682f,209.979f);
    var feet=desk;
    QuestHost Host()=>new(s,_=>Op(),Console.WriteLine){ContactTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active(int q=id)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int place,int scene,bool cancel=false,int option=-1,int item=2000573,
        int second=2000574,int count=1,int result=1,int q=id)
    {
        var m=new JsonObject{["type"]="quest-op",["questId"]=q,["op"]=op,["seq"]=seq,["npc"]=npc,["instance"]=place,
            ["scene"]=scene,["result"]=result,["cancelled"]=cancel,["choice"]=option};
        if(op=="emote") m["emote"]=11;
        if(op=="hand-over")
        {
            m["raw"]=new JsonArray(result);
            var items=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=count});
            if(second!=0) items.Add(new JsonObject{["eventItemId"]=second,["count"]=1});
            m["items"]=items;
        }
        var r=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=r?["reward"];
        if((bool?)r?["accepted"]!=true) return false;
        Need((int?)r?["questId"]==q && (string?)r?["op"]==op,"contact reply");
        if(q==id && op!="complete")
        {
            var e=r!["entry"]!;
            var state=seq switch {0=>(1,16,0),1=>(2,17,0),2=>(3,17,0),255=>(255,0,sylph),
                _=>throw new InvalidDataException(op)};
            Need(((int)e["seq"]!,(int)e["vars"]![1]!,(int)e["reportTradeConfirmed"]!)==state,"contact mirror "+op+seq);
        }
        return true;
    }
    bool Offer(bool cancel=false)=>Send("accept",0,1000540,2339530,0,cancel);
    bool Trade(bool cancel=false,int item=2000573,int second=2000574,int count=1,int result=1)=>
        Send("hand-over",255,sylph,home,7,cancel,item:item,second:second,count:count,result:result);
    bool Report(int pick,bool cancel=false)=>Send("complete",255,sylph,home,9,cancel,pick);
    No(s.QuestAccept(Op(),dances,1006674),"missing first contact");
    Need(!Offer(true) && !Send("accept",0,1000540,4249560,0) && Offer() && !Offer(),"new gift");
    Reload();
    feet=letter;
    Need(Active().Vars[1]==16 && !Send("talk",1,1006188,2339530,2) &&
        Send("talk",1,1006188,4249560,2) && !Send("talk",1,1006188,4249560,2),"receive letter once");
    Reload();
    Need(Active().Vars[1]==17 && !Send("talk",2,sylph,home,3),"remote contact");
    feet=grove;
    Need(host.OnEmote(11,"1000580")==null && !Send("talk",2,sylph,home,4) &&
        Send("talk",2,sylph,home,3),"introduction before dance");
    Reload();
    zone=153;
    Need(host.OnEmote(11,"1000580")==null,"dance wrong zone");
    zone=152;
    feet=letter;
    Need(host.OnEmote(11,"1000580")==null,"remote dance");
    feet=grove;
    Need(!Send("emote",3,sylph,home,5) && host.OnEmote(10,"1000580")==null &&
        host.OnEmote(11,"1000563")==null && !Trade() && Active().Seq==3,"dance target");
    var update=JsonSerializer.SerializeToNode(host.OnEmote(11,"1000580"));
    Need((int?)update?["entry"]?["seq"]==255 && (int?)update?["entry"]?["vars"]?[1]==17 &&
        host.OnEmote(11,"1000580")==null,"dance confirmation");
    Reload();
    Need(!Report(choice) && !Trade(true) && !Trade(result:0) && !Trade(item:2000831) && !Trade(second:0) &&
        !Trade(second:2000573) && !Trade(count:2) && Active().Vars[1]==17,"keep both gifts");
    Need(Trade() && !Trade(),"one gift exchange");
    Reload();
    Need(Active().ReportTradeConfirmed==sylph && Active().Vars[1]==0 && !Trade() && !Report(choice,true) &&
        !Report(-1) && !Report(3),"reward retry");
    Reload();
    int CountReward()=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==4576+choice).Sum(x=>x.Quantity);
    int priorItems=CountReward();
    long priorGil=s.GetInventorySnapshot(Op()).Gil;
    Need(Report(choice) && (long?)reward?["gil"]==1109 && (int?)reward?["items"]?[0]?["item"]==4576+choice &&
        (int?)reward?["items"]?[0]?["qty"]==3 && !Report(choice),"one optional reward");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && !Offer() && CountReward()==priorItems+3 &&
        s.GetInventorySnapshot(Op()).Gil==priorGil+1109,"contact saved");
    feet=Ground(22.002f,-3.766f,209.979f);
    Need(Send("accept",0,1006674,4250366,0,q:dances),"next dances");
    string order=SpeechOrders()[index];
    int heard=0;
    foreach(char c in order)
    {
        var target=c switch
        {
            'a'=>("1000563",Ground(-3.759f,-5.86f,217.281f)),
            'g'=>("1000576",Ground(21.469f,-4.563f,221.79f)),
            _=>("1000587",Ground(-7.218f,-8.377f,268.238f))
        };
        feet=target.Item2;
        Need(host.OnEmote(10,target.Item1)==null && host.OnEmote(11,"1000580")==null &&
            host.OnEmote(11,target.Item1)!=null,"distinct dance");
        Reload();
        heard++;
        var e=Active(dances);
        Need(host.OnEmote(11,target.Item1)==null &&
            (heard==3?e.Seq==255:e.Seq==1 && e.Vars[0]==heard),"dance persisted "+order);
    }
    feet=Ground(22.002f,-3.766f,209.979f);
    Need(Send("complete",255,1006674,4250366,11,q:dances) && (long?)reward?["gil"]==1109 &&
        !Send("complete",255,1006674,4250366,11,q:dances),"dance report once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(dances) && CountReward()==priorItems+3 &&
        s.GetInventorySnapshot(Op()).Gil==priorGil+2218,"dance saved");
    Console.WriteLine($"PASS contact {job} option={choice} dances={order}");
}

QuestCatalog MilkrootCatalog(bool chain)
{
    if(chain) CompanyCatalog(true);
    string[] switches=["OF_MILKROOT","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN",
        "OF_QUEST_EVENT_ENEMIES","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER"];
    foreach(var key in switches) Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66246");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"milkroot-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
        foreach(var key in switches)
        {
            Environment.SetEnvironmentVariable(key,"0");
            Need(Read(key).Find(66246)==null,"milkroot requires "+key);
            Environment.SetEnvironmentVariable(key,"1");
        }
    var cat=Read("on");
    Need(plain.Find(66246)==null && cat.Find(66246) is {IsTrial:true},"milkroot trial");
    return cat;
}

void MilkrootRun(string job,QuestCatalog cat,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66246,giver=1000540,desk=2339530,obj=2001902,site=4268415;
    const string actor="test-character";
    int zone=152;
    var s=Reopen();
    if(resume==null) EquipTrialKit(s,job,20);
    var terrain=manorMaps.FieldMaps[zone].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"milkroot floor missing {x},{y},{z}");
    var office=Ground(-238.149f,3.544f,283.739f);
    var rosa=Ground(-485.694f,9.161f,177.203f);
    var target=Ground(-386.648f,-.008f,192.462f);
    var feet=office;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
    {
        MilkrootTrial=true,StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,
        MilkrootCorpses=()=>field?.QuestMonsters(actor).Where(m=>m.State=="Dead").Select(m=>m.Id)??[],
        OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]
    };
    var host=Host();
    void Reload(){s=Reopen();host=Host();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int where,int scene,int item=0,int result=1,bool cancel=false,int choice=-1)
    {
        var m=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,
            ["instance"]=where,["scene"]=scene,["result"]=result,["cancelled"]=cancel,["choice"]=choice,
            ["eventItem"]=item,["eobj"]=op=="interact"?obj:0,["raw"]=new JsonArray(result)};
        if(op=="hand-over") m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=1});
        var reply=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=reply?["reward"];
        if ((bool?)reply?["accepted"]!=true) return false;
        Need((int?)reply?["questId"]==id && (string?)reply?["op"]==op,"milkroot reply identity");
        if(op!="complete")
        {
            // The scene runner uses byte 1 and the trade receipt, including after relog.
            var e=reply?["entry"];
            var state=op switch { "accept"=>(1,0,0), "talk"=>(2,16,0), "interact"=>(2,0,0),
                "hand-over"=>(255,0,giver), _=>throw new InvalidDataException(op) };
            Need(((int)e!["seq"]!,(int)e["vars"]![1]!,(int)e["reportTradeConfirmed"]!)==state,"milkroot mirror "+op);
        }
        return true;
    }
    bool Apply(int item=2000571,int place=site,int result=1,bool cancel=false)=>Send("interact",2,0,place,3,item,result,cancel);
    bool Trade(int item=2000831,int result=1,bool cancel=false)=>Send("hand-over",255,giver,desk,5,item,result,cancel);
    bool Report(bool cancel=false,int choice=-1)=>Send("complete",255,giver,desk,6,cancel:cancel,choice:choice);
    Need(!Send("accept",0,giver,desk,0,cancel:true) && Send("accept",0,giver,desk,0),"milkroot offer");
    feet=target;
    Need(!Apply() && Active().Seq==1,"Rosa required");
    feet=rosa;
    Need(Send("talk",1,1000766,2332547,2) && !Apply(),"receive liquid far from site");
    Reload();
    Need(Active().Seq==2 && Active().Counters["UI8BH"]==1,"liquid persisted");
    feet=target;
    zone=153;
    Need(!Apply(),"wrong zone");
    zone=152;
    Need(!Apply(2000831) && !Apply(place:4277224) && !Apply(result:0) && !Apply(cancel:true) &&
        Active().Counters["UI8BH"]==1 && s.QuestFieldSpawns(Op()).Count==0,"invalid use");
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    Reimagined.Server.FieldWorlds World()=>new(manorMaps,s,skills,travel,
        skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
        area=>area==152?Path.Combine(root,"data/original-client/spawns/152.json"):null)
        {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
         NonceSource=()=>"milkroot-"+job+"-"+Op().Id};
    field=World();
    long tick=1;
    var career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    Need(Apply() && !Apply() && Active().Counters["UI8BH"]==0 && Active().Seq==2,"consume once");
    Need(field.QuestMonsters(actor).Count==1,"spawn on use");
    field.Leave(actor,"milkroot-reload",tick);
    Reload();
    field=World();
    career=s.GetCharacter("test-owner",actor).Career;
    field.EnterAt(career,zone,feet,0,tick);
    host.RefreshSpawns();
    Need(field.QuestSpawnIssues.Count==0 && !Apply(),string.Join(",",field.QuestSpawnIssues));
    var mob=field.QuestMonsters(actor).Single();
    Need(QuestHost.TryEventIdentity(mob.Id,out var q,out var step,out var row) &&
        (q,step,row,mob.BNpcNameId)==(id,2,4277224,33),"enemy identity");
    No(s.QuestEventEnemyKill(Op(),id,row,33),"direct kill");
    Need(!host.OnEnemyDefeated(33,"ambient").Any() && !host.OnEnemyDefeated(33,"wrong",mob.Id+"0").Any() &&
        !host.OnEnemyDefeated(33,"live",mob.Id).Any() && !host.OnEnemyDefeated(34,"wrong-name",mob.Id).Any() && Active().Seq==2,"no unrelated kills");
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
            Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"one confirmed defeat");
            killed=true;
        }
    }
    Need(killed && field.QuestMonsters(actor).Count==0 && Active().Seq==255 && Active().Vars[1]==1,"root drop "+job);
    field.Leave(actor,"finished",tick);
    field=null;
    Reload();
    Need(!Trade() && s.QuestFieldSpawns(Op()).Count==0,"no remote trade or respawn");
    feet=office;
    Need(!Report() && !Trade(2000571) && !Trade(result:0) && !Trade(cancel:true) && Active().Counters["UI8BL"]==1,"keep root");
    Need(Trade() && !Trade(),"root consumed once");
    Reload();
    Need(Active().ReportTradeConfirmed==giver && Active().Vars[1]==0 && !Trade() && !Report(true) && !Report(choice:0),"trade persistence");
    long beforeReport=s.GetInventorySnapshot(Op()).Gil;
    Need(Report() && (long?)reward?["gil"]==1245 && !Report(),"reward once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && s.GetInventorySnapshot(Op()).Gil==beforeReport+1245,"milkroot completion");
    Console.WriteLine($"PASS milkroot {job} field defeat tick={tick}, reload, trade and reward");
}

QuestCatalog CompanyCatalog(bool chain)
{
    if(chain) SpeechCatalog(true);
    string[] switches=["OF_SCENES_NEW","OF_ROOM_WARP","OF_QUEST_VARS","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK",
        "OF_QB46","OF_QB47","OF_QB48","OF_QB_PROMPT","OF_DUTY","OF_E27_GC"];
    foreach(var k in switches) Environment.SetEnvironmentVariable(k,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66216,66217,66218");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"company-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
    {
        foreach(var (k,v) in new[]{("OF_QUEST_RANGE","0"),("OF_QUEST_RANGE_FALLBACK","0"),("OF_QB_BIND","strict"),
            ("OF_QB_WIRE","noenemies"),("OF_QB_WIRE","seq=early"),("OF_QB46","0"),("OF_QB47","0"),("OF_QB48","0")})
        {
            var old=Environment.GetEnvironmentVariable(k);
            Environment.SetEnvironmentVariable(k,v);
            var denied=Read(k+v);
            foreach(int id in new[]{66216,66217,66218})
                if(!CompanyRescue.For(id)!.Enabled) Need(denied.Find(id)==null,"unsafe binding "+k);
            Environment.SetEnvironmentVariable(k,old);
        }
    }
    var cat=Read("on");
    foreach(int id in new[]{66216,66217,66218})
        Need(plain.Find(id)==null && cat.Find(id) is {IsTrial:true} && cat.Battles.Served(id),"company trial "+id);
    return cat;
}

void CompanyRun(string job,QuestCatalog cat,int index,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    var choices=new[]{
    (Id:66216,Battle:46,Issuer:1004884,Officer:1002394,Crew:1004886,Site:4126725,Range:4126642,Zone:152,Territory:277),
    (Id:66217,Battle:48,Issuer:1004885,Officer:1002388,Crew:1004888,Site:4126875,Range:4126868,Zone:135,Territory:279),
    (Id:66218,Battle:47,Issuer:1004883,Officer:1002391,Crew:1004887,Site:4126792,Range:4126799,Zone:140,Territory:278)};
    var b=choices[index];
    int id=b.Id,zone=212;
    int[] issuers=[4148860,4148862,4148861],cities=[132,128,130],officers=[3975025,4058244,3643460],
        reports=[19,20,18],dyes=[5765,5738,5734],companies=[2,1,3];
    System.Numerics.Vector3[] desks=[new(38.91f,1.2f,3.489f),new(36.463f,1.2f,4.693f),new(37.891f,1.2f,4.165f)],
        offices=[new(-69.523f,-.501f,-9.976f),new(95.701f,40.25f,74.561f),new(-144.382f,4.1f,-107.22f)],
        crews=[new(30.329f,8.42f,475.322f),new(389.242f,78.355f,-349.05f),new(160.79f,54.854f,-45.59f)],
        centers=[new(51.829f,14.508f,479.192f),new(367.593f,81.198f,-366.941f),new(188.847f,52.593f,-44.046f)];
    var feet=desks[index];
    var ranges=QuestRangeTable.Load(root);
    var s=Reopen();
    QuestHost Bind()
    {
        s.AttachQuestRange(ranges);
        return new(s,_=>Op(),Console.WriteLine){CompanyTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    }
    var bridge=Bind();
    void Reload()
    {
        s=Reopen();
        bridge=Bind();
        foreach(var other in choices.Where(o=>o.Id!=id))
        {
            No(s.QuestAccept(Op(),other.Id,other.Issuer),"other company");
            No(s.QuestAccept(Op(),other.Id+3,other.Officer),"other oath");
        }
    }
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int site,int scene,bool cancel=false,int battle=0,int row=0)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["seq"]=seq,["op"]=op,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["cancelled"]=cancel,["questBattleId"]=battle,["levelRow"]=row,["choice"]=-1};
        var r=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=r?["reward"];
        return (bool?)r?["accepted"]==true;
    }
    bool Accept(bool cancel=false)=>Send("accept",0,b.Issuer,issuers[index],0,cancel);
    Need(!Accept(true) && !Send("accept",0,b.Issuer,issuers[(index+1)%3],0) && Accept() && !Accept(),"recruitment");
    Reload();
    feet=offices[index];
    bool Brief()=>Send("talk",1,b.Officer,officers[index],1);
    Need(!Brief(),"officer zone");
    zone=cities[index];
    Need(Brief() && !Brief() && Active().Seq==2,"briefing");
    zone=b.Zone;
    feet=crews[index];
    bool Visit()=>Send("range",2,0,0,0,row:b.Range);
    Need(!Visit(),"crew outside crash cylinder");
    feet=Reimagined.Server.FieldTerritory.Stand(manorMaps.Map(zone)!.Collision,centers[index],1.5f,8f)
        ?? throw new InvalidDataException("crash floor "+id);
    Need(!Send("range",2,0,0,0,row:choices[(index+1)%3].Range) && Visit() && !Visit(),"one crash visit");
    Reload();
    Need(Active().Counters["UI8BH"]==1 && Active().Seq==2,"crash persistence");
    feet=crews[index];
    int prompt=index==2?13:6;
    var launch=new TownLocation(zone,feet.X,feet.Y,feet.Z,0);
    var defs=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    foreach(var result in new[]{"lost","timeout","abandoned","fight"})
    {
        Func<string>? finish=null;
        var battle=new QuestBattleInstanceHost(defs,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,SourceTerritory=()=>zone,WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==b.Territory && def.QuestBattleId==b.Battle && story.Enemies.Count==9,"rescue arena");
                if(result=="fight") finish=StageWithEquipment(s,job,def,story,comp,launch,issueKit:resume==null);
                return (null,new QuestBattleSpot(zone,launch.X,launch.Y,launch.Z,0));
            }
        };
        var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=battle};
        bridge.StationBattleCheck=station.BattleCheck;
        bridge.StationBattleEnter=station.BattleEnter;
        Need(!Send("talk",2,b.Crew,b.Site,prompt) && !Send("battle-check",2,b.Crew,b.Site,5,battle:b.Battle)
            && !Send("battle-enter",2,b.Crew,b.Range,prompt,battle:b.Battle)
            && Send("battle-check",2,b.Crew,b.Site,prompt,battle:b.Battle) && battle.TakePendingEnter()==null,"crew prompt");
        Need(Send("battle-enter",2,b.Crew,b.Site,prompt,battle:b.Battle) && battle.TakePendingEnter()!=null,"crew entry");
        bool win=result=="fight";
        var outcome=win?finish!():result;
        Need(!win || outcome=="won","rescue outcome "+outcome+" "+job);
        var answer=battle.Result(outcome)!.Value;
        Need(answer.Quest.Count==(win?1:0) && answer.Quest.All(x=>x.Accepted) && battle.Result("won")==null,"single result");
        var ret=JsonSerializer.SerializeToNode(battle.Return())!;
        Need(battle.Return()==null && (int)ret["returnTerritory"]! ==zone && Math.Abs((double)ret["x"]!-launch.X)<.01,"crew return");
        Reload();
        Need(Active().Seq==(win?255:2),"rescue reload");
    }
    zone=cities[index];
    feet=offices[index];
    bool Report(bool cancel=false)=>Send("complete",255,b.Officer,officers[index],reports[index],cancel);
    int Dyes()=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==dyes[index]).Sum(x=>x.Quantity);
    int priorDyes=Dyes();
    Need(!Report(true) && Report() && (int?)reward?["items"]?[0]?["item"]==dyes[index] &&
        (int?)reward?["items"]?[0]?["qty"]==3 && !Report(),"dye once");
    Reload();
    Need(QuestRules.InitialCompany(s.GetQuestSnapshot(Op()).Completed)==0,"premature membership");
    Yes(s.QuestAccept(Op(),id+3,b.Officer),"oath");
    Reload();
    Yes(s.QuestComplete(Op(),id+3,1005012,-1),"oath report");
    Reload();
    Need(Dyes()==priorDyes+3,"saved dye count");
    Need(QuestRules.InitialCompany(s.GetQuestSnapshot(Op()).Completed)==companies[index],"company persisted");
    Console.WriteLine($"PASS company {job} {id} QB{b.Battle} and {id+3}");
}

static string[] SpeechOrders()=>["agm","amg","gam","gma","mag","mga"];

QuestCatalog SpeechCatalog(bool chain)
{
    if(chain) IfritCatalog(true);
    string[] switches=["OF_SCENES_NEW","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_ROOM_WARP","OF_QUEST_VARS"];
    foreach(var k in switches) Environment.SetEnvironmentVariable(k,"1");
    Environment.SetEnvironmentVariable(QuestVars.CompleteSwitch,null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"66047");
    QuestCatalog Read(string name)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"speeches-"+name),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    if(!chain)
    {
        foreach(var k in switches)
        {
            Environment.SetEnvironmentVariable(k,"0");
            Need(Read(k).Find(66047)==null,"speech requires "+k);
            Environment.SetEnvironmentVariable(k,"1");
        }
        Environment.SetEnvironmentVariable(QuestVars.CompleteSwitch,"first");
        Need(Read("first").Find(66047)==null,"all three speeches required");
        Environment.SetEnvironmentVariable(QuestVars.CompleteSwitch,null);
    }
    var cat=Read("on");
    Need(plain.Find(66047)==null && cat.Find(66047) is {IsTrial:true,Vars:not null},"speech trial");
    return cat;
}

void SpeechRun(string job,QuestCatalog cat,string order,Func<RunService>? resume=null)
{
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    const int id=66047;
    var s=Reopen();
    int zone=212;
    System.Numerics.Vector3 desk=new(39.3147f,1.2148f,.823f),feet=desk;
    QuestHost Bind()=>new(s,_=>Op(),Console.WriteLine){SpeechTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Bind();
    void Reload(){s=Reopen();bridge=Bind();}
    QuestEntry Active()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int place,int scene,int obj=0,bool cancel=false,int result=1,int choice=-1)
    {
        var req=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]=op,["seq"]=seq,["npc"]=npc,["eobj"]=obj,
            ["instance"]=place,["scene"]=scene,["cancelled"]=cancel,["result"]=result,["choice"]=choice};
        var r=JsonSerializer.SerializeToNode(bridge.Handle(req));
        reward=r?["reward"];
        return (bool?)r?["accepted"]==true;
    }
    bool Accept(bool cancel=false)=>Send("accept",0,1005116,4170055,0,cancel:cancel);
    bool Report(bool cancel=false)=>Send("complete",255,1005122,4170056,33,cancel:cancel);
    Need(!Accept(true) && !Send("accept",0,1005122,4170056,0) && Accept() && !Accept(),"speech offer");
    Reload();
    Need(Active().Seq==1 && !Report(),"Tataru required");
    zone=140;
    feet=new(-489.8032f,21.4894f,-381.9595f);
    Need(!Send("talk",1,1003785,3985698,2,cancel:true) && Send("talk",1,1003785,3985698,2),"Tataru");
    Need(Active().Seq==2 && Active().Vars.Take(2).All(b=>b==0),"briefing must not count as Limsa");
    var heard=new HashSet<char>();
    foreach(char c in order)
    {
        (int area,int npc,int obj,int site,int scene,System.Numerics.Vector3 point)=c switch
        {
            'a'=>(129,1001029,0,4054953,10,new System.Numerics.Vector3(9.193f,20.9808f,-15.1844f)),
            'g'=>(133,0,2001690,4106969,7,new System.Numerics.Vector3(-49.755f,7.021f,-114.816f)),
            'm'=>(131,0,2001691,4106943,9,new System.Numerics.Vector3(-5.29f,30f,20.6811f)),
            _=>throw new InvalidDataException(order)
        };
        bool Hear(int? row=null,int? head=null,bool cancel=false,int result=1)=>
            Send(obj==0?"talk":"interact",2,npc,row??site,head??scene,obj,cancel,result);
        feet=point;
        Need(!Hear(),"wrong city");
        zone=area;
        feet=point+new System.Numerics.Vector3(9,0,0);
        Need(!Hear(),"remote speech");
        var terrain=manorMaps.Map(area)!.Collision;
        feet=Reimagined.Server.FieldTerritory.Stand(terrain,point,1.5f,2f)
            ?? throw new InvalidDataException("missing speech floor "+site);
        if(area==133 && order=="agm" && job=="PGL")
        {
            // Test a local approach to the Level-only point using the same movement collision.
            var floor=feet;
            bool reached=false;
            foreach(var dir in new[]{System.Numerics.Vector3.UnitX,-System.Numerics.Vector3.UnitX,
                System.Numerics.Vector3.UnitZ,-System.Numerics.Vector3.UnitZ})
            {
                if(Reimagined.Server.FieldTerritory.Stand(terrain,floor+dir*3,1.5f,2f) is not {} from) continue;
                var walk=from;
                for(int i=0;i<60;i++) walk=terrain.Mover.Move(walk,-dir*.05f).Position;
                if(System.Numerics.Vector3.Distance(walk,floor)>.5f) continue;
                feet=walk;
                Console.WriteLine($"PASS speech 4106969 local approach from={from} to={walk} floor={floor}");
                reached=true;
                break;
            }
            Need(reached,"cannot approach Gridania speech");
        }
        Need(!Hear(row:site==4106969?4106943:4106969) && !Hear(head:scene+1) &&
            !Hear(cancel:true) && !Hear(result:0),"wrong speech confirmation "+c);
        Need(Active().Seq==2 && Hear(),"valid speech "+c);
        heard.Add(c);
        Reload();
        Need(!Hear(),"duplicate speech "+c);
        var e=Active();
        if(heard.Count<3)
        {
            int low=heard.Contains('a')?1:0,second=(heard.Contains('g')?16:0)+(heard.Contains('m')?1:0);
            Need(e.Seq==2 && e.Vars[0]==low && e.Vars[1]==second,"three independent city flags "+order);
            zone=212;
            feet=desk;
            Need(!Report(),"incomplete speech route");
        }
        else Need(e.Seq==255,"all speeches heard");
    }
    zone=212;
    feet=desk;
    Need(!Send("complete",255,1005116,4170055,33) && !Send("complete",255,1005122,4170056,33,choice:0)
        && !Report(true) && Active().Seq==255,"co-located receiver and cancel");
    Reload();
    long beforeReport=s.GetInventorySnapshot(Op()).Gil;
    Need(Report() && (long?)reward?["gil"]==968 && !Report(),"speech report once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && !Accept() &&
        s.GetInventorySnapshot(Op()).Gil==beforeReport+968,"speech completion persisted");
    Console.WriteLine($"PASS speeches {job} order={order} flags, reload and reward");
}

QuestCatalog IfritCatalog(bool chain)
{
    Need(manorMaps.RegisterInstance(1045,"w1fa","Ifrit"),"Ifrit terrain");
    if(chain) RecoveryCatalog(true);
    foreach(var k in new[]{"OF_DUTY","OF_DUTY_COMBAT","OF_QB_PROMPT","OF_SCENES_NEW","OF_QUEST_VARS",
        "OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_ROOM_WARP"})
        Environment.SetEnvironmentVariable(k,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Environment.SetEnvironmentVariable("OF_QB_WIRE",null);
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(chain?Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")+",":"")+"65879");
    QuestCatalog Read(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,"ifrit-"+label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    Environment.SetEnvironmentVariable("OF_QB45","0");
    Need(plain.Find(65879)==null && Read("disabled").Find(65879)==null,"QB45 gate");
    Environment.SetEnvironmentVariable("OF_QB45","1");
    Environment.SetEnvironmentVariable("OF_QB_BIND","strict");
    Need(Read("strict").Find(65879)==null,"QB45 data binding only");
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Environment.SetEnvironmentVariable("OF_DUTY_COMBAT","0");
    Need(Read("no-combat").Find(65879)==null,"Ifrit combat required");
    Environment.SetEnvironmentVariable("OF_DUTY_COMBAT","1");
    var cat=Read("on");
    Need(cat.Find(65879) is {IsTrial:true} q && cat.Battles.Served(65879) && cat.ServedFor(q,"instance-duty"),"Ifrit catalog");
    return cat;
}

void IfritRun(string job,QuestCatalog cat,Func<RunService>? resume=null)
{
    const int id=65879,obj=2001592,site=4092602;
    RunService Reopen()=>resume==null?Fresh(job,cat,null,true):resume();
    var s=Reopen();
    if(resume==null) RouteLevel(s,job,20);
    int zone=212;
    System.Numerics.Vector3 feet=new(39.3147f,1.2148f,.823f);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
    long tick=0;
    var duties=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,ifritTrial:true);
    DutyHost Duty()=>new(duties,s,_=>Op(),Console.WriteLine,()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),(zone,-63.15,-25.228,-554.62,0.0));
    });
    var host=Duty();
    JsonNode Send(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=name,["cfc"]=56,["answer"]=answer},++tick))!;
    void Locked()=>Need((string?)Send("register")["reason"]=="duty-locked","early Ifrit registration");
    QuestHost Bridge()=>new(s,_=>Op(),Console.WriteLine){IfritTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var bridge=Bridge();
    void Reload(){s=Reopen();host=Duty();bridge=Bridge();}
    JsonNode? reward=null;
    bool Scene(string op,int seq,int npc,int place,int scene,bool cancel=false)
    {
        var m=new JsonObject{["type"]="quest-op",["questId"]=id,["seq"]=seq,["op"]=op,["npc"]=npc,
            ["scene"]=scene,["instance"]=place,["cancelled"]=cancel,["choice"]=-1};
        if(seq==2){m["questBattleId"]=45;m["eobj"]=obj;}
        var result=JsonSerializer.SerializeToNode(bridge.Handle(m));
        reward=result?["reward"];
        return (bool?)result?["accepted"]==true;
    }
    if(resume==null)
    {
        Locked();
        Need(!Scene("accept",0,1005116,4170055,0,true) && Scene("accept",0,1005116,4170055,0),"Ifrit accept");
        Locked();
        feet=new(-360.8301f,-55.375f,145.4948f);
        Need(!Scene("talk",1,1004584,4163974,2),"wrong zone");
        zone=145;
        Need(!Scene("talk",1,1004584,4163974,8) && Scene("talk",1,1004584,4163974,2) && Seq()==2,"Ifrit briefing");
    }
    else
    {
        zone=145;
        Need(Seq()==2 && s.GetQuestSnapshot(Op()).Completed.Contains(65808),"missing prior exchange");
    }
    Locked();
    No(s.QuestInteract(Op(),id,obj,site),"no waiting shortcut");
    No(s.QuestBattleResult(Op(),id,45,true),"no direct QB45 credit");
    var defs=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!);
    Need(defs[id] is {AllBound:true,Enemies.Count:22,QuestBattleId:45},"QB45 binding");
    var launch=new TownLocation(145,-356.6854,-10.3969,-242.5062,0);
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    var candidate=manorMaps.IfritReturn(3,339,275) ?? throw new InvalidDataException("missing 4165046");
    var captive=candidate.Pop.Position;
    int tries=0;
    foreach(var result in new[]{"lost","timeout","abandoned"}.Concat(Enumerable.Repeat("fight",resume==null?1:3)))
    {
        if(result=="fight") tries++;
        Func<string>? finish=null;
        var battle=new QuestBattleInstanceHost(defs,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
        {
            IfritDestination=new QuestBattleSpot(candidate.Territory,captive.X,captive.Y,captive.Z,candidate.Pop.Facing),
            DutyOn=()=>true,SourceTerritory=()=>zone,
            WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==275 && def.Cfc==339 && story.Enemies.Count==22,"QB45 arena");
                if(result=="fight") finish=StageWithEquipment(s,job,def,story,comp,launch,issueKit:resume==null,attempt:tries);
                return (null,new QuestBattleSpot(145,launch.X,launch.Y,launch.Z,0));
            }
        };
        var station=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=battle};
        bridge.StationBattleCheck=station.BattleCheck;
        bridge.StationBattleEnter=station.BattleEnter;
        feet=new(-356.6854f,-10.3969f,-242.5062f);
        Need(!Scene("battle-enter",2,0,4098710,8) && !Scene("battle-check",2,0,site,2) &&
            Scene("battle-check",2,0,site,8) && battle.TakePendingEnter()==null && Seq()==2,"wait site");
        Need(Scene("battle-enter",2,0,site,8) && battle.TakePendingEnter()!=null && Seq()==2,"QB45 start");
        var outcome=result=="fight"?finish!():result;
        bool win=result=="fight" && outcome=="won";
        Need(result!="fight" || win || (resume!=null && outcome=="lost"),"QB45 outcome "+outcome+" "+job);
        var answer=battle.Result(outcome)!.Value;
        Need(answer.Quest.Count==(win?1:0) && answer.Quest.All(x=>x.Accepted) && battle.Result("won")==null,"QB45 single result");
        var ret=JsonSerializer.SerializeToNode(battle.Return())!;
        Need(battle.Return()==null,"QB45 single return");
        if(win) Need((int)ret["returnTerritory"]! ==146 && Math.Abs((double)ret["x"]!-captive.X)<.01 &&
            Math.Abs((double)ret["y"]!-captive.Y)<.01 && Math.Abs((double)ret["z"]!-captive.Z)<.01,"victory return");
        Reload();
        Need(Seq()==(win?3:2),"ambush reload");
        if(!win) Need((int)ret["returnTerritory"]! ==145 && Math.Abs((double)ret["x"]!-launch.X)<.01,"loss origin");
        Locked();
        if(win) break;
        if(result=="fight") Console.WriteLine($"RETRY ambush {job} failed={tries} saved=2");
    }
    Need(Seq()==3,"QB45 victory missing after "+tries+" attempts "+job);
    Need(manorMaps.IfritReturn(2,339,275)==null && manorMaps.IfritReturn(3,56,1045)==null,"no early captive return");
    var arrival=manorMaps.IfritReturn(Seq(),339,275) ?? throw new InvalidDataException("missing QB45 return");
    Need(arrival.Territory==146 && arrival.Pop.InstanceId==4165046,"captive candidate");
    zone=arrival.Territory;
    feet=arrival.Pop.Position;
    Need(!Scene("talk",3,1005017,4154609,14),"captive far away");
    feet=new(-63.1503f,-25.2275f,-554.6201f);
    Need(Scene("talk",3,1005017,4154609,14) && Seq()==4,"captive briefing");
    Reload();
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(bridge.OnDutyAward(56,host.Active))!["accepted"]!;
    No(s.QuestDutyCleared(Op(),56),"no unsourced Ifrit clear");
    Need(!Credit() && !(bool)JsonSerializer.SerializeToNode(bridge.Handle(new JsonObject
        {["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=56}))!["accepted"]! && Seq()==4,"no direct credit");
    Need((string?)Send("register")["action"]=="ready" && (bool)Send("commence","withdraw")["accepted"]! &&
        host.Active==null && Seq()==4,"withdraw Ifrit");
    void Enter()
    {
        Need((string?)Send("register")["action"]=="ready","ready");
        var enter=Send("commence");
        Need((int)enter["territory"]! ==1045 && enter["party"]!.AsArray().Count==4 && !Credit(),"Ifrit entry");
    }
    Enter();
    Need((int)Send("abandon")["returnTerritory"]! ==146 && Seq()==4,"abandon");
    Enter();
    Need(host.OnInstanceDefeat(275,1185,false,++tick,4126276,207)==null &&
        host.OnInstanceDefeat(1045,1185,true,++tick,4126276,207)==null &&
        host.OnInstanceDefeat(1045,1185,false,++tick,4126284,401)==null &&
        host.OnInstanceDefeat(1045,1185,false,++tick,4126276,401)==null &&
        host.Active!.BossDown(1185)!=null && !Credit() && Seq()==4,"Ifrit placement");
    FightTrial(s,job,host.Active!,56,DutyCatalog.IfritHeld.ToHashSet(),(place,name,basis)=>{
        Need(place==4126276 && name==1185 && basis==207,"Ifrit physical defeat");
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(1045,name,false,++tick,place,basis));
        Need((string?)award?["action"]=="award" && Credit() && !Credit() && Seq()==5,"Ifrit award");
    });
    Need((int)Send("leave")["returnTerritory"]! ==146 && host.Active==null,"trial exit");
    Reload();
    Need(Seq()==5,"Ifrit progress persisted");
    feet=new(-372.7241f,-57.08f,151.0573f);
    Need(!Scene("talk",5,1005156,4184530,40),"no remote debrief");
    zone=145;
    Need(Scene("talk",5,1005156,4184530,40) && Seq()==255,"debrief");
    zone=212;
    feet=new(22.5192f,1f,-2.0043f);
    bool Report(bool cancel=false)=>Scene("complete",255,1005012,4147225,51,cancel);
    Need(!Report(true) && !Scene("complete",255,1005116,4170055,51) && Seq()==255,"report cancelled");
    Reload();
    int ItemCount()=>s.GetInventorySnapshot(Op()).Slots.Where(x=>x.ItemId==4102).Sum(x=>x.Quantity);
    int countBefore=ItemCount();
    long gilBefore=s.GetInventorySnapshot(Op()).Gil;
    Need(Report() && (long?)reward?["gil"]==1245 && (int?)reward?["items"]?[0]?["item"]==4102 && !Report(),"Ifrit report");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && host.Unlocked().Contains(56),"Ifrit saved");
    Need(!Report(),"duplicate after reload");
    Reload();
    Need(s.GetInventorySnapshot(Op()).Gil==gilBefore+1245 && ItemCount()==countBefore+1,"persisted trial reward "+job);
    Console.WriteLine($"PASS Ifrit {job} QB45, CFC56 and report");
}

void CheckIfrit(string job)
{
    const int id=65879, obj=2001592, site=4092602;
    var s=Fresh(job,ifritTrial,oldTable,true);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
    long tick=0;
    DutyHost Duty()=>new(dutyData,s,_=>Op(),_=>{},()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,job=="GLA"?"tank":"damage",snap.Level,DutyHost.UnlockQuests(snap).ToList(),(146,-63.15,-25.228,-554.62,0.0));
    });
    var host=Duty();
    JsonNode Send(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=name,["cfc"]=56,["answer"]=answer},++tick))!;
    void Locked()=>Need((string?)Send("register")["reason"]=="duty-locked","early Ifrit registration");
    Locked();
    Yes(s.QuestAccept(Op(),id,1005116),"Ifrit offer");
    Locked();
    No(s.QuestBattleResult(Op(),id,45,true),"no ambush win during briefing");
    Yes(s.QuestTalk(Op(),id,1004584),"Ifrit briefing");
    Locked();
    No(s.QuestInteract(Op(),id,obj,site),"waiting alone cannot win");
    No(s.QuestDutyCleared(Op(),56),"trial cannot replace ambush");
    No(s.QuestBattleResult(Op(),id,44,true),"wrong battle");
    foreach(var outcome in new[]{"lost","won"})
    {
        var battle=new QuestBattleInstanceHost(ambushBindings,ifritTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
        {
            DutyOn=()=>true,
            EnterWorld=(def,story,comp)=>
            {
                Need(def.TerritoryTypeId==275 && def.HostTerritoryId==145 && def.Cfc==339 &&
                    def.PromptScene==8 && story.Enemies.Count()==22,"ambush instance");
                return (null,new QuestBattleSpot(145,-356.6854,-10.3969,-242.5062,0));
            }
        };
        var st=new StationTrial(StationTrial.Parse(null,"instance",""),ifritTrial,s,_=>Op(),_=>{}) {Instance=battle};
        No(st.BattleCheck(id,45,1005161,0,0),"unconfirmed actor");
        No(st.BattleCheck(id,45,0,obj,0),"missing wait site");
        No(st.BattleEnter(id,45,0,obj,4098710),"battle start is not wait site");
        Yes(st.BattleCheck(id,45,0,obj,site),"wait prompt");
        Need(Seq()==2 && battle.TakePendingEnter()==null,"check only");
        Yes(st.BattleEnter(id,45,0,obj,site),"enter ambush");
        Need(Seq()==2 && battle.TakePendingEnter()!=null,"no early ambush credit");
        var result=battle.Result(outcome)!.Value;
        Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted),"ambush result");
        Need(battle.Result("won")==null && battle.Return()!=null,"one result and return");
        s=Fresh(job,ifritTrial,oldTable,true);
        host=Duty();
        Need(Seq()==(outcome=="won"?3:2),"ambush restart");
        Locked();
    }
    No(s.QuestDutyCleared(Op(),56),"need captive briefing");
    Yes(s.QuestTalk(Op(),id,1005017),"captive briefing");
    No(s.QuestBattleResult(Op(),id,45,true),"ambush cannot replace trial");
    No(s.QuestDutyCleared(Op(),339),"quest battle CFC cannot replace trial");
    No(s.QuestTalk(Op(),id,1005018),"entry npc cannot substitute for clear");
    Need(Seq()==4 && (string?)Send("register")["action"]=="ready","Ifrit unlocked");
    Need((bool)Send("commence","withdraw")["accepted"]! && host.Active==null && Seq()==4,"withdraw Ifrit");
    Need((string?)Send("register")["action"]=="ready","Ifrit retry");
    var enter=Send("commence");
    Need((string?)enter["action"]=="enter" && (int)enter["territory"]! ==1045 && enter["party"]!.AsArray().Count==4,"Ifrit entry");
    Need(host.OnInstanceDefeat(275,1185,false,++tick)==null && host.OnInstanceDefeat(1045,1185,true,++tick)==null &&
        host.OnInstanceDefeat(1045,992,false,++tick)==null && Seq()==4,"wrong instance, retreat or ambush boss");
    var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(1045,1185,false,++tick))!;
    Need((string?)award["action"]=="award" && (int)award["cfc"]! ==56 && host.Active?.Phase==DutyPhase.Cleared,"Ifrit award");
    var quests=new QuestHost(s,_=>Op(),_=>{});
    JsonNode Credit()=>JsonSerializer.SerializeToNode(quests.Handle(new JsonObject
        {["type"]="quest-op",["ctx"]=0L,["op"]="duty-cleared",["cfcId"]=(int)award["cfc"]!}))!;
    Need((bool)Credit()["accepted"]! && !(bool)Credit()["accepted"]! && Seq()==5,"single Ifrit clear");
    var exit=Send("leave");
    Need((string?)exit["action"]=="return" && (int)exit["returnTerritory"]! ==146 && host.Active==null,"Ifrit return");
    s=Fresh(job,ifritTrial,oldTable,true);
    Need(Seq()==5,"Ifrit progress persisted");
    No(s.QuestComplete(Op(),id,1005012,-1),"need camp report");
    Yes(s.QuestTalk(Op(),id,1005156),"camp debrief");
    Yes(s.QuestComplete(Op(),id,1005012,-1),"Ifrit report");
    s=Fresh(job,plain,oldTable,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && Duty().Unlocked().Contains(56),"Ifrit stays unlocked");
}

void CheckBattle44(RunService s,string job,QuestCatalog cat)
{
    const int id=66196, npc=1004621, site=4088929;
    var dir=Path.Combine(root,"data/original-client/quest-battles");
    var defs=QuestBattleInstanceDef.Load(Path.Combine(dir,"instance-bindings.json"));
    Need(defs[id] is {QuestBattleId:44,HostTerritoryId:130,TerritoryTypeId:274,Cfc:338,LevelSync:21,
        PromptSeq:4,BattleSeq:5,PromptScene:10,AllBound:true,Enemies.Count:3},"QB44 layout");
    int seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    int source=140;
    var launch=new TownLocation(130,23.117,6.973,-86.504,0);
    Func<string>? finish=null;
    bool play=false;
    var host=new QuestBattleInstanceHost(defs,cat,s,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true, SourceTerritory=()=>source,
        WavesOf=qb=>QuestBattleInstanceHost.FileWaves(dir,qb),
        EnterWorld=(def,story,comp)=>
        {
            Need(!comp && story.Enemies.Count==3 && launch.TerritoryId==def.HostTerritoryId,"solo QB44");
            if(play) finish=StageWaves(s,job,def,story,comp,launch);
            return (null,new QuestBattleSpot(130,launch.X,launch.Y,launch.Z,0));
        }
    };
    var st=new StationTrial(new(false,StationTrial.BattleInstance),cat,s,_=>Op(),Console.WriteLine){Instance=host};
    No(st.BattleEnter(id,44,npc,0,site),"wrong QB44 source");
    source=130;
    No(st.BattleCheck(id,44,npc,0,site+1),"wrong QB44 placement");
    No(st.BattleEnter(id,44,1002285,0,3921235),"guard cannot start QB44");
    No(st.BattleCheck(id,44,0,2001854,0),"unconfirmed object");
    var bridge=new QuestHost(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>source};
    var direct=JsonSerializer.SerializeToNode(bridge.Handle(new JsonObject
        {["type"]="quest-op",["op"]="battle-result",["questId"]=id,["questBattleId"]=44,["won"]=true}))!;
    Need(!(bool)direct["accepted"]! && seq()==4,"no direct battle message");
    No(s.QuestTalk(Op(),id,npc),"prompt cannot complete by talk");
    No(s.QuestInteract(Op(),id,2001854),"no object shortcut");
    No(s.QuestBattleResult(Op(),id,44,true),"no direct victory at prompt");
    Yes(st.BattleCheck(id,44,npc,0,site),"check at town");
    Need(seq()==4 && host.TakePendingEnter()==null,"prompt without commit");
    foreach(var rejected in new[]{"lost","timeout","abandoned"})
    {
        Yes(st.BattleEnter(id,44,npc,0,site),"QB44 retry");
        Need(host.TakePendingEnter()!=null && host.Result(rejected)!.Value.Quest.Count==0 &&
            host.Result("won")==null && host.Return()!=null && seq()==4,"no credit after "+rejected);
    }
    play=true;
    Yes(st.BattleEnter(id,44,npc,0,site),"QB44 world");
    Need(seq()==4 && host.TakePendingEnter()!=null && finish!=null,"pending victory");
    var outcome=finish!();
    Need(outcome=="won","QB44 field outcome "+outcome);
    var result=host.Result(outcome)!.Value;
    Need(result.Quest.Count==1 && result.Quest.Single().Accepted && host.Result(outcome)==null &&
        host.Return()!=null && seq()==255,"QB44 once");
}

void CheckFirstDungeon(string job,QuestCatalog cat,int cfc)
{
    var (id,territory,wait,nameId,placement,basisId,issuer,desk,reportScene,city,outside)=cfc switch
    {
        4=>(65781,1036,4,1206,3978771,417,1000972,1673081,21,128,138),
        2=>(66213,1037,2,73,1332316,76,1000100,1140490,14,132,148),
        3=>(66196,1038,3,101,2790304,112,1001353,3146810,13,130,140),
        _=>throw new ArgumentOutOfRangeException(nameof(cfc))
    };
    bool tomb=cfc==2, copper=cfc==3;
    var s=Fresh(job,cat,null,true);
    if(cfc==4) EquipTrialKit(s,job,15);
    int zone=city;
    long tick=0;
    var duties=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,sastashaTrial:true,tamTaraTrial:tomb,copperbellTrial:copper);
    var host=new DutyHost(duties,s,_=>Op(),Console.WriteLine,()=>
    {
        var snap=s.GetQuestSnapshot(Op());
        return (job,skills.Job(job).PartyRole,snap.Level,DutyHost.UnlockQuests(snap).ToList(),(zone,2.5,3.5,-4.5,1.5));
    });
    var bridge=new QuestHost(s,_=>Op(),Console.WriteLine){CurrentTerritory=()=>zone};
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    JsonNode Send(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
        {["type"]="duty-op",["op"]=name,["cfc"]=cfc,["answer"]=answer,["kind"]="boss-down",["bnpcName"]=nameId},++tick))!;
    bool Scene(string op,int seq,int npc,int site,int scene)
    {
        var request=new JsonObject {["type"]="quest-op",["op"]=op,["seq"]=seq,["questId"]=id,["npc"]=npc,
            ["instance"]=site,["scene"]=scene,["choice"]=-1};
        return (bool?)JsonSerializer.SerializeToNode(bridge.Handle(request))?["accepted"]==true;
    }
    Need(Scene("accept",0,issuer,desk,0),"dungeon offer "+id);
    foreach(var (seq,npc,site,scene,area) in copper?new[]{(1,1004621,4088929,2,130),(2,1002285,3921235,3,140)}:tomb?new[]{(1,1004612,4084697,2,148)}:new[]{(1,1003621,4203677,2,129),(2,1017075,6238941,3,138),(3,1004472,4082815,5,138)})
    {
        zone=area;
        Need((string?)Send("register")["reason"]=="duty-locked" && !Scene("talk",seq,npc,site+1,scene) &&
            Seq()==seq && Scene("talk",seq,npc,site,scene),"briefing "+seq);
    }
    bool Credit()=> (bool)JsonSerializer.SerializeToNode(bridge.OnDutyAward(cfc,host.Active))!["accepted"]!;
    var unbound=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties")).Duties[cfc];
    var unrelated=new DutySession(unbound,1,[],(outside,0,0,0,0));
    Need(unrelated.Enter(++tick)==null && unrelated.BossDown(nameId)==null && unrelated.Phase==DutyPhase.Cleared &&
        !(bool)JsonSerializer.SerializeToNode(bridge.OnDutyAward(cfc,unrelated))!["accepted"]!,"unbound clear blocked");
    No(s.QuestDutyCleared(Op(),cfc),"missing duty session "+id);
    No(s.QuestDutyCleared(Op(),cfc,unrelated),"unbound duty session "+id);
    Need(Seq()==wait && !Credit() && !(bool)JsonSerializer.SerializeToNode(bridge.Handle(new JsonObject
        {["type"]="quest-op",["op"]="duty-cleared",["cfcId"]=cfc}))!["accepted"]!,"no direct clear");
    Need((string?)Send("register")["action"]=="ready" && (bool)Send("commence","withdraw")["accepted"]! &&
        host.Active==null && Seq()==wait,"withdraw");
    void Enter()
    {
        Need((string?)Send("register")["action"]=="ready","ready");
        var entered=Send("commence");
        Need((int)entered["territory"]! ==territory && entered["party"]!.AsArray().Count==4 && !Credit(),"dungeon start");
    }
    Enter();
    Need((int)Send("abandon")["returnTerritory"]! ==outside && Seq()==wait,"abandon");
    Enter();
    Need((string?)Send("event")["reason"]==(copper?"copperbell-placement-required":tomb?"tam-tara-placement-required":"sastasha-placement-required") &&
        host.OnInstanceDefeat(territory,nameId,true,++tick,placement,basisId)==null &&
        host.OnInstanceDefeat(tomb?1036:1037,nameId,false,++tick,placement,basisId)==null &&
        host.OnInstanceDefeat(territory,nameId,false,++tick,placement+1,basisId)==null &&
        host.OnInstanceDefeat(territory,nameId,false,++tick,placement,basisId+1)==null &&
        host.Active!.BossDown(nameId)!=null && !Credit() && Seq()==wait,"reject unverified final");
    HashSet<long> held=[];
    if(cfc==4)
    {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/duties/director-4.json")));
        held=doc.RootElement.GetProperty("held").EnumerateArray().Select(x=>x.GetInt64()).ToHashSet();
        Need(held.Count==17 && held.Contains(3978771),"director roster");
    }
    FightTrial(s,job,host.Active!,cfc,held,(site,name,basis)=>{
        Need(site==placement && name==nameId && basis==basisId,"exact final");
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(territory,name,false,++tick,site,basis));
        Need((string?)award?["action"]=="award" && Credit() && !Credit() && Seq()==(copper?4:255),"terminal award once");
    });
    bool Report()=>Scene("complete",255,issuer,desk,reportScene);
    Need((int)Send("leave")["returnTerritory"]! ==outside && !Credit() && !Report(),"exit");
    zone=city;
    if(copper)
    {
        Need(!Report() && Seq()==4,"duty alone cannot report");
        CheckBattle44(s,job,cat);
        Need(Seq()==255,"battle credit");
    }
    Need(Report() && !Report(),"report once");
    s=Fresh(job,cat,null,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id),"persisted");
    if(copper)
    {
        Yes(s.QuestAccept(Op(),66045,1001353),"Scions offer");
        Yes(s.QuestTalk(Op(),66045,1004603),"Scions contact");
        Yes(s.QuestComplete(Op(),66045,1005012,0),"Scions report");
        Yes(s.QuestAccept(Op(),66046,1003783),"Camp offer");
        Yes(s.QuestTalk(Op(),66046,1005015),"Camp contact");
        Yes(s.QuestComplete(Op(),66046,1003929,-1),"Camp report");
        var progress=Fresh(job,cat,null,true).GetQuestSnapshot(Op());
        Need(progress.Active.Count==0 && new[]{65781,66212,66213,66214,66196,66045,66046}.All(progress.Completed.Contains),
            "seven quests across three dungeons");
        Console.WriteLine($"PASS Copperbell {job} verified death, QB44 and 66046");
        return;
    }
    if(tomb)
    {
        Yes(s.QuestAccept(Op(),66214,1000100),"desert work offer");
        s.AttachTravel(TravelCatalog.Load(Path.Combine(root,"data/original-client/travel")));
        var feet=new TownLocation(132,29.038,-19.028,105.486,0);
        long gil=s.TravelSync(Op()).Gil;
        var paid=Op();
        for(int i=0;i<2;i++)
            Need(s.CityFlight(paid,131103,1141020,feet,true) is {Accepted:true,Territory:130,Fee:120},"desert flight");
        Need(s.TravelSync(Op()).Gil==gil-120,"desert fare once");
        No(s.QuestComplete(Op(),66214,1000100,-1),"wrong desert recipient");
        var reward=s.QuestComplete(Op(),66214,1001353,-1);
        Yes(reward,"desert work");
        Need(reward.Reward is {Gil:197,Items.Count:0},"desert rewards");
        s=Fresh(job,cat,null,true);
        var saved=s.GetQuestSnapshot(Op());
        Need(new[]{65781,66212,66213,66214}.All(saved.Completed.Contains) &&
            !s.QuestComplete(Op(),66214,1001353,-1).Accepted,"dungeon chain persisted");
        Console.WriteLine($"PASS Tam-Tara {job} verified death, exit, report and 66214");
        return;
    }
    Yes(s.QuestAccept(Op(),66212,1000972),"next city offer");
    s.AttachTravel(TravelCatalog.Load(Path.Combine(root,"data/original-client/travel")));
    var ticket=new TownLocation(128,-25.925,92.002,-3.677,0);
    long wallet=s.TravelSync(Op()).Gil;
    Need(!s.CityFlight(Op(),131106,4081477,ticket,true).Accepted,"no pass from sea work alone");
    // The fixture grants only the originating quest. Add the matching envoy before testing the paid route.
    s.QuestGrant(Op(),[job is "PGL" or "GLA" or "THM"?66064:job is "MRD" or "ACN"?66082:66043]);
    var buy=Op();
    for(int i=0;i<2;i++)
        Need(s.CityFlight(buy,131106,4081477,ticket,true) is {Accepted:true,Territory:132,Fee:120},"forest flight");
    Need(s.TravelSync(Op()).Gil==wallet-120,"forest fare once");
    No(s.QuestComplete(Op(),66212,1000972,-1),"wrong forest recipient");
    var report=s.QuestComplete(Op(),66212,1000100,-1);
    Yes(report,"forest work");
    Need(report.Reward is {Gil:239,Items.Count:2} && report.Reward.Items.Contains(new QuestRewardItemDef(4552,3)) &&
        report.Reward.Items.Contains(new QuestRewardItemDef(4555,3)),"forest rewards");
    s=Fresh(job,cat,null,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(66212) && !s.QuestComplete(Op(),66212,1000100,-1).Accepted,"forest paid once");
    Console.WriteLine($"PASS Sastasha {job} verified death, exit, report and 66212");
}

void CheckDuties(string job,IReadOnlyDictionary<int,QuestBattleInstanceDef> battles,QuestCatalog dutyTrial)
{
    var opening=DutyCatalog.Load(Path.Combine(root,"data/original-client/duties"),false,sastashaTrial:true,tamTaraTrial:true,copperbellTrial:true);
    var s=Fresh(job,dutyTrial,oldTable,true);
    s.GrantCareerExperience(Op(),job,Enumerable.Range(1,16).Sum(RunService.CareerExperienceToNext));
    long tick=0;
    foreach(var (id,cfc,issuer,steps,zone,territory,boss,next) in new[]{
        (65781,4,1000972,new[]{1003621,1017075,1004472},138,1036,1206,255),
        (66213,2,1000100,new[]{1004612},148,1037,73,255),
        (66196,3,1001353,new[]{1004621,1002285},140,1038,101,4)})
    {
        var host=new DutyHost(opening,s,_=>Op(),_=>{},()=>
        {
            var snap=s.GetQuestSnapshot(Op());
            return (job,job=="GLA"?"tank":"damage",snap.Level,DutyHost.UnlockQuests(snap).ToList(),
                    (zone,2.5,3.5,-4.5,1.5));
        });
        JsonNode Send(string name,string? answer=null)=>JsonSerializer.SerializeToNode(host.Handle(new JsonObject
            {["type"]="duty-op",["op"]=name,["cfc"]=cfc,["answer"]=answer},++tick))!;
        int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
        Need((string?)Send("register")["reason"]=="duty-locked","not unlocked before quest");
        Yes(s.QuestAccept(Op(),id,issuer),"duty offer "+id);
        No(s.QuestDutyCleared(Op(),cfc),"premature duty credit");
        foreach(var npc in steps)
        {
            Need((string?)Send("register")["reason"]=="duty-locked","briefing not finished "+id);
            Yes(s.QuestTalk(Op(),id,npc),"duty briefing "+npc);
        }
        int waiting=steps.Length+1;
        Need(Seq()==waiting,"duty stage");
        No(s.QuestComplete(Op(),id,issuer,-1),"report before clear");
        Need((string?)Send("register")["action"]=="ready","first registration");
        Need((bool)Send("commence","withdraw")["accepted"]! && host.Active==null && Seq()==waiting,"withdrawal");
        Need((string?)Send("register")["action"]=="ready","second registration");
        var enter=Send("commence");
        Need((string?)enter["action"]=="enter" && (int)enter["territory"]! == territory &&
            enter["party"]!.AsArray().Count==4,"duty entry");
        Need(host.OnInstanceDefeat(territory+1,boss,false,++tick)==null &&
            host.OnInstanceDefeat(territory,boss,true,++tick)==null,"wrong territory and retreat");
        foreach(var mid in opening.Duties[cfc].Bosses.Where(b=>b.Role=="mid"))
        {
            var status=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(territory,mid.BNpcNameId,false,++tick));
            Need((string?)status?["action"]=="state" && Seq()==waiting,"mid boss");
        }
        var final=opening.Duties[cfc].Bosses.Single(b=>b.Role=="final").RequiredSpawn;
        var award=JsonSerializer.SerializeToNode(host.OnInstanceDefeat(territory,boss,false,++tick,final?.Instance??0,final?.Base??0))!;
        Need((string?)award["action"]=="award" && (string?)award["op"]=="event" &&
             (int)award["cfc"]! == cfc && host.Active?.Phase==DutyPhase.Cleared,"boss award");
        var quests=new QuestHost(s,_=>Op(),_=>{});
        JsonNode Credit()=>JsonSerializer.SerializeToNode(quests.Handle(new JsonObject
            {["type"]="quest-op",["ctx"]=0L,["op"]="duty-cleared",["cfcId"]=(int)award["cfc"]!}))!;
        var credit=cfc is 2 or 3 or 4?JsonSerializer.SerializeToNode(quests.OnDutyAward(cfc,host.Active))!:Credit();
        Need((bool)credit["accepted"]! && credit["updated"]!.AsArray().Count==1 && Seq()==next,"award advances "+id);
        Need(host.OnInstanceDefeat(territory,boss,false,++tick)==null && !(bool)Credit()["accepted"]!,"one clear");
        var exit=Send("leave");
        Need((string?)exit["action"]=="return" && (int)exit["returnTerritory"]! == zone &&
             (double)exit["x"]! == 2.5 && host.Active==null,"return to origin");
        s=Fresh(job,dutyTrial,oldTable,true);
        Need(Seq()==next,"duty progress persisted");
        if(id==66196)
        {
            No(s.QuestComplete(Op(),id,issuer,-1),"copperbell needs follow-up");
            No(s.QuestDutyCleared(Op(),cfc),"duty cannot finish QB44");
            No(s.QuestBattleResult(Op(),id,44,true),"no direct result at prompt");
            var battle=new QuestBattleInstanceHost(battles,dutyTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
            {
                DutyOn=()=>true,
                EnterWorld=(def,story,comp)=>
                {
                    Need(def.TerritoryTypeId==274 && def.HostTerritoryId==130 && def.Cfc==338 &&
                         story.Enemies.Count()==3,"QB44 instance");
                    return (null,new QuestBattleSpot(130,1,2,3,0.5));
                }
            };
            var st=new StationTrial(StationTrial.Parse(null,"instance",""),dutyTrial,s,_=>Op(),_=>{}) {Instance=battle};
            No(st.BattleEnter(id,44,1002285,0,0),"duty guard cannot start QB44");
            No(st.BattleCheck(id,44,0,2001854,0),"unconfirmed object");
            Yes(st.BattleCheck(id,44,1004621,0,0),"post-duty prompt");
            Need(Seq()==4 && battle.TakePendingEnter()==null,"QB44 check only");
            foreach(var outcome in new[]{"lost","won"})
            {
                Yes(st.BattleEnter(id,44,1004621,0,0),"QB44 enter");
                Need(Seq()==4 && battle.TakePendingEnter()!=null,"QB44 no early credit");
                var result=battle.Result(outcome)!.Value;
                Need(result.Quest.Count==(outcome=="won"?2:0) && result.Quest.All(x=>x.Accepted),"QB44 result");
                Need(battle.Return()!=null && Seq()==(outcome=="won"?255:4),"QB44 retry");
            }
            Yes(s.QuestComplete(Op(),id,issuer,-1),"copperbell report");
            s=Fresh(job,plain,oldTable,true);
            Yes(s.QuestAccept(Op(),66045,1001353),"66045 offer");
            Yes(s.QuestTalk(Op(),66045,1004603),"66045 talk");
            Yes(s.QuestComplete(Op(),66045,1005012,0),"66045 report");
            Yes(s.QuestAccept(Op(),66046,1003783),"66046 offer");
            Yes(s.QuestTalk(Op(),66046,1005015),"66046 talk");
            Yes(s.QuestComplete(Op(),66046,1003929,-1),"66046 report");
            var saved=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
            Need(saved.Active.Count==0 && new[]{66196,66045,66046}.All(saved.Completed.Contains),"post QB44 reload");
            continue;
        }
        Yes(s.QuestComplete(Op(),id,issuer,-1),"duty report");
        int link=id==65781?66212:66214;
        Yes(s.QuestAccept(Op(),link,issuer),"next city");
        Yes(s.QuestComplete(Op(),link,id==65781?1000100:1001353,-1),"next city report");
    }
}

// Run from the persisted banquet reward. Only approach and the travel callback are synthetic.
void CheckUldahEnvoy(string job,QuestCatalog cat)
{
    const int id=66064;
    Need(plain.Find(id)==null && cat.Find(id)?.IsTrial==true,"envoy trial isolated");
    var desk=RoomWarpHost.Load(root);
    var travel=TravelCatalog.Load(Path.Combine(root,"data/original-client/travel"));
    var run=Fresh(job,cat,null,true);
    QuestEntry Entry()=>run.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    void Attach()
    {
        desk.AttachEnvoy(run);
        run.AttachTravel(travel);
    }
    void Reload()
    {
        run=Fresh(job,cat,null,true);
        Attach();
    }
    No(run.QuestAccept(Op(),id,1004004),"ship host required");
    Attach();
    No(run.QuestAccept(Op(),66209,1002829),"no early sea work");
    Yes(run.QuestAccept(Op(),id,1004004),"Raubahn");
    void Fly(int seq)
    {
        var leg=RunService.EnvoyLeg(id,seq)!;
        int scene=seq==3?8:30;
        var start=new RoomWarpState(leg.From,seq==3?new(-45.336f,84.112f,-.783f):new(-11.105f,92.043f,17.185f),
            false,false,false,false,false,new HashSet<int>{66088});
        var at=start;
        var target=seq==3?new TownLocation(128,-12.692,91.5,-7.603,2.75875):new TownLocation(132,35.113,-19,104.571,3.133);
        var stamp=run.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[id];
        long wallet=run.TravelSync(Op()).Gil;
        int attempts=0;
        var ports=new RoomWarpPorts(()=>at,(dest,x,y,z,rot,why)=>{
            Need(dest==target.TerritoryId && Math.Abs(x-target.X)<.001 && Math.Abs(y-target.Y)<.001 &&
                 Math.Abs(z-target.Z)<.001 && Math.Abs(rot-target.Facing)<.001,"wrong arrival");
            return ++attempts>1 && run.SaveTownLocation("test-owner","test-character",new TownLocation(dest,x,y,z,rot));
        },_=>throw new Exception("same zone"),_=>{},_=>{});
        QuestOutcome? Send(int site,int sc)=>desk.FlyEnvoy(run,Op(),stamp,site,sc,manorMaps!,ports,id);
        int plank=leg.Placement;
        No(run.QuestInteract(Op(),id,leg.Object,plank),"click is not arrival");
        foreach(var bad in new[]{start with {Feet=default},start with {InCombat=true},start with {Mounted=true},
            start with {ZonePending=true},start with {Territory=leg.To}})
        {
            at=bad;
            Need(Send(plank,scene)==null,"invalid boarding state");
        }
        at=start;
        Need(Send(plank,scene-1)==null && Send(seq==3?4103568:4103502,scene)==null && attempts==0,"wrong plank");
        Need(Send(plank,scene)==null && attempts==1 && Entry().Seq==seq,"failed transfer");
        No(run.QuestEnvoyArrival(Op(),id),"no receipt after refusal");
        Need(Send(plank,scene)?.Accepted==true && attempts==2,"confirmed transfer");
        Reload();
        var entry=Entry();
        Need(entry.Seq==seq+1 && entry.Counters["UI8BL"]==1 && entry.Counters["UI8BH"]==(seq==3?1:0) &&
            run.GetCharacter("test-owner","test-character").Career.TownLocation?.TerritoryId==leg.To &&
            run.TravelSync(Op()).Gil==wallet,"persisted free trip");
        No(run.QuestEnvoyArrival(Op(),id),"no replay");
        Need(Send(plank,scene)==null && attempts==2,"stale boarding");
    }
    void Deliver(int seq,int npc,int zone,int item,int site,int scene)
    {
        int current=130;
        var bridge=new QuestHost(run,_=>Op(),_=>{}){CurrentTerritory=()=>current};
        bool Send(int letter,int answer=1,bool cancel=false,int offset=0)
        {
            var msg=new JsonObject{["type"]="quest-op",["questId"]=id,["op"]="hand-over",["seq"]=seq,["npc"]=npc,
                ["instance"]=site+offset,["scene"]=scene,["cancelled"]=cancel,["raw"]=new JsonArray(answer),
                ["items"]=new JsonArray(new JsonObject{["eventItemId"]=letter,["count"]=1})};
            return (bool?)JsonSerializer.SerializeToNode(bridge.Handle(msg))?["accepted"]==true;
        }
        Need(!Send(item),"wrong city");
        current=zone;
        Need(!Send(item,0) && !Send(item,cancel:true) && !Send(item,offset:1) &&
            !Send(seq==5?2000446:2000445) && Entry().Seq==seq,"wrong letter or cancelled");
        Need(Send(item) && !Send(item),"exactly one letter");
        Reload();
        var saved=Entry();
        Need(saved.Seq==(seq==5?6:255) && saved.Counters.GetValueOrDefault("UI8BH")==0 &&
            saved.Counters["UI8BL"]==(seq==5?1:0),"saved letter counters");
    }
    Yes(run.QuestTalk(Op(),id,1001353),"briefing");
    Yes(run.QuestTalk(Op(),id,1004433),"first desk");
    Fly(3);
    Yes(run.QuestTalk(Op(),id,1002693),"storm");
    No(run.QuestTalk(Op(),id,1001029),"no skipped appraisal");
    Deliver(5,1001029,129,2000445,4054953,16);
    Yes(run.QuestTalk(Op(),id,1002695),"second desk");
    Fly(7);
    Yes(run.QuestTalk(Op(),id,1002830),"serpent");
    No(run.QuestComplete(Op(),id,1000460,-1),"final letter required");
    var deskFeet=new TownLocation(132,29.038,-19.028,105.486,0);
    Need(!run.CityFlight(Op(),131104,1141020,deskFeet,true).Accepted,"no early pass");
    Deliver(255,1000460,133,2000446,3854439,42);
    var pay=run.QuestComplete(Op(),id,1000460,-1);
    Yes(pay,"envoy report");
    Need(pay.Reward is {Gil:286,Exp:>0} && pay.Reward.Items.Contains(new QuestRewardItemDef(6213,1)),"model");
    Reload();
    Yes(run.QuestAccept(Op(),66209,1002829),"sea work");
    long balance=run.TravelSync(Op()).Gil;
    Need(run.CityFlight(Op(),131104,1141020,deskFeet,false) is {Accepted:true,Fee:120} &&
        run.TravelSync(Op()).Gil==balance,"quote");
    var buy=Op();
    for(int n=0;n<2;n++) Need(run.CityFlight(buy,131104,1141020,deskFeet,true) is {Accepted:true,Territory:128,Fee:120},"paid flight");
    Reload();
    Need(run.TravelSync(Op()).Gil==balance-120 && run.TravelSync(Op()).Territory==128,"one fare");
    int pick=job switch {"GLA"=>3026,"PGL"=>3022,_=>3024};
    No(run.QuestComplete(Op(),66209,1000972,-1),"choice required");
    var result=run.QuestComplete(Op(),66209,1000972,pick);
    Yes(result,"sea work reward");
    Need(result.Reward is {Gil:286,Items.Count:2} && result.Reward.Items.Contains(new QuestRewardItemDef(4570,3)) &&
        result.Reward.Items.Contains(new QuestRewardItemDef(pick,1)),"sea work items");
    Reload();
    No(run.QuestComplete(Op(),66209,1000972,pick),"one reward");
    Need(run.GetQuestSnapshot(Op()).Completed.ToHashSet().IsSupersetOf(new[]{66087,66177,66088,66064,66209}),"chain saved");
    Console.WriteLine($"PASS 66064 {job} free legs 130/128/132, both letters, return fare 120, 66209 reward {pick}");
}

void CheckEnvoy(string job)
{
    const int id=66064;
    var s=Fresh(job,envoyCat,oldTable,true);
    RunService.EnvoyArrival? receipt=null;
    void Attach()=>s.AttachEnvoyArrivals((op,qid)=>receipt,true);
    No(s.QuestAccept(Op(),id,1004004),"flight host missing");
    Attach();
    var accept=Op();
    Yes(s.QuestAccept(accept,id,1004004),"envoy after banquet");
    void Fly(int n)
    {
        var leg=RunService.EnvoyLeg(id,n)!;
        var flight=new RunService.EnvoyArrival(accept.OwnerId,accept.CharacterId,accept.Id,leg,true);
        void Locate(int zone)=>s.SaveTownLocation(accept.OwnerId,accept.CharacterId,new TownLocation(zone,1,2,3,0));
        QuestOutcome Send(RunService.EnvoyArrival a)
        {
            receipt=a;
            return s.QuestEnvoyArrival(Op(),id);
        }
        Locate(leg.From);
        No(s.QuestInteract(Op(),id,leg.Object,leg.Placement),"interaction alone is not arrival");
        No(Send(flight with {Arrived=false}),"cancel");
        No(Send(flight),"still in origin");
        Locate(129);
        No(Send(flight),"wrong zone");
        Locate(leg.To);
        No(Send(flight with {Owner="other"}),"foreign owner");
        No(Send(flight with {Acceptance="old"}),"prior attempt");
        No(Send(flight with {Flight=leg with {Placement=leg.Placement+1}}),"wrong gangplank");
        No(Send(flight with {Flight=RunService.EnvoyLeg(id,10-n)!}),"wrong leg");
        receipt=flight;
        var arrived=Op();
        Yes(s.QuestEnvoyArrival(arrived,id),"confirmed flight");
        s=Fresh(job,envoyCat,oldTable,true);
        Attach();
        Yes(s.QuestEnvoyArrival(arrived,id),"same operation after reload");
        No(Send(flight),"duplicate arrival");
        var entry=s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
        Need(entry.Seq==n+1 && entry.Counters["UI8BH"]==(n==3?1:0) && entry.Counters["UI8BL"]==1,"letters after flight");
    }
    Yes(s.QuestTalk(Op(),id,1001353),"envoy briefing");
    Yes(s.QuestTalk(Op(),id,1004433),"first check-in");
    Fly(3);
    Yes(s.QuestTalk(Op(),id,1002693),"storm reception");
    No(s.QuestInteract(Op(),id,2001676),"nearby object cannot appraise");
    No(s.QuestTalk(Op(),id,1001029),"show letter first");
    No(s.QuestHandOver(Op(),id,1000460),"wrong recipient");
    Yes(s.QuestHandOver(Op(),id,1001029),"first appraisal");
    No(s.QuestHandOver(Op(),id,1001029),"duplicate appraisal");
    Yes(s.QuestTalk(Op(),id,1002695),"second check-in");
    Fly(7);
    Yes(s.QuestTalk(Op(),id,1002830),"serpent reception");
    No(s.QuestComplete(Op(),id,1000460,-1),"second letter required");
    Yes(s.QuestHandOver(Op(),id,1000460),"second appraisal");
    s=Fresh(job,envoyCat,oldTable,true);
    Yes(s.QuestComplete(Op(),id,1000460,-1),"envoy report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),66209,1002829),"sea city work");
    Yes(s.QuestComplete(Op(),66209,1000972,0),"sea city work reward");
    var done=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(done.Active.Count==0 && done.Completed.Contains(id) && done.Completed.Contains(66209),"envoy chain persisted");
}

void CheckBanquet(string job,QuestCatalog cat)
{
    const int id=66088, guard=1001821, ear=4196;
    var s=Fresh(job,cat,oldTable,true);
    SlotChange Earring()=>s.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==ear);
    var bag=Earring();
    Need(bag.Container!=1000 && bag.Quantity==1,"66177 pays one earring");
    Yes(s.QuestAccept(Op(),id,1001353),"banquet offer");
    No(s.QuestTalk(Op(),id,1004093),"recovery NPC is not the guard");
    Need(s.QuestTalk(Op(),id,guard).Reason=="quest-earring-not-equipped","owning is not wearing");
    No(s.QuestComplete(Op(),id,1004004,-1),"cannot report before admission");
    void Move(int container,int slot)
    {
        var src=Earring();
        var moved=s.InventoryOperate(Op(),new InventoryRequest("move",src.Container,src.Slot,
            SrcItem:ear,DstContainer:container,DstSlot:slot));
        Need(moved.Result.Accepted,"earring move: "+moved.Result.Reason);
    }
    Move(1000,8);
    Move(bag.Container,bag.Slot);
    No(s.QuestTalk(Op(),id,guard),"removed before admission");
    Move(1000,8);
    s=Fresh(job,cat,oldTable,true);
    Need(Earring() is {Container:1000,Slot:8},"equipped after reload");
    Yes(s.QuestTalk(Op(),id,guard),"admission");
    No(s.QuestTalk(Op(),id,guard),"duplicate admission");
    Yes(s.QuestComplete(Op(),id,1004004,-1),"banquet report");
    s=Fresh(job,plain,oldTable,true);
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(id) && Earring().Container==1000,"earring retained");
}

void CheckShadow(string job)
{
    const int id=66087, site=2001427, placement=3978247;
    var s=Fresh(job,shadowCat,oldTable,true);
    Yes(s.QuestAccept(Op(),id,1001353),"shadow offer");
    No(s.QuestHandOver(Op(),id,1004005),"letter wrong NPC");
    Yes(s.QuestHandOver(Op(),id,1004002),"Owyne letter");
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
    Need(Seq()==2,"wait after letter");
    No(s.QuestTalk(Op(),id,1004002),"reminder cannot advance");
    var aid=new StationTrial(StationTrial.Parse(null,"aid-win",""),shadowCat,s,_=>Op(),_=>{});
    No(aid.BattleCheck(id,38,0,site,placement),"no implicit aid check for location");
    No(aid.BattleEnter(id,38,0,site,placement),"no implicit aid victory");
    var table=new Dictionary<int,QuestBattleInstanceDef>{{id,shadowDef}};
    QuestBattleInstanceHost Host(string tokens)=>new(table,shadowCat,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(tokens))
    {
        DutyOn=()=>true,
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==271 && def.Cfc==336 && !story.Enemies.Any(),"QB38 no-enemy measurement only");
            return (null,new QuestBattleSpot(141,1,2,3,0.5));
        }
    };
    var st=new StationTrial(StationTrial.Parse(null,"instance",""),shadowCat,s,_=>Op(),_=>{}) {Instance=Host("")};
    Need(st.BattleCheck(id,38,0,site,placement).Reason=="quest-battle-disabled","disabled QB38");
    table[id]=shadowDef with {Waive=true};
    Need(st.BattleCheck(id,38,0,site,placement).Reason=="quest-battle-enemies-unbound","unknown helpers remain closed");
    // In-memory measurement host only. Never make up names for the 18 unidentified placements.
    var battle=Host("noenemies");
    var stub=new StationTrial(StationTrial.Parse(null,"instance",""),shadowCat,s,_=>Op(),_=>{}) {Instance=battle};
    No(stub.BattleEnter(id,38,1004002,0,0),"no prompt at letter");
    No(stub.BattleCheck(id,38,0,site,0),"no missing placement");
    No(stub.BattleEnter(id,38,0,site,placement+1),"no wrong placement");
    Yes(stub.BattleCheck(id,38,0,site,placement),"QB38 location");
    foreach(var outcome in new[]{"lost","won"})
    {
        Yes(stub.BattleEnter(id,38,0,site,placement),"QB38 synthetic enter");
        Need(Seq()==2 && battle.TakePendingEnter()!=null,"QB38 no early credit");
        var r=battle.Result(outcome)!.Value;
        Need(r.Quest.Count==(outcome=="won"?2:0) && r.Quest.All(x=>x.Accepted),"QB38 simulated result");
        Need(battle.Return()!=null && Seq()==(outcome=="won"?255:2),"QB38 retry");
    }
    // Only the rules path. No claim that the client has played scene 10.
    Yes(s.QuestComplete(Op(),id,1004003,-1),"shadow report");
    CheckDinner(job,plain);
}

void CheckDinner(string job,QuestCatalog dinnerCatalog)
{
    var s=Fresh(job,dinnerCatalog,oldTable,true);
    Yes(s.QuestAccept(Op(),66177,1004002),"dinner offer");
    No(s.QuestTalk(Op(),66177,1004093),"wrong dinner order");
    Yes(s.QuestTalk(Op(),66177,1001353),"dinner first");
    Yes(s.QuestTalk(Op(),66177,1004093),"dinner second");
    No(s.QuestComplete(Op(),66177,1001353,-1),"dinner needs handover");
    Yes(s.QuestHandOver(Op(),66177,1001353),"dinner trade");
    Yes(s.QuestComplete(Op(),66177,1001353,-1),"dinner report");
    var done=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(done.Active.Count==0 && done.Completed.Contains(66087) && done.Completed.Contains(66177),"dinner reload");
}

void CheckCaptain(string job,QuestCatalog cat,IReadOnlyDictionary<int,QuestBattleInstanceDef> table)
{
    const int id=65872, npc=1003816;
    var s=Fresh(job,cat,oldTable,true);
    s.GrantCareerExperience(Op(),job,Enumerable.Range(1,13).Sum(RunService.CareerExperienceToNext));
    Yes(s.QuestAccept(Op(),id,1002071),"captain offer");
    No(s.QuestTalk(Op(),id,npc),"talk cannot bypass QB39");
    No(s.QuestComplete(Op(),id,1002058,-1),"report before QB39");
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id).Seq;
    var battle=new QuestBattleInstanceHost(table,cat,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true, SourceTerritory=()=>140,
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==273 && def.Cfc==337 && story.Enemies.Count()==4,"QB39 instance");
            return (null,new QuestBattleSpot(def.HostTerritoryId,1,2,3,0.5));
        }
    };
    var st=new StationTrial(StationTrial.Parse(null,"instance",""),cat,s,_=>Op(),_=>{}) {Instance=battle};
    No(st.BattleCheck(id,37,npc,0,0),"foreign battle");
    No(st.BattleEnter(id,39,1004307,0,3931797),"foreign actor");
    No(st.BattleEnter(id,39,0,2001852,0),"object is not captain");
    Yes(st.BattleCheck(id,39,npc,0,3931797),"captain check");
    Need(Seq()==1 && battle.TakePendingEnter()==null,"check is read-only");
    foreach(var outcome in new[]{"lost","won"})
    {
        Yes(st.BattleEnter(id,39,npc,0,3931797),"captain enter");
        Need(Seq()==1 && battle.TakePendingEnter()!=null,"captain stays at prompt");
        var r=battle.Result(outcome)!.Value;
        Need(r.Quest.Count==(outcome=="won"?1:0) && r.Quest.All(x=>x.Accepted),"captain result");
        Need(battle.Result("won")==null && battle.Return()!=null && Seq()==(outcome=="won"?255:1),"captain retry");
    }
    Yes(s.QuestComplete(Op(),id,1002058,-1),"captain report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),66164,1002058),"sunset offer");
    No(s.QuestComplete(Op(),66164,1001353,-1),"sunset trade required");
    Yes(s.QuestHandOver(Op(),66164,1001353),"sunset handover");
    Yes(s.QuestComplete(Op(),66164,1001353,-1),"sunset report");
    var done=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(done.Active.Count==0 && done.Completed.Contains(id) && done.Completed.Contains(66164),"sunset reload");
}

void CheckBaron(string job)
{
    // Synthetic death only. Neither entering 8371791 nor touching 2001740 proves a spawn.
    var s=Fresh(job,baronTrial,oldTable,true);
    const int id=69389, npc=1001605;
    Yes(s.QuestAccept(Op(),id,npc),"baron offer");
    No(s.QuestComplete(Op(),id,npc,0),"baron not yet defeated");
    Need(s.QuestKill(Op(),328).Count==0,"ambient kill cannot credit baron");
    No(s.QuestEventEnemyKill(Op(),id,4164999,328),"object is not baron");
    No(s.QuestEventEnemyKill(Op(),id,8371791,328),"range is not baron");
    No(s.QuestEventEnemyKill(Op(),id,4142933,901),"wrong baron name");
    s=Fresh(job,baronTrial,oldTable,true);
    var death=Op();
    var credit=s.QuestEventEnemyKill(death,id,4142933,328);
    Yes(credit,"baron death");
    Need(credit.Entry!.Seq==255,"baron report unlocked");
    Yes(s.QuestEventEnemyKill(death,id,4142933,328),"retry same operation");
    No(s.QuestEventEnemyKill(Op(),id,4142933,328),"no duplicate credit");
    No(s.QuestComplete(Op(),id,npc,-1),"baron reward choice");
    Yes(s.QuestComplete(Op(),id,npc,0),"baron report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),65868,npc),"heirloom offer");
    No(s.QuestComplete(Op(),65868,1002058,-1),"heirloom trade required");
    Yes(s.QuestHandOver(Op(),65868,1002058),"deliver heirloom");
    Yes(s.QuestComplete(Op(),65868,1002058,-1),"heirloom report");
    Yes(s.QuestAccept(Op(),65869,1002058),"65869 offer");
    Yes(s.QuestComplete(Op(),65869,1002066,0),"65869 report");
    Yes(s.QuestAccept(Op(),65870,1002067),"65870 offer");
    Yes(s.QuestComplete(Op(),65870,1002068,0),"65870 report");
    var done=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(done.Active.Count==0 && new[]{id,65868,65869,65870}.All(done.Completed.Contains),"baron chain persisted");
}

void CheckExchange(RunService service,int id,int issuer,int recipient,int receiver,int choice)
{
    var start=service.QuestAccept(Op(),id,issuer);
    Yes(start,"exchange offer");
    Need(start.Entry!.Seq==1 && start.Entry.Counters["UI8BH"]==1 && start.Entry.Counters["UI8BL"]==0,
        "only outgoing item before exchange");
    No(service.QuestHandOver(Op(),id,receiver),"wrong initial recipient");
    var trade=service.QuestHandOver(Op(),id,recipient);
    Yes(trade,"exchange first item");
    Need(trade.Entry!.Seq==255 && trade.Entry.Counters["UI8BH"]==0 && trade.Entry.Counters["UI8BL"]==1,
        "only returned item after exchange");
    No(service.QuestHandOver(Op(),id,recipient),"duplicate first trade");
    No(service.QuestComplete(Op(),id,receiver,choice),"must deliver returned item");
    Yes(service.QuestHandOver(Op(),id,receiver),"report trade");
    Yes(service.QuestComplete(Op(),id,receiver,choice),"exchange report");
    No(service.QuestComplete(Op(),id,receiver,choice),"duplicate exchange reward");
}

void CheckDisguise(string job,string order)
{
    const int id=66110, giver=1003929;
    var s=Fresh(job,disguiseTrial,oldTable,true);
    Need(s.QuestAccept(Op(),id,giver).Reason=="disguise-not-configured","outfit opt-in only");
    s.EnableDisguiseTrial();
    var offer=Op();
    var issued=s.QuestAccept(offer,id,giver);
    Yes(issued,"disguise offer");
    Need(issued.Reward!.Items.Select(x=>x.ItemId).SequenceEqual([2995,3306]),"issue outfit together");
    Yes(s.QuestAccept(offer,id,giver),"replay disguise offer");
    No(s.QuestAccept(Op(),id,giver),"cannot reaccept for gear");
    SlotChange Find(int item)=>s.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==item);
    void Wear(int item,int slot)
    {
        var src=Find(item);
        var worn=s.GetInventorySnapshot(Op()).Slots.SingleOrDefault(x=>x.Container==1000 && x.Slot==slot)?.ItemId ?? 0;
        var move=s.InventoryOperate(Op(),new InventoryRequest(worn==0 ? "move" : "exchange",src.Container,src.Slot,
            SrcItem:item,DstContainer:1000,DstSlot:slot,DstItem:worn));
        Need(move.Result.Accepted,"wear outfit: "+move.Result.Reason);
    }
    int[] villagers=[1003947,1004325,1004327,1004506,1004556];
    var route=order.Select(c=>villagers["agm".IndexOf(c)]).Concat(villagers.Skip(3)).ToArray();
    No(s.QuestTalk(Op(),id,route[0]),"owning disguise");
    Wear(2995,3);
    No(s.QuestTalk(Op(),id,route[0]),"shirt alone");
    Wear(3306,6);
    void RemoveShirt()
    {
        var used=s.GetInventorySnapshot(Op()).Slots.Where(x=>x.Container==0 && x.ItemId!=0).Select(x=>x.Slot).ToHashSet();
        int empty=Enumerable.Range(0,35).First(i=>!used.Contains(i));
        Need(s.InventoryOperate(Op(),new InventoryRequest("move",1000,3,SrcItem:2995,
            DstContainer:0,DstSlot:empty)).Result.Accepted,"take shirt off");
    }
    for(int i=0;i<5;i++)
    {
        if(i==2)
        {
            RemoveShirt();
            No(s.QuestTalk(Op(),id,route[i]),"trousers alone");
            Wear(2995,3);
        }
        var talk=s.QuestTalk(Op(),id,route[i]);
        Yes(talk,"villager");
        if(i<4) Need(talk.Entry!.Seq==1 && talk.Entry.Counters["UI8AL"]==i+1,"villager credit");
        else Need(talk.Entry!.Seq==2,"all five villagers");
        if(i==1)
        {
            s=Fresh(job,disguiseTrial,oldTable,true);
            No(s.QuestTalk(Op(),id,route[2]),"disabled host after reload");
            s.EnableDisguiseTrial();
        }
        No(s.QuestTalk(Op(),id,route[i]),"repeat villager");
    }
    RemoveShirt();
    Yes(s.QuestTalk(Op(),id,1004324),"camp briefing without disguise");
    No(s.QuestTalk(Op(),id,1004330),"must dress again");
    Wear(2995,3);
    Yes(s.QuestTalk(Op(),id,1004330),"second meeting");
    Yes(s.QuestComplete(Op(),id,1005116,-1),"report to Minfilia");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"disguise persisted");
}

void CheckRescue(string job,string order)
{
    const int id=66157, giver=1003929;
    var s=Fresh(job,rescueTrial,oldTable,true);
    No(s.QuestAccept(Op(),id,giver),"host required for rescue");
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    var accept=Op();
    Yes(s.QuestAccept(accept,id,giver),"rescue offer");
    var stage=new Stage(1,4,id,2,145);
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    var enter=new Proof(stage,1,true,ActionKind.EnterRange,0,0,4102016);
    var rescue=new Proof(stage,4,true,ActionKind.Rescue,3,1003975,4102002);
    No(Send(enter),"child not yet heard");
    Yes(s.QuestTalk(Op(),id,1003976),"child asks for help");
    No(Send(enter with {Instance=4102002}),"npc is not trigger");
    No(s.QuestEventEnemyKill(Op(),id,4102012,1218),"no bypass by event kill");
    Proof Enemy(int i,int n)=>new(stage,n,true,ActionKind.Defeat,1+i,18+i,4102012+i,1218+i,Life:100+i);
    int first=order.IndexOf('a')<order.IndexOf('g') ? 0 : 1;
    No(Send(Enemy(first,1)),"before entering");
    Yes(Send(enter),"rescue range");
    No(Send(Enemy(first,2) with {Name=0}),"missing enemy name");
    Yes(Send(Enemy(first,2)),"first defeat");
    s=Fresh(job,rescueTrial,oldTable,true);
    Attach();
    No(Send(rescue with {Ordinal=3}),"one defeat");
    No(Send(Enemy(first,3) with {Life=999}),"duplicate placement");
    No(Send(Enemy(1-first,3) with {Life=100+first}),"duplicate life");
    Yes(Send(Enemy(1-first,3)),"second defeat");
    No(s.QuestTalk(Op(),id,1003975),"talk alone cannot credit rescue");
    No(s.QuestComplete(Op(),id,giver,0),"no report before rescue");
    No(Send(rescue with {Confirmed=false}),"unconfirmed rescue");
    No(Send(rescue with {Instance=4102016}),"wrong rescue site");
    Yes(Send(rescue),"confirmed rescue");
    No(Send(rescue),"already rescued");
    Yes(s.QuestComplete(Op(),id,giver,0),"rescue reward");
    const int next=66158;
    Yes(s.QuestAccept(Op(),next,giver),"leaflet offer");
    Yes(s.QuestTalk(Op(),next,1003977),"leaflet briefing");
    No(s.QuestInteract(Op(),next,2001410),"no leaflet instance");
    No(s.QuestInteract(Op(),next,2001410,4101645),"wrong leaflet site");
    var paper=s.QuestInteract(Op(),next,2001410,3975264);
    Yes(paper,"leaflet found");
    Need(paper.Entry!.Seq==3 && paper.Entry.Counters["UI8BH"]==1,"one leaflet");
    No(s.QuestHandOver(Op(),next,1004323),"wrong trade order");
    var show=s.QuestHandOver(Op(),next,1003977);
    Yes(show,"first leaflet trade");
    Need(show.Entry!.Seq==4 && show.Entry.Counters["UI8BH"]==1,"one leaflet to pass on");
    s=Fresh(job,rescueTrial,oldTable,true);
    No(s.QuestHandOver(Op(),next,1003977),"repeated first trade");
    Yes(s.QuestHandOver(Op(),next,1004323),"second leaflet trade");
    Yes(s.QuestTalk(Op(),next,1003978),"leaflet debrief");
    Yes(s.QuestComplete(Op(),next,giver,0),"leaflet report");
    var saved=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(saved.Completed.Contains(id) && saved.Completed.Contains(next) && saved.Active.Count==0,"rescue persisted");
}

void CheckOutfitCapacity(QuestCatalog cat)
{
    var s=Fresh("PGL",cat,null);
    RouteLevel(s,"PGL",19);
    s.QuestGrant(Op(),[66158]);
    s.EnableDisguiseTrial();
    int Empty(int c)=>InvContainers.Capacity(c)-s.GetInventorySnapshot(Op()).Slots.Count(x=>x.Container==c && x.ItemId!=0);
    int Filler(int slot)=>items.Rows.Values.First(r=>r.Slots.Count==1 && r.Slots[0]==slot && !r.Unique &&
        r.Stack==1 && !r.Indisposable && r.Id is not (2995 or 3306)).Id;
    foreach(int slot in new[]{3,6})
        Need(s.GrantItem(Op(),Filler(slot),Empty(InvContainers.ArmouryForSlot(slot))).Result.Accepted,"fill armoury");
    Need(s.GrantItem(Op(),Filler(3),InvContainers.Bags.Sum(Empty)-1).Result.Accepted,"leave one space");
    var before=s.GetInventorySnapshot(Op());
    bool Unchanged(InventorySnapshot original)
    {
        var now=s.GetInventorySnapshot(Op());
        return original.Gil==now.Gil && original.Slots.OrderBy(x=>(x.Container,x.Slot))
            .SequenceEqual(now.Slots.OrderBy(x=>(x.Container,x.Slot)));
    }
    Need(InvContainers.Bags.Sum(Empty)==1 && s.QuestAccept(Op(),66110,1003929).Reason=="disguise-bag-full","outfit capacity");
    Need(Unchanged(before),"failed issue changed inventory");
    s=Fresh("PGL",cat,null,true);
    Need(!s.GetInventorySnapshot(Op()).Slots.Any(x=>x.ItemId is 2995 or 3306) &&
        !s.GetQuestSnapshot(Op()).Active.Any(x=>x.Quest==66110),"no partial outfit or quest");
    Need(Unchanged(before),"failed issue changed saved inventory");
    s.EnableDisguiseTrial();
    var filler=before.Slots.First(x=>InvContainers.Bags.Contains(x.Container) && x.ItemId==Filler(3));
    Need(s.InventoryOperate(Op(),new InventoryRequest("discard",filler.Container,filler.Slot,
        SrcItem:filler.ItemId)).Result.Accepted && InvContainers.Bags.Sum(Empty)==2,"free second synthetic slot");
    Yes(s.QuestAccept(Op(),66110,1003929),"retry with exact capacity");
    var issued=s.GetInventorySnapshot(Op());
    var pair=issued.Slots.Where(x=>x.ItemId is 2995 or 3306).ToArray();
    Need(InvContainers.Bags.Sum(Empty)==0 && pair.Select(x=>x.ItemId).Order().SequenceEqual([2995,3306]) &&
        pair.All(x=>InvContainers.Bags.Contains(x.Container) && x.Quantity==1) && issued.Gil==before.Gil &&
        before.Slots.Except([filler]).OrderBy(x=>(x.Container,x.Slot))
            .SequenceEqual(issued.Slots.Except(pair).OrderBy(x=>(x.Container,x.Slot))),"retry changed unrelated items");
    s=Fresh("PGL",cat,null,true);
    s.EnableDisguiseTrial();
    Need(Unchanged(issued) && s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==66110).Seq==1,"retry persisted");
    No(s.QuestAccept(Op(),66110,1003929),"duplicate retry");
    Need(Unchanged(issued),"duplicate changed inventory");
    Console.WriteLine("PASS outfit atomic with one bag slot and both armoury tabs full, exact capacity retry persisted");
    foreach(var owned in new[]{2995,3306})
    {
        int missing=owned==2995?3306:2995;
        s=Fresh("PGL",cat,null);
        RouteLevel(s,"PGL",19);
        s.QuestGrant(Op(),[66158]);
        s.EnableDisguiseTrial();
        Need(s.GrantItem(Op(),owned,1).Result.Accepted,"seed owned item");
        foreach(int slot in new[]{3,6})
            Need(s.GrantItem(Op(),Filler(slot),Empty(InvContainers.ArmouryForSlot(slot))).Result.Accepted,"fill remaining armoury");
        Need(s.GrantItem(Op(),Filler(3),InvContainers.Bags.Sum(Empty)-1).Result.Accepted &&
            InvContainers.Bags.Sum(Empty)==1,"one free slot for missing piece");
        var old=s.GetInventorySnapshot(Op());
        var claim=s.QuestAccept(Op(),66110,1003929);
        Need(claim.Accepted && claim.Reward is {Items:[var item],Changed:[var delta]} &&
            item.ItemId==missing && item.Count==1 && delta.ItemId==missing && delta.Quantity==1,"issue only missing piece");
        var filled=s.GetInventorySnapshot(Op());
        Need(filled.Gil==old.Gil && filled.Slots.Count==old.Slots.Count+1 &&
            filled.Slots.Where(x=>x.ItemId!=missing).SequenceEqual(old.Slots) &&
            filled.Slots.Single(x=>x.ItemId==missing).Quantity==1 && InvContainers.Bags.Sum(Empty)==0,"existing item preserved");
        s=Fresh("PGL",cat,null,true);
        s.EnableDisguiseTrial();
        No(s.QuestAccept(Op(),66110,1003929),"no second issue");
        Need(Unchanged(filled),"saved missing piece "+missing);
        Console.WriteLine($"PASS outfit owned={owned} issued={missing} one free bag slot");
    }
}

void ExchangeRun(string job,QuestCatalog cat,int index) =>
    CampReplay.ExchangeRun(job,index,()=>Fresh(job,cat,null,true),Op,root,manorMaps);

void DisguiseRun(string job,QuestCatalog cat,int index) =>
    CampReplay.DisguiseRun(job,index,()=>Fresh(job,cat,null,true),Op);

void CampRun(string job,QuestCatalog cat,int index)
{
    const int rescue=66157, leaflet=66158, giver=1003929, desk=3967311;
    const string actor="test-character";
    int zone=145;
    var s=Fresh(job,cat,null,true);
    RouteLevel(s,job,19);
    var terrain=manorMaps.FieldMaps[145].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"camp floor missing {x},{y},{z}");
    var start=Ground(-378.653f,-55.772f,106.798f);
    var child=Ground(-549.023f,4.788f,-266.744f);
    var ambush=Ground(-420.41f,-.344f,-278.061f);
    var target=Ground(-418.541f,-.188f,-280.379f);
    var contact=Ground(-200.252f,-28.349f,324.785f);
    var paper=Ground(-95.1524f,-27.0087f,274.0132f);
    var witness=Ground(-444.709f,-55.548f,92.097f);
    var debrief=Ground(-442.674f,-55.711f,90.944f);
    var feet=start;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,CampRescueTrial=true,LeafletTrial=true,
         OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]};
    var host=Host();
    void Reload(){s=Fresh(job,cat,null,true);host=Host();}
    QuestEntry Active(int q)=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    int Count(int q,string key)=>Active(q).Counters.GetValueOrDefault(key);
    JsonNode? reward=null;
    bool Send(int q,string op,int seq,int npc,int site,int scene,int obj=0,int result=1,bool cancel=false,
              int choice=-1,int count=1,int item=2000390)
    {
        var m=new JsonObject{["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["eobj"]=obj,["result"]=result,["cancelled"]=cancel,["choice"]=choice};
        if(op=="range") m["levelRow"]=site;
        else m["scene"]=scene;
        if(op=="hand-over")
        {
            m["raw"]=new JsonArray(result);
            m["items"]=new JsonArray(new JsonObject {["eventItemId"]=item,["count"]=count});
        }
        var r=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=r?["reward"];
        return (bool?)r?["accepted"]==true;
    }
    bool Enter(int row=4102016)=>Send(rescue,"range",2,0,row,0);
    bool Save(int scene=9,bool cancel=false)=>Send(rescue,"talk",2,1003975,4102002,scene,cancel:cancel);
    void Report(int q,int gil,int[] items)
    {
        feet=start;
        int pick=index%3;
        bool Claim(int choice,bool cancelled=false)=>Send(q,"complete",255,giver,desk,17,choice:choice,cancel:cancelled);
        Need(!Claim(-1) && !Claim(pick,true),"cancelled report "+q);
        Reload();
        Need(Claim(pick) && (long?)reward?["gil"]==gil && reward?["items"]?.AsArray() is {Count:1} drops &&
            (int?)drops[0]?["item"]==items[pick] && (int?)drops[0]?["qty"]==(items[pick]==5824?4:1),"camp reward "+q);
        Reload();
        Need(!Claim(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(q),"saved once "+q);
    }
    Need(Send(rescue,"accept",0,giver,desk,0),"rescue accept");
    No(s.QuestAccept(Op(),leaflet,giver),"rescue required");
    feet=ambush;
    Need(!Enter() && !Save(),"before child");
    feet=child;
    Need(Send(rescue,"talk",1,1003976,4102003,2),"child briefing");
    Need(!Enter() && !s.QuestFieldSpawns(Op()).Any(),"too far");
    feet=ambush;
    zone=140;
    Need(!Enter(),"wrong zone");
    zone=145;
    Need(!Enter(4102002) && Enter() && !Enter() && !Save(),"trigger once");
    Reload();
    var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
        Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
    var order=index%2==0?new[]{0,1}:new[]{1,0};
    int n=0;
    foreach(int i in order)
    {
        field=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
            skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
            id=>id==145?Path.Combine(root,"data/original-client/spawns/145.json"):null)
            {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
             NonceSource=()=>"camp-"+job+"-"+i};
        var career=s.GetCharacter("test-owner",actor).Career;
        long tick=1;
        field.EnterAt(career,145,feet,0,tick);
        host.RefreshSpawns();
        var mobs=field.QuestMonsters(actor);
        Need(mobs.Count==2-n && field.QuestSpawnIssues.Count==0,"camp enemies "+string.Join(",",field.QuestSpawnIssues));
        var mob=mobs.Single(m=>m.BNpcNameId==1218+i);
        Need(QuestHost.TryEventIdentity(mob.Id,out var quest,out var step,out var row) &&
            (quest,step,row)==(rescue,2,4102012+i),"enemy identity");
        No(s.QuestEventEnemyKill(Op(),rescue,row,1218+i),"raw camp kill");
        Need(!host.OnEnemyDefeated(1218+i,"ambient-"+i).Any() &&
            !host.OnEnemyDefeated(1218+i,"stale-"+i,mob.Id+"0").Any(),"no unrelated kills");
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
                Need(host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Count==1 &&
                    !host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"distinct ambush death");
                killed=true;
            }
        }
        field.Leave(actor,"camp-reload",tick);
        field=null;
        Reload();
        n++;
        Need(killed && Active(rescue).Seq==2 && Count(rescue,"UI8BL")==n &&
            s.QuestFieldSpawns(Op()).Count==2-n,"persisted defeat "+job+"/"+row);
        if(n==1) Need(!Save(),"cannot rescue yet");
    }
    feet=target;
    Need(!Save(10) && !Save(cancel:true) && Save() && !Save() && Active(rescue).Seq==255,"rescue confirmation");
    Report(rescue,250,[3332,3334,5824]);
    Need(Send(leaflet,"accept",0,giver,desk,0),"leaflet accept");
    feet=contact;
    Need(Send(leaflet,"talk",1,1003977,4102113,1),"leaflet briefing");
    bool Take(int site=3975264,int result=1)=>Send(leaflet,"interact",2,0,site,2,2001410,result);
    Need(!Take(),"paper too far");
    feet=paper;
    Need(!Take(3975270) && !Take(result:0) && Take() && !Take(),"paper once");
    Reload();
    bool Show(int count=1,int result=1,int item=2000390)=>Send(leaflet,"hand-over",3,1003977,4102113,6,
        count:count,result:result,item:item);
    bool Pass()=>Send(leaflet,"hand-over",4,1004323,4102116,8);
    Need(Count(leaflet,"UI8BH")==1 && !Show(),"leaflet carried");
    feet=witness;
    Need(!Pass(),"show before passing on");
    feet=contact;
    Need(!Show(2) && !Show(result:0) && !Show(item:2000517) && Show(),"first trade");
    Reload();
    Need(!Show() && Count(leaflet,"UI8BH")==1,"paper preserved");
    feet=witness;
    Need(Pass() && !Pass(),"second trade");
    Reload();
    Need(Active(leaflet).Seq==5 && Count(leaflet,"UI8BH")==0,"paper consumed");
    feet=debrief;
    Need(Send(leaflet,"talk",5,1003978,4102115,13),"leaflet debrief");
    Report(leaflet,238,[3784,3788,5825]);
    Need(new[]{66156,66157,66158}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"camp progress");
    Console.WriteLine($"PASS camp {job} order={order[0]}{order[1]} both field kills, rescue, leaflet and rewards");
}

void BurialRun(string job,QuestCatalog cat,int index)
{
    const int id=66156, giver=1003929, keeper=1005136, orson=1003969, item=2000517;
    const int desk=3967311, grave=4175947, first=4101645, second=4101646;
    var s=Fresh(job,cat,null,true);
    int zone=145;
    var terrain=manorMaps.FieldMaps[145].Collision;
    System.Numerics.Vector3 Ground(float x,float y,float z)=>
        Reimagined.Server.FieldTerritory.Stand(terrain,new(x,y,z),1.5f,5f)
        ?? throw new InvalidDataException($"burial floor missing {x},{y},{z}");
    var start=Ground(-378.653f,-55.772f,106.798f);
    var keep=Ground(-522.209f,-17.075f,18.997f);
    var site=Ground(-541.161f,-5.257f,46.112f);
    var other=Ground(-504.936f,-16.220f,-3.689f);
    if(index==0 && args[2]=="--burial")
    {
        var graph=Reimagined.Geometry.PcbDerivedWalkGraph.Flood(terrain.Mover,
            new[]{keep,site,other}.Select(p=>p+System.Numerics.Vector3.UnitY*.5f).ToArray(),out var anchors,
            maxRadius:32,workers:4);
        var stops=new[]{keep,site,other};
        var current=keep;
        foreach(var (from,to) in new[]{(0,1),(1,0),(0,2)})
        {
            var path=new List<int>();
            Need(anchors[from]>=0 && anchors[to]>=0 &&
                graph.TryFindPath(anchors[from],anchors[to],new(),path,graph.NodeCount),"burial path "+from+" to "+to);
            foreach(var node in path)
            {
                var target=graph.NodePosition(node);
                for(int step=0;step<30;step++)
                {
                    var delta=target-current;
                    delta.Y=0;
                    float distance=delta.Length();
                    if(distance<.005f) break;
                    current=terrain.Mover.Move(current,delta*(Math.Min(distance,.05f)/distance)).Position;
                }
                for(int k=0;k<30 && current.Y>target.Y+.01f;k++)
                    current=terrain.Mover.Settle(current,.05f).Position;
                Need(System.Numerics.Vector3.Distance(current,target)<.15f,$"burial walk stopped at {current} before {target}");
            }
            Need(System.Numerics.Vector3.Distance(current,stops[to])<1,"burial walk destination");
            Console.WriteLine($"PASS burial walk {from}->{to} nodes={path.Count} end={current}");
        }
    }
    var feet=start;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine)
        {BurialTrial=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet};
    var host=Host();
    void Reload(){s=Fresh(job,cat,null,true);host=Host();}
    void At(int seq,int qty)
    {
        var entry=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
        Need(entry.Seq==seq && entry.Counters.GetValueOrDefault("UI8BH")==qty,
            $"burial expected {seq}/{qty} found {entry.Seq}/{entry.Counters.GetValueOrDefault("UI8BH")}");
    }
    JsonNode? reward=null;
    bool Send(string op,int seq,int npc,int instance,int scene,int obj=0,int used=0,int result=1,bool cancel=false,int choice=-1)
    {
        var m=new JsonObject {["type"]="quest-op",["op"]=op,["questId"]=id,["seq"]=seq,["npc"]=npc,
            ["instance"]=instance,["scene"]=scene,["eobj"]=obj,["eventItem"]=used,["result"]=result,
            ["cancelled"]=cancel,["choice"]=choice};
        if(result<0) m.Remove("result");
        var reply=JsonSerializer.SerializeToNode(host.Handle(m));
        reward=reply?["reward"];
        return (bool?)reply?["accepted"]==true;
    }
    bool Place(int at=first,int used=item,int result=1,bool cancel=false,int scene=2)=>
        Send("interact",2,0,at,scene,2001657,used,result,cancel);
    bool Search(int at=second,int used=0,int result=1,bool cancel=false)=>
        Send("interact",3,0,at,5,2001658,used,result,cancel);
    bool Report(int choice,bool cancel=false)=>Send("complete",255,giver,desk,16,cancel:cancel,choice:choice);
    Need(!Send("accept",0,giver,desk,0,cancel:true) && Send("accept",0,giver,desk,0),"burial offer");
    feet=site;
    Need(!Place() && !Search(),"need keeper first");
    feet=keep;
    Need(!Send("talk",1,keeper,grave,4) && Send("talk",1,keeper,grave,1),"keeper gives item");
    Reload();
    At(2,1);
    Need(!Place(),"too far from first object");
    feet=site;
    zone=140;
    Need(!Place(),"wrong burial area");
    zone=145;
    Need(!Place(second) && !Place(used:0) && !Place(used:item+1) && !Place(result:0) && !Place(result:-1) &&
        !Place(cancel:true) && !Place(scene:3) && !Search(),"no early or stale placement");
    At(2,1);
    Need(Place(),"place item");
    Reload();
    At(3,0);
    Need(!Place() && !Search(first) && !Search(used:item) && !Search(result:0) && !Search(result:-1) && !Search(cancel:true),
        "old object or cancelled search");
    At(3,0);
    Need(Search(),"second object search");
    Reload();
    At(4,0);
    Need(!Search(),"second object already handled");
    feet=other;
    Need(!Send("talk",5,orson,4101683,12),"cannot skip debrief");
    feet=keep;
    Need(!Send("talk",1,keeper,grave,1),"stale keeper scene");
    At(4,0);
    Need(Send("talk",4,keeper,grave,9),"debrief");
    feet=other;
    Need(Send("talk",5,orson,4101683,12),"Orson");
    feet=start;
    int pick=index%3;
    Need(!Report(-1) && !Report(pick,true),"reward choice required");
    Reload();
    At(255,0);
    var expected=new[]{3039,27666,5825}[pick];
    Need(Report(pick) && reward?["items"]?.AsArray() is {Count:1} drops &&
        (int?)drops[0]?["item"]==expected && (int?)drops[0]?["qty"]==(pick==2?5:1),"burial reward "+expected);
    Reload();
    Need(!Report(pick) && s.GetQuestSnapshot(Op()).Completed.Contains(id),"one burial reward after reload");
    Console.WriteLine($"PASS burial {job} 4101645 -> 4101646 item consumed once reward={expected}");
}

void CheckBurial(string job)
{
    const int id=66156, giver=1003929, keeper=1005136;
    var s=Fresh(job,burialTrial,oldTable,true);
    Yes(s.QuestAccept(Op(),id,giver),"burial offer");
    No(s.QuestInteract(Op(),id,2001657,4101645),"need keeper first");
    var carry=s.QuestTalk(Op(),id,keeper);
    Yes(carry,"keeper");
    Need(carry.Entry!.Seq==2 && carry.Entry.Counters["UI8BH"]==1,"one usable item");
    foreach(var (seq,obj,level) in new[]{(2,2001657,4101645),(3,2001658,4101646)})
    {
        s=Fresh(job,burialTrial,oldTable,true);
        No(s.QuestInteract(Op(),id,obj),"missing burial placement");
        No(s.QuestInteract(Op(),id,obj,seq==2 ? 4101646 : 4101645),"other burial placement");
        No(s.QuestInteract(Op(),id,seq==2 ? 2001658 : 2001657,level),"wrong burial object");
        No(s.QuestTalk(Op(),id,keeper),"keeper cannot skip burial");
        var step=s.QuestInteract(Op(),id,obj,level);
        Yes(step,"burial interaction");
        Need(step.Entry!.Seq==seq+1 && step.Entry.Counters["UI8BH"]==0,"placed item stays consumed");
        No(s.QuestInteract(Op(),id,obj,level),"already handled");
    }
    No(s.QuestTalk(Op(),id,1003969),"keeper before Orson");
    Yes(s.QuestTalk(Op(),id,keeper),"report burial");
    Yes(s.QuestTalk(Op(),id,1003969),"Orson");
    No(s.QuestComplete(Op(),id,giver,-1),"choose burial reward");
    Yes(s.QuestComplete(Op(),id,giver,0),"burial report");
    Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(id),"burial persisted");
}

QuestCatalog RecoveryCatalog(bool includeDungeons)
{
    foreach(var key in new[]{"OF_SCENES_NEW","OF_QUEST_REPORT_TRADE","OF_QUEST_ALLOW_HANDOVER","OF_QUEST_TRADE_MULTI","OF_QUEST_VARS"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",(includeDungeons?"65781,66213,66196,":"")+"66154,66156,66157,66158,66110");
    Environment.SetEnvironmentVariable("OF_ROOM_WARP","1");
    Environment.SetEnvironmentVariable("OF_QUEST_RANGE","1");
    Environment.SetEnvironmentVariable("OF_QUEST_RANGE_FALLBACK","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN","1");
    Environment.SetEnvironmentVariable("OF_QUEST_VARS_SEED","1");
    QuestCatalog ReadRecovery(string label)=>QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,
        Path.Combine(sandbox,label),QuestTrial.FromEnvironment(),Console.WriteLine),original);
    Environment.SetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES","0");
    Need(plain.Find(66154)==null && ReadRecovery("recovery-off").Find(66154)==null,"recovery disabled");
    Environment.SetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN","0");
    Need(plain.Find(66156)==null && ReadRecovery("burial-off").Find(66156)==null,"objects required");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN","1");
    Environment.SetEnvironmentVariable("OF_QUEST_RANGE","0");
    Need(plain.Find(66157)==null && ReadRecovery("rescue-off").Find(66157)==null,"range required");
    Environment.SetEnvironmentVariable("OF_QUEST_RANGE","1");
    Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","0");
    Need(plain.Find(66158)==null && ReadRecovery("leaflet-off").Find(66158)==null,"handover required");
    Environment.SetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER","1");
    Environment.SetEnvironmentVariable("OF_ROOM_WARP","0");
    Need(plain.Find(66110)==null && ReadRecovery("disguise-off").Find(66110)==null,"room required");
    Environment.SetEnvironmentVariable("OF_ROOM_WARP","1");
    var catalog=ReadRecovery("recovery-on");
    Need(catalog.Find(66110) is {IsTrial:true,Vars:not null},"disguise trial");
    Need(catalog.Find(66157) is {IsTrial:true} && catalog.Find(66158) is {IsTrial:true},"camp trials");
    Need(catalog.Find(66156) is {IsTrial:true,Vars:not null},"burial enabled");
    Need(catalog.Find(66154) is {IsTrial:true} def && def.Step(1) is {Type:"station-proof",Kills.Count:0},"recovery enabled");
    return catalog;
}

void RecoveryRun(string job,QuestCatalog cat,int permutation)
{
    const int q=66154, giver=1003929, desk=3967311;
    const string actor="test-character";
    var s=Fresh(job,cat,null,true);
    var order=new[]{"012","021","102","120","201","210","012","210"}[permutation];
    int zone=145;
    var issuer=new System.Numerics.Vector3(-378.6526f,-55.7717f,106.7979f);
    System.Numerics.Vector3[] points=[new(-341.8008f,-37.6058f,243.4504f),new(-335.1472f,-37.2144f,242.2197f),new(-335.7137f,-37.3806f,245.3222f)];
    var feet=issuer;
    Reimagined.Server.FieldWorlds? field=null;
    QuestHost Host()=>new QuestHost(s,_=>Op(),Console.WriteLine,desired=>field?.SetQuestSpawns(actor,desired,true))
        {StationEventEnemies=true,CurrentTerritory=()=>zone,FieldPosition=()=>feet,RecoveryTrial=true,
         OreActors=()=>field?.QuestMonsters(actor).Select(m=>m.Id)??[]};
    var host=Host();
    void Reload(){s=Fresh(job,cat,null,true);host=Host();}
    QuestEntry Entry()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==q);
    int Count(string key)=>Entry().Counters.GetValueOrDefault(key);
    bool Send(string op,int seq,int npc,int site,int? scene=null,bool cancel=false,int count=3,int result=1)
    {
        var m=new JsonObject {["type"]="quest-op",["op"]=op,["questId"]=q,["seq"]=seq,["npc"]=npc,
            ["instance"]=site,["cancelled"]=cancel,["choice"]=-1};
        if(scene!=null) m["scene"]=scene.Value;
        if(op=="hand-over")
        {
            m["raw"]=new JsonArray(result);
            m["items"]=new JsonArray(new JsonObject {["eventItemId"]=2000399,["count"]=count});
        }
        return (bool?)JsonSerializer.SerializeToNode(host.Handle(m))?["accepted"]==true;
    }
    bool Take(int i,int? site=null,bool cancel=false)=>Send("talk",1,1003942+i,site??3975199+i,cancel:cancel);
    bool Trade(int count=3,int result=1)=>Send("hand-over",255,giver,desk,19,count:count,result:result);
    bool Report()=>Send("complete",255,giver,desk,20);
    Need(!Send("accept",0,giver,desk+1,0) && Send("accept",0,giver,desk,0),"recovery offer");
    No(s.QuestAccept(Op(),66155,giver),"letter locked");
    Need(!Take(0) && !Trade() && !Report(),"distance and stage");
    if(permutation<6)
    {
        var travel=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
            Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
        field=new Reimagined.Server.FieldWorlds(manorMaps,s,skills,travel,
            skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
            id=>id==145?Path.Combine(root,"data/original-client/spawns/145.json"):null)
            {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true,
             NonceSource=()=>"recovery-"+job};
        var career=s.GetCharacter("test-owner",actor).Career;
        long tick=1;
        feet=Reimagined.Server.FieldTerritory.Stand(manorMaps.FieldMaps[145].Collision,points[1],1.5f,6f)
            ?? throw new InvalidDataException("no floor at recovery site");
        field.EnterAt(career,145,feet,0,tick);
        host.RefreshSpawns();
        var mobs=field.QuestMonsters(actor);
        Need(mobs.Count==2 && field.QuestSpawnIssues.Count==0,"two recovery mobs "+string.Join(",",field.QuestSpawnIssues));
        HashSet<int> dead=[];
        int seen=0;
        foreach(var mob in mobs)
        {
            Need(QuestHost.TryEventIdentity(mob.Id,out var quest,out var seq,out var row) &&
                quest==q && seq==1 && row is 4100865 or 4100866 && mob.BNpcNameId==1177,"recovery enemy identity");
            No(s.QuestEventEnemyKill(Op(),q,row,1177),"no raw kill credit");
            while(tick<60*180 && !dead.Contains(row))
            {
                field.Tick(++tick);
                if(tick%30==2 && field.View(career,tick)!.Monsters.Any(m=>m.Id==mob.Id))
                    field.Command(career,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=mob.Id}),tick,out _);
                foreach(var death in field.KillEvents.Skip(seen).ToArray())
                {
                    seen++;
                    if(!mobs.Any(m=>m.Id==death.MonsterId)) continue;
                    Need(QuestHost.TryEventIdentity(death.MonsterId,out _,out _,out var target) && dead.Add(target),"distinct enemy");
                    var key=death.MonsterId+"-"+death.Generation;
                    host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId);
                    Need(!host.OnEnemyDefeated(death.BNpcNameId,key,death.MonsterId).Any(),"duplicate kill");
                }
            }
        }
        Need(dead.SetEquals([4100865,4100866]) && Count("UI8AH")==0 && Entry().Seq==1,"kills do not recover "+job);
        field.Leave(actor,"recovery",tick);
        field=null;
        Reload();
        Need(!s.QuestFieldSpawns(Op()).Any(x=>x.QuestId==q),"no defeated respawns");
    }
    int n=0;
    foreach(char digit in order)
    {
        int i=digit-'0';
        feet=points[i];
        zone=140;
        Need(!Take(i),"wrong zone");
        zone=145;
        Need(!Take(i,3975203) && !Take(i,3975199+(i+1)%3) && !Take(i,cancel:true),"wrong site or cancelled");
        Need(Take(i),"confirm site "+i);
        Reload();
        Need(!Take(i),"repeated site after reload");
        if(++n<3)
            Need(Entry().Seq==1 && Count("UI8AH")==n && Count("UI8CH")==n &&
                Count(new[]{"UI8BL","UI8AL","UI8BH"}[i])==1,"partial items");
    }
    Need(Entry().Seq==255 && Count("UI8BH")==3 && !Trade() && !s.QuestFieldSpawns(Op()).Any(),"three items");
    feet=issuer;
    Need(!Report() && !Trade(2) && !Trade(result:0) && Count("UI8BH")==3,"bad handover");
    Need(Trade(),"trade three");
    Reload();
    Need(Count("UI8BH")==0 && !Trade() && Report() && !Report(),"report once");
    Reload();
    Need(s.GetQuestSnapshot(Op()).Completed.Contains(q),"recovery persisted");
    Yes(s.QuestAccept(Op(),66155,giver),"letter offer");
    Yes(s.QuestHandOver(Op(),66155,1003964),"letter trade");
    foreach(char digit in order)
    {
        int target=1003965+digit-'0';
        Yes(s.QuestTalk(Op(),66155,target),"interview");
        Reload();
        No(s.QuestTalk(Op(),66155,target),"duplicate interview");
    }
    Yes(s.QuestTalk(Op(),66155,1003964),"return letter");
    Yes(s.QuestComplete(Op(),66155,giver,0),"letter reward");
    Reload();
    Need(new[]{66046,66154,66155}.All(s.GetQuestSnapshot(Op()).Completed.Contains),"letters saved");
    Console.WriteLine($"PASS recovery {job} order={order} combat={permutation<6} through 66155");
    BurialRun(job,cat,permutation);
    CampRun(job,cat,permutation);
    DisguiseRun(job,cat,permutation);
    ExchangeRun(job,cat,permutation);
}

void CheckRecovery(string job,string order)
{
    const int id=66154, npc=1003929;
    var s=Fresh(job,recoveryTrial,oldTable,true);
    No(s.QuestAccept(Op(),id,npc),"recovery host required");
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    var accept=Op();
    Yes(s.QuestAccept(accept,id,npc),"recovery offer after 66046");
    No(s.QuestEventEnemyKill(Op(),id,4100865,1177),"defeat alone cannot recover");
    No(s.QuestAccept(Op(),66155,npc),"letter locked");
    var stage=new Stage(1,3,id,1,145);
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    int n=0;
    foreach(char member in order)
    {
        int i="agm".IndexOf(member);
        var item=new Proof(stage,++n,true,ActionKind.Recover,i,1003942+i,3975199+i,Item:2000399);
        No(s.QuestTalk(Op(),id,item.Target),"talk alone cannot recover");
        No(Send(item with {Instance=3975203}),"search area");
        No(Send(item with {Instance=3975199+(i+1)%3}),"mismatched placement");
        No(Send(item with {Context=stage with {Zone=140}}),"outside area");
        No(Send(item with {Confirmed=false}),"unconfirmed recovery");
        No(Send(item with {Item=2000369}),"wrong item");
        No(Send(item with {Ordinal=n+1}),"out of order");
        var result=Send(item);
        Yes(result,"confirmed recovery");
        s=Fresh(job,recoveryTrial,oldTable,true);
        Attach();
        No(Send(item with {Ordinal=n+1}),"repeated site after reload");
        var entry=result.Entry!;
        if(n<3)
        {
            Need(entry.Seq==1 && entry.Counters["UI8AH"]==n && entry.Counters["UI8CH"]==n &&
                entry.Counters[new[]{"UI8BL","UI8AL","UI8BH"}[i]]==1,"partial recovery");
            No(s.QuestHandOver(Op(),id,npc),"early trade");
        }
        else Need(entry.Seq==255 && entry.Counters["UI8BH"]==3,"three recoveries for report");
    }
    No(s.QuestComplete(Op(),id,npc,-1),"trade required");
    Yes(s.QuestHandOver(Op(),id,npc),"three recovered items");
    Yes(s.QuestComplete(Op(),id,npc,-1),"recovery report");
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),66155,npc),"letter offer");
    Yes(s.QuestHandOver(Op(),66155,1003964),"letter delivery");
    int count=0;
    foreach(char member in order)
    {
        int actor=1003965+"agm".IndexOf(member);
        var talk=s.QuestTalk(Op(),66155,actor);
        Yes(talk,"interview");
        s=Fresh(job,plain,oldTable,true);
        No(s.QuestTalk(Op(),66155,actor),"duplicate interview after reload");
        if(++count<3) Need(talk.Entry!.Seq==2 && talk.Entry.Counters["UI8AL"]==count,"shared interview count");
        else Need(talk.Entry!.Seq==3,"all interviews");
    }
    Yes(s.QuestTalk(Op(),66155,1003964),"return after interviews");
    Yes(s.QuestComplete(Op(),66155,npc,0),"letter report");
}

void CheckStone(string job,string order)
{
    const int id=66039, npc=1002061;
    var s=Fresh(job,stoneTrial,oldTable,true);
    No(s.QuestAccept(Op(),id,npc),"no host attached");
    RunService.StationReceipt? receipt=null;
    void Attach()=>s.AttachStationReceipts((op,qid)=>receipt,true);
    Attach();
    var accept=Op();
    Yes(s.QuestAccept(accept,id,npc),"malachite offer after 65864");
    Need(s.QuestKill(Op(),901).Count==0,"ambient kill cannot bypass station");
    No(s.QuestEventEnemyKill(Op(),id,3952090,901),"plain event kill cannot bypass station");
    No(s.QuestAccept(Op(),65865,npc),"next quest locked before recovery");
    var stage=new Stage(1,2,id,1,140);
    QuestOutcome Send(Proof p)
    {
        receipt=new(accept.OwnerId,accept.CharacterId,accept.Id,p);
        return s.QuestStationReceipt(Op(),id);
    }
    int n=0;
    foreach(char member in order)
    {
        int i="agm".IndexOf(member);
        var search=new Proof(stage,++n,true,ActionKind.Search,2*i,
            new[]{2001368,2001369,2001735}[i],new[]{3951891,3951893,4161181}[i]);
        var kill=new Proof(stage,n+1,true,ActionKind.Defeat,2*i+1,187,
            new[]{3952090,3952281,3952286}[i],901,Life:101+i);
        var item=search with {Kind=ActionKind.Recover,Item=2000369,Life=kill.Life,Ordinal=n+2};
        No(Send(kill with {Ordinal=n}),"no blind kill");
        No(Send(search with {Confirmed=false}),"unconfirmed search");
        Yes(Send(search),"site search");
        No(Send(item with {Ordinal=n+1}),"item before defeat");
        No(Send(kill with {Name=575}),"other ore enemy");
        if(n>1) No(Send(kill with {Life=101+"agm".IndexOf(order[0])}),"reused life");
        var defeat=Send(kill);
        Yes(defeat,"site defeat");
        Need(defeat.Entry!.Seq==1 && defeat.Entry.Counters["UI8AH"]==n/3,"defeat is not recovery");
        s=Fresh(job,stoneTrial,oldTable,true);
        Attach();
        No(Send(item with {Life=999}),"unrelated recovery");
        No(Send(item with {Item=2000212}),"wrong item");
        No(Send(item with {Context=stage with {Attempt=3}}),"other attempt");
        var recovered=Send(item);
        Yes(recovered,"confirmed recovery");
        n+=2;
        No(Send(item with {Ordinal=n+1}),"duplicate recovery");
        var entry=recovered.Entry!;
        if(n<9)
        {
            Need(entry.Seq==1 && entry.Counters["UI8AH"]==n/3 && entry.Counters["UI8CH"]==n/3 &&
                 entry.Counters[new[]{"UI8AL","UI8BH","UI8BL"}[i]]==1,"partial recovery");
            No(s.QuestHandOver(Op(),id,npc),"not enough stones");
        }
        else Need(entry.Seq==255 && entry.Counters["UI8BH"]==3,"report holds three stones");
    }
    No(s.QuestComplete(Op(),id,npc,2),"must trade stones");
    Yes(s.QuestHandOver(Op(),id,npc),"hand over stones");
    No(s.QuestComplete(Op(),id,npc,-1),"cancel stone reward");
    s=Fresh(job,stoneTrial,oldTable,true);
    Yes(s.QuestComplete(Op(),id,npc,2),"stone reward after reload");
    No(s.QuestComplete(Op(),id,npc,2),"duplicate stone reward");
    // Back on the unmodified catalog. Neither follow-up requires an overlay.
    s=Fresh(job,plain,oldTable,true);
    Yes(s.QuestAccept(Op(),65865,npc),"swarm offer");
    Need(s.QuestKill(Op(),901).Count==0,"wrong swarm");
    for(int i=1;i<=4;i++)
    {
        var death=Op();
        var entry=s.QuestKill(death,298).Single();
        Need(entry.Quest==65865 && entry.Seq==(i==4?255:1),"four swarms");
        Need(s.QuestKill(death,298).Single().Seq==entry.Seq,"repeated swarm receipt");
        if(i<4) No(s.QuestComplete(Op(),65865,1002058,0),"swarm incomplete");
    }
    Yes(s.QuestComplete(Op(),65865,1002058,0),"swarm report");
    Yes(s.QuestAccept(Op(),65866,1002058),"dispatch");
    No(s.QuestComplete(Op(),65866,1001605,-1),"talk required");
    Yes(s.QuestTalk(Op(),65866,1001604),"dispatch talk");
    No(s.QuestComplete(Op(),65866,1001605,-1),"dispatch trade required");
    No(s.QuestHandOver(Op(),65866,1001604),"wrong dispatch recipient");
    Yes(s.QuestHandOver(Op(),65866,1001605),"deliver letter");
    Yes(s.QuestComplete(Op(),65866,1001605,-1),"dispatch report");
    var done=Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op());
    Need(done.Active.Count==0 && new[]{66039,65865,65866}.All(done.Completed.Contains),"dispatch reload");
}

void CheckCookie(string job)
{
    string[] keys=["OF_QB18_TRIAL","OF_QUEST_TRIAL","OF_QUEST_BATTLE","OF_QB_PROMPT","OF_DUTY","OF_QUEST_VARS",
        "OF_QUEST_VARS_SEED","OF_QUEST_TRADE_MULTI","OF_QUEST_ALLOW_HANDOVER","OF_SCENES_NEW","OF_QB_BIND","OF_QB_WIRE"];
    var before=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var key in keys) Environment.SetEnvironmentVariable(key,key switch {
            "OF_QUEST_TRIAL"=>"65856","OF_QUEST_BATTLE"=>"instance","OF_QB_BIND" or "OF_QB_WIRE"=>null,_=>"1"});
        RunCookie(job,QuestCatalog.LoadTrial(cookiePath,original));
    }
    finally { foreach(var (key,value) in before) Environment.SetEnvironmentVariable(key,value); }
}

void RunCookie(string job,QuestCatalog cookieTrial)
{
    const int id=65856;
    var s=Fresh(job,cookieTrial,oldTable,true);
    // Synthetic XP isolates the scene/quest chain. Do not mark natural leveling as tested.
    s.GrantCareerExperience(Op(),job,Enumerable.Range(1,9).Sum(RunService.CareerExperienceToNext));
    Yes(s.QuestAccept(Op(),id,1001578),"cookie acceptance");
    Yes(s.QuestTalk(Op(),id,1002947),"meet Wystan");
    foreach(var child in new[]{1002949,1002951,1002948,1002950})
    {
        Yes(s.QuestHandOver(Op(),id,child),"cookie trade");
        No(s.QuestHandOver(Op(),id,child),"no duplicate child");
    }
    s=Fresh(job,cookieTrial,oldTable,true);
    int Seq()=>s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq;
    Need(Seq()==3,"cookie stage after reload");
    No(s.QuestTalk(Op(),id,1002955),"wrong Wystan");
    Yes(s.QuestTalk(Op(),id,1002947),"after cookie delivery");
    Need(Seq()==4,"QB18 prompt stage");
    var defs=QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!).ToDictionary(x=>x.Key,x=>x.Value);
    var q=cookieTrial.Find(id)!;
    var step=q.Step(4)!;
    var pending=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
    var battle=new QuestBattleInstanceHost(defs,cookieTrial,s,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
    {
        DutyOn=()=>true, SourceTerritory=()=>141,
        EnterWorld=(def,story,comp)=>
        {
            Need(def.TerritoryTypeId==248 && def.Cfc==312 && story.Enemies.Count()==1,"QB18 world");
            return (null,new QuestBattleSpot(def.HostTerritoryId,1,2,3,0.5));
        }
    };
    Environment.SetEnvironmentVariable("OF_QB18_TRIAL","0");
    Need(battle.Check(q,pending,step,false,18,1002955,0,3817007).Reason=="quest-battle-disabled","real waiver");
    Environment.SetEnvironmentVariable("OF_QB18_TRIAL","1");
    No(battle.Enter(q,pending,step,false,18,1002952,0,3817007),"guard is not Wystan");
    foreach(var outcome in new[]{"lost","won"})
    {
        Yes(battle.Enter(q,pending,step,false,18,1002955,0,3817007),"QB18 in trial");
        Need(battle.TakePendingEnter()!=null,"QB18 entry");
        var result=battle.Result(outcome)!.Value;
        Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted),"QB18 result");
        Need(battle.Return()!=null && Seq()==(outcome=="won"?6:4),"QB18 return");
    }
    No(s.QuestComplete(Op(),id,1001353,-1),"post-battle stage required");
    Yes(s.QuestTalk(Op(),id,1002947),"post-battle candidate talk");
    Yes(s.QuestComplete(Op(),id,1001353,-1),"report cookie quest");
    s=Fresh(job,cookieTrial,oldTable,true);
    No(s.QuestComplete(Op(),id,1001353,-1),"duplicate report after reload");
    Yes(s.QuestAccept(Op(),66159,1001353),"Horizon unlock");
    Yes(s.QuestComplete(Op(),66159,1002065,2),"Horizon report");
    Yes(s.QuestAccept(Op(),65864,1002065),"merchant offer");
    No(s.QuestComplete(Op(),65864,1002061,2),"merchant before hand-over");
    No(s.QuestHandOver(Op(),65864,1002065),"wrong recipient");
    Yes(s.QuestHandOver(Op(),65864,1002061),"hand over reminder");
    No(s.QuestComplete(Op(),65864,1002061,-1),"cancel reward");
    s=Fresh(job,cookieTrial,oldTable,true);
    Yes(s.QuestComplete(Op(),65864,1002061,2),"confirmed trade survives reload");
    No(s.QuestComplete(Op(),65864,1002061,2),"merchant duplicate");
    Console.WriteLine($"PASS {job} isolated QB18 loss, retry, return, 66159 report (synthetic XP and outcome)");
}

void CheckOre(string job,string order)
{
    var service=Fresh(job,oreTrial,oldTable,true);
    RunService.StationReceipt? receipt=null;
    void Attach() => service.AttachStationReceipts((op,qid)=>receipt,true);
    const int id=65843, issuer=1001447;
    No(service.QuestAccept(Op(),id,issuer),"disabled station");
    Attach();
    var first=Op();
    Yes(service.QuestAccept(first,id,issuer),"ore trial acceptance");
    Yes(service.QuestAbandon(Op(),id),"abandon ore trial");
    var acceptance=Op();
    Yes(service.QuestAccept(acceptance,id,issuer),"ore retry");
    var stage=new Stage(71,9,id,1,141);
    var ore=new Proof(stage,1,true,ActionKind.PlaceOre,1,2000268,3505674,Item:2000212);
    var stamp=new RunService.StationReceipt(acceptance.OwnerId,acceptance.CharacterId,acceptance.Id,ore);
    QuestOutcome Send(RunService.StationReceipt r)
    {
        receipt=r;
        return service.QuestStationReceipt(Op(),id);
    }
    No(service.QuestStationReceipt(Op(),id),"no receipt");
    No(Send(stamp with { Acceptance=first.Id }),"previous acceptance");
    No(Send(stamp with { Owner="other" }),"foreign owner");
    No(Send(stamp with { Character="other" }),"foreign character");
    No(Send(stamp with { Evidence=ore with { Confirmed=false } }),"cancelled placement");
    No(service.QuestInteract(Op(),id,2000268,3505674),"interaction alone");
    No(service.QuestEventEnemyKill(Op(),id,3785130,575),"no generic event credit");
    Need(!service.QuestKill(Op(),575).Any(x=>x.Quest==id),"no ambient credit");
    No(service.QuestComplete(Op(),id,issuer,0),"early ore completion");
    receipt=stamp;
    var placed=Op();
    Yes(service.QuestStationReceipt(placed,id),"confirmed placement");
    Yes(service.QuestStationReceipt(placed,id),"idempotent placement");
    No(Send(stamp),"duplicate placement");
    int ordinal=1;
    foreach(char member in order)
    {
        int i="agm".IndexOf(member);
        var proof=new Proof(stage,++ordinal,true,ActionKind.Defeat,i+2,187,new[]{3785130,3785131,3785134}[i],575,Life:100+i);
        var death=stamp with { Evidence=proof };
        No(Send(death with { Evidence=proof with { Context=stage with { Attempt=11 } } }),"wrong attempt");
        var update=Send(death);
        Yes(update,"ore death");
        Need(update.Entry!.Seq==(ordinal==4?255:1),"advance after three only");
        if (ordinal<4)
        {
            service=Fresh(job,oreTrial,oldTable,true);
            Attach();
            var progress=service.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==id);
            Need(progress.Counters["UI8AL"]==ordinal-1,"ore reload");
            No(service.QuestComplete(Op(),id,issuer,0),"partial kills");
        }
        No(Send(death with { Evidence=proof with { Ordinal=ordinal+1,Life=999 } }),"duplicate placement kill");
    }
    No(service.QuestComplete(Op(),id,issuer,-1),"ore reward selection");
    Yes(service.QuestComplete(Op(),id,issuer,3),"ore report");
    var restored=Fresh(job,oreTrial,oldTable,true);
    Need(restored.GetQuestSnapshot(Op()).Completed.Contains(id),"ore report persisted");
    No(restored.QuestComplete(Op(),id,issuer,3),"ore duplicate reward");
}

var flags = new[]{"OF_QUEST_TRIAL","OF_DUTY_PRAETORIUM_TRIAL","OF_DUTY_ULTIMA_TRIAL","OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_DUTY_TITAN_TRIAL","OF_DUTY_GARUDA_TRIAL","OF_DUTY_VIGIL_TRIAL","OF_DUTY_CASTRUM_TRIAL","OF_DUTY_BRAY_TRIAL","OF_DUTY_COMBAT","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EOBJ","OF_QUEST_EVENT_ENEMIES","OF_QUEST_EMOTE","OF_QB11","OF_QB12","OF_QB14","OF_QB86","OF_QB63","OF_QB65","OF_QB5061","OF_QB64","OF_ROOM_WARP","OF_WORKSHOP_TRIAL","OF_NO_TRAVEL","OF_QB62","OF_QB61","OF_QB60","OF_QB44","OF_QB39",TradeMulti.Switch,TradeMulti.HandOverSwitch,QuestVars.Switch,
    "OF_QB_PROMPT","OF_DUTY","OF_QUEST_BATTLE","OF_QB_WIRE","OF_QB_BIND","OF_SCENES_NEW","OF_QUEST_REPORT_TRADE"};
var before = flags.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
int cases=0;
try
{
    foreach(var flag in flags) Environment.SetEnvironmentVariable(flag,flag switch
    {
        "OF_QUEST_TRIAL" => "65872",
        "OF_QUEST_BATTLE" => "instance",
        "OF_QB_WIRE" or "OF_QB_BIND" or "OF_NO_TRAVEL" => null,
        _ => "1"
    });
    if(selectedJobs==null || selectedJobs.Contains("GLA")) { CheckMushroomOrders(); SurveyOrders(); CheckClueOrders(); }
    var bindings = QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
    var banquetPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"banquet"),[66088],Console.WriteLine);
    var banquetTrial=QuestCatalog.LoadTrial(banquetPath,original);
    Environment.SetEnvironmentVariable("OF_QUEST_EMOTE","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"medrod-off"),[69399],Console.WriteLine)==original,"no unfinishable trial");
    Environment.SetEnvironmentVariable("OF_QUEST_EMOTE","1");
    Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"lily-off"),[66336],Console.WriteLine)==original,"button requires final trade");
    Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"windmill-off"),[66345,66346],Console.WriteLine)==original,"search requires event enemies");
    Environment.SetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"egg-off"),[69401],Console.WriteLine)==original,"egg needs level objects");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN","1");
    var eggPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"egg"),[69401],Console.WriteLine);
    var eggTrial=QuestCatalog.LoadTrial(eggPath,original);
    Need(plain.Find(69401)==null && eggTrial.Find(69401)?.EggTrial==true,"opt-in egg");
    Environment.SetEnvironmentVariable("OF_DUTY_BRAY_TRIAL","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"bray-off"),[66368],Console.WriteLine)==original,"Bray off");
    Environment.SetEnvironmentVariable("OF_DUTY_BRAY_TRIAL","1");
    var coastFeastPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"coastFeast"),[66391,66392],Console.WriteLine);
    var coastFeastTrial=QuestCatalog.LoadTrial(coastFeastPath,original);
    Need(new[]{66391,66392}.All(id=>plain.Find(id)==null && coastFeastTrial.Find(id)?.IsTrial==true),"coastFeast trial");
    var winePath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"vineyard"),[66384,66386],Console.WriteLine);
    var wineTrial=QuestCatalog.LoadTrial(winePath,original);
    Need(new[]{66384,66386}.All(id=>plain.Find(id)==null && wineTrial.Find(id)?.VineyardTrial==true),"vineyard trial");
    Environment.SetEnvironmentVariable("OF_DUTY_TITAN_TRIAL","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"titan-off"),[66393],Console.WriteLine)==original,"Titan off");
    Environment.SetEnvironmentVariable("OF_DUTY_TITAN_TRIAL","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"cave-off"),[66518],Console.WriteLine)==original,"cave off");
    Environment.SetEnvironmentVariable("OF_QUEST_EVENT_ENEMIES","1");
    foreach(var gate63 in new[]{"OF_QUEST_EMOTE","OF_SCENES_NEW","OF_QB63","OF_QUEST_EOBJ","OF_QUEST_VARS"})
    {
        Environment.SetEnvironmentVariable(gate63,"0");
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"patrol-off"),[66540],Console.WriteLine)==original,"QB63 closed "+gate63);
        Environment.SetEnvironmentVariable(gate63,"1");
    }
    foreach(var gate64 in new[]{"OF_QB64","OF_ROOM_WARP","OF_WORKSHOP_TRIAL","OF_QUEST_RANGE","OF_QUEST_EMOTE","OF_QUEST_ALLOW_HANDOVER"})
    {
        Environment.SetEnvironmentVariable(gate64,"0");
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"core-off"),[66541],Console.WriteLine)==original,"QB64 closed "+gate64);
        Environment.SetEnvironmentVariable(gate64,"1");
    }
    foreach(var gate65 in new[]{"OF_QB65","OF_ROOM_WARP","OF_WORKSHOP_TRIAL","OF_QUEST_EOBJ","OF_QUEST_EMOTE","OF_QUEST_ALLOW_HANDOVER"})
    {
        Environment.SetEnvironmentVariable(gate65,"0");
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"escape-off"),[66057],Console.WriteLine)==original,"QB65 closed "+gate65);
        Environment.SetEnvironmentVariable(gate65,"1");
    }
    var uniformPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"uniform"),[66538,69407,66540,66541,66057,66058,69408,69409,70058],Console.WriteLine);
    // TC IsAcceptDirectorResult checks SEQ_3 despite the static result listener on 4.
    // No playable registration until the battle world and encounter are bound.
    var westDoc=JsonNode.Parse(File.ReadAllBytes(uniformPath))!.AsObject();
    var westRow=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"work/codex/takeover3/arr-city-rules/70057-isolated.json")))!;
    var westSteps=westRow["steps"]!.AsArray();
    var westEntry=westSteps.Single(x=>(int)x!["seq"]! == 3)!;
    var westReturn=westSteps.Single(x=>(int)x!["seq"]! == 4)!;
    Need((int)westEntry["targetEobj"]![0]!["eobjId"]! == 2002252 &&
        (int)westEntry["targetEobj"]![0]!["levelRow"]! == 4301817,"west marker");
    Need((int)westEntry["questBattleId"]! ==5060 && (int)westReturn["arrivalTerritory"]! ==140,"west battle and return");
    westDoc["quests"]!.AsArray().Add(westRow);
    Need(plain.Find(69409)==null && !dutyData.Duties.ContainsKey(15),"Castrum closed by default");
    foreach(var flag in new[]{"OF_DUTY","OF_DUTY_COMBAT","OF_DUTY_CASTRUM_TRIAL","OF_SCENES_NEW"})
    {
        Environment.SetEnvironmentVariable(flag,"0");
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"castrum-off"),[69409],Console.WriteLine)==original,"Castrum closed "+flag);
        Environment.SetEnvironmentVariable(flag,"1");
    }
    Need(plain.Find(70058)==null && bindings[70058].AllBound,"finale trial only");
    bool OnDisk(string path)=>File.Exists(Path.Combine(root,"data/original-client",path));
    Need(QuestTrial.FinaleFiles(OnDisk),"finale prerequisites");
    foreach(var file in new[]{"duties/cfc-16.json","duties/cfc-830.json","spawns/encounters/1044.json",
        "spawns/encounters/1048.json","quest-battles/instance-qb5061.json","npcs/1053.json","travel/zone-lines.json",
        "spawns/1044.json","spawns/1048.json"})
        Need(!QuestTrial.FinaleFiles(p=>p==file ? !OnDisk(p) : OnDisk(p)),"finale missing or shadowed "+file);
    foreach(var (flag,value) in new[]{("OF_QB_WIRE","companions, NoEnemies"),("OF_DUTY_PRAETORIUM_TRIAL","0"),("OF_DUTY_ULTIMA_TRIAL","0"),("OF_DUTY","0"),("OF_QB5061","0"),("OF_QB_BIND","strict"),("OF_DUTY_COMBAT","0"),("OF_NO_TRAVEL","1")})
    {
        var saved=Environment.GetEnvironmentVariable(flag);
        Environment.SetEnvironmentVariable(flag,value);
        Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"finale-off"),[70058],Console.WriteLine)==original,"finale closed "+flag);
        Environment.SetEnvironmentVariable(flag,saved);
    }
    var westPath=Path.Combine(sandbox,"west-865.json");
    File.WriteAllText(westPath,westDoc.ToJsonString());
    var uniformTrial=QuestCatalog.LoadTrial(westPath,original);
    Need(plain.Find(70057)==null && uniformTrial.Find(70057)?.IsTrial==true,"west isolated");
    Need(plain.Find(66058)==null && uniformTrial.Find(66058)?.IsTrial==true,"council trial");
    Need(plain.Find(66057)==null && uniformTrial.Find(66057)?.IsTrial==true,"QB65 trial");
    Need(plain.Find(66541)==null && uniformTrial.Find(66541)?.IsTrial==true,"QB64 trial");
    Need(plain.Find(66540)==null && uniformTrial.Find(66540)?.IsTrial==true,"QB63 trial");
    Need(uniformTrial.Find(66538)?.IsTrial==true && uniformTrial.Find(69407)?.IsTrial==true,"uniform trials");
    var relayPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"relay"),[66537],Console.WriteLine);
    var relayTrial=QuestCatalog.LoadTrial(relayPath,original);
    Need(plain.Find(66537)==null && relayTrial.Find(66537)?.IsTrial==true,"relay trial");
    var marshPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"marsh"),[66522],Console.WriteLine);
    var marshTrial=QuestCatalog.LoadTrial(marshPath,original);
    Need(plain.Find(66522)==null && marshTrial.Find(66522)?.IsTrial==true,"marsh trial");
    var cavePath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"cave"),[66518],Console.WriteLine);
    var caveTrial=QuestCatalog.LoadTrial(cavePath,original);
    Need(plain.Find(66518)==null && caveTrial.Find(66518)?.IsTrial==true,"cave trial");
    var guardianPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"guardian"),[69406],Console.WriteLine);
    var guardianTrial=QuestCatalog.LoadTrial(guardianPath,original);
    Need(plain.Find(69406)==null && guardianTrial.Find(69406)?.IsTrial==true,"guardian trial");
    var roomFlags=new[]{"OF_ROOM_WARP","OF_WORKSHOP_TRIAL"}.ToDictionary(k=>k,Environment.GetEnvironmentVariable);
    try
    {
        Environment.SetEnvironmentVariable("OF_ROOM_WARP","1");
        Environment.SetEnvironmentVariable("OF_WORKSHOP_TRIAL","0");
        Need(RoomWarpHost.Load(root).Find(131137,4321649)==null,"workshop off");
        Environment.SetEnvironmentVariable("OF_WORKSHOP_TRIAL","1");
        var workshop=RoomWarpHost.Load(root);
        var guard204=new RoomWarpState(132,new(232.0706f,1.9999f,45.6078f),false,false,false,false,false,new HashSet<int>());
        foreach(var (seq204,scene204) in new[]{(1,5),(255,22)})
        {
            var visit=workshop.CommandRoomEntry(guard204,seq204,scene204,manorMaps);
            Need(visit.Ok && visit.Record is {DestTerritory:204,PopRange:3884000,SameTerritory:false},"65983 guide "+visit.Reason);
            Need(!workshop.CommandRoomEntry(guard204,seq204,27-scene204,manorMaps).Ok &&
                !workshop.CommandRoomEntry(guard204 with {Feet=default},seq204,scene204,manorMaps).Ok &&
                !workshop.CommandRoomEntry(guard204 with {ZonePending=true},seq204,scene204,manorMaps).Ok &&
                !workshop.CommandRoomEntry(guard204 with {Territory=204},seq204,scene204,manorMaps).Ok,"65983 refuse");
        }
        var exit204=workshop.Find(131075,3891797)!;
        Need(workshop.Resolve(guard204 with {Territory=204,Feet=exit204.Position},131075,3891797,manorMaps).Ok &&
            !workshop.CommandRoomEntry(guard204,2,5,manorMaps).Ok && workshop.Find(131074,3861082)==null,"65983 return");
        Console.WriteLine("PASS 65983 command room");
        var lotus210=guard204 with {Territory=133,Feet=new(-159.3866f,4.03f,-4.0936f)};
        var enter210=workshop.LotusEntry(lotus210,255,8,manorMaps);
        Need(enter210.Ok && enter210.Record is {DestTerritory:205,PopRange:3877982},"lotus entry "+enter210.Reason);
        var exit210=workshop.Find(131076,3891798)!;
        Need(!workshop.LotusEntry(lotus210,1,8,manorMaps).Ok && !workshop.LotusEntry(lotus210,255,7,manorMaps).Ok &&
            !workshop.LotusEntry(guard204,255,8,manorMaps).Ok && !workshop.LotusEntry(lotus210 with {Feet=default},255,8,manorMaps).Ok &&
            workshop.Resolve(lotus210 with {Territory=205,Feet=exit210.Position},131076,3891798,manorMaps).Ok,"lotus exit");
        var return209=guard204 with {CompletedQuests=new HashSet<int>{65983}};
        var retry209=workshop.CommandRoomEntry(return209,0,2,manorMaps,65984);
        Need(retry209.Ok && retry209.Record is {DestTerritory:204,PopRange:3884000} &&
            !workshop.CommandRoomEntry(guard204,0,2,manorMaps,65984).Ok &&
            !workshop.CommandRoomEntry(return209,1,2,manorMaps,65984).Ok &&
            !workshop.CommandRoomEntry(return209,0,5,manorMaps,65984).Ok &&
            !workshop.CommandRoomEntry(return209 with {CompletedQuests=new HashSet<int>{65983,65984}},0,2,manorMaps,65984).Ok &&
            !workshop.CommandRoomEntry(return209,255,22,manorMaps).Ok,"65984 guard conditions");
        var door=workshop.Find(131137,4321649)!;
        var map=manorMaps.FieldMaps[156];
        Need(door.BaseId==2002502 && door.SameTerritory && door.DestTerritory==156 && door.PopRange==4321669 &&
            System.Numerics.Vector3.Distance(door.Dest,map.Pops[4321669].Position)<0.01,"workshop exit marker");
        Need(Reimagined.Server.FieldTerritory.Stand(map.Collision,map.Pops[4321644].Position)!=null,"workshop interior floor");
        var atDoor=new RoomWarpState(156,door.Position,false,false,false,false,false,new HashSet<int>());
        Need(workshop.Resolve(atDoor,131137,4321649,manorMaps).Ok,"workshop exit floor");
        var atGuard=atDoor with {Feet=new System.Numerics.Vector3(21.93f,20.75f,-682.06f)};
        Need(workshop.WorkshopEntry(atGuard,255,manorMaps).Record is {PopRange:4321644,SameTerritory:true} &&
            workshop.WorkshopEntry(atGuard,255,manorMaps).Ok,"workshop confirmed");
        Need(!workshop.WorkshopEntry(atGuard,2,manorMaps).Ok,"workshop before battle");
        var escapeGuard=atGuard with {CompletedQuests=new HashSet<int>{66541}};
        Need(workshop.WorkshopEntry(escapeGuard,0,manorMaps,66057,3).Ok &&
            !workshop.WorkshopEntry(atGuard,0,manorMaps,66057,3).Ok &&
            !workshop.WorkshopEntry(escapeGuard,1,manorMaps,66057,3).Ok,"escape workshop");
        var nextGuard=atGuard with {CompletedQuests=new HashSet<int>{66540}};
        foreach(var (seq,scene) in new[]{(0,2),(1,4),(3,8),(255,51)})
        {
            Need(workshop.WorkshopEntry(nextGuard,seq,manorMaps,66541,scene).Ok,"core guide "+seq);
            Need(!workshop.WorkshopEntry(nextGuard,seq,manorMaps,66541,scene+1).Ok,"wrong guide scene");
            Need(!workshop.WorkshopEntry(atGuard,seq,manorMaps,66541,scene).Ok,"guide prerequisite");
        }
        Need(!workshop.WorkshopEntry(nextGuard,2,manorMaps,66541,8).Ok,"no guide at guild");
        Need(!workshop.WorkshopEntry(atDoor,255,manorMaps).Ok,"workshop wrong side");
        Need(!workshop.WorkshopEntry(atGuard with {ZonePending=true},255,manorMaps).Ok,"workshop pending");
        Need(!new RoomWarpHost([]).WorkshopEntry(atGuard,255,manorMaps).Ok,"workshop no exit");
        Environment.SetEnvironmentVariable("OF_WORKSHOP_TRIAL","0");
        Need(!workshop.WorkshopEntry(atGuard,255,manorMaps).Ok,"workshop switch off");
        Need(!workshop.Resolve(atDoor with {Feet=door.Dest},131137,4321649,manorMaps).Ok,"workshop too far");
        Need(!workshop.Resolve(atDoor with {InCombat=true},131137,4321649,manorMaps).Ok,"workshop combat");
        Need(!workshop.Resolve(atDoor,131137,4321644,manorMaps).Ok,"workshop wrong instance");
    }
    finally { foreach(var flag in roomFlags) Environment.SetEnvironmentVariable(flag.Key,flag.Value); }
    Need(!manorMaps.Maps.ContainsKey(335),"escape default off");
    Need(manorMaps.RegisterEscapeStaging() && manorMaps.RegisterEscapeStaging(),"escape staging terrain");
    Need(!manorMaps.FieldMaps.ContainsKey(335) && !manorMaps.Maps[335].Exits.Any() &&
        manorMaps.Maps[335].Pops.Count==2,"escape staging isolation");
    var escort65=new System.Numerics.Vector3(-358.2322f,-16.2483f,-481.1271f);
    var biggs65=new System.Numerics.Vector3(-495.9526f,-3.767937f,-288.1594f);
    foreach(var stage in new[]{2,3,4,5})
        Need(manorMaps.EscapeDestination(stage,156,escort65) is {Territory:335} entry65 &&
            entry65.Pop.InstanceId==(stage==5?4305281:4304063),"escape entry "+stage);
    Need(manorMaps.EscapeDestination(5,335,biggs65) is {Pop.InstanceId:4305281} &&
        manorMaps.EscapeDestination(4,335,biggs65)==null && manorMaps.EscapeDestination(5,156,biggs65)==null &&
        manorMaps.EscapeDestination(1,156,escort65)==null,"escape handover and range");
    Need(manorMaps.EscapeDestination(6,335,default,true) is {Territory:130,Pop.InstanceId:4103351} &&
        manorMaps.EscapeDestination(5,335,default,true)==null && manorMaps.EscapeDestination(6,156,default,true)==null &&
        manorMaps.EscapeDestination(6,335,default)==null,"escape victory only");
    Need(!manorMaps.Maps.ContainsKey(1053) && !manorMaps.RegisterFinaleStaging(),"finale staging default off");
    Need(manorMaps.FinaleReturn(3,16,1044)==null,"no implicit staging");
    Need(manorMaps.RegisterFinaleTrial() && manorMaps.RegisterFinaleTrial(),"finale ground without catalog duties");
    var arena16=manorMaps.FieldMaps[1044];
    var field16=Reimagined.Server.FieldTerritory.Load(arena16,root,[],
        datasetPath:Path.Combine(root,"data/original-client/spawns/encounters/1044.json"));
    var entry16=praetorium.Duties[16].Entrance!;
    Need(Reimagined.Server.FieldTerritory.Stand(arena16.Collision,new((float)entry16[0],(float)entry16[1],(float)entry16[2]))!=null,"Praetorium arrival");
    var active16=field16.Spawns.Where(x=>!DutyCatalog.PraetoriumHeld().Contains(x.InstanceId)).ToList();
    Need(!active16.Any(x=>x.BNpcNameId is 2137 or 2143),"later battles isolated");
    foreach(var boss16 in praetorium.Duties[16].Bosses)
    {
        var row16=active16.Single(x=>x.BNpcNameId==boss16.BNpcNameId);
        Need((row16.InstanceId,row16.BNpcBaseId)==boss16.RequiredSpawn && row16.Name==boss16.Name,"Praetorium live placement");
        Console.WriteLine($"IC86 {row16.InstanceId} {row16.BNpcNameId} {row16.Home}");
    }
    var staging=manorMaps.Maps[1053];
    Need(!manorMaps.FieldMaps.ContainsKey(1053) && staging.Kind=="town" && staging.Pops.Count==3 &&
        !staging.Exits.Any() && staging.Pops.ContainsKey(9163576),"staging isolation");
    foreach(var (seq,cfc,zone,landing,pop) in new[]{(3,16,1044,1053,9168838),(5,830,1048,1053,9163577),(7,867,1052,212,4332881)})
    {
        Need(ReferenceEquals(staging.Collision,manorMaps.FieldMaps[zone].Collision),"shared terrain "+zone);
        Need(manorMaps.FinaleReturn(seq,cfc,zone) is {} arrived && arrived.Territory==landing &&
            arrived.Pop.InstanceId==pop,"finale pop "+seq);
        Need(manorMaps.FinaleReturn(seq-1,cfc,zone)==null && manorMaps.FinaleReturn(seq,cfc+1,zone)==null &&
            manorMaps.FinaleReturn(seq,cfc,zone==1044?1048:1044)==null,"reject other phase or arena "+seq);
    }
    foreach(var (seq,cfc,zone,content,pop) in new[]{(3,16,1044,86,9168838),(5,830,1048,20082,9163577)})
    {
        var encounter=new DutyDef(cfc,"test",zone,4,50,50,60,70058,[],[],null,null,0);
        var session=new DutySession(encounter,1,DutyParty.Plan(4,"tank")!,(147,0,0,0,0));
        (int,double,double,double,double)? Landing(int step,int duty,int source)
        {
            if (manorMaps.FinaleReturn(step,duty,source) is not {} dest) return null;
            var point=dest.Pop.Position;
            return (dest.Territory,point.X,point.Y,point.Z,dest.Pop.Facing);
        }
        Need(session.Enter(1)==null && DutyHost.FinaleExit(session,"leave",seq,Landing)==null,"no early warp");
        Need(session.DirectorCleared(1,zone,content) && DutyHost.FinaleExit(session,"abandon",seq,Landing)==null &&
            DutyHost.FinaleExit(session,"leave",seq-1,Landing)==null &&
            DutyHost.FinaleExit(session,"leave",seq,(_,_,_)=>null)==null,"no abandoned or missing warp");
        var expected=staging.Pops[pop];
        Need(DutyHost.FinaleExit(session,"leave",seq,Landing) is {} point &&
            point==(1053,(double)expected.Position.X,(double)expected.Position.Y,(double)expected.Position.Z,expected.Facing) &&
            session.Leave()==null && DutyHost.FinaleExit(session,"leave",seq,Landing)==null,"finale exit only once");
    }
    var westField=manorMaps.FieldMaps[140];
    Need(westField.BgName=="w1f1" &&
        Reimagined.Server.FieldTerritory.Stand(westField.Collision,new(-689f,65.1f,-815f)) is {} westFloor &&
        Math.Abs(westFloor.Y-65.1f)<1,"IC5060 managed SG center");
    Need(Reimagined.Server.FieldTerritory.Stand(westField.Collision,new(-662.24f,62.347f,-805.476f)) is {} westDoor &&
        Math.Abs(westDoor.Y-62.347f)<1,"IC5060 marker");
    var def65=bindings[66057];
    var floor65=manorMaps.FieldMaps[def65.HostTerritoryId].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor65,new((float)def65.StartX,(float)def65.StartY,(float)def65.StartZ))!=null,"QB65 entry ground");
    foreach(var e in def65.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor65,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB65 enemy floor "+e.Param);
    foreach(var flag in new[]{"OF_QB65","OF_QUEST_EOBJ"})
    {
        Environment.SetEnvironmentVariable(flag,"0");
        Need(!QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json")).ContainsKey(66057),"QB65 closed "+flag);
        Environment.SetEnvironmentVariable(flag,"1");
    }
    var def64=bindings[66541];
    var floor64=manorMaps.FieldMaps[def64.HostTerritoryId].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor64,new((float)def64.StartX,(float)def64.StartY,(float)def64.StartZ))!=null,"QB64 entry ground");
    foreach(var e in def64.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor64,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB64 enemy floor "+e.Param);
    var def63=bindings[66540];
    var floor63=manorMaps.FieldMaps[def63.HostTerritoryId].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor63,new((float)def63.StartX,(float)def63.StartY,(float)def63.StartZ))!=null,"QB63 entry ground");
    foreach(var e in def63.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor63,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB63 enemy floor "+e.Param);
    Console.WriteLine($"PASS QB63 entry and {def63.Enemies.Count} enemy floors");
    foreach(var flag in new[]{"OF_QB63","OF_QUEST_EOBJ"})
    {
        Environment.SetEnvironmentVariable(flag,"0");
        Need(!QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json")).ContainsKey(66540),"QB63 disabled "+flag);
        Environment.SetEnvironmentVariable(flag,"1");
    }
    Environment.SetEnvironmentVariable("OF_QB11","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"forest-off"),[65981],Console.WriteLine)==original,"QB11 disabled");
    Environment.SetEnvironmentVariable("OF_QB11","1");
    var forest=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"forest"),[65981],Console.WriteLine),original);
    Need(plain.Find(65981)==null && forest.Find(65981)?.IsTrial==true,"QB11 trial");
    var surveyTrial=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"survey65711"),[65981,65711,69391],Console.WriteLine),original);
    Need(surveyTrial.Find(65711)?.IsTrial==true && plain.Find(65711)==null,"survey trial");
    var prison=QuestCatalog.LoadTrial(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"prison"),[65665,65913,65915,65917,65923,65697,65983,65985,66043],Console.WriteLine),original);
    Need(prison.Find(65665)?.IsTrial==true && plain.Find(65665)==null,"prison trial");
    var def11=bindings[65981];
    Need(def11.QuestBattleId==11 && def11.TerritoryTypeId==233 && def11.HostTerritoryId==148 &&
         def11.Cfc==296 && def11.LevelSync==9 && def11.PromptSeq==1 && def11.BattleSeq==2 &&
         def11.PromptActors.SequenceEqual(new[]{("eobj",2000953)}) && def11.AllBound &&
         def11.Enemies.Count==13 && def11.Enemies.Select(e=>e.LevelRow).Distinct().Count()==13,"QB11 binding");
    var floor11=manorMaps.FieldMaps[148].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor11,new((float)def11.StartX,(float)def11.StartY,(float)def11.StartZ))!=null,"QB11 entry ground");
    foreach(var e in def11.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor11,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB11 enemy floor "+e.Param);
    foreach(var flag in new[]{"OF_QB11","OF_QUEST_EOBJ"})
    {
        Environment.SetEnvironmentVariable(flag,"0");
        Need(!QuestBattleInstanceDef.Load(QuestBattlePrompt.Discover(original)!).ContainsKey(65981),"QB11 disabled "+flag);
        Environment.SetEnvironmentVariable(flag,"1");
    }
    Environment.SetEnvironmentVariable("OF_QB_BIND","strict");
    Need(!def11.AllBound,"QB11 client names still open");
    Environment.SetEnvironmentVariable("OF_QB_BIND",null);
    Console.WriteLine("PASS QB11 gates, entry and 13 enemy floors");
    var def86=bindings[66503];
    var floor86=manorMaps.FieldMaps[def86.HostTerritoryId].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor86,new((float)def86.StartX,(float)def86.StartY,(float)def86.StartZ))!=null,"QB86 entry ground");
    foreach(var e in def86.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor86,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB86 enemy floor "+e.Param);
    Console.WriteLine($"PASS QB86 entry and {def86.Enemies.Count} enemy floors");
    Environment.SetEnvironmentVariable("OF_QB86","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"song86-off"),[66503],Console.WriteLine)==original,"QB86 disabled");
    Environment.SetEnvironmentVariable("OF_QB86","1");
    var song86Path=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"song86"),[66503],Console.WriteLine);
    var song86Trial=QuestCatalog.LoadTrial(song86Path,original);
    Need(plain.Find(66503)==null && song86Trial.Find(66503)?.IsTrial==true,"QB86 trial");
    var def62=bindings[66519];
    var floor62=manorMaps.FieldMaps[def62.HostTerritoryId].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor62,new((float)def62.StartX,(float)def62.StartY,(float)def62.StartZ))!=null,"QB62 entry ground");
    foreach(var e in def62.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor62,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB62 enemy floor "+e.Param);
    Console.WriteLine($"PASS QB62 entry and {def62.Enemies.Count} enemy floors");
    Environment.SetEnvironmentVariable("OF_QB62","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"rescue62-off"),[66519],Console.WriteLine)==original,"QB62 disabled");
    Environment.SetEnvironmentVariable("OF_QB62","1");
    var rescue62Path=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"rescue62"),[66519],Console.WriteLine);
    var rescue62Trial=QuestCatalog.LoadTrial(rescue62Path,original);
    Need(plain.Find(66519)==null && rescue62Trial.Find(66519)?.IsTrial==true,"QB62 trial");
    var def61=bindings[66477];
    var floor61=manorMaps.FieldMaps[def61.HostTerritoryId].Collision;
    Need(Reimagined.Server.FieldTerritory.Stand(floor61,new((float)def61.StartX,(float)def61.StartY,(float)def61.StartZ))!=null,"QB61 entry ground");
    foreach(var e in def61.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor61,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB61 enemy floor "+e.Param);
    Console.WriteLine($"PASS QB61 entry and {def61.Enemies.Count} enemy floors");
    Environment.SetEnvironmentVariable("OF_QB61","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"dragon-off"),[66477],Console.WriteLine)==original,"QB61 disabled");
    Environment.SetEnvironmentVariable("OF_QB61","1");
    Environment.SetEnvironmentVariable("OF_DUTY_GARUDA_TRIAL","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"wind58-off"),[66055],Console.WriteLine)==original,"Stone Garuda disabled");
    Environment.SetEnvironmentVariable("OF_DUTY_GARUDA_TRIAL","1");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"footprint-off"),[66517],Console.WriteLine)==original,"footprint off");
    Environment.SetEnvironmentVariable("OF_QUEST_EOBJ","1");
    var footprintPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"footprint"),[66517],Console.WriteLine);
    var footprintTrial=QuestCatalog.LoadTrial(footprintPath,original);
    Need(plain.Find(66517)==null && footprintTrial.Find(66517)?.IsTrial==true,"footprint opt in");
    var wind58Path=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"wind58"),[66055],Console.WriteLine);
    var wind58Trial=QuestCatalog.LoadTrial(wind58Path,original);
    Need(plain.Find(66055)==null && wind58Trial.Find(66055)?.Step(2)?.DutyClearCfcId==58,"Stone Garuda trial");
    Environment.SetEnvironmentVariable("OF_DUTY_VIGIL_TRIAL","0");
    Need(QuestTrial.Resolve(original,root,Path.Combine(sandbox,"stone11-off"),[66488],Console.WriteLine)==original,"Stone Vigil disabled");
    Environment.SetEnvironmentVariable("OF_DUTY_VIGIL_TRIAL","1");
    var crystalPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"crystals"),[66492],Console.WriteLine);
    var crystalTrial=QuestCatalog.LoadTrial(crystalPath,original);
    Need(plain.Find(66492)==null && crystalTrial.Find(66492)?.IsTrial==true,"crystal trial");
    var stone11Path=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"stone11"),[66488],Console.WriteLine);
    var stone11Trial=QuestCatalog.LoadTrial(stone11Path,original);
    Need(plain.Find(66488)==null && stone11Trial.Find(66488)?.Step(3)?.DutyClearCfcId==11,"Stone Vigil trial");
    var dragonPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"dragon"),[66477],Console.WriteLine);
    var dragonTrial=QuestCatalog.LoadTrial(dragonPath,original);
    Need(plain.Find(66477)==null && dragonTrial.Find(66477)?.IsTrial==true,"QB61 trial");
    var def60=bindings[66448];
    var floor60=manorMaps.FieldMaps[def60.HostTerritoryId].Collision;
    var p60=Reimagined.Server.InquestPickup.Position;
    var reach60=Reimagined.Server.FieldTerritory.Stand(floor60,p60);
    Need(reach60 is {} spot60 && System.Numerics.Vector3.DistanceSquared(spot60,p60)<=25,"QB60 rosary ground "+reach60);
    Need(Reimagined.Server.FieldTerritory.Stand(floor60,new((float)def60.StartX,(float)def60.StartY,(float)def60.StartZ))!=null,"QB60 entry ground");
    foreach(var e in def60.Enemies)
        Need(Reimagined.Server.FieldTerritory.Stand(floor60,new((float)e.X,(float)e.Y,(float)e.Z),1.5f,6f)!=null,"QB60 enemy floor "+e.Param);
    Console.WriteLine($"PASS QB60 entry, {def60.Enemies.Count} enemy floors, pickup at {reach60}");
    var snowLetterPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"snowLetter"),[66476],Console.WriteLine);
    var snowLetterTrial=QuestCatalog.LoadTrial(snowLetterPath,original);
    Need(plain.Find(66476)==null && snowLetterTrial.Find(66476)?.IsTrial==true,"snowLetter trial");
    var snowPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"snow"),[66475],Console.WriteLine);
    var snowTrial=QuestCatalog.LoadTrial(snowPath,original);
    Need(plain.Find(66475)==null && snowTrial.Find(66475)?.IsTrial==true,"snow trial");
    var mealsPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"meals"),[66463],Console.WriteLine);
    var mealsTrial=QuestCatalog.LoadTrial(mealsPath,original);
    Need(plain.Find(66463)==null && mealsTrial.Find(66463)?.IsTrial==true,"meals trial");
    var inquestPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"inquest"),[66448],Console.WriteLine);
    var inquestTrial=QuestCatalog.LoadTrial(inquestPath,original);
    Need(plain.Find(66448)==null && inquestTrial.Find(66448)?.IsTrial==true,"inquest trial");
    var cluePath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"clues"),[66447],Console.WriteLine);
    var clueTrial=QuestCatalog.LoadTrial(cluePath,original);
    Need(plain.Find(66447)==null && clueTrial.Find(66447)?.IsTrial==true,"clues trial");
    var vigilPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"vigil"),[66446],Console.WriteLine);
    var vigilTrial=QuestCatalog.LoadTrial(vigilPath,original);
    Need(plain.Find(66446)==null && vigilTrial.Find(66446)?.IsTrial==true,"vigil trial");
    var letterPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"letter"),[66426],Console.WriteLine);
    var letterTrial=QuestCatalog.LoadTrial(letterPath,original);
    Need(plain.Find(66426)==null && letterTrial.Find(66426)?.IsTrial==true,"letter trial");
    var cargoPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"cargo"),[66425],Console.WriteLine);
    var cargoTrial=QuestCatalog.LoadTrial(cargoPath,original);
    Need(plain.Find(66425)==null && cargoTrial.Find(66425)?.IsTrial==true,"cargo trial");
    var riderPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"rider"),[66422],Console.WriteLine);
    var riderTrial=QuestCatalog.LoadTrial(riderPath,original);
    Need(plain.Find(66422)==null && riderTrial.Find(66422)?.IsTrial==true,"rider trial");
    var investigationPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"investigation"),[66054],Console.WriteLine);
    var investigationTrial=QuestCatalog.LoadTrial(investigationPath,original);
    Need(plain.Find(66054)==null && investigationTrial.Find(66054)?.Step(255)?.ReportTradeNpc==1006355,"investigation trial");
    var funeralPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"funeral"),[66412],Console.WriteLine);
    var funeralTrial=QuestCatalog.LoadTrial(funeralPath,original);
    Need(plain.Find(66412)==null && funeralTrial.Find(66412)?.IsTrial==true,"funeral trial");
    var sandsPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"sands-arrival"),[66053],Console.WriteLine);
    var sandsQuest=QuestCatalog.LoadTrial(sandsPath,original);
    Need(plain.Find(66053)==null && sandsQuest.Find(66053)?.Step(2)?.ArrivalTerritory==212,"Sands trial");
    var titanQuestPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"titan"),[66393],Console.WriteLine);
    var titanQuest=QuestCatalog.LoadTrial(titanQuestPath,original);
    Need(plain.Find(66393)==null && titanQuest.Find(66393)?.Step(2)?.DutyClearCfcId==57,"Titan trial");
    var brayPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"bray"),[66368],Console.WriteLine);
    var brayTrial=QuestCatalog.LoadTrial(brayPath,original);
    Need(plain.Find(66368)==null && brayTrial.Find(66368)?.Step(3)?.DutyClearCfcId==8,"opt-in Bray");
    var desertPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"desert"),[66357,66358],Console.WriteLine);
    var desertTrial=QuestCatalog.LoadTrial(desertPath,original);
    Need(new[]{66357,66358}.All(id=>plain.Find(id)==null && desertTrial.Find(id)?.Bait!=null),"desert trials");
    var coastPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"coast"),[66348],Console.WriteLine);
    var coastTrial=QuestCatalog.LoadTrial(coastPath,original);
    Need(plain.Find(66348)==null && coastTrial.Find(66348)?.Bait!=null,"opt-in coast");
    var windPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"windmill"),[66345,66346],Console.WriteLine);
    var windTrial=QuestCatalog.LoadTrial(windPath,original);
    Need(plain.Find(66345)==null && plain.Find(66346)==null && windTrial.Find(66345)?.Step(1)?.Kills.Count==5 &&
        windTrial.Find(66346)?.Step(1)?.Kills.Count==1,"windmill trials");
    var lilyPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"lily"),[66336],Console.WriteLine);
    var lilyTrial=QuestCatalog.LoadTrial(lilyPath,original);
    Need(plain.Find(66336)==null && lilyTrial.Find(66336)?.Step(255)?.ReportTradeNpc==1006263,"opt-in button");
    var medrodPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"medrod"),[69399],Console.WriteLine);
    var medrodTrial=QuestCatalog.LoadTrial(medrodPath,original);
    Need(plain.Find(69399)==null && medrodTrial.Find(69399)?.Step(255)?.EmoteIds.SequenceEqual([35])==true,"opt-in soothe");
    Need(plain.Find(66088)==null && banquetTrial.Find(66088)!=null,"opt-in banquet");
    var captainPath=QuestTrial.Resolve(original,root,Path.Combine(sandbox,"captain"),[65872],Console.WriteLine);
    var captainTrial=QuestCatalog.LoadTrial(captainPath,original);
    Need(captainTrial.Battles.Served(65872) && bindings.ContainsKey(65872),"QB39 enabled");
    foreach(var (job,intro,starterId,followId) in new[] {
        ("GLA",66104,65789,65822), ("PGL",66105,66069,66089), ("THM",66106,65881,65882),
        ("LNC",65621,65559,65754), ("ARC",65659,65557,65755), ("CNJ",65660,65558,65747)})
    foreach(var order in orders)
    {
        if(selectedJobs!=null && !selectedJobs.Contains(job)) continue;
        bool ul=intro>=66104;
        var cat=ul?trial:plain;
        int first=ul?66130:65575, issuer=ul?1003987:1001148, host=ul?1003988:1001140;
        int cityNpc=ul?1001353:1000100, station=ul?66131:65564, outpost=ul?1003995:1000421;
        var row=oldTable.Find(intro)!;
        var s=Fresh(job,cat,oldTable);
        var route=RunService.StarterRoute(job,true)!;
        int Level()=>s.GetQuestSnapshot(Op()).Level;
        void Reject(QuestOutcome result,string reason) =>
            Need(!result.Accepted && result.Reason==reason,$"{job}/{order}: expected {reason}, got {result.Reason}");
        long Finish(int id,int npc,bool choice=false)
        {
            if(choice) Reject(s.QuestComplete(Op(),id,npc,-1),"bad-reward-choice");
            var report=s.QuestComplete(Op(),id,npc,0);
            Yes(report,$"{job}/{order} report {id}");
            No(s.QuestComplete(Op(),id,npc,0),$"double report {id}");
            return report.Reward!.Exp;
        }
        Need(Level()==1 && !s.GetQuestSnapshot(Op()).Completed.Any(),"fresh character");
        Reject(s.QuestIntroAccept(Op(),intro,host),"prerequisite");
        Yes(s.QuestAccept(Op(),first,issuer),"first");
        long firstXp=Finish(first,host);
        int alternate=ul?(intro==66104?66105:66104):(intro==65621?65659:65621);
        Reject(s.QuestIntroAccept(Op(),alternate,host),"class");
        Yes(s.QuestIntroAccept(Op(),intro,host),"tour");
        Need(OpeningRules.ExitCity(cat.Find(intro)!,ul?182:183,towns)==(ul?130:132),"exit rule");
        Need(row.AetheryteId==(ul?9:2) && row.GuildNpc==route.Issuer,"tour data");
        QuestOutcome Credit(char code)=>code switch {
            'a'=>s.QuestIntroTodo(Op(),intro,"aetheryte",0,row.AetheryteId),
            'g'=>s.QuestIntroTodo(Op(),intro,"guild",row.GuildNpc,0),
            _=>s.QuestIntroTodo(Op(),intro,"merchant",row.MerchantNpc,0)
        };
        No(Credit('a'),"attune first");
        for(int i=0;i<3;i++)
        {
            if(order[i]=='a') Need(s.AetheryteAttune(Op(),row.AetheryteId).Accepted,"attune");
            var step=Credit(order[i]);
            Need(step.Accepted && step.Entry?.Seq==(i==2?255:1),$"{job}/{order} tour {i}: {step.Reason}");
            No(Credit(order[i]),"duplicate tour");
        }
        long introXp=Finish(intro,cityNpc);
        Need(firstXp==133 && introXp==178 && Level()==3,"welcome + tour EXP");
        Reject(s.QuestAccept(Op(),station,cityNpc),"level");
        Need(route.Quest==starterId && route.Follow==followId,"class route");
        // Synthetic kill credits only. No combat XP or direct character edits.
        var starterXp=ClassQuest(s,job).Reward!.Exp;
        Need(starterXp==190 && Level()==3,"starter EXP");
        Reject(s.QuestAccept(Op(),station,cityNpc),"level");
        var follow=cat.Find(followId)!;
        Yes(s.QuestAccept(Op(),followId,follow.IssuerNpc),"sibling prerequisite");
        No(s.QuestComplete(Op(),followId,follow.ReceiverNpc,0),"skip followup hunt");
        var kills=follow.Step(1)!.Kills;
        Need(kills.Any(),"missing followup objectives");
        foreach(var k in kills)
            for(int i=0;i<k.Qty;i++)
                Need(s.QuestKill(Op(),k.BNpcNameId).Any(x=>x.Quest==followId),"synthetic followup credit");
        Need(Level()==3,"kill credit changed level");
        long followXp=Finish(followId,follow.ReceiverNpc);
        Need(followXp==190 && Level()==4,"quest-only level 4");
        int next=ul?66207:65737;
        Reject(s.QuestAccept(Op(),next,outpost),"prerequisite");
        Yes(s.QuestAccept(Op(),station,cityNpc),"station");
        Finish(station,outpost,true);
        Yes(s.QuestAccept(Op(),next,outpost),"next");
        if(ul)
        {
            Need(s.TradeMultiHandles(66207),"per-NPC trade disabled");
            No(s.QuestHandOver(Op(),66207,outpost),"wrong guard");
            for(int i=0;i<3;i++)
            {
                int guard=1004599+"agm".IndexOf(order[i]);
                No(s.QuestComplete(Op(),66207,outpost,0),"early delivery");
                var trade=s.QuestHandOver(Op(),66207,guard);
                Need(trade.Accepted && trade.Entry?.Seq==(i==2?255:1),$"{job}/{order}: guard {guard} {trade.Reason}");
                if(i<2) Reject(s.QuestHandOver(Op(),66207,guard),"already-credited");
            }
            Reject(s.QuestAccept(Op(),66086,outpost),"prerequisite");
        }
        Finish(next,outpost,true);
        if(ul) Yes(s.QuestAccept(Op(),66086,outpost),"accept only; QB37 not run");
        var end=s.GetQuestSnapshot(Op());
        Need(ul ? end.Active.Count==1 && end.Active.Single().Quest==66086 && end.Active.Single().Seq==1
                : end.Active.Count==0,"final active set");
        var done=end.Completed;
        var restored = Fresh(job,cat,oldTable,true);
        var after = restored.GetQuestSnapshot(Op());
        Need(after.Level == end.Level && after.Completed.Order().SequenceEqual(done.Order())
             && after.Active.Select(e => (e.Quest,e.Seq)).SequenceEqual(end.Active.Select(e => (e.Quest,e.Seq))), "reload drift");
        No(restored.QuestComplete(Op(),next,outpost,0), "double report after reload");
        Need(done.Order().SequenceEqual(new[]{first,intro,starterId,followId,station,next}.Order()),"completed set");
        if (!ul)
        {
            const int quest=65981;
            var woods=Fresh(job,forest,oldTable,true);
            RouteLevel(woods,job,5);
            Yes(woods.QuestAccept(Op(),quest,outpost),"QB11 accept");
            int Phase()=>woods.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==quest).Seq;
            int area=134;
            var instance11=new QuestBattleInstanceHost(bindings,forest,woods,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
            {
                DutyOn=()=>true, SourceTerritory=()=>area,
                EnterWorld=(def,story,comp)=>{
                    Need(def.Cfc==296 && story.Enemies.Count()==13 && !comp,"QB11 instance");
                    return (null,new QuestBattleSpot(148,323.626,0.371,-309.542,0));
                }
            };
            var host11=new StationTrial(StationTrial.Parse(null,"instance",""),forest,woods,_=>Op(),_=>{}) {Instance=instance11};
            No(host11.BattleCheck(quest,11,0,2000953,3802075),"wrong forest");
            area=148;
            No(host11.BattleEnter(quest,11,0,2000953,4202446),"wrong object site");
            No(woods.QuestInteract(Op(),quest,2001194,4202446),"no early recovery");
            No(woods.QuestInteract(Op(),quest,2000953,3802075),"QB11 prompt alone cannot advance");
            No(woods.QuestBattleResult(Op(),quest,11,true),"QB11 raw win refused");
            No(woods.ForestVictory(Op(),11,148,233,2000953,4202446),"QB11 wrong launch site");
            No(woods.ForestVictory(Op(),11,148,232,2000953,3802075),"QB11 wrong instance");
            Environment.SetEnvironmentVariable("OF_QB_WIRE","seq=early");
            try { No(host11.BattleCheck(quest,11,0,2000953,3802075),"QB11 no early sequence"); }
            finally { Environment.SetEnvironmentVariable("OF_QB_WIRE",null); }
            Need(Phase()==1,"QB11 no partial prompt");
            Yes(host11.BattleCheck(quest,11,0,2000953,3802075),"QB11 check");
            Need(Phase()==1 && instance11.TakePendingEnter()==null,"QB11 not entered");
            foreach(var outcome in new[]{"lost","abandoned","timeout","won"})
            {
                Yes(host11.BattleEnter(quest,11,0,2000953,3802075),"QB11 enter");
                Need(instance11.TakePendingEnter()!=null && Phase()==1,"QB11 pending");
                var result=instance11.Result(outcome)!.Value;
                Need(result.Quest.Count==(outcome=="won"?1:0) && result.Quest.All(x=>x.Accepted && x.Entry?.Seq==3),"QB11 results");
                Need(instance11.Result("won")==null && instance11.Return()!=null && Phase()==(outcome=="won"?3:1),"QB11 return");
            }
            No(woods.ForestVictory(Op(),11,148,233,2000953,3802075),"QB11 duplicate win");
            No(woods.QuestInteract(Op(),quest,2001194,4202446,1),"QB11 wrong recovery action");
            No(woods.QuestInteract(Op(),quest,2000953,3802075),"old forest site");
            No(woods.QuestInteract(Op(),quest,2001194,3802075),"wrong recovery site");
            Yes(woods.QuestInteract(Op(),quest,2001194,4202446),"recover after win");
            Need(Phase()==255,"QB11 report ready");
            No(woods.QuestComplete(Op(),quest,outpost,-1),"QB11 trade required");
            No(woods.QuestHandOver(Op(),quest,1000449),"QB11 wrong recipient");
            Yes(woods.QuestHandOver(Op(),quest,outpost),"QB11 handover");
            Yes(woods.QuestHandOver(Op(),quest,outpost),"QB11 retry after cancelled reward");
            Yes(woods.QuestComplete(Op(),quest,outpost,-1),"QB11 report");
            Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(quest),"QB11 saved");
            Console.WriteLine($"PASS QB11 synthetic outcomes and report {job} {order}");
            var eggs=Fresh(job,forest,oldTable,true);
            const int sacs=69390, recipient=1000449;
            Yes(eggs.QuestAccept(Op(),sacs,outpost),"forest collection");
            No(eggs.QuestHandOver(Op(),sacs,recipient),"early eggs");
            Need(!eggs.QuestKill(Op(),44).Any(x=>x.Quest==sacs),"wrong monster");
            for(int count=1;count<=3;count++)
            {
                // Exercise continuity without a seeded report quantity.
                if(count==3 && order=="agm") Environment.SetEnvironmentVariable("OF_QUEST_VARS_SEED","off");
                var credited=eggs.QuestKill(Op(),43).Single(x=>x.Quest==sacs);
                Environment.SetEnvironmentVariable("OF_QUEST_VARS_SEED",null);
                Need(credited.Seq==(count==3?255:1) && credited.Counters["UI8BH"]==count,"egg count "+count);
                eggs=Fresh(job,forest,oldTable,true);
                Need(eggs.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==sacs).Counters["UI8BH"]==count,"egg reload");
            }
            Need(!eggs.QuestKill(Op(),43).Any(x=>x.Quest==sacs),"extra egg");
            No(eggs.QuestHandOver(Op(),sacs,outpost),"wrong egg receiver");
            No(eggs.QuestComplete(Op(),sacs,recipient,-1),"egg trade first");
            Yes(eggs.QuestHandOver(Op(),sacs,recipient),"egg handover");
            eggs=Fresh(job,forest,oldTable,true);
            var payment=eggs.QuestComplete(Op(),sacs,recipient,-1);
            Yes(payment,"egg report");
            Need(payment.Reward is {Gil:151,Items:[{ItemId:4552,Count:1}]},"egg reward");
            No(Fresh(job,plain,oldTable,true).QuestComplete(Op(),sacs,recipient,-1),"duplicate egg payment");
            Console.WriteLine($"PASS 69390 collection, handover and reward {job} {order}");
            var survey=Fresh(job,surveyTrial,oldTable,true);
            Yes(survey.QuestAccept(Op(),65711,recipient),"survey accept");
            int[] bases=[2000141,2000147,2000148,2000149], surveySites=[2538891,2648853,2648854,2648855];
            var indexes=order.Select(c=>"agm".IndexOf(c)).ToList();
            indexes.Insert(Array.IndexOf(orders,order)%4,3);
            No(survey.QuestInteract(Op(),65711,bases[1],surveySites[2]),"swapped toolboxes");
            int books=0,boxes=0,ropes=0;
            foreach(int index in indexes)
            {
                Yes(survey.QuestInteract(Op(),65711,bases[index],surveySites[index]),"survey item "+index);
                if(index==0) books++; else if(index==3) ropes++; else boxes++;
                survey=Fresh(job,surveyTrial,oldTable,true);
                No(survey.QuestInteract(Op(),65711,bases[index],surveySites[index]),"duplicate survey");
                var found=survey.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65711);
                int Count(string key)=>found.Counters.GetValueOrDefault("UI8"+key);
                Need(books+boxes+ropes==4 ?
                    found.Seq==255 && Count("BH")==1 && Count("BL")==2 && Count("CH")==1 :
                    found.Seq==1 && Count("AL")==books && Count("BH")==boxes && Count("BL")==ropes &&
                    Count("CH")==books && Count("CL")==boxes && Count("DH")==ropes,"survey counters");
            }
            No(survey.QuestComplete(Op(),65711,1000685,0),"survey trade first");
            Yes(survey.QuestHandOver(Op(),65711,1000685),"survey trade");
            No(survey.QuestComplete(Op(),65711,1000685,-1),"survey reward choice");
            int choice=Array.IndexOf(orders,order)%3;
            var paid=survey.QuestComplete(Op(),65711,1000685,choice);
            Yes(paid,"survey reward");
            Need(paid.Reward is {Gil:179} && paid.Reward.Items.Single().ItemId==new[]{3008,3000,5824}[choice],"survey selected gear");
            No(Fresh(job,plain,oldTable,true).QuestComplete(Op(),65711,1000685,choice),"duplicate survey");
            Console.WriteLine($"PASS 65711 survey {job} {order}");
            var nest=Fresh(job,surveyTrial,oldTable,true);
            const int eggQuest=69391;
            Yes(nest.QuestAccept(Op(),eggQuest,1000685),"nest accept");
            int insertion=Array.IndexOf(orders,order)%4;
            No(nest.QuestInteract(Op(),eggQuest,2000010,1450122),"wrong nest");
            Need(!nest.QuestKill(Op(),142).Any(x=>x.Quest==eggQuest),"base is not name");
            int nestKills=0;
            for(int i=0;i<4;i++)
            {
                No(nest.QuestTalk(Op(),eggQuest,1000685),"both forest objectives required");
                if(i==insertion)
                {
                    Yes(nest.QuestInteract(Op(),eggQuest,2000010,1450121),"egg collection");
                    No(nest.QuestInteract(Op(),eggQuest,2000010,1450121),"duplicate egg");
                }
                else
                {
                    Need(nest.QuestKill(Op(),120).Single().Quest==eggQuest,"forest defeat");
                    nestKills++;
                }
                nest=Fresh(job,surveyTrial,oldTable,true);
                var stepEgg=nest.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==eggQuest);
                int egg=i>=insertion?1:0;
                Need(i==3 ? stepEgg.Seq==2 && stepEgg.Counters["UI8BH"]==1 :
                    stepEgg.Seq==1 && stepEgg.Counters.GetValueOrDefault("UI8AL")==egg &&
                    stepEgg.Counters.GetValueOrDefault("UI8BL")==egg &&
                    stepEgg.Counters.GetValueOrDefault("UI8BH")==nestKills,"nest progress");
                if(nestKills==3) Need(!nest.QuestKill(Op(),120).Any(),"extra defeat");
            }
            Yes(nest.QuestTalk(Op(),eggQuest,1000685),"return to surveyor");
            No(nest.QuestComplete(Op(),eggQuest,1000408,3),"egg trade first");
            Yes(nest.QuestHandOver(Op(),eggQuest,1000408),"egg delivered");
            var nestReward=nest.QuestComplete(Op(),eggQuest,1000408,3);
            Yes(nestReward,"egg reward");
            Need(nestReward.Reward is {Gil:186,Items:[{ItemId:5824,Count:2}]},"egg reward amount");
            Need(Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(eggQuest),"egg saved");
            Console.WriteLine($"PASS 69391 {job} egg after {insertion} defeats");
            var rescue15=Fresh(job,prison,oldTable,true);
            const int prisonId=65665;
            RouteLevel(rescue15,job,9);
            Yes(rescue15.QuestAccept(Op(),prisonId,outpost),"rescue accept");
            Yes(rescue15.QuestTalk(Op(),prisonId,1000465),"rescue briefing");
            int RescueSeq()=>rescue15.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==prisonId).Seq;
            for(int i=0;i<5;i++)
            {
                No(rescue15.QuestTalk(Op(),prisonId,1000740),"no early mage");
                int prisoner=1000512+(Array.IndexOf(orders,order)+i*2)%5;
                var freed=rescue15.QuestTalk(Op(),prisonId,prisoner);
                Yes(freed,"rescue "+prisoner);
                rescue15=Fresh(job,prison,oldTable,true);
                No(rescue15.QuestTalk(Op(),prisonId,prisoner),"rescue duplicate");
                Need(i==4?RescueSeq()==3:RescueSeq()==2 && freed.Entry!.Counters["UI8AL"]==i+1,"rescue count");
            }
            var host15=new QuestBattleInstanceHost(bindings,prison,rescue15,_=>Op(),_=>{},QuestBattleInstanceHost.ParseTokens(""))
            {
                DutyOn=()=>true, SourceTerritory=()=>148,
                EnterWorld=(def,story,comp)=>{
                    Need(def.TerritoryTypeId==225 && def.HostTerritoryId==148 && story.Enemies.Count()==1,"QB15 instance");
                    return (null,new QuestBattleSpot(148,1,2,3,0));
                }
            };
            var station15=new StationTrial(StationTrial.Parse(null,"instance",""),prison,rescue15,_=>Op(),_=>{}) {Instance=host15};
            No(station15.BattleEnter(prisonId,15,1000516,0,0),"wrong rescue actor");
            foreach(string outcome in new[]{"lost","timeout","abandoned","won"})
            {
                Yes(station15.BattleCheck(prisonId,15,1000740,0,0),"QB15 check");
                Need(RescueSeq()==3 && host15.TakePendingEnter()==null,"QB15 check only");
                Yes(station15.BattleEnter(prisonId,15,1000740,0,0),"QB15 enter");
                Need(host15.TakePendingEnter()!=null && RescueSeq()==3,"QB15 pending");
                var outcome15=host15.Result(outcome)!.Value;
                Need(outcome15.Quest.Count==(outcome=="won"?2:0) && outcome15.Quest.All(x=>x.Accepted) &&
                    host15.Result("won")==null && host15.Return()!=null && RescueSeq()==(outcome=="won"?5:3),"QB15 result");
            }
            Yes(rescue15.QuestTalk(Op(),prisonId,1000465),"rescue return");
            var prisonPay=rescue15.QuestComplete(Op(),prisonId,1000100,-1);
            Yes(prisonPay,"rescue report");
            Need(prisonPay.Reward?.Gil==206 && Fresh(job,plain,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(prisonId),"rescue saved");
            Console.WriteLine($"PASS 65665 five rescues and synthetic QB15 {job} {order}");
            var trail=Fresh(job,prison,oldTable,true);
            RouteLevel(trail,job,10);
            Yes(trail.QuestAccept(Op(),65712,1000100),"trail accept");
            No(trail.QuestComplete(Op(),65712,1000470,-1),"trail choice");
            var trailPay=trail.QuestComplete(Op(),65712,1000470,choice);
            Yes(trailPay,"trail report");
            Need(trailPay.Reward!.Items.Single().ItemId==new[]{3318,3316,5824}[choice],"trail gear");
            Yes(trail.QuestAccept(Op(),65912,1000470),"hunt accept");
            Need(!trail.QuestKill(Op(),218).Any(x=>x.Quest==65912),"early hunt");
            Yes(trail.QuestTalk(Op(),65912,1000748),"hunt briefing");
            Need(!trail.QuestKill(Op(),219).Any(x=>x.Quest==65912),"wrong hunt");
            for(int hit199=1;hit199<=4;hit199++)
            {
                var hunt199=trail.QuestKill(Op(),218).Single(x=>x.Quest==65912);
                Need(hunt199.Seq==(hit199==4?255:2),"hunt progress");
                trail=Fresh(job,prison,oldTable,true);
            }
            Need(!trail.QuestKill(Op(),218).Any(x=>x.Quest==65912),"extra hunt");
            var huntPay=trail.QuestComplete(Op(),65912,1000748,choice);
            Yes(huntPay,"hunt report");
            Need(huntPay.Reward!.Items.Single().ItemId==new[]{3016,3015,5824}[choice],"hunt gear");
            Yes(trail.QuestAccept(Op(),65913,1000435),"mushroom accept");
            int[] sites199=[3800559,3800562,3800569,3800617];
            foreach(int i199 in indexes)
            {
                No(trail.QuestComplete(Op(),65913,1000436,choice),"early mushroom report");
                Yes(trail.QuestInteract(Op(),65913,2000748+i199,sites199[i199]),"mushroom");
                trail=Fresh(job,prison,oldTable,true);
                No(trail.QuestInteract(Op(),65913,2000748+i199,sites199[i199]),"repeat mushroom");
            }
            var mushroomPay=trail.QuestComplete(Op(),65913,1000436,choice);
            Yes(mushroomPay,"mushroom report");
            Need(mushroomPay.Reward is {Gil:191} && mushroomPay.Reward.Items.Single().ItemId==new[]{2662,2661,5824}[choice],"mushroom gear");
            var saved199=Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed;
            Need(new[]{65712,65912,65913}.All(id=>saved199.Contains(id)),"forest reports saved");
            Console.WriteLine($"PASS 65712 65912 65913 synthetic hunt and four sites {job} {order}");
            Yes(trail.QuestAccept(Op(),65915,1000436),"pouch accept");
            No(trail.QuestInteract(Op(),65915,2000689,3687684),"early pouch");
            Yes(trail.QuestTalk(Op(),65915,1000748),"pouch briefing");
            No(trail.QuestInteract(Op(),65915,2000688,3687683),"campfire is not the pouch");
            No(trail.QuestInteract(Op(),65915,2000689,3687683),"swapped pouch");
            Yes(trail.QuestInteract(Op(),65915,2000689,3687684),"pouch pickup");
            trail=Fresh(job,prison,oldTable,true);
            var pouch200=trail.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65915);
            Need(pouch200.Seq==255 && pouch200.Counters.GetValueOrDefault("UI8BH")==1,"one pouch");
            No(trail.QuestInteract(Op(),65915,2000689,3687684),"duplicate pouch");
            No(trail.QuestComplete(Op(),65915,1000748,choice),"pouch trade required");
            No(trail.QuestHandOver(Op(),65915,1000436),"wrong pouch recipient");
            Yes(trail.QuestHandOver(Op(),65915,1000748),"pouch trade");
            var pouchPay=trail.QuestComplete(Op(),65915,1000748,choice);
            Yes(pouchPay,"pouch reward");
            Need(pouchPay.Reward!.Items.Single().ItemId==new[]{3770,3769,5824}[choice],"pouch choice");
            Need(Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65915),"pouch saved");
            Console.WriteLine($"PASS 65915 pouch and report {job} {order}");
            Yes(trail.QuestAccept(Op(),65916,1000748),"letter accept");
            int[] readers201=[1001280,1000483,1000741];
            for(int part201=0;part201<3;part201++)
            {
                trail=Fresh(job,prison,oldTable,true);
                var letter201=trail.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65916);
                Need(letter201.Seq==new[]{1,2,255}[part201],"letter stage");
                int held201=0;
                foreach(string slot201 in new[]{"UI8BH","UI8BL","UI8CH"})
                    Need(letter201.Counters.GetValueOrDefault(slot201)==(held201++==part201?1:0),"only active letter");
                No(trail.QuestComplete(Op(),65916,1000741,-1),"letter trade before pay");
                No(trail.QuestHandOver(Op(),65916,readers201[(part201+1)%3]),"no skipping readers");
                Yes(trail.QuestHandOver(Op(),65916,readers201[part201]),"deliver letter");
                if(part201<2) No(trail.QuestHandOver(Op(),65916,readers201[part201]),"previous reader");
            }
            var letterPay=trail.QuestComplete(Op(),65916,1000741,-1);
            Yes(letterPay,"letter reward");
            Need(letterPay.Reward?.Gil==191,"letter gil");
            trail=Fresh(job,prison,oldTable,true);
            Need(trail.GetQuestSnapshot(Op()).Completed.Contains(65916),"letter saved");
            No(trail.QuestComplete(Op(),65916,1000741,-1),"duplicate letter reward");
            Console.WriteLine($"PASS 65916 three letter exchanges {job} {order}");
            Need(prison.Find(65917)?.IsTrial==true,"nest trial");
            const string who203="test-character";
            bool fight203=order=="agm";
            Reimagined.Server.FieldWorlds? birds203=null;
            var start203=Reimagined.Server.FieldTerritory.Stand(floor11,new(99.678f,-15.718f,193.019f),1.5f,6f)
                ?? throw new InvalidDataException("nest ground");
            Reimagined.Server.FieldWorlds ForestWorld()
            {
                var travel203=new Reimagined.Server.FieldTravel([],new Reimagined.Server.RideBook([],0),"",[],
                    Reimagined.Server.FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
                return new Reimagined.Server.FieldWorlds(manorMaps,trail,skills,travel203,
                    skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment()).ToDictionary(x=>x.Id),[],
                    id=>id==148?Path.Combine(root,"data/original-client/spawns/148.json"):null)
                    {ClientLoadingHold=false,AutoAttacks=true,LegacyFieldLoot=false,NaturalRegen=true,SpecRotations=true};
            }
            if(fight203)
            {
                birds203=ForestWorld();
                birds203.EnterAt(trail.GetCharacter("test-owner",who203).Career,148,start203,0,1);
            }
            var actors202=new Dictionary<long,string>();
            int serial202=0;
            var birdHost=new QuestHost(trail,_=>Op(),Console.WriteLine,desired=>{
                if(birds203!=null)
                {
                    birds203.SetQuestSpawns(who203,desired,true);
                    Need(!birds203.QuestSpawnIssues.Any(),string.Join(",",birds203.QuestSpawnIssues));
                    actors202.Clear();
                    foreach(var bird in birds203.QuestMonsters(who203))
                    {
                        Need(QuestHost.TryEventIdentity(bird.Id,out var q203,out var seq203,out var row203) &&
                            q203==65917 && seq203==1 && row203 is 3838969 or 3838970 && bird.BNpcNameId==590,"field bird identity");
                        actors202.Add(row203,bird.Id);
                        serial202=Math.Max(serial202,int.Parse(bird.Id.Split('.')[^1]));
                    }
                    return;
                }
                var keys202=desired.Where(x=>x.QuestId==65917).Select(x=>x.LayoutInstanceId).ToHashSet();
                foreach(var gone in actors202.Keys.Except(keys202).ToArray()) actors202.Remove(gone);
                foreach(var spawn in desired.Where(x=>x.QuestId==65917))
                    if(!actors202.ContainsKey(spawn.LayoutInstanceId)) actors202.Add(spawn.LayoutInstanceId,"q"+spawn.Key+"."+ ++serial202);
            }) {StationEventEnemies=true,CurrentTerritory=()=>148,FieldPosition=()=>new System.Numerics.Vector3(99,-16,193)};
            birdHost.AttachNest(root,()=>actors202.Values);
            bool Egg202(int site)=>JsonSerializer.SerializeToNode(birdHost.Handle(new JsonObject{
                ["type"]="quest-op",["op"]="interact",["questId"]=65917,["eobj"]=2001006,["instance"]=site
            }))!["accepted"]!.GetValue<bool>();
            Yes(trail.QuestAccept(Op(),65917,1000741),"bird accept");
            birdHost.RefreshSpawns();
            Need(!Egg202(3838948) && actors202.Count==0 && !birdHost.OnEnemyDefeated(590,"ambient").Any(),"no early birds");
            birdHost.FieldPosition=()=>System.Numerics.Vector3.Zero;
            Need(!Egg202(3838947),"distant nest");
            birdHost.FieldPosition=()=>start203;
            Need(Egg202(3838947) && actors202.Count==2 && Egg202(3838947) && serial202==2,"one pair");
            if(birds203!=null)
            {
                var fighter203=trail.GetCharacter("test-owner",who203).Career;
                int credited203=0,seen203=0;
                long tick203=1;
                for(;tick203<60*180 && actors202.Count>0;)
                {
                    birds203.Tick(++tick203);
                    if(tick203%30==2)
                    {
                        var view203=birds203.View(fighter203,tick203)!;
                        var target203=view203.Monsters.FirstOrDefault(m=>actors202.ContainsValue(m.Id));
                        if(target203!=null) birds203.Command(fighter203,Op(),"field-engage",
                            JsonSerializer.SerializeToElement(new {targetId=target203.Id}),tick203,out _);
                    }
                    foreach(var kill203 in birds203.KillEvents.Skip(seen203).ToArray())
                    {
                        seen203++;
                        if(!actors202.ContainsValue(kill203.MonsterId)) continue;
                        Need(birdHost.OnEnemyDefeated(kill203.BNpcNameId,kill203.MonsterId+"-"+kill203.Generation,
                            kill203.MonsterId).Count==1,"field death credit");
                        credited203++;
                        Need(actors202.Count==2-credited203,"remaining birds");
                        var progress203=trail.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65917);
                        Need(credited203==1 ? progress203.Seq==1 && progress203.Counters.GetValueOrDefault("UI8AL")==1 :
                            progress203.Seq==255,"field kill stage");
                    }
                }
                Console.WriteLine($"65917 field {job} kills={credited203} ticks={tick203} remaining={string.Join(',',birds203.QuestMonsters(who203))}");
                Need(credited203==2 && actors202.Count==0,"field birds defeated "+job);
                birds203.Leave(who203,"finished",tick203);
            }
            else
            {
                int first202=3838969+choice%2;
                string actor202=actors202[first202];
                Need(!birdHost.OnEnemyDefeated(590,"stale",actor202+"9").Any(),"wrong actor");
                Need(birdHost.OnEnemyDefeated(590,"first",actor202).Count==1 && actors202.Count==1,"first bird");
                Need(!birdHost.OnEnemyDefeated(590,"again",actor202).Any(),"repeat bird");
                Need(trail.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65917).Counters["UI8AL"]==1,"one credit");
                Need(birdHost.OnEnemyDefeated(590,"second",actors202.Values.Single()).Count==1 && actors202.Count==0,"second bird");
            }
            Need(!Egg202(3838947),"nest finished");
            var birdPay=trail.QuestComplete(Op(),65917,1000491,choice);
            Yes(birdPay,"bird report");
            Need(birdPay.Reward is {Gil:189} && birdPay.Reward.Items.Single().ItemId==new[]{3539,3538,5824}[choice],"bird gear");
            Need(Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65917),"birds saved");
            Console.WriteLine($"PASS 65917 egg and two defeats field={fight203} {job} {order}");
            trail=Fresh(job,prison,oldTable,true);
            Yes(trail.QuestAccept(Op(),65920,1000491),"bell accept");
            No(trail.QuestComplete(Op(),65920,1000503,0),"bell premature report");
            No(trail.QuestTalk(Op(),65920,1000503),"bell wrong actor");
            Yes(trail.QuestTalk(Op(),65920,1002932),"bell talk");
            trail=Fresh(job,prison,oldTable,true);
            No(trail.QuestTalk(Op(),65920,1002932),"bell repeat talk");
            No(trail.QuestComplete(Op(),65920,1000503,-1),"bell choice required");
            int bellChoice=Array.IndexOf(orders,order)%4;
            var bellPay=trail.QuestComplete(Op(),65920,1000503,bellChoice);
            Yes(bellPay,"bell reward");
            Need(bellPay.Reward is {Gil:200} && bellPay.Reward.Items.Single().ItemId==new[]{1823,1894,1960,5824}[bellChoice],"bell choice");
            Need(Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65920),"bell saved");
            Console.WriteLine($"PASS 65920 bell {job} {order}");
            trail=Fresh(job,prison,oldTable,true);
            Need(prison.Find(65923)?.IsTrial==true,"cargo trial");
            Yes(trail.QuestAccept(Op(),65923,1000503),"cargo accept");
            var toad204=trail.QuestFieldSpawns(Op()).Single(x=>x.QuestId==65923);
            Need(toad204.LayoutInstanceId==3842567 && toad204.BNpcNameId==592 && toad204.BNpcBaseId==26 &&
                Reimagined.Server.FieldTerritory.Stand(floor11,new((float)toad204.X,(float)toad204.Y,(float)toad204.Z),1.5f,6f)!=null,"toad ground");
            No(trail.QuestEventEnemyKill(Op(),65923,3842567,590),"wrong toad");
            No(trail.QuestInteract(Op(),65923,2001016,3875402),"swapped cargo");
            No(trail.QuestInteract(Op(),65923,2001017,3842564),"wagon is not cargo");
            var cargo204=new[]{(2001016,3842564),(2001018,3875402)};
            if(Array.IndexOf(orders,order)%2!=0) Array.Reverse(cargo204);
            for(int ix204=0;ix204<2;ix204++)
            {
                if(choice==ix204)
                {
                    if(fight203)
                    {
                        var swamp=ForestWorld();
                        var hunter=trail.GetCharacter("test-owner",who203).Career;
                        var nearby=Reimagined.Server.FieldTerritory.Stand(floor11,new(152.605f,-23.755f,494.74f),1.5f,6f)
                            ?? throw new InvalidDataException("cargo ground");
                        swamp.EnterAt(hunter,148,nearby,0,1);
                        var host204=new QuestHost(trail,_=>Op(),Console.WriteLine,desired=>swamp.SetQuestSpawns(who203,desired,true))
                            {StationEventEnemies=true,CurrentTerritory=()=>148,FieldPosition=()=>nearby};
                        host204.RefreshSpawns();
                        var frog=swamp.QuestMonsters(who203).Single();
                        Need(frog.BNpcNameId==592 && frog.Id.StartsWith("qq65923.1.3842567."),"toad placement");
                        long ticks204=1;
                        while(ticks204<60*120 && !swamp.KillEvents.Any(x=>x.MonsterId==frog.Id))
                        {
                            swamp.Tick(++ticks204);
                            if(ticks204%30==2)
                                swamp.Command(hunter,Op(),"field-engage",JsonSerializer.SerializeToElement(new {targetId=frog.Id}),ticks204,out _);
                        }
                        var death204=swamp.KillEvents.SingleOrDefault(x=>x.MonsterId==frog.Id);
                        Need(death204!=null && host204.OnEnemyDefeated(death204.BNpcNameId,death204.MonsterId+"-"+death204.Generation,
                            death204.MonsterId).Count==1 && !swamp.QuestMonsters(who203).Any(),"field toad defeat "+job);
                        swamp.Leave(who203,"finished",ticks204);
                        Console.WriteLine($"65923 field {job} ticks={ticks204}");
                    }
                    else Yes(trail.QuestEventEnemyKill(Op(),65923,3842567,592),"toad");
                    No(trail.QuestEventEnemyKill(Op(),65923,3842567,592),"repeat toad");
                    var after204=trail.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65923);
                    Need(after204.Seq==1 && after204.Counters.GetValueOrDefault("UI8AL")==ix204,"toad not cargo");
                }
                var (box204,site204)=cargo204[ix204];
                Yes(trail.QuestInteract(Op(),65923,box204,site204),"collect cargo");
                trail=Fresh(job,prison,oldTable,true);
                No(trail.QuestInteract(Op(),65923,box204,site204),"duplicate cargo");
                var state204=trail.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65923);
                Need(state204.Seq==(ix204==0?1:255) && state204.Counters["UI8BH"]==ix204+1,"cargo saved");
            }
            Need(!trail.QuestFieldSpawns(Op()).Any(x=>x.QuestId==65923),"toad removed");
            No(trail.QuestComplete(Op(),65923,1000470,-1),"cargo trade first");
            Yes(trail.QuestHandOver(Op(),65923,1000470),"two cargo");
            var pay204=trail.QuestComplete(Op(),65923,1000470,-1);
            Yes(pay204,"cargo paid");
            Need(pay204.Reward?.Gil==160 && Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65923),"cargo saved reward");
            Console.WriteLine($"PASS 65923 two cargo {job} {order}");
            var relic=Fresh(job,prison,oldTable,true);
            RouteLevel(relic,job,14);
            int RelicSeq()=>relic.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65697).Seq;
            Need(prison.Find(65697)?.IsTrial==true,"relic installed");
            Yes(relic.QuestAccept(Op(),65697,1000471),"relic accept");
            foreach(char reader205 in order)
            {
                int npc205=new[]{1000476,1000483,1000484}["agm".IndexOf(reader205)];
                Yes(relic.QuestTalk(Op(),65697,npc205),"relic witness");
                relic=Fresh(job,prison,oldTable,true);
                No(relic.QuestTalk(Op(),65697,npc205),"repeat witness");
            }
            Need(RelicSeq()==2,"three witnesses");
            Yes(relic.QuestTalk(Op(),65697,1000471),"relic briefing");
            No(relic.QuestTalk(Op(),65697,1003002),"relic cannot skip");
            bool fight205=false;
            Func<string>? finish205=null;
            var host205=new QuestBattleInstanceHost(bindings,prison,relic,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(order=="agm"?"companions":""))
            {
                DutyOn=()=>true,SourceTerritory=()=>148,
                WavesOf=qb=>QuestBattleInstanceHost.FileWaves(Path.Combine(root,"data/original-client/quest-battles"),qb),
                EnterWorld=(def,story,comp)=>{
                    Need(def.TerritoryTypeId==227 && def.HostTerritoryId==148 && def.Cfc==299 && def.LevelSync==18 &&
                        def.PromptScene==5 && story.Enemies.Count()==4 && def.AllBound,"QB14 binding");
                    if(fight205) finish205=StageWaves(relic,job,def,story,comp);
                    return (null,new QuestBattleSpot(148,-189.131,-26.691,295.543,0));
                }
            };
            var station205=new StationTrial(StationTrial.Parse(null,"instance",""),prison,relic,_=>Op(),_=>{}) {Instance=host205};
            No(station205.BattleEnter(65697,14,1000471,0,0),"legacy actor");
            foreach(var phase205 in new[]{"lost","timeout","abandoned","won"})
            {
                fight205=(order is "agm" or "amg") && phase205=="won";
                Yes(station205.BattleCheck(65697,14,1003002,0,0),"QB14 check");
                Need(RelicSeq()==3 && host205.TakePendingEnter()==null,"QB14 check only");
                Yes(station205.BattleEnter(65697,14,1003002,0,0),"QB14 enter");
                Need(host205.TakePendingEnter()!=null && RelicSeq()==3,"QB14 pending");
                var observed205=fight205 ? finish205!() : phase205;
                Need(observed205==phase205,"QB14 field outcome "+observed205);
                var result205=host205.Result(observed205)!.Value;
                Need(result205.Quest.Count==(phase205=="won"?1:0) && result205.Quest.All(x=>x.Accepted) &&
                    host205.Result("won")==null && host205.Return()!=null && RelicSeq()==(phase205=="won"?4:3),"QB14 result");
            }
            Yes(relic.QuestTalk(Op(),65697,1003002),"relic return");
            relic=Fresh(job,prison,oldTable,true);
            No(relic.QuestComplete(Op(),65697,1000471,0),"relic trade first");
            Yes(relic.QuestHandOver(Op(),65697,1000471),"relic trade");
            var relicPay=relic.QuestComplete(Op(),65697,1000471,choice%2);
            Yes(relicPay,"relic reward");
            Need(relicPay.Reward is {Gil:101} && relicPay.Reward.Items.Any(i=>i.ItemId==4564) &&
                relicPay.Reward.Items.Any(i=>i.ItemId==(choice%2==0?2229:5824)) &&
                Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65697),"relic saved");
            Console.WriteLine($"PASS 65697 QB14 {job} {order}");
            var note206=Fresh(job,prison,oldTable,true);
            Yes(note206.QuestAccept(Op(),65982,1000471),"sealed letter accept");
            note206=Fresh(job,prison,oldTable,true);
            var held206=note206.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65982);
            Need(held206.Seq==255 && held206.Counters.GetValueOrDefault("UI8BH")==1,"sealed letter quantity");
            No(note206.QuestHandOver(Op(),65982,1000471),"sender cannot receive");
            No(note206.QuestComplete(Op(),65982,1000100,-1),"letter required");
            Yes(note206.QuestHandOver(Op(),65982,1000100),"sealed letter handover");
            Yes(note206.QuestHandOver(Op(),65982,1000100),"sealed letter reward retry");
            var paid206=note206.QuestComplete(Op(),65982,1000100,-1);
            Yes(paid206,"sealed letter reward");
            note206=Fresh(job,prison,oldTable,true);
            Need(paid206.Reward?.Gil==230 && note206.GetQuestSnapshot(Op()).Completed.Contains(65982),"sealed letter saved");
            No(note206.QuestComplete(Op(),65982,1000100,-1),"duplicate sealed letter payment");
            Console.WriteLine($"PASS 65982 sealed letter {job} {order}");
            Need(prison.Find(65983)?.IsTrial==true && plain.Find(65983)==null,"65983 trial");
            Yes(note206.QuestAccept(Op(),65983,1000100),"65983 accept");
            var order207=Fresh(job,prison,oldTable,true);
            var held207=order207.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65983);
            Need(held207.Seq==1 && held207.Counters.GetValueOrDefault("UI8BH")==1,"65983 letter quantity");
            No(order207.QuestHandOver(Op(),65983,1000423),"65983 guide cannot receive");
            Yes(order207.QuestHandOver(Op(),65983,1003061),"65983 deliver");
            order207=Fresh(job,prison,oldTable,true);
            Need(order207.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65983).Seq==2,"65983 delivery saved");
            No(order207.QuestHandOver(Op(),65983,1003061),"65983 no second delivery");
            Console.WriteLine($"PASS 65983 delivery {job} {order}");
            int GuardianSeq()=>order207.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65983).Seq;
            No(order207.QuestComplete(Op(),65983,1003061,-1),"guardian still active");
            bool fight208=false;
            Func<string>? finish208=null;
            var host208=new QuestBattleInstanceHost(bindings,prison,order207,_=>Op(),Console.WriteLine,QuestBattleInstanceHost.ParseTokens(order=="agm"?"companions":""))
            {
                DutyOn=()=>true,SourceTerritory=()=>148,
                WavesOf=qb=>QuestBattleInstanceHost.FileWaves(Path.Combine(root,"data/original-client/quest-battles"),qb),
                EnterWorld=(def,story,comp)=>{
                    Need(def.TerritoryTypeId==226 && def.HostTerritoryId==148 && def.Cfc==298 && def.LevelSync==18 &&
                        def.PromptScene==6 && story.Enemies.Count()==16 && !comp && story.Allies.Select(a=>a.BNpcNameId).SequenceEqual(new[]{948,517,621,622,619,620}) &&
                        story.Enemies.GroupBy(e=>e.Wave).OrderBy(g=>g.Key).Select(g=>g.Count()).SequenceEqual(new[]{6,6,2,2}) && def.AllBound,"QB12 binding");
                    if(fight208) finish208=StageWaves(order207,job,def,story,comp);
                    return (null,new QuestBattleSpot(148,-303.517,21.866,127.489,0));
                }
            };
            var station208=new StationTrial(StationTrial.Parse(null,"instance",""),prison,order207,_=>Op(),_=>{}) {Instance=host208};
            No(station208.BattleEnter(65983,12,1000457,0,0),"unconfirmed actor");
            foreach(var phase208 in new[]{"lost","timeout","abandoned","won"})
            {
                fight208=(order is "agm" or "amg") && phase208=="won";
                Yes(station208.BattleCheck(65983,12,1000456,0,0),"QB12 check");
                Need(GuardianSeq()==2 && host208.TakePendingEnter()==null,"QB12 check only");
                Yes(station208.BattleEnter(65983,12,1000456,0,0),"QB12 enter");
                Need(host208.TakePendingEnter()!=null && GuardianSeq()==2,"QB12 pending");
                var observed208=fight208 ? finish208!() : phase208;
                Need(observed208==phase208,"QB12 field outcome "+observed208);
                var result208=host208.Result(observed208)!.Value;
                Need(result208.Quest.Count==(phase208=="won"?2:0) && result208.Quest.All(x=>x.Accepted) &&
                    host208.Result("won")==null && host208.Return()!=null && GuardianSeq()==(phase208=="won"?255:2),"QB12 result");
            }
            order207=Fresh(job,prison,oldTable,true);
            Need(GuardianSeq()==255,"guardian victory saved");
            No(order207.QuestComplete(Op(),65983,1000423,-1),"doorman cannot reward");
            var paid208=order207.QuestComplete(Op(),65983,1003061,-1);
            Yes(paid208,"guardian reward");
            Need(paid208.Reward!.Items.Any(i=>i.ItemId==4428) &&
                Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65983),"guardian ring saved");
            Console.WriteLine($"PASS 65983 QB12 {job} {order}");
            var box209=Fresh(job,prison,oldTable,true);
            No(box209.QuestAccept(Op(),65984,1000423),"guard is not issuer");
            Yes(box209.QuestAccept(Op(),65984,1003061),"festival accept");
            No(box209.QuestTalk(Op(),65984,1000153),"festival before tavern");
            Yes(box209.QuestTalk(Op(),65984,1000100),"festival tavern");
            Yes(box209.QuestTalk(Op(),65984,1000153),"festival box");
            box209=Fresh(job,prison,oldTable,true);
            var held209=box209.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==65984);
            Need(held209.Seq==255 && held209.Counters.GetValueOrDefault("UI8BH")==1,"festival box held");
            No(box209.QuestComplete(Op(),65984,1000100,-1),"festival box required");
            No(box209.QuestHandOver(Op(),65984,1000153),"festival wrong recipient");
            Yes(box209.QuestHandOver(Op(),65984,1000100),"festival box trade");
            box209=Fresh(job,prison,oldTable,true);
            Yes(box209.QuestHandOver(Op(),65984,1000100),"festival box retry");
            var festival209=box209.QuestComplete(Op(),65984,1000100,-1);
            Yes(festival209,"festival mask");
            Need(festival209.Reward is {Gil:230} && festival209.Reward.Items.Count(i=>i.ItemId==2651)==1 &&
                Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65984),"festival payout");
            No(box209.QuestComplete(Op(),65984,1000100,-1),"duplicate festival payment");
            Console.WriteLine($"PASS 65984 mask {job} {order}");
            var ceremony=Fresh(job,prison,oldTable,true);
            Need(prison.Find(65985)?.IsTrial==true && plain.Find(65985)==null,"65985 trial");
            Yes(ceremony.QuestAccept(Op(),65985,1000100),"festival invitation");
            SlotChange Mask210()=>ceremony.GetInventorySnapshot(Op()).Slots.Single(x=>x.ItemId==2651);
            var maskBag=Mask210();
            Need(maskBag.Container!=1000 && ceremony.QuestTalk(Op(),65985,1000286).Reason=="festival-mask-not-equipped","mask in bag");
            void MoveMask(int container,int slot)
            {
                var src=Mask210();
                var move=ceremony.InventoryOperate(Op(),new InventoryRequest("move",src.Container,src.Slot,
                    SrcItem:2651,DstContainer:container,DstSlot:slot));
                Need(move.Result.Accepted,"mask move "+move.Result.Reason);
            }
            MoveMask(1000,2);
            MoveMask(maskBag.Container,maskBag.Slot);
            No(ceremony.QuestTalk(Op(),65985,1000286),"removed mask");
            MoveMask(1000,2);
            ceremony=Fresh(job,prison,oldTable,true);
            No(ceremony.QuestTalk(Op(),65985,1000153),"mask recovery is not admission");
            Yes(ceremony.QuestTalk(Op(),65985,1000286),"mask worn");
            ceremony=Fresh(job,prison,oldTable,true);
            No(ceremony.QuestComplete(Op(),65985,1000460,-1),"guide is not receiver");
            var sent210=ceremony.QuestComplete(Op(),65985,1003027,-1);
            Yes(sent210,"ceremony report");
            Need(sent210.Reward?.Gil==319 && Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(65985),"ceremony paid");
            Console.WriteLine($"PASS 65985 festival {job} {order}");
            var envoy211=Fresh(job,prison,oldTable,true);
            var desk211=RoomWarpHost.Load(root);
            Need(desk211.LotusEntry(new RoomWarpState(133,new(-159.387f,4.03f,-4.094f),false,false,false,false,false,
                new HashSet<int>{65985}),0,2,manorMaps,66043).Ok,"envoy return to issuer");
            No(envoy211.QuestAccept(Op(),66043,1003027),"no flight service");
            desk211.AttachEnvoy(envoy211);
            Yes(envoy211.QuestAccept(Op(),66043,1003027),"envoy audience");
            Yes(envoy211.QuestTalk(Op(),66043,1000100),"envoy briefing");
            Yes(envoy211.QuestTalk(Op(),66043,1000106),"forest check-in");
            void Board211(int seq)
            {
                var leg=RunService.EnvoyLeg(66043,seq)!;
                var p=envoy211.GetCharacter("test-owner","test-character").Career.ClientQuests!.Active[66043];
                int scene211=seq==3?8:30;
                var at=new RoomWarpState(leg.From,seq==3?new(7.179f,-21.938f,124.101f):new(-11.105f,92.043f,17.185f),
                    false,false,false,false,false,new HashSet<int>{65985});
                int attempts=0;
                bool travel=false;
                var ports=new RoomWarpPorts(()=>at,(dest,x,y,z,rot,why)=>{
                    attempts++;
                    Need(dest==leg.To,"wrong destination");
                    return travel && envoy211.SaveTownLocation("test-owner","test-character",new TownLocation(dest,x,y,z,rot));
                },_=>throw new Exception("same zone"),_=>{},_=>{});
                QuestOutcome? Fly211(int site,int scene)=>desk211.FlyEnvoy(envoy211,Op(),p,site,scene,manorMaps,ports);
                var feet=at.Feet;
                at=at with {Feet=default};
                Need(Fly211(leg.Placement,scene211)==null,"distant plank");
                at=at with {Feet=feet};
                Need(Fly211(leg.Placement+1,scene211)==null && Fly211(leg.Placement,scene211-1)==null && attempts==0,"wrong flight");
                Need(Fly211(leg.Placement,scene211)==null && attempts==1,"refused flight");
                No(envoy211.QuestEnvoyArrival(Op(),66043),"no client proof");
                travel=true;
                Need(Fly211(leg.Placement,scene211)?.Accepted==true && attempts==2,"flight credit "+seq);
                envoy211=Fresh(job,prison,oldTable,true);
                desk211.AttachEnvoy(envoy211);
                var arrived=envoy211.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66043);
                Need(arrived.Seq==seq+1 && arrived.Counters["UI8BH"]==1 && arrived.Counters.GetValueOrDefault("UI8BL")== (seq==3?1:0),"flight saved");
                No(envoy211.QuestEnvoyArrival(Op(),66043),"receipt consumed");
            }
            Board211(3);
            Yes(envoy211.QuestTalk(Op(),66043,1002693),"storm guard");
            No(envoy211.QuestHandOver(Op(),66043,1001821),"wrong letter");
            Yes(envoy211.QuestHandOver(Op(),66043,1001029),"storm letter");
            No(envoy211.QuestHandOver(Op(),66043,1001029),"repeat letter");
            Yes(envoy211.QuestTalk(Op(),66043,1002695),"sea check-in");
            Board211(7);
            Yes(envoy211.QuestTalk(Op(),66043,1004336),"flame guard");
            No(envoy211.QuestComplete(Op(),66043,1001821,-1),"flame letter required");
            Yes(envoy211.QuestHandOver(Op(),66043,1001821),"flame letter");
            var paid211=envoy211.QuestComplete(Op(),66043,1001821,-1);
            Yes(paid211,"envoy report");
            Need(paid211.Reward is {Gil:286} && paid211.Reward.Items.Any(i=>i.ItemId==6213) &&
                Fresh(job,prison,oldTable,true).GetQuestSnapshot(Op()).Completed.Contains(66043),"envoy reward saved");
            Console.WriteLine($"PASS 66043 envoy {job} {order}");
            // Isolated quest rules only. The paid route from 130 to 128 is a separate front check.
            var sea212=Fresh(job,prison,oldTable,true);
            Yes(sea212.QuestAccept(Op(),66210,1001821),"sea work after forest envoy");
            sea212.AttachTravel(rideCatalog);
            var desk213=new TownLocation(130,-23.591,83.2,-2.275,0);
            long wallet213=sea212.TravelSync(Op()).Gil;
            Need(wallet213>=120,"earned travel funds");
            TravelOutcome Fly213(bool commit)=>sea212.CityFlight(Op(),131102,4077455,desk213,commit);
            Need(!sea212.CityFlight(Op(),131102,4077455,desk213 with {Y=72},true).Accepted &&
                !sea212.CityFlight(Op(),131102,1141020,desk213,true).Accepted,"desk range and placement");
            Need(Fly213(false) is {Accepted:true,Fee:120} && sea212.TravelSync(Op()).Gil==wallet213,"cancel after quote");
            if (order=="agm")
            {
                sea212.ChangeGil(Op(),119-wallet213);
                Need(Fly213(true).Reason=="not-enough-gil" && sea212.TravelSync(Op()).Gil==119,"recheck balance");
                sea212.ChangeGil(Op(),wallet213-119);
                var refused213=Fly213(true);
                Need(refused213.Accepted,"charge before arrival refusal");
                var refund213=Op();
                for(int retry=0;retry<2;retry++)
                    Need(sea212.TravelRefund(refund213,refused213.Fee,desk213,"test refusal").Accepted,"refund receipt");
                Need(sea212.TravelSync(Op()).Gil==wallet213 &&
                    sea212.GetCharacter("test-owner","test-character").Career.TownLocation==desk213,"restore desk and gil");
            }
            var buy213=Op();
            for(int retry=0;retry<2;retry++)
                Need(sea212.CityFlight(buy213,131102,4077455,desk213,true) is
                    {Accepted:true,Fee:120,Territory:128,X:-12.692,Y:91.5,Z:-7.603,Facing:2.759},"paid arrival");
            sea212=Fresh(job,prison,oldTable,true);
            sea212.AttachTravel(rideCatalog);
            var arrived213=sea212.TravelSync(Op());
            Need(arrived213.Gil==wallet213-120 && arrived213.Territory==128,"single charge on reload");
            Console.WriteLine($"PASS 131102 {job} {order}");
            No(sea212.QuestComplete(Op(),66210,1001821,0),"wrong port receiver");
            No(sea212.QuestComplete(Op(),66210,1000972,-1),"sea work needs choice");
            int pick212=Array.IndexOf(orders,order)%4;
            int item212=new[]{3026,3022,3024,5824}[pick212];
            var pay212=sea212.QuestComplete(Op(),66210,1000972,item212);
            Yes(pay212,"sea work report");
            Need(pay212.Reward is {Gil:286,Items.Count:2} &&
                pay212.Reward.Items.Contains(new QuestRewardItemDef(4570,3)) &&
                pay212.Reward.Items.Contains(new QuestRewardItemDef(item212,pick212==3?4:1)),"sea work payout");
            var saved212=Fresh(job,prison,oldTable,true);
            Need(saved212.GetQuestSnapshot(Op()).Completed.Contains(66210),"sea work persisted");
            No(saved212.QuestComplete(Op(),66210,1000972,item212),"sea work duplicate");
            Console.WriteLine($"PASS 66210 reward {job} {order} {item212}");
        }
        if (ul)
        {
            // Keep this route's character. Only the world response is synthetic.
            var questHost = new QuestHost(restored, _ => Op(), _ => {}, _ => {});
            var sw = StationTrial.Parse(null, "instance", "");
            int starts = 0;
            var battle = new QuestBattleInstanceHost(bindings, cat, restored, _ => Op(), _ => {},
                QuestBattleInstanceHost.ParseTokens(sw.QbWire))
            {
                DutyOn = () => true,
                EnterWorld = (def,story,comp) =>
                {
                    Need(story.Enemies.Count() == 7 && story.Enemies.Count(e=>e.Boss)==1, "invalid roster");
                    starts++;
                    return (null,new QuestBattleSpot(def.HostTerritoryId,1,2,3,0.5));
                }
            };
            var stationHost = new StationTrial(sw,cat,restored,_ => Op(),_ => {}) {Instance=battle};
            questHost.StationBattleEnter=stationHost.BattleEnter;
            questHost.StationBattleCheck=stationHost.BattleCheck;
            JsonObject Reply(object value) => JsonSerializer.SerializeToNode(value)!.AsObject();
            JsonObject Request(string action,int npc=1003996) => Reply(questHost.Handle(new JsonObject {
                ["type"]="quest-op",["ctx"]=5L,["op"]=action,["questId"]=66086,
                ["questBattleId"]=37,["npc"]=npc,["eobj"]=0,["instance"]=0,["kind"]=10 })!);
            int Seq() => restored.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66086).Seq;
            var denied=Request("battle-enter",1000740);
            Need(!(bool)denied["accepted"]! && (string)denied["reason"]! == "prompt-actor-unconfirmed",denied.ToJsonString());
            var prompt = Request("battle-check");
            Need((bool)prompt["accepted"]!, prompt.ToJsonString());
            Need(starts==0 && Seq()==1
                 && battle.TakePendingEnter()==null, "unanswered prompt must not enter");
            foreach(var outcome in new[]{"abandoned","lost","timeout","won"})
            {
                Need((bool)Request("battle-check")["accepted"]! && Seq()==1, "retry check");
                var entered=Request("battle-enter");
                Need((bool)entered["accepted"]!, entered.ToJsonString());
                var enteredZone=Reply(battle.TakePendingEnter()!);
                Need((int)enteredZone["territory"]! ==270 && (int)enteredZone["cfc"]! ==335
                     && (string)enteredZone["enemies"]! =="bound", "unexpected destination");
                var repeated = Request("battle-enter");
                Need(!(bool)repeated["accepted"]! && (string)repeated["reason"]! == "quest-battle-busy", repeated.ToJsonString());
                var result=battle.Result(outcome)!.Value;
                Need(result.Quest.Count==(outcome=="won"?2:0) && result.Quest.All(x=>x.Accepted), "result application");
                Need(battle.Result("won")==null, "duplicate result");
                Need((int)Reply(battle.Return()!)["returnTerritory"]! ==141, "return");
                Need(Seq()==(outcome=="won"?255:1), "wrong sequence");
            }
            Need(starts==4, "duplicate world creation");
            Yes(restored.QuestComplete(Op(),66086,outpost,0),"report after synthetic result");
            var final=Fresh(job,cat,oldTable,true);
            No(final.QuestComplete(Op(),66086,outpost,0),"duplicate report after second reload");
            var last=final.GetQuestSnapshot(Op());
            Need(last.Active.Count==0 && last.Completed.Order().SequenceEqual(done.Append(66086).Order()),"final completion");
            CheckExchange(final,65839,1001500,1001455,1001541,0);
            Yes(final.QuestAccept(Op(),69388,1001541),"next after handover");
            No(final.QuestComplete(Op(),69388,1001447,0),"cannot skip talk");
            Yes(final.QuestTalk(Op(),69388,1001447),"talk");
            No(final.QuestComplete(Op(),69388,1001447,-1),"missing choice");
            Yes(final.QuestComplete(Op(),69388,1001447,0),"report talk");
            var saved = Fresh(job,cat,oldTable,true);
            var proof = saved.GetQuestSnapshot(Op());
            Need(proof.Active.Count==0 && proof.Completed.Order().SequenceEqual(
                 done.Concat(new[]{66086,65839,69388}).Order()),"post-battle reload");
            No(saved.QuestComplete(Op(),69388,1001447,0),"double claim after reload");
            CheckOre(job,order);
            CheckCookie(job);
            CheckStone(job,order);
            CheckBaron(job);
            CheckCaptain(job,captainTrial,bindings);
            CheckShadow(job);
            CheckBanquet(job,banquetTrial);
            CheckEnvoy(job);
            CheckDuties(job,bindings,dutyTrial);
            CheckRecovery(job,order);
            CheckBurial(job);
            CheckRescue(job,order);
            CheckDisguise(job,order);
            CheckExchange(Fresh(job,plain,oldTable,true),65808,1005116,1001425,1005116,-1);
            CheckIfrit(job);
            CheckSpeeches(job,order);
            CheckCompanies(job,order);
            CheckHawthorne(job,order);
            CheckSylph(job,order);
            CheckMushrooms(job,order);
            CheckSupply(job,order);
            CheckClaxio(job);
            CheckTavern(job);
            CheckSurvey(job,order);
            CheckPursuit(job);
            CheckForestDuty(job,false,order);
            CheckForestReturn(job,order);
            CheckBeacon(job,order);
            CheckAmbushes(job,order);
            CheckWilred(job,order);
            CheckMedrod(job,medrodTrial);
            CheckFloating(job,order);
            CheckLily(job,lilyTrial);
            CheckForestDuty(job,true,order);
            CheckWindmill(job,order,windTrial);
            CheckCoast(job,coastTrial);
            CheckEgg(job,eggTrial);
            CheckDesert(job,order,desertTrial);
            CheckBray(job,order,brayTrial,brayProbe);
            CheckVineyard(job,order,wineTrial);
            CheckCoastFeast(job,order,coastFeastTrial);
            CheckTitan(job,order,titanQuest,titanProbe);
            CheckSands(job,sandsQuest);
            CheckFuneral(job,order,funeralTrial);
            CheckInvestigation(job,order,investigationTrial);
            CheckRider(job,order,riderTrial,companyRanges);
            CheckCargo(job,order,cargoTrial,companyRanges);
            CheckHouses(job,order,letterTrial);
            CheckSteelVigil(job,order,vigilTrial);
            CheckRosaries(job,order,clueTrial);
            CheckInquest(job,order,inquestTrial,bindings);
            CheckMeals(job,order,mealsTrial);
            CheckSnow(job,order,snowTrial,companyRanges);
            CheckLetter(job,order,snowLetterTrial);
            CheckDragonTrial(job,order,dragonTrial,bindings);
            CheckStone11(job,order,stone11Trial,stone11Probe);
            CheckCrystals(job,order,crystalTrial);
            CheckCampfire(job,order,song86Trial,bindings);
            CheckGuardian(job,order,guardianTrial);
            CheckWind58(job,order,wind58Trial,(windCatalog,windTargets));
            CheckFootprints(job,order,footprintTrial);
            CheckCave(job,order,caveTrial);
            CheckRescue62Trial(job,order,rescue62Trial,bindings);
            CheckMarsh(job,order,marshTrial);
            CheckRelays(job,order,relayTrial);
            CheckUniform(job,order,uniformTrial,bindings);
        }
        Console.WriteLine(JsonSerializer.Serialize(new {job,order,first,intro,firstXp,introXp,starterId,
            starterXp,followId,followXp,station,next,accepted66086=ul,syntheticBattleResult=ul,syntheticKills=true,completedBeforeBattle=done,through=ul?69388:65737,isolatedOreReceipts=ul,isolatedStoneReceipts=ul,isolatedThrough=ul?66725:66210,isolatedQB12Combat=!ul && (order is "agm" or "amg"),isolatedNestCombat=!ul && order=="agm",isolatedToadCombat=!ul && order=="agm",syntheticFinalResults=ul,isolatedPraetoriumCombat=ul && order=="agm",syntheticCastrumResult=ul && order!="agm",isolatedCastrumCombat=ul && order=="agm",syntheticIC5060Result=ul,syntheticQB65Result=ul,syntheticQB64Result=ul,syntheticQB63Result=ul,saluteAndRelay=ul,syntheticQB62Result=ul && order!="agm",isolatedQB62Combat=ul && order=="agm",syntheticGarudaDefeat=ul && order!="agm",isolatedGarudaCombat=ul && order=="agm",syntheticQB86Result=ul && order!="agm",isolatedQB86Combat=ul && order=="agm",syntheticVigilDefeat=ul && order!="agm",isolatedVigilCombat=ul && order=="agm",syntheticQB61Result=ul && order!="agm",isolatedQB61Combat=ul && order=="agm",syntheticQB60Result=ul && order!="agm",isolatedQB60Combat=ul && order=="agm",riderTrialLoaded=ul,investigationTrialLoaded=ul,funeralTrialLoaded=ul,watchTrades=ul,sandsTrial=ul,syntheticTitan=ul && order!="agm",isolatedTitanCombat=ul && order=="agm",banquetTrialsLoaded=ul,vineyardTrialsLoaded=ul,syntheticBray=ul && order!="agm",isolatedBrayCombat=ul && order=="agm",desertTrialsLoaded=ul,eggTrialLoaded=ul,coastTrialLoaded=ul,windmillTrialLoaded=ul,syntheticManor=ul && order!="agm",isolatedManorCombat=ul && order=="agm",lilyTrialLoaded=ul,syntheticFloating=ul,medrodTrialLoaded=ul,syntheticWilred=ul,syntheticAmbushes=ul,syntheticBeacon=ul,syntheticForestReturn=ul,syntheticToto=ul,syntheticPursuit=ul,syntheticSurvey=ul,syntheticTavern=ul,syntheticClaxio=ul,syntheticSupply=ul,syntheticMilkroot=ul,companyReport=ul?branches["agm".IndexOf(order[0])].Id+3:0,syntheticCompanyRescue=ul,syntheticSpeeches=ul,syntheticIfrit=ul,syntheticDisguise=ul,syntheticRescue=ul,syntheticBurial=ul,syntheticRecovery=ul,syntheticQB44Result=ul,syntheticDutyDefeats=ul,syntheticEnvoyArrivals=ul,syntheticShadowNoEnemies=ul,syntheticCaptainResult=ul,syntheticBaronDeath=ul}));
        cases++;
    }
    Need(cases==(selectedJobs==null?36:forestOnly?18:12),"case count");
    if(forestOnly) Console.WriteLine("PASS 18 forest routes");
    if(selectedJobs==null) Console.WriteLine("PASS 36 rules-only cases, reloads and synthetic kill credits");
}
finally
{
    foreach(var pair in before) Environment.SetEnvironmentVariable(pair.Key,pair.Value);
}
}
catch (Exception failure)
{
    Console.Error.WriteLine($"ArrCities failed (pid {Environment.ProcessId}): {failure}");
    Environment.ExitCode = 1;
}
