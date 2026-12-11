// CollisionBridge: read-only extraction of collision placements for one bg path.
// Inputs are fetched as single files through Lumina's index lookups (GameData.GetFile), the same route
// SceneBridge/AssetBridge use. Nothing is written into the installation.
//
// Instance traversal and matrices follow tools/scene_bridge/Program.cs exactly (row-vector
// scale * Rx * Ry * Rz * translation, local * parent) so collision lines up with the rendered scene.
// Raw per-instance fields that Lumina does not expose (material id/mask, analytic collider data,
// CollisionBox fields) are read from the record bytes at the offsets documented in
// FFXIVClientStructs (MIT) Client/LayoutEngine/FileFormat.cs: FileLayerGroupInstanceBgPart,
// FileLayerGroupAnalyticCollider, FileLayerGroupInstanceCollisionBox. Those offsets are checked
// against the data by bake_collision.py (analytic type range, finite bounds) rather than assumed.
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using Lumina;
using Lumina.Data.Files;
using Lumina.Data.Files.Pcb;
using Lumina.Data.Parsing.Layer;
using static Lumina.Data.Parsing.Layer.LayerCommon;

if (args.Length != 4)
{
    Console.Error.WriteLine("Usage: CollisionBridge <sqpack-dir> <bg-path e.g. bg/ffxiv/wil_w1/twn/w1t1> <raw-out-dir> <placements.json>");
    return 2;
}
using var data = new GameData(Path.GetFullPath(args[0]));
var bg = args[1].TrimEnd('/');
var rawDir = Path.GetFullPath(args[2]);
var output = Path.GetFullPath(args[3]);
var sources = new SortedDictionary<string, object>(StringComparer.Ordinal);
var missing = new List<string>();
var recordIndex = new Dictionary<string, Dictionary<(int, uint), List<int>>>(StringComparer.Ordinal);
var fileBytes = new Dictionary<string, byte[]>(StringComparer.Ordinal);

byte[]? Fetch(string path, bool saveRaw)
{
    if (fileBytes.TryGetValue(path, out var cached)) return cached;
    var file = data.GetFile<Lumina.Data.FileResource>(path);
    if (file == null) { if (!missing.Contains(path)) missing.Add(path); return null; }
    var bytes = file.Data;
    fileBytes[path] = bytes;
    sources[path] = new { bytes = bytes.Length, sha256 = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant() };
    if (saveRaw)
    {
        var target = Path.Combine(rawDir, path.Replace('/', Path.DirectorySeparatorChar));
        Directory.CreateDirectory(Path.GetDirectoryName(target)!);
        if (!File.Exists(target) || new FileInfo(target).Length != bytes.Length) File.WriteAllBytes(target, bytes);
    }
    return bytes;
}

// Index of every 4-aligned position whose int32 is a BG (1) or CollisionBox (0x39) entry type, keyed by (type, instanceId).
Dictionary<(int, uint), List<int>> IndexOf(string path)
{
    if (recordIndex.TryGetValue(path, out var idx)) return idx;
    var bytes = Fetch(path, false)!;
    idx = new();
    for (var i = 0; i + 48 <= bytes.Length; i += 4)
    {
        var t = BitConverter.ToInt32(bytes, i);
        if (t != 1 && t != 0x39) continue;
        var key = (t, BitConverter.ToUInt32(bytes, i + 4));
        if (!idx.TryGetValue(key, out var list)) idx[key] = list = new List<int>();
        list.Add(i);
    }
    recordIndex[path] = idx;
    return idx;
}

int FindRecord(string path, InstanceObject inst)
{
    var bytes = fileBytes[path];
    if (!IndexOf(path).TryGetValue(((int)inst.AssetType, inst.InstanceId), out var list)) return -1;
    var t = inst.Transform;
    var want = new[] { t.Translation.X, t.Translation.Y, t.Translation.Z, t.Rotation.X, t.Rotation.Y, t.Rotation.Z, t.Scale.X, t.Scale.Y, t.Scale.Z };
    var hits = list.Where(p =>
    {
        for (var k = 0; k < 9; k++) if (BitConverter.ToSingle(bytes, p + 12 + 4 * k) != want[k] && !(float.IsNaN(want[k]))) return false;
        return true;
    }).ToList();
    return hits.Count == 1 ? hits[0] : -1 - hits.Count;
}

float[] MatrixArray(Matrix4x4 m) => [m.M11, m.M12, m.M13, m.M14, m.M21, m.M22, m.M23, m.M24, m.M31, m.M32, m.M33, m.M34, m.M41, m.M42, m.M43, m.M44];
Matrix4x4 Compose(Vector3 t, Vector3 r, Vector3 s) =>
    Matrix4x4.CreateScale(s) * Matrix4x4.CreateRotationX(r.X) * Matrix4x4.CreateRotationY(r.Y) * Matrix4x4.CreateRotationZ(r.Z) * Matrix4x4.CreateTranslation(t);
