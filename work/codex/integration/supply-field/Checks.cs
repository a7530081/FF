using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

// 67121 專用離線查核。只讀原始 397 靜態快取，不觸及原始存檔。
// 14 個 instanceId 與位置是觀測聚類後的合成候選，並非原生擺位。
// 不掛任務，不改遊戲或服務設定，不假設掉率，不交件，不發任何任務獎勵。
// 使用官方專案的公開伺服器類別，單程序驅動 Tick。沒有網路、遊戲或服務入口。
internal static partial class SupplyField
{
    const int Zone = 397, Name = 3471, Base = 4803;
    const string Key = "397.ambient.3471.4803";
    const string Spawn = "data/original-client/e27-xter-hw/spawns/397.json";
    const string Quest = "data/original-client/quests/e28-xdef-hw-1/67121.json";
    const string Scene = "data/story/scenes/67121.json";
    const string Static = "state/conversion-cache/territories/r2f1/";
    static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web) {WriteIndented=true};
    static string Root = "", Output = "", Mirror = "";
    static readonly Dictionary<string,string> sources = [];
    static int checks;
    // Optional reproduction of a historical synthetic session with the same in-process field seed.
    static bool sweep;
    static void Check(bool ok, string message)
    {
        if (!ok) throw new InvalidDataException(message);
        checks++;
    }
    static string Fingerprint(string path)
    {
        using var file=File.OpenRead(path);
        return Convert.ToHexString(SHA256.HashData(file)).ToLowerInvariant();
    }
    static string Input(string relative)
    {
        string path=Path.Combine(Root,relative);
        sources[relative]=Fingerprint(path);
        return path;
    }
    static void MirrorInput(string relative)
    {
        var from=Input(relative);
        var to=Path.Combine(Mirror,relative);
        Directory.CreateDirectory(Path.GetDirectoryName(to)!);
        File.Copy(from,to,false);
        Check(Fingerprint(to)==sources[relative],"Changed copy: "+relative);
    }
    static T Read<T>(string relative)=>JsonSerializer.Deserialize<T>(File.ReadAllBytes(Input(relative)),Json)!;
    static void Write(string name, object obj)
    {
        using var file=new FileStream(Path.Combine(Output,name),FileMode.CreateNew,FileAccess.Write);
        JsonSerializer.Serialize(file,obj,Json);
    }
    static Vector3 Vec(JsonElement e)=>new(e[0].GetSingle(),e[1].GetSingle(),e[2].GetSingle());
    static float[] XYZ(Vector3 v)=>[v.X,v.Y,v.Z];
    static float Planar(Vector3 a,Vector3 b)=>new Vector2(a.X-b.X,a.Z-b.Z).Length();
    static int I(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
    static string? S(JsonElement e,string key)=>e.GetProperty(key).GetString();

    static (Vector3 Centre,float Radius) CheckQuest()
    {
        var q=Read<JsonElement>(Quest);
        Check(I(q,"questId")==67121 && I(q,"level")==50 && I(q.GetProperty("requirements"),"categoryId")==142 &&
              q.GetProperty("requirements").GetProperty("previous").EnumerateArray().Single().GetInt32()==67120,
              "Quest, level, class or prerequisite changed");
        var stage=q.GetProperty("steps").EnumerateArray().Single(s=>I(s,"seq")==2);
        var kill=stage.GetProperty("kills").EnumerateArray().Single();
        Check(I(kill,"bnpcBaseId")==Base && I(kill,"qty")==3 &&
              I(kill.GetProperty("names")[0],"bnpcNameId")==Name &&
              kill.GetProperty("placement").GetProperty("levelRows").GetArrayLength()==0,"Expected ambient-only objective");
        var counter=stage.GetProperty("counters").EnumerateArray().Single();
        Check(S(counter,"var")=="UI8BH" && I(counter,"max")==3,"Unexpected counter");
        var area=stage.GetProperty("areaRows").EnumerateArray().Single();
        Check(I(area,"levelRow")==5856617 && I(area,"territoryId")==Zone && I(area,"levelType")==51 &&
              area.GetProperty("radius").GetSingle()==304,"Changed search area");
        var scene=Read<JsonElement>(Scene);
        var trade=scene.GetProperty("hooks").GetProperty("getNpcTradeItemInfo").GetProperty("steps")[0];
        Check(I(q.GetProperty("receiver"),"enpcBaseId")==1011241 &&
              I(scene.GetProperty("defines").GetProperty("ITEM0"),"value")==2001572 &&
              S(trade.GetProperty("args")[0],"expr")!.Contains("1=ITEM0, 2=3,") &&
              S(trade,"condition")!.Contains("SEQ_FINISH") && S(trade,"condition")!.Contains("ACTOR1"),
              "Hand-in metadata mismatch");
        return (Vec(area.GetProperty("position")),area.GetProperty("radius").GetSingle());
    }

    static TerritoryCatalog Stage()
    {
        // Only bit-identical source copies. The full index is unmodified. Only r2f1 has a backing pack.
        foreach (var rel in new[]{TerritoryCatalog.ServedIndexPath,TerritoryCatalog.GeometryGatePath,
                 Static+"collision/collision.rcol", Static+"scene/markers.json", "config/travel/field-hunts.json",
                 FieldMonsterHpTable.RelativePath, FieldMonsterHpV3.RelativePath, MonsterSkillTable.RelativePath})
            MirrorInput(rel);
        var maps=TerritoryCatalog.Load(Mirror,eager:false);
        Check(maps.FieldMaps.Count==1 && maps.FieldMaps.TryGetValue(Zone,out var map) &&
              map.BgName=="r2f1" && map.Kind=="field" && map.Pops.Count>0,"Only 397 may be served");
        Check(FieldMonsterHpTable.For(Mirror)!=null && FieldMonsterHpV3.For(Mirror)!=null &&
              MonsterSkillTable.For(Mirror)!=null,"Default monster tables required");
        return maps;
    }

    static (FieldSpawn[] Sites, object Summary) Geometry(FieldWorlds fields,JsonElement group,Vector3 centre,float radius)
    {
        var area=fields.Territories[Zone];
        var mover=area.Map.Collision.Mover;
        var accepted=area.Spawns.Where(x=>x.GroupId==Key || x.BNpcBaseId==Base || x.BNpcNameId==Name)
            .OrderBy(x=>x.InstanceId).ToArray();
        var points=group.GetProperty("points").EnumerateArray().ToArray();
        Check(points.Length==14 && I(group,"count")==14 &&
              points.Select(x=>I(x,"instanceId")).Distinct().Count()==14 &&
              points.Sum(x=>I(x,"clusterMembers"))==40,"Unexpected observation IDs");
        var rows=new List<object>();
        var hp=group.GetProperty("hp").GetProperty("value").EnumerateArray().Single();
        int measuredHp=hp.GetProperty("distinctMaxHp").EnumerateArray().Single().GetInt32();
        var chart=FieldMonsterHpV3.For(Mirror)!;
        int rank=chart.Rank(50,measuredHp), expectedHp=chart.Health(50,rank);
        Check(I(hp,"level")==50 && I(hp,"records")==40 && measuredHp==6679,"Observation reference changed");
        int loaded=0, exact=0, corrected=0, walkable=0,inside=0, rawUsable=0, directions=0;
        float maxOffset=0;
        foreach(var p in points)
        {
            int id=I(p,"instanceId");
            var raw=Vec(p.GetProperty("position"));
            Check(id is >=2039700483 and <=2039700496 && I(p,"level")==50 &&
                S(p,"instanceIdTier")!.Contains("synthetic") && S(p,"positionTier")!.StartsWith("observation_cluster"),
                "Unexpected source point "+id);
            var projected=FieldTerritory.Stand(area.Map.Collision,raw,1.5f,6f);
            var hit=mover.World.TryGetGround(raw.X,raw.Z,raw.Y+1.5f,raw.Y-6f,mover.Settings.MinStandNormalY,out var y,out var tri);
            var direct=hit && mover.CanStandAt(new(raw.X,y,raw.Z));
            var match=accepted.SingleOrDefault(x=>x.InstanceId==id);
            bool valid=match is {BNpcBaseId:Base,BNpcNameId:Name,Level:50,GroupId:Key,Name:"深瞳"} &&
                match.Id=="m397."+id && projected is {} feet && Vector3.Distance(feet,match.Home)<0.001f &&
                mover.CanStandAt(match.Home) && area.Grid[FieldTerritory.Cell(match.Home)].Any(i=>area.Spawns[i].InstanceId==id);
            var moves=0;
            if(valid)
            {
                loaded++;
                var home=match!.Home;
                foreach (var delta in new[]{Vector3.UnitX,Vector3.UnitZ,-Vector3.UnitX,-Vector3.UnitZ})
                {
                    var move=mover.Move(home,delta);
                    if(move.Grounded && !move.Dropped && !move.Blocked && Planar(move.Position,home)>.90f &&
                       mover.CanStandAt(move.Position)) moves++;
                }
                if(moves>0) walkable++;
                if(Planar(raw,home)>.001f) corrected++;
            }
            if(mover.CanStandAt(raw)) rawUsable++;
            if(projected is {} v0) maxOffset=Math.Max(maxOffset,Math.Abs(v0.Y-raw.Y));
            directions+=moves;
            if(direct) exact++;
            if(Vector3.Distance(raw,centre)<=radius && projected is {} v && Vector3.Distance(v,centre)<=radius) inside++;
            rows.Add(new {instance=id, observations=I(p,"clusterMembers"), raw=XYZ(raw), rawCanStand=mover.CanStandAt(raw),
                rawDistance=Vector3.Distance(raw,centre), originalXZFloor=hit?(float?)y:null, triangle=hit?(int?)tri:null,
                direct, stand=projected is {} a?XYZ(a):null, offsetXZ=projected is {} b?(float?)Planar(raw,b):null,
                offsetY=projected?.Y-raw.Y, loaded=valid, walkableDirections=moves, actualHp=match?.Template.MaxHealth,
                loadedDistance=match!=null?(float?)Vector3.Distance(match.Home,centre):null,
                reason=area.Issues.Where(x=>x.Contains("m397."+id+" ")).ToArray()});
        }
        var summary=new {points=points.Length, loaded, rawUsable, originalXZAfterGrounding=exact,
            horizontalCorrections=corrected, maxAbsoluteYOffset=maxOffset, walkable, successfulOneUnitDirections=directions,
            inside, measuredHp, rank, expectedHp, hpRule=FieldMonsterHpV3.Rule,
            dataSetPlacements=area.Spawns.Count,
            placesFromLegacyCache=fields.Places(Zone,Name),actualHp=accepted.Select(s=>s.Template.MaxHealth).Distinct().ToArray()};
        Write("placements.json",new {summary,rows,issues=area.Issues.Where(x=>x.Contains(" 3471 ")).ToArray()});
        Console.WriteLine(JsonSerializer.Serialize(summary));
        Check(accepted.Length==14 && loaded==14 && inside==14 && walkable==14,"Review placement failures before combat");
        Check(rawUsable==5 && exact==14 && corrected==0 && directions==56 &&
            accepted.All(x=>x.Template.MaxHealth==expectedHp) && expectedHp==5180,
            "Grounding, movement or HP changed, see placements.json");
        return(accepted,summary);
    }

    static object Combat(FieldWorlds fields, RunService runs, EncounterSettings kit, SkillCatalog jobs, FieldSpawn[] sites)
    {
        const string owner="offline-supply", actor="supply-check", job="THM";
        long tick=1;
        int serial=0;
        Operation Op(string key)=>new($"{key}-{++serial}",owner,actor);
        CharacterView Profile()=>runs.GetCharacter(owner,actor);
        var profile=runs.CreateCharacter(Op("create"),job,"野外檢查");
        Check(profile.Career.CharacterId==actor,"Synthetic actor");
        runs.GrantCareerExperience(Op("fixture-level"),job,Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
        runs.GrantEquipment(Op("fixture-weapon"),"starter.thm.staff");
        runs.Equip(Op("fixture-equip"),kit.Equipment["starter.thm.staff"]);
        runs.SetAutoBattle(Op("fixture-auto"),true);
        runs.SetFieldCompanions(Op("fixture-party"),true);
        Check(runs.PermanentLevel(Profile().Career,job)==50,"Synthetic level 50");
        var expectedXp=FieldMonsterHpV3.For(Mirror)!.CareerExperience(50,50);
        Check(expectedXp>0,"Expected a positive field award");
        var notifications=new List<(string Owner,string Actor,string Key, FieldKillView Event)>();
        var unique=new HashSet<string>();
        fields.KillListener=(o,c,k,v)=>notifications.Add((o,c,k,v));
        var traces=new List<object>();
        var area=fields.Territories[Zone];
        var collision=area.Map.Collision;
        var history=new Dictionary<long,int>();
        FieldWorldView View()=>fields.View(Profile().Career,tick)??throw new InvalidDataException("Missing field session");
        void Step(int n){for(int i=0;i<n;i++) fields.Tick(++tick);}
        void Command(string action,object payload)
        {
            Check(fields.Command(Profile().Career, Op("action"),action,JsonSerializer.SerializeToElement(payload),tick,out _),
                "Unhandled "+action);
        }
        (int Level,long Xp,int RunLevel,long RunXp) Progress()
        {
            var p=Profile();
            var jobProgress=p.Career.Progress[jobs.ProgressionTrack(job)];
            return(jobProgress.Level,jobProgress.Experience,p.Run!.Level,p.Run.Experience);
        }
        Vector3 Approach(Vector3 target)
        {
            foreach(var offset in new[]{Vector3.UnitX,-Vector3.UnitX,Vector3.UnitZ,-Vector3.UnitZ})
            {
                var p=FieldTerritory.Stand(collision,target+offset*2,1.5f,3f);
                if(p is {} feet && Planar(feet,target) is >1.5f and <3f &&
                    collision.Mover.CanStandAt(feet) && collision.World.HasLineOfSight(
                        feet+Vector3.UnitY*PcbCombatGeometry.SightHeight,target+Vector3.UnitY*PcbCombatGeometry.SightHeight))
                    return feet;
            }
            throw new InvalidDataException("No checked short approach");
        }
        // Test each home independently before passive roaming can change unrelated actors.
        // Retain the first visit for a full respawn and second defeat at the same site.
        foreach(var site in sweep ? sites.Append(sites[0]) : sites.Take(1).Concat(sites))
        {
            var near=Approach(site.Home);
            if(!sweep && fields.Present(actor) && !history.ContainsKey(site.InstanceId)) fields.Leave(actor,"site-check",tick);
            if(!fields.Present(actor)) fields.EnterAt(Profile().Career,Zone,near,0,tick);
            else if(sweep) fields.Relocate(actor,near,0,tick);
            Command("territory-ready",new {});
            Step(2);
            var repeated=history.TryGetValue(site.InstanceId,out var previous);
            FieldMonsterView? Seen()=>View().Monsters.SingleOrDefault(m=>m.Id==site.Id);
            if(repeated)
            {
                for(int i=0;i<site.RespawnSeconds*60+120 && (Seen()?.Generation??previous)==previous;i+=30) Step(30);
            }
            var before=Seen()??throw new InvalidDataException("Invisible actor "+site.Id);
            Check(before is {BNpcBaseId:Base,BNpcNameId:Name,Level:50,Health:>0} &&
                (!repeated || before.Generation>previous),"Alive generation "+site.Id);
            // Roaming can put a target on a different slope from its home. Use live positions before
            // engaging. For an occlusion, follow ordinary movement inputs until target sight returns.
            Vector3 Here()=>fields.TryPosition(actor,out var region,out var feet) && region==Zone
                ? feet : throw new InvalidDataException("No player feet");
            Vector3 Live()=>Seen() is {} live ? new((float)live.X,(float)live.Y,(float)live.Z) :
                throw new InvalidDataException("Actor is not in the current field view");
            bool Sight()
            {
                var eye=Vector3.UnitY*PcbCombatGeometry.SightHeight;
                return collision.World.HasLineOfSight(Here()+eye,Live()+eye);
            }
            if (sweep && !Sight())
            {
                var startAt=Here(); var targetAt=Live(); long begin=tick;
                var graph=Reimagined.Geometry.PcbDerivedWalkGraph.Flood(collision.Mover,[startAt,targetAt],
                    out var nodes,cellSize:.5f,maxNodes:50000,maxRadius:20f);
                var route=graph.FindPath(nodes[0],nodes[1]);
                var reverse=graph.FindPath(nodes[1],nodes[0]);
                var stand=collision.Mover.CanStandAt(targetAt);
                var walked=0f; var inputs=0;
                if(route!=null)
                {
                    foreach(int node in route)
                    {
                        if(Sight()) break;
                        var next=graph.NodePosition(node);
                        for(int t=0;t<16 && Planar(Here(),next)>.09f && !Sight();t++)
                        {
                            var p=Here();
                            var d=Vector2.Normalize(new Vector2(next.X-p.X,next.Z-p.Z));
                            Command("territory-move",new{x=d.X,z=d.Y});
                            Step(1); inputs++;
                            walked+=Vector3.Distance(p,Here());
                        }
                    }
                    Command("territory-move",new{x=0,z=0});
                    Step(1);
                }
                var clear=Sight();
                Write($"approach-{site.InstanceId}-{before.Generation}.json",new{begin,startAt=XYZ(startAt),
                    targetAt=XYZ(targetAt),stand,graph.NodeCount,graph.Truncated,
                    route=route?.Select(n=>XYZ(graph.NodePosition(n))).ToArray(),
                    reverseNodes=reverse?.Length,inputs,walked,stop=tick,stopAt=XYZ(Here()),liveAt=XYZ(Live()),clear});
                Console.WriteLine($"Approach {site.Id}: stand={stand}, graph={route?.Length}/{reverse?.Length}, inputs={inputs}, distance={walked:F2}, sight={clear}");
                Check(stand && route!=null && clear && inputs>0,"No supported approach to a roaming target");
            }
            var start=tick;
            var beforeXp=Progress();
            var probe=new List<object>();
            void Sample()
            {
                var view=View();
                var m=view.Monsters.SingleOrDefault(x=>x.Id==site.Id);
                var player=new Vector3((float)view.Self.X,(float)view.Self.Y,(float)view.Self.Z);
                var monster=m==null?site.Home:new Vector3((float)m.X,(float)m.Y,(float)m.Z);
                var eye=Vector3.UnitY*PcbCombatGeometry.SightHeight;
                probe.Add(new{tick,view.InCombat,visible=m!=null,state=m?.State,hp=m?.Health,player=XYZ(player),
                     playerHp=view.Self.Health,auto=view.Self.AutoBattle,position=XYZ(monster),home=XYZ(site.Home),
                     drift=Planar(monster,site.Home),separation=Vector3.Distance(player,monster),
                     sight=collision.World.HasLineOfSight(player+eye,monster+eye)});
            }
            if(sweep) Sample();
            var count=notifications.Count;
            var priorRecent=View().RecentKills.Count;
            Command("territory-engage",new {targetId=site.Id});
            for(int i=0;i<60*150 && notifications.Count==count;i++)
            {
                Step(1);
                if(i%300==0) { if(sweep) Sample(); else _=View(); }
            }
            if(sweep) Write($"probe-{site.InstanceId}-{before.Generation}.json",probe);
            Check(notifications.Count==count+1 && fields.KillEvents.Count==notifications.Count,
                $"Expected one field defeat for {site.Id} at tick {tick}, health={Seen()?.Health}");
            var (o,c,key,kill)=notifications[^1];
            Check(o==owner && c==actor && kill==fields.KillEvents[^1] && kill==View().RecentKills[^1] &&
                  kill.MonsterId==site.Id && kill.Generation==before.Generation && kill.TerritoryId==Zone &&
                  kill.BNpcNameId==Name && kill.Level==50 && key.EndsWith("-"+site.Id+"-"+before.Generation) &&
                  unique.Add(key),"Death identity "+site.Id);
            CheckDeath(fields,jobs,actor,tick,kill,site);
            history[site.InstanceId]=before.Generation;
            var afterXp=Progress();
            Check(afterXp.Level==50 && beforeXp.Level==50 && afterXp.Xp-beforeXp.Xp==expectedXp &&
                  before.MaxHealth==site.Template.MaxHealth && View().Companions.Count==3,
                  "Wrong field award, party size or actor health");
            bool refused=false;
            try {Command("territory-engage",new {targetId=site.Id});}
            catch(RuleException e) when(e.Code=="invalid-living-target"){refused=true;}
            Step(120);
            Check(refused && Progress()==afterXp && notifications.Count==count+1 &&
                  fields.KillEvents.Count==count+1 && View().RecentKills.Count==priorRecent+1,
                  "Repeated dead target credited");
            traces.Add(new {site=site.InstanceId,spawnId=site.Id,generation=kill.Generation,
                timeTicks=kill.Tick-start,killTick=kill.Tick,hp=before.MaxHealth,party=View().Companions.Count+1,actorXYZBefore=new[]{before.X,before.Y,before.Z},
                actorEntry=XYZ(near),repeated,refusedDeadTarget=refused,stableExperience=Progress()==afterXp,
                deathKey=key,runLevel=afterXp.RunLevel,jobLevel=afterXp.Level,jobExperience=afterXp.Xp});
            Console.WriteLine($"Defeat {kill.MonsterId} generation={kill.Generation} ticks={kill.Tick-start} duplicateRefused={refused}");
        }
        Check(unique.Count==15 && history.Count==14 && notifications.Count(n=>n.Event.MonsterId==sites[0].Id && n.Event.Generation==0)==1 &&
            notifications.Count(n=>n.Event.MonsterId==sites[0].Id && n.Event.Generation>0)==1,
            "14 sites and one new generation");
        var result=new {sites=history.Count,observed=notifications.Count,uniqueKeys=unique.Count,
            repeatedDeadTargetRejected=traces.Count,sameSiteNextGeneration=true,careerXpPerKill=expectedXp,
            careerXpTotal=Progress().Xp,confirmedOneShotDeaths=checkedDeaths};
        Write("defeats.json",new{result,traces});
        bool respawnChecked=false, replacementChecked=false;
        if (!sweep)
        {
            // Two extra ordinary defeats, reported separately. Keep the first claim across a natural
            // respawn and the second across a visit replacement, without consuming either first.
            var site=sites[0];
            var near=Approach(site.Home);
            void NewVisit()
            {
                fields.Leave(actor,"receipt-expiry",tick);
                fields.EnterAt(Profile().Career,Zone,near,0,tick);
                Command("territory-ready",new {});
                Step(2);
            }
            object ExtraFight(int generation)
            {
                var count=notifications.Count;
                Command("territory-engage",new{targetId=site.Id});
                for(int i=0;i<60*150 && count==notifications.Count;i++)
                {
                    Step(1);
                    if(i%300==0) _=View();
                }
                Check(notifications.Count==count+1 && notifications[^1].Event.MonsterId==site.Id &&
                    notifications[^1].Event.Generation==generation,"Expected real defeat for delayed claim");
                return HoldReceipt(fields,actor,tick,site);
            }
            NewVisit();
            var stale=ExtraFight(0);
            for(int i=0;i<site.RespawnSeconds*60+180 &&
                !View().Monsters.Any(m=>m.Id==site.Id && m.Generation==1 && m.Health>0);i+=15) Step(15);
            Check(View().Monsters.Any(m=>m.Id==site.Id && m.Generation==1 && m.Health>0),"Ambient actor respawned");
            Rejected(actor,stale,"Unclaimed receipt after the next generation");
            respawnChecked=true;
            var oldVisit=ExtraFight(1);
            NewVisit();
            Check(fields.Present(actor) && View().TerritoryId==Zone,"Same character, new 397 visit");
            Rejected(actor,oldVisit,"Unclaimed receipt from the replaced session");
            replacementChecked=true;
        }
        Check(receiptRaces==15 && SuccessfulClaims.Count==15,"Unique one-use receipt per live defeat");
        Write("receipts.json",new{races=receiptRaces,requestsPerRace=4,accepted=SuccessfulClaims.Count,
            rejectedInRaces=receiptRaces*3,replayRejected=receiptRaces,
            manualConstructionRejected=receiptRaces,swappedReferencesRejected=receiptRaces*2,
            wrongGenerationRejected=receiptRaces,extraDefeats=sweep?0:2,respawnChecked,replacementChecked});
        return result;
    }

    public static int Main(string[] args)
    {
        if(args.Length!=3 || args[2] is not ("sites" or "sweep")) return 2;
        sweep=args[2]=="sweep";
        Root=Path.GetFullPath(args[0]);
        Output=Path.GetFullPath(args[1]);
        var parent=Directory.GetParent(Output)!;
        if(!StringComparer.OrdinalIgnoreCase.Equals(parent.Parent?.FullName,Path.GetFullPath(Path.Combine(Root,"work/e27/suite/results"))) ||
            !parent.Name.StartsWith("supply-field-") || !Guid.TryParseExact(parent.Name["supply-field-".Length..],"N",out _) ||
            !Path.GetFileName(Output).StartsWith("run-") || !Guid.TryParseExact(Path.GetFileName(Output)[4..],"N",out _)) return 3;
        Mirror=Path.Combine(Output,"project");
        if(Directory.Exists(Mirror)) return 4;
        Json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        try
        {
            var (centre,radius)=CheckQuest();
            var data=Read<JsonElement>(Spawn);
            var group=data.GetProperty("ambient").EnumerateArray().Single(x=>S(x,"groupKey")==Key);
            Check(I(data.GetProperty("territory"),"territoryType")==Zone &&
                S(data,"status")!.Contains("runtime_ready=false") &&
                I(group.GetProperty("bnpcBase"),"value")==Base && I(group.GetProperty("bnpcName").GetProperty("id"),"value")==Name,
                "Candidate dataset validation");
            var maps=Stage();
            CheckSources(maps.Map(Zone)!,group);
            var jobs=JobData.LoadManifest(Path.Combine(Root,"data/jobs"));
            var kit=new EncounterSettings([Read<EncounterSet>("config/dungeons/totorak-study.json")],
                fieldRoutes:Read<EncounterSet[]>("config/travel/field-hunts.json"),
                questEquipment:jobs.NativeItems.Where(item=>item.Slot!=null).Select(item=>item.AsEquipment()));
            var travel=new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"),Read<RideBook>("config/travel/mounts.json"),
                Path.Combine(Mirror,"absent-legacy-navigation"),kit.FieldRoutes,FieldFlight.Load(Input("config/travel/flight.json")));
            using var runs=new RunService(jobs,Path.Combine(Output,"synthetic.json"),CombatCapabilities.Supports,saveMode:SaveMode.Deferred);
            // The public Places() cache is keyed by the standard static placement file, independent of candidate injection.
            Check(!File.Exists(Path.Combine(Root,Static+"spawns/spawns.json")) &&
                  !File.Exists(Path.Combine(Root,"data/original-client/spawns/397.json")),
                  "A standard spawn source is now available, re-evaluate the control");
            var control=new FieldWorlds(maps,runs,jobs,travel,kit.Equipment,kit.FieldRoutes);
            var withoutCandidate=control.Territories[Zone].Spawns.Count(x=>x.BNpcNameId==Name || x.BNpcBaseId==Base);
            Check(withoutCandidate==0 && !control.Places(Zone,Name),"Unexpected ambient source in control");
            var fields=new FieldWorlds(maps,runs,jobs,travel,kit.Equipment,kit.FieldRoutes,
                id=>id==Zone?FieldWorlds.ReviewedSupplyDataset(Root):null) {
                    NonceSource=sweep ? ()=>"8b7ba6ad8a40" : null };
            var (sites,summary)=Geometry(fields,group,centre,radius);
            Check(fields.Territories[Zone].Spawns.Count==14 && sites.All(x=>x.StatSource.Contains("observation_cluster (synthetic id)") &&
                !x.StatSource.Contains("legacy_layout_candidate")),"Only verified group and accurate provenance");
            var combat=Combat(fields,runs,kit,jobs,sites);
            Write("summary.json",new {status="verified-offline-only",quest=67121,mode=args[2],checks,sourceControls=controls.Count,withoutCandidate,summary,combat,
                limitations=new[]{"Synthetic actor and observation-cluster points, not native placements.",
                     "OF_HW_SUPPLY_397=1 and explicitly reviewed 397 dataset only. No live registration.",
                     "Checked local ground, not continuity between sites. Synthetic arrivals.",
                     "Ordinary field defeat events only. No quest progress, drop rate, trade or reward test."},sources});
            Console.WriteLine($"PASS {checks} checks");
            return 0;
        }
        catch(Exception e)
        {
            Write("failure.json",new{checks,error=e.ToString(),sources});
            Console.WriteLine(e.ToString());
            return 1;
        }
    }
}