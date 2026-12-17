#if MIST_CHECKS_ONLY
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Server;
using Reimagined.Combat;

namespace Reimagined.OriginalFront;

// Read-only diagnostics. No replacement for Handle, Tick, coordinates or the catalog.
public sealed partial class Bridge
{
    internal TerritoryCatalog MistMaps => territories;
    internal RoomWarpState MistNow => RoomWarpNow();
}

internal static class MistLanding
{
    const string Cache = "state/conversion-cache/territories/";
    const string Markers = "/scene/markers.json", Mesh = "/collision/collision.rcol";
    static readonly Vector3 Waist = Vector3.UnitY * .9f;
    static readonly List<object> checks = [];
    static readonly Dictionary<string,string> hashes = [];
    static string root = "", session = "", view = "";
    static int assertions;

    static void Check(bool value, string label)
    {
        if (!value) throw new InvalidDataException(label);
        assertions++;
    }
    static float[] XYZ(Vector3 p) => [p.X, p.Y, p.Z];
    static string Hash(string path)
    {
        using var stream = File.OpenRead(path);
        return Convert.ToHexString(SHA256.HashData(stream));
    }
    static void Copy(string relative)
    {
        string source = Path.Combine(root, relative), dest = Path.Combine(view, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
        File.Copy(source, dest, false);
        if (relative.StartsWith(Cache, StringComparison.Ordinal))
        {
            hashes.Add(relative, Hash(dest));
            Check(Hash(source) == hashes[relative], $"changed while copying {relative}");
        }
    }

    static void Fixture()
    {
        // Install only the named static files in the fresh project view. A missing peer
        // or either half of a pack must leave the route closed.
        Copy("data/territories/served-index.json");
        Copy("data/territories/geometry-gate.json");
        void Closed(string phase)
        {
            var catalog = TerritoryCatalog.Load(view);
            Check(!catalog.RegisterMistFerry() && catalog.Map(339) is null && catalog.Map(136) is null, phase);
        }
        Copy(Cache + "s1h1" + Markers);
        Copy(Cache + "s1h1" + Mesh);
        Closed("missing field peer");
        Copy(Cache + "s1f2" + Markers);
        Closed("missing field collision");
        Copy(Cache + "s1f2" + Mesh);
        var maps = TerritoryCatalog.Load(view);
        Check(maps.Map(135) is { Kind: "field", BgName: "s1f2" }, "field 135 missing");
        Check(maps.Map(339) == null && maps.Map(136) == null, "no global alias");
        Check(maps.RegisterMistFerry() && maps.RegisterMistFerry() && maps.Map(136) == null, "idempotent, 339 only");

        foreach (var name in new[] { "catalog-manifest", "blackmage-v31", "conjurer-starter", "marauder-starter",
            "archer-starter", "gladiator-starter", "job-promotions", "job-quests", "quest-rewards", "pugilist-starter",
            "lancer-starter", "rogue-starter", "arcanist-starter", "arcanist-rotation" })
            Copy($"data/jobs/{name}.json");
        foreach (var job in "acn arc blm brd cnj drg gla lnc mnk mrd nin pgl pld rog sch smn thm war whm".Split(' '))
        {
            Copy($"data/jobs/generated/{job}/actions.json");
            Copy($"data/jobs/curated/{job}.json");
            Copy($"data/jobs/curated/{job}.kit.json");
            Copy($"data/jobs/strategies/{job}.json");
            if (File.Exists(Path.Combine(root, $"data/jobs/spec-rotations/{job}.json")))
                Copy($"data/jobs/spec-rotations/{job}.json");
        }
        foreach (var name in new[] { "items/items", "items/starter-and-progression", "charamake-tc", "level-health" })
            Copy($"data/original-client/{name}.json");
        foreach (var name in new[] { "dungeons/totorak-study", "dungeons/windcut-quarry", "dungeons/eight-party-drill",
            "job-trials", "story/battle-routes", "travel/field-hunts", "travel/fields", "travel/mounts", "travel/flight" })
            Copy($"config/{name}.json");
    }

    static Vector3 Ground(TerritoryMap map, Vector3 p, float below = 30f) =>
        FieldTerritory.Stand(map.Collision, p, below: below) ?? throw new InvalidDataException($"no floor in {map.TerritoryId} near {p}");

    static void Land(TerritoryMap map, long pop, Vector3 expected)
    {
        var raw = map.Pops[pop].Position;
        var ground = Ground(map, raw);
        Check(Vector3.Distance(raw, expected) < .01f && Vector3.Distance(raw, ground) < 1f, $"pop {pop} mismatch");
        Check(!map.Exits.Any(e => e.Contains(ground + Waist)), $"pop {pop} in exit");
        Check(map.Collision.Mover.CanStandAt(ground), $"pop {pop} cannot stand");
        var directions = new[] { Vector3.UnitX, -Vector3.UnitX, Vector3.UnitZ, -Vector3.UnitZ };
        var moves = directions.Count(d => map.Collision.Mover.Move(ground, d) is { Grounded: true, Blocked: false, Dropped: false } m &&
            Vector3.Distance(m.Position, ground) > .95f && map.Collision.Mover.CanStandAt(m.Position));
        Check(moves > 0, $"pop {pop} no walking direction");
        checks.Add(new { map = map.TerritoryId, pop, marker = XYZ(raw), ground = XYZ(ground), cardinalMoves = moves });
    }

    static List<JsonObject> Send(Bridge b, object m, int ticks = 0)
    {
        b.Handle(JsonSerializer.SerializeToNode(m)!.AsObject());
        for (int i = 0; i < ticks; i++) b.Tick();
        return b.Drain().Select(line => JsonNode.Parse(line)!.AsObject()).ToList();
    }

    static List<JsonObject> Move(Bridge b, Vector3 p) =>
        Send(b, new { type = "pos", x = (double)p.X, y = (double)p.Y, z = (double)p.Z, rot = 0d }, 5);
    static JsonObject[] Zones(List<JsonObject> output) => output.Where(m => (string?)m["type"] == "zone").ToArray();
    static void Ready(Bridge b, int expected)
    {
        Check(b.MistNow.ZonePending, "missing ready guard");
        var wake = Send(b, new { type = "ready" }, 20);
        Check(!b.MistNow.ZonePending && b.MistNow.Territory == expected && Zones(wake).Length == 0, "immediate reverse or wrong ready");
        Check(!b.MistNow.CompletedQuests.Contains(66750), "ferry permission unexpectedly present");
    }

    // Plan every step using production collision. Never use a warp or set the zone in the host.
    static List<Vector3> Route(TerritoryMap map, Vector3 start, TerritoryExit target)
    {
        var mover = map.Collision.Mover;
        var goal = Ground(map, target.Centre, 100);
        Check(target.Contains(goal + Waist), $"trigger {target.InstanceId} above ground");
        var path = new List<Vector3>();
        var p = start;
        for (int i = 0; i < 180 && !target.Contains(p + Waist); i++)
        {
            var v = goal - p;
            v.Y = 0;
            var step = Vector3.Normalize(v) * MathF.Min(.45f, v.Length());
            var m = mover.Move(p, step);
            Check(!m.Dropped && !m.Blocked && m.Grounded && mover.CanStandAt(m.Position) &&
                Vector3.Distance(p, m.Position) >= .01f, $"walk {target.InstanceId} step {i} from {p} to {goal} failed {m}");
            p = m.Position;
            path.Add(p);
        }
        Check(path.Count > 0 && target.Contains(p + Waist), $"did not reach exit {target.InstanceId}");
        return path;
    }

    static void Walk(Bridge b, long exitId, int to, long pop, bool enabled)
    {
        var before = b.MistNow;
        var map = b.MistMaps.Map(before.Territory)!;
        var exit = map.Exits.Single(e => e.InstanceId == exitId);
        Check(exit.DestinationTerritoryId == to && exit.DestinationPopId == pop, $"bad destination {exitId}");
        var start = Ground(map, before.Feet);
        Check(Vector3.Distance(start, before.Feet) < 1 && !exit.Contains(start + Waist), $"bad departure {exitId}");
        var path = Route(map, start, exit);
        JsonObject[] zones = [];
        for (int i = 0; i < path.Count; i++)
        {
            zones = Zones(Move(b, path[i]));
            if (i + 1 < path.Count || !enabled)
                Check(zones.Length == 0 && b.MistNow.Territory == before.Territory &&
                    Vector3.Distance(b.MistNow.Feet, path[i]) < .2f, $"divergent step {exitId}/{i} {b.MistNow.Feet} {path[i]}");
        }
        if (enabled)
        {
            Check(zones.Length == 1 && (int?)zones[0]["territory"] == to && b.MistNow.Territory == to, $"no unique zone {exitId}");
            var packet = zones[0];
            var reported = new Vector3((float)packet["x"]!, (float)packet["y"]!, (float)packet["z"]!);
            var dest = b.MistMaps.Map(to)!;
            var ground = Ground(dest, dest.Pops[pop].Position);
            Check(Vector3.Distance(b.MistNow.Feet, reported) < .05f && Vector3.Distance(ground, reported) < 1f, $"wrong landing {pop}");
            Ready(b, to);
        }
        checks.Add(new { enabled, from = before.Territory, exitId, to, pop, steps = path.Count, start = XYZ(start),
            trigger = XYZ(path[^1]), zones = zones.Length, actual = b.MistNow.Territory, landed = XYZ(b.MistNow.Feet) });
        Console.WriteLine($"walk {before.Territory} exit {exitId} steps={path.Count} zones={zones.Length} now={b.MistNow.Territory} feet={b.MistNow.Feet}");
    }

    static void Replay(bool enabled)
    {
        Environment.SetEnvironmentVariable("OF_HOUSING", enabled ? "1" : null);
        var empty = Path.Combine(session, enabled ? "synthetic-on" : "synthetic-off");
        Check(!Directory.Exists(empty), "must use a fresh synthetic directory");
        using var b = new Bridge(new Args(view, empty, 0, 135, false, 0, true, "Mist", false,
            SpawnDataset: false, ClientTimed: true, NativeMove: true));
        b.Load();
        var entered = Send(b, new { type = "hello" }).Single(m => (string?)m["type"] == "entered");
        Check((int?)entered["territory"] == 135, "wrong field");
        Ready(b, 135);
        var coast = b.MistMaps.Map(135)!;
        var mist = b.MistMaps.Map(339);
        Check((mist != null) == enabled && b.MistMaps.Map(136) == null, "housing/alias guard");
        var forward = coast.Exits.Single(e => e.InstanceId == 4387469);
        Check(forward.ReturnPopId == 4374794, "field return pop");
        if (enabled)
        {
            Check(mist is { Kind: "mist-ferry", BgName: "s1h1", TerritoryId: 339 }, "mist registration");
            Check(mist!.Pops.Keys.Order().SequenceEqual(new long[]{4323020,4664433}), "unexpected arrival exposure");
            Check(mist.Exits.Select(e=>e.InstanceId).Order().SequenceEqual(new long[]{4323017,6066195}), "unexpected exits");
            Check(mist.Exits.All(e => e.DestinationTerritoryId == 135 && e.DestinationPopId == 4374794), "return mapping");
            Land(coast, 4374794, new(594.4913f,61.87566f,-117.8461f));
            Land(mist, 4323020, new(-9.994401f,50.25964f,-139.7558f));
            Land(mist, 4664433, new(-64.06637f,2.066447f,93.60965f));
            var secondary = mist.Exits.Single(e=>e.InstanceId == 6066195);
            Check(secondary.ReturnPopId == 6066198 && !mist.Pops.ContainsKey(6066198), "secondary pop exposed");
            var side = Ground(mist, secondary.Centre);
            Check(secondary.Contains(side + Waist), "secondary trigger unusable");
            checks.Add(new { secondary = secondary.InstanceId, trigger = XYZ(side), secondary.DestinationPopId, scope = "trigger floor" });
        }
        // One explicitly synthetic starting position. The second loop starts from
        // the actual previous host landing, without any repositioning.
        var origin = Ground(coast, coast.Pops[4374794].Position);
        Check(Zones(Move(b, origin)).Length == 0 && Vector3.Distance(b.MistNow.Feet, origin) < .2f, "initial field position");
        Walk(b, 4387469, 339, 4323020, enabled);
        if (!enabled) return;
        Walk(b, 4323017, 135, 4374794, true);
        Walk(b, 4387469, 339, 4323020, true);
        Walk(b, 4323017, 135, 4374794, true);
    }

    // Separate synthetic session. The field pair above never grants a 6066198 arrival.
    // Check motion at 4664433 and the other exit independently of ferry authorization.
    static void Secondary()
    {
        var empty = Path.Combine(session, "synthetic-secondary");
        Check(!Directory.Exists(empty), "secondary directory must be fresh");
        using var b = new Bridge(new Args(view, empty, 0, 339, false, 0, true, "Mist", false,
            SpawnDataset: false, ClientTimed: true, NativeMove: true));
        b.Load();
        var entered = Send(b, new { type = "hello" }).Single(m => (string?)m["type"] == "entered");
        Check((int?)entered["territory"] == 339 && b.MistMaps.Map(136) == null, "incorrect synthetic town");
        Ready(b,339);
        var map = b.MistMaps.Map(339)!;
        var pier = Ground(map,map.Pops[4664433].Position);
        Check(Vector3.Distance(b.MistNow.Feet,pier) < .1f, "synthetic start outside the pier");
        var test = map.Collision.Mover.Move(pier, Vector3.UnitX * .45f);
        Check(test is { Blocked:false, Dropped:false, Grounded:true } && map.Collision.Mover.CanStandAt(test.Position),
            "pier movement refused");
        Check(Zones(Move(b,test.Position)).Length == 0 && Vector3.Distance(b.MistNow.Feet,test.Position) < .05f &&
            Vector3.Distance(pier,b.MistNow.Feet) > .4f, "pier step not accepted");
        checks.Add(new { syntheticPier = XYZ(pier), movedTo = XYZ(b.MistNow.Feet), scope = "no ferry claim" });

        using var markers = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(view,Cache+"s1h1"+Markers)));
        Check(markers.RootElement.GetProperty("territoryTypes").EnumerateArray().Select(t=>t.GetInt32())
            .Order().SequenceEqual(new[]{136,339}), "unexpected shared source");
        var pos = markers.RootElement.GetProperty("markers").GetProperty("popRanges").EnumerateArray()
            .Single(m => m.GetProperty("InstanceId").GetInt64()==6066198).GetProperty("position");
        var raw = new Vector3(pos[0].GetSingle(),pos[1].GetSingle(),pos[2].GetSingle());
        var origin = Ground(map,raw);
        Check(!map.Pops.ContainsKey(6066198) && Vector3.Distance(raw, origin) < 1, "secondary origin");
        // Explicit synthetic placement to start the independent 6066195 exit probe.
        Check(Zones(Move(b,origin)).Length==0 && Vector3.Distance(b.MistNow.Feet, origin)<.05f, "secondary setup");
        checks.Add(new { syntheticPop = 6066198, marker = XYZ(raw), scope = "no inbound route claimed" });
        Walk(b,6066195,135,4374794,true);
    }

    static int Main(string[] args)
    {
        try
        {
            root = Path.GetFullPath(args[0]); session = Path.GetFullPath(args[1]);
            if (!Path.GetDirectoryName(session)!.Equals(Path.Combine(root,"work","e27","suite","results"),StringComparison.OrdinalIgnoreCase)
                || !System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(session), "^mist-landing-[a-f0-9]{32}$"))
                throw new InvalidDataException("unexpected output path");
            view = Path.Combine(session, "view");
            if (Directory.Exists(view)) throw new InvalidDataException("fixture must be fresh");
            foreach (var key in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k =>
                k.StartsWith("OF_", StringComparison.OrdinalIgnoreCase) || k.StartsWith("FFXIV_", StringComparison.OrdinalIgnoreCase)).ToArray())
                Environment.SetEnvironmentVariable(key, null);
            foreach (var key in new[] { "OF_NO_QUESTS", "OF_NO_LOOT", "OF_NO_TRAVEL" })
                Environment.SetEnvironmentVariable(key, "1");
            Fixture();
            Replay(false);
            Replay(true);
            Secondary();
            foreach (var (file, digest) in hashes)
                Check(Hash(Path.Combine(root, file)) == digest, $"{file} changed");
            File.WriteAllText(Path.Combine(session,"result.json"),
                JsonSerializer.Serialize(new { assertions, hashes, checks,
                    sharedBatchWriter=typeof(Reimagined.OriginalFront.BatchWriter).Assembly==typeof(Reimagined.OriginalFront.Bridge).Assembly
                },new JsonSerializerOptions { WriteIndented = true }));
            Console.WriteLine($"PASS assertions={assertions} fullLoops=2 liveClient=false");
            return 0;
        }
        catch (Exception ex)
        {
            Console.WriteLine(ex);
            return 1;
        }
    }
}
#endif
