using System.Numerics;
using System.Text.Json;

namespace Reimagined.OriginalFront;

/// <summary>Read only the two placements needed by the existing currency and lottery operations.</summary>
internal sealed record SaucerCounters(Vector3 Exchange, Vector3 Lottery)
{
    // Same local tolerance as the existing tables. Never take an NPC, distance or
    // player coordinates from the request. A failed placement check affects writes only.
    internal bool Near(string op, int zone, Vector3 feet)
    {
        if (zone != 144) return false;
        return op switch
        {
            "mgp.exchange" => Vector3.DistanceSquared(feet, Exchange) <= 16f,
            "mini.open" or "mini.reveal" or "mini.settle" => Vector3.DistanceSquared(feet, Lottery) <= 16f,
            _ => false
        };
    }

    internal static SaucerCounters? Load(string project, Action<string> report)
    {
        try
        {
            using var table = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/npcs/144.json")));
            var root = table.RootElement;
            if (root.GetProperty("territory").GetInt32() != 144 || root.GetProperty("bg").GetString() != "w1eb" ||
                root.GetProperty("schema").GetString() != "original-client-npcs/1")
                throw new InvalidDataException("counter layout");
            var npcs = root.GetProperty("npcs");
            Vector3 At(int id, int placement, int handler, Vector3 expected)
            {
                var row = npcs.EnumerateArray().Single(x => x.GetProperty("instanceId").GetInt32() == placement);
                var marker = row.GetProperty("levelRow");
                var xyz = row.GetProperty("position");
                if (row.GetProperty("enpcBaseId").GetInt32() != id ||
                    row.GetProperty("spawn").GetProperty("policy").GetString() != "standing" ||
                    marker.GetProperty("row").GetInt32() != placement || marker.GetProperty("territory").GetInt32() != 144 ||
                    marker.GetProperty("match").GetString() != "instanceId" || marker.GetProperty("distance").GetDouble() != 0 ||
                    xyz.GetArrayLength() != 3 ||
                    row.GetProperty("handlers").EnumerateArray().Count(x => x.GetProperty("kind").GetString() == "CustomTalk" &&
                        x.GetProperty("handlerId").GetInt32() == handler) != 1)
                    throw new InvalidDataException("counter identity");
                var location = new Vector3(xyz[0].GetSingle(), xyz[1].GetSingle(), xyz[2].GetSingle());
                if (!(Vector3.DistanceSquared(location, expected) < .001f * .001f))
                    throw new InvalidDataException("counter position");
                return location;
            }
            return new(At(1011038, 5580999, 721136, new(-58.8739f, 1.6f, 27.6345f)),
                At(1010445, 5126537, 721122, new(-49.2812f, 1.6022f, 22.2194f)));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or JsonException
            or KeyNotFoundException or FormatException or InvalidOperationException or OverflowException or ArgumentException)
        {
            report($"Saucer counters unavailable ({e.GetType().Name})");
            return null;
        }
    }
}
