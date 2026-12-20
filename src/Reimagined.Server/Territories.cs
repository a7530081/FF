using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;

namespace Reimagined.Server;

/// <summary>An original ExitRange: a trigger volume ([-1,1]^3 cube, or unit cylinder, times the instance matrix) and its paired destination.</summary>
public sealed record TerritoryExit(long InstanceId, Matrix4x4 Matrix, Matrix4x4 Inverse, bool Cylinder, int DestinationTerritoryId,
    string? DestinationName, long? DestinationPopId, long? ReturnPopId)
{
    public Vector3 Centre => Matrix.Translation;

    /// <summary>True when the world point lies inside the trigger volume.</summary>
    public bool Contains(Vector3 world)
    {
        var local = Vector3.Transform(world, Inverse);
        if (Math.Abs(local.Y) > 1) return false;
        return Cylinder ? local.X * local.X + local.Z * local.Z <= 1 : Math.Abs(local.X) <= 1 && Math.Abs(local.Z) <= 1;
    }
}

/// <summary>An original PopRange: arrival point. Facing is atan2 of the matrix local +Z axis (x over z).</summary>
public sealed record TerritoryPop(long InstanceId, Vector3 Position, double Facing);

/// <summary>Old SafeTown district frame: world = Centre + R(facing) * local (facing 1 = identity, -1 = half turn).</summary>
public sealed record TownDistrictFrame(string CityId, Vector3 Centre, int Facing, string Source)
{
    public Vector3 ToWorld(Vector3 local) => Facing == -1
        ? new Vector3(Centre.X - local.X, Centre.Y + local.Y, Centre.Z - local.Z)
        : Centre + local;
}

/// <summary>
/// One playable territory: exits and pops from the scene markers (read at startup) and its collision pack (shared,
/// loaded on first use: <see cref="Collision"/> blocks until the pack is read; <see cref="TerritoryCatalog.Prefetch"/>
/// starts it in the background).
/// </summary>
public sealed class TerritoryMap
{
    internal sealed record LocalPassages(IReadOnlyDictionary<long,TerritoryExit> Exits,
        IReadOnlyDictionary<long,TerritoryPop> Pops);
    private readonly TerritoryCollision? collision;
    private readonly Lazy<TerritoryCollision>? source;
    public required int TerritoryId { get; init; }
    public required string BgPath { get; init; }
    public required string BgName { get; init; }
    public TerritoryCollision Collision { get => collision ?? source!.Value; init => collision = value; }
    /// <summary>Lazy collision source (shared per bg by the catalog).</summary>
    public Lazy<TerritoryCollision> CollisionSource { init => source = value; }
    public bool CollisionLoaded => collision is not null || source?.IsValueCreated == true;
    public required IReadOnlyList<TerritoryExit> Exits { get; init; }
    public required IReadOnlyDictionary<long, TerritoryPop> Pops { get; init; }
    // Reviewed, same-map event geometry is not part of the public zone-line graph.
    internal LocalPassages? WaterPassages { get; init; }
    public string? CityId { get; init; }
    /// <summary>How the authority serves it (data/territories/served-index.json): "town", "indoor" or "field".</summary>
    public string Kind { get; init; } = "town";
    public string? PlaceName { get; init; }
    /// <summary>Known geometry-gate failures of the pack (data/territories/geometry-gate.json); served anyway.</summary>
    public IReadOnlyList<string> Defects { get; init; } = [];
}

/// <summary>
/// Territories available to the authority, from data (2026-12-05): every pack listed as served in
/// data/territories/served-index.json (tools/server/build_served_index.py) with collision and scene markers. Towns
/// (TerritoryIntendedUse 0) and indoor/event areas (evt/twn bgs) are town-presence maps; overworld fields (use 1) are
/// field-world maps. Instances (dungeons, raids, quest-battle variants, *fa solo duties) are never served as open maps.
/// Markers are read at startup; collision packs load on first use (lazy, measured: all 32 packs eagerly = 1.1 s and
/// 1.65 GB working set). Toto-Rak 1039 (f1r1) collision stays bound for combat.
/// </summary>
public sealed partial class TerritoryCatalog
{
    public static CombatSceneBinding TotoRak => Reimagined.Combat.CombatScenes.TotoRak;
    public const float CombatGraphRadius = Reimagined.Combat.CombatScenes.GraphRadius;
    public const string ServedIndexPath = "data/territories/served-index.json";
    public const string GeometryGatePath = "data/territories/geometry-gate.json";

