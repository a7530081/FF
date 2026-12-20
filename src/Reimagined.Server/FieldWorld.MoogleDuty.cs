using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // Local trial only. The observations identify templates, not layout IDs. The
    // rehearsal uses a private ID range and the first grounded movement samples.
    internal sealed record MoogleDutyPlan(FieldTerritory Field, DutyTargetObservation Target, DutyQuestResults Results);
    private const long MoogleFirstSite = 906614620;
    private const string MoogleDutyGroup = "local-66-observation";
    private static bool MoogleFieldEnabled => QuestRules.MoogleTrial &&
        Environment.GetEnvironmentVariable("OF_DUTY_MOOGLE_TRIAL")=="1" &&
        Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN")=="1";

    private static bool MoogleDutyDefinition(DutyDef duty) =>
        duty is {Cfc:66, Territory:1067, InstanceContentRow:20011, TotalPlayers:8, LevelRequired:50,
                 LevelSync:50, TimeLimitMin:60, UnlockQuest:66726, FieldFinalOnly:true, Bosses.Count:0,
                 Entrance:{Length:3}, Exit:{Length:3}, ThunderCombat:null, ThunderObservation:null,
                 MoogleCombat:{Placement:906614627, BaseId:14627, NameId:725, X:0, Y:0, Z:0}};

    internal static MoogleDutyPlan PrepareMoogleDuty(TerritoryCatalog maps, string project)
    {
        if (!MoogleFieldEnabled || !Path.GetFullPath(project).Equals(Path.GetFullPath(maps.ProjectRoot), StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("CFC 66 field trial not selected for these maps");
        string data=Path.Combine(project,"data/original-client");
        string duties=Path.Combine(data,"duties");
        var duty=DutyCatalog.Load(duties,false,moogleCombat:true).Duties[66];
        var results=new DutyQuestResults(Path.Combine(duties,"result-contracts"),multiQuest:false);
        if (!MoogleDutyDefinition(duty) || !results.HasOfflineRoute(66726,66,1067,7,8))
            throw new InvalidDataException("CFC 66 identity or result contract changed");
        foreach (string file in new[]{"1067.json","1067.hp.json","encounters/1067.json","encounters/1067.hp.json"})
            if (File.Exists(Path.Combine(data,"spawns",file)))
                throw new InvalidDataException("CFC 66 already has an independent spawn source");
        if (!maps.RegisterInstance(1067,"f1fa",duty.Name) ||
            maps.Map(1067) is not {Kind:"instance",BgName:"f1fa",TerritoryId:1067} map)
            throw new InvalidDataException("Missing CFC 66 instance terrain");

        Vector3 Floor(Vector3 near) => FieldTerritory.Stand(map.Collision,near) is {} ground &&
            Vector3.Distance(ground,near)<1 ? ground : throw new InvalidDataException("CFC 66 floor mismatch");
        using var markers=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,TerritoryCatalog.ExpansionCache,"f1fa/scene/markers.json")));
        var objects=markers.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray().ToArray();
        void Marker(long id,int expected,double[] point)
        {
            var row=objects.Single(o=>o.GetProperty("InstanceId").GetInt64()==id);
            var coords=row.GetProperty("position").EnumerateArray().Select(n=>n.GetSingle()).ToArray();
            if (row.GetProperty("nativeData").GetProperty("ParentData").GetProperty("BaseId").GetInt32()!=expected ||
                coords.Length!=3 || !coords.Zip(point).All(pair=>Math.Abs(pair.First-pair.Second)<.001))
                throw new InvalidDataException($"CFC 66 marker {id} mismatch");
            _=Floor(new(coords[0],coords[1],coords[2]));
        }
        Marker(4377979,2000182,duty.Entrance!);
        Marker(4377980,2000139,duty.Exit!);
        var hp=FieldMonsterHpV3.For(project) ?? throw new InvalidDataException("Missing CFC 66 HP table");
        using var observations=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(duties,"cfc-66.json")));
        var spawns=MoogleDutyRoster(observations.RootElement,hp,Floor);
        var terrain=FieldTerritory.Load(map,project,[],readSpawns:false);
        if (terrain.Spawns.Count!=0) throw new InvalidDataException("Unreviewed CFC 66 actors");
        var field=new FieldTerritory
        {
            Map=map, Spawns=spawns, MusicRanges=terrain.MusicRanges, BaseSituation=terrain.BaseSituation,
            Regions=terrain.Regions, GroundedPops=terrain.GroundedPops,
            Grid=Enumerable.Range(0,spawns.Length).GroupBy(i=>FieldTerritory.Cell(spawns[i].Home)).ToDictionary(g=>g.Key,g=>g.ToArray())
        };
        return new(field,duty.MoogleCombat!,results);
    }

    internal static FieldSpawn[] MoogleDutyRoster(JsonElement root,FieldMonsterHpV3 hp,Func<Vector3,Vector3> floor)
    {
        static int I(JsonElement v,string key)=>v.GetProperty(key).GetInt32();
        static string? S(JsonElement v,string key)=>v.GetProperty(key).GetString();
        var duty=root.GetProperty("duty");
        var group=root.GetProperty("bosses").EnumerateArray().Single();
        var evidence=group.GetProperty("bossMod");
        var actors=evidence.GetProperty("actors");
        var moves=evidence.GetProperty("mechanics").EnumerateArray().ToArray();
        var observations=root.GetProperty("observedOnlyNames").EnumerateArray().ToArray();
        if (I(duty,"cfc")!=66 || I(duty,"territoryType")!=1067 || I(duty,"instanceContentRow")!=20011 ||
            S(duty,"bg")!="f1fa" || S(group,"role")!="final+adds" || I(actors.GetProperty("Helper"),"base")!=9020 ||
            root.GetProperty("monsterGroups").GetArrayLength()!=0 ||
            hp.BaseObserved(50)!=2589 || hp.Health(50)!=2590)
            throw new InvalidDataException("CFC 66 roster source or HP baseline changed");

        // Same CFC 60 level-50 reference and guardian band used by the CFC 77 local trial.
        // The fixed wave order follows the observed actor groups. Completion timing,
        // positions, aggro, HP, cadence and damage are local approximations.
        int bossBand=(int)Math.Round(349333d/hp.BaseObserved(50));
        Vector3[] samples=[new(0,0,-6),new(-6,0,3),new(0,0,6),new(6,0,3),new(6,0,-3),default,new(-6,0,-3),default];
        string[] waves=["first set","second set","third set","second set","fourth set","third set","fourth set","main boss"];
        FieldSpawn Body(int index)
        {
            int baseId=14620+index, nameId=718+index;
            long site=MoogleFirstSite+index;
            bool boss=index==7;
            var actor=actors.EnumerateObject().Single(a=>I(a.Value,"base")==baseId);
            var row=observations.Single(o=>I(o,"bnpcBase")==baseId);
            var sample=row.GetProperty("samples")[0];
            if (I(row,"bnpcNameId")!=nameId || S(row,"tcName") is not {Length:>0} name ||
                S(row,"tier")!="observation_cluster" || I(row,"rows")<=0 ||
                S(actor.Value,"comment")?.Contains(waves[index],StringComparison.Ordinal)!=true ||
                sample.GetArrayLength()!=3 || new Vector3(sample[0].GetSingle(),sample[1].GetSingle(),sample[2].GetSingle())!=samples[index])
                throw new InvalidDataException($"CFC 66 actor {baseId} mismatch");
            var home=floor(samples[index]);
            int band=boss ? bossBand : 5, health=hp.Health(50,band);
            string id=$"m1067.{site}";
            string note=$"CFC 66 trial {baseId}/{nameId}: estimated placement and synthetic id, estimated HP {FieldMonsterHpV3.Rule} x{band} = {health} from CFC 77 model, adapted damage and timing";
            var attacks=MoogleDutyActions(moves,actor.Name,baseId);
            var enemy=new EnemyDefinition(id,name,new(home.X,home.Z,home.Y),health,boss,
                boss ? FieldMonsterRules.RunExperience : 0,"",attacks,note,PursuitSpeed:0,MeleeReach:boss ? 5 : 2,Level:50);
            return new FieldSpawn(id,site,MoogleDutyGroup,nameId,name,baseId,50,home,0,"vision",10,0,50,3600,0,null,1,1,enemy,note);
        }
        return [Body(7),.. Enumerable.Range(0,7).Select(Body)];
    }

    // Only use skills whose observed caster and local action sheet agree. Do not
    // turn visual cues into damage or attribute the helper's actions to the king.
    private static EnemyAttackDefinition[] MoogleDutyActions(JsonElement[] moves,string caster,int baseId)
    {
        var list=new List<EnemyAttackDefinition>();
        void Add(int id,int type,int range,int cast,double power,int angle=0,bool auto=false)
        {
            static int I(JsonElement row,string key)=>row.GetProperty(key).GetInt32();
            var row=moves.Single(m=>I(m,"casterBaseCandidate")==baseId &&
                I(m.GetProperty("tcAction"),"actionId")==id);
            var ability=row.GetProperty("tcAction");
            if (row.GetProperty("caster").GetString()!=caster || !ability.GetProperty("tcRow").GetBoolean() ||
                row.GetProperty("observedTarget").GetString()!=(type==1 ? "player":"self") ||
                I(ability,"castType")!=type || I(ability,"effectRange")!=range ||
                ability.GetProperty("castSec").GetDouble()!=cast)
                throw new InvalidDataException($"CFC 66 action {id} changed");
            string shape=type switch {1=>"single",2=>"circle",12=>"line",13=>"cone",_=>throw new InvalidDataException()};
            int order=list.Count(move=>!move.IsAuto);
            list.Add(new EnemyAttackDefinition($"moogle-{baseId}-{id}",shape,Math.Max(.01,cast),type==1 ? 3 : range,
                InnerRadius:type==12 ? 5 : 0, AngleDegrees:angle>0 ? angle : 70, Damage:0,
                RecoverySeconds:auto ? MonsterSkillTable.AutoSeconds : MonsterSkillTable.SkillRecovery,
                TargetsPlayerPosition:false, DamageKind:type==1 ? "physical" : "magical",
                AvoidableGroundWarning:type!=1 && range<50 || type==12,
                ActionId:id, CooldownSeconds:auto ? 0 : baseId==14627 ? 40 : 16,
                FirstUseSeconds:auto ? 0 : 8+8*order, IsAuto:auto, DamagePercent:power));
        }
        int basic=baseId switch {14620 or 14621 or 14626=>870, 14622 or 14624 or 14627=>872, 14623=>29187,_=>0};
        if (basic>0) Add(basic,1,0,0,MonsterSkillTable.AutoPercent,auto:true);
        switch (baseId)
        {
            case 14620: Add(29216,2,6,3,10); break;
            case 14621: Add(29215,13,20,5,10,90); break;
            case 14622: Add(29211,2,50,5,10); break;
            case 14625: Add(29213,13,30,5,10,120); break;
            case 14626: Add(29214,1,0,5,15); Add(29207,2,8,5,10); break;
            case 14627:
                Add(29217,2,50,6,10);
                Add(29210,2,50,5,10);
                Add(29209,1,0,5,15);
                Add(29196,2,20,9,15);
                Add(29208,12,50,3,10);
                break;
        }
        if (list.Count==0) throw new InvalidDataException($"CFC 66 missing attacks for {baseId}");
        return list.ToArray();
    }

    internal static bool MoogleRosterValid(FieldTerritory field)
    {
        if (field.Map is not {TerritoryId:1067,Kind:"instance",BgName:"f1fa"} || field.Spawns.Count!=8) return false;
        for (int i=0;i<8;i++)
        {
            int index=i==0 ? 7 : i-1;
            var mob=field.Spawns[i];
            if (mob is not {GroupId:MoogleDutyGroup,Level:50,IsStaticCover:false,Template:{MaxHealth:>0,Level:50,Attacks.Count:>0}} ||
                mob.InstanceId!=MoogleFirstSite+index || mob.Id!=$"m1067.{mob.InstanceId}" || mob.Template.Id!=mob.Id ||
                mob.BNpcBaseId!=14620+index || mob.BNpcNameId!=718+index || mob.Template.IsBoss!=(i==0)) return false;
        }
        return true;
    }

    internal bool InstallMoogleDuty(MoogleDutyPlan plan,DutyDef duty)
    {
        if (!MoogleFieldEnabled || !MoogleDutyDefinition(duty) || plan.Target!=duty.MoogleCombat ||
            !plan.Results.HasOfflineRoute(66726,66,1067,7,8) || !MoogleRosterValid(plan.Field) ||
            sessions.Count!=0 || spawnDataset==null || !fields.TryGetValue(1067,out var old) ||
            old.IsValueCreated || !ReferenceEquals(territories.Map(1067),plan.Field.Map)) return false;
        fields[1067]=new Lazy<FieldTerritory>(()=>plan.Field);
        spawnNames[1067]=plan.Field.Spawns.Select(m=>m.BNpcNameId).ToHashSet();
        InstanceFinalBosses[1067]=[725];
        runs.AttachMoogleResults(plan.Results);
        return true;
    }

    internal bool CompleteMoogleDuty(string character,DutySession duty,FieldSpawn spawn,FieldKillView kill,long tick)
    {
        if (!MoogleFieldEnabled || !MoogleDutyDefinition(duty.Duty) || !sessions.TryGetValue(character,out var s) ||
            !ReferenceEquals(s.FullDutyParty,duty) || !MoogleDutyEncounter.PartyReady(s,tick) ||
            !MoogleRosterValid(s.Territory) || s.MoogleDuty?.FinalDefeated(s)!=true ||
            !ReferenceEquals(spawn,s.Territory.Spawns[0]) || !s.ById.TryGetValue(spawn.Id,out var body) ||
            !ReferenceEquals(body.Spawn,spawn) || RetreatedIds.Contains(spawn.Id) ||
            kill is not {TerritoryId:1067, BNpcNameId:725, Level:50} || kill.MonsterId!=spawn.Id ||
            body.Generation!=kill.Generation || kill.Tick<duty.StartedTick || tick-kill.Tick is <0 or >1 ||
            !s.Defeats.Recent.Any(entry=>ReferenceEquals(entry,kill))) return false;
        var profile=runs.GetCharacter(s.Owner,s.Id);
        if (profile.Run is not {Mode:RunMode.Field, Phase:RunPhase.Active} run || run.Id!=s.RunId ||
            run.JobId!=s.JobId || run.PermanentLevelAtEntry<50 || profile.Career.ClientQuests is not {} log ||
            !log.Completed.Contains(66725) || log.Completed.Contains(66726) ||
            log.Active.GetValueOrDefault(66726) is not {Seq:7, MoogleRoute:true, MoogleReturned:false, PendingDutyReturn:null} p ||
            p.MoogleRegistration!=duty.MoogleRegistration || p.MoogleInstance!=duty.Instance) return false;
        return duty.CompleteMoogleField(kill.TerritoryId,kill.BNpcNameId,spawn.InstanceId,spawn.BNpcBaseId);
    }

    // All state belongs to the current field session. Only a zero-HP actor in the
    // combat world's current wave can advance it. Retreat and director calls cannot.
    private sealed class MoogleDutyEncounter
    {
        private static readonly int[][] Groups=[[1],[2,4],[3,6],[5,7],[0]];
        private readonly HashSet<Monster> fallen=[];
        private int wave;

        internal static bool PartyReady(Session s,long tick) =>
            s.FullDutyParty is {Phase:DutyPhase.Entered,Instance:>0,MoogleRegistration:{Length:>0},MoogleFieldCleared:false} duty &&
            MoogleDutyDefinition(duty.Duty) && duty.MooglePartyCurrent && duty.HasFullParty() && duty.Launch.Territory==152 &&
            tick>=duty.StartedTick && !duty.TimedOut(tick,CombatWorld.TicksPerSecond) &&
            s.Revival==DutyRevival.None && !s.AwaitingDutyParty && s.Companions.Count==7 &&
            PresentWithSurvivor(s);

        private static bool PresentWithSurvivor(Session s)
        {
            if (!s.World.TryGetActor(s.Id,out _,out var health,out _)) return false;
            bool living=health>0;
            var seen=new HashSet<string>(StringComparer.Ordinal){s.Id};
            foreach (var member in s.Companions)
            {
                if (!seen.Add(member.Id) || !s.World.TryGetActor(member.Id,out _,out health,out _)) return false;
                living |= health>0;
            }
            return living;
        }

        public static MoogleDutyEncounter? Bind(Session s)
        {
            if (!MoogleRosterValid(s.Territory)) return null;
            var state=new MoogleDutyEncounter();
            state.Restart(s,s.LastSeen);
            return state;
        }

        private void Restart(Session s,long tick)
        {
            fallen.Clear();
            wave=0;
            foreach (var member in s.Monsters)
            {
                if (s.Engaged.Remove(member)) s.World.RemoveEnemy(member.Spawn.Id,"moogle-reset");
                member.Held=true;
                member.State=MonsterState.Dead;
                member.Health=0;
                member.RespawnAt=long.MaxValue;
                member.Moving=false;
                member.Position=member.Spawn.Home;
                member.RoamTo=null;
            }
            s.World.LimitFinalBoss=false;
            ReleaseAtHome(s.Monsters[Groups[0][0]],tick);
        }

        public void Reset(Session s,Monster m,long tick)
        {
            if (!m.Held && Groups[wave].Any(i=>ReferenceEquals(m,s.Monsters[i]))) Restart(s,tick);
        }

        public bool AcceptDeath(Session s,Monster m,long tick,string reason) =>
            reason=="defeated" && m is {Held:false,State:MonsterState.Engaged,Health:0} &&
            s.Engaged.Contains(m) && Groups[wave].Any(i=>ReferenceEquals(m,s.Monsters[i])) &&
            s.World.TryGetEnemy(m.Spawn.Id,out _,out var health,out _) && health==0 &&
            PartyReady(s,tick) && fallen.Add(m);

        public bool IsFinal(Monster m) => wave==Groups.Length-1 && fallen.Count==8 &&
            m.Spawn is {BNpcBaseId:14627,BNpcNameId:725,InstanceId:906614627,Template.IsBoss:true};

        public bool FinalDefeated(Session s) => IsFinal(s.Monsters[0]) &&
            s.Monsters.All(m=>fallen.Contains(m) && m is {Held:false,State:MonsterState.Dead,Health:0});

        public void Advance(FieldWorlds host,Session s,long tick)
        {
            if (wave==Groups.Length-1) return;
            foreach (int slot in Groups[wave]) if (!fallen.Contains(s.Monsters[slot])) return;
            if (!PartyReady(s,tick)) return;
            string target=s.Companions.Select(c=>c.Id).Prepend(s.Id)
                .First(id=>s.World.TryGetActor(id,out _,out var health,out _) && health>0);
            foreach (int slot in Groups[++wave])
            {
                var actor=s.Monsters[slot];
                ReleaseAtHome(actor,tick);
                host.EngageSingle(s,actor,target,tick);
                if (actor.State!=MonsterState.Engaged)
                {
                    Restart(s,tick);
                    return;
                }
            }
            Console.WriteLine($"DUTY WORLD 66 field wave={wave+1} actors={Groups[wave].Length} tick={tick}");
        }
    }
}
