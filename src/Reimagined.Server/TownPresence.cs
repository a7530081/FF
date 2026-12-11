using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed record TerritoryPointView(double X, double Y, double Z);
/// <summary>
/// An original ExitRange as the client should treat it. Action: "transfer" (server moves the character to the paired
/// PopRange of a baked territory), "territory" (server starts the seamless field world at the paired PopRange of an
/// open-field territory; ServerState.World), "field" (server performs the legacy field entry for FieldZoneId) or
/// "unavailable" (destination not built; entering does nothing). Status carries the reason of the last refused attempt.
/// </summary>
public sealed record TerritoryExitView(long InstanceId, int DestinationTerritoryId, string? DestinationName, string Action,
    int? FieldZoneId, TerritoryPointView Centre, double Distance, bool Inside, string? Status = null);
public sealed record TerritoryPersonView(string Id, string Name, string JobId, string Weapon, double X, double Y, double Z,
    double Facing, bool Moving, CharacterAppearance Appearance, IReadOnlyDictionary<string, string> Equipment,
    IReadOnlyDictionary<string, string> WornAppearances);
/// <summary>A town service point at an original placement (world metres; interaction is planar distance within Range).
/// NpcId = ENpcBase row (Aetheryte row for the aetheryte), InstanceId = LGB instance, Yaw radians about Y.</summary>
public sealed record TerritoryStationView(string Id, TerritoryPointView Position, double Range, bool InRange, int NpcId = 0, long InstanceId = 0,
    string? Name = null, string? Title = null, double Yaw = 0, IReadOnlyList<string>? Functions = null, string? Source = null);
/// <summary>An original town station: the NPC (or aetheryte) and the interaction radius from the reachable side.</summary>
public sealed record TownStation(string Id, int NpcId, long InstanceId, double Range, string Source);
public sealed record TerritoryDistrictView(string CityId, TerritoryPointView Centre, int Facing, string Source);
/// <summary>Server-authoritative town location snapshot. Coordinates are FFXIV world metres, Y up; facing = atan2(x,z) radians.</summary>
public sealed record TerritoryView(int TerritoryId, string Bg, string BgName, string Frame, double Speed,
    TerritoryPersonView Self, IReadOnlyList<TerritoryPersonView> People, IReadOnlyList<TerritoryExitView> Exits,
    TerritoryExitView? NearestExit, TerritoryExitView? OccupiedExit, IReadOnlyList<TerritoryStationView> Stations,
    TerritoryDistrictView? District, long InputUntil, long SnapshotTick, long LoadingUntil = 0, bool Loading = false,
    IReadOnlyList<TerritoryNpcView>? Npcs = null, IReadOnlyList<TerritoryAethernetView>? Aethernet = null,
    string Kind = "town", string? PlaceName = null, IReadOnlyList<string>? Defects = null, TravelView? Travel = null);

