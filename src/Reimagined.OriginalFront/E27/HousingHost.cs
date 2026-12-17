using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Server;

namespace Reimagined.OriginalFront.E27;

/// <summary>
/// E27 wire-housing (switch OF_HOUSING=1, default off; work/e27/lanes/wire-housing). Host side of the housing warps reported by the front
/// module work/original-client-run/e27_housing_front.py as {"type":"housing-warp","warpRow","handler","target","targetType"}.
/// Engineering model only: never run in the client. Nothing here is persisted and no inventory or gil is touched.
///
/// MEASURED-static (local TC sheets, checked by work/original-client-run/e27_housing_check_data.py):
///   housing areas = TerritoryType rows with TerritoryIntendedUse 13 (339 海霧村, 340 薰衣草苗圃, 341 高腳孤丘, 641 白銀鄉, 979 穹頂皓天);
///   house interiors = TerritoryIntendedUse 14 rows listed in <see cref="Interiors"/>;
///   Warp 131148 (要進入這間房屋嗎？, WarpLogic WarpHousingEnterHouse) and 131149 (要離開這間房屋嗎？, WarpHousingExitHouse), both TerritoryType 0 / PopRange 0;
///   the ward ferry/gate warps of <see cref="WardWarps"/> with their ENpc holders (data/original-client/travel/warps.json) and WarpCondition quests.
/// INFERRED: that a click on these holders arrives as C2S Talk 766 naming the Warp row as handler; that moving the character is the whole effect.
/// OPEN: the house a door belongs to (plot, ward, size), the interior zone-in and entry point, the exit point, ward instance numbers, the
///   destination point of 131395, whether a plain zone-in to a housing area
///   is accepted by the client, claim / purchase / furnishing packets. Every OPEN case is refused with its own reason and moves nothing.
/// </summary>
public sealed record HousingWardWarp(int WarpRow, int HolderBaseId, string HolderName, int HolderTerritory, long HolderInstance, Vector3 HolderPosition,
    int DestTerritory, long PopRange, Vector3? Dest, double DestFacing, string DestSource, int RequiredQuest);

public sealed record HousingDecision(bool Ok, string Reason, int WarpRow, int DestTerritory);

public sealed class HousingHost
{
    public const string Switch = "OF_HOUSING";
    public const string MessageType = "housing-warp";
    public const int WarpEnterHouse = 131148;   // Warp row, handler 0x2004C
    public const int WarpExitHouse = 131149;    // Warp row, handler 0x2004D
    /// <summary>implementation_choice, same value as RoomWarpHost.MaxDistance.</summary>
    public const float MaxDistance = 8f;

    /// <summary>TerritoryType rows with TerritoryIntendedUse 13 and their PlaceName (MEASURED).</summary>
    public static readonly IReadOnlyDictionary<int, string> Areas = new Dictionary<int, string>
    {
        [339] = "海霧村", [340] = "薰衣草苗圃", [341] = "高腳孤丘", [641] = "白銀鄉", [979] = "穹頂皓天",
    };

    /// <summary>TerritoryType rows with TerritoryIntendedUse 14 (MEASURED). 1249..1251 have PlaceName 0 and stay unnamed.</summary>
    public static readonly IReadOnlySet<int> Interiors = new HashSet<int>
    {
        282, 283, 284, 342, 343, 344, 345, 346, 347, 384, 385, 386, 423, 424, 425, 573, 574, 575, 608, 609, 610,
        649, 650, 651, 652, 653, 654, 655, 980, 981, 982, 983, 984, 985, 999, 1249, 1250, 1251,
    };

    /// <summary>Ward warps with a measured ENpc holder (data/original-client/travel/warps.json). Dest null = point OPEN.</summary>
    // 131150 and 131162 use the PopRange arrivals from data/original-client/travel/blk-territories-arr/warp-arrivals.json.
    public static readonly IReadOnlyList<HousingWardWarp> WardWarps =
    [
        new(131160, 1000868, "雷雷納斯", 129, 2470161, new(-191.974f, 1.0f, 211.688f), 339, 4664433, new(-64.066f, 2.066f, 93.61f), -3.1416, "markers", 66750),
        new(131150, 1005656, "船夫", 148, 4506682, new(200.356f, -32.044f, 323.777f), 340, 4549235, new(10.395f, 2.611f, 204.643f), -2.6479, "arrivals", 0),
        new(131162, 1007999, "艾芙莉・斯帕羅", 131, 4665779, new(33.346f, 10.001f, 158.891f), 341, 4656744, new(31.761f, -10.92f, -215.354f), -0.6647, "arrivals", 66749),
        new(131395, 1031682, "托梅林", 418, 8141157, new(152.999f, -20.005f, 63.784f), 979, 8901544, null, 0, "open", 67783),
    ];

