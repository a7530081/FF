using System.Globalization;
using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
    const int Rival = 4295469, Large = 4295470, Small = 4295472, Bomb = 4295473;
    const int Arrival = 4295468, MovePoint = 4295504, Keeper = 4259892;
    const string Owner = "offline-qb59", Actor = "immobile-probe";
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
        Guid.TryParseExact(destination.Name, "N", out _) && bucket.Name.StartsWith("qb59-immobile-",StringComparison.Ordinal) &&
        Guid.TryParseExact(bucket.Name["qb59-immobile-".Length..], "N", out _) &&
        !destination.Attributes.HasFlag(FileAttributes.ReparsePoint) && !bucket.Attributes.HasFlag(FileAttributes.ReparsePoint),
        "Run via check.ps1 in a fresh suite directory");
    void Trace(string message)
    {
        Console.WriteLine(message);
        File.AppendAllText(Path.Combine(destination.FullName,"immobile.txt"),message + Environment.NewLine);
    }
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
    var giver=quest.GetProperty("objectives").GetProperty("todos")[0].GetProperty("levelDetails")[0];
    Need(I(giver,"levelId")==Keeper && I(giver,"territoryId")==135 && I(giver,"object")==1006265,"Launch identity");
    Ground(Keeper,Point(giver),false);
    var jobs=JobData.LoadManifest(Local("data/jobs"));
    var settings=new JsonSerializerOptions(JsonSerializerDefaults.Web);
    settings.Converters.Add(new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    var standard=Read("config/dungeons/totorak-study.json").Deserialize<EncounterSet>(settings)!;
    var equipment=new EncounterSettings([standard],
        questEquipment:jobs.NativeItems.Where(item=>item.Slot!=null).Select(item=>item.AsEquipment())).Equipment;
    var staff=equipment["starter.thm.staff"];
    Need(staff.SupportsJob("THM") && staff.SourceItemId==2055, "Check starter weapon");
    var start=raw[Arrival];
    var launch=points[Keeper];
    var home = new TownLocation(135,launch.X,launch.Y,launch.Z,0);
    var def = new StoryQuestBattle(66347,S(row.GetProperty("quest"),"name"),59,307,"e0062",host.BgName,
        0,0,2,null,30,"quest level","geometry fixture only",start.X,start.Y,start.Z,
        starts[Arrival].GetProperty("yaw").GetDouble(),"4295468 candidate only",
        [new StoryBattleWave(1,"test-only",actors.Values.Select(a=>a.Param).ToArray(),"no timing inference")],
        actors.Values.ToArray(),["NO_GEOMETRY_SETTLEMENT"],"disabled","test only","player-ko","test only",[],[],[],[],[]);
    Need(!def.Enemies.Any(a=>def.WinParams.Contains(a.Param)), "Geometry fixture must never settle");

    var large = actors[Large];
    var target = Key(large);
    var roles = new FieldWorlds.StationaryRoles([(def,large,true)]);
    var control = new EnemyDefinition(target,"probe",default, FieldMonsterRules.Health(def.Level),
        PursuitSpeed: FieldMonsterRules.ChaseSpeed);
    foreach (var changed in new[] { def with { QuestId=1 }, def with { QuestBattleId=1 }, def with { TerritoryTypeId=135 } })
        Need(ReferenceEquals(control,roles.Apply(true,changed,large,control)), "Other battle changed");
    Need(ReferenceEquals(control, roles.Apply(false,def,large,control)), "Non-instance changed");
    foreach (var changed in new[] { large with { Param="unrelated" }, large with { LevelId=1 }, large with { BNpcBaseId=1 },
        large with { BNpcNameId=1 }, large with { X=large.X+1 }, actors[Rival], actors[Small], actors[Bomb] })
        Need(ReferenceEquals(control, roles.Apply(true,def,changed,control)), "Unexpected placement affected");
    void Reject(Action action)
    {
        try { action(); } catch (ArgumentException) { checks++; return; }
        throw new InvalidDataException("Unsafe role registration");
    }
    Reject(() => new FieldWorlds.StationaryRoles([(def,large,true),(def,large,false)]));
    Reject(() => new FieldWorlds.StationaryRoles([]));
    Reject(() => new FieldWorlds.StationaryRoles([(def with { WinParams=[] },large,true)]));
    Reject(() => new FieldWorlds.StationaryRoles([(def with { Enemies=[..def.Enemies,large] },large,true)]));
    Reject(() => new FieldWorlds.StationaryRoles([(def with { Waves=[..def.Waves,new(1,"duplicate",[],"")] },large,true)]));
    Reject(() => new FieldWorlds.StationaryRoles([(def with { Waves=[] },large,true)]));
    Reject(() => roles.Validate(def with { WinParams=[] }));
    Reject(() => roles.Validate(def with { Enemies=def.Enemies.Where(a=>a!=large).ToArray() }));
    Reject(() => roles.Validate(def with { QuestId=1 }));
    Reject(() => roles.Validate(def with { TerritoryTypeId=1 }));
    Reject(() => roles.Validate(def with { QuestBattleId=1 }));
    var mixed=new FieldWorlds.StationaryRoles([(def,large,true),(def with { QuestId=1 },actors[Small],true)]);
    Reject(() => mixed.Validate(def));
    var multi=new FieldWorlds.StationaryRoles([(def,large,true),(def,actors[Small],false)]);
    multi.Validate(def);
    Need(multi.Apply(true,def,large,control).Targetable && !multi.Apply(true,def,actors[Small],control).Targetable &&
        ReferenceEquals(control,multi.Apply(true,def,actors[Bomb],control)),"Multiple roles not isolated");
    Reject(() => new FieldWorlds.StationaryRoles([(def with { WinParams=[large.Param] },large,false)]));
    Reject(() => new FieldWorlds.StationaryRoles([(def with { Waves=[..def.Waves, new(2,"later",[],"")] },large,false)]));
    var passive=roles.Apply(true,def,large,control);
    Need(passive.MaxHealth==control.MaxHealth && passive.Targetable && passive.PursuitSpeed==0 &&
        passive.Attacks is { Count: 0 } && passive.ExperienceReward==0, "Passive template");
    Trace("PASS isolation, duplicate placement, blocking scenic role, existing HP and empty attacks");
    (int Hp,float Drift,int Hits) Replay(string mode, FieldWorlds.StationaryRoles? stationary)
    {
        bool scenic=mode=="scenic";
        var fixture = Path.Combine(destination.FullName, "synthetic-" + Guid.NewGuid().ToString("N"));
        Need(!Directory.Exists(fixture) && !File.Exists(fixture), "Fixture must be new");
        Directory.CreateDirectory(fixture);
        using var runs=new RunService(jobs, Path.Combine(fixture,"probe.json"),CombatCapabilities.Supports, saveMode:SaveMode.Deferred)
            { OriginalKitRuns=true };
        int serial=0;
        Operation Op()=>new("immobile-"+ ++serial, Owner,Actor);
        runs.CreateCharacter(Op(),"THM");
        runs.GrantCareerExperience(Op(),"THM",Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
        runs.GrantEquipment(Op(),staff.Id);
        runs.Equip(Op(),staff);
        var career=runs.SetAutoBattle(Op(),false).Career;
        var travel=new FieldTravel([],new RideBook([],0),fixture,[],FieldFlight.Load(Local("config/travel/flight.json")));
        var fields=new FieldWorlds(maps,runs,jobs,travel,equipment,[])
            { ClientLoadingHold=false, EngageSameGround=true, NonceSource=()=>"immobile-"+ ++serial};
        fields.LevelSync[307]=34;
        long tick=1;
        var notices=new List<(string Key,FieldKillView Kill)>();
        fields.KillListener=(owner,character,key,kill)=>{ if (owner==Owner && character==Actor) notices.Add((key,kill)); };
        if (stationary is null)
            fields.StartQuestBattleInstance(career,def,host,home,tick,false);
        else
        {
            var revision=runs.Revision;
            Reject(() => fields.StartQuestBattleWithStationaryObjectives(career,def with { WinParams=[] },host,home,tick,false,stationary));
            Reject(() => fields.StartQuestBattleWithStationaryObjectives(career,def with { TerritoryTypeId=135 },host,home,tick,false,stationary));
            Need(!fields.Present(Actor) && runs.Revision==revision && runs.GetCharacter(Owner,Actor).Career.ActiveRunId==null,
                "Rejected role created a session");
            var enemies = def.Enemies.ToList();
            var wave = def.Waves[0].Members.ToList();
            var result = def.WinParams.ToList();
            var local = def with { Enemies=enemies, Waves=[def.Waves[0] with { Members=wave }], WinParams=result };
            fields.StartQuestBattleWithStationaryObjectives(career,local,host,home,tick,false,stationary);
            // Release the caller's scratch lists before spawn. This must not remove the target
            // or turn an empty set of win conditions into an unearned clear.
            enemies.Clear();
            wave.Clear();
            result.Clear();
        }
        var world=fields.WorldOf(Actor);
        Need(fields.TerritoryOf(Actor)==307 && fields.InQuestBattle(Actor) && Near(fields.Inspect(Actor).Feet,points[Arrival]),
            "Field session did not use the battle territory");
        var routes = fields.WaitQuestBattleRoutes(Actor,TimeSpan.FromSeconds(100));
        Need(routes.Missing.Count==0 && fields.QuestBattleIssues.Count==0, "Missing graph coverage for QB59");
        fields.Tick(++tick);
        Need(fields.QuestBattleEnemiesAlive(Actor)==4 && fields.QuestBattleOutcome(Actor)==null &&
            fields.EngageFailures.Count==0, "Expected exactly four active test placements");

        foreach (var id in new[] {Rival,Small,Bomb})
        {
            var key=Key(actors[id]);
            Need(world.TryGetEnemy(key,out _,out var hp,out var engaged) && hp>0 && engaged &&
                world.EnemyTarget(key)==Actor && world.SetTarget(Actor,key).Accepted,"Untouched ordinary slot "+id);
            fields.RetreatForCheck(Actor,key,++tick);
        }
        Need(fields.QuestBattleEnemiesAlive(Actor)==1 && notices.Count==0 &&
            fields.TakeDefeats(Actor,world,tick).Length==0,"Control cleanup");
        int initialHp=0;
        if (scenic)
        {
            Need(!world.TryGetEnemy(target,out _,out _,out _) && !world.SetTarget(Actor,target).Accepted &&
                fields.MonsterState_(Actor,target)=="StaticCover", "Scenic combat slot");
            bool rejected = false;
            try { fields.Command(career,Op(),"territory-target",JsonSerializer.SerializeToElement(new {targetId=target}),tick,out _); }
            catch (RuleException e) when (e.Code=="invalid-living-target") { rejected=true; }
            Need(rejected,"Scenic field target accepted");
        }
        else
        {
            Need(world.TryGetEnemy(target,out _,out initialHp,out var engaged) && initialHp>0 && engaged &&
                world.SetTarget(Actor,target).Accepted, "Target not available");
            Need(fields.Command(career,Op(),"territory-target",JsonSerializer.SerializeToElement(new {targetId=target}),tick,out _),
                "Field targeting");
        }
        var seq=world.LastEventSequence;
        float drift=0;
        var seenMoving=false;
        for (int step=0;step<CombatWorld.TicksPerSecond*58 && notices.Count==0;step++)
        {
            if(step==CombatWorld.TicksPerSecond*6) world.SetAutoCast(Actor,true);
            fields.Tick(++tick);
            if (fields.MonsterPosition(Actor,target) is {} at)
            {
                drift=MathF.Max(drift,Range(at,points[Large]));
                if (stationary!=null && !Near(at,points[Large])) seenMoving=true;
            }
            if (stationary!=null && world.EnemyTarget(target)!=null) throw new InvalidDataException("Passive threat");
            if (fields.QuestBattleOutcome(Actor)!=null) throw new InvalidDataException("Unexpected settlement");
            if (scenic && step>=CombatWorld.TicksPerSecond*12) break;
        }
        var events=new List<CombatEvent>();
        world.EventsSince(seq,events);
        var outgoing=events.Count(e=>e.ActorId==target && e.TargetId==Actor && e.Kind=="enemy-hit" && e.Amount>0);
        Trace($"{mode} row={Large} drift={drift:F3} outgoingHits={outgoing} deaths={notices.Count} tick={tick}");
        if(stationary!=null) Need(!seenMoving && outgoing==0 && !events.Any(e=>e.ActorId==target &&
            e.Kind is "enemy-hit" or "enemy-attack-resolved" or "enemy-telegraph"), "Stationary object moved or struck");
        else Need(drift>1 && outgoing>0,"Ordinary enemy control did not pursue and hit");
        if(scenic)
        {
            Need(fields.MonsterPosition(Actor,target) is {} feet && Near(feet,points[Large]) &&
                fields.MonsterState_(Actor,target)=="StaticCover" && !world.SetTarget(Actor,target).Accepted &&
                notices.Count==0 && fields.TakeDefeats(Actor,world,tick).Length==0,"Scenic object received combat");
        }
        else
        {
            Need(events.Any(e=>e.ActorId==Actor && e.TargetId==target && e.Amount>0 && e.Kind=="damage") &&
                events.Single(e=>e.Kind=="enemy-defeated").TargetId==target && notices.Count==1,"No player defeat");
            var (kill,spawn)=fields.TakeDefeats(Actor,world,tick).Single();
            Need(kill.MonsterId==target && kill.Tick==tick && kill.TerritoryId==307 && spawn.InstanceId==Large &&
                spawn.Template.MaxHealth==initialHp && fields.TakeDefeats(Actor,world,tick).Length==0 &&
                !world.SetTarget(Actor,target).Accepted,"Bad defeat delivery");
        }
        fields.AbandonQuestBattle(Actor,++tick);
        fields.Leave(Actor,"immobile-finished",tick,home);
        Need(!fields.Present(Actor) && runs.GetCharacter(Owner,Actor).Career.ActiveRunId==null, "Synthetic cleanup");
        if(stationary!=null)
        {
            // A replay on the same map and world must not inherit the previous session's role.
            fields.StartQuestBattleInstance(runs.GetCharacter(Owner,Actor).Career,def,host,home,++tick,false);
            fields.Tick(++tick);
            var next=fields.WorldOf(Actor);
            Need(!ReferenceEquals(next,world) && next.TryGetEnemy(target,out _,out var hp,out var engaged) &&
                hp>0 && engaged && next.EnemyTarget(target)==Actor && next.SetTarget(Actor,target).Accepted &&
                fields.QuestBattleOutcome(Actor)==null,"Stationary role leaked into ordinary replay");
            fields.AbandonQuestBattle(Actor,++tick);
            fields.Leave(Actor,"immobile-replay-finished",tick,home);
            Need(!fields.Present(Actor) && runs.GetCharacter(Owner,Actor).Career.ActiveRunId==null,"Replay cleanup");
        }
        return (initialHp,drift,outgoing);
    }
    var ordinary=Replay("ordinary",null);
    var stationary=Replay("targetable",roles);
    Need(ordinary.Hp==stationary.Hp, "HP changed");
    Replay("scenic",new([(def,large,false)]));
    Trace($"PASS {checks} offline checks, unchanged HP. No race or quest outcome enabled.");
    return 0;
}
catch(Exception error)
{
    Console.Error.WriteLine(error);
    return 1;
}