    private readonly Dictionary<int, TerritoryMap> maps = [];
    private readonly Dictionary<int, TerritoryMap> fieldMaps = [];
    /// <summary>Open-field territories (seamless field world). Not town maps: exits into them enter the field world.</summary>
    public IReadOnlyDictionary<int, TerritoryMap> FieldMaps => fieldMaps;
    public string ProjectRoot { get; private set; } = "";
    /// <summary>Time to read the served index and every scene marker file (collision is lazy unless eager).</summary>
    public TimeSpan FieldLoadTime { get; private set; }
    private readonly Dictionary<string, Lazy<TerritoryCollision>> collisions = new(StringComparer.Ordinal);
    private readonly Dictionary<string, CombatSceneBinding> combatScenes = new(StringComparer.Ordinal);
    /// <summary>Town and indoor maps (town presence).</summary>
    public IReadOnlyDictionary<int, TerritoryMap> Maps => maps;
    public IReadOnlyDictionary<string, CombatSceneBinding> CombatScenes => combatScenes;
    public TownDistrictFrame? UldahDistrict { get; private set; }
    /// <summary>Original EventNPC placements and the town aethernet (data/territories/npcs).</summary>
    public TerritoryNpcs Npcs { get; private set; } = new();
    /// <summary>Aetherytes, warps, teleport coordinates and quest-granted trips (data/territories/travel-index.json).</summary>
    public TravelBook Travel { get; private set; } = TravelBook.Empty;
    public List<string> Issues { get; } = [];

    /// <summary>Any served map (town, indoor or field) by TerritoryType.</summary>
    public TerritoryMap? Map(int territoryId) => maps.GetValueOrDefault(territoryId) ?? fieldMaps.GetValueOrDefault(territoryId);
    // The Copperbell follow-up fights in a private copy of Ul'dah. Never add the town to FieldMaps.
    public TerritoryMap? QuestBattleHost(int questId,int battleId,int territoryId,int hostId) =>
        (questId,battleId,territoryId,hostId)==(66196,44,274,130)
            ? maps.GetValueOrDefault(130) : fieldMaps.GetValueOrDefault(hostId);

    public IEnumerable<TerritoryMap> AllMaps => maps.Values.Concat(fieldMaps.Values);
    public int CollisionsLoaded => collisions.Values.Count(c => c.IsValueCreated);

    /// <summary>Start loading the collision of this territory and of every served exit destination on a pool thread.</summary>
    public void Prefetch(TerritoryMap map)
    {
        var pending = map.Exits.Select(e => Map(e.DestinationTerritoryId)).Prepend(map).OfType<TerritoryMap>()
            .Where(m => !m.CollisionLoaded).Distinct().ToArray();
        if (pending.Length == 0) return;
        ThreadPool.QueueUserWorkItem(_ =>
        {
            foreach (var m in pending)
                try { _ = m.Collision; } catch (Exception error) when (error is IOException or InvalidDataException) { }
        });
    }

