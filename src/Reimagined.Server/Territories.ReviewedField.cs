using System.Text.Json;
using Reimagined.Runs;
using Reimagined.Combat;

namespace Reimagined.Server;

public sealed partial class TerritoryCatalog
{
    // This is an opt-in overlay, never a refresh of the served index. Buildings and
    // scenario-specific siblings have different territory numbers even on the same map.
    private void TryReviewedField398(JsonElement main)
    {
        if (Environment.GetEnvironmentVariable("OF_E27_HW_398") != "1" ||
            Environment.GetEnvironmentVariable("OF_SCENES_NEW") != "1" ||
            Environment.GetEnvironmentVariable("OF_E27_EXPANSION_NPCS") != "1" ||
            !ExpansionQuestTrials.RequestsTerrain398(Environment.GetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL")))
            return;
        const int id = 398;
        const string bg = "d2f1", path = "ex1/02_dra_d2/fld/d2f1";
        if (Map(id) != null) return;
        try
        {
            static void Require(bool ok) { if (!ok) throw new InvalidDataException("field-398 identity or landing mismatch"); }
            static bool Matches(JsonElement row) => row.GetProperty("territoryId").GetInt32() == id &&
                row.GetProperty("intendedUse").GetInt32() == 1 && row.GetProperty("bgPath").GetString() == path &&
                row.GetProperty("city").ValueKind == JsonValueKind.Null;
            var old = main.GetProperty(bg);
            Require(Matches(old) && old.GetProperty("served").ValueKind == JsonValueKind.Null &&
                !collisions.ContainsKey(bg) && !AllMaps.Any(m => m.BgName == bg));
            using var source = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(ProjectRoot,
                "data/original-client/e27-xter-hw/served-expected.json")));
            Require(source.RootElement.GetProperty("schema").GetString() == "e27-xter-hw-served-expected/1");
            var row = source.RootElement.GetProperty("territories").GetProperty(bg);
            Require(Matches(row) && row.GetProperty("served").GetString() == "field" &&
                row.GetProperty("collision").GetBoolean() && row.GetProperty("markers").GetBoolean() &&
                old.GetProperty("placeName").GetString() == row.GetProperty("placeName").GetString());
            var cache = Path.Combine(ProjectRoot, "state/conversion-cache/territories", bg);
            var pack = new Lazy<TerritoryCollision>(() => TerritoryCollision.Load(
                Path.Combine(cache, "collision/collision.rcol"), bg), LazyThreadSafetyMode.ExecutionAndPublication);
            var field = ReadMap(id, null, Path.Combine(cache, "scene/markers.json"), pack, "field",
                row.GetProperty("placeName").GetString(), ["field-398 overlay: global geometry gate predates this pack"]);
            var origin = fieldMaps[397];
            Require(field.BgName == bg && field.BgPath == "bg/" + path && origin.BgName == "r2f1");
            // A missing exit or a broken destination in either direction must leave the overlay off.
            static bool Paired(TerritoryMap from, TerritoryMap to, long exit, long destination, long back) =>
                from.Exits.Count(e => e.InstanceId == exit && e.DestinationTerritoryId == to.TerritoryId &&
                    e.DestinationPopId == destination && e.ReturnPopId == back) == 1 &&
                to.Pops.TryGetValue(destination, out var point) &&
                // Validate the feet used by GroundedPops. Only the known 397 return marker
                // may be elevated; reject even a valid floor on a neighbouring tile.
                FieldTerritory.Stand(to.Collision, point.Position) is { } feet &&
                feet.X == point.Position.X && feet.Z == point.Position.Z &&
                (to.TerritoryId == 397 && destination == 5851114
                    ? point.Position.Y - feet.Y is >= -0.001f and <= 2f
                    : to.Collision.Mover.CanStandAt(point.Position) && MathF.Abs(point.Position.Y - feet.Y) <= 0.1f) &&
                to.Collision.Mover.CanStandAt(feet);
            Require(Paired(origin, field, 5851147, 5851120, 5851114) &&
                Paired(field, origin, 5851122, 5851114, 5851120));
            fieldMaps.Add(id, field);
            collisions.Add(bg, pack);
        }
        catch (Exception e) when (e is InvalidDataException or IOException or JsonException or
            KeyNotFoundException or InvalidOperationException or FormatException or UnauthorizedAccessException or
            OverflowException or ArgumentException or IndexOutOfRangeException)
        {
            Issues.Add($"398 overlay unavailable ({e.GetType().Name})");
        }
    }
}