/// <summary>
/// Server-authoritative presence of characters standing in baked town territories (Ul'dah 130/131 today).
/// Movement uses the shared <see cref="CharacterMover"/> rule at <see cref="CombatWorld.OnFootSpeed"/>. Entering an
/// ExitRange transfers to the paired PopRange (baked destination), performs the existing field entry (field zones)
/// or is reported unavailable. Positions persist per character (Career.TownLocation). Single-threaded: callers hold
/// the authority gate. Designed so a field territory can host occupants and in-place combat the same way next.
/// </summary>
public sealed class TownPresence
{
    public const int InputTicks = 24;                // same expiry as field-move
    /// <summary>Client loading hold after arriving in a town territory (same rule as the field world): moves are dropped
    /// until `territory-ready` or <see cref="FieldWorlds.LoadingHoldTicks"/>. In-process checks without a client turn it off.</summary>
    public bool ClientLoadingHold { get; set; } = true;
    public const double StationRange = 2.5;          // SafeTown.INTERACTION_RANGE
    public const int IdleTicks = 60 * 60;            // presence without any state/command for 60 s is removed (position kept)
    public const int SaveWhileMovingTicks = 60 * 10; // periodic save while walking (hard-kill protection)
    /// <summary>SafeTown.SPAWN (district-local) and facing toward the gate (-Z).</summary>
    public static readonly Vector3 SpawnLocal = new(0, 0, 5);
    public const double SpawnFacing = Math.PI;
    /// <summary>Momodi stands behind the Quicksand counter: interaction from the reachable (customer) side within 4 m planar.
    /// Measured: the nearest reachable floor is 1.77 m in front of her (mover grid flood from Papashan's spot, 0.25 m cells;
    /// 184 reachable cells within 4 m). Same value as the story runtime's StoryBook.ReachRange.</summary>
    public const double CounterRange = 4.0;
    /// <summary>Ul'dah (130) stations at original placements (data/territories/npcs/w1t1.json, station-proposals.json,
    /// docs/territory-npcs.md). Replaces the invented SafeTown points (2026-12-05).</summary>
    public static readonly TownStation[] UldahStations =
    [
        new("quest", 1001353, 3146810, CounterRange, "ENpc 莫莫蒂 (流沙屋總管), Level 3146810; issuer/target of the Ul'dah MSQ hub"),
        new("guild", 1001310, 2453765, StationRange, "ENpc 帕帕斯, Level 2453765; CustomTalk RegWikAdvGuild_00059 (adventurers' guild counter)"),
        new("gear", 1004417, 4067692, StationRange, "ENpc 勞力士 (阿修迦納貿易公司), Level 4067692; the reachable Lv1 equipment GilShops"),
        new("route", 1001978, 3643138, StationRange, "ENpc 米米古恩 (陸行鳥廄), Level 3643138; ChocoboTaxiStand and fare transport to 141"),
        new("aetheryte", 9, 3885037, TerritoryNpcs.AetheryteRange, "Aetheryte row 9 crystal, marker 3885037 (LVD_aetheryte_01)"),
    ];

    private sealed class Occupant
    {
        public required string Id;
        public required string Owner;
        public required TerritoryMap Map;
        public string Name = "", Job = "", Weapon = "";
        public CharacterAppearance Appearance = new();
        public IReadOnlyDictionary<string, string> Equipment = new Dictionary<string, string>(), Worn = new Dictionary<string, string>();
        public Vector3 Feet;
        public double Facing, Dx, Dz;
        public long InputUntil, LastSeen, LastSaveTick, LoadingUntil;
        public bool Moved, Armed, Unsaved;
        /// <summary>False while the feet are mid-descent (last mover result not grounded): settled every tick, saved once landed.</summary>
        public bool Grounded = true;
        public long? Inside;
        public long? StatusExit;
        public string? Status;
    }

    private readonly TerritoryCatalog catalog;
    private readonly RunService runs;
    private readonly FieldTravel travel;
    private readonly FieldWorlds? fields;
    private readonly SortedDictionary<string, Occupant> occupants = new(StringComparer.Ordinal);
    private readonly Dictionary<int, TerritoryStationView[]> stationCache = [];

    public TownPresence(TerritoryCatalog catalog, RunService runs, FieldTravel travel, FieldWorlds? fields = null)
    {
        this.catalog = catalog; this.runs = runs; this.travel = travel; this.fields = fields;
    }

    public int Count => occupants.Count;
    public bool Present(string characterId) => occupants.ContainsKey(characterId);

    /// <summary>Authoritative town positions of the characters present (owner, id, territory, feet).</summary>
    public IEnumerable<(string Owner, string Id, int Territory, Vector3 Feet)> Positions() =>
        occupants.Values.Select(o => (o.Owner, o.Id, o.Map.TerritoryId, o.Feet));

    public bool TryPosition(string characterId, out int territory, out Vector3 feet)
    {
        territory = 0; feet = default;
        if (!occupants.TryGetValue(characterId, out var o)) return false;
        territory = o.Map.TerritoryId; feet = o.Feet;
        return true;
    }

    private TerritoryTravel? travelCommands;
    /// <summary>Teleport / warp / territory-go commands over this presence and the field world.</summary>
    public TerritoryTravel Travel => travelCommands ??= new TerritoryTravel(catalog, runs, this, fields, travel);

