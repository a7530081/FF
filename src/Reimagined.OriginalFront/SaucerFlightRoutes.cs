using System.Numerics;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>Use the host's live maps and the existing city-flight message. Never dispatch to a missing map.</summary>
internal static class SaucerFlightRoutes
{
    internal static bool Enabled =>
        Environment.GetEnvironmentVariable("OF_SAUCER") == "1" &&
        Environment.GetEnvironmentVariable("OF_SAUCER_TRAVEL") == "1" &&
        Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN") == "1" &&
        Environment.GetEnvironmentVariable("OF_CITY_FLIGHT") == "1" &&
        Environment.GetEnvironmentVariable("OF_EVENTS") != "0" &&
        Environment.GetEnvironmentVariable("OF_TRAVEL") != "0" &&
        Environment.GetEnvironmentVariable("OF_NO_TRAVEL") != "1";

    internal static void Attach(TravelCatalog catalog, TerritoryCatalog terrain, string travelData, Action<string> log)
    {
        if (!Enabled) return;
        try
        {
            // Validate both directions before registering anything. Only use town-presence maps.
            if (!terrain.Maps.TryGetValue(144, out var hall) || hall.BgName != "w1eb" ||
                !terrain.Maps.TryGetValue(388, out var square) || square.BgName != "w1ed")
                throw new InvalidDataException("missing hall or square map");
            catalog.AttachSaucerDesks(travelData, Landing);
            log("SAUCER travel ready: four verified desk pairs; client question scene unverified");
        }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException
            or System.Text.Json.JsonException or KeyNotFoundException or FormatException or InvalidOperationException)
        {
            log("SAUCER travel disabled: " + error.Message);
        }

        (double[] Arrival, double Facing) Landing(int zone, long popId, double[]? city, double yaw)
        {
            if (!terrain.Maps.TryGetValue(zone, out var map)) throw new InvalidDataException($"missing map {zone}");
            if (!map.Pops.TryGetValue(popId, out var pop))
            {
                if ((zone, popId) is not ((128, 4103399) or (132, 4103382)) || city is null)
                    throw new InvalidDataException($"missing pop {zone}/{popId}");
                pop = new TerritoryPop(popId, new Vector3((float)city[0], (float)city[1], (float)city[2]), yaw);
            }
            if (!double.IsFinite(pop.Facing) || FieldTerritory.Stand(map.Collision, pop.Position) is not {} feet
                || !(Vector3.DistanceSquared(pop.Position, feet) <= 4f)
                || map.Exits.Any(e => e.Contains(feet + Vector3.UnitY * .9f)))
                throw new InvalidDataException($"unverified landing {zone}/{popId}");
            return ([feet.X, feet.Y, feet.Z], pop.Facing);
        }
    }
}
