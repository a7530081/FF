using System.Globalization;
using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;
using Death = Reimagined.Server.FieldWorlds.FieldDeath;

try
{
    CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
    const int Rival = 4295469, Large = 4295470, Small = 4295472, Bomb = 4295473;
    const int Arrival = 4295468, MovePoint = 4295504, Actor0 = 4312558, Keeper = 4259892;
    const string Owner = "offline-qb59", Actor = "geometry-probe";
    int checks = 0;
    void Need(bool passed, string message)
    {
        if (!passed) throw new InvalidDataException(message);
        ++checks;
    }

    var root = Path.GetFullPath(args.Single());
    var destination = new DirectoryInfo(Environment.CurrentDirectory);
    var bucket = destination.Parent!;
    Need(bucket.Parent!.FullName == Path.Combine(root, "work", "e27", "suite", "results") &&
        Guid.TryParseExact(destination.Name, "N", out _) && bucket.Name.StartsWith("qb59-geometry-",StringComparison.Ordinal) &&
        Guid.TryParseExact(bucket.Name["qb59-geometry-".Length..], "N", out _) &&
        !destination.Attributes.HasFlag(FileAttributes.ReparsePoint) && !bucket.Attributes.HasFlag(FileAttributes.ReparsePoint),
        "Run via check.ps1 in a fresh suite directory");
    void Trace(string message)
    {
        Console.WriteLine(message);
        File.AppendAllText(Path.Combine(destination.FullName,"geometry.txt"),message + Environment.NewLine);
    }
    var fixture = Path.Combine(destination.FullName, "synthetic-" + Guid.NewGuid().ToString("N"));
    Need(!Directory.Exists(fixture) && !File.Exists(fixture), "Fixture must be new");
    Directory.CreateDirectory(fixture);
    string Local(string name) => Path.Combine(root, name);
    JsonElement Read(string name)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Local(name)));
        return doc.RootElement.Clone();
    }
    static int I(JsonElement node, string name) => node.GetProperty(name).GetInt32();
    static string S(JsonElement node, string name) => node.GetProperty(name).GetString()!;
    static Vector3 Point(JsonElement node)
    {
        var a = node.GetProperty("position");
        return new(a[0].GetSingle(), a[1].GetSingle(), a[2].GetSingle());
    }
    static float Range(Vector3 a, Vector3 b) => new Vector2(a.X - b.X, a.Z - b.Z).Length();
    static string Key(StoryBattleEnemy actor) => "qb59." + actor.Param;
    static bool Near(Vector3 a, Vector3 b) => Vector3.Distance(a,b) <= .002f;

    const string Cache = "state/conversion-cache/territories/s1f2/";
    const string Q = "data/original-client/quest-battles/";
    var row = Read(Q + "59.json");
    var earlier = Read(Q + "e27-3/qb-59.json").GetProperty("territories").EnumerateArray().Single();
    var encounter = Read("data/original-client/encounters/e28-arr-qb/qb-59.json");
    var quest = Read("data/story/msq/quests/66347.json");
    var index = Read("data/territories/served-index.json").GetProperty("territories").GetProperty("s1f2");
    var marker = Read(Cache + "scene/markers.json");
    var markerFile = Local(Cache + "scene/markers.json");
    var cfc = earlier.GetProperty("cfc");
    Need(I(row,"questBattleId")==59 && I(row.GetProperty("quest"),"id")==66347 &&
        I(earlier,"territoryTypeId")==307 && I(earlier,"territoryIntendedUse")==9 &&
        I(earlier,"questBattleColumn")==59 && I(cfc,"id")==354 && I(cfc,"content")==59 &&
        I(cfc,"territoryType")==307 && I(cfc,"classJobLevelSync")==34 &&
        I(encounter.GetProperty("territory"),"territoryType")==307 && S(encounter.GetProperty("territory"),"bg")=="s1f2",
        "QB59 source identity");
    Need(I(index,"territoryId")==135 && S(index,"served")=="field" && I(index.GetProperty("siblingUses"),"307")==9 &&
        S(index,"bgPath") + "/level/s1f2" == S(earlier,"bg") && S(marker,"bg")=="bg/" + S(index,"bgPath") &&
        new[]{135,307}.All(id => marker.GetProperty("territoryTypes").EnumerateArray().Any(x => x.GetInt32()==id)) &&
        row.GetProperty("territory").GetProperty("territoryTypeIds")[0].GetInt32()==307 &&
        I(row.GetProperty("territory").GetProperty("survey"),"servedTerritoryId")==135, "shared background");
    var collision = TerritoryCollision.Load(Local(Cache+"collision/collision.rcol"),"s1f2");
    var geometry = new PcbCombatGeometry(collision, Vector3.Zero);
    // Read just s1f2, using the production marker parser. Its public test overload defaults
    // to town. Restore the served-index field kind without loading unrelated regions.
    var parsed = TerritoryCatalog.ReadMap(135,S(index,"city"),markerFile,collision);
    var host = new TerritoryMap { TerritoryId=parsed.TerritoryId, BgPath=parsed.BgPath, BgName=parsed.BgName,
        Kind=S(index,"served"), PlaceName=S(index,"placeName"), CityId=parsed.CityId, Collision=parsed.Collision,
        Exits=parsed.Exits, Pops=parsed.Pops };
    var maps = new TerritoryCatalog();
    ((IDictionary<int,TerritoryMap>)maps.FieldMaps).Add(host.TerritoryId,host);
    Need(ReferenceEquals(maps.QuestBattleHost(66347,59,307,135),host) && maps.Map(307)==null,
        "Expected a private variant, not an open-world 307 map");

    var expected = new Dictionary<int,(string Param,int Base,int Name)> {
        [Rival]=("INIT_POP_1_KAI_01",1769,2073), [Large]=("INIT_POP_1_ROC_01",1770,2074),
        [Small]=("INIT_POP_1_ROC_02",1771,2075), [Bomb]=("INIT_POP_2_BOM_01",1772,1385)
    };
    var actors = new Dictionary<int,StoryBattleEnemy>();
    var points = new Dictionary<int,Vector3>();
    var raw = new Dictionary<int,Vector3>();
    Vector3 Ground(int id, Vector3 position, bool enemy)
    {
        var feet = (enemy ? FieldTerritory.Stand(collision,position,1.5f,6f) : FieldTerritory.Stand(collision,position))
            ?? throw new InvalidDataException("No floor " + id);
        Need(collision.Mover.CanStandAt(feet) && geometry.CanStand(geometry.ToLocal(feet)) &&
            Range(position,feet)<.01f && MathF.Abs(feet.Y-position.Y)<1f, $"Ground mismatch {id} {position} -> {feet}");
        raw.Add(id,position);
        points.Add(id,feet);
        Trace($"GROUND {id}  xyz=({feet.X:F3}, {feet.Y:F3}, {feet.Z:F3})  dxz={Range(position,feet):F3}  dy={feet.Y-position.Y:+0.000;-0.000;0.000}");
        return feet;
    }
    foreach (var enemy in row.GetProperty("enemies").GetProperty("layout").EnumerateArray())
    {
        var id=I(enemy,"levelRow");
        var binding=expected[id];
        var group=encounter.GetProperty("ambient").EnumerateArray().Single(g=>I(g.GetProperty("points")[0],"instanceId")==id);
        var named=group.GetProperty("bnpcName");
        var point=group.GetProperty("points").EnumerateArray().Single();
        var candidate=enemy.GetProperty("nameCandidate");
        var name=S(named.GetProperty("tcName"),"value");
        Need(I(enemy,"territoryTypeId")==307 && I(enemy,"levelType")==9 && S(enemy,"param")==binding.Param &&
            S(point,"param")==binding.Param && I(enemy,"bnpcBaseId")==binding.Base &&
            I(group.GetProperty("bnpcBase"),"value")==binding.Base && I(named.GetProperty("id"),"value")==binding.Name &&
            I(candidate,"bnpcNameId")==binding.Name && S(candidate,"displayNameTC")==name && Near(Point(point),Point(enemy)),
            $"Placement mismatch {id}");
        var p = Point(enemy);
        Ground(id,p,true);
        actors.Add(id,new(binding.Param,id,binding.Base,binding.Name,name,"offline placement check",
            "e28-arr-qb/qb-59.json",1,false,p.X,p.Y,p.Z,enemy.GetProperty("yaw").GetDouble(),0,1));
    }
    Need(actors.Count==4 && actors.Values.Select(Key).Distinct().Count()==4 && encounter.GetProperty("ambient").GetArrayLength()==4,
        "Expected four distinct placements");
    var starts=earlier.GetProperty("startCandidates").EnumerateArray().ToDictionary(p=>I(p,"levelRow"));
    Need(starts.Count==2 && starts.Keys.ToHashSet().SetEquals([Arrival,MovePoint]) && starts.Values.All(x=>I(x,"levelType")==40)
        && row.GetProperty("adaptedProposal").GetProperty("start").ValueKind==JsonValueKind.Null, "Review starting point evidence");
    Ground(Arrival,Point(starts[Arrival]),false);
    var others=row.GetProperty("otherLayout").EnumerateArray().ToDictionary(x=>I(x,"levelRow"));
    Need(S(others[MovePoint],"param")=="POP_RANGE_ENEMY_MOVE_01" && Near(Point(others[MovePoint]),Point(starts[MovePoint])) &&
        S(others[Actor0],"param")=="LOC_POS_ACTOR0" && I(others[MovePoint],"territoryTypeId")==307 &&
        I(others[Actor0],"territoryTypeId")==307, "Other layout roles");
    var moveMarker=marker.GetProperty("markers").GetProperty("popRanges").EnumerateArray().Single(m=>I(m,"InstanceId")==MovePoint);
    Need(S(moveMarker,"layer")=="QB_GaiUsb004_001" && Near(Point(moveMarker),Point(others[MovePoint])) &&
        host.Pops.TryGetValue(MovePoint,out var pop) && Near(pop.Position,Point(others[MovePoint])), "Move point and layer");
    Ground(MovePoint,Point(others[MovePoint]),false);
    Ground(Actor0,Point(others[Actor0]),false);
    var giver=quest.GetProperty("objectives").GetProperty("todos")[0].GetProperty("levelDetails")[0];
    Need(I(giver,"levelId")==Keeper && I(giver,"territoryId")==135 && I(giver,"object")==1006265,"Launch identity");
    Ground(Keeper,Point(giver),false);
    Trace($"MAP QB59/307 host=135 bg={host.BgName} CFC=354, marker 4295468 present={host.Pops.ContainsKey(Arrival)}, 4295504=enemy move point");

    // Fresh synthetic actor only. No quest is offered or attached. The four placements
    // are simultaneous test targets, with an unreachable sentinel preventing settlement.
    var jobs=JobData.LoadManifest(Local("data/jobs"));
    using var runs=new RunService(jobs, Path.Combine(fixture,"probe.json"),CombatCapabilities.Supports, saveMode:SaveMode.Deferred)
        { OriginalKitRuns=true };
    var settings=new JsonSerializerOptions(JsonSerializerDefaults.Web);
    settings.Converters.Add(new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    var standard=Read("config/dungeons/totorak-study.json").Deserialize<EncounterSet>(settings)!;
    var equipment=new EncounterSettings([standard],
        questEquipment:jobs.NativeItems.Where(item=>item.Slot!=null).Select(item=>item.AsEquipment())).Equipment;
    var staff=equipment["starter.thm.staff"];
    Need(staff.SupportsJob("THM") && staff.SourceItemId==2055, "Check starter weapon");
    int serial=0;
    Operation Op()=>new("geometry-"+ ++serial, Owner,Actor);
    runs.CreateCharacter(Op(),"THM");
    runs.GrantCareerExperience(Op(),"THM",Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
    runs.GrantEquipment(Op(),staff.Id);
    runs.Equip(Op(),staff);
    var career=runs.SetAutoBattle(Op(),false).Career;
    var travel=new FieldTravel([],new RideBook([],0),fixture,[],FieldFlight.Load(Local("config/travel/flight.json")));
    var fields=new FieldWorlds(maps,runs,jobs,travel,equipment,[])
        {ClientLoadingHold=false, EngageSameGround=true, NonceSource=()=>"geometry-"+ ++serial};
    fields.LevelSync[307]=34;
    var start=raw[Arrival];
    var launch=points[Keeper];
    var home = new TownLocation(135,launch.X,launch.Y,launch.Z,0);
    var def = new StoryQuestBattle(66347,S(row.GetProperty("quest"),"name"),59,307,"e0062",host.BgName,
        0,0,2,null,30,"quest level","geometry fixture only",start.X,start.Y,start.Z,
        starts[Arrival].GetProperty("yaw").GetDouble(),"4295468 candidate only",
        [new StoryBattleWave(1,"test-only",actors.Values.Select(a=>a.Param).ToArray(),"no timing inference")],
        actors.Values.ToArray(),["NO_GEOMETRY_SETTLEMENT"],"disabled","test only","player-ko","test only",[],[],[],[],[]);
    Need(!def.Enemies.Any(a=>def.WinParams.Contains(a.Param)), "Geometry fixture must never settle");
    long tick=1;
    var notices=new List<(string Key,FieldKillView Kill)>();
    fields.KillListener=(owner,character,key,kill)=>{ if (owner==Owner && character==Actor) notices.Add((key,kill)); };
    fields.StartQuestBattleInstance(career,def,host,home,tick,false);
    var world=fields.WorldOf(Actor);
    Need(fields.TerritoryOf(Actor)==307 && fields.InQuestBattle(Actor) && Near(fields.Inspect(Actor).Feet,points[Arrival]),
        "Field session did not use the battle territory");
    var routes = fields.WaitQuestBattleRoutes(Actor,TimeSpan.FromSeconds(100));
    Need(routes.Missing.Count==0 && fields.QuestBattleIssues.Count==0, "Missing graph coverage for QB59");
    fields.Tick(++tick);
    Need(fields.QuestBattleEnemiesAlive(Actor)==4 && fields.QuestBattleOutcome(Actor)==null &&
        fields.EngageFailures.Count==0, "Expected exactly four active test placements");
    foreach(var (id,actor) in actors)
    {
        var key=Key(actor);
        Need(world.TryGetEnemy(key,out var at,out var hp,out var engaged) && hp>0 && engaged &&
            Near(geometry.ToWorld(at), points[id]) && fields.MonsterPosition(Actor,key) is { } feet && Near(feet,points[id]),
            "Actual SpawnWave placement " + id);
    }
    Trace($"SESSION zone=307 roster=4 graphMissing={routes.Missing.Count} publicField307={fields.Territories.ContainsKey(307)}");

    bool Visible(Vector3 from, Vector3 to) =>
        geometry.HasLineOfSight(geometry.ToLocal(from),geometry.ToLocal(to)) &&
        collision.World.HasLineOfSight(from + Vector3.UnitY * 1.6f, to + Vector3.UnitY * 1.4f);
    Vector3 Walk(Vector3 from,Vector3 to,out int steps)
    {
        var current=from;
        steps=0;
        while (Range(current,to)>.02f && steps<400)
        {
            var direction=Vector2.Normalize(new(to.X-current.X,to.Z-current.Z));
            var delta=direction*MathF.Min(.1f,Range(current,to));
            var move=geometry.Move(geometry.ToLocal(current),delta.X,delta.Y);
            if (!move.Moved || move.Blocked || move.Dropped) throw new InvalidDataException($"Walk interrupted {current} -> {to}");
            current=geometry.ToWorld(move.Position);
            ++steps;
        }
        Need(Range(current,to)<=.02f && MathF.Abs(current.Y-to.Y)<.15f && collision.Mover.CanStandAt(current),
            $"Walk failed {from} -> {to}, reached {current}");
        return current;
    }
    var connections = new List<(int From,int To)>();
    foreach(var id in actors.Keys)
    {
        connections.Add((Arrival,id));
        connections.Add((id,Arrival));
        connections.Add((MovePoint,id));
        connections.Add((Actor0,id));
    }
    connections.Add((Rival,Small));
    connections.Add((Rival,MovePoint));
    connections.Add((Bomb,Small));
    connections.Add((Bomb,Large));
    foreach (int id in new[]{MovePoint,Actor0}) fields.PrewarmWalk(Actor,points[id]);
    var regions=fields.Territories[135].Regions;
    regions.WaitIdle(TimeSpan.FromSeconds(100));
    Need(!regions.Building,"Pending terrain graph");
    int segments=0;
    foreach(var (from,to) in connections)
    {
        var a=points[from];
        var b=points[to];
        var path=new List<Vector3>();
        var sight=Visible(a,b);
        var direct=fields.DirectlyWalkable(Actor,a,b);
        var found=fields.FindWalkPath(Actor,a,b,path);
        var toward=fields.FindWalkPathToward(Actor,a,b,path);
        Trace($"ROUTE {from}->{to} planar={Range(a,b):F3} spatial={Vector3.Distance(a,b):F3} los={sight} direct={direct} A*={found} toward={toward}");
        Need(sight && direct && found && toward==PcbCombatGeometry.TowardResult.Full,$"Route {from}->{to}");
        _=Walk(a,b,out var steps);
        segments+=steps;
    }
    Need(!fields.DirectlyWalkable(Actor,points[Arrival],points[Arrival]+Vector3.UnitY*3),
        "Same horizontal position cannot hide a wrong floor");
    Trace($"ROUTES full={connections.Count} simulated steps={segments}");

    // Only the offline probe uses these roles. Runtime targeting would also require the
    // correct attempt and kill provenance. A player may never pick the nearest actor by default.
    int? Identify(StoryBattleEnemy actor, int territory)
    {
        if (territory!=307 || actor.LevelId<1 || actor.LevelId>int.MaxValue ||
            !actors.TryGetValue((int)actor.LevelId,out var bound) || actor!=bound) return null;
        return (int)actor.LevelId;
    }
    bool Eligible(StoryBattleEnemy actor,int territory,bool opponent) =>
        Identify(actor,territory)==(opponent ? Small : Large);
    foreach (var (id,actor) in actors)
    {
        Need(Eligible(actor,307,false)==(id==Large) && Eligible(actor,307,true)==(id==Small) &&
            !Eligible(actor,135,false) && !Eligible(actor,135,true), "Role routing "+id);
        foreach (var bad in new[]{actor with {LevelId=0},actor with {BNpcBaseId=0},
            actor with {BNpcNameId=0},actor with {Param="unknown"},actor with {X=actor.X+1}})
            Need(Identify(bad,307)==null,"Bad placement accepted "+id);
    }
    Need(actors.Keys.MinBy(id=>Range(points[Arrival],points[id]))==Rival,"Review nearest-target assumption");
    var melee=Bridge.RangeForJob(jobs,"GLA");
    var ranged=Bridge.RangeForJob(jobs,"THM");
    Need(melee.Melee && !ranged.Melee,"Check job ranges");
    // Match Bridge's stand-off arithmetic but restrict the candidate before testing
    // sight and distance. No client input, no automatic movement in a running game.
    (Vector3 End,int Steps) Approach(Vector3 from,StoryBattleEnemy? actor,bool close,bool enabled=true,
        bool casting=false,bool alive=true,bool manual=false,bool blocked=false)
    {
        if (actor is null || !Eligible(actor,307,false) || !enabled || !alive || manual || casting ||
            !Bridge.ApproachAllowed(10,blocked?11:10,Key(actor),Key(actor))) return (from,0);
        var target=points[(int)actor.LevelId];
        var rule=close ? melee : ranged;
        var distance=Range(from,target);
        if (distance<=rule.Reach && Visible(from,target)) return (from,0);
        if (!Visible(from,target) || distance<=rule.StandOff) return (from,0);
        var goal=target+(from-target)*(float)(rule.StandOff/distance);
        var snapped=FieldTerritory.Stand(collision,goal);
        if (snapped is not { } end || !fields.DirectlyWalkable(Actor,from,end) ||
            !fields.FindWalkPath(Actor,from,end,[])) return (from,0);
        var reached=Walk(from,end,out var steps);
        Need(Visible(reached,target) && Range(reached,target)<=rule.Reach,"Unusable approach");
        return (reached,steps);
    }
    var initial=points[Arrival];
    var large=actors[Large];
    var close=Approach(initial,large,true);
    var far=Approach(initial,large,false);
    Need(close.Steps>0 && Math.Abs(Range(close.End,points[Large])-melee.StandOff)<.03 &&
         far==(initial,0) && Approach(close.End,large,true)==(close.End,0), "Conditional movement threshold");
    var holds=new[]{Approach(initial,null,true),Approach(initial,actors[Rival],true),
        Approach(initial,actors[Small],true),Approach(initial,actors[Bomb],true),
        Approach(initial,large,true,enabled:false),Approach(initial,large,true,casting:true),
        Approach(initial,large,true,alive:false),Approach(initial,large,true,manual:true),
        Approach(initial,large,true,blocked:true)};
    Need(holds.All(x=>x==(initial,0)), "Movement without a valid intent");
    Trace($"APPROACH nearest={Rival} selected={Large} GLA steps={close.Steps} stop={Range(close.End,points[Large]):F3} THM steps={far.Steps} stopped cases={holds.Length}");

    // Exercise the actual Kill -> DefeatWindow -> TakeDefeats path. Remove the three
    // non-target actors with the server's retreat check so a single-target action is unambiguous.
    var targetId=Key(large);
    foreach (var id in new[]{Rival,Small,Bomb})
    {
        string key=Key(actors[id]);
        fields.RetreatForCheck(Actor,key,++tick);
        Need(fields.MonsterState_(Actor,key)=="Dead" && fields.TakeDefeats(Actor,world,tick).Length==0 &&
             notices.Count==0 && !world.SetTarget(Actor,key).Accepted, "Retreat is not a death receipt " + id);
    }
    Need(fields.QuestBattleEnemiesAlive(Actor)==1 && !world.SetTarget(Actor,"m307."+Large).Accepted &&
        world.SetTarget(Actor,targetId).Accepted,"Expected a live runtime id, not a proposal's ambient id");
    world.SetAutoCast(Actor,true);
    var eventStart=world.LastEventSequence;
    float drift=0;
    for(int n=0;n<CombatWorld.TicksPerSecond*58 && notices.Count==0 && fields.QuestBattleOutcome(Actor)==null;n++)
    {
        fields.Tick(++tick);
        if (n%600==0 && world.TryGetEnemy(targetId,out _,out var hp,out _)) Trace($"FIGHT field tick={tick} target hp={hp}");
        if (fields.MonsterPosition(Actor,targetId) is {} p) drift=MathF.Max(drift,Range(p,points[Large]));
    }
    var events=new List<CombatEvent>();
    world.EventsSince(eventStart,events);
    Trace($"COMBAT notices={notices.Count} drift={drift:F3} tick={tick} status={fields.QuestBattleOutcome(Actor)??"running"}");
    Need(notices.Count==1 && fields.QuestBattleOutcome(Actor)==null,"Synthetic fight did not yield exactly one defeat");
    var finalHit=events.Single(e=>e.Kind=="enemy-defeated");
    Need(finalHit.ActorId==Actor && finalHit.TargetId==targetId && finalHit.Tick==world.Tick &&
        events.Any(e=>e.Kind=="damage" && e.Amount>0 && e.ActorId==Actor && e.TargetId==targetId &&
            e.Sequence<finalHit.Sequence && e.Tick==finalHit.Tick && e.AbilityId==finalHit.AbilityId && e.InstanceId==finalHit.InstanceId),
        "No matching combat death and positive final hit");
    Trace($"HIT kind={finalHit.Kind} target={finalHit.TargetId} ability={finalHit.AbilityId} worldTick={world.Tick} fieldTick={tick}");
    Need(fields.TakeDefeats("wrong",world,tick).Length==0 &&
         fields.TakeDefeats(Actor,new CombatWorld(jobs),tick).Length==0 &&
         fields.TakeDefeats(Actor,world,tick-1).Length==0, "Mismatched actor, world or earlier time consumed a defeat");
    var death=fields.TakeDefeats(Actor,world,tick).Single();
    var (kill,spawn)=death;
    Need(ReferenceEquals(kill,notices.Single().Kill) && notices.Single().Key.EndsWith("-"+targetId+"-"+kill.Generation,StringComparison.Ordinal)
        && kill.Tick==tick && kill.Generation==0 && fields.TakeDefeats(Actor,world,tick).Length==0 &&
        fields.QuestBattleEnemiesAlive(Actor)==0 && !world.SetTarget(Actor,targetId).Accepted, "Death delivery mismatch");
    bool IsTarget(Death seen,int wanted)
    {
        var (k,s)=seen;
        return actors.TryGetValue(wanted,out var actor) && ReferenceEquals(s,fields.DefeatedSpawn(Actor,k.MonsterId))
            && ReferenceEquals(k,notices.Single().Kill) && k.TerritoryId==307 && k.Generation==0 && k.Tick==tick
            && s.GroupId=="quest-battle.59" && s.InstanceId==wanted && k.MonsterId==s.Id && s.Id==Key(actor)
            && s.BNpcNameId==actor.BNpcNameId && k.BNpcNameId==actor.BNpcNameId && s.BNpcBaseId==actor.BNpcBaseId
            && s.Name==actor.DisplayName && Near(s.Home,points[wanted]);
    }
    Need(IsTarget(death,Large) && !IsTarget(death,Small) && !IsTarget(death,Rival) && !IsTarget(death,Bomb),
        "Death did not match the race placement");
    Need(!IsTarget(new(kill with {TerritoryId=135},spawn),Large) && !IsTarget(new(kill with {Generation=1},spawn),Large)
        && !IsTarget(new(kill,spawn with {InstanceId=Small}),Large) && !IsTarget(new(kill,spawn with {BNpcBaseId=1771}),Large)
        && !IsTarget(new(kill,spawn with {Id="m307."+Large}),Large), "Modified death accepted");
    Need(!FieldWorlds.TryTakeExpansionDeath(Actor,death,out _), "Unrelated expansion claim");
    Trace($"DEATH key={kill.MonsterId} placement={spawn.InstanceId} base={spawn.BNpcBaseId} name={kill.BNpcNameId} zone={kill.TerritoryId} generation={kill.Generation} retreats=3 duplicates=0");
    fields.AbandonQuestBattle(Actor,++tick);
    Need(fields.QuestBattleOutcome(Actor)=="abandoned" && fields.TakeFinishedQuestBattles(tick).Single().Outcome=="abandoned",
        "No quest settlement is allowed");
    fields.Leave(Actor,"geometry-finished",tick,home);
    Need(!fields.Present(Actor) && fields.TakeDefeats(Actor,world,tick).Length==0 &&
        runs.GetCharacter(Owner,Actor).Career.ActiveRunId==null,"Isolated session cleanup");
    // A new private attempt uses the same static terrain without generic pursuit.
    // Verify movement through the server's actual input and tick path, not a teleport.
    var next=runs.GetCharacter(Owner,Actor).Career;
    fields.StartQuestBattleInstance(next,def with { Waves=[], Enemies=[] },host,home,++tick,false);
    var second=fields.WorldOf(Actor);
    Need(!ReferenceEquals(second,world) && !IsTarget(death,Large) && fields.TakeDefeats(Actor,world,tick).Length==0 &&
         fields.TakeDefeats(Actor,second,tick).Length==0, "Old defeat leaked into a new attempt");
    var visitor=runs.GetCharacter(Owner,Actor).Career;
    void Input(float x,float z)
    {
        if(!fields.Command(visitor,Op(),"territory-move",JsonSerializer.SerializeToElement(new{x,z}),tick,out _))
            throw new InvalidDataException("No server movement handler");
        fields.Tick(++tick);
    }
    Vector3 Feet()=>fields.Inspect(Actor).Feet;
    Input(0,0);
    Need(Near(Feet(),initial), "Zero-input movement");
    int walked=0;
    while (Range(Feet(),close.End)>.08f && walked<200)
    {
        var p=Feet();
        var delta=Vector2.Normalize(new(close.End.X-p.X,close.End.Z-p.Z));
        Input(delta.X,delta.Y);
        if (Range(Feet(),close.End)>=Range(p,close.End)) throw new InvalidDataException("No forward progress");
        walked++;
    }
    var arrived=Feet();
    Input(0,0);
    Need(walked>0 && walked<200 && Near(Feet(),arrived) && Range(arrived,close.End)<.08f &&
        MathF.Abs(arrived.Y-close.End.Y)<.15f && Visible(arrived,points[Large]) &&
        Math.Abs(Range(arrived,points[Large])-melee.StandOff)<.08 &&
        fields.QuestBattleOutcome(Actor)==null && notices.Count==1,"Static marker walk");
    Trace($"FIELD WALK ticks={walked} stop={Range(arrived,points[Large]):F3} held=true, old receipt rejected");
    fields.AbandonQuestBattle(Actor,++tick);
    fields.Leave(Actor,"geometry-finished",tick,home);
    Need(!fields.Present(Actor) && runs.GetCharacter(Owner,Actor).Career.ActiveRunId==null,"Final fixture cleanup");
    Trace($"PASS QB59 check count={checks} geometry and target identity only, no win or quest advancement.");

    return 0;
}
catch(Exception error)
{
    Console.Error.WriteLine(error);
    return 1;
}
