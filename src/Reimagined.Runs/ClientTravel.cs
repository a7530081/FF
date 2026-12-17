using System.Text.Json;

namespace Reimagined.Runs;

// Travel, mounts, flight and diving of the original-client route (work/lane-travel/PATCH.md). New file; engineering model only.
// Data: data/original-client/travel/*.json (tools/build_travel_data.py). Tiers: client-sheet / client-layout from those files;
// every rule number below marked implementation_choice has no source. Nothing here was run in the original client.

public sealed record TravelAether(int Id, string Name, string Kind, int Territory, bool TeleportListed, int Group, bool Invisible, int? RequiredQuest,
    double[]? Arrival, double ArrivalFacing);
public sealed record TravelZoneLine(long ExitId, int Territory, IReadOnlyList<int> Candidates, int Dest, double[]? DestPos, double DestFacing, long DestPop, int ExitType);
public sealed record TravelMount(int Id, string? Name, int Order, bool Eligible, int Seats, bool CanFly, int FlyQuest);
public sealed record TravelTerritory(int Id, string Name, bool MountAllowed, bool Pillion, bool ReturnAllowed, int AetherCurrentSet);

/// <summary>Loaded travel data (no state).</summary>
public sealed partial class TravelCatalog
{
    internal sealed record FlightDesk(int Territory,int Instance,double[] Feet,int Destination,double[] Arrival,double Facing,int Fee,int[] Required,bool Saucer=false);
    internal IReadOnlyDictionary<int,FlightDesk> CityFlights { get; private set; } = new Dictionary<int,FlightDesk>();
    public const string FeeRule = "teleport-fee-v1: clamp(100 + round(0.25 x TerritoryTypeTelepo distance), 100, 999) gil (implementation_choice; the client formula is untraced)";
    public const int NoFlightQuest = 65536;      // MountFlyingCondition sentinel (client-sheet value; meaning 'none' is INFERRED)
    public IReadOnlyDictionary<int, TravelAether> Aetherytes { get; private init; } = new Dictionary<int, TravelAether>();
    public IReadOnlyList<TravelZoneLine> ZoneLines { get; private init; } = [];
    public IReadOnlyDictionary<int, TravelMount> Mounts { get; private init; } = new Dictionary<int, TravelMount>();
    public IReadOnlyDictionary<int, TravelTerritory> Territories { get; private init; } = new Dictionary<int, TravelTerritory>();
    public IReadOnlyDictionary<int, (double X, double Y)> Telepo { get; private init; } = new Dictionary<int, (double, double)>();

    /// <summary>E17 flight data (data/original-client/travel/flight-e17.json), attached only by WithFlight (OF_FLIGHT / OF_DIVE). Null on the default path.</summary>
    public FlightData? Flight { get; private init; }

    /// <summary>
    /// E17 (opt-in, OF_FLIGHT=1 / OF_DIVE=1): a copy whose Mount rows take canFly and the flying-condition quest from the exe-read lane-flight data
    /// (Mount+0x44 FlyingCondition, MEASURED-STATIC: 351 flying rows; the E14 mounts.json schema flag marks only 92, e.g. mount 1 and 34 differ), so the
    /// rules do not refuse a take-off the client performs. Seats stay from mounts.json. The default catalog is never changed.
    /// </summary>
    public TravelCatalog WithFlight(FlightData f)
    {
        var mounts = Mounts.ToDictionary(kv => kv.Key, kv => f.Mounts.TryGetValue(kv.Key, out var o)
            ? kv.Value with { CanFly = o.CanFly, FlyQuest = o.FlyQuest ?? NoFlightQuest }
            : kv.Value with { CanFly = false });
        return new TravelCatalog { Aetherytes = Aetherytes, ZoneLines = ZoneLines, Mounts = mounts, Territories = Territories, Telepo = Telepo, CityFlights = CityFlights, Flight = f };
    }