    /// <summary>
    /// The town a career's presence starts in (first spawn only; a saved location in any served town or indoor map wins):
    /// Ul'dah 130 with the SafeTown district frame; any other city the served town that holds its aetheryte (travel data),
    /// else its lowest served town. Null when the origin city has no served town.
    /// </summary>
    public TerritoryMap? HomeMap(Career career)
    {
        var city = career.OriginTownId ?? "uldah";
        if (city == "uldah" && catalog.UldahDistrict is not null && catalog.Maps.TryGetValue(130, out var uldah)) return uldah;
        return catalog.Travel.Aetherytes.Values.OrderBy(a => a.AetheryteId).Select(a => catalog.Maps.GetValueOrDefault(a.TerritoryId))
                   .FirstOrDefault(m => m is { Kind: "town" } && m.CityId == city)
               ?? catalog.Maps.Values.Where(m => m.Kind == "town" && m.CityId == city).OrderBy(m => m.TerritoryId).FirstOrDefault();
    }

    /// <summary>First spawn in a town map: the Ul'dah SafeTown spawn in 130, else the map's aetheryte PopRange (or its default arrival).</summary>
    public Vector3? SpawnPoint(TerritoryMap map) => Spawn(map)?.Feet;

    private (Vector3 Feet, double Facing)? Spawn(TerritoryMap map)
    {
        if (map.TerritoryId == 130 && catalog.UldahDistrict is { } district)
        {
            var world = district.ToWorld(SpawnLocal);
            return (Ground(map, world) ?? world, SpawnFacing);
        }
        return Travel.ArrivalFor(map);
    }

    public bool Loading(string characterId, long tick) => occupants.TryGetValue(characterId, out var o) && tick < o.LoadingUntil;

    /// <summary>Remove a presence without saving its position (travel stored the destination already).</summary>
    public void Drop(string characterId) => occupants.Remove(characterId);

    /// <summary>Put the character at a point of a served town/indoor map (travel arrival): loading hold, position saved.</summary>
    public void Place(Career career, TerritoryMap map, Vector3 feet, double facing, long tick)
    {
        occupants.Remove(career.CharacterId);
        var me = new Occupant { Id = career.CharacterId, Owner = career.OwnerId, Map = map, Feet = feet, Facing = facing, LastSeen = tick,
            LastSaveTick = tick, Unsaved = true, LoadingUntil = ClientLoadingHold ? tick + FieldWorlds.LoadingHoldTicks : tick, InputUntil = tick };
        me.Inside = InsideExit(me)?.InstanceId;
        me.Armed = me.Inside is null;
        me.Name = career.DisplayName; me.Job = career.SelectedJobId; me.Weapon = career.Equipment.GetValueOrDefault("weapon") ?? "";
        me.Appearance = career.Appearance; me.Equipment = career.Equipment; me.Worn = career.WornAppearances;
        occupants.Add(me.Id, me);
        catalog.Prefetch(map);
        Persist(me, force: true, tick);
    }

    /// <summary>Snapshot for a character in town (creates its presence on first use), or null without a baked town.</summary>
    public TerritoryView? View(Career career, long tick)
    {
        var me = Ensure(career, tick);
        return me is null ? null : Describe(me, tick);
    }

    /// <summary>Set the walking input (world XZ direction, clamped to unit length). False when not standing in a town territory.</summary>
    public bool Move(Career career, double x, double z, long tick)
    {
        if (!double.IsFinite(x) || !double.IsFinite(z)) return false;
        var me = Ensure(career, tick);
        if (me is null) return false;
        if (tick < me.LoadingUntil) { me.Dx = me.Dz = 0; return true; } // loading hold: a carried or early move is dropped
        me.Dx = Math.Clamp(x, -1, 1);
        me.Dz = Math.Clamp(z, -1, 1);
        me.InputUntil = tick + InputTicks;
        return true;
    }

