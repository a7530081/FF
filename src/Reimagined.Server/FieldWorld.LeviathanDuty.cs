using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // This trial uses observed body/part pairs, not the unresolved generic final
    // binding. Both actor IDs are local. No ordinary CFC 72 spawn is replaced.
    internal sealed record LeviathanDutyPlan(FieldTerritory Field, DutyTargetObservation Target,
        DutyTargetObservation Tail, DutyQuestResults Results);
    private const string LeviathanGroup = "local-72-observation";
    private static bool LeviathanDutyDefinition(DutyDef duty) =>
        duty is {Cfc:72,Territory:281,InstanceContentRow:20017,TotalPlayers:8,LevelRequired:50,LevelSync:50,
                 TimeLimitMin:60,UnlockQuest:66897,FieldFinalOnly:true,Bosses:[],Coffers:[],
                 Entrance:[2.5598,.0257,16.6058],Exit:[0,.026,-15],
                 ThunderCombat:null,ThunderObservation:null,MoogleCombat:null,
                 LeviathanCombat:{Placement:907202663,BaseId:2663,NameId:2550,X:.03f,Y:.03f,Z:-19.64f},
                 LeviathanTail:{Placement:907202694,BaseId:2694,NameId:2551,X:-14.42f,Y:.01f,Z:-13f}};

    internal static LeviathanDutyPlan PrepareLeviathanDuty(TerritoryCatalog maps, string project)
    {
        if (!QuestRules.LeviathanTrial || !Path.GetFullPath(project).Equals(Path.GetFullPath(maps.ProjectRoot), StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("CFC 72 field trial not selected for these maps");
        string data=Path.Combine(project,"data/original-client");
        string duties=Path.Combine(data,"duties");
        var duty=DutyCatalog.Load(duties,false,leviathanCombat:true).Duties[72];
        var results=new DutyQuestResults(Path.Combine(duties,"result-contracts"),multiQuest:false);
        if (!LeviathanDutyDefinition(duty) || !results.HasLeviathanRoute)
            throw new InvalidDataException("CFC 72 identity or result contract changed");
        foreach (string file in new[]{"281.json","281.hp.json","encounters/281.json","encounters/281.hp.json"})
            if (File.Exists(Path.Combine(data,"spawns",file)))
                throw new InvalidDataException("CFC 72 already has an independent spawn source");
        if (!maps.RegisterInstance(281,"o1fa",duty.Name) ||
            maps.Map(281) is not {Kind:"instance",BgName:"o1fa",TerritoryId:281} map)
            throw new InvalidDataException("Missing CFC 72 instance terrain");

        Vector3 Floor(Vector3 near) => FieldTerritory.Stand(map.Collision,near) is {} ground &&
            Vector3.Distance(ground,near)<1 ? ground : throw new InvalidDataException("CFC 72 floor mismatch");
        using var markers=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,TerritoryCatalog.ExpansionCache,"o1fa/scene/markers.json")));
        var objects=markers.RootElement.GetProperty("markers").GetProperty("eventObjects").EnumerateArray().ToArray();
        void Marker(long id,int expected,double[] point)
        {
            var row=objects.Single(o=>o.GetProperty("InstanceId").GetInt64()==id);
            var coords=row.GetProperty("position").EnumerateArray().Select(n=>n.GetSingle()).ToArray();
            if (row.GetProperty("nativeData").GetProperty("ParentData").GetProperty("BaseId").GetInt32()!=expected ||
                coords.Length!=3 || !coords.Zip(point).All(pair=>Math.Abs(pair.First-pair.Second)<.001))
                throw new InvalidDataException($"CFC 72 marker {id} mismatch");
            _=Floor(new(coords[0],coords[1],coords[2]));
        }
        Marker(4600249,2000182,duty.Entrance!);
        Marker(4600461,2000139,duty.Exit!);
        var hp=FieldMonsterHpV3.For(project) ?? throw new InvalidDataException("Missing CFC 72 HP table");
        using var observations=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(duties,"cfc-72.json")));
        var rows=observations.RootElement.GetProperty("observedOnlyNames").EnumerateArray().ToArray();
        // Same CFC 60 estimate as 66/77. This is one total, not a second pool.
        if (hp.BaseObserved(50)!=2589 || hp.Health(50)!=2590)
            throw new InvalidDataException("CFC 72 HP baseline changed");
        int band=(int)Math.Round(349333d/hp.BaseObserved(50));
        int health=hp.Health(50,band);
        FieldSpawn Body(DutyTargetObservation target,bool primary)
        {
            var row=rows.Single(m=>m.GetProperty("bnpcBase").GetInt32()==target.BaseId);
            if (row.GetProperty("bnpcNameId").GetInt32()!=target.NameId ||
                row.GetProperty("tcName").GetString() is not {Length:>0} name)
                throw new InvalidDataException("CFC 72 actor mismatch");
            var home=Floor(new(target.X,target.Y,target.Z));
            string id=$"m281.{target.Placement}";
            // Supplied actor/action declarations 9832/9837 and local Action
            // 1853/1857 are single-target (50 m). Auto cadence and damage are
            // estimates from MonsterSkillTable. No timing for later phases is inferred.
            int action=primary ? 1853 : 1857;
            var attack=new EnemyAttackDefinition($"leviathan-{target.BaseId}-{action}","single",.01,50,
                Damage:0,RecoverySeconds:MonsterSkillTable.AutoSeconds,TargetsPlayerPosition:false,
                DamageKind:primary ? "magical" : "physical",AvoidableGroundWarning:false,
                ActionId:action,IsAuto:true,DamagePercent:MonsterSkillTable.AutoPercent);
            string note=$"CFC 72 local pair {target.BaseId}/{target.NameId}: observed position, synthetic id, shared estimated HP {FieldMonsterHpV3.Rule} x{band} = {health}, adapted attack interval and power";
            var enemy=new EnemyDefinition(id,name,ToCombat(home),health,primary,
                primary ? FieldMonsterRules.RunExperience : 0,"",[attack],note,PursuitSpeed:0,MeleeReach:4.5,Level:50);
            return new FieldSpawn(id,target.Placement,LeviathanGroup,target.NameId,name,target.BaseId,50,home,0,
                "vision",10,0,50,3600,0,null,1,1,enemy,note);
        }
        FieldSpawn[] spawns=[Body(duty.LeviathanCombat!,true),Body(duty.LeviathanTail!,false)];
        var terrain=FieldTerritory.Load(map,project,[],readSpawns:false);
        if (terrain.Spawns.Count!=0) throw new InvalidDataException("Unreviewed CFC 72 actors");
        var field=new FieldTerritory
        {
            Map=map, Spawns=spawns, MusicRanges=terrain.MusicRanges, BaseSituation=terrain.BaseSituation,
            Regions=terrain.Regions, GroundedPops=terrain.GroundedPops,
            Grid=Enumerable.Range(0,spawns.Length).GroupBy(i=>FieldTerritory.Cell(spawns[i].Home)).ToDictionary(g=>g.Key,g=>g.ToArray())
        };
        if (!LeviathanRosterValid(field)) throw new InvalidDataException("CFC 72 invalid field pair");
        return new(field,duty.LeviathanCombat!,duty.LeviathanTail!,results);
    }

    internal static bool LeviathanRosterValid(FieldTerritory field)
    {
        if (field.Map is not {TerritoryId:281,Kind:"instance",BgName:"o1fa"} || field.Spawns.Count!=2) return false;
        bool Part(int slot,long site,int baseId,int nameId,int action,Vector3 sample)
        {
            var mob=field.Spawns[slot];
            return mob is {GroupId:LeviathanGroup,Level:50,IsStaticCover:false,
                    Template:{MaxHealth:349520,Level:50,Targetable:true,Attacks:[{IsAuto:true}]}} &&
                mob.InstanceId==site && mob.BNpcBaseId==baseId && mob.BNpcNameId==nameId &&
                mob.Id==$"m281.{site}" && mob.Template.Id==mob.Id && mob.Template.IsBoss==(slot==0) &&
                mob.Template.Attacks[0].ActionId==action && mob.Template.ExperienceReward==(slot==0 ? FieldMonsterRules.RunExperience : 0) &&
                Vector3.Distance(mob.Home,sample)<1 && mob.Template.Position==ToCombat(mob.Home);
        }
        return Part(0,907202663,2663,2550,1853,new(.03f,.03f,-19.64f)) &&
            Part(1,907202694,2694,2551,1857,new(-14.42f,.01f,-13f));
    }

    internal bool InstallLeviathanDuty(LeviathanDutyPlan plan,DutyDef duty)
    {
        if (!QuestRules.LeviathanTrial || !LeviathanDutyDefinition(duty) ||
            plan.Target!=duty.LeviathanCombat || plan.Tail!=duty.LeviathanTail ||
            !plan.Results.HasLeviathanRoute || !LeviathanRosterValid(plan.Field) ||
            sessions.Count!=0 || spawnDataset==null || !fields.TryGetValue(281,out var old) ||
            old.IsValueCreated || !ReferenceEquals(territories.Map(281),plan.Field.Map)) return false;
        fields[281]=new Lazy<FieldTerritory>(()=>plan.Field);
        spawnNames[281]=new HashSet<int>{2550,2551};
        InstanceFinalBosses[281]=[2550];
        runs.AttachLeviathanResults(plan.Results);
        return true;
    }

    internal bool CompleteLeviathanDuty(string character,DutySession duty,FieldSpawn spawn,FieldKillView kill,long tick)
    {
        if (!QuestRules.LeviathanTrial || !LeviathanDutyDefinition(duty.Duty) ||
            !sessions.TryGetValue(character,out var s) || !ReferenceEquals(s.FullDutyParty,duty) ||
            !LeviathanEncounter.PartyReady(s,tick) || !LeviathanRosterValid(s.Territory) ||
            s.Leviathan?.Defeated(s,kill.Tick)!=true || !ReferenceEquals(spawn,s.Territory.Spawns[0]) ||
            !s.ById.TryGetValue(spawn.Id,out var body) || !ReferenceEquals(body.Spawn,spawn) ||
            RetreatedIds.Contains(spawn.Id) || kill is not {TerritoryId:281,BNpcNameId:2550,Level:50} ||
            kill.MonsterId!=spawn.Id || body.Generation!=kill.Generation || kill.Tick<duty.StartedTick ||
            tick-kill.Tick is <0 or >1 || !s.Defeats.Recent.Any(entry=>ReferenceEquals(entry,kill))) return false;
        var profile=runs.GetCharacter(s.Owner,s.Id);
        if (profile.Run is not {Mode:RunMode.Field,Phase:RunPhase.Active} run ||
            run.Id!=s.RunId || run.JobId!=s.JobId || run.PermanentLevelAtEntry<50 ||
            profile.Career.ClientQuests is not {} log || !log.Completed.Contains(66896) || log.Completed.Contains(66897) ||
            log.Active.GetValueOrDefault(66897) is not {Seq:1,LeviathanRoute:true,LeviathanCleared:false,
                LeviathanReturned:false,PendingDutyReturn:null} p ||
            p.LeviathanRegistration!=duty.LeviathanRegistration || p.LeviathanInstance!=duty.Instance) return false;
        bool alive=s.World.TryGetActor(s.Id,out _,out var health,out _) && health>0;
        return duty.CompleteLeviathanField(kill.TerritoryId,kill.BNpcNameId,spawn.InstanceId,spawn.BNpcBaseId,alive);
    }

    private sealed class LeviathanEncounter
    {
        private long? defeatedAt;
        internal static LeviathanEncounter? Bind(Session s)
        {
            if (!LeviathanRosterValid(s.Territory)) return null;
            foreach (var monster in s.Monsters)
                if (monster.Held) ReleaseAtHome(monster,s.LastSeen);
            return new();
        }

        internal static bool PartyReady(Session s,long tick)
        {
            if (s.FullDutyParty is not {Phase:DutyPhase.Entered,Instance:>0,
                    LeviathanRegistration:{Length:>0},LeviathanFieldCleared:false} duty ||
                !duty.LeviathanPartyCurrent || !LeviathanDutyDefinition(duty.Duty) ||
                tick<duty.StartedTick || duty.TimedOut(tick,CombatWorld.TicksPerSecond) ||
                s.Revival!=DutyRevival.None || s.AwaitingDutyParty || s.Companions.Count!=7 ||
                !s.World.TryGetActor(s.Id,out _,out var health,out _) || health<=0) return false;
            var seen=new HashSet<string>(StringComparer.Ordinal){s.Id};
            return s.Companions.All(c=>seen.Add(c.Id) && s.World.TryGetActor(c.Id,out _,out _,out _));
        }

        internal void Engage(FieldWorlds host,Session s,Monster first,string actor,long tick)
        {
            var head=s.Monsters[0];
            var tail=s.Monsters[1];
            if (defeatedAt!=null || !PartyReady(s,tick) || s.Engaged.Count!=0 ||
                head.State!=MonsterState.Idle || tail.State!=MonsterState.Idle ||
                first!=head && first!=tail) return;
            var other=first==head ? tail : head;
            host.EngageSingle(s,first,actor,tick);
            if (first.State!=MonsterState.Engaged) return;
            host.EngageSingle(s,other,actor,tick);
            if (other.State!=MonsterState.Engaged || !s.World.BindFieldHealth(head.Spawn.Id,tail.Spawn.Id))
                Reset(s,first,tick,"pair-unavailable");
        }

        // One leash, missing actor or wipe invalidates the whole pair. Releasing
        // both together advances their generations, even if the tail was pulled.
        internal void Reset(Session s,Monster m,long tick,string reason)
        {
            if (defeatedAt!=null || !s.Engaged.Contains(m)) return;
            foreach (var part in s.Monsters)
            {
                if (s.Engaged.Remove(part)) s.World.RemoveEnemy(part.Spawn.Id,reason);
                ReleaseAtHome(part,tick);
                part.Moving=false;
            }
            s.World.LimitFinalBoss=false;
        }

        internal bool TryDefeat(Session s,ref Monster m,long tick,string reason)
        {
            var head=s.Monsters[0];
            var tail=s.Monsters[1];
            if (defeatedAt!=null || reason!="defeated" || (m!=head && m!=tail) || m.Health!=0 ||
                head is not {Held:false,State:MonsterState.Engaged} || tail is not {Held:false,State:MonsterState.Engaged} ||
                !s.Engaged.Contains(head) || !s.Engaged.Contains(tail) ||
                !s.World.FieldPairDefeated(head.Spawn.Id,tail.Spawn.Id)) return false;
            if (!PartyReady(s,tick))
            {
                // Leave a full wipe for UpdateCombatState. A surviving companion
                // cannot bank a clear for a fallen player or claim it after a raise.
                if (s.Companions.Any(c=>s.World.TryGetActor(c.Id,out _,out var hp,out _) && hp>0))
                    Reset(s,m,tick,"pair-no-credit");
                return false;
            }
            if (!s.World.RemoveEnemy(tail.Spawn.Id,"paired-defeat")) return false;
            s.Engaged.Remove(tail);
            tail.State=MonsterState.Dead;
            tail.Health=0;
            tail.Moving=false;
            tail.RespawnAt=long.MaxValue;
            defeatedAt=tick;
            head.Health=0;
            m=head; // FieldWorld.Kill issues only the head's native death and reward.
            return true;
        }

        internal bool Defeated(Session s,long tick) => defeatedAt==tick &&
            s.Monsters.All(m=>m is {Held:false,State:MonsterState.Dead,Health:0}) &&
            s.Engaged.Count==0 && s.World.EnemyCount==0;
    }
}