    /// <param name="eager">Load every collision pack now (in parallel) instead of on first use (measurements).</param>
    public static TerritoryCatalog Load(string projectRoot, bool? eager = null)
    {
        eager ??= Environment.GetEnvironmentVariable("FFXIV_TERRITORY_EAGER") == "1";
        var catalog = new TerritoryCatalog { ProjectRoot = projectRoot };
        var root = Path.Combine(projectRoot, "state/conversion-cache/territories");
        var loadWatch = System.Diagnostics.Stopwatch.StartNew();
        Lazy<TerritoryCollision> Pack(string bg)
        {
            if (catalog.collisions.TryGetValue(bg, out var known)) return known;
            var path = Path.Combine(root, bg, "collision/collision.rcol");
            return catalog.collisions[bg] = new Lazy<TerritoryCollision>(() => TerritoryCollision.Load(path, bg), LazyThreadSafetyMode.ExecutionAndPublication);
        }
        var defects = ReadDefects(Path.Combine(projectRoot, GeometryGatePath), catalog.Issues);
        var indexPath = Path.Combine(projectRoot, ServedIndexPath);
        if (File.Exists(indexPath))
        {
            using var index = JsonDocument.Parse(File.ReadAllBytes(indexPath));
            var entries = index.RootElement.GetProperty("territories");
            foreach (var entry in entries.EnumerateObject())
            {
                var bg = entry.Name;
                var e = entry.Value;
                var kind = e.GetProperty("served").ValueKind == JsonValueKind.String ? e.GetProperty("served").GetString()! : null;
                if (kind is null) continue;
                var id = e.GetProperty("territoryId").GetInt32();
                var rcol = Path.Combine(root, bg, "collision/collision.rcol");
                var markers = Path.Combine(root, bg, "scene/markers.json");
                if (!File.Exists(rcol) || !File.Exists(markers)) { catalog.Issues.Add($"{id} {bg}: listed as served but collision or markers missing; not served"); continue; }
                var city = e.TryGetProperty("city", out var c) && c.ValueKind == JsonValueKind.String ? c.GetString() : null;
                var place = e.TryGetProperty("placeName", out var p) && p.ValueKind == JsonValueKind.String ? p.GetString() : null;
                try
                {
                    var map = ReadMap(id, city, markers, Pack(bg), kind, place, defects.GetValueOrDefault(bg) ?? (defects.Count > 0 ? ["geometry-gate not run: pack not in " + GeometryGatePath] : []));
                    if (kind == "field") catalog.fieldMaps[id] = map; else catalog.maps[id] = map;
                }
                catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
                { catalog.Issues.Add($"{id} {bg}: scene markers unreadable ({error.Message}); not served"); }
            }
            // The old main index predates a single reviewed cache. Validate that
            // entry and its paired return in isolation. Never import a whole lane.
            catalog.TryReviewedField398(entries);
            catalog.LoadExpansionMaps();
            // A baked pack the index does not know (stale index): reported, not served.
            var known = entries.EnumerateObject().Select(x => x.Name).ToHashSet(StringComparer.Ordinal);
            known.UnionWith(catalog.AllMaps.Select(m=>m.BgName));
            if (Directory.Exists(root))
                foreach (var dir in Directory.EnumerateDirectories(root).Select(Path.GetFileName).OfType<string>().Order(StringComparer.Ordinal))
                    if (!known.Contains(dir) && File.Exists(Path.Combine(root, dir, "collision/collision.rcol")))
                        catalog.Issues.Add($"{dir}: baked pack missing from {ServedIndexPath} (rerun tools/server/build_served_index.py); not served");
        }
        else catalog.Issues.Add($"{ServedIndexPath} missing; no territories served (run tools/server/build_served_index.py)");
        catalog.FieldLoadTime = loadWatch.Elapsed;
        catalog.Npcs = TerritoryNpcs.Load(projectRoot);
        catalog.Issues.AddRange(catalog.Npcs.Issues);
        catalog.Travel = TravelBook.Load(projectRoot, catalog.Issues);
        var totoRak = Path.Combine(root, TotoRak.BgName, "collision/collision.rcol");
        if (File.Exists(totoRak)) { Pack(TotoRak.BgName); catalog.combatScenes[TotoRak.SceneKey] = TotoRak; }
        else catalog.Issues.Add($"{TotoRak.BgName}: Toto-Rak collision pack missing; combat keeps open geometry");
        if (eager == true)
        {
            var all = catalog.collisions.ToArray();
            Parallel.ForEach(all, pack =>
            {
                try { _ = pack.Value.Value; }
                catch (Exception error) when (error is IOException or InvalidDataException) { lock (catalog.Issues) catalog.Issues.Add($"{pack.Key}: {error.Message}"); }
            });
        }
        var district = Path.Combine(projectRoot, "state/conversion-cache/towns/uldah/district.json");
        if (File.Exists(district))
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(district));
            var centre = document.RootElement.GetProperty("center").EnumerateArray().Select(v => v.GetSingle()).ToArray();
            catalog.UldahDistrict = new TownDistrictFrame("uldah", new Vector3(centre[0], centre[1], centre[2]),
                document.RootElement.TryGetProperty("facing", out var facing) ? facing.GetInt32() : 1,
                "state/conversion-cache/towns/uldah/district.json center/facing (SafeTown.gd frame)");
        }
        else catalog.Issues.Add("uldah: district.json missing; town spawn unavailable");
        return catalog;
    }

    /// <summary>
    /// E24 duty combat world (rule duty-instance-map-v1, implementation_choice; OF_DUTY=1 host only): an instanced duty territory (e.g. Sastasha
    /// 1036, bg s1d1) served as a private field-world map of Kind "instance": baked collision + scene markers of the pack, no respawn, no saved
    /// location (FieldWorlds). Instances stay out of the served index (open maps); only the duty host registers them. False when the pack is missing.
    /// </summary>
    public bool RegisterInstance(int territoryId, string bgName, string? placeName)
    {
        if (RegisterExpansionInstance(territoryId,bgName) is {} accepted) return accepted;
        if (fieldMaps.ContainsKey(territoryId) || maps.ContainsKey(territoryId)) return fieldMaps.TryGetValue(territoryId, out var known) && known.Kind == "instance";
        var root = Path.Combine(ProjectRoot, "state/conversion-cache/territories", bgName);
        var rcol = Path.Combine(root, "collision/collision.rcol");
        var markers = Path.Combine(root, "scene/markers.json");
        if (!File.Exists(rcol) || !File.Exists(markers)) { Issues.Add($"{territoryId} {bgName}: instance pack missing collision or markers; duty combat world unavailable"); return false; }
        if (!collisions.TryGetValue(bgName, out var pack))
            collisions[bgName] = pack = new Lazy<TerritoryCollision>(() => TerritoryCollision.Load(rcol, bgName), LazyThreadSafetyMode.ExecutionAndPublication);
        try
        {
            var map = ReadMap(territoryId, null, markers, pack, "instance", placeName, []);
            // an instance has no zone lines into the open world (leave = the duty host's return)
            fieldMaps[territoryId] = new TerritoryMap { TerritoryId = map.TerritoryId, BgPath = map.BgPath, BgName = map.BgName, CollisionSource = pack,
                Exits = [], Pops = map.Pops, CityId = null, Kind = "instance", PlaceName = placeName, Defects = map.Defects };
            return true;
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
        { Issues.Add($"{territoryId} {bgName}: instance markers unreadable ({error.Message})"); return false; }
    }

    // The duty index need not serve 16 or 830 yet. Terrain alone never registers a duty.
    public bool RegisterFinaleTrial()
    {
        foreach (var id in new[]{1044,1048,1052})
            if (!RegisterInstance(id,"w1d5","70058") || fieldMaps[id].BgName!="w1d5") return false;
        return RegisterFinaleStaging() && FinaleReturn(7,867,1052)!=null;
    }

    // 70058 shares terrain, not combat sessions. Only expose the quest layer's
    // three TC PopRanges. No dungeon exits or unrelated map markers are inherited.
    public bool RegisterFinaleStaging()
    {
        if (fieldMaps.ContainsKey(1053) || !maps.TryGetValue(212,out var sands) || sands.BgName!="w1e6" ||
            !sands.Pops.TryGetValue(4332881,out var home) ||
            !fieldMaps.TryGetValue(1044,out var arena) || arena.Kind!="instance" || arena.BgName!="w1d5" ||
            !collisions.TryGetValue("w1d5",out var pack)) return false;
        if (maps.TryGetValue(1053,out var current))
            return current.Kind=="town" && current.BgName=="w1d5" && current.Pops.Count==3 &&
                current.Pops.ContainsKey(9168838) && current.Pops.ContainsKey(9163576) && current.Pops.ContainsKey(9163577);
        static bool Ground(TerritoryMap map,Vector3 pos) =>
            FieldTerritory.Stand(map.Collision,pos) is {} floor && Math.Abs(floor.Y-pos.Y)<1;
        var positions=new Dictionary<long,TerritoryPop>();
        foreach(var id in new long[]{9168838,9163576,9163577})
        {
            if (!arena.Pops.TryGetValue(id,out var pop) || !Ground(arena,pop.Position)) return false;
            positions.Add(id,pop);
        }
        if (!Ground(sands,home.Position) || !Ground(arena,new(-704,-185.661f,480))) return false;
        maps[1053]=new TerritoryMap { TerritoryId=1053, BgPath=arena.BgPath, BgName=arena.BgName, CollisionSource=pack,
            Exits=[], Pops=positions, CityId=null, Kind="town", PlaceName=null, Defects=arena.Defects };
        return true;
    }

    // Arrival sequences and territory IDs are from the TC script. Which PopRange
    // is used at each stage is inferred from the door and ACTOR5 proximity.
    // QB45 victory: inferred from Warp 131099, with the installed W1F4 collision.
    public (int Territory,TerritoryPop Pop)? IfritReturn(int sequence,int cfc,int source)
    {
        if ((sequence,cfc,source)!=(3,339,275) || !fieldMaps.TryGetValue(146,out var camp) || camp.BgName!="w1f4" ||
            !camp.Pops.TryGetValue(4165046,out var pop) ||
            Vector3.DistanceSquared(pop.Position,new(-70.88f,-25.749f,-568.003f))>1 ||
            FieldTerritory.Stand(camp.Collision,pop.Position) is not {} floor || Math.Abs(floor.Y-pop.Position.Y)>1)
            return null;
        return (146,pop with {Position=floor});
    }

    public (int Territory,TerritoryPop Pop)? FinaleReturn(int sequence,int cfc,int source)
    {
        if (!maps.TryGetValue(1053,out var stage) || !fieldMaps.TryGetValue(source,out var battle) ||
            battle.Kind!="instance" || battle.BgName!="w1d5") return null;
        return (sequence,cfc,source) switch
        {
            (3,16,1044) when stage.Pops.TryGetValue(9168838,out var door) => (1053,door),
            (5,830,1048) when stage.Pops.TryGetValue(9163577,out var actor) => (1053,actor),
            (7,867,1052) when maps.TryGetValue(212,out var sands) && sands.Pops.TryGetValue(4332881,out var home) => (212,home),
            _ => null
        };
    }

    // Opt-in QB65. Only expose the two staging positions, never the host field's exits.
    public bool RegisterEscapeStaging()
    {
        if (fieldMaps.ContainsKey(335) || !fieldMaps.TryGetValue(156,out var field) || field.BgName!="l1f1" ||
            !maps.TryGetValue(130,out var city) || city.BgName!="w1t1" || !city.Pops.TryGetValue(4103351,out var arrival) ||
            !field.Pops.TryGetValue(4304063,out var gate) || !field.Pops.TryGetValue(4305281,out var tower)) return false;
        if (maps.TryGetValue(335,out var existing)) return existing.Kind=="town" && existing.BgName=="l1f1" &&
            existing.Pops.Count==2 && existing.Pops.ContainsKey(4304063) && existing.Pops.ContainsKey(4305281);
        static bool Ground(TerritoryMap map,TerritoryPop pop) =>
            FieldTerritory.Stand(map.Collision,pop.Position) is {} floor && Math.Abs(floor.Y-pop.Position.Y)<1;
        if (!Ground(field,gate) || !Ground(field,tower) || !Ground(city,arrival)) return false;
        maps[335]=new TerritoryMap { TerritoryId=335, BgPath=field.BgPath, BgName=field.BgName, Collision=field.Collision,
            Exits=[], Pops=new[]{gate,tower}.ToDictionary(p=>p.InstanceId), CityId=null, Kind="town",
            PlaceName=field.PlaceName, Defects=field.Defects };
        return true;
    }

    public (int Territory,TerritoryPop Pop)? EscapeDestination(int seq,int source,Vector3 feet,bool won=false)
    {
        if (!maps.TryGetValue(335,out var fort)) return null;
        if (won) return seq==6 && source==335 && maps.TryGetValue(130,out var city) &&
            city.Pops.TryGetValue(4103351,out var arrival) ? (130,arrival) : null;
        if (source==156 && seq is >=2 and <=5 && Vector3.Distance(feet,new(-358.2322f,-16.2483f,-481.1271f))<=8 &&
            fort.Pops.TryGetValue(seq==5 ? 4305281 : 4304063,out var gate)) return (335,gate);
        if (source==335 && seq==5 && Vector3.Distance(feet,new(-495.9526f,-3.767937f,-288.1594f))<=8 &&
            fort.Pops.TryGetValue(4305281,out var tower)) return (335,tower);
        return null;
    }

    // The quest staging area shares r1fa terrain with the arena but has no combat world.
    public bool RegisterGarudaStaging()
    {
        if (!fieldMaps.TryGetValue(1047,out var arena) || arena.Kind!="instance" || arena.BgName!="r1fa" ||
            fieldMaps.ContainsKey(331) || !collisions.TryGetValue("r1fa",out var pack)) return false;
        if (maps.TryGetValue(331,out var existing)) return existing.Kind=="town" && existing.BgName=="r1fa";
        if (FieldTerritory.Stand(arena.Collision,new(-110.703f,6.36321f,-36.2384f)) is not {} floor ||
            Math.Abs(floor.Y-6.36321f)>1) return false;
        maps[331]=new TerritoryMap { TerritoryId=331, BgPath=arena.BgPath, BgName=arena.BgName, CollisionSource=pack,
            Exits=[], Pops=arena.Pops, CityId=null, Kind="town", PlaceName=arena.PlaceName, Defects=arena.Defects };
        return true;
    }

    private readonly Dictionary<int, int> openingCities = [];
    /// <summary>E26-opening: opening TerritoryType -> the city TerritoryType of the same bg pack (only what RegisterOpening accepted).</summary>
    public IReadOnlyDictionary<int, int> OpeningCities => openingCities;

    /// <summary>
    /// E26-opening (OF_OPENING=1 rules host only; rule opening-territory-map-v1, implementation_choice): the opening TerritoryType of a
    /// starting city (181 / 182 / 183, TerritoryIntendedUse 6; data/original-client/opening/territories.json) served as its own town-presence
    /// map of Kind "opening". It is the same bg pack as the city, so it shares the city map's collision pack and PopRanges; it has no
    /// exits (a character cannot walk out; the host moves it to the city). Never part of the served index: Load does not register it,
    /// so every other host and the default original-client host are unchanged. False when the city map is not a served town or the
    /// id is already taken.
    /// </summary>
    public bool RegisterOpening(int openingTerritoryId, int cityTerritoryId)
    {
        if (openingCities.TryGetValue(openingTerritoryId, out var known)) return known == cityTerritoryId;
        if (maps.ContainsKey(openingTerritoryId) || fieldMaps.ContainsKey(openingTerritoryId)) { Issues.Add($"{openingTerritoryId}: opening territory id is already a served map; not registered"); return false; }
        if (!maps.TryGetValue(cityTerritoryId, out var city) || city.Kind != "town" || !collisions.TryGetValue(city.BgName, out var pack))
        { Issues.Add($"{openingTerritoryId}: city map {cityTerritoryId} is not a served town; opening territory not registered"); return false; }
        maps[openingTerritoryId] = new TerritoryMap { TerritoryId = openingTerritoryId, BgPath = city.BgPath, BgName = city.BgName, CollisionSource = pack,
            Exits = [], Pops = city.Pops, CityId = city.CityId, Kind = "opening", PlaceName = city.PlaceName, Defects = city.Defects };
        openingCities[openingTerritoryId] = cityTerritoryId;
        return true;
    }

    /// <summary>FAIL lines of tools/server/run_geometry_gate.py per bg, as defect strings.</summary>
    private static Dictionary<string, string[]> ReadDefects(string path, List<string> issues)
    {
        var result = new Dictionary<string, string[]>(StringComparer.Ordinal);
        if (!File.Exists(path)) { issues.Add($"{GeometryGatePath} missing; no known defects listed (run tools/server/run_geometry_gate.py)"); return result; }
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            foreach (var pack in document.RootElement.GetProperty("packs").EnumerateObject())
            {
                if (pack.Value.TryGetProperty("ran", out var ran) && ran.ValueKind == JsonValueKind.False)
                {
                    result[pack.Name] = ["geometry-gate not run: " + (pack.Value.TryGetProperty("reason", out var why) ? why.GetString() : "unknown")];
                    continue;
                }
                result[pack.Name] = pack.Value.TryGetProperty("failures", out var failures)
                    ? failures.EnumerateArray().Select(f => "geometry-gate " + f.GetProperty("kind").GetString() + ": " + f.GetProperty("line").GetString()).ToArray()
                    : [];
            }
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException)
        { issues.Add($"{GeometryGatePath}: {error.Message}"); }
        return result;
    }

    /// <summary>Opt-in Mist ferry with both exits grounded before the town is published.</summary>
    // Mist shares s1h1 with test territory 136. Never change the global index or register 136.
    // The walking entrance is independent of the ferry quest. Only expose its PopRange
    // when the exact paired exit exists and arrival cannot cause an immediate return.
    public bool RegisterMistFerry()
    {
        const string bg = "s1h1";
        if (maps.TryGetValue(339, out var existing))
            return existing.Kind=="mist-ferry" && existing.BgName==bg && existing.Pops.ContainsKey(4664433) && existing.Pops.Keys.All(id=>id is 4664433 or 4323020);
        if (fieldMaps.ContainsKey(339) || !fieldMaps.TryGetValue(135, out var coast) ||
            coast.BgName!="s1f2" || !coast.Pops.TryGetValue(4374794, out var back)) return false;
        var root=Path.Combine(ProjectRoot,"state/conversion-cache/territories",bg);
        var markers=Path.Combine(root,"scene/markers.json");
        var path=Path.Combine(root,"collision/collision.rcol");
        if (!File.Exists(markers) || !File.Exists(path)) return false;
        try
        {
            var source=new Lazy<TerritoryCollision>(()=>TerritoryCollision.Load(path,bg));
            var town=ReadMap(339,null,markers,source,"mist-ferry","海霧村",[]);
            if (town.BgPath!="bg/ffxiv/sea_s1/hou/s1h1" || !town.Pops.TryGetValue(4664433,out var ferry) ||
                !(Vector3.Distance(ferry.Position,new Vector3(-64.066f,2.066f,93.610f))<0.01f) ||
                !town.Exits.Select(e=>e.InstanceId).SequenceEqual(new long[]{4323017,6066195}) ||
                town.Exits.Any(e=>e.DestinationTerritoryId!=135 || e.DestinationPopId!=4374794 ||
                    FieldTerritory.Stand(town.Collision,e.Centre) is not { } floor ||
                    !e.Contains(floor+Vector3.UnitY*0.9f)) ||
                FieldTerritory.Stand(coast.Collision,back.Position) is null ||
                FieldTerritory.Stand(town.Collision,ferry.Position) is not { } landing ||
                !(Vector3.Distance(landing,ferry.Position)<1f)) return false;
            var arrivals=new Dictionary<long,TerritoryPop>{{4664433,ferry}};
            var entrances=coast.Exits.Where(e=>e.DestinationTerritoryId==339 && e.DestinationPopId==4323020).ToArray();
            if (entrances is [{InstanceId:4387469,ReturnPopId:4374794}] &&
                town.Pops.TryGetValue(4323020,out var walk) &&
                Vector3.Distance(walk.Position,new Vector3(-9.994401f,50.25964f,-139.7558f))<0.01f &&
                FieldTerritory.Stand(town.Collision,walk.Position) is {} arrival &&
                Vector3.Distance(arrival,walk.Position)<1f &&
                !town.Exits.Any(e=>e.Contains(arrival+Vector3.UnitY*0.9f)) &&
                FieldTerritory.Stand(coast.Collision,back.Position) is {} returned &&
                !entrances[0].Contains(returned+Vector3.UnitY*0.9f))
                arrivals.Add(4323020,walk);
            maps.Add(339,new TerritoryMap { TerritoryId=339,BgPath=town.BgPath,BgName=bg,
                CollisionSource=source,Exits=town.Exits,Pops=arrivals,
                Kind=town.Kind,PlaceName=town.PlaceName });
            return true;
        }
        catch (Exception ex) when (ex is IOException or InvalidDataException or JsonException or InvalidOperationException
            or KeyNotFoundException or FormatException or ArgumentException or UnauthorizedAccessException)
        {
            Issues.Add($"Mist ferry unavailable: {ex.Message}");
            return false;
        }
    }

    /// <summary>Test/legacy shape: a map over an already-loaded collision.</summary>
    internal static TerritoryMap ReadMap(int id, string? city, string markersPath, TerritoryCollision collision) =>
        ReadMap(id, city, markersPath, new Lazy<TerritoryCollision>(collision), "town", null, []);

    private static TerritoryMap ReadMap(int id, string? city, string markersPath, Lazy<TerritoryCollision> collision, string kind, string? place,
        IReadOnlyList<string> defects)
    {
        using var document = JsonDocument.Parse(File.ReadAllBytes(markersPath));
        var root = document.RootElement;
        var marks = root.GetProperty("markers");
        var exits = new List<TerritoryExit>();
        foreach (var exit in marks.GetProperty("exits").EnumerateArray())
        {
            var matrix = ReadMatrix(exit.GetProperty("matrix"));
            if (!Matrix4x4.Invert(matrix, out var inverse)) continue;
            var destination = exit.GetProperty("destination");
            var shape = exit.TryGetProperty("trigger", out var trigger) && trigger.ValueKind == JsonValueKind.Object &&
                trigger.TryGetProperty("shape", out var s) ? s.GetString() ?? "" : "";
            long? pop = destination.TryGetProperty("popRange", out var popRange) && popRange.ValueKind == JsonValueKind.Object
                ? popRange.GetProperty("InstanceId").GetInt64() : null;
            exits.Add(new TerritoryExit(exit.GetProperty("InstanceId").GetInt64(), matrix, inverse,
                shape.Contains("Cylinder", StringComparison.OrdinalIgnoreCase), destination.GetProperty("territoryType").GetInt32(),
                destination.TryGetProperty("placeName", out var name) ? name.GetString() : null, pop,
                destination.TryGetProperty("returnInstanceId", out var ret) && ret.TryGetInt64(out var r) ? r : null));
        }
        var pops = new Dictionary<long, TerritoryPop>();
        // s1fa has no PopRange. Its trial uses the duty marker and returns via DutyHost.
        // Keep the required property for every other map, and reject malformed arrays.
        bool emptyArena = kind=="instance" && id==1046 && root.GetProperty("bg").GetString()=="bg/ffxiv/sea_s1/fld/s1fa"
            && !marks.TryGetProperty("popRanges",out _);
        foreach (var pop in emptyArena ? Enumerable.Empty<JsonElement>() : marks.GetProperty("popRanges").EnumerateArray())
        {
            var m = pop.GetProperty("matrix").EnumerateArray().Select(v => v.GetSingle()).ToArray();
            pops[pop.GetProperty("InstanceId").GetInt64()] = new TerritoryPop(pop.GetProperty("InstanceId").GetInt64(),
                new Vector3(m[12], m[13], m[14]), Math.Atan2(m[8], m[10]));
        }
        var bg = root.GetProperty("bg").GetString()!;
        return new TerritoryMap { TerritoryId = id, BgPath = bg, BgName = bg[(bg.LastIndexOf('/') + 1)..], CollisionSource = collision,
            Exits = exits.OrderBy(e => e.InstanceId).ToArray(), Pops = pops, CityId = city, Kind = kind, PlaceName = place, Defects = defects };
    }

    private static Matrix4x4 ReadMatrix(JsonElement element)
    {
        var m = element.EnumerateArray().Select(v => v.GetSingle()).ToArray();
        // Row-vector convention (world = local * M, translation in the last row) is System.Numerics' own.
        return new Matrix4x4(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9], m[10], m[11], m[12], m[13], m[14], m[15]);
    }

    /// <summary>The collision pack of a bg (loads it on first use), or null when the pack is not known.</summary>
    public TerritoryCollision? Collision(string bgName)
    {
        if (!collisions.TryGetValue(bgName, out var pack)) return null;
        try { return pack.Value; }
        catch (Exception error) when (error is IOException or InvalidDataException) { lock (Issues) Issues.Add($"{bgName}: {error.Message}"); return null; }
    }

    /// <summary>
    /// Original-collision geometry for a route, or null to keep its legacy geometry. Every actor spawn and every
    /// configured enemy placement (including phase and attack spawns) must be standable; otherwise the route keeps
    /// its legacy geometry and the exact failing placements are reported in <paramref name="problems"/>.
    /// </summary>
    public PcbCombatGeometry? CombatGeometry(EncounterSet route, List<string>? problems = null)
    {
        if (route.Bounds is not null || !combatScenes.TryGetValue(route.SceneKey, out var scene) ||
            Collision(scene.BgName) is not { } collision) return null;
        var geometry = new PcbCombatGeometry(collision, scene.Origin);
        var invalid = InvalidPlacements(route, geometry).ToArray();
        if (invalid.Length == 0) return geometry;
        problems?.AddRange(invalid);
        return null;
    }

    /// <summary>The bound scene when the route actually runs on original collision (placements valid), else null.</summary>
    public CombatSceneBinding? CombatSceneFor(EncounterSet route) =>
        CombatGeometry(route) is not null ? combatScenes[route.SceneKey] : null;

    public static IEnumerable<string> InvalidPlacements(EncounterSet route, PcbCombatGeometry geometry)
    {
        for (var i = 0; i < route.ActorSpawns.Count; i++)
            if (!geometry.CanStand(route.ActorSpawns[i]))
                yield return $"{route.Dungeon.Id} actorSpawns[{i}] ({route.ActorSpawns[i].X},{route.ActorSpawns[i].Z}) is not standable on {geometry.Territory.Name}";
        foreach (var stage in route.Stages)
        foreach (var enemy in stage.Enemies.SelectMany(Expand))
            if (!geometry.CanStand(enemy.Position))
                yield return $"{route.Dungeon.Id} {stage.Id} {enemy.Id} ({enemy.Position.X},{enemy.Position.Z}) is not standable on {geometry.Territory.Name}";
    }

    /// <summary>Configured enemy placements, including phase spawns and attack spawns that use their own position.</summary>
    public static IEnumerable<EnemyDefinition> Expand(EnemyDefinition enemy)
    {
        yield return enemy;
        foreach (var child in (enemy.Phases ?? []).SelectMany(phase => phase.Spawns).SelectMany(Expand)) yield return child;
        foreach (var attack in (enemy.Attacks ?? []).Concat((enemy.Phases ?? []).SelectMany(phase => phase.ReplaceAttacks ?? [])))
            if (attack.SpawnOnResolve is { } spawn && !attack.SpawnAtTarget)
                foreach (var child in Expand(spawn)) yield return child;
    }

    /// <summary>Start the background walk-graph builds for bound combat scenes (around every route's spawns and enemies).</summary>
    public void StartCombatGraphs(IEnumerable<EncounterSet> routes)
    {
        foreach (var group in routes.Where(route => route.Bounds is null && combatScenes.ContainsKey(route.SceneKey))
                     .GroupBy(route => combatScenes[route.SceneKey]))
        {
            if (Collision(group.Key.BgName) is not { } collision) continue;
            collision.StartWalkGraph(CombatGraphStarts(group.Key, group), CombatGraphRadius);
        }
    }

    public static Vector3[] CombatGraphStarts(CombatSceneBinding scene, IEnumerable<EncounterSet> routes) => routes
        .SelectMany(route => route.ActorSpawns.Concat(route.Stages.SelectMany(stage => stage.Enemies.SelectMany(Expand)).Select(e => e.Position)))
        .Select(p => new Vector3((float)p.X + scene.Origin.X, (float)p.Y + scene.Origin.Y + 0.5f, (float)p.Z + scene.Origin.Z))
        .Distinct().ToArray();
}
