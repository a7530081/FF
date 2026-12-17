using LocalChecks.Transit;
using Reimagined.Geometry;
using System.Numerics;
using System.Text.Json;
using static Checks;

internal static class TerrainChecks
{
    private sealed class Area
    {
        private readonly string name;
        private readonly JsonElement markers;
        internal readonly CharacterMover Mover;

        internal Area(string root, string pack)
        {
            name = pack;
            string directory = $"state/conversion-cache/territories/{pack}";
            markers = Read(root, directory + "/scene/markers.json").GetProperty("markers");
            var file = new FileInfo(Path.Combine(root, directory, "collision/collision.rcol"));
            Check(file.Exists && !file.Attributes.HasFlag(FileAttributes.ReparsePoint) &&
                  file.Length is > 0 and < 100_000_000, pack);
            Mover = new CharacterMover(new CollisionWorld(CollisionPack.Load(file.FullName)));
        }

        internal Vector3 Point(int instance, string kind, string layer, Vector3 expected)
        {
            var row = markers.GetProperty(kind).EnumerateArray().Single(v => v.GetProperty("InstanceId").GetInt32() == instance);
            var matrix = row.GetProperty("matrix");
            var pos = new Vector3(matrix[12].GetSingle(), matrix[13].GetSingle(), matrix[14].GetSingle());
            Check(row.GetProperty("layer").GetString() == layer && Vector3.Distance(pos, expected) <= .002f, $"marker {instance}");
            return pos;
        }

        internal Vector3 Ground(Vector3 near)
        {
            // Probe the exact horizontal position first. No lateral snap to a different marker.
            Check(Mover.World.TryGetGround(near.X, near.Z, near.Y + 3, near.Y - 30, Mover.Settings.MinStandNormalY,
                  out float y, out _), $"no ground {name} {near}");
            var pos = new Vector3(near.X, y, near.Z);
            Check(Mover.CanStandAt(pos), $"cannot stand {name} {pos}");
            return pos;
        }

        internal Vector3 Walk(Vector3 from, Site target, float distance)
        {
            var here = from;
            int i = 0;
            for (; i < 120 && Vector3.Distance(here,target.Position) > distance; ++i)
            {
                var delta = target.Position - here;
                delta.Y = 0;
                var move = Mover.Move(here, Vector3.Normalize(delta) * .25f);
                Check(!move.Dropped && Vector3.DistanceSquared(move.Position, here) > .0001f, $"local approach {name} {i} {here}");
                here = move.Position;
            }
            float remaining = Vector3.Distance(here, target.Position);
            Console.WriteLine($"{name} instance={target.Instance} moves={i} distance={remaining:F3}");
            Check(i > 0 && remaining <= distance && Mover.CanStandAt(here), $"walk {target.Instance}");
            var eye = Vector3.UnitY * 1.4f;
            Check(Mover.World.HasLineOfSight(here + eye, target.Position + eye), $"line of sight {target.Instance}");
            return here;
        }
    }

    // This searches ordinary movement inputs only. Each edge is ten short
    // inputs or until stopped. The cells are a search budget, never new feet.
    private sealed record Way(Vector3 Feet, Way? Previous, int Direction, int Depth);

    private static readonly Vector3[] Directions = Enumerable.Range(0, 8).Select(i =>
        Vector3.Normalize(new Vector3(MathF.Round(MathF.Cos(i * MathF.PI / 4)), 0,
            MathF.Round(MathF.Sin(i * MathF.PI / 4)))) * .15f).ToArray();

    private static bool Segment(CharacterMover mover, Vector3 from, int direction, out Vector3 feet,
        out int count, out float distance)
    {
        count = 0;
        feet = from;
        distance = 0;
        for (int i = 0; i < 10; ++i)
        {
            var result = mover.Move(feet, Directions[direction]);
            if (result.Dropped) return false;
            float moved = Vector3.Distance(result.Position, feet);
            feet = result.Position;
            distance += moved;
            count++;
            if (moved < .032f) break;
        }
        return Vector3.DistanceSquared(feet, from) >= .09f;
    }