    /// <summary>Null unless OF_HOUSING=1 now (read once per Bridge instance through its field initializer).</summary>
    public static HousingHost? FromEnvironment(Action<string>? log = null)
    {
        if (Environment.GetEnvironmentVariable(Switch) != "1") return null;
        log?.Invoke($"HOUSING switch on ({Switch}=1): {Areas.Count} housing areas, {Interiors.Count} interiors, {WardWarps.Count} ward warps " +
            $"({WardWarps.Count(w => w.Dest is not null)} with a destination point); house enter/exit refused (OPEN); code only, never run live");
        return new HousingHost();
    }

    private static readonly HousingWardWarp Mist = WardWarps.Single(w => w.WarpRow == 131160);
    private static readonly long MistTarget = (1L << 32) | Mist.HolderInstance;

    // This is only the free ferry. Walking from 135 and estate eligibility have their own rules.
    // Read the same in-memory NPC and route indexes as the server, never a caller-supplied placement or fare.
    internal static bool MistSource(IEnumerable<TerritoryNpcPlacement> npcs, IEnumerable<TravelWarp> warps)
    {
        var holders = npcs.Where(n => n.InstanceId == Mist.HolderInstance).Take(2).ToArray();
        var routes = warps.Where(w => w.WarpRow == Mist.WarpRow).Take(2).ToArray();
        return holders is [var n] && n.TerritoryId == Mist.HolderTerritory && n.BaseId == Mist.HolderBaseId &&
            n.LevelRow == Mist.HolderInstance && n.Functions.Contains("warp:warp") &&
            Vector3.Distance(n.Position, Mist.HolderPosition) < 0.001f &&
            routes is [var w] && w.TerritoryId == Mist.HolderTerritory && w.SourceKind == "ENpc" &&
            w.SourceId == Mist.HolderBaseId && w.Subtype == "warp" &&
            w.Placements is [var p] && p.InstanceId == Mist.HolderInstance && Vector3.Distance(p.Position, Mist.HolderPosition) < 0.001f &&
            w.DestTerritoryId == Mist.DestTerritory && w.DestPopRangeId == Mist.PopRange &&
            w.Gil == 0 && w.ClassLevel == 0 && w.CompleteParam == 1 && w.RequiredQuests is [var q] && q == Mist.RequiredQuest;
    }

    private static bool MistServed(TerritoryCatalog catalog, Vector3 point) =>
        catalog.Maps.TryGetValue(Mist.HolderTerritory, out var port) && port.BgName == "s1t2" &&
        catalog.Npcs.Placements.TryGetValue(Mist.HolderTerritory, out var npcs) && MistSource(npcs, catalog.Travel.Warps) &&
        !catalog.FieldMaps.ContainsKey(Mist.DestTerritory) &&
        catalog.Maps.TryGetValue(Mist.DestTerritory, out var town) && town.TerritoryId == Mist.DestTerritory &&
        town.Kind == "mist-ferry" && town.BgName == "s1h1" && town.BgPath == "bg/ffxiv/sea_s1/hou/s1h1" &&
        town.Pops.TryGetValue(Mist.PopRange, out var ferry) && ferry.InstanceId == Mist.PopRange && Mist.Dest is { } dest &&
        Vector3.Distance(ferry.Position, dest) < 0.01f && Vector3.Distance(point, dest) < 0.01f &&
        catalog.FieldMaps.TryGetValue(135, out var coast) && coast.BgName == "s1f2" && coast.Pops.ContainsKey(4374794) &&
        town.Exits is [{ InstanceId: 4323017 }, { InstanceId: 6066195 }] &&
        town.Exits.All(e => e.DestinationTerritoryId == 135 && e.DestinationPopId == 4374794);

    /// <summary>The 339 ferry must use the registered landing, never the walk-in pop or a placeholder map.</summary>
    public static Func<int, Vector3, bool> Served(TerritoryCatalog territories) =>
        (t, p) => t == Mist.DestTerritory ? MistServed(territories, p) :
            territories.FieldMaps.TryGetValue(t, out var f) ? FieldTerritory.Stand(f.Collision, p) is not null : territories.Maps.ContainsKey(t);

