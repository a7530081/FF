using System.Numerics;
using System.Runtime.CompilerServices;
using System.Text.Json;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // These are director reinforcements, not a new meaning for sense 3 or 9.
    // Bind the reviewed groups from spawns/encounters/1036.json once per visit.
    private sealed class SastashaEncounter
    {
        private const long Captain2 = 4035056, Denn = 3978771;
        private static readonly long[] First = [3988325, 3981887, 3981888]; // linkGroup 151
        private static readonly long[] Second = [Captain2, 3978797, 3988324]; // linkGroup 180
        private static readonly long[] Hounds = [3988322, 4087814, 4087815, 3988323]; // 181
        private static readonly long[] Guards = [3978761, 3978770, 4064937, 4064938]; // 210
        private const double LinkRange = 50;
        // CFC 4 EObj 2000235 (3281178) and centre of 2000405..8. Local leash
        // anchors only. Never spawn, move or teleport an actor to the anchor.
        private static readonly Vector3 Gate = new(-156.5f, 8.6f, 252.5f);
        private static readonly Vector3 Pool = new(-320, 5.6f, 318);
        private readonly Dictionary<long, Monster> members = [];
        private readonly HashSet<long> credited = [];
        private bool houndsCalled;

        public static SastashaEncounter? Bind(Session s)
        {
            if (s.Territory.Map is not { TerritoryId: 1036, Kind: "instance", BgName: "s1d1" } ||
                Environment.GetEnvironmentVariable("OF_SASTASHA_PRESENCE") != "1") return null;
            var group = new SastashaEncounter();
            bool Match(long id, int nameId, int baseId)
            {
                if (!s.ById.TryGetValue($"m1036.{id}", out var m) || !m.Held ||
                    m.Spawn.InstanceId != id || m.Spawn.BNpcNameId != nameId || m.Spawn.BNpcBaseId != baseId ||
                    m.Spawn.GroupId != $"1036.ambient.{nameId}.{baseId}" || m.Spawn.Level != 15 ||
                    m.Spawn.IsStaticCover) return false;
                group.members.Add(id, m);
                return true;
            }
            if (!Match(First[0], 1382, 413) || !Match(Captain2, 1382, 416) || !Match(Denn, 1206, 417) ||
                !First.Skip(1).Concat(Second.Skip(1)).All(id => Match(id, 342, 1006)) ||
                !Hounds.All(id => Match(id, 1205, id == 3988323 ? 415 : 414)) ||
                !Guards.All(id => Match(id, 1207, 418))) return null;
            return group;
        }

        public Vector3 LeashOrigin(FieldSpawn spawn) =>
            Array.IndexOf(Hounds, spawn.InstanceId) >= 0 ? Gate :
            Array.IndexOf(Guards, spawn.InstanceId) >= 0 ? Pool : spawn.Home;

        private static void LinkPatrol(FieldWorlds fields, Session s, Monster pull, string target, long tick)
        {
            // Real contact only. A selection, a dead target or a distant pull
            // does not form a second perception rule for nearby actors.
            if (FieldTerritory.PatrolOf(pull.Spawn) is not { } team || target != s.Id ||
                pull.Held || !s.Engaged.Contains(pull) || s.World.EnemyTarget(pull.Spawn.Id) != target ||
                !s.World.TryGetActor(target, out var actor, out var hp, out _) || hp <= 0) return;
            var feet = ToWorld(actor);
            var collision = s.Territory.Map.Collision;
            var eye = Vector3.UnitY * 1.4f;
            bool Clear(Vector3 a, Vector3 b, double range) =>
                Vector3.DistanceSquared(a, b) <= range * range && Math.Abs(a.Y - b.Y) <= EngageVerticalLimit &&
                collision.World.HasLineOfSight(a + eye, b + eye);
            if (!Clear(pull.Position, feet, TargetRadius)) return;
            int remaining = team.Limit;
            foreach (var peer in team.Members)
            {
                if (remaining == 0) break;
                if (!s.ById.TryGetValue(peer.Id, out var ally) || !ReferenceEquals(ally.Spawn, peer) ||
                    ally.Held || ally.Health <= 0 || ally.State != MonsterState.Idle ||
                    !Clear(ally.Position, pull.Position, team.Range) || !Clear(ally.Position, feet, team.Range) ||
                    Planar(feet, peer.Home) > peer.LeashRange) continue;
                // Eye contact alone is insufficient across balconies. Probe the
                // existing mover once on entry, without changing the actual position.
                var path = collision.Mover.Move(ally.Position, feet - ally.Position);
                if (!path.Grounded || path.Blocked || path.Dropped ||
                    Vector3.DistanceSquared(path.Position, feet) > .25f) continue;
                fields.EngageSingle(s, ally, target, tick); // no recursive assistance
                if (ally.State == MonsterState.Engaged) remaining--;
            }
        }

        public void Assist(FieldWorlds fields, Session s, Monster pull, string target, long tick)
        {
            // Both groups have linkCountLimit 2. Never cascade a second link, and
            // never release a held placement merely because a peer was pulled.
            var id = pull.Spawn.InstanceId;
            var party = Array.IndexOf(First, id) >= 0 ? First : Array.IndexOf(Second, id) >= 0 ? Second : null;
            if (party is null)
            {
                LinkPatrol(fields, s, pull, target, tick);
                return;
            }
            if (members[id] != pull) return;
            foreach (var layout in party)
            {
                var ally = members[layout];
                if (ally.State == MonsterState.Idle && !ally.Held &&
                    Planar(ally.Position, pull.Position) <= LinkRange &&
                    Planar(s.Feet, ally.Spawn.Home) <= ally.Spawn.LeashRange + LeashMargin)
                    fields.EngageSingle(s, ally, target, tick);
            }
        }

        private bool Fighting(Session s, long id, out int hp)
        {
            hp = 0;
            var boss = members[id];
            return boss.State == MonsterState.Engaged && s.Engaged.Contains(boss) &&
                s.World.TryGetEnemy(boss.Spawn.Id, out _, out hp, out var engaged) && engaged && hp > 0;
        }

        public int? DirectorRelease(FieldWorlds fields, Session s, HashSet<long> ids, long tick)
        {
            // The pool has its own path. Refuse incomplete or mixed calls before
            // revealing anything, so a stale request cannot strand an idle dog.
            if (ids.Overlaps(Guards)) return 0;
            if (!ids.Overlaps(Hounds)) return null;
            if (houndsCalled || !ids.SetEquals(Hounds) || !Fighting(s, Captain2, out var hp) ||
                hp > members[Captain2].Spawn.Template.MaxHealth / 2 ||
                Hounds.Any(id => !members[id].Held)) return 0;
            var joined = Join(fields, s, Hounds, tick);
            if (joined == Hounds.Length)
            {
                houndsCalled = true;
                return joined;
            }
            End(s, Captain2);
            return 0;
        }

        public int ReleaseGuards(FieldWorlds fields, Session s, IEnumerable<long> ids, long tick)
        {
            var requested = ids.ToHashSet();
            if (!requested.IsSubsetOf(Guards) || !Fighting(s, Denn, out _)) return 0;
            return Join(fields, s, requested, tick);
        }

        private int Join(FieldWorlds fields, Session s, IEnumerable<long> ids, long tick)
        {
            var joined = 0;
            foreach (var id in ids)
            {
                var add = members[id];
                if (add.State != MonsterState.Dead) continue; // held, or killed in an earlier wave
                ReleaseAtHome(add, tick);
                fields.EngageSingle(s, add, s.Id, tick);
                if (add.State == MonsterState.Engaged) joined++;
                else Withdraw(s, add);
            }
            return joined;
        }

        // HashSet slots can be reused after a wipe. Resolve the leaders first
        // even if an add reoccupied an earlier slot and both died this tick.
        public static void LeadersFirst(Monster[] active)
        {
            var next = 0;
            for (var i = 0; i < active.Length; i++)
            {
                if (active[i].Spawn.InstanceId is not (Captain2 or Denn)) continue;
                if (i != next) (active[next], active[i]) = (active[i], active[next]);
                next++;
            }
        }

        public void End(Session s, long layout)
        {
            // A leashed or unreachable reinforcement has lost its combat actor.
            // It must not become an ambient passive unit at home. A real death
            // still goes through the normal defeat and credit paths.
            if ((Array.IndexOf(Hounds, layout) >= 0 || Array.IndexOf(Guards, layout) >= 0) &&
                members[layout].State == MonsterState.Returning)
            {
                Withdraw(s, members[layout]);
                return;
            }
            if (layout == Captain2) houndsCalled = false;
            var adds = layout == Captain2 ? Hounds : layout == Denn ? Guards : null;
            if (adds is null) return;
            foreach (var id in adds) Withdraw(s, members[id]);
        }

        private static void Withdraw(Session s, Monster add)
        {
            if (add.Held) return;
            if (s.Engaged.Remove(add)) s.World.RemoveEnemy(add.Spawn.Id, "director-reset");
            // A withdrawn unit is neither a defeat nor a source of rewards.
            add.Held = true;
            add.State = MonsterState.Dead;
            add.RespawnAt = long.MaxValue;
            add.Health = 0;
            add.Moving = false;
            add.RoamTo = null;
        }

        // At most one actual kill credit per placement per visit, even across retries.
        public bool MayReward(long id) =>
            (Array.IndexOf(Guards, id) < 0 && Array.IndexOf(Hounds, id) < 0) || credited.Add(id);
    }

    /// <summary>Only the active, living boss can call the subset of guards whose ripples timed out.</summary>
    public int ReleaseSastashaGuards(string characterId, IEnumerable<long> instanceIds, long tick) =>
        sessions.TryGetValue(characterId, out var s) && s.Sastasha is { } encounter
            ? encounter.ReleaseGuards(this, s, instanceIds, tick) : 0;
}