    public static TravelCatalog Load(string dir)
    {
        static JsonElement Doc(string path) { using var d = JsonDocument.Parse(File.ReadAllBytes(path)); return d.RootElement.Clone(); }
        static double[]? Vec(JsonElement e) => e.ValueKind == JsonValueKind.Array && e.GetArrayLength() >= 3 ? e.EnumerateArray().Take(3).Select(x => x.GetDouble()).ToArray() : null;
        static int I(JsonElement e, string n) => e.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
        static bool B(JsonElement e, string n) => e.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.True;
        static string? S(JsonElement e, string n) => e.TryGetProperty(n, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;

        var a = Doc(Path.Combine(dir, "aetherytes.json"));
        var aeth = new Dictionary<int, TravelAether>();
        foreach (var r in a.GetProperty("aetherytes").EnumerateArray())
        {
            double[]? pos = null; double face = 0;
            if (r.TryGetProperty("arrival", out var arr) && arr.ValueKind == JsonValueKind.Object)
            { pos = Vec(arr.GetProperty("position")); face = arr.TryGetProperty("facing", out var f) && f.ValueKind == JsonValueKind.Number ? f.GetDouble() : 0; }
            aeth[I(r, "aetheryteId")] = new(I(r, "aetheryteId"), S(r, "name") ?? "", S(r, "kind") ?? "", I(r, "territory"), B(r, "teleportListed"), I(r, "aethernetGroup"),
                B(r, "invisible"), r.TryGetProperty("requiredQuest", out var rq) && rq.ValueKind == JsonValueKind.Number ? rq.GetInt32() : null, pos, face);
        }
        var telepo = new Dictionary<int, (double, double)>();
        foreach (var t in a.GetProperty("teleportCost").GetProperty("inputsPerTerritory").EnumerateObject())
            telepo[int.Parse(t.Name)] = (t.Value.GetProperty("x").GetDouble(), t.Value.GetProperty("y").GetDouble());

        var zl = Doc(Path.Combine(dir, "zone-lines.json"));
        var lines = zl.GetProperty("zoneLines").EnumerateArray().Select(r => new TravelZoneLine(r.GetProperty("exitInstanceId").GetInt64(), I(r, "territory"),
            r.GetProperty("territoryCandidates").EnumerateArray().Select(x => x.GetInt32()).ToArray(), I(r, "destTerritory"), Vec(r.GetProperty("destPosition")),
            r.TryGetProperty("destFacing", out var df) && df.ValueKind == JsonValueKind.Number ? df.GetDouble() : 0,
            r.TryGetProperty("destInstanceId", out var di) && di.ValueKind == JsonValueKind.Number ? di.GetInt64() : 0, I(r, "exitType"))).ToArray();

        var m = Doc(Path.Combine(dir, "mounts.json"));
        var mounts = m.GetProperty("mounts").EnumerateArray().ToDictionary(r => I(r, "mountId"), r => new TravelMount(I(r, "mountId"), S(r, "name"), I(r, "order"), B(r, "eligible"),
            Math.Max(1, I(r, "seats")), B(r, "canFly"), r.TryGetProperty("flyingConditionQuest", out var q) && q.ValueKind == JsonValueKind.Number ? q.GetInt32() : NoFlightQuest));

        var t2 = Doc(Path.Combine(dir, "territories.json"));
        var terr = t2.GetProperty("territories").EnumerateArray().ToDictionary(r => I(r, "territory"), r => new TravelTerritory(I(r, "territory"), S(r, "name") ?? "",
            B(r, "mountAllowed"), B(r, "enableRidePillion"), B(r, "enableReturn"), I(r, "aetherCurrentCompFlgSet")));
        var flights = new Dictionary<int,FlightDesk>();
        var warpFile = Path.Combine(dir,"warps.json");
        if (File.Exists(warpFile))
        foreach (var w in Doc(warpFile).GetProperty("warps").EnumerateArray())
        {
            int row=I(w,"warpRow"), dest=I(w,"destTerritory");
            if (row is <131101 or >131106 || I(w,"warpCondition")!=9 || dest is not (128 or 130 or 132)) continue;
            var h=w.GetProperty("holders").EnumerateArray().Single();
            var p=h.GetProperty("placements").EnumerateArray().Single();
            int city=I(h,"territory");
            var required=h.GetProperty("requiredQuests").EnumerateArray().Select(q=>q.GetInt32()).ToArray();
            if (city is not (128 or 130 or 132) || city==dest || S(h,"subtype")!="fare-transport" ||
                I(h,"completeParam")!=2 || I(h,"gil")!=120 || I(h,"classLevel")!=0 || B(p,"festival") ||
                !required.Order().SequenceEqual(new[]{66043,66064,66082}) || I(p,"instanceId")<=0 ||
                Vec(p.GetProperty("position")) is not { } feet || Vec(h.GetProperty("destPosition")) is not { } arrival) continue;
            flights.Add(row,new FlightDesk(city,I(p,"instanceId"),feet,dest,arrival,h.GetProperty("destYaw").GetDouble(),I(h,"gil"),required));
        }
        return new TravelCatalog { CityFlights = flights, Aetherytes = aeth, ZoneLines = lines, Mounts = mounts, Territories = terr, Telepo = telepo };
    }

    /// <summary>teleport-fee-v1 (implementation_choice).</summary>
    public long Fee(int from, int to)
    {
        var d = Telepo.TryGetValue(from, out var a) && Telepo.TryGetValue(to, out var b) ? Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Y - b.Y) * (a.Y - b.Y)) : 0;
        return Math.Clamp(100 + (long)Math.Round(0.25 * d), 100, 999);
    }

    /// <summary>Members of the aethernet network of this aetheryte row (same AethernetGroup, row is the main aetheryte or a shard).</summary>
    public IEnumerable<TravelAether> Network(int aetheryteId) =>
        Aetherytes.TryGetValue(aetheryteId, out var me) && me.Group != 0 ? Aetherytes.Values.Where(x => x.Group == me.Group) : [];

    // implementation_choice movement speeds (m/s). Flight 9 horizontal / 5 vertical is the project's existing FieldFlight rule (docs/server-v31.md);
    // the Mount sheet's BaseMotionSpeed_* bytes are in an unknown unit, so they are not used.
    public const double FootSpeed = 6.0, MountedSpeed = 9.0, FlightSpeed = 9.0, FlightClimbSpeed = 5.0, SwimSpeed = 3.0, DiveSpeed = 2.0;
}