    /// <summary>The client finished loading this territory (`territory-ready`). False when not standing in a town territory.</summary>
    public bool Ready(Career career, long tick)
    {
        var me = Ensure(career, tick);
        if (me is null) return false;
        me.LoadingUntil = Math.Min(me.LoadingUntil, tick);
        me.Dx = me.Dz = 0;
        return true;
    }

    private Occupant? Ensure(Career career, long tick)
    {
        if (career.ActiveRunId is not null || travel.Present(career.CharacterId) || fields?.Present(career.CharacterId) == true)
        { Leave(career.CharacterId); return null; }
        if (!occupants.TryGetValue(career.CharacterId, out var me))
        {
            TerritoryMap? map = null;
            Vector3? feet = null;
            var facing = SpawnFacing;
            // A saved location in any served town or indoor map is honoured (travel can leave a character in another city).
            if (career.TownLocation is { } saved && catalog.Maps.TryGetValue(saved.TerritoryId, out var savedMap))
            {
                var point = new Vector3((float)saved.X, (float)saved.Y, (float)saved.Z);
                if (Ground(savedMap, point) is { } grounded && savedMap.Collision.Mover.CanStandAt(grounded))
                { map = savedMap; feet = grounded; facing = saved.Facing; }
                else if (Spawn(savedMap) is { } arrival) { map = savedMap; feet = arrival.Feet; facing = arrival.Facing; }
            }
            if (map is null)
            {
                map = HomeMap(career);
                if (map is null || Spawn(map) is not { } spawn) return null;
                feet = spawn.Feet; facing = spawn.Facing;
            }
            me = new Occupant { Id = career.CharacterId, Owner = career.OwnerId, Map = map, Feet = feet!.Value, Facing = facing,
                LastSaveTick = tick, Unsaved = career.TownLocation is null, LoadingUntil = ClientLoadingHold ? tick + FieldWorlds.LoadingHoldTicks : tick };
            me.Inside = InsideExit(me)?.InstanceId;
            me.Armed = me.Inside is null;
            occupants.Add(me.Id, me);
            catalog.Prefetch(map);
        }
        me.LastSeen = tick;
        me.Name = career.DisplayName; me.Job = career.SelectedJobId; me.Weapon = career.Equipment.GetValueOrDefault("weapon") ?? "";
        me.Appearance = career.Appearance; me.Equipment = career.Equipment; me.Worn = career.WornAppearances;
        return me;
    }

    /// <summary>Remove a character's presence (run, field, disconnect), persisting its position first.</summary>
    public void Leave(string characterId)
    {
        if (!occupants.Remove(characterId, out var me)) return;
        Persist(me, force: false);
    }

    /// <summary>Persist a present character's unsaved position now (before a command that may start a run or field visit).</summary>
    public void Persist(string characterId)
    {
        if (occupants.TryGetValue(characterId, out var me)) Persist(me, force: false);
    }

    /// <summary>Persist every present character (host shutdown).</summary>
    public void PersistAll()
    {
        foreach (var me in occupants.Values) Persist(me, force: false);
    }

