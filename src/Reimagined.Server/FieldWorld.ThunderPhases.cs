using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // All three ids are generated here for this local rehearsal. No authoritative
    // layout placements, trigger, timer, HP or damage values have been recovered.
    private const long FirstArbiterSite = 907729891;
    private const string ArbiterPhase = "thunder-judgment";
    private const double ArbiterThreshold = .60;

    internal static object? ThunderPhaseManifest(FieldTerritory field)
    {
        if (field.Map.TerritoryId != 374 || field.Spawns.Count != 4 ||
            field.Spawns[0].Template.Phases is not [{Id:ArbiterPhase, ReplaceAttacks:[var judgment,..]} phase]) return null;
        return new
        {
            trigger = (int)Math.Round(100 * phase.HealthFraction), judgment = judgment.ActionId,
            guardians = field.Spawns.Skip(1).Select(g => new
            {
                site = g.InstanceId, baseId = g.BNpcBaseId, nameId = g.BNpcNameId,
                held = ThunderEncounter.IsReserved(g), actions = (g.Template.Attacks ?? []).Select(a => a.ActionId).ToArray()
            }).ToArray()
        };
    }

    private static FieldSpawn[] WithArbiters(FieldSpawn leader, string dutyFile, string source,
        FieldMonsterHpV3 hp, Func<Vector3, Vector3> floor)
    {
        static int I(JsonElement e, string k) => e.GetProperty(k).GetInt32();
        static string? S(JsonElement e, string k) => e.GetProperty(k).GetString();
        static double D(JsonElement e, string k) => e.GetProperty(k).GetDouble();
        using var evidence = JsonDocument.Parse(File.ReadAllBytes(source));
        using var observations = JsonDocument.Parse(File.ReadAllBytes(dutyFile));
        var boss = evidence.RootElement.GetProperty("bosses").EnumerateArray().Single();
        var add = boss.GetProperty("actors").EnumerateArray().Single(e => I(e,"bnpcBase") == 2989);
        var identity = add.GetProperty("bnpcNameIds").EnumerateArray().Single();
        var group = observations.RootElement.GetProperty("observedOnlyNames").EnumerateArray()
            .Single(e => I(e,"bnpcBase") == 2989);
        if (S(add,"module") != "T16RamuhH" || S(add,"symbol") != "GreyArbiter" ||
            add.GetProperty("helper").GetBoolean() || S(add,"comment") != "R2.000, x3, spawn during fight" ||
            I(identity,"id") != 2833 || S(identity,"tcName") is not {Length:>0} name ||
            I(group,"bnpcNameId") != 2833 || S(group,"tcName") != name || S(group,"tier") != "observation_cluster")
            throw new InvalidDataException("CFC 77 guardian evidence changed");

        EnemyAttackDefinition Attack(int id, bool judgment)
        {
            var rule = boss.GetProperty("abilities").EnumerateArray().Single(e => I(e,"actionId") == id);
            var tc = rule.GetProperty("tc");
            var shape = rule.GetProperty("shape");
            int range = judgment ? 50 : 48;
            if (S(rule,"module") != "T16RamuhH" || S(rule,"caster") != (judgment ? "Boss" : "GreyArbiter") ||
                rule.GetProperty("casterOids").EnumerateArray().Single().GetInt32() != (judgment ? 2987 : 2989) ||
                rule.GetProperty("casterIsBoss").GetBoolean() != judgment || rule.GetProperty("casterIsHelper").GetBoolean() ||
                S(rule,"targetKind") != "self" || I(tc,"actionId") != id || !tc.GetProperty("tcRow").GetBoolean() ||
                I(tc,"castType") != (judgment ? 5 : 4) || D(tc,"castSec") != 3 || I(tc,"effectRange") != range ||
                (judgment
                    ? S(shape,"kind") != "circle" || D(shape,"radius") != range ||
                      rule.GetProperty("flags").EnumerateArray().Single().GetString() != "wipe"
                    : S(shape,"kind") != "rect" || D(shape,"length") != range || D(shape,"width") != 4 || I(tc,"xAxisModifier") != 4))
                throw new InvalidDataException($"CFC 77 action {id} evidence changed");
            return new EnemyAttackDefinition($"thunder-{id}",judgment ? "circle" : "line",3,
                range + (judgment ? MonsterSkillTable.DefaultHitbox : 2), InnerRadius:judgment ? 0 : 2,
                TargetsPlayerPosition:false, DamageKind:"magical", AvoidableGroundWarning:!judgment,
                Interruptible:false, ActionId:id, CooldownSeconds:judgment ? 0 : 12,
                FirstUseSeconds:judgment ? 60 : 1, DamagePercent:judgment ? 25 : 10) { Once = judgment };
        }

        var phase = new EnemyPhaseDefinition(ArbiterPhase,ArbiterThreshold,[],[Attack(2279,true),.. leader.Template.Attacks!]);
        var list = new List<FieldSpawn> { leader with { Template = leader.Template with { Phases = [phase] } } };
        var skill = Attack(2282,false);
        // Pick one grounded point from each of three separated sample clusters.
        // These are movement observations and never identify a reward placement.
        var samples = group.GetProperty("samples").EnumerateArray().Take(3).ToArray();
        if (samples.Length != 3) throw new InvalidDataException("Missing arbiter samples");
        foreach (var sample in samples)
        {
            if (sample.GetArrayLength() != 3) throw new InvalidDataException("Invalid arbiter sample");
            var home = floor(new(sample[0].GetSingle(),sample[1].GetSingle(),sample[2].GetSingle()));
            if (Vector3.Distance(home,leader.Home) is < 15 or > 20 || list.Skip(1).Any(s => Vector3.Distance(home,s.Home) < 24))
                throw new InvalidDataException("CFC 77 arbiter sample clusters changed");
            long site = FirstArbiterSite + list.Count - 1;
            var id = $"m374.{site}";
            const string note = "CFC 77 local guardian; estimated position from movement, synthetic id; HP x5, cadence and damage estimated; no credit";
            var enemy = new EnemyDefinition(id,name,new CombatPoint(home.X,home.Z,home.Y),hp.Health(50,5),false,
                0,"",[skill],note,TargetPriority:20,PursuitSpeed:0,MeleeReach:2,Level:50);
            list.Add(new FieldSpawn(id,site,"local-thunder-guardian",2833,name,2989,50,home,0,
                "vision",0,0,50,3600,0,null,1,1,enemy,note));
        }
        return list.ToArray();
    }

    private sealed class ThunderEncounter(Monster leader, Monster[] guards)
    {
        private readonly HashSet<Monster> defeated = [];
        private bool released;
        private bool reported;

        internal static bool IsReserved(FieldSpawn s) =>
            s is { GroupId:"local-thunder-guardian", BNpcBaseId:2989, BNpcNameId:2833, Level:50,
                InstanceId: >= FirstArbiterSite and < FirstArbiterSite + 3, Template.IsBoss:false };

        public static ThunderEncounter? Bind(Session s)
        {
            if (s.Territory.Map is not {TerritoryId:374, Kind:"instance", BgName:"f1fb"} ||
                s.Monsters is not [{Spawn:{InstanceId:4712010,BNpcBaseId:2987,BNpcNameId:2832,
                    Template.Phases:[{Id:ArbiterPhase}]}} boss, .. var guards] || guards.Length != 3 ||
                !guards.Select((g,i) => IsReserved(g.Spawn) && g.Spawn.InstanceId == FirstArbiterSite + i).All(match => match))
                return null;
            foreach (var g in guards) Hold(g);
            return new(boss, guards);
        }

        private static void Hold(Monster g)
        {
            g.Held = true; g.State = MonsterState.Dead; g.Health = 0; g.RespawnAt = long.MaxValue;
            g.RoamTo = null; g.Moving = false; g.Position = g.Spawn.Home;
        }

        public void Arm(Session s, Monster m)
        {
            if (!ReferenceEquals(m,leader)) return;
            if (s.FullDutyParty is {Phase:DutyPhase.Entered,Duty.Cfc:77,Duty.TotalPlayers:8} &&
                s.Companions.Count == 7 && s.World.ArmProtectedWave(m.Spawn.Id, ArbiterPhase, 2279)) return;
            s.World.RemoveEnemy(m.Spawn.Id,"thunder-party-not-ready");
            throw new ArgumentException("Guarded wave requires a fresh eight-person field");
        }

        public void Update(FieldWorlds fields, Session s, long tick)
        {
            if (!released && s.World.GuardReleasePending)
            {
                released = true;
                foreach (var g in guards)
                {
                    ReleaseAtHome(g,tick);
                    fields.EngageSingle(s,g,s.Id,tick);
                }
                if (!s.World.BindProtectedWave(guards.Select(g => g.Spawn.Id).ToArray()))
                {
                    fields.Disengage(s,leader,tick,"incomplete-thunder-wave");
                    return;
                }
                Console.WriteLine($"DUTY WORLD 77 local-estimate guards=3 trigger={ArbiterThreshold:P0} tick={tick}");
            }
            if (!reported && (s.World.ProtectedWavePassed || s.World.ProtectedWaveFailed))
            {
                reported = true;
                Console.WriteLine($"DUTY WORLD 77 judgment=2279 passed={s.World.ProtectedWavePassed} tick={tick}");
            }
        }

        public (string Id, Vector3 At)? Priority(Session s)
        {
            if (released)
                foreach (var g in guards)
                    if (g.State == MonsterState.Engaged && s.World.TryGetEnemy(g.Spawn.Id,out var at,out var hp,out _) && hp > 0)
                        return (g.Spawn.Id,ToWorld(at));
            return null;
        }

        public bool ConsumeGuardian(Monster m, string reason)
        {
            if (!guards.Contains(m)) return false;
            if (released && !m.Held && reason == "defeated") defeated.Add(m);
            return true;
        }

        public bool Cleared(Session s) => released && s.World.ProtectedWavePassed &&
            guards.All(g => defeated.Contains(g) && g is {Held:false, State:MonsterState.Dead, Health:0});

        public void End(FieldWorlds fields, Session s, Monster m, long tick)
        {
            if (!ReferenceEquals(m,leader))
            {
                if (released && guards.Contains(m) && s.Engaged.Contains(leader))
                    fields.Disengage(s,leader,tick,"guardian-withdrawn");
                return;
            }
            released = reported = false;
            defeated.Clear();
            s.World.EndProtectedWave();
            foreach (var g in guards)
            {
                if (s.Engaged.Remove(g)) s.World.RemoveEnemy(g.Spawn.Id,"thunder-reset");
                Hold(g);
            }
        }
    }
}
