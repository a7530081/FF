using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    const string Owner = "synthetic-thunder", Actor = "leader";
    if (args.Length != 1 && (args.Length != 3 || args[1] != "--relay"))
        throw new InvalidDataException("Use check.ps1 [-Relay <synthetic nonce>]");
    var root = Path.GetFullPath(args[0]);
    string Local(string path) => Path.Combine(root,path);
    var output = new DirectoryInfo(Environment.CurrentDirectory);
    if (output.Parent?.FullName != Local(Path.Combine("work","e27","suite","results")) ||
        !output.Name.StartsWith("duty-77-", StringComparison.Ordinal) ||
        !Guid.TryParseExact(output.Name["duty-77-".Length..],"N",out _) ||
        output.Attributes.HasFlag(FileAttributes.ReparsePoint)) throw new InvalidDataException("Use check.ps1");
    int checks=0, serial=0;
    void Check(bool ok, string step)
    {
        if (!ok) throw new InvalidDataException(step);
        ++checks;
    }
    foreach (string key in new[]{"OF_QUEST_RANGE","OF_QUEST_RANGE_FALLBACK","OF_EXPANSION_TERRAIN","OF_THUNDER_REPLAY"})
        Environment.SetEnvironmentVariable(key,"1");
    var dir=Local("data/original-client/duties");
    Check(!DutyCatalog.Load(dir).Duties.ContainsKey(77),"default registration");
    var duties=DutyCatalog.Load(dir,false,thunderTrial:true);
    var duty=duties.Duties[77];
    Check(duty is {Cfc:77,Territory:374,InstanceContentRow:20022,TotalPlayers:8,UnlockQuest:69421,
        Bosses:[],Coffers:[],ThunderObservation:{NameId:2832,BaseId:2987,Placement:4712010}},"target binding");
    var target=duty.ThunderObservation!;
    // Even an accidental final in a copy of the review row must not grant a clear.
    var contaminated=duty with { Bosses=[new("final",target.NameId,"fixture")] };
    var probe=new DutySession(contaminated,1,DutyParty.Plan(8,"tank")!,(152,0,0,0,0));
    Check(probe.Enter(0)==null && probe.BossDown(target.NameId,target.Placement,target.BaseId)=="director-result-required"
        && probe.Phase==DutyPhase.Entered && probe.BossesDown.Count==0,"review row cannot acquire a final");
    // Reject changes even when two difficulties use the same asset or the name text matches.
    string forged=Path.Combine(output.FullName,"negative");
    Directory.CreateDirectory(Path.Combine(forged,"blk-duty-bosses"));
    File.WriteAllText(Path.Combine(forged,"index.json"),"{\"duties\":[]}");
    void RejectChange(Action<JsonNode,JsonNode> change)
    {
        var c=JsonNode.Parse(File.ReadAllBytes(Path.Combine(dir,"cfc-77.json")))!;
        var b=JsonNode.Parse(File.ReadAllBytes(Path.Combine(dir,"blk-duty-bosses","boss-77.json")))!;
        change(c,b);
        File.WriteAllText(Path.Combine(forged,"cfc-77.json"),c.ToJsonString());
        File.WriteAllText(Path.Combine(forged,"blk-duty-bosses","boss-77.json"),b.ToJsonString());
        try { DutyCatalog.Load(forged,false,thunderTrial:true); }
        catch (InvalidDataException) { ++checks; return; }
        throw new InvalidDataException("accepted an unverified target");
    }
    RejectChange((c,_)=>c["duty"]!["territoryType"]=375);
    RejectChange((c,_)=>c["duty"]!["instanceContentRow"]=20023);
    RejectChange((c,_)=>c["duty"]!["totalPlayers"]=4);
    RejectChange((c,_)=>c["entrance"]!["marker"]!["position"]![0]=0);
    RejectChange((_,b)=>b["bosses"]![0]!["creditBases"]![0]!["bnpcBase"]=2988);
    RejectChange((_,b)=>b["bosses"]![0]!["legacyLayoutRows"]![0]!["layoutInstanceId"]=4724036);
    RejectChange((_,b)=>b["bosses"]![0]!["legacyLayoutRows"]![0]!["twTerritoryCandidates"]![0]=375);
    RejectChange((_,b)=>b["clear"]!["finalDeathBinding"]=4712010);
    var maps=TerritoryCatalog.Load(root,false);
    Check(maps.Map(374)==null && !maps.RegisterInstance(374,"w1fa",null),"unregistered or wrong background");
    Check(maps.RegisterInstance(374,"f1fb",null) && maps.Map(374) is {Kind:"instance",BgName:"f1fb"} &&
        maps.Map(375)==null,"registered 374 only");
    var map=maps.Map(374)!;
    using var scene=JsonDocument.Parse(File.ReadAllBytes(Local("work/codex/cache/territories/f1fb/scene/markers.json")));
    var objects=scene.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray().ToArray();
    Vector3 Marker(long id,int row,double[] position)
    {
        var obj=objects.Single(o=>o.GetProperty("InstanceId").GetInt64()==id);
        var xyz=obj.GetProperty("position").EnumerateArray().Select(o=>o.GetSingle()).ToArray();
        Check(obj.GetProperty("nativeData").GetProperty("ParentData").GetProperty("BaseId").GetInt32()==row &&
            xyz.Length==3 && xyz.Zip(position).All(t=>Math.Abs(t.First-t.Second)<.001),"marker "+id);
        var near=new Vector3(xyz[0],xyz[1],xyz[2]);
        Check(FieldTerritory.Stand(map.Collision,near) is {} stand && Vector3.Distance(stand,near)<1,"marker floor "+id);
        return new((float)position[0],(float)position[1],(float)position[2]);
    }
    var feet=Marker(4712006,2000182,duty.Entrance!);
    _=Marker(4712009,2000139,duty.Exit!);
    var candidate=new Vector3(target.X,target.Y,target.Z);
    Check(FieldTerritory.Stand(map.Collision,candidate) is {} site && Vector3.Distance(site,candidate)<1,"candidate floor");
    Console.WriteLine("PASS 77/374/20022: f1fb entrance, projected candidate and exit have floors");

    var original=Local("data/original-client/quests/playable.json");
    using var definitions=JsonDocument.Parse(File.ReadAllBytes(Local("data/original-client/quests/definitions-e25d.json")));
    var row=definitions.RootElement.GetProperty("quests").EnumerateArray().Single(r=>r.GetProperty("questId").GetInt32()==69421);
    var temp=Path.Combine(output.FullName,"quest-69421.json");
    File.WriteAllText(temp,JsonSerializer.Serialize(new {quests=new[]{row}}));
    var quest=QuestCatalog.LoadTrial(temp,original).Find(69421)! with {IsTrial=true};
    var quests=QuestCatalog.Load(original).WithIsolatedTrial(quest);
    var contracts=new DutyQuestResults(Path.Combine(dir,"result-contracts"));
    var ranges=QuestRangeTable.Load(root);
    var skills=JobData.LoadManifest(Local("data/jobs"));
    var items=ItemCatalog.Load(Local("data/original-client/items/items.json"));
    var starter=StarterData.Load(root);
    Check(DutyDifficultyCatalog.Admission(dir,duties).Duties[77].ItemLevelRequired==65,"item level minimum");
    var shops=args.Length==3 ? ShopCatalog.Load(Local("data/original-client/items/shops.json"),
        Local("data/original-client/items/items.json")) : null;
    shops?.RegisterWeapons(items,skills);
    var settings=new JsonSerializerOptions(JsonSerializerDefaults.Web);
    settings.Converters.Add(new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    var standard=JsonSerializer.Deserialize<EncounterSet>(File.ReadAllBytes(Local("config/dungeons/totorak-study.json")),settings)!;
    var equipment=new EncounterSettings([standard],questEquipment:skills.NativeItems.Where(x=>x.Slot!=null).Select(x=>x.AsEquipment())).Equipment;
    var travel=new FieldTravel([],new RideBook([],0),output.FullName,[],FieldFlight.Load(Local("config/travel/flight.json")));
    var center=new Vector3(197.866f,-27.612f,-221.861f);
    if (shops!=null)
    {
        RunService OpenCopy(string copy)
        {
            var service=new RunService(skills,copy,CombatCapabilities.Supports,saveMode:SaveMode.Deferred){OriginalKitRuns=true};
            service.AttachItems(items,starter);
            service.AttachQuests(quests,shops);
            service.AttachThunderResults(contracts);
            service.AttachQuestRange(ranges);
            return service;
        }
        FieldWorlds Fields(RunService service) => new(maps,service,skills,travel,equipment,[])
            {ClientLoadingHold=false,NonceSource=()=>"relay-77-"+ ++serial};
        ThunderRelay.Verify(args[2], root, output.FullName, duties, shops, skills, items, feet, center,
            OpenCopy, Fields, Check);
        Console.WriteLine($"PASS {checks} checks including the eight-job handoff. OPEN: live entry and authoritative combat result.");
        return 0;
    }
    long tick=1;
    foreach (var leader in new[]{"GLA","CNJ","PGL"})
    {
        Operation Op() => new("thunder-"+ ++serial,Owner,Actor);
        var path=Path.Combine(output.FullName,"synthetic-"+leader+".json");
        Check(!File.Exists(path),"fresh character");
        using var runs=new RunService(skills,path,CombatCapabilities.Supports,saveMode:SaveMode.Deferred){OriginalKitRuns=true};
        runs.CreateCharacter(Op(),leader);
        runs.GrantCareerExperience(Op(),leader,Enumerable.Range(1,51).Sum(RunService.CareerExperienceToNext));
        runs.AttachQuests(quests);
        runs.AttachItems(items,starter);
        runs.AttachThunderResults(contracts);
        runs.AttachQuestRange(ranges);
        Career Career() => runs.GetCharacter(Owner,Actor).Career;
        int Sequence() => runs.GetQuestSnapshot(Op()).Active.Single(q=>q.Quest==69421).Seq;
        var fields=new FieldWorlds(maps,runs,skills,travel,equipment,[]){ClientLoadingHold=false,NonceSource=()=>"thunder-"+ ++serial};
        fields.LevelSync[374]=50;
        var role=skills.Job(leader).PartyRole;
        var launch=152;
        var host=new DutyHost(duties,runs,_=>Op(),_=>{},()=> (leader,role,runs.GetQuestSnapshot(Op()).Level,
            DutyHost.UnlockQuests(runs.GetQuestSnapshot(Op())).ToArray(),(launch,center.X,center.Y,center.Z,0)));
        bool Available(DutyDef d) => d==duty && fields.IsField(374) && fields.Territories[374].Map.Kind=="instance" &&
            FieldTerritory.Stand(fields.Territories[374].Map.Collision,feet)!=null;
        JsonObject Send(string op,int zone=374, bool skip=false) => JsonSerializer.SerializeToNode(host.Handle(new JsonObject
            { ["type"]="duty-op",["op"]=op,["cfc"]=77,["territory"]=zone,["instanceContentRow"]=20022,
              ["kind"]="boss-down",["bnpcName"]=2832 },tick,skip))!.AsObject();
        Check(!host.CanEnterField(duty),"no implicit field");
        host.FieldAvailable=Available;
        Check(!host.CanEnterField(duty),"equipment gate absent");
        _=DutyDifficultyHost.Attach(dir,host,runs,Owner,()=>Actor,Console.WriteLine);
        int rewards=0;
        host.StoreClear=(_,_,_)=>rewards++;
        host.ClearExp=DutyHost.LoadClearExp(dir);
        // Wear real equipment using ordinary inventory operations. Only test grants
        // supply the items. A low-slot swap takes each outfit from 65 down to 64.
        void Equip(int slot,int id)
        {
            var bag=runs.GetInventorySnapshot(Op()).Slots;
            var old=bag.SingleOrDefault(x=>x.Container==InvContainers.Equipped && x.Slot==slot && x.Quantity>0);
            bool IsAvailable(SlotChange item) => item.ItemId==id && item.Quantity==1 &&
                item.Container!=InvContainers.Equipped && InvContainers.Movable(item.Container);
            if (!bag.Any(IsAvailable))
            {
                Check(runs.GrantItem(Op(),id,1).Result.Accepted,"grant item "+id);
                bag=runs.GetInventorySnapshot(Op()).Slots;
            }
            var piece=bag.Single(IsAvailable);
            var request=new InventoryRequest(old==null?"move":"exchange",piece.Container,piece.Slot,
                SrcItem:id,DstContainer:InvContainers.Equipped,DstSlot:slot,DstItem:old?.ItemId??0);
            Check(runs.InventoryOperate(Op(),request).Result.Accepted,$"equip {leader} {id} in {slot}");
        }
        int[] slots=leader=="GLA" ? [0,1,2,3,4,6,7,8,9,10,11,12] : [0,2,3,4,6,7,8,9,10,11,12];
        int[] kit=leader switch
        {
            "GLA"=>[1666,2302,2911,9303,3723,9301,9302,4284,4388,4181,4526,6139],
            "CNJ"=>[2048,2932,3261,3728,3503,3947,4284,4388,4156,6139,4497],
            "PGL"=>[1736,2938,3258,3726,3499,3944,4284,4388,4156,6139,4497],
            _=>throw new InvalidDataException(leader)
        };
        var (swap,low,high)=leader=="GLA" ? (12,4516,6139) : (10,4153,4156);
        foreach(var (slot,id) in slots.Zip(kit)) Equip(slot,id);
        Check(runs.GetInventorySnapshot(Op()).ItemLevel==65,"legally equipped");
        Check(!runs.QuestAccept(Op(),69421,1009097).Accepted,"missing prerequisite");
        runs.QuestGrant(Op(),[66984]); // previous quest boundary only
        var offer=runs.QuestAccept(Op(),69421,1009097);
        Check(offer.Accepted,"offer "+offer);
        foreach(int npc in new[]{1009098,1033555,1009119})
            Check(runs.QuestTalk(Op(),69421,npc).Accepted,"dialogue "+npc);
        Check(Sequence()==4 && !host.Unlocked().Contains(77) && (bool?)Send("register",skip:true)["accepted"]==false,"before range");
        Check(!runs.QuestRange(Op(),69421,8361398,374,center).Accepted,"invalid approach");
        Check(runs.QuestRange(Op(),69421,8361398,152,center).Accepted && Sequence()==5,"entered range");
        launch=374;
        Check((bool?)Send("register")["accepted"]==false && host.Active==null,"wrong launch");
        launch=152;
        Check((bool?)Send("register",375)["accepted"]==false && host.Active==null,"wrong difficulty");
        Check(host.Unlocked().Contains(77),"eligible at sequence 5");
        Equip(swap,low);
        Check(runs.GetInventorySnapshot(Op()).ItemLevel==64 && (string?)Send("register")["reason"]=="item-level" &&
            host.Active==null,"item level 64 at registration");
        Equip(swap,high);
        var registration=Send("register");
        Check((bool?)registration["accepted"]==true,"register "+registration);
        launch=374;
        Check((string?)Send("commence")["reason"]=="thunder-registration-required","departed launch map");
        launch=152;
        Equip(swap,low);
        Check((string?)Send("commence")["reason"]=="item-level" && host.Active?.Phase==DutyPhase.Registered,
            "item level 64 on delayed confirmation");
        Equip(swap,high);
        var answer=Send("commence");
        Check((bool?)answer["accepted"]==true,"commence "+answer);
        var active=host.Active!;
        var jobs=answer["party"]!.AsArray().Where(p=>!(bool)p!["player"]!).Select(p=>(string)p!["jobId"]!).ToArray();
        Check(jobs.Length==7 && DutyParty.HasFullParty(active.Party,8),"eight slots");
        Check(fields.ArriveByClient(Career(),374,feet,0,tick,true),"arrival");
        Check(!fields.TryRecruitDutyParty(Actor,active,jobs[..6],tick),"too few");
        Check(fields.TryRecruitDutyParty(Actor,active,jobs,tick),"recruit");
        var view=fields.View(Career(),tick)!;
        Check(fields.PartyAlive(Actor)==(8,8) && view.Companions.Count==7 &&
            view.Companions.Select(c=>c.JobId).SequenceEqual(jobs) &&
            view.Companions.Select(c=>c.Id).Distinct().Count()==7,"live roster");
        Check(view.Companions.Select(c=>(c.X,c.Z)).Distinct().Count()==7 &&
            view.Companions.All(c=>FieldTerritory.Stand(map.Collision,new((float)c.X,(float)c.Y,(float)c.Z))!=null),"ally floors");
        string Receipts()
        {
            var c=Career();
            return JsonSerializer.Serialize(new {c.Gil,c.Progress,c.ClientInventory,c.RewardedQuestIds,c.ClientQuests});
        }
        var before=Receipts();
        Check((bool?)Send("event")["accepted"]==false && !active.ThunderDefeatObserved,"forged event");
        // Callback probes only. No actor, death, or authoritative result is invented.
        host.OnInstanceDefeat(375,2832,false,tick,4712010,2987);
        host.OnInstanceDefeat(374,2832,true,tick,4712010,2987);
        host.OnInstanceDefeat(374,2832,false,tick,4712010,2988);
        host.OnInstanceDefeat(374,2833,false,tick,4712010,2987);
        host.OnInstanceDefeat(374,2832,false,tick,4724036,2987);
        Check(!active.ThunderDefeatObserved,"wrong callback");
        Check(host.OnInstanceDefeat(374,2832,false,tick,4712010,2987)==null && active.ThunderDefeatObserved,"observation only");
        Check(!active.ObserveThunderDefeat(374,2832,4712010,2987) && active.BossesDown.Count==0,"duplicate");
        Check(active.BossDown(2832,4712010,2987)=="director-result-required" && !active.DirectorCleared(active.Instance,374,20022) &&
            host.Cleared.Count==0 && active.Phase==DutyPhase.Entered,"clear remains disabled");
        Check(!runs.ThunderClear(Op(),active,374,active.Instance).Accepted && !runs.ThunderReturn(Op(),152).Accepted &&
            Sequence()==5,"no quest progress or credit");
        Check((bool?)Send("coffer")["accepted"]==false && rewards==0 && Receipts()==before,
            "no money, experience, items or quest reward");
        Check(active.Wipe()==null && !active.ThunderDefeatObserved && active.Wipes==1 &&
            fields.RestartDutyParty(Actor,feet,0,++tick) && fields.PartyAlive(Actor)==(8,8),"wipe observation reset");
        var leave=Send("abandon");
        Check((bool?)leave["accepted"]==true && (int?)leave["returnTerritory"]==152 && active.Phase==DutyPhase.Left,"abandon");
        fields.Leave(Actor,"test-complete",++tick);
        Check(fields.PartyAlive(Actor)==(0,0) && runs.ListCharacters("companions-"+Owner).All(c=>c.ActiveRunId==null) &&
            !runs.ThunderReturn(Op(),152).Accepted && Sequence()==5,"disbanded, no return credit");
        Console.WriteLine($"PASS {leader}: 69421 through sequence 5, i64 refused on both gates, i65 8/8, callback rejected for credit, disbanded");
    }
    Console.WriteLine($"PASS {checks} checks. OPEN: spawn activation, combat, director result and return.");
    return 0;
}
catch(Exception error)
{
    Console.Error.WriteLine(error);
    return 1;
}
