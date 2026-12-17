using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;
using Reimagined.OriginalFront;

try { return CheckAll(); }
catch(Exception e) { Console.Error.WriteLine(e); return 1; }

static int CheckAll()
{
    var root=Path.GetFullPath(Environment.CurrentDirectory);
    var output=Path.Combine(root,"work/e27/suite/extra-quest-check");
    Environment.SetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL",null);
    var scratch=Directory.CreateDirectory(Path.Combine(output,"runs",Guid.NewGuid().ToString("N"))).FullName;
    var count=0;
    void Check(bool ok,string message)
    {
        if (!ok) throw new InvalidDataException(message);
        ++count;
    }
    void Stage(string relative)
    {
        string to=Path.GetFullPath(Path.Combine(scratch,relative));
        Check(to.StartsWith(scratch+Path.DirectorySeparatorChar,StringComparison.Ordinal),"unsafe fixture path");
        Directory.CreateDirectory(Path.GetDirectoryName(to)!);
        File.Copy(Path.Combine(root,relative),to);
    }

    // Keep input discovery static. Only the private index contains the eight reviewed entries.
    var expected=JsonNode.Parse(File.ReadAllBytes(Path.Combine(root,"data/original-client/e27-xter-hw/served-expected.json")))!;
    var rows=new JsonObject();
    Dictionary<int,string> bgs=new()
        { [398]="d2f1",[399]="d2f2",[400]="d2f3",[402]="a2f2",[478]="d2t1",[428]="r2e3",[463]="d2e3",[636]="l1e3" };
    var actual=TerritoryCatalog.Load(root,eager:false);
    var rowsOut=new List<object>();
    var arrivals=new List<object>();
    var transfers=new List<object>();
    var positions=new List<object>();
    try
    {
        foreach(var (zone,bg) in bgs)
        {
            var row=expected["territories"]![bg]!;
            Check(row["territoryId"]!.GetValue<int>()==zone && row["served"]!.GetValue<string>() is "field" or "town" or "indoor","bad proposed row");
            rows[bg]=row.DeepClone();
            Stage($"state/conversion-cache/territories/{bg}/scene/markers.json");
            Stage($"state/conversion-cache/territories/{bg}/collision/collision.rcol");
        }
        Stage("data/territories/geometry-gate.json");
        File.WriteAllText(Path.Combine(scratch,TerritoryCatalog.ServedIndexPath),new JsonObject{ ["territories"]=rows }.ToJsonString());
        var candidate=TerritoryCatalog.Load(scratch,eager:false);
        TerritoryMap? Proposed(int zone)=>candidate.Map(zone)??actual.Map(zone);
        bool Served(int zone)=>Proposed(zone)!=null;
        Check(candidate.AllMaps.Count()==8,"missing staged map");
        foreach(var (zone,bg) in bgs)
        {
            var m=candidate.Map(zone)!;
            Check(m.TerritoryId==zone && m.BgName==bg && m.Kind==rows[bg]!["served"]!.GetValue<string>() &&
                (m.Kind=="field")==candidate.FieldMaps.ContainsKey(zone),"incorrect map identity");
            var mover=m.Collision.Mover;
            int exact=m.Pops.Values.Count(p=>mover.CanStandAt(p.Position));
            var projected=m.Kind=="field"?FieldTerritory.Load(m,root,[],readSpawns:false).GroundedPops:null;
            int? groundedPops=projected?.Count;
            var ungrounded=projected==null?null:m.Pops.Keys.Except(projected.Keys).Order().ToArray();
            int matched=m.Exits.Count(x=>x.DestinationPopId is long pop && Proposed(x.DestinationTerritoryId)?.Pops.ContainsKey(pop)==true);
            var entry=new {zone,bg,kind=m.Kind,baseline=actual.Map(zone)!=null,loaded=m.CollisionLoaded,
                pops=m.Pops.Count,exact,groundedPops,ungrounded,exits=m.Exits.Count,matched,defects=m.Defects};
            rowsOut.Add(entry);
            Console.WriteLine(JsonSerializer.Serialize(entry));
        }
        Check(candidate.CollisionsLoaded==8,"all eight collision packs must have loaded");
        var staged398=candidate.Map(398)!;
        foreach(var map in actual.AllMaps.Concat(candidate.AllMaps).Where(x=>x.TerritoryId!=398).DistinctBy(x=>x.TerritoryId))
        foreach(var exit in map.Exits.Where(e=>e.DestinationTerritoryId==398))
        {
            var pop=exit.DestinationPopId is long dest ? staged398.Pops.GetValueOrDefault(dest) : null;
            var ground=pop==null?null:FieldTerritory.Stand(staged398.Collision,pop.Position);
            var arrival=new {from=map.TerritoryId,exit=exit.InstanceId,to=exit.DestinationPopId,pop=pop!=null,
                exact=pop!=null && staged398.Collision.Mover.CanStandAt(pop.Position),distance=ground.HasValue?Vector3.Distance(pop!.Position,ground.Value):(float?)null};
            arrivals.Add(arrival);
            Console.WriteLine(JsonSerializer.Serialize(arrival));
        }

        const int q=67149,prev=67148;
        string[] files=["data/original-client/e27-level-cap/quest-exp-1-100.json","data/original-client/npcs/398.json",
            "data/original-client/quests/e28-xdef-hw-1/67149.json","data/original-client/quests/e28-xdef-hw-1/scenes/67149.json",
            "data/story/scenes/67149.json","data/story/msq/quests/67149.json"];
        foreach(var file in files) Stage(file);
        Stage("work/codex/integration/expansion-quest/plans.json");
        var data=Path.Combine(root,"data/original-client");
        var original=QuestCatalog.Load(Path.Combine(data,"quests/playable.json"));
        var items=ItemCatalog.Load(Path.Combine(data,"items/items.json"));
        Environment.SetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL","67149");
        Environment.SetEnvironmentVariable("OF_SCENES_NEW","1");
        Environment.SetEnvironmentVariable("OF_QUEST_EXP_V0",null);
        Environment.SetEnvironmentVariable("OF_E27_HW_398","1");
        Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS",null);
        Check(ExpansionQuestTrials.Load(original,scratch,"67149",true,Served,items,_=>{}).Routes.Count==0,"closed without NPC gate");
        Environment.SetEnvironmentVariable("OF_E27_EXPANSION_NPCS","1");
        Check(actual.Map(398)==null,"398 must remain disabled without selection");
        var liveMaps=TerritoryCatalog.Load(root,eager:false);
        foreach(var (origin,dest,instance) in new[]{(actual.Map(397)!,staged398,5851147),(staged398,actual.Map(397)!,5851122)})
        {
            var e=origin.Exits.Single(z=>z.InstanceId==instance);
            var point=dest.Pops[e.DestinationPopId!.Value].Position;
            var groundedPoint=FieldTerritory.Stand(dest.Collision,point);
            var mover=dest.Collision.Mover;
            bool support=mover.TryGetSupport(point.X,point.Z,point.Y+2,point.Y-2,out float height);
            Console.WriteLine($"exit {origin.BgName}->{dest.BgPath}, id={instance}, dest={e.DestinationPopId}, back={e.ReturnPopId}, point={point}, canStand={mover.CanStandAt(point)}, vertical={support}/{height}, supported={groundedPoint}");
        }
        var live398=liveMaps.Map(398)??throw new InvalidDataException("missing 398 overlay: "+string.Join(",",liveMaps.Issues.Where(s=>s.Contains("398"))));
        var live397=liveMaps.Map(397)??throw new InvalidDataException("missing 397");
        Check(liveMaps.AllMaps.Count()==actual.AllMaps.Count()+1 && bgs.Keys.Where(k=>k!=398).All(z=>liveMaps.Map(z)==null),
            "only 398 may enter the live catalog");
        void Cross(TerritoryMap from,TerritoryMap to,long exitId,long popId,long backId)
        {
            var trigger=from.Exits.Single(e=>e.InstanceId==exitId);
            Check(trigger.ReturnPopId==backId && trigger.DestinationTerritoryId==to.TerritoryId && trigger.DestinationPopId==popId,
                $"paired exit {from.TerritoryId} to {to.TerritoryId}");
            var fieldData=FieldTerritory.Load(to,root,[],readSpawns:false);
            var raw=to.Pops[popId].Position;
            var landed=fieldData.GroundedPops[popId];
            Check(to.Collision.Mover.CanStandAt(landed),$"unsupported arrival {popId}");
            Check(landed.X==raw.X && landed.Z==raw.Z && raw.Y-landed.Y is >=0 and <=2,
                $"landing changed XZ or moved vertically beyond reviewed range {popId}");
            Check(landed==FieldTerritory.Stand(to.Collision,raw),$"field transfer target differs from mover {popId}");
            transfers.Add(new {from=from.TerritoryId,to=to.TerritoryId,exitId,popId,backId,y=raw.Y,floor=landed.Y});
            Console.WriteLine($"GroundedPops[{popId}] {raw} -> {landed}");
            Console.WriteLine($"PASS {from.TerritoryId} to {to.TerritoryId}, exit {exitId}, pop {popId}, return {backId}.");
        }
        Cross(live397,live398,5851147,5851120,5851114);
        Cross(live398,live397,5851122,5851114,5851120);
        foreach(string name in new[]{"OF_E27_HW_398","OF_SCENES_NEW","OF_E27_EXPANSION_NPCS","OF_EXPANSION_QUEST_TRIAL"})
        {
            var saved=Environment.GetEnvironmentVariable(name);
            Environment.SetEnvironmentVariable(name,null);
            Check(TerritoryCatalog.Load(root,eager:false).Map(398)==null,$"398 must remain closed without {name}");
            Environment.SetEnvironmentVariable(name,saved);
        }
        foreach(string selection in new[]{"67149,67149","67149,00000","67136"})
        {
            Environment.SetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL",selection);
            Check(TerritoryCatalog.Load(root,eager:false).Map(398)==null,"invalid selection must not change maps");
        }
        Environment.SetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL","67149");
        bool Reachable(int zone)=>liveMaps.Map(zone)!=null;
        Check(ExpansionQuestTrials.Load(original,scratch,"67149",true,z=>z!=398 && Served(z),items,_=>{}).Routes.Count==0,"closed without 398");
        Check(ExpansionQuestTrials.Load(original,scratch,"67149",false,Served,items,_=>{}).Routes.Count==0,"closed without new scenes");
        Check(ExpansionQuestTrials.Load(original,scratch,null,true,Served,items,_=>{}).Routes.Count==0,"closed without selection");
        var trial=ExpansionQuestTrials.Load(original,root,"67149",true,Reachable,items,Console.WriteLine);
        var bridge=ExpansionQuestBridge.Attach(original,root,Reachable,Console.WriteLine,items);
        Check(bridge.Contains(q) && bridge.Contains(prev) && trial.Routes.Count==1 && trial.Catalog.Find(q)!.IsTrial,"reviewed terrain trial");
        var route=trial.Routes[q];
        var def=route.Definition;
        int[] prizes=[10983,11007,11031,11055,11079];
        Check(def.Previous.SequenceEqual([prev]) && def.Level==52 && def.Rewards.Gil==473 && def.Rewards.ExpFactor==400 &&
            def.Rewards.Items.Count==0 && def.Rewards.OptionalItems.Select(r=>r.ItemId).SequenceEqual(prizes) &&
            def.Rewards.OptionalItems.All(r=>r.Hq && r.Count==1),"reward metadata");
        Check(!trial.Catalog.Reachable(q) && trial.Catalog.Find(prev)==null && trial.Catalog.Find(67150)==null,
            "a test-only predecessor must remain necessary");
        var field=live398;
        var grounded=new Dictionary<int,Vector3>();
        foreach(var site in route.Sites)
        {
            var support=FieldTerritory.Stand(field.Collision,site.Position)??throw new InvalidDataException("no standing point at instance "+site.Instance);
            grounded[site.Seq]=support;
            var position=new {seq=site.Seq,npc=site.Npc,instance=site.Instance,exact=field.Collision.Mover.CanStandAt(site.Position),
                dx=support.X-site.Position.X,dy=support.Y-site.Position.Y,dz=support.Z-site.Position.Z,
                distance=Vector3.Distance(support,site.Position)};
            positions.Add(position);
            Console.WriteLine(JsonSerializer.Serialize(position));
            Check(site.Territory==398 && position.exact && position.distance<=6 && field.Collision.Mover.CanStandAt(support),"invalid interaction point");
        }

        // Artificial local condition for testing only. This does not implement or grant 67148.
        var fixture=bridge.Catalog.WithIsolatedTrial(new QuestDef(prev,"fixture",1,"",0,[],"all",11,12,
            [new(0,"accept",[11],[]),new(255,"report",[12],[])],new(0,0,[],[])){IsTrial=true});
        var jobs=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
        var requests=JsonNode.Parse(File.ReadAllBytes(Path.Combine(output,"requests.json")))!.AsArray();
        var receipts=new JsonArray();
        Check(requests.Count==15,"one request per stage for five rewards");
        int serial=0;
        long xp=0;
        for(int choice=0;choice<prizes.Length;++choice)
        {
            using var runs=new RunService(jobs,Path.Combine(scratch,$"fixture-{choice}.json"),saveMode:SaveMode.Deferred);
            runs.AttachItems(items,StarterData.Load(root));
            runs.AttachQuests(fixture);
            Operation Op(string label)=>new($"{label}-{++serial}","fixture","actor");
            runs.CreateCharacter(Op("create"),"PGL");
            runs.GrantCareerExperience(Op("level"),"PGL",Enumerable.Range(1,51).Sum(RunService.CareerExperienceToNext));
            QuestSnapshot Snap()=>runs.GetQuestSnapshot(Op("snapshot"));
            int zone=398;
            Vector3 feet=grounded[0];
            var host=new QuestHost(runs,Op,_=>{})
            {
                ExpansionGate=(id,action,m)=>!bridge.Contains(id) || bridge.Allow(id,action,m,zone,feet,Snap)
            };
            JsonObject Send(JsonObject m)=>JsonSerializer.SerializeToNode(host.Handle(m))!.AsObject();
            bool Accepted(JsonObject m)=>(bool?)Send(m)["accepted"]==true;
            JsonObject Msg(ExpansionQuestSite step)
            {
                var m=new JsonObject{["type"]="quest-op",["ctx"]=(long)++serial,["questId"]=q,["op"]=step.Op,["seq"]=step.Seq,["npc"]=step.Npc,
                    ["instance"]=step.Instance,["scene"]=step.Scenes[^1],["scenes"]=JsonSerializer.SerializeToNode(step.Scenes),["result"]=1};
                if(step.Op=="complete")m["choice"]=choice;
                return JsonNode.Parse(m.ToJsonString())!.AsObject();
            }
            Check(Snap().Level==52 && !Accepted(Msg(route.Sites[0])),"prerequisite not met");
            Send(new JsonObject {["type"]="quest-grant",["quests"]=new JsonArray(prev,q)});
            Check(Snap().Completed.Count==0,"direct grant refused");
            Check(runs.QuestAccept(Op("condition"),prev,11).Accepted && runs.QuestComplete(Op("condition"),prev,12,-1).Accepted,"condition fixture");
            var before=runs.GetInventorySnapshot(Op("before"));
            foreach(var site in route.Sites)
            {
                if(site.Seq==1)
                {
                    feet=grounded[255];
                    Check(!Accepted(Msg(route.Sites[^1])),"cannot skip middle talk");
                }
                feet=grounded[site.Seq];
                var m=requests[receipts.Count]!.AsObject();
                var expectedMessage=Msg(site);
                expectedMessage["ctx"]=m["ctx"]!.DeepClone();
                Check(JsonNode.DeepEquals(m,expectedMessage),"front and host request contract");
                var wrong=Msg(site);
                wrong["instance"]=site.Instance+1;
                Check(!Accepted(wrong),"wrong instance");
                wrong=Msg(site);
                wrong["scenes"]=new JsonArray();
                Check(!Accepted(wrong),"missing scene");
                zone=399;
                Check(!Accepted(m),"wrong territory");
                zone=398;
                feet=site.Position+new Vector3(0,7,0);
                Check(!Accepted(m),"wrong distance");
                feet=grounded[site.Seq];
                if(site.Seq==255)
                {
                    wrong=Msg(site);
                    wrong["choice"]=5;
                    Check(!Accepted(wrong),"bad reward index");
                }
                var reply=Send(m);
                receipts.Add(reply);
                Check((bool?)reply["accepted"]==true,$"host refused {site.Seq} {reply["reason"]}");
                Check(!Accepted(m),"duplicate request");
                if(site.Seq!=255)continue;
                var reward=reply["reward"]!.AsObject();
                xp=trial.Catalog.QuestExp!.Career(400,52,52,RunService.CareerExperienceToNext(52));
                Check((bool?)reply["completeFlag"]==true && Snap().Completed.Contains(q) && !Snap().Active.Any(a=>a.Quest==q),"completed exactly once");
                Check((long?)reward["gil"]==473 && (long?)reward["exp"]==xp && xp>0,"gil and exp");
                var after=runs.GetInventorySnapshot(Op("after"));
                int Quantity(InventorySnapshot inv,int item)=>inv.Slots.Where(s=>s.ItemId==item && s.Hq).Sum(s=>s.Quantity);
                Check(after.Gil-before.Gil==473 && prizes.All(item=>Quantity(after,item)-Quantity(before,item)==(item==prizes[choice]?1:0)),
                    "exactly one chosen HQ item and one grant");
            }
        }
        Check(ExpansionQuestTrials.Load(original,scratch,"67149",true,Served,items,_=>{}).Routes.Count==1,"unmodified staged input");
        File.AppendAllText(Path.Combine(scratch,files[^1])," ");
        Check(ExpansionQuestTrials.Load(original,scratch,"67149",true,Served,items,_=>{}).Routes.Count==0,"mutated input rejected");
        Check(receipts.Count==requests.Count,"every operation returned a reply");
        File.WriteAllText(Path.Combine(output,"receipts.json"),receipts.ToJsonString());
        File.WriteAllText(Path.Combine(output,"checks.json"),JsonSerializer.Serialize(
            new {checks=count,rows=rowsOut,arrivals,transfers,positions,prizes,xp},new JsonSerializerOptions {WriteIndented=true}));
        Console.WriteLine($"PASS {count} checks, 8 packs, 3 sites, 5 HQ options. Lv52 EXP {xp}.");
        return 0;
    }
    finally
    {
        // Discard only this run’s disposable geometry copies. Keep the small diagnostic outputs.
        foreach(string bg in bgs.Values)
        {
            foreach(string part in new[]{"collision/collision.rcol","scene/markers.json"})
            {
                string staged=Path.Combine(scratch,"state/conversion-cache/territories",bg,part);
                if(File.Exists(staged))File.Delete(staged);
            }
        }
    }
}
