using System.Numerics;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text.Json;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // 67121: original TC name and objective. All 14 ids and homes are observation-cluster
    // candidates, not native instances. No quest progress, item or drop rules live here.
    private const string SupplyFile = "data/original-client/e27-xter-hw/spawns/397.json";
    private const string SupplyDigest = "C8D7B971882A97CD011291844C5146C04DC65CAD3D092FE6C27AB1DB502A8471";
    internal const string SupplyGroup = "397.ambient.3471.4803";
    private const long FirstSupplySite = 2039700483;
    private const int SupplyCount = 14;
    private static bool SupplyEnabled => Environment.GetEnvironmentVariable("OF_HW_SUPPLY_397") == "1";
    private static readonly ConditionalWeakTable<FieldSpawn,object> ReviewedSupplySpawns = new();

    public static bool SupplySite(long instanceId) =>
        instanceId >= FirstSupplySite && instanceId < FirstSupplySite + SupplyCount;

    public static string? ReviewedSupplyDataset(string project)
    {
        if (!SupplyEnabled || string.IsNullOrWhiteSpace(project)) return null;
        try
        {
            string path = Path.GetFullPath(Path.Combine(project,SupplyFile));
            using var doc = OpenSupplyDataset(path);
            return doc == null ? null : path;
        }
        catch (Exception ex) when (ex is ArgumentException or NotSupportedException or IOException) { return null; }
    }

    internal static bool IsSupplyPath(string path) =>
        Path.GetFileName(path).Equals("397.json",StringComparison.OrdinalIgnoreCase) &&
        Path.GetFullPath(path).Replace('\\','/').EndsWith("/" + SupplyFile,StringComparison.OrdinalIgnoreCase);

    // The caller in the loader revalidates the same bytes it parses, even after a successful preflight.
    internal static JsonDocument? OpenSupplyDataset(string path)
    {
        if (!SupplyEnabled || !IsSupplyPath(path)) return null;
        JsonDocument? doc = null;
        try
        {
            var file = new FileInfo(path);
            if (!file.Exists || file.Length != 667311 || file.Attributes.HasFlag(FileAttributes.ReparsePoint)) return null;
            var bytes = File.ReadAllBytes(path);
            if (Convert.ToHexString(SHA256.HashData(bytes)) != SupplyDigest) return null;
            doc = JsonDocument.Parse(bytes);
            var root = doc.RootElement;
            var area = root.GetProperty("territory");
            var group = root.GetProperty("ambient").EnumerateArray()
                .Single(row => row.GetProperty("groupKey").GetString() == SupplyGroup);
            var points = group.GetProperty("points").EnumerateArray().ToArray();
            if (area.GetProperty("territoryType").GetInt32() == 397 && area.GetProperty("bg").GetString() == "r2f1" &&
                group.GetProperty("bnpcBase").GetProperty("value").GetInt32() == 4803 &&
                group.GetProperty("bnpcName").GetProperty("id").GetProperty("value").GetInt32() == 3471 &&
                group.GetProperty("bnpcName").GetProperty("tcName").GetProperty("value").GetString() == "深瞳" &&
                group.GetProperty("count").GetInt32() == SupplyCount && points.Length == SupplyCount &&
                points.Select((p,i) => p.GetProperty("instanceId").GetInt64() == FirstSupplySite+i &&
                    p.GetProperty("level").GetInt32() == 50 && p.GetProperty("layer").GetString() == "mappy-cluster")
                    .All(ok => ok)) return doc;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or JsonException or
            KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException or NotSupportedException) { }
        doc?.Dispose();
        return null;
    }

    // Do not expose a partial group if even one home was skipped, moved sideways or cannot be walked.
    internal static bool CheckSupplyBatch(TerritoryMap map, JsonElement root, List<FieldSpawn> spawns)
    {
        if (!SupplyEnabled || map is not { TerritoryId:397,Kind:"field",BgName:"r2f1" } ||
            spawns.Count != SupplyCount) return false;
        var points = root.GetProperty("ambient").EnumerateArray()
            .Single(row => row.GetProperty("groupKey").GetString() == SupplyGroup).GetProperty("points");
        var mover = map.Collision.Mover;
        ReadOnlySpan<Vector3> directions = [Vector3.UnitX, -Vector3.UnitX, Vector3.UnitZ, -Vector3.UnitZ];
        for (int i=0; i<SupplyCount; i++)
        {
            var spawn = spawns[i];
            var home = spawn.Home;
            var pos = points[i].GetProperty("position");
            if (spawn.InstanceId != FirstSupplySite+i || !SupplyIdentity(spawn) ||
                home.X != pos[0].GetSingle() || home.Z != pos[2].GetSingle() || !mover.CanStandAt(home)) return false;
            foreach (var direction in directions)
            {
                var step = mover.Move(home,direction);
                if (!step.Grounded || step.Dropped || step.Blocked || Vector3.Dot(step.Position-home,direction) < .9f ||
                    !mover.CanStandAt(step.Position)) return false;
            }
        }
        foreach (var spawn in spawns) ReviewedSupplySpawns.Add(spawn,new object());
        return true;
    }

    private static bool SupplyIdentity(FieldSpawn spawn) =>
        spawn is { BNpcBaseId:4803, BNpcNameId:3471, Name:"深瞳", GroupId:SupplyGroup, Level:50 } &&
        SupplySite(spawn.InstanceId) && spawn.Id == $"m397.{spawn.InstanceId}";

    // Use only on the one-shot result of TakeDefeats for this character and world.
    // A matching id, name or copied record alone never establishes placement provenance.
    internal static bool IsConfirmedSupplyDeath(FieldDeath death) =>
        SupplyEnabled && death.Spawn is {} spawn && ReviewedSupplySpawns.TryGetValue(spawn,out _) &&
        SupplyIdentity(spawn) && death.Kill is { TerritoryId:397, BNpcNameId:3471, Name:"深瞳", Level:50,
            Generation:>=0, Tick:>0 } kill && kill.MonsterId == spawn.Id;
}