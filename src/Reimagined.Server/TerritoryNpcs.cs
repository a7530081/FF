using System.Numerics;
using System.Text.Json;

namespace Reimagined.Server;

/// <summary>One original EventNPC placement near the player (data/territories/npcs/&lt;bg&gt;.json, docs/territory-npcs.md).
/// Id = ENpcBase/ENpcResident row, InstanceId = LGB instance (equal to the Level row where one exists), Yaw radians about Y.</summary>
public sealed record TerritoryNpcView(int Id, long InstanceId, string? Name, string? Title, double X, double Y, double Z, double Yaw,
    IReadOnlyList<string> Functions, string LayerClass, long? LevelRow, double Distance, bool Visible = true, string? Pop = null);

/// <summary>One aethernet point of a town (Aetheryte sheet row; the plaza crystal or a shard).</summary>
public sealed record TerritoryAethernetView(int AetheryteId, string Name, long MarkerInstanceId, long PopRangeId, TerritoryPointView Position,
    double Range, bool InRange, double Distance);

public sealed record TerritoryNpcPlacement(int TerritoryId, int BaseId, long InstanceId, string? Name, string? Title, Vector3 Position, double Yaw,
    string[] Functions, string LayerClass, long? LevelRow);

public sealed record TerritoryAethernet(int TerritoryId, int AetheryteId, string Name, long MarkerInstanceId, long PopRangeId, Vector3 Position, double Range);

/// <summary>
/// Original EventNPC placements of the served territories (130 w1t1, 131 w1t2, 140 w1f1, 141 w1f2), read from the generated
/// data/territories/npcs files. Festival, test and opening-only layers are not shown (docs/territory-npcs.md layer classes;
/// opening-only belongs to the territory 182 opening variant). Names and titles are the TC sheet values; unnamed actors stay null.
/// </summary>
public sealed class TerritoryNpcs
{
    public const double NearbyRadius = 40.0;
    public const int NearbyLimit = 32;
    /// <summary>The plaza crystal stands on a raised base: its own arrival PopRange (3693863) is 6.6 m from the marker, so the
    /// aethernet range of the crystal is 8 m (shards: their PopRanges are 2.2-3.1 m away, range 4 m).</summary>
    public const double AetheryteRange = 8.0, ShardRange = 4.0;
    /// <summary>Never listed. Opening-only placements (the 182 opening variant's quest NPCs, e.g. 維蒙德 who issues 66130) are listed
    /// and their visibility follows the quest state (StoryQuestHost.Pop, npc-pop-v1).</summary>
    private static readonly HashSet<string> Hidden = new(StringComparer.Ordinal) { "festival", "test" };
    private static readonly (int Territory, string Bg)[] Sources = [(130, "w1t1"), (131, "w1t2"), (140, "w1f1"), (141, "w1f2")];

    private readonly Dictionary<int, TerritoryNpcPlacement[]> byTerritory = [];
    private readonly Dictionary<int, TerritoryAethernet[]> aethernet = [];
    public IReadOnlyDictionary<int, TerritoryNpcPlacement[]> Placements => byTerritory;
    public IReadOnlyDictionary<int, TerritoryAethernet[]> Aethernet => aethernet;
    public List<string> Issues { get; } = [];