Matrix4x4 LocalMatrix(Lumina.Data.Parsing.Common.Transformation tr) => Compose(
    new Vector3(tr.Translation.X, tr.Translation.Y, tr.Translation.Z), new Vector3(tr.Rotation.X, tr.Rotation.Y, tr.Rotation.Z), new Vector3(tr.Scale.X, tr.Scale.Y, tr.Scale.Z));
ulong U64(byte[] b, int lowOff, int highOff) => BitConverter.ToUInt32(b, lowOff) | ((ulong)BitConverter.ToUInt32(b, highOff) << 32);
string Hex(byte[] b, int off, int len) => off >= 0 && off + len <= b.Length ? Convert.ToHexString(b, off, len).ToLowerInvariant() : "";
string ReadCString(byte[] b, int off)
{
    if (off < 0 || off >= b.Length) return "";
    var end = off; while (end < b.Length && b[end] != 0) end++;
    return System.Text.Encoding.UTF8.GetString(b, off, end - off);
}

var meshInstances = new List<object>();
var analyticInstances = new List<object>();
var collisionBoxes = new List<object>();
var markers = new List<object>();
var errors = new List<object>();
var counts = new Dictionary<string, int>();
var sgbLayers = new Dictionary<string, Layer[]>(StringComparer.Ordinal);

void Visit(string filePath, Layer layer, Matrix4x4 parent, string instancePath, HashSet<string> ancestors, int rootFestival, bool rootTemporary, bool markersOnly, object[] sgChain)
{
    var festival = rootFestival != 0 ? rootFestival : layer.FestivalID;
    var temporary = rootTemporary || layer.IsTemporary != 0;
    var layerSets = layer.LayerSetReferences?.Select(x => x.LayerSetId).ToArray() ?? [];
    foreach (var inst in layer.InstanceObjects ?? [])
    {
        var id = instancePath + "/" + layer.LayerId + "/" + inst.InstanceId;
        var matrix = LocalMatrix(inst.Transform) * parent;
        var common = new { id, layer = layer.Name, layerId = layer.LayerId, festivalId = festival, temporary, layerSets, matrix = MatrixArray(matrix), sharedGroups = sgChain };
        if (markersOnly)
        {
            if (inst.AssetType is LayerEntryType.ExitRange or LayerEntryType.PopRange or LayerEntryType.BattleNPC or LayerEntryType.EventNPC or LayerEntryType.EventObject)
                markers.Add(new { common.id, common.layer, common.festivalId, common.temporary, type = inst.AssetType.ToString(), common.matrix,
                    nativeData = JsonSerializer.SerializeToElement(inst.Object, inst.Object.GetType(), new JsonSerializerOptions { IncludeFields = true }) });
            continue;
        }
        if (inst.Object is BGInstanceObject b)
        {
            var kind = b.CollisionType.ToString();
            counts["bg." + kind] = counts.GetValueOrDefault("bg." + kind) + 1;
            if (b.CollisionType == ModelCollisionType.None) continue;
            var rec = FindRecord(filePath, inst);
            var bytes = fileBytes[filePath];
            if (rec < 0) { errors.Add(new { id, reason = "record not located", hits = -1 - rec }); continue; }
            var matId = U64(bytes, rec + 0x40, rec + 0x48);
            var matMask = U64(bytes, rec + 0x3C, rec + 0x44);
            if (b.CollisionType == ModelCollisionType.Replace)
            {
                if (!string.IsNullOrEmpty(b.CollisionAssetPath)) Fetch(b.CollisionAssetPath, true);
                meshInstances.Add(new { common.id, common.layer, common.layerId, common.festivalId, common.temporary, common.layerSets, common.sharedGroups, b.AssetPath,
                    collisionPath = b.CollisionAssetPath, common.matrix, materialId = matId, materialMask = matMask, recordHex = Hex(bytes, rec + 0x30, 0x2C) });
            }
            else
            {
                var off = BitConverter.ToInt32(bytes, rec + 0x4C);
                var a = rec + off;
                object? analytic = null;
                if (off != 0 && a >= 0 && a + 0x50 <= bytes.Length)
                {
                    float F(int o) => BitConverter.ToSingle(bytes, a + o);
                    analytic = new
                    {
                        materialMask = BitConverter.ToUInt32(bytes, a), materialId = BitConverter.ToUInt32(bytes, a + 4),
                        unk08 = Hex(bytes, a + 8, 8), type = BitConverter.ToInt32(bytes, a + 0x10),
                        translation = new[] { F(0x14), F(0x18), F(0x1C) }, rotation = new[] { F(0x20), F(0x24), F(0x28) }, scale = new[] { F(0x2C), F(0x30), F(0x34) },
                        boundsMin = new[] { F(0x38), F(0x3C), F(0x40) }, boundsMax = new[] { F(0x44), F(0x48), F(0x4C) }
                    };
                }
                analyticInstances.Add(new { common.id, common.layer, common.layerId, common.festivalId, common.temporary, common.layerSets, common.sharedGroups, b.AssetPath,
                    common.matrix, materialId = matId, materialMask = matMask, analyticOffset = off, analytic, recordHex = Hex(bytes, rec + 0x30, 0x2C) });
            }
        }
        else if (inst.Object is CollisionBoxInstanceObject)
        {
            counts["collisionBox"] = counts.GetValueOrDefault("collisionBox") + 1;
            var rec = FindRecord(filePath, inst);
            var bytes = fileBytes[filePath];
            if (rec < 0) { errors.Add(new { id, reason = "collision box record not located", hits = -1 - rec }); continue; }
            var pathOff = BitConverter.ToInt32(bytes, rec + 0x50);
            var path = pathOff > 0 ? ReadCString(bytes, rec + pathOff) : "";
            if (!string.IsNullOrEmpty(path) && path.EndsWith(".pcb")) Fetch(path, true);
            collisionBoxes.Add(new { common.id, common.layer, common.layerId, common.festivalId, common.temporary, common.layerSets, common.sharedGroups,
                shape = BitConverter.ToInt32(bytes, rec + 0x30), priority = BitConverter.ToInt16(bytes, rec + 0x34), activeByDefault = bytes[rec + 0x36],
                materialId = U64(bytes, rec + 0x40, rec + 0x48), materialMask = U64(bytes, rec + 0x3C, rec + 0x44), layer43h = bytes[rec + 0x4C],
                collisionPath = path, common.matrix, recordHex = Hex(bytes, rec + 0x30, 0x28) });
        }
        else if (inst.Object is SharedGroupInstanceObject sg)
        {
            if (ancestors.Count >= 16 || !ancestors.Add(sg.AssetPath)) { errors.Add(new { id, reason = "recursive shared group", sg.AssetPath }); continue; }
            try
            {
                if (!sgbLayers.TryGetValue(sg.AssetPath, out var layers))
                {
                    var sgb = data.GetFile<SgbFile>(sg.AssetPath);
                    if (sgb == null) { if (!missing.Contains(sg.AssetPath)) missing.Add(sg.AssetPath); continue; }
                    Fetch(sg.AssetPath, false);
                    layers = sgb.LayerGroups.SelectMany(g => g.Layers).ToArray();
                    sgbLayers[sg.AssetPath] = layers;
                }
                var link = new { path = sg.AssetPath, instanceId = inst.InstanceId, doorState = sg.InitialDoorState.ToString(), notCreateNavimeshDoor = sg.NotCreateNavimeshDoor, collisionControllableWithoutEObj = sg.IsCollisionControllableWithoutEObj, rotationState = sg.InitialRotationState.ToString(), transformState = sg.InitialTransformState.ToString() };
                foreach (var child in layers) Visit(sg.AssetPath, child, matrix, id, ancestors, festival, temporary, false, [.. sgChain, link]);
            }
            catch (Exception e) { errors.Add(new { id, reason = e.Message, sg.AssetPath }); }
            finally { ancestors.Remove(sg.AssetPath); }
        }
    }
}

