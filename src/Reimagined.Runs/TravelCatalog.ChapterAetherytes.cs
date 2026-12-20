using System.Collections.ObjectModel;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Runs;

public sealed partial class TravelCatalog
{
    // Interaction is at the crystal marker. Its PopRange is the separate travel destination.
    public sealed record ChapterCrystal(int Id, int Territory, long InstanceId, double X, double Y, double Z);
    public IReadOnlyDictionary<int, ChapterCrystal> ChapterCrystals { get; private init; } =
        new ReadOnlyDictionary<int, ChapterCrystal>(new Dictionary<int, ChapterCrystal>());

    public static bool ChapterTravelEnabled =>
        Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN") == "1" &&
        Environment.GetEnvironmentVariable("OF_MSQ_BATCH") == "1";

    // The original 68 IDs retain their existing attunement path, including the seven
    // missing arrivals at the Gold Saucer. Supplements cannot amend an existing row.
    public static bool IsOriginalAetheryte(int id) =>
        id is >= 2 and <= 55 or >= 62 and <= 69 or 88 or 89 or >= 93 and <= 95 or 125;

    // LF-normalized local sheets. verify.py independently joins the crystal BaseId,
    // PopRange, coordinates and facing to the reviewed conversion marker files.
    private static readonly (string Suffix, int Count, string Hash)[] ChapterSheets =
    [
        ("hw", 21, "a1b2d64b5f201b296b09daf01f41098275a468cd5ffe15a4828ec78b0f9dd796"),
        ("sb", 43, "b9604324fceb9d63414fc1d6991220af3c377efb0c102331939b2dbcca8e4b8f"),
        ("shb", 35, "0d4efc5db4bc035859f08f6ffdec17bc5f966a382c28f58990c799addda605ee"),
        ("ew", 60, "b2aaa8229d1aac3ea2458cf421d8bc27b511c0bcaef20535ba6c7da7e153cb4f"),
        ("dt", 46, "30c710ae5a3b70d00b051b129f27aec171be9616ad010d9a93675248089150dd")
    ];