/// <summary>Persistent travel state of the original-client route (Career.ClientTravel). Location itself stays in Career.TownLocation.</summary>
public sealed class ClientTravelState
{
    /// <summary>Home point = Aetheryte row used by Return (PlayerSetup 0x8c).</summary>
    public int Home { get; set; }
    public List<int> Favourites { get; set; } = [];
    /// <summary>Unlocked Mount rows (PlayerSetup bit index = Mount.Order, looked up through the catalog).</summary>
    public SortedSet<int> Mounts { get; set; } = [];
    /// <summary>Territories where flight is unlocked (implementation_choice, see TravelRules.FlightBlock).</summary>
    public SortedSet<int> FlightZones { get; set; } = [];
    // ---- session state: cleared by travel-sync (the client starts dismounted)
    public int Mounted { get; set; }
    public bool Flying { get; set; }
    public bool Swimming { get; set; }
    public bool Diving { get; set; }
    /// <summary>Passenger id -> seat index (1..seats-1; seat 0 is the owner).</summary>
    public Dictionary<string, int> Passengers { get; set; } = [];
    /// <summary>Companions that ride their own mount (implementation_choice) -> mount row.</summary>
    public Dictionary<string, int> CompanionMounts { get; set; } = [];

    public void ClearSession() { Mounted = 0; Flying = Swimming = Diving = false; Passengers.Clear(); CompanionMounts.Clear(); }
}

public sealed record TravelCtx(int Territory, bool InCombat, bool Indoors = false);

/// <summary>E17 flight data (data/original-client/travel/flight-e17.json, built by work/e17/build_flight_data.py from work/lane-flight sheet extracts).</summary>
public sealed record FlightMount(int Id, bool CanFly, int ExtraSeats, int? FlyQuest);
public sealed record FlightSet(int Id, int Owner, IReadOnlyList<int> Currents, IReadOnlyList<int> Territories);