    // Parsed numbers and locally constructed JsonObjects both occur. Do not coerce strings, floats or overflowing ids.
    private static long Integer(JsonNode? node) => node is not JsonValue value ? -1 :
        value.TryGetValue<long>(out var wide) ? wide : value.TryGetValue<int>(out var narrow) ? narrow : -1;
    private static int Row(JsonNode? node) => Integer(node) is var n and >= 0 and <= int.MaxValue ? (int)n : 0;

    private static bool ReadRequest(JsonObject message, out int row, out int handler, out int kind)
    {
        row = handler = kind = 0;
        try
        {
            row = Row(message["warpRow"]);
            handler = Row(message["handler"]);
            kind = Row(message["targetType"]);
            var target = Integer(message["target"]);
            if (row != Mist.WarpRow && handler != Mist.WarpRow && target != MistTarget) return true;
            return message.Count == 5 && message["type"] is JsonValue type && type.TryGetValue<string>(out var name) &&
                name == MessageType && row == Mist.WarpRow && handler == row && kind == 1 && target == MistTarget;
        }
        catch (ArgumentException) { return false; } // duplicate property while materializing a parsed object
    }

    public HousingDecision Resolve(RoomWarpState s, int warpRow, Func<int, Vector3, bool> served)
    {
        if (warpRow == WarpEnterHouse)
            return Areas.ContainsKey(s.Territory) ? new(false, "house-interior-open", warpRow, 0) : new(false, "not-in-housing-area", warpRow, 0);
        if (warpRow == WarpExitHouse)
            return Interiors.Contains(s.Territory) ? new(false, "house-exit-open", warpRow, 0) : new(false, "not-in-house", warpRow, 0);
        if (WardWarps.FirstOrDefault(w => w.WarpRow == warpRow) is not { } r) return new(false, "unknown-housing-warp", warpRow, 0);
        if (s.ZonePending) return new(false, "zone-change-pending", warpRow, r.DestTerritory);
        if (s.InDuty) return new(false, "in-duty", warpRow, r.DestTerritory);
        if (s.DeathReturning) return new(false, "death-return", warpRow, r.DestTerritory);
        if (s.InCombat) return new(false, "in-combat", warpRow, r.DestTerritory);
        if (s.Mounted) return new(false, "mounted", warpRow, r.DestTerritory);
        if (r.HolderTerritory != s.Territory) return new(false, "wrong-territory", warpRow, r.DestTerritory);
        var distance = Vector3.Distance(r.HolderPosition, s.Feet);
        if (!float.IsFinite(distance) || distance > MaxDistance) return new(false, "too-far", warpRow, r.DestTerritory);
        if (r.RequiredQuest != 0 && !s.CompletedQuests.Contains(r.RequiredQuest)) return new(false, "quest-required-" + r.RequiredQuest, warpRow, r.DestTerritory);
        if (r.Dest is not { } dest) return new(false, "destination-point-open", warpRow, r.DestTerritory);
        if (!served(r.DestTerritory, dest)) return new(false, "destination-not-served", warpRow, r.DestTerritory);
        return new(true, "ok", warpRow, r.DestTerritory);
    }

    /// <summary>The front's housing-warp message: decide, then (ward warp with a known point only) move through the Bridge's arrival path.
    /// A refusal only says why. Returns the decision for the self check.</summary>
    public HousingDecision Handle(JsonObject m, Func<int, Vector3, bool> served, RoomWarpPorts ports)
    {
        var d = ReadRequest(m, out var warpRow, out var handler, out var targetType)
            ? Resolve(ports.State(), warpRow, served)
            : new HousingDecision(false, "invalid-housing-target", warpRow, 0);
        if (!d.Ok)
        {
            ports.Say($"housing warp {warpRow} refused: {d.Reason}");
            ports.Log($"HOUSING refused: warp {warpRow} handler {handler:x} target type {targetType} reason {d.Reason}");
            return d;
        }
        var r = WardWarps.First(w => w.WarpRow == warpRow);
        var p = r.Dest!.Value;
        ports.Log($"HOUSING ward warp {r.WarpRow}: ENpc {r.HolderBaseId} {r.HolderName} -> territory {r.DestTerritory} {Areas[r.DestTerritory]} PopRange {r.PopRange} " +
            $"({p.X:F3},{p.Y:F3},{p.Z:F3}) [{r.DestSource}]; ward instance OPEN; INFERRED effect, never run live");
        if (!ports.Arrive(r.DestTerritory, Math.Round(p.X, 3), Math.Round(p.Y, 3), Math.Round(p.Z, 3), Math.Round(r.DestFacing, 4), "housing warp " + r.WarpRow))
        {
            ports.Log($"HOUSING arrival refused: warp {r.WarpRow} -> {r.DestTerritory}; the character stays where it is");
            return new(false, "arrival-refused", warpRow, r.DestTerritory);
        }
        return d;
    }
}