    public void Tick(long tick)
    {
        foreach (var me in occupants.Values.ToArray())
        {
            if (tick - me.LastSeen > IdleTicks) { Leave(me.Id); continue; }
            if (tick > me.InputUntil || tick < me.LoadingUntil) { me.Dx = me.Dz = 0; }
            var wasMoving = me.Moved;
            me.Moved = false;
            var length = Math.Sqrt(me.Dx * me.Dx + me.Dz * me.Dz);
            var wasGrounded = me.Grounded;
            var mover = me.Map.Collision.Mover;
            if (length > 1e-6)
            {
                var scale = Math.Max(1, length);
                var step = CombatWorld.OnFootSpeed / CombatWorld.TicksPerSecond / scale;
                var result = mover.Move(me.Feet, new Vector3((float)(me.Dx * step), 0, (float)(me.Dz * step)));
                me.Facing = Math.Atan2(me.Dx, me.Dz);
                if (Math.Abs(result.Position.X - me.Feet.X) + Math.Abs(result.Position.Z - me.Feet.Z) > 1e-5f)
                {
                    me.Feet = result.Position;
                    me.Moved = true;
                    me.Unsaved = true;
                }
                else if (Math.Abs(result.Position.Y - me.Feet.Y) > 1e-5f) { me.Feet = result.Position; me.Unsaved = true; } // mid-air, blocked sideways
                me.Grounded = result.Grounded;
            }
            else if (!me.Grounded)
            {
                // Mid-descent with no input: continue the step-down (CharacterMover.Settle), Y-only and small sideways changes.
                var settle = mover.Settle(me.Feet, mover.Settings.DescentSlope * (float)(CombatWorld.OnFootSpeed / CombatWorld.TicksPerSecond));
                var changed = Vector3.DistanceSquared(settle.Position, me.Feet) > 1e-10f;
                if (changed) { me.Feet = settle.Position; me.Unsaved = true; }
                // No ground within reach (or blocked): nothing more to settle; treat as landed so the position is saved.
                me.Grounded = settle.Grounded || !changed;
            }
            // Saves wait until the feet are grounded (a stop mid-descent is never stored in the air).
            if (me.Grounded && ((wasMoving && !me.Moved) || (!wasGrounded && !me.Moved) || (me.Moved && tick - me.LastSaveTick >= SaveWhileMovingTicks)))
                Persist(me, force: false, tick);
            UpdateExit(me, tick);
        }
    }

    private void UpdateExit(Occupant me, long tick)
    {
        var exit = InsideExit(me);
        var entered = exit is not null && me.Inside != exit.InstanceId;
        me.Inside = exit?.InstanceId;
        if (exit is null) { me.Armed = true; me.Status = null; me.StatusExit = null; return; }
        if (!entered || !me.Armed) return;
        me.Armed = false;
        var action = ExitAction(exit, out var zone);
        if (action == "transfer")
        {
            var destination = catalog.Maps[exit.DestinationTerritoryId];
            var pop = destination.Pops[exit.DestinationPopId!.Value];
            me.Map = destination;
            catalog.Prefetch(destination);
            me.Feet = Ground(destination, pop.Position) ?? pop.Position;
            me.Facing = pop.Facing;
            me.Grounded = true;
            me.Dx = me.Dz = 0;
            me.InputUntil = tick;
            me.LoadingUntil = ClientLoadingHold ? tick + FieldWorlds.LoadingHoldTicks : tick;
            me.Moved = false;
            me.Inside = InsideExit(me)?.InstanceId;
            me.Armed = me.Inside is null;
            me.Unsaved = true;
            Persist(me, force: true, tick);
            return;
        }
        if (action == "territory")
        {
            try
            {
                Persist(me, force: true, tick);
                fields!.EnterFromTown(runs.GetCharacter(me.Owner, me.Id).Career, exit.DestinationTerritoryId, exit.DestinationPopId!.Value, tick);
            }
            catch (RuleException error)
            {
                me.Status = error.Code + ": " + error.Message;
                me.StatusExit = exit.InstanceId;
                return;
            }
            // The field world now owns the character (and its saved location); the town presence ends without saving.
            occupants.Remove(me.Id);
            return;
        }
        if (action == "field")
        {
            try
            {
                var career = runs.GetCharacter(me.Owner, me.Id).Career;
                travel.Enter(career, zone!.Value);
            }
            catch (RuleException error)
            {
                me.Status = error.Code + ": " + error.Message;
                me.StatusExit = exit.InstanceId;
                return;
            }
            // Coming back from the field arrives at this exit's return PopRange, as in the original zone line.
            if (exit.ReturnPopId is { } back && me.Map.Pops.TryGetValue(back, out var returnPop))
            {
                me.Feet = Ground(me.Map, returnPop.Position) ?? returnPop.Position;
                me.Facing = returnPop.Facing;
                me.Unsaved = true;
            }
            occupants.Remove(me.Id);
            Persist(me, force: true, tick);
            return;
        }
        me.Status = "destination-not-built";
        me.StatusExit = exit.InstanceId;
    }