// FieldSpawn deliberately carries no general link semantics. Give only the
// exact, grounded records in a reviewed squad the ability to ask it for aid.
public sealed partial class FieldTerritory
{
    internal sealed record SastashaPatrol(FieldSpawn[] Members, int Limit, int Range);
    private static readonly ConditionalWeakTable<FieldSpawn, SastashaPatrol> Patrols = new();
    internal static SastashaPatrol? PatrolOf(FieldSpawn spawn) =>
        Patrols.TryGetValue(spawn, out var patrol) ? patrol : null;

    // Local encounter 1036.json, ambient rows, nonpopRaw=0. This roster
    // identifies the data only. Never use it to place or spawn a unit.
    private readonly record struct PatrolRow(long Id, int Name, int Base, double X, double Y, double Z);
    private static readonly Dictionary<int, PatrolRow[]> ReviewedPatrols = new()
    {
        [150] = [
            new(3982023, 1205, 1065, 6.7641, 23.9507, 1.784),
            new(3982024, 1205, 1065, 13.7576, 23.4283, 1.1145),
            new(3981889, 344, 982, -4.9698, 24.0088, 3.7287),
        ],
        [153] = [
            new(3981865, 342, 1035, -89.2375, 15.6, 128.5456),
            new(3981860, 348, 1036, -89.8604, 15.5489, 122.2095),
            new(3981862, 346, 981, -89.2195, 15.5489, 119.1272),
        ],
        [156] = [
            new(4106641, 1205, 1066, -101.7822, 13.9, 110.3973),
            new(4106354, 348, 1036, -101.8597, 13.9, 112.1562),
        ],
        [158] = [
            new(4056165, 348, 984, -37.8953, 15.9886, 160.0562),
            new(4056166, 346, 985, -40.0621, 16.0378, 160.8801),
        ],
        [159] = [
            new(3981884, 344, 1034, -97.9642, 19.5773, 65.2129),
            new(4056179, 348, 1036, -101.077, 19.5773, 66.3225),
        ],
        [161] = [
            new(3981843, 342, 983, -128.5878, 15.793, 152.7886),
            new(3981864, 342, 983, -128.3437, 16.0372, 157.9156),
        ],
        [162] = [
            new(3981883, 342, 983, -97.4899, 19.6688, 170.0007),
            new(3981886, 342, 983, -93.1869, 19.3026, 168.3833),
        ],
        [163] = [
            new(4056186, 344, 982, -157.9156, 16.1287, 92.8511),
            new(4056188, 348, 1036, -163.9583, 16.0372, 96.5133),
        ],
        [164] = [
            new(4056170, 342, 987, -157.3968, 19.5773, 129.9),
            new(4056171, 348, 988, -158.587, 19.3026, 126.4209),
        ],
        [200] = [
            new(4125433, 1205, 1065, -237.2001, 6.1834, 260.4706),
            new(3978776, 342, 983, -244.7947, 5.5999, 254.4102),
            new(3978779, 348, 1036, -233.3868, 5.6915, 262.1042),
        ],
        [201] = [
            new(3978784, 344, 982, -250.5906, 7.6244, 273.8326),
            new(3978783, 348, 1036, -272.7798, 5.8137, 265.8398),
            new(3978786, 346, 985, -277.4243, 5.8137, 257.1602),
        ],
        [202] = [
            new(3978790, 346, 981, -297.1338, 5.5767, 276.3174),
            new(3978788, 346, 985, -301.9512, 5.8222, 273.3374),
            new(3978789, 346, 1033, -302.2355, 5.5695, 276.0509),
        ],
        [203] = [
            new(4125434, 1205, 1065, -288.1621, 5.8137, 235.3703),
            new(3978792, 342, 987, -284.4435, 5.8137, 244.3427),
            new(3978791, 342, 1035, -272.7917, 5.6422, 243.1062),
        ],
        [204] = [
            new(3978795, 344, 1034, -310.7369, 4.7942, 252.1414),
            new(3978794, 346, 981, -308.4336, 5.2435, 250.739),
            new(3978793, 346, 1033, -311.8856, 6.0578, 247.4299),
        ],
    };