public sealed class FlightData
{
    public IReadOnlyDictionary<int, FlightMount> Mounts { get; init; } = new Dictionary<int, FlightMount>();
    public IReadOnlyDictionary<int, FlightSet> Sets { get; init; } = new Dictionary<int, FlightSet>();
    /// <summary>AetherCurrentCompFlgSet -> quest whose completion opens flight in every territory of that set (implementation_choice, E17 adaptation 改編).</summary>
    public IReadOnlyDictionary<int, int> Milestones { get; init; } = new Dictionary<int, int>();

    public static FlightData Load(string path)
    {
        using var d = JsonDocument.Parse(File.ReadAllBytes(path));
        var r = d.RootElement;
        var mounts = r.GetProperty("mounts").EnumerateObject().ToDictionary(p => int.Parse(p.Name), p => new FlightMount(int.Parse(p.Name),
            p.Value.GetProperty("canFly").GetBoolean(), p.Value.GetProperty("extraSeats").GetInt32(),
            p.Value.TryGetProperty("flyQuest", out var q) && q.ValueKind == JsonValueKind.Number ? q.GetInt32() : null));
        var sets = r.GetProperty("sets").EnumerateObject().ToDictionary(p => int.Parse(p.Name), p => new FlightSet(int.Parse(p.Name), p.Value.GetProperty("owner").GetInt32(),
            p.Value.GetProperty("currents").EnumerateArray().Select(x => x.GetInt32()).ToArray(), p.Value.GetProperty("territories").EnumerateArray().Select(x => x.GetInt32()).ToArray()));
        var miles = r.GetProperty("milestones").EnumerateObject().ToDictionary(p => int.Parse(p.Name), p => p.Value.GetProperty("quest").GetInt32());
        return new FlightData { Mounts = mounts, Sets = sets, Milestones = miles };
    }
}

/// <summary>E17 flight state for the front (OF_FLIGHT=1): open territories, whether the current one is open, the comp-flag sets to mark and the mount quests
/// the client tests (MountFlyingCondition). Added = territories this sync added to FlightZones through a milestone.</summary>
public sealed record FlightSnapshot(int Territory, bool Open, bool InDuty, List<int> Zones, List<int> Sets, List<int> FlyQuests, List<int> Added);

/// <summary>
/// E17 flight unlock (implementation_choice, 改編 / adaptation of the original per-aether-current collection): in this single-player work flight opens for
/// a whole AetherCurrentCompFlgSet when a main-story milestone quest is complete; ARR set 19 (every ARR field, one current) is one unlock. Only sets with a
/// sheet-linked quest have a milestone (set 19 -> 66060 「超越幻想，究極武器」, MountFlyingCondition row 2); other sets open only through FlightZones
/// (unlock-flight). Never inside a duty, never in a territory without a comp-flag set (towns, instances).
/// </summary>
public static class FlightUnlock
{
    private static bool Field(TravelCatalog cat, int territory) =>
        cat.Territories.TryGetValue(territory, out var t) && t.MountAllowed && t.AetherCurrentSet > 0;

    /// <summary>Territories opened by completed milestones (not yet stored).</summary>
    public static IEnumerable<int> MilestoneZones(TravelCatalog cat, ClientQuestLog? log)
    {
        if (cat.Flight is not { } f || log is null) yield break;
        foreach (var (set, quest) in f.Milestones)
            if (log.Completed.Contains(quest) && f.Sets.TryGetValue(set, out var s))
                foreach (var t in s.Territories)
                    if (Field(cat, t)) yield return t;
    }

    public static bool Open(TravelCatalog cat, ClientTravelState st, ClientQuestLog? log, int territory, bool inDuty) =>
        !inDuty && Field(cat, territory) && (st.FlightZones.Contains(territory) || MilestoneZones(cat, log).Contains(territory));

    /// <summary>Store milestone zones in FlightZones (so Takeoff / FlightBlock agree with the client). Returns the territories added.</summary>
    public static List<int> Apply(TravelCatalog cat, ClientTravelState st, ClientQuestLog? log) =>
        MilestoneZones(cat, log).Distinct().Where(st.FlightZones.Add).ToList();