    private static Vector3 Approach(Area area, Vector3 start, Site target)
    {
        var mover = area.Mover;
        var queue = new PriorityQueue<Way, (float Score, int Tie)>();
        var eye = Vector3.UnitY * 1.4f;
        var visited = new HashSet<(int,int,int)>();
        queue.Enqueue(new(start, null, -1, 0), (0, 0));
        int expanded = 0;
        while (queue.TryDequeue(out var node, out _) && ++expanded <= 12000)
        {
            if (Vector3.Distance(node.Feet, target.Position) <= 4.5f && mover.CanStandAt(node.Feet) &&
                mover.World.HasLineOfSight(node.Feet + eye, target.Position + eye))
            {
                var route = new Stack<Way>();
                for (var edge = node; edge.Previous != null; edge = edge.Previous) route.Push(edge);
                // Replay from the original feet. Never select a graph node as a new anchor.
                var actual = start;
                float distance = 0;
                int inputs = 0;
                foreach (var edge in route)
                {
                    Check(Segment(mover, actual, edge.Direction, out var next, out var count, out var travelled)
                        && Vector3.DistanceSquared(next, edge.Feet) < .000001f, $"walk drift {target.Instance}");
                    actual = next;
                    inputs += count;
                    distance += travelled;
                }
                float gap = Vector3.Distance(actual, target.Position);
                Check(inputs > 0 && gap <= 4.5f && mover.CanStandAt(actual) &&
                    mover.World.HasLineOfSight(actual + eye, target.Position + eye), $"not reached {target.Instance}");
                Console.WriteLine($"walk={target.Instance} moves={inputs} travelled={distance:F2} distance={gap:F3} expanded={expanded}");
                return actual;
            }

            for (int i = 0; i < Directions.Length; i++)
            {
                if (!Segment(mover, node.Feet, i, out var feet, out _, out _)) continue;
                if (!visited.Add(((int)MathF.Round(feet.X / .85f), (int)MathF.Round(feet.Y / 1.3f),
                    (int)MathF.Round(feet.Z / .85f)))) continue;
                float priority = Vector3.Distance(feet, target.Position) + .2f * node.Depth +
                    .45f * MathF.Abs(feet.Y - target.Position.Y);
                queue.Enqueue(new(feet, node, i, node.Depth + 1), (priority, visited.Count));
            }
        }
        throw new InvalidDataException($"No input trail demonstrated for {target.Instance}, expanded={expanded}");
    }
    internal static void Verify(string root)
    {
        var hall = new Area(root, "r2e4");
        var start = hall.Ground(hall.Point(5822004, "popRanges", "QST_WARP_01", new(-.008f,.009f,10.884f)));
        hall.Point(Journey.Issuer.Instance, "eventNpcs", "QST_HeaVna103", Journey.Issuer.Position);
        hall.Point(Journey.Exit.Instance, "eventObjects", "QST_WARP_01", Journey.Exit.Position);
        var issuer = hall.Walk(start, Journey.Issuer, 4);
        var door = hall.Walk(issuer, Journey.Exit, 4);

        var city = new Area(root, "r2t2");
        var cityStart = city.Ground(city.Point(5827750,"popRanges","QST_WARP_01",Journey.CityPop));
        Check(Vector3.Distance(cityStart,Journey.CityPop) < .5f, "landing floor 419");
        var ticket = city.Point(Journey.Desk.Instance,"eventNpcs","QST_MAIN_PUB",Journey.Desk.Position);
        var normal = city.Point(5583054,"eventNpcs","QST_ENPC_015_HANDLER",Journey.Desk.Position);
        Check(Vector3.Distance(ticket,normal) < .001f, "coincident attendants");
        var desk = Approach(city, cityStart, Journey.Desk);
        Check(Vector3.Distance(desk, ticket) <= 6, "clerk floor");

        var field = new Area(root, "a2f1");
        var arrival = field.Ground(field.Point(5858677,"popRanges","QST_HeaVna111",Journey.QuestPop));
        var other = field.Point(5835987,"popRanges","QST_WARP_01",new(-738.3898f,-105.0891f,463.7454f));
        Check(Vector3.Distance(other,Journey.QuestPop) is > 2.57f and < 2.59f, "public pop");
        Check(Vector3.Distance(arrival,Journey.QuestPop) < .5f, "landing floor 401");
        field.Point(Journey.Contact.Instance,"eventNpcs","QST_HeaVna111",Journey.Contact.Position);
        Check(Vector3.Distance(arrival,Journey.Contact.Position) > 6, "arrival alone is too far");
        var contact = field.Walk(arrival, Journey.Contact, 4);
        field.Point(Journey.Receiver.Instance,"eventNpcs","QST_ENPC_002_HANDLER",Journey.Receiver.Position);
        var receiver = Approach(field, contact, Journey.Receiver);
        Check(Vector3.Distance(receiver, Journey.Receiver.Position) <= 6, "receiver floor");
        Console.WriteLine($"ground offsets 419={cityStart.Y - Journey.CityPop.Y:F3} 401={arrival.Y - Journey.QuestPop.Y:F3}");
        ReplayAt(issuer, door, desk, contact, receiver);
    }
}