    private string ExitAction(TerritoryExit exit, out int? fieldZone)
    {
        fieldZone = null;
        if (catalog.Maps.TryGetValue(exit.DestinationTerritoryId, out var destination) && exit.DestinationPopId is { } pop &&
            destination.Pops.ContainsKey(pop)) return "transfer";
        if (fields?.CanEnter(exit.DestinationTerritoryId, exit.DestinationPopId) == true) return "territory";
        if (travel.Zones.ContainsKey(exit.DestinationTerritoryId)) { fieldZone = exit.DestinationTerritoryId; return "field"; }
        return "unavailable";
    }

    private static TerritoryExit? InsideExit(Occupant me)
    {
        var waist = me.Feet + new Vector3(0, 0.9f, 0);
        foreach (var exit in me.Map.Exits) if (exit.Contains(waist)) return exit;
        return null;
    }

    private void Persist(Occupant me, bool force, long tick = -1)
    {
        if (!force && !me.Unsaved) return;
        if (tick >= 0) me.LastSaveTick = tick;
        try
        {
            runs.SaveTownLocation(me.Owner, me.Id, new TownLocation(me.Map.TerritoryId, Math.Round(me.Feet.X, 3),
                Math.Round(me.Feet.Y, 3), Math.Round(me.Feet.Z, 3), Math.Round(me.Facing, 4)));
            me.Unsaved = false;
        }
        catch (RuleException) { /* character removed or owner changed: nothing to keep */ }
    }

    private static Vector3? Ground(TerritoryMap map, Vector3 point) =>
        map.Collision.Mover.World.TryGetGround(point.X, point.Z, point.Y + 1f, point.Y - 6f, map.Collision.Mover.Settings.MinStandNormalY, out var y, out _)
            ? new Vector3(point.X, y, point.Z) : null;

    private TerritoryView Describe(Occupant me, long tick)
    {
        TerritoryPointView Point(Vector3 v) => new(Math.Round(v.X, 3), Math.Round(v.Y, 3), Math.Round(v.Z, 3));
        TerritoryPersonView Person(Occupant o) => new(o.Id, o.Name, o.Job, o.Weapon, Math.Round(o.Feet.X, 3), Math.Round(o.Feet.Y, 3),
            Math.Round(o.Feet.Z, 3), Math.Round(o.Facing, 4), o.Moved, o.Appearance, o.Equipment, o.Worn);
        var exits = me.Map.Exits.Select(exit =>
        {
            var action = ExitAction(exit, out var zone);
            var centre = exit.Centre;
            var distance = Math.Sqrt(Math.Pow(centre.X - me.Feet.X, 2) + Math.Pow(centre.Z - me.Feet.Z, 2));
            return new TerritoryExitView(exit.InstanceId, exit.DestinationTerritoryId, exit.DestinationName, action, zone, Point(centre),
                Math.Round(distance, 3), me.Inside == exit.InstanceId, me.StatusExit == exit.InstanceId ? me.Status : null);
        }).ToArray();
        var people = occupants.Values.Where(o => o != me && o.Map == me.Map).Select(Person).ToArray();
        var stations = Stations(me.Map).Select(s => s with
        {
            InRange = Math.Sqrt(Math.Pow(s.Position.X - me.Feet.X, 2) + Math.Pow(s.Position.Z - me.Feet.Z, 2)) <= s.Range
        }).ToArray();
        var district = me.Map.TerritoryId == 130 && catalog.UldahDistrict is { } d
            ? new TerritoryDistrictView(d.CityId, Point(d.Centre), d.Facing, d.Source) : null;
        return new TerritoryView(me.Map.TerritoryId, me.Map.BgPath, me.Map.BgName, "ffxiv-world-metres-y-up", CombatWorld.OnFootSpeed,
            Person(me), people, exits, exits.OrderBy(e => e.Distance).ThenBy(e => e.InstanceId).FirstOrDefault(),
            exits.FirstOrDefault(e => e.Inside), stations, district, me.InputUntil, tick, me.LoadingUntil, tick < me.LoadingUntil,
            catalog.Npcs.Near(me.Map.TerritoryId, me.Feet),
            (catalog.Npcs.Aethernet.GetValueOrDefault(me.Map.TerritoryId) ?? []).Select(a =>
            {
                var d = TerritoryNpcs.Planar(a.Position, me.Feet);
                return new TerritoryAethernetView(a.AetheryteId, a.Name, a.MarkerInstanceId, a.PopRangeId,
                    new(Math.Round(a.Position.X, 3), Math.Round(a.Position.Y, 3), Math.Round(a.Position.Z, 3)), a.Range, d <= a.Range, Math.Round(d, 2));
            }).ToArray(), me.Map.Kind, me.Map.PlaceName, me.Map.Defects, TravelOptions(me));
    }