    /// <summary>Quests every flying mount may need (MountFlyingCondition): treated as complete in the client's 503 once any zone is open (adaptation (b)).</summary>
    public static List<int> FlyQuests(TravelCatalog cat) =>
        cat.Flight is { } f ? f.Mounts.Values.Where(m => m.CanFly && m.FlyQuest is > 0 and not TravelCatalog.NoFlightQuest).Select(m => m.FlyQuest!.Value).Distinct().Order().ToList() : [];

    /// <summary>Comp-flag sets whose territories are all open (the client's 'attunement complete' marks; UI only, not the flight gate).</summary>
    public static List<int> OpenSets(TravelCatalog cat, IReadOnlyCollection<int> zones) =>
        cat.Flight is { } f ? f.Sets.Values.Where(s => s.Territories.Any(zones.Contains) && s.Territories.All(t => zones.Contains(t) || !Field(cat, t))).Select(s => s.Id).Order().ToList() : [];
}

public sealed record TravelOutcome(string Op, bool Accepted, string? Reason, int Code, long Fee, int Territory, double X, double Y, double Z, double Facing,
    int Mounted, int Seats, bool Flying, bool Diving, Dictionary<string, int> Passengers, List<string> Released, long GilAfter, int Order, List<string> Notes, Dictionary<string, int>? CompanionMounts = null)
{
    public static TravelOutcome No(string op, string reason, int code = 0, long gil = 0) =>
        new(op, false, reason, code, 0, 0, 0, 0, 0, 0, 0, 0, false, false, [], [], gil, -1, []);
}

public sealed record TravelSnapshot(int Territory, double X, double Y, double Z, double Facing, int Home, List<int> Attuned, List<int> Mounts, List<int> MountOrders,
    List<int> Favourites, List<int> FlightZones, long Gil);

/// <summary>Pure rule checks (no state mutation).</summary>
public static class TravelRules
{
    /// <summary>Why mounting is refused here, or null. Sources: TerritoryType Mount bit (client-sheet), combat/indoor flags from the host, unlock set.</summary>
    public static string? MountBlock(TravelCatalog cat, ClientTravelState st, int mountId, TravelCtx ctx)
    {
        if (!cat.Mounts.TryGetValue(mountId, out var m) || !m.Eligible) return "mount-unknown";
        if (!st.Mounts.Contains(mountId)) return "mount-not-unlocked";
        if (st.Mounted != 0) return "already-mounted";
        if (st.Swimming || st.Diving) return "in-water";
        if (ctx.InCombat) return "in-combat";
        if (ctx.Indoors) return "indoors";
        if (!cat.Territories.TryGetValue(ctx.Territory, out var t) || !t.MountAllowed) return "mounting-prohibited";
        return null;
    }

    /// <summary>
    /// Flight gate (implementation_choice, because no sheet column says "flyable"): the mount flies (Mount.IsAirborne, schema name), the territory allows
    /// mounts, the territory is in FlightZones (set by the quest / aether-current hook through UnlockFlight; ARR zones all share comp-flag set 19 with a single current, so whether
    /// the client needs it for ARR flight is unmeasured, U-F1) and the mount's MountFlyingCondition quest, when it names one, is completed.
    /// </summary>
    public static string? FlightBlock(TravelCatalog cat, ClientTravelState st, ClientQuestLog? log, TravelCtx ctx)
    {
        if (st.Mounted == 0) return "not-mounted";
        if (!cat.Mounts.TryGetValue(st.Mounted, out var m) || !m.CanFly) return "mount-cannot-fly";
        if (!cat.Territories.TryGetValue(ctx.Territory, out var t) || !t.MountAllowed) return "mounting-prohibited";
        if (ctx.InCombat) return "in-combat";
        if (!st.FlightZones.Contains(ctx.Territory)) return "flight-locked";
        var questOk = m.FlyQuest == TravelCatalog.NoFlightQuest || log?.Completed.Contains(m.FlyQuest) == true;
        return questOk ? null : "flight-quest-missing";
    }
}
