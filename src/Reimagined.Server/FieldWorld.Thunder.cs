using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // This opt-in local rule uses a verified body, native action rows and the 5010000
    // contract. The original director, HP, cadence and encounter phases remain OPEN.
    internal sealed record ThunderPlan(FieldTerritory Field, DutyTargetObservation Target, DutyQuestResults Results);

    internal static ThunderPlan PrepareThunder(TerritoryCatalog maps, string project)
    {
        var data=Path.Combine(project,"data/original-client");
        var duties=Path.Combine(data,"duties");
        var duty=DutyCatalog.Load(duties,false,thunderCombat:true).Duties[77];
        var target=duty.ThunderCombat ?? throw new InvalidDataException("Missing CFC 77 target");
        var results=new DutyQuestResults(Path.Combine(duties,"result-contracts"),multiQuest:false);
        if (!results.HasOfflineRoute(69421,77,374,5,8))
            throw new InvalidDataException("CFC 77 result contract changed");
        foreach (var file in new[]{"374.json","374.hp.json","encounters/374.json","encounters/374.hp.json"})
            if (File.Exists(Path.Combine(data,"spawns",file)))
                throw new InvalidDataException("CFC 77 has a competing spawn source");

        var hp=FieldMonsterHpV3.For(project) ?? throw new InvalidDataException("Missing HP table");
        var source=Path.Combine(data,"encounters/e28-arr-d4/77.json");
        var (name,attacks)=ThunderActions(source);
        if (!maps.RegisterInstance(374,"f1fb",duty.Name) ||
            maps.Map(374) is not {Kind:"instance",BgName:"f1fb",TerritoryId:374} map)
            throw new InvalidDataException("Missing 374/f1fb instance terrain");
        using var scene=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,TerritoryCatalog.ExpansionCache,"f1fb/scene/markers.json")));
        var objects=scene.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray().ToArray();
        Vector3 Floor(Vector3 near) =>
            FieldTerritory.Stand(map.Collision,near) is {} ground && Vector3.Distance(ground,near)<1
            ? ground : throw new InvalidDataException("CFC 77 floor mismatch");
        void Marker(long placement,int baseId,double[] expected)
        {
            var obj=objects.Single(o=>o.GetProperty("InstanceId").GetInt64()==placement);
            var xyz=obj.GetProperty("position").EnumerateArray().Select(v=>v.GetSingle()).ToArray();
            if (obj.GetProperty("nativeData").GetProperty("ParentData").GetProperty("BaseId").GetInt32()!=baseId ||
                xyz.Length!=3 || !xyz.Zip(expected).All(p=>Math.Abs(p.First-p.Second)<.001))
                throw new InvalidDataException($"CFC 77 marker {placement} mismatch");
            _=Floor(new(xyz[0],xyz[1],xyz[2]));
        }
        Marker(4712006,2000182,duty.Entrance!);
        Marker(4712009,2000139,duty.Exit!);
        var home=Floor(new(target.X,target.Y,target.Z));
        // Local estimate. CFC 60's same-level eight-person observation (not this actor)
        // is 349333. Round to the closest full multiple of the level-50 baseline here;
        // never use the layout rank as an HP multiplier or change the ordinary HP bands.
        const int reference=349333;
        if (hp.BaseObserved(50)!=2589 || hp.Health(50)!=2590) throw new InvalidDataException("CFC 77 HP baseline changed");
        var band=(int)Math.Round(reference/(double)hp.BaseObserved(50));
        var max=hp.Health(50,band);
        var evidence=$"CFC 77 local trial; 4712010/2987/2832; estimated HP {FieldMonsterHpV3.Rule} x{band} = {max} from CFC 60; adapted timing and damage";
        const string id="m374.4712010";
        var enemy=new EnemyDefinition(id,name,new CombatPoint(home.X,home.Z,home.Y),max,true,
            FieldMonsterRules.RunExperience,"",attacks,evidence,PursuitSpeed:0,MeleeReach:5,Level:50);
        var spawn=new FieldSpawn(id,target.Placement,"LVD_bnpc_01",target.NameId,name,target.BaseId,50,
            home,0,"vision",10,0,50,3600,0,null,1,1,enemy,evidence);
        var terrain=FieldTerritory.Load(map,project,[],readSpawns:false);
        if (terrain.Spawns.Count!=0) throw new InvalidDataException("Unexpected 374 actors");
        var spawns=Environment.GetEnvironmentVariable("OF_THUNDER_PHASES")=="1"
            ? WithArbiters(spawn,Path.Combine(duties,"cfc-77.json"),source,hp,Floor) : [spawn];
        var field=new FieldTerritory
        {
            Map=map, Spawns=spawns, MusicRanges=terrain.MusicRanges, BaseSituation=terrain.BaseSituation,
            Regions=terrain.Regions, GroundedPops=terrain.GroundedPops,
            Grid=Enumerable.Range(0,spawns.Length).GroupBy(i=>FieldTerritory.Cell(spawns[i].Home)).ToDictionary(g=>g.Key,g=>g.ToArray())
        };
        return new(field,target,results);
    }

    private static (string Name,EnemyAttackDefinition[] Actions) ThunderActions(string path)
    {
        static int I(JsonElement e,string k)=>e.GetProperty(k).GetInt32();
        static double D(JsonElement e,string k)=>e.GetProperty(k).GetDouble();
        static string? S(JsonElement e,string k)=>e.GetProperty(k).GetString();
        static bool One(JsonElement e,string k,int id)=>e.GetProperty(k).EnumerateArray().Select(v=>v.GetInt32()).SequenceEqual([id]);
        using var doc=JsonDocument.Parse(File.ReadAllBytes(path));
        var row=doc.RootElement;
        var duty=row.GetProperty("duty");
        var clear=row.GetProperty("clear");
        var boss=row.GetProperty("bosses").EnumerateArray().Single();
        var body=boss.GetProperty("creditBases").EnumerateArray().Single();
        var win=boss.GetProperty("winCondition");
        var fallback=boss.GetProperty("fallback");
        var schedule=fallback.GetProperty("bodies").EnumerateArray().Single();
        var entries=schedule.GetProperty("entries").EnumerateArray().ToArray();
        var hp=boss.GetProperty("hp").GetProperty("fallback");
        if (row.GetProperty("registered").GetBoolean() || row.GetProperty("enabled").GetBoolean() ||
            I(duty,"cfc")!=77 || I(duty,"territoryType")!=374 || I(duty,"totalPlayers")!=8 ||
            I(duty,"levelRequired")!=50 || I(duty,"levelSync")!=50 || I(duty,"timeLimitMin")!=60 ||
            I(duty.GetProperty("unlock").GetProperty("msqQuest"),"id")!=69421 ||
            I(clear,"quest")!=69421 || !One(clear,"sequence",5) || S(clear,"trigger")!="OPEN" ||
            clear.GetProperty("finalDeathBinding").ValueKind!=JsonValueKind.Null ||
            S(boss,"role")!="final" || I(boss,"bnpcNameId")!=2832 || S(boss,"tcName") is not {Length:>0} name ||
            I(body,"bnpcBase")!=2987 || I(body,"modelChara")!=345 || I(body,"rank")!=2 ||
            I(hp,"level")!=50 || I(hp,"baseObserved")!=2589 ||
            boss.GetProperty("hp").GetProperty("recordedMaxHp").ValueKind!=JsonValueKind.Null ||
            S(win,"kind")!="boss-death" || I(win,"bnpcNameId")!=2832 || !One(win,"creditBases",2987) || S(win,"evidence")!="OPEN" ||
            I(schedule,"bnpcBase")!=2987 || S(schedule,"module")!="T16RamuhH" || !One(schedule,"autoAttackActionIds",2446) ||
            D(fallback,"firstUseSec")!=8 || D(fallback,"spacingSec")!=8 || entries.Length<2)
            throw new InvalidDataException("CFC 77 encounter changed");

        EnemyAttackDefinition Action(int index,int id,int type,int radius,int cast,double damage)
        {
            bool auto=index<0, player=type==2;
            var action=boss.GetProperty("abilities").EnumerateArray().Single(v=>I(v,"actionId")==id);
            var tc=action.GetProperty("tc");
            var kind=player ? "player" : "self";
            bool Shape(JsonElement v) => S(v,"module")=="T16RamuhH" && S(v,"caster")=="Boss" &&
                S(v,"targetKind")==kind && S(v.GetProperty("shape"),"kind")=="circle" && D(v.GetProperty("shape"),"radius")==radius;
            if (!Shape(action) || !One(action,"casterOids",2987) || !action.GetProperty("casterIsBoss").GetBoolean() ||
                action.GetProperty("casterIsHelper").GetBoolean() || I(tc,"actionId")!=id || !tc.GetProperty("tcRow").GetBoolean() ||
                I(tc,"castType")!=type || D(tc,"castSec")!=cast || I(tc,"effectRange")!=radius ||
                !auto && (!Shape(entries[index]) || I(entries[index],"actionId")!=id || D(entries[index],"castSec")!=cast ||
                    D(entries[index],"intervalSec")!=8 || entries[index].GetProperty("resolvesWith").GetArrayLength()!=0))
                throw new InvalidDataException($"CFC 77 action {id} changed");
            // A zero TC cast is instant. The combat scheduler still needs one positive tick.
            return new($"thunder-{id}","circle",Math.Max(.01,cast),radius+(player ? 0 : MonsterSkillTable.DefaultHitbox),
                RecoverySeconds:auto ? MonsterSkillTable.AutoSeconds : MonsterSkillTable.SkillRecovery,
                TargetsPlayerPosition:player,DamageKind:"magical",AvoidableGroundWarning:cast>0,
                ActionId:id,CooldownSeconds:auto ? 0 : 16,FirstUseSeconds:auto ? 0 : 8+8*index,
                IsAuto:auto,DamagePercent:damage);
        }
        return (name,[Action(-1,2446,2,5,0,MonsterSkillTable.AutoPercent),Action(0,2274,2,5,0,10),Action(1,2275,5,3,3,15)]);
    }

    internal bool InstallThunder(ThunderPlan plan,DutyDef duty)
    {
        if (!QuestRules.ThunderTrial || duty is not { Cfc:77, Territory:374, ThunderObservation:null } ||
            duty.ThunderCombat!=plan.Target || sessions.Count!=0 || spawnDataset==null ||
            !fields.TryGetValue(374,out var current) || current.IsValueCreated ||
            !ReferenceEquals(territories.Map(374),plan.Field.Map)) return false;
        fields[374]=new Lazy<FieldTerritory>(()=>plan.Field);
        spawnNames[374]=plan.Field.Spawns.Select(s=>s.BNpcNameId).ToHashSet();
        InstanceFinalBosses[374]=[plan.Target.NameId];
        runs.AttachThunderResults(plan.Results);
        return true;
    }

    internal bool CompleteThunderField(string character, DutySession duty, FieldSpawn spawn, FieldKillView kill, long tick)
    {
        if (!QuestRules.ThunderTrial || !sessions.TryGetValue(character,out var s) ||
            !ReferenceEquals(s.FullDutyParty,duty) || duty.Phase!=DutyPhase.Entered ||
            duty.TimedOut(tick,CombatWorld.TicksPerSecond) || s.Companions.Count!=7 ||
            PartyAlive(character) is not { Members:8, Alive:>0 } ||
            s.Territory.Map is not { Kind:"instance", TerritoryId:374, BgName:"f1fb" } ||
            s.Territory.Spawns.Count==0 || !ReferenceEquals(spawn,s.Territory.Spawns[0]) ||
            s.Territory.Spawns.Count!=1 && s.Thunder?.Cleared(s)!=true ||
            !s.ById.TryGetValue(spawn.Id,out var actor) || !ReferenceEquals(actor.Spawn,spawn) ||
            actor.State!=MonsterState.Dead || actor.Health!=0 || actor.Held || RetreatedIds.Contains(spawn.Id) ||
            kill is not { TerritoryId:374, BNpcNameId:2832, Level:50 } || kill.MonsterId!=spawn.Id ||
            kill.Generation!=actor.Generation || kill.Tick<duty.StartedTick || tick-kill.Tick is <0 or >1 ||
            !s.Defeats.Recent.Any(k=>ReferenceEquals(k,kill))) return false;
        var profile=runs.GetCharacter(s.Owner,s.Id);
        if (profile.Run is not {Mode:RunMode.Field,Phase:RunPhase.Active} run ||
            run.Id!=s.RunId || run.JobId!=s.JobId || run.PermanentLevelAtEntry<50 ||
            profile.Career.ClientQuests is not {} log || log.Completed.Contains(69421) ||
            log.Active.GetValueOrDefault(69421) is not
                { Seq:5, ThunderArrived:true, ThunderReturned:false, PendingDutyReturn:null } progress ||
            progress.ThunderRegistration!=duty.ThunderRegistration || progress.ThunderInstance!=duty.Instance) return false;
        return duty.CompleteThunderField(kill.TerritoryId,kill.BNpcNameId,spawn.InstanceId,spawn.BNpcBaseId);
    }
}
