using System.Collections;
using System.Numerics;
using System.Reflection;
using Reimagined.Combat;
using Reimagined.Server;

internal static class SlideHeading
{
    const BindingFlags Instance = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
    static object Get(object row, string field) => row.GetType().GetField(field, Instance)!.GetValue(row)!;
    static void Put(object row, string field, object value) => row.GetType().GetField(field, Instance)!.SetValue(row, value);
    static object Copy(object row) => typeof(object).GetMethod("MemberwiseClone", Instance)!.Invoke(row, null)!;
    static void Need(bool ok, string detail)
    {
        if (!ok) throw new InvalidDataException("patrol heading: " + detail);
    }

    public static void Check(FieldWorlds fields, string player)
    {
        var live = ((IDictionary)Get(fields, "sessions"))[player]!;
        var source = ((IDictionary)Get(live, "ById"))["m1036.4056170"]!;
        var spawn = (FieldSpawn)Get(source, "Spawn");
        var collision = fields.Territories[1036].Map.Collision;
        var mover = collision.Mover;
        var walk = typeof(FieldWorlds).GetMethod("Walk", BindingFlags.Static | BindingFlags.NonPublic)!;
        const double facing = -1.25;
        const double speed = FieldMonsterRules.RoamSpeed;
        Need(spawn.Aggro == "vision" && spawn.WanderRange == 6, "review changed source");

        // Copy the monster, never edit the session's live actor or advance the world.
        // Probe a single normal patrol tick with the same collision and speed as Walk.
        object Step(string name, Vector3 from, Vector3 goal, bool blocked, bool progress)
        {
            var m = Copy(source);
            Put(m, "Position", from);
            Put(m, "Facing", facing);
            Put(m, "Moving", !progress);
            var toward = goal - from;
            toward.Y = 0;
            float distance = MathF.Sqrt(toward.X * toward.X + toward.Z * toward.Z);
            float step = (float)(speed / CombatWorld.TicksPerSecond);
            Need(mover.CanStandAt(from) && distance > step, name + " origin");
            var moved = mover.Move(from, new Vector3(toward.X / distance * step, 0, toward.Z / distance * step));
            var delta = moved.Position - from;
            Need(moved.Grounded && !moved.Dropped && moved.Blocked == blocked &&
                 (progress ? delta.LengthSquared() > 1e-6f : delta == Vector3.Zero), name + " collision");
            var stopped = (bool)walk.Invoke(null, [mover, m, goal, speed])!;
            Need(stopped != progress && (bool)Get(m, "Moving") == progress &&
                 (Vector3)Get(m, "Position") == moved.Position, name + " movement");
            var expected = progress ? Math.Atan2(delta.X, delta.Z) : facing;
            var actual = (double)Get(m, "Facing");
            if (progress)
            {
                var miss = Math.Abs(Math.IEEERemainder(expected - Math.Atan2(toward.X, toward.Z), Math.Tau));
                Need(blocked ? miss > Math.PI / 3 : miss < 0.001, name + " displacement");
            }
            Need(Math.Abs(Math.IEEERemainder(actual - expected, Math.Tau)) < 1e-6,
                $"{name} expected {expected:F6}, got {actual:F6}");
            Console.WriteLine($"PASS patrol {name}: displacement={delta} facing={actual:F6}");
            return m;
        }

        // Grounded steps found by tracing six-metre rays from this spawn, not captured movement.
        Step("straight", spawn.Home, spawn.Home + 6 * Vector3.UnitZ, false, true);
        Step("blocked", new(-159.6092f, 19.855366f, 132.16249f), new(-162.59296f, 19.580227f, 132.9f), true, false);
        var origin = new Vector3(-156.06409f, 19.580227f, 133.39859f);
        var target = new Vector3(-155.10071f, 19.580227f, 135.44327f);
        var slide = Step("slide", origin, target, true, true);

        // Same player distance, elevation and sight line. Only the facing differs.
        var observer = Copy(live);
        var feet = new Vector3(-158.4983f, 19.580227f, 135.16068f);
        var position = (Vector3)Get(slide, "Position");
        var path = mover.Move(position, feet - position);
        Need(mover.CanStandAt(feet) && path.Grounded && !path.Dropped && !path.Blocked &&
             Vector3.Distance(feet, path.Position) < .02f, "observer floor");
        Put(observer, "Feet", feet);
        Put(observer, "Level", 18);
        Put(observer, "LevelReadAt", Get(observer, "Ticks"));
        var notices = typeof(FieldWorlds).GetMethod("Notices", Instance)!;
        bool Seen() => (bool)notices.Invoke(fields, [observer, slide, 1200L])!;
        Need(Seen(), "three-metre observer in the actual direction");
        Put(slide, "Facing", Math.Atan2(target.X - origin.X, target.Z - origin.Z));
        Need(!Seen(), "same observer outside the requested direction");
        Console.WriteLine("PASS patrol slide: observer 3m ahead, visible only with actual heading");
    }
}