    public static TerritoryNpcs Load(string projectRoot)
    {
        var result = new TerritoryNpcs();
        var directory = Path.Combine(projectRoot, "data/territories/npcs");
        foreach (var (territory, bg) in Sources)
            if (!File.Exists(Path.Combine(directory, bg + ".json"))) result.Issues.Add($"{bg}: NPC placement file missing");
        // Data-driven (2026-12-05): every per-bg placement file (data/territories/npcs/<bg>.json with a territoryId), not a fixed list.
        var files = Directory.Exists(directory) ? Directory.EnumerateFiles(directory, "*.json")
            .Where(f => !Path.GetFileNameWithoutExtension(f).Contains('.'))
            .Where(f => Path.GetFileNameWithoutExtension(f) is not ("index" or "station-proposals") && !Path.GetFileNameWithoutExtension(f).StartsWith("model-paths", StringComparison.Ordinal))
            .Order(StringComparer.Ordinal).ToArray() : [];
        foreach (var file in files)
        {
            var bg = Path.GetFileNameWithoutExtension(file);
            // The expansion placement packs are evidence only unless explicitly selected.
            if (Environment.GetEnvironmentVariable("OF_E27_EXPANSION_NPCS") != "1" && bg is
                ("k5e1" or "k5t1" or "x6d1" or "x6d2" or "x6d3" or "x6d6" or "x6d7" or "x6d8" or
                 "x6e1" or "x6e2" or "x6e8" or "x6e9" or "x6eb" or "x6f1" or "x6f2" or "x6f3" or
                 "x6fa" or "x6fb" or "x6fd" or "x6fe" or "x6t1" or "y6d1" or "y6d2" or "y6d3" or
                 "y6e1" or "y6e2" or "y6e3" or "y6f1" or "y6f2" or "y6f3" or "y6fa" or "y6t1")) continue;
            try
            {
                using var document = JsonDocument.Parse(File.ReadAllBytes(file));
                if (!document.RootElement.TryGetProperty("territoryId", out var tid) || !tid.TryGetInt32(out var territory) ||
                    !document.RootElement.TryGetProperty("npcs", out _)) continue;
                var list = new List<TerritoryNpcPlacement>();
                foreach (var n in document.RootElement.GetProperty("npcs").EnumerateArray())
                {
                    var layerClass = n.TryGetProperty("layerClass", out var c) ? c.GetString() ?? "" : "";
                    if (Hidden.Contains(layerClass)) continue;
                    var p = n.GetProperty("position").EnumerateArray().Select(v => v.GetSingle()).ToArray();
                    list.Add(new(territory, n.GetProperty("baseId").GetInt32(), n.GetProperty("instanceId").GetInt64(),
                        n.TryGetProperty("name", out var name) && name.ValueKind == JsonValueKind.String ? name.GetString() : null,
                        n.TryGetProperty("title", out var title) && title.ValueKind == JsonValueKind.String ? title.GetString() : null,
                        new Vector3(p[0], p[1], p[2]), n.TryGetProperty("yaw", out var yaw) ? yaw.GetDouble() : 0,
                        n.TryGetProperty("functions", out var f) ? f.EnumerateArray().Select(v => v.GetString() ?? "").ToArray() : [],
                        layerClass, n.TryGetProperty("levelRow", out var level) ? level.ValueKind == JsonValueKind.Number ? level.GetInt64()
                            : level.ValueKind == JsonValueKind.Object && level.TryGetProperty("row", out var row) && row.TryGetInt64(out var r) ? r : null : null));
                }
                result.byTerritory[territory] = list.ToArray();
            }
            catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException)
            { result.Issues.Add($"{bg}: {error.Message}"); }
        }
        // Ul'dah 130 aethernet: the plaza crystal and its shards (station-proposals.json, Aetheryte sheet rows, LGB markers).
        var proposals = Path.Combine(directory, "station-proposals.json");
        if (File.Exists(proposals))
            try
            {
                using var document = JsonDocument.Parse(File.ReadAllBytes(proposals));
                var a = document.RootElement.GetProperty("aetheryte");
                var points = new List<TerritoryAethernet>();
                void Add(JsonElement e, string nameKey, double range)
                {
                    var marker = e.GetProperty("marker")[0];
                    var p = marker.GetProperty("position").EnumerateArray().Select(v => v.GetSingle()).ToArray();
                    points.Add(new(130, e.GetProperty("aetheryteRow").GetInt32(), e.GetProperty(nameKey).GetString() ?? "",
                        marker.GetProperty("instanceId").GetInt64(), e.GetProperty("popRange").GetInt64(), new Vector3(p[0], p[1], p[2]), range));
                }
                Add(a.GetProperty("primary"), "aethernetName", AetheryteRange);
                foreach (var shard in a.GetProperty("shards").EnumerateArray()) Add(shard, "aethernetName", ShardRange);
                result.aethernet[130] = points.ToArray();
            }
            catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or IndexOutOfRangeException)
            { result.Issues.Add($"station-proposals: {error.Message}"); }
        return result;
    }

    public TerritoryNpcPlacement? Find(int territory, int baseId, long instanceId = 0) =>
        byTerritory.GetValueOrDefault(territory)?.FirstOrDefault(p => p.BaseId == baseId && (instanceId == 0 || p.InstanceId == instanceId));

    public static double Planar(Vector3 a, Vector3 b) => Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));

    /// <summary>Placements within <see cref="NearbyRadius"/> planar metres, nearest first, at most <see cref="NearbyLimit"/>.</summary>
    public IReadOnlyList<TerritoryNpcView> Near(int territory, Vector3 feet)
    {
        if (!byTerritory.TryGetValue(territory, out var all)) return [];
        return all.Select(p => (p, d: Planar(p.Position, feet))).Where(x => x.d <= NearbyRadius)
            .OrderBy(x => x.d).ThenBy(x => x.p.InstanceId).Take(NearbyLimit)
            .Select(x => new TerritoryNpcView(x.p.BaseId, x.p.InstanceId, x.p.Name, x.p.Title, Math.Round(x.p.Position.X, 3), Math.Round(x.p.Position.Y, 3),
                Math.Round(x.p.Position.Z, 3), Math.Round(x.p.Yaw, 4), x.p.Functions, x.p.LayerClass, x.p.LevelRow, Math.Round(x.d, 2))).ToArray();
    }
}