    private static JsonDocument ReadSheet(string path, string hash)
    {
        var file = new FileInfo(path);
        if (file.Directory!.Attributes.HasFlag(FileAttributes.ReparsePoint) ||
            file.Attributes.HasFlag(FileAttributes.ReparsePoint) || file.Length is <= 0 or > 256 * 1024)
            throw new InvalidDataException("invalid chapter sheet");
        var text = File.ReadAllText(file.FullName, new UTF8Encoding(false, true))
            .Replace("\r\n", "\n", StringComparison.Ordinal);
        var digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
        if (!digest.Equals(hash, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("unreviewed chapter sheet");
        return JsonDocument.Parse(text);
    }

    private sealed record ChapterStop(int Id, string Kind, string Name, int Zone, bool Listed, int Group,
        string Bg, long Pop, double X, double Y, double Z, double Facing, ChapterCrystal Crystal,
        int FeeX, int FeeY);

    /// <summary>Call after WithFlight and before AttachTravel. The host must find this exact
    /// PopRange on a loaded public map and check its position and facing. No visits are granted.</summary>
    public TravelCatalog WithChapterAetherytes(string travelData,
        Func<int, string, long, double[], double, bool> landing, Action<string> say)
    {
        if (!ChapterTravelEnabled || ChapterCrystals.Count != 0) return this;
        try
        {
            if (Aetherytes.Count != 68 || !Aetherytes.Keys.All(IsOriginalAetheryte))
                throw new InvalidDataException("unexpected base aetherytes");
            var candidates = new Dictionary<int, ChapterStop>();
            foreach (var (suffix, count, hash) in ChapterSheets)
            {
                var path = suffix == "hw"
                    ? Path.Combine(Directory.GetParent(Path.TrimEndingDirectorySeparator(travelData))!.FullName,
                        "e27-blk-npcs-hw", "aetherytes.json")
                    : Path.Combine(travelData, $"aetherytes-{suffix}.json");
                using var doc = ReadSheet(path,hash);
                var rows = doc.RootElement.GetProperty("aetherytes");
                if (doc.RootElement.GetProperty("schema").GetInt32() != 1 || rows.GetArrayLength() != count)
                    throw new InvalidDataException("unexpected chapter schema");
                foreach (var row in rows.EnumerateArray())
                {
                    int id = row.GetProperty("aetheryteId").GetInt32();
                    if (IsOriginalAetheryte(id)) continue;
                    // All quest-gated exits in these sheets are invisible, without a
                    // physical crystal. Never project them as attunable destinations.
                    if (row.GetProperty("invisible").GetBoolean() ||
                        row.GetProperty("requiredQuest").ValueKind != JsonValueKind.Null) continue;
                    var stop = ReadChapterStop(row, id);
                    if (!candidates.TryAdd(id, stop) && candidates[id] != stop)
                        throw new InvalidDataException("conflicting chapter stop");
                }
            }
            if (candidates.Count != 141 || candidates.Values.Select(s => s.Crystal.InstanceId).Distinct().Count() != 141 ||
                candidates.Values.Select(s => (s.Zone, s.Pop)).Distinct().Count() != 141)
                throw new InvalidDataException("ambiguous chapter markers");

            var approved = new List<ChapterStop>();
            foreach (var stop in candidates.Values)
                if (landing(stop.Zone, stop.Bg, stop.Pop, [stop.X, stop.Y, stop.Z], stop.Facing))
                    approved.Add(stop);

            var aethers = Aetherytes.ToDictionary(p => p.Key, p => p.Value);
            var prices = Telepo.ToDictionary(p => p.Key, p => p.Value);
            // Some HW interiors have no local crystal. Their departure cost must
            // still use the verified map coordinates rather than the fallback fee.
            var clientData = Directory.GetParent(Path.TrimEndingDirectorySeparator(travelData))!.FullName;
            using var supplement = ReadSheet(Path.Combine(clientData, "e27-xter-hw", "travel-index-supplement.json"),
                "155ad33f362f09793642b899b69e6e0c48657dfd8d31738e2f1be12944a0adbc");
            var telepo = supplement.RootElement.GetProperty("telepo");
            foreach (var zone in new int[] {397,398,399,400,401,402,418,419,428,433,463,478})
            {
                var price = telepo.GetProperty(zone.ToString(System.Globalization.CultureInfo.InvariantCulture));
                var point = ((double)price.GetProperty("x").GetInt32(), (double)price.GetProperty("y").GetInt32());
                if (price.GetProperty("expansion").GetInt32() != 300 || point.Item1 <= 0 || point.Item2 <= 0 ||
                    (!prices.TryAdd(zone,point) && prices[zone] != point))
                    throw new InvalidDataException("inconsistent departure cost");
            }
            var crystals = new Dictionary<int, ChapterCrystal>();
            // Shards have no standalone teleport listing. Keep them closed unless the
            // network's single main crystal passed the same runtime terrain checks.
            var hubs = approved.Where(p => p.Listed && p.Group > 0).ToDictionary(p => p.Group);
            foreach (var stop in approved)
            {
                if (!stop.Listed && (!hubs.TryGetValue(stop.Group, out var hub) ||
                    hub.Zone != stop.Zone && !(hub is { Id:70, Zone:418 } && stop is { Zone:419, Id:>=83 and <=87, Group:4 })))
                    continue;
                if (!prices.TryAdd(stop.Zone, (stop.FeeX, stop.FeeY)) &&
                    prices[stop.Zone] != ((double)stop.FeeX, (double)stop.FeeY))
                    throw new InvalidDataException("inconsistent teleport cost input");
                aethers.Add(stop.Id, new TravelAether(stop.Id, stop.Name, stop.Kind, stop.Zone,
                    stop.Listed, stop.Group, false, null, [stop.X, stop.Y, stop.Z], stop.Facing));
                crystals.Add(stop.Id, stop.Crystal);
            }
            say($"Chapter travel verified {crystals.Count} physical crystals of {candidates.Count}");
            if (crystals.Count == 0) return this;
            return new TravelCatalog
            {
                Aetherytes = new ReadOnlyDictionary<int, TravelAether>(aethers),
                Telepo = new ReadOnlyDictionary<int, (double X, double Y)>(prices),
                ChapterCrystals = new ReadOnlyDictionary<int, ChapterCrystal>(crystals),
                Mounts = Mounts, Territories = Territories, CityFlights = CityFlights, Flight = Flight, ZoneLines = ZoneLines
            };
        }
        catch (Exception ex) when (ex is InvalidDataException or IOException or UnauthorizedAccessException
            or JsonException or KeyNotFoundException or InvalidOperationException or ArgumentException
            or FormatException or OverflowException)
        {
            say($"Chapter travel disabled ({ex.GetType().Name})");
            return this;
        }
    }

    private static ChapterStop ReadChapterStop(JsonElement row, int id)
    {
        int zone = row.GetProperty("territory").GetInt32(), group = row.GetProperty("aethernetGroup").GetInt32();
        var name = row.GetProperty("name").GetString();
        var kind = row.GetProperty("kind").GetString();
        bool listed = row.GetProperty("teleportListed").GetBoolean();
        // Territory 1188, crystal 204: only the fourth recorded PopRange
        // has a standable floor at its exact coordinates. Never invent a fallback.
        int slot = id == 204 ? 3 : 0;
        var arrival = slot == 0 ? row.GetProperty("arrival") : row.GetProperty("levels")[slot];
        var bg = arrival.GetProperty("bg").GetString();
        var pop = arrival.GetProperty("levelId").GetInt64();
        var facing = arrival.GetProperty("facing").GetDouble();
        var spot = row.GetProperty("crystal").EnumerateArray().Single();
        var instance = spot.GetProperty("instanceId").GetInt64();
        var price = row.GetProperty("territoryTelepo");
        var fx = price.GetProperty("x").GetInt32();
        var fy = price.GetProperty("y").GetInt32();
        if (id <= 0 || zone <= 0 || group is < 0 or > 15 || (group is > 0 and < 7 && !(group == 4 && (zone == 418 && id is 70 or 80 or 81 or 82 ||
                zone == 419 && id is >=83 and <=87) || group == 6 && zone == 478 && id is 75 or 90)) ||
            kind != (listed ? "aetheryte" : "aethernet-shard") || !listed && group == 0 ||
            string.IsNullOrWhiteSpace(name) || string.IsNullOrWhiteSpace(bg) || spot.GetProperty("bg").GetString() != bg ||
            pop <= 0 || instance <= 0 || instance == pop || fx <= 0 || fy <= 0 || !double.IsFinite(facing) ||
            arrival.GetProperty("slot").GetInt32() != slot || arrival.GetProperty("gap").ValueKind != JsonValueKind.Null ||
            id == 204 && (zone != 1188 || pop != 10566195) ||
            row.GetProperty("levels")[slot].GetProperty("levelId").GetInt64() != pop)
            throw new InvalidDataException("unverified chapter stop");
        var p = Point(arrival);
        var c = Point(spot);
        return new ChapterStop(id, kind, name, zone, listed, group, bg, pop, p[0], p[1], p[2], facing,
            new ChapterCrystal(id, zone, instance, c[0], c[1], c[2]), fx, fy);

        static double[] Point(JsonElement value)
        {
            var p = value.GetProperty("position").EnumerateArray().Select(n => n.GetDouble()).ToArray();
            if (p.Length != 3 || !p.All(double.IsFinite)) throw new InvalidDataException("invalid travel point");
            return p;
        }
    }
}