// 1. list.pcb and tiles
var listPath = bg + "/collision/list.pcb";
var tiles = new List<object>();
var listBytes = Fetch(listPath, true);
if (listBytes != null)
{
    var list = data.GetFile<PcbListFile>(listPath)!;
    foreach (var node in list.Nodes.Children)
    {
        var tilePath = $"{bg}/collision/tr{node.Id:D4}.pcb";
        var ok = Fetch(tilePath, true) != null;
        tiles.Add(new { id = node.Id, path = tilePath, present = ok,
            boundsMin = new[] { node.BoundingBox.Min.X, node.BoundingBox.Min.Y, node.BoundingBox.Min.Z },
            boundsMax = new[] { node.BoundingBox.Max.X, node.BoundingBox.Max.Y, node.BoundingBox.Max.Z } });
    }
}
// 2. bg.lgb collision instances; 3. planmap/planevent markers (exits, pop ranges)
foreach (var (name, markersOnly) in new[] { ("bg", false), ("planmap", true), ("planevent", true) })
{
    var lgbPath = $"{bg}/level/{name}.lgb";
    var lgb = data.GetFile<LgbFile>(lgbPath);
    if (lgb == null) { missing.Add(lgbPath); continue; }
    Fetch(lgbPath, false);
    foreach (var layer in lgb.Layers) Visit(lgbPath, layer, Matrix4x4.Identity, lgbPath, new HashSet<string>(StringComparer.Ordinal), 0, false, markersOnly, []);
}

var report = new
{
    tool = "CollisionBridge/2026-12-04.1", bg, listPath, transformConvention = "row-vector scale*Rx*Ry*Rz*translation; local*parent (same as SceneBridge)",
    sources, missing, tiles, meshInstances, analyticInstances, collisionBoxes, markers, counts, errors
};
Directory.CreateDirectory(Path.GetDirectoryName(output)!);
File.WriteAllText(output, JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = false }));
Console.WriteLine(JsonSerializer.Serialize(new { bg, tiles = tiles.Count, meshInstances = meshInstances.Count, analyticInstances = analyticInstances.Count,
    collisionBoxes = collisionBoxes.Count, markers = markers.Count, missing = missing.Count, errors = errors.Count, counts }));
return 0;
