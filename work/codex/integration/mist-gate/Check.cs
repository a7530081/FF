using System.Globalization;
using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.OriginalFront.E27;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

internal static class MistGateCheck
{
    public static int Main(string[] args)
    {
        try
        {
            Run(args);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }

    private static void Run(string[] args)
    {
        foreach (var key in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k =>
                     k.StartsWith("OF_", StringComparison.OrdinalIgnoreCase) || k.StartsWith("FFXIV_", StringComparison.OrdinalIgnoreCase)).ToArray())
            Environment.SetEnvironmentVariable(key, null);
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        int count = 0;
        void Check(bool passed, string reason)
        {
            if (!passed) throw new InvalidOperationException(reason);
            count++;
        }

        HousingChecks.Run(Check);
        Console.WriteLine($"HousingChecks: {count} passed");
        string raw = File.ReadAllText(args[1]);
        JsonObject Request() => JsonNode.Parse(raw)!.AsObject();
        var catalog = TerritoryCatalog.Load(args[0], eager: false);
        var served = HousingHost.Served(catalog);
        var host = new HousingHost();
        var ferry = HousingHost.WardWarps.Single(w => w.WarpRow == 131160);
        var npc = catalog.Npcs.Placements[129].Single(n => n.InstanceId == 2470161);
        var warp = catalog.Travel.Warps.Single(w => w.WarpRow == 131160);
        var start = new RoomWarpState(129, npc.Position, false, false, false, false, false, new HashSet<int> { 66750 });
        var point = ferry.Dest!.Value;
        Check(HousingHost.MistSource([npc], [warp]), "actual NPC and travel source");
        Check(!HousingHost.MistSource([], [warp]), "absent NPC");
        Check(!HousingHost.MistSource([npc, npc], [warp]), "ambiguous NPC");
        Check(!HousingHost.MistSource([npc], []), "absent warp");
        Check(!HousingHost.MistSource([npc], [warp, warp]), "ambiguous warp");
        foreach (var bad in new[] { npc with { BaseId = 1 }, npc with { InstanceId = 1 }, npc with { TerritoryId = 128 },
            npc with { Position = Vector3.Zero }, npc with { Position = new(float.NaN) }, npc with { Functions = [] },
            npc with { LevelRow = null } })
            Check(!HousingHost.MistSource([bad], [warp]), "invalid NPC accepted");
        foreach (var bad in new[] { warp with { SourceKind = "EObj" }, warp with { SourceId = 1 }, warp with { Subtype = "fare-transport" },
            warp with { TerritoryId = 128 }, warp with { DestTerritoryId = 136 }, warp with { DestPopRangeId = 4323020 },
            warp with { Gil = 40 }, warp with { ClassLevel = 50 }, warp with { CompleteParam = 0 },
            warp with { RequiredQuests = [] }, warp with { RequiredQuests = [66750, 66749] }, warp with { RequiredQuests = [66749] },
            warp with { Placements = [] }, warp with { Placements = [new(2470161, Vector3.Zero)] },
            warp with { Placements = [new(1000868, npc.Position)] }, warp with { Placements = [warp.Placements[0], warp.Placements[0]] } })
            Check(!HousingHost.MistSource([npc], [bad]), "invalid route accepted");

        int attempts = 0;
        void Replay(JsonObject request, string reason, RoomWarpState? state = null, bool accept = true)
        {
            attempts = 0;
            var ports = new RoomWarpPorts(() => state ?? start, (t, x, y, z, rotation, why) => {
                attempts++;
                Check(t == 339 && x == -64.066 && y == 2.066 && z == 93.61 && rotation == -3.1416, "incorrect arrival");
                return accept;
            }, _ => throw new InvalidOperationException("interior attempted"), _ => {}, _ => {});
            var decision = host.Handle(request, served, ports);
            Check(decision.Reason == reason && decision.Ok == (reason == "ok") &&
                attempts == (reason is "ok" or "arrival-refused" ? 1 : 0), $"expected {reason}, got {decision.Reason}, attempts {attempts}");
        }

        Replay(Request(), "destination-not-served");
        Check(catalog.RegisterMistFerry() && catalog.RegisterMistFerry(), "ferry registration");
        Check(served(339, point), "registered landing");
        var mist = catalog.Maps[339];
        Check(served(339, mist.Pops[4664433].Position), "ferry pop");
        Check(mist.Pops.ContainsKey(4323020) && !served(339, mist.Pops[4323020].Position), "separate walk pop");
        Check(!served(339, Vector3.Zero) && !served(339, new(float.NaN)), "unapproved landing");
        Check(mist.Exits.Count == 2 && mist.Exits.All(e => e.DestinationTerritoryId == 135 && e.DestinationPopId == 4374794), "return pair");
        Check(catalog.FieldMaps[135].Exits.Any(e => e.InstanceId == 4387469 && e.DestinationTerritoryId == 339 && e.DestinationPopId == 4323020), "independent walk");
        Replay(Request(), "ok");
        Replay(Request(), "arrival-refused", accept: false);
        Replay(Request(), "quest-required-66750", start with { CompletedQuests = new HashSet<int> { 66749 } });
        Replay(Request(), "wrong-territory", start with { Territory = 135 });
        Replay(Request(), "zone-change-pending", start with { ZonePending = true });
        Replay(Request(), "too-far", start with { Feet = npc.Position + new Vector3(0, 8.1f, 0) });
        foreach (var key in Request().Select(x => x.Key))
        {
            var missing = Request();
            missing.Remove(key);
            Replay(missing, "invalid-housing-target");
        }
        foreach (var (key, value) in new (string, string)[] {
            ("type", "1"), ("type", "\"warp\""), ("handler", "131109"), ("handler", "131111"), ("handler", "131160.0"),
            ("warpRow", "131150"), ("warpRow", "true"), ("warpRow", "4295098456"), ("warpRow", "131160.0"),
            ("targetType", "2"), ("targetType", "false"), ("targetType", "257"), ("targetType", "1.0"),
            ("target", "2470161"), ("target", "4297437458"), ("target", "4295968164"), ("target", "\"4297437457\""),
            ("target", "18446744073709551615"), ("target", "null"), ("target", "[]"), ("target", "{}"),
            ("quest", "66750"), ("completedQuests", "[66750]"), ("destTerritory", "136"), ("gil", "-40"), ("feet", "[0,0,0]") })
        {
            var spoof = Request();
            spoof[key] = JsonNode.Parse(value);
            Replay(spoof, "invalid-housing-target");
        }
        Replay(JsonNode.Parse(raw.Replace("{", "{\"handler\":131109,"))!.AsObject(), "invalid-housing-target");
        Replay(Request(), "ok");
        GateBridgeReplay.Run(args[0], Path.GetDirectoryName(args[1])!, raw, Check);
        Console.WriteLine($"Mist gate: {count} checks passed including housing regression, normal arrival, denied arrival and malformed requests");
    }
}