/// <summary>E27 wire-housing self check (fake ports, no Bridge, no files). Optional hook: `E27.HousingChecks.Run(Check);` in the self-test list.</summary>
public static class HousingChecks
{
    public static void Run(Action<bool, string> check)
    {
        var before = Environment.GetEnvironmentVariable(HousingHost.Switch);
        try
        {
            Environment.SetEnvironmentVariable(HousingHost.Switch, null);
            check(HousingHost.FromEnvironment() is null, "housing: OF_HOUSING unset -> no host (the Bridge field stays null, the message is ignored)");
            Environment.SetEnvironmentVariable(HousingHost.Switch, "2");
            check(HousingHost.FromEnvironment() is null, "housing: OF_HOUSING=2 -> no host");
            Environment.SetEnvironmentVariable(HousingHost.Switch, "1");
            var host = HousingHost.FromEnvironment();
            check(host is not null, "housing: OF_HOUSING=1 -> host");
            if (host is null) return;
            var ferry = HousingHost.WardWarps.Single(w => w.WarpRow == 131160);
            var stateAtGate = new RoomWarpState(129, ferry.HolderPosition, false, false, false, false, false, new HashSet<int> { 66750 });
            int attempts = 0;
            var refusing = new RoomWarpPorts(() => stateAtGate, (_, _, _, _, _, _) => { attempts++; return false; },
                _ => throw new InvalidOperationException("unexpected interior"), _ => {}, _ => {});
            var bare = host.Handle(new JsonObject { ["warpRow"] = 131160 }, (_, _) => true, refusing);
            check(!bare.Ok && bare.Reason == "invalid-housing-target" && attempts == 0, "housing: a bare row cannot board the Mist ferry");
            var request = new JsonObject { ["type"] = HousingHost.MessageType, ["warpRow"] = 131160, ["handler"] = 131160,
                ["target"] = (1L << 32) | ferry.HolderInstance, ["targetType"] = 1 };
            var refusal = host.Handle(request, (_, _) => true, refusing);
            check(!refusal.Ok && refusal.Reason == "arrival-refused" && attempts == 1, "housing: failed arrival must not retry or report success");
            foreach (var (name, line, state, served, reason, arrive) in Cases())
            {
                var says = new List<string>(); var logs = new List<string>(); var arrivals = new List<string>();
                var ports = new RoomWarpPorts(() => state, (t, x, y, z, r, why) => { arrivals.Add($"{t} {x:F3} {y:F3} {z:F3} {r:F4}"); return true; },
                    _ => arrivals.Add("inside"), says.Add, logs.Add);
                var d = host.Handle(JsonNode.Parse(line)!.AsObject(), served, ports);
                check(d.Reason == reason && arrivals.SequenceEqual(arrive is null ? Array.Empty<string>() : new[] { arrive }) && (d.Ok ? says.Count == 0 : says.Count == 1 && logs.Count == 1),
                    $"housing: {name} -> {reason}{(arrive is null ? "" : " arrive " + arrive)} (got {d.Reason}, arrivals [{string.Join(";", arrivals)}], says {says.Count}, logs {logs.Count})");
            }
        }
        finally { Environment.SetEnvironmentVariable(HousingHost.Switch, before); }
    }