    private static void ApplySastashaPatrols(JsonElement root, List<FieldSpawn> spawns)
    {
        static bool Unique(JsonElement obj) => obj.ValueKind == JsonValueKind.Object &&
            obj.EnumerateObject().Select(p => p.Name).Distinct().Count() == obj.EnumerateObject().Count();
        static int Number(JsonElement row, string key) => row.ValueKind == JsonValueKind.Object &&
            row.TryGetProperty(key, out var item) && item.ValueKind == JsonValueKind.Number &&
            item.TryGetInt32(out var number) ? number : int.MinValue;
        try
        {
            var zone = root.GetProperty("territory");
            if (!Unique(root) || !Unique(zone) || Number(zone, "territoryType") != 1036 ||
                zone.GetProperty("bg").GetString() != "s1d1") return;
            var rows = new Dictionary<int, List<(JsonElement Group, JsonElement Point)>>();
            var byId = spawns.ToLookup(spawn => spawn.InstanceId);
            var seen = new HashSet<long>();
            foreach (var group in root.GetProperty("ambient").EnumerateArray())
            foreach (var point in group.GetProperty("points").EnumerateArray())
            {
                if (!Unique(point) || !seen.Add(point.GetProperty("instanceId").GetInt64())) return;
                if (!point.TryGetProperty("linkRaw", out var link)) continue;
                var id = Number(link, "linkGroup");
                if (!ReviewedPatrols.ContainsKey(id)) continue;
                if (!rows.TryGetValue(id, out var party)) rows.Add(id, party = []);
                party.Add((group, point));
            }
            foreach (var (id, party) in rows)
            {
                var expected = ReviewedPatrols[id];
                if (party.Count != expected.Length) continue;
                var roster = new List<FieldSpawn>(party.Count);
                foreach (var (group, point) in party)
                {
                    var site = point.GetProperty("instanceId").GetInt64();
                    var row = Array.Find(expected, r => r.Id == site);
                    if (row.Id == 0 || byId[site].Count() != 1) break;
                    var spawn = byId[site].Single();
                    var link = point.GetProperty("linkRaw");
                    var aggro = point.GetProperty("aggroRaw");
                    var pos = point.GetProperty("position");
                    var hound = row.Name == 1205;
                    var name = group.GetProperty("bnpcName");
                    var extra = group.GetProperty("x_arr");
                    var sheet = extra.GetProperty("bnpcBaseSheet");
                    var basis = sheet.GetProperty("value");
                    if (!Unique(group) || !Unique(link) || !Unique(aggro) || !Unique(name) ||
                        !Unique(name.GetProperty("id")) || !Unique(group.GetProperty("bnpcBase")) ||
                        !Unique(extra) || !Unique(sheet) || !Unique(basis) || Number(basis, "rank") != 0 ||
                        spawn.BNpcBaseId != row.Base || spawn.BNpcNameId != row.Name ||
                        spawn.GroupId != $"1036.ambient.{row.Name}.{row.Base}" || spawn.Level != 15 ||
                        spawn.Aggro != (hound ? "presence" : "vision") || hound && !IsSastashaPresence(spawn) ||
                        Number(group, "count") != group.GetProperty("points").GetArrayLength() ||
                        Number(point, "nonpopRaw") != 0 || Number(point, "layerGroupId") != (id < 200 ? 82746 : 82747) ||
                        point.GetProperty("layer").GetString() != (id < 200 ? "LVD_bnpc_ph2_1" : "LVD_bnpc_ph3_1") ||
                        pos.GetArrayLength() != 3 || pos[0].GetDouble() != row.X || pos[1].GetDouble() != row.Y ||
                        pos[2].GetDouble() != row.Z || Math.Abs(spawn.Home.X - row.X) > .1 ||
                        Math.Abs(spawn.Home.Z - row.Z) > .1 || Math.Abs(spawn.Home.Y - row.Y) > 1.5 ||
                        Number(aggro, "activeType") != 0 ||
                        !aggro.GetProperty("sense").EnumerateArray().Select(n => n.GetInt32()).SequenceEqual([hound ? 3 : 1, 0]) ||
                        !aggro.GetProperty("senseRange").EnumerateArray().Select(n => n.GetDouble()).SequenceEqual([hound ? 15d : 10d, 10d]) ||
                        Number(link, "linkCountLimit") != expected.Length - 1 || Number(link, "linkRange") != 50 ||
                        Number(link, "linkFamily") != 0 || Number(link, "linkOverride") != 1 ||
                        Number(link, "linkParent") != 0 || Number(link, "linkReply") != 0) break;
                    roster.Add(spawn);
                }
                if (roster.Count != expected.Length) continue;
                var values = party[0].Point.GetProperty("linkRaw");
                var verified = new SastashaPatrol([.. roster], Number(values, "linkCountLimit"), Number(values, "linkRange"));
                foreach (var spawn in roster) Patrols.Add(spawn, verified);
            }
        }
        catch (Exception error) when (error is KeyNotFoundException or InvalidOperationException or FormatException)
        {
            // Unknown or malformed optional link metadata may never enable a partial squad.
        }
    }
}
