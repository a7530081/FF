using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class TravelCatalog
{
    // LF-normalized, reviewed against the local Warp, WarpCondition, Level, ENpcBase and ENpcResident rows.
    // verify_routes.py --sheets rechecks the source bindings. The client never supplies a price or landing.
    private const string SaucerManifest = "597cc57b3222f6124f57757885f91a5cfc825c3cbda81cdf4190d07dc9496f09";

    public void AttachSaucerDesks(string travelData, Func<int,long,double[]?,double,(double[] Arrival, double Facing)> landing)
    {
        string data = Path.GetFullPath(Path.Combine(travelData, ".."));
        string path = Path.Combine(data, "../../work/codex/integration/gold-activity/routes.json");
        string raw = File.ReadAllText(path).Replace("\r\n", "\n", StringComparison.Ordinal);
        if (!Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(raw)))
                .Equals(SaucerManifest, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("unreviewed saucer desk data");
        using var manifest = JsonDocument.Parse(raw);
        using var warps = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(travelData, "warps.json")));
        var routes = manifest.RootElement.GetProperty("routes").EnumerateArray().ToArray();
        var service = new Dictionary<int, FlightDesk>(CityFlights);
        var actors = new Dictionary<int, JsonElement[]>();
        foreach (var route in routes)
        {
            int row = Number(route, "row"), zone = Number(route, "territory"), site = Number(route, "instance");
            int target = Number(route, "dest"), pop = Number(route, "pop"), fee = Number(route, "fee");
            int condition = Number(route, "condition");
            int[] required = route.GetProperty("required").EnumerateArray().Select(q => q.GetInt32()).ToArray();
            var feet = route.GetProperty("position").EnumerateArray().Select(p => p.GetDouble()).ToArray();
            if (!actors.TryGetValue(zone, out var candidates))
            {
                using var file = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(data, "npcs", zone + ".json")));
                if (Number(file.RootElement, "territory") != zone) throw new InvalidDataException($"NPC zone {zone}");
                actors[zone] = candidates = file.RootElement.GetProperty("npcs").Clone().EnumerateArray().ToArray();
            }
            var npc = (zone == 388 ? candidates.Append(manifest.RootElement.GetProperty("keeper")) : candidates)
                .Single(n => n.TryGetProperty("instanceId", out var id) && id.ValueKind == JsonValueKind.Number && id.GetInt32() == site);
            var handler = npc.GetProperty("handlers").EnumerateArray().Single(h =>
                h.GetProperty("kind").GetString() == "Warp" && Number(h, "handlerId") == row);
            var gate = handler.GetProperty("condition");
            var warp = warps.RootElement.GetProperty("warps").EnumerateArray().Single(w => Number(w, "warpRow") == row);
            if (service.ContainsKey(row) || !routes.Any(r => Number(r, "territory") == target && Number(r, "dest") == zone)
                || Number(npc, "enpcBaseId") != Number(route, "base")
                || npc.GetProperty("spawn").GetProperty("policy").GetString() != "standing"
                || !npc.GetProperty("position").EnumerateArray().Select(p => p.GetDouble()).SequenceEqual(feet)
                || Number(handler, "destTerritory") != target || Number(handler, "destPopRange") != pop
                || Number(gate, "row") != condition || Number(gate, "gil") != fee || Number(gate, "classLevel") != 0
                || !gate.GetProperty("requiredQuests").EnumerateArray().Select(q => q.GetInt32()).SequenceEqual(required)
                || Number(warp, "warpLogic") != 1 || Number(warp, "warpCondition") != condition
                || Number(warp, "popRange") != pop || Number(warp, "destTerritory") != target)
                throw new InvalidDataException($"invalid saucer desk {row}");
            // The current s1t1 and f1t1 layouts omit these Level (type 40) pops.
            // Both independent inbound city desks must name the same destination.
            double[]? cityFeet = null;
            double cityYaw = 0;
            if (target is 128 or 130 or 132)
            {
                var holder = warp.GetProperty("holders").EnumerateArray().Single();
                cityFeet = holder.GetProperty("destPosition").EnumerateArray().Select(n => n.GetDouble()).ToArray();
                cityYaw = holder.GetProperty("destYaw").GetDouble();
                if (Number(holder, "destPopRangeId") != pop || cityFeet.Length != 3 || !cityFeet.All(double.IsFinite)
                    || !double.IsFinite(cityYaw) || CityFlights.Values.Count(f => f.Destination == target
                    && f.Arrival.SequenceEqual(cityFeet) && f.Facing == cityYaw) != 2)
                    throw new InvalidDataException($"inconsistent city location {target}/{pop}");
            }
            var (arrival, facing) = landing(target, pop, cityFeet, cityYaw);
            if (arrival.Length != 3 || !arrival.All(double.IsFinite) || !double.IsFinite(facing))
                throw new InvalidDataException($"invalid saucer landing {row}");
            service.Add(row, new FlightDesk(zone, site, feet, target, (double[])arrival.Clone(), facing, fee, required, Saucer:true));
        }
        // Publish as a single immutable set, so an invalid return cannot enable its outbound leg.
        CityFlights = service;
        static int Number(JsonElement element, string key) => element.GetProperty(key).GetInt32();
    }
}