    /// <summary>The message lines are the ones work/original-client-run/e27_housing_replay_check.py produces from Talk 766 packets.</summary>
    public static IEnumerable<(string, string, RoomWarpState, Func<int, Vector3, bool>, string, string?)> Cases()
    {
        var none = new HashSet<int>(); var mistDone = new HashSet<int> { 66750 };
        RoomWarpState S(int t, Vector3 feet, IReadOnlySet<int> done, bool combat = false, bool pending = false) => new(t, feet, combat, false, false, false, pending, done);
        Func<int, Vector3, bool> yes = (_, _) => true, no = (_, _) => false;
        var limsa = new Vector3(-191f, 1f, 211f);
        const string enter = "{\"type\":\"housing-warp\",\"warpRow\":131148,\"handler\":131148,\"target\":4294967297,\"targetType\":1}";
        const string exit = "{\"type\":\"housing-warp\",\"warpRow\":131149,\"handler\":131149,\"target\":4294967297,\"targetType\":1}";
        const string mist = "{\"type\":\"housing-warp\",\"warpRow\":131160,\"handler\":131160,\"target\":4297437457,\"targetType\":1}";
        const string lavender = "{\"type\":\"housing-warp\",\"warpRow\":131150,\"handler\":131150,\"target\":4299473978,\"targetType\":1}";
        const string goblet = "{\"type\":\"housing-warp\",\"warpRow\":131162,\"handler\":131162,\"target\":4299633075,\"targetType\":1}";
        const string empyreum = "{\"type\":\"housing-warp\",\"warpRow\":131395,\"handler\":131395,\"target\":4303108453,\"targetType\":1}";
        yield return ("enter-house door in 339", enter, S(339, Vector3.Zero, none), yes, "house-interior-open", null);
        yield return ("enter-house door outside a housing area", enter, S(129, Vector3.Zero, none), yes, "not-in-housing-area", null);
        yield return ("exit-house door in 282", exit, S(282, Vector3.Zero, none), yes, "house-exit-open", null);
        yield return ("exit-house door outside a house", exit, S(339, Vector3.Zero, none), yes, "not-in-house", null);
        var origin = HousingHost.WardWarps.Single(w => w.WarpRow == 131160).HolderPosition;
        foreach (var axis in new[] { Vector3.UnitX, Vector3.UnitY, Vector3.UnitZ })
        {
            var invalid = new Vector3(axis.X == 1 ? float.NaN : origin.X, axis.Y == 1 ? float.NaN : origin.Y, axis.Z == 1 ? float.NaN : origin.Z);
            yield return ($"Mist invalid {axis}", mist, S(129, invalid, mistDone), yes, "too-far", null);
        }
        yield return ("Mist at radius", mist, S(129, origin + Vector3.UnitY * 8f, mistDone), yes, "ok", "339 -64.066 2.066 93.610 -3.1416");
        yield return ("Mist outside radius", mist, S(129, origin + Vector3.UnitY * 8.01f, mistDone), yes, "too-far", null);
        yield return ("Mist in duty", mist, S(129, limsa, mistDone) with { InDuty = true }, yes, "in-duty", null);
        yield return ("Mist returning", mist, S(129, limsa, mistDone) with { DeathReturning = true }, yes, "death-return", null);
        yield return ("Mist mounted", mist, S(129, limsa, mistDone) with { Mounted = true }, yes, "mounted", null);
        yield return ("Mist ferry without 66750", mist, S(129, limsa, none), yes, "quest-required-66750", null);
        yield return ("Mist ferry in combat", mist, S(129, limsa, mistDone, combat: true), yes, "in-combat", null);
        yield return ("Mist ferry while a zone change is pending", mist, S(129, limsa, mistDone, pending: true), yes, "zone-change-pending", null);
        yield return ("Mist ferry from another territory", mist, S(128, limsa, mistDone), yes, "wrong-territory", null);
        yield return ("Mist ferry too far from 雷雷納斯", mist, S(129, new Vector3(-150f, 1f, 211f), mistDone), yes, "too-far", null);
        yield return ("Mist ferry, 339 not served", mist, S(129, limsa, mistDone), no, "destination-not-served", null);
        yield return ("Mist ferry, 339 served", mist, S(129, limsa, mistDone), yes, "ok", "339 -64.066 2.066 93.610 -3.1416");
        var boat = S(148, new Vector3(200f, -32f, 323f), none);
        var gate = S(131, new Vector3(33f, 10f, 158f), new HashSet<int> { 66749 });
        yield return ("Lavender Beds not served", lavender, boat, no, "destination-not-served", null);
        yield return ("Lavender Beds ferry", lavender, boat, (t,p) => t == 340 && p == new Vector3(10.395f, 2.611f, 204.643f), "ok", "340 10.395 2.611 204.643 -2.6479");
        yield return ("Goblet without 66749", goblet, S(131, gate.Feet, none), yes, "quest-required-66749", null);
        yield return ("Goblet not served", goblet, gate, no, "destination-not-served", null);
        yield return ("Goblet gate", goblet, gate, (t,p) => t == 341 && p == new Vector3(31.761f, -10.92f, -215.354f), "ok", "341 31.761 -10.920 -215.354 -0.6647");
        yield return ("Empyreum point OPEN", empyreum, S(418, new Vector3(153f, -20f, 63f), new HashSet<int> { 67783 }), yes, "destination-point-open", null);
        yield return ("Empyreum without 67783", empyreum, S(418, new Vector3(153f, -20f, 63f), none), yes, "quest-required-67783", null);
        yield return ("unknown warp row", "{\"type\":\"housing-warp\",\"warpRow\":131088,\"handler\":131088}", S(140, Vector3.Zero, none), yes, "unknown-housing-warp", null);
    }
}