    private TravelView? TravelOptions(Occupant me)
    {
        try { return TerritoryTravel.Options(catalog, runs, runs.GetCharacter(me.Owner, me.Id).Career, me.Map.TerritoryId, me.Feet); }
        catch (RuleException) { return null; }
    }

    private TerritoryStationView[] Stations(TerritoryMap map)
    {
        if (stationCache.TryGetValue(map.TerritoryId, out var cached)) return cached;
        var result = new List<TerritoryStationView>();
        if (map.TerritoryId == 130)
            foreach (var s in UldahStations)
            {
                if (s.Id == "aetheryte")
                {
                    if (catalog.Npcs.Aethernet.GetValueOrDefault(130)?.FirstOrDefault(a => a.MarkerInstanceId == s.InstanceId) is { } crystal)
                        result.Add(new(s.Id, new(Math.Round(crystal.Position.X, 3), Math.Round(crystal.Position.Y, 3), Math.Round(crystal.Position.Z, 3)),
                            s.Range, false, crystal.AetheryteId, crystal.MarkerInstanceId, crystal.Name, null, 0, ["aetheryte", "aethernet"], s.Source));
                    continue;
                }
                if (catalog.Npcs.Find(130, s.NpcId, s.InstanceId) is not { } npc) continue; // placement file missing: no invented fallback
                result.Add(new(s.Id, new(Math.Round(npc.Position.X, 3), Math.Round(npc.Position.Y, 3), Math.Round(npc.Position.Z, 3)), s.Range, false,
                    npc.BaseId, npc.InstanceId, npc.Name, npc.Title, Math.Round(npc.Yaw, 4), npc.Functions, s.Source));
            }
        stationCache[map.TerritoryId] = result.ToArray();
        return stationCache[map.TerritoryId];
    }

    /// <summary>Aethernet (fast travel inside the town, as in the original): standing within range of the crystal or a shard,
    /// move to the destination's original PopRange. Every point of the served town is usable (no attunement chore).</summary>
    public TerritoryView Aethernet(Career career, int aetheryteId, long tick)
    {
        var me = Ensure(career, tick) ?? throw new RuleException("not-in-town-territory", "目前不在城鎮區域。");
        if (tick < me.LoadingUntil) throw new RuleException("town-loading", "區域載入中。");
        var points = catalog.Npcs.Aethernet.GetValueOrDefault(me.Map.TerritoryId) ?? [];
        var from = points.FirstOrDefault(p => TerritoryNpcs.Planar(p.Position, me.Feet) <= p.Range)
            ?? throw new RuleException("aethernet-not-in-range", "請走到乙太之光或都市傳送網的水晶旁。");
        var to = points.FirstOrDefault(p => p.AetheryteId == aetheryteId)
            ?? throw new RuleException("aethernet-unknown-destination", "沒有這個傳送目的地。");
        if (to == from) throw new RuleException("aethernet-same-point", "已經在這個水晶旁。");
        var arrival = me.Map.Pops.TryGetValue(to.PopRangeId, out var pop) ? pop.Position : to.Position;
        me.Feet = Ground(me.Map, arrival) ?? arrival;
        me.Grounded = true;
        if (pop is not null) me.Facing = pop.Facing;
        me.Dx = me.Dz = 0;
        me.InputUntil = tick;
        me.Moved = false;
        me.Inside = InsideExit(me)?.InstanceId;
        me.Armed = me.Inside is null;
        me.Unsaved = true;
        Persist(me, force: true, tick);
        return Describe(me, tick);
    }
}
