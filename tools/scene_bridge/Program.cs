using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using Lumina;
using Lumina.Data.Files;
using Lumina.Data.Parsing.Layer;
using static Lumina.Data.Parsing.Layer.LayerCommon;

// Usage: SceneBridge <sqpack-directory> <native-lgb-or-sgb-path> <output-json> [--full-markers]
// Default output keeps the historical shape consumed by tools/engine_route. All
// additions are new fields. --full-markers (used by tools/territory/build_scene.py)
// additionally emits every trigger/range/placement type with full matrices and a
// layer table so conditional and festival layers can be evaluated later.
var positional = args.Where(a => !a.StartsWith("--", StringComparison.Ordinal)).ToArray();
var fullMarkers = args.Contains("--full-markers");
if (positional.Length != 3)
{
    Console.Error.WriteLine("Usage: SceneBridge <sqpack-directory> <native-lgb-or-sgb-path> <output-json> [--full-markers]");
    return 2;
}
const string ToolVersion = "scene-bridge/2026-12-04.3";

using var data = new GameData(Path.GetFullPath(positional[0]));
var sourcePath = positional[1];
var output = Path.GetFullPath(positional[2]);
var jsonFields = new JsonSerializerOptions { IncludeFields = true, NumberHandling = System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals };
string? layoutVariant = null;   // set by LoadLgbLayers when a file needed one of the variant retries
IEnumerable<Layer> rootLayers;
try
{
    rootLayers = sourcePath.EndsWith(".sgb", StringComparison.OrdinalIgnoreCase)
        ? (data.GetFile<SgbFile>(sourcePath) ?? throw new FileNotFoundException(sourcePath)).LayerGroups.SelectMany(group => group.Layers).ToArray()
        : LoadLgbLayers(data, sourcePath);
}
catch (Exception error) when (error is not FileNotFoundException)
{
    if (Environment.GetEnvironmentVariable("SCENEBRIDGE_DEBUG") is not null) Console.Error.WriteLine(error);
    // Some non-standard files (e.g. tiny planner.lgb) make the parser fail with
    // out-of-memory. Record that explicitly instead of crashing the pipeline.
    Directory.CreateDirectory(Path.GetDirectoryName(output)!);
    File.WriteAllText(output, JsonSerializer.Serialize(new
    {
        sourcePath, toolVersion = ToolVersion, parseFailed = true, failure = error.GetType().Name + ": " + error.Message,
        sources = new Dictionary<string, object>(), instances = Array.Empty<object>(), markers = Array.Empty<object>(),
        environments = Array.Empty<object>(), unsupported = new Dictionary<string, int>(), errors = new[] { new { id = sourcePath, path = sourcePath, reason = error.Message } }
    }, new JsonSerializerOptions { WriteIndented = true }));
    Console.WriteLine(JsonSerializer.Serialize(new { sourcePath, parseFailed = true, reason = error.Message, output }));
    return 4;
}
var instances = new List<object>();
var markers = new List<object>();
var environments = new List<object>();
var layers = new List<object>();
var unsupported = new Dictionary<string, int>();
var errors = new List<object>();
var sources = new Dictionary<string, object>(StringComparer.Ordinal);
var sharedGroups = new Dictionary<string, LayerGroup[]>(StringComparer.Ordinal);
RegisterSource(sourcePath);

// planner.lgb of 135, 140, 141 (and similar) carries a 32-byte file header and 8 extra bytes in the LGP1 chunk header
// (chunk body offsets stay relative to the layer-group id). Lumina reads that as garbage and runs out of memory.
// On a parse failure, retry once on a copy with those 28 bytes removed; the retry is recorded in the output.
// Third layout (140, 141 and others, see docs/territory-pipeline.md "Third layer layout"): the same older files also have
// older layer headers (id, name, instance table, count, 4 flag bytes, LayerSetReferencedList pointer, festival id/phase,
// OBSetReferenced pointer/count and, in the newer of them, OBSetEnableReferenced pointer/count: 0x24 or 0x2c bytes instead of
// Lumina's 0x34) and keep the layer-offset table at idpos + layersOffset instead of directly after the chunk header. When the
// first retry still fails, ParseOldLayers reads the layers itself and builds Lumina's Layer structs (instance objects are
// read with Lumina's own InstanceObject.Read). Files that parse before this step never reach it, so their output is unchanged.
Layer[] LoadLgbLayers(GameData data, string path)
{
    try { return (data.GetFile<LgbFile>(path) ?? throw new FileNotFoundException(path)).Layers.ToArray(); }
    catch (Exception first) when (first is not FileNotFoundException)
    {
        var raw = data.GetFile<Lumina.Data.FileResource>(path)!.Data;
        if (raw.Length < 0x30 || raw[0x20] != (byte)'L' || raw[0x21] != (byte)'G' || raw[0x22] != (byte)'P' || raw[0x23] != (byte)'1') throw;
        var patched = new byte[raw.Length - 28];
        Array.Copy(raw, 0, patched, 0, 12);
        Array.Copy(raw, 0x20, patched, 12, 8);
        Array.Copy(raw, 0x30, patched, 20, raw.Length - 0x30);
        Console.Error.WriteLine("lgb-variant-retry: " + first.GetType().Name);
        try
        {
            var layers = ParseFromBytes(data, patched, path);
            layoutVariant = "file32+chunk8";
            return layers;
        }
        catch (Exception second) when (second is not FileNotFoundException)
        {
            Console.Error.WriteLine("lgb-variant-retry-3: " + second.GetType().Name);
            var layers = ParseOldLayers(patched, out var headerSize);
            layoutVariant = "file32+chunk8+layerheader" + headerSize.ToString("x");
            return layers;
        }
    }
}

Layer[] ParseFromBytes(GameData data, byte[] bytes, string path)
{
    var temp = Path.Combine(Path.GetTempPath(), "scenebridge-variant-" + Guid.NewGuid().ToString("N") + ".lgb");
    File.WriteAllBytes(temp, bytes);
    try { return data.GetFileFromDisk<LgbFile>(temp, path).Layers.ToArray(); }
    finally { File.Delete(temp); }
}

// Input: the first retry's output (12 byte file header, 24 byte LGP1 chunk header) with old layer headers.
static Layer[] ParseOldLayers(byte[] src, out int headerSize)
{
    int I(int o) => BitConverter.ToInt32(src, o);
    const int idPos = 0x14, bodyStart = 0x24;
    var count = I(idPos + 12);
    var table = idPos + I(idPos + 8);
    if (count < 0 || count > 4096 || table < bodyStart || table + 4L * count > src.Length) throw new InvalidDataException("old layers: layer table out of range");
    var starts = new int[count];
    for (var i = 0; i < count; i++)
    {
        starts[i] = table + I(table + 4 * i);
        if (starts[i] < bodyStart || starts[i] + 0x24 > src.Length) throw new InvalidDataException("old layers: layer header out of range");
    }
    // Header size: 0x2c when every layer has a plausible third (pointer, count) pair, otherwise 0x24.
    bool Plausible(int old, int ptrAt)
    {
        if (old + ptrAt + 8 > src.Length) return false;
        long c = I(old + ptrAt + 4), p = (long)old + I(old + ptrAt);
        return c >= 0 && c <= 4096 && p >= 0 && p + 12 * c <= src.Length;
    }
    headerSize = starts.All(o => Plausible(o, 0x24)) ? 0x2c : 0x24;
    string CString(int o)
    {
        if (o < 0 || o >= src.Length) throw new InvalidDataException("old layers: string out of range");
        var end = Array.IndexOf(src, (byte)0, o);
        return System.Text.Encoding.UTF8.GetString(src, o, (end < 0 ? src.Length : end) - o);
    }
    var reader = new Lumina.Data.LuminaBinaryReader(src);
    var layers = new Layer[count];
    for (var i = 0; i < count; i++)
    {
        var old = starts[i];
        var layer = new Layer
        {
            LayerId = (uint)I(old), Name = CString(old + I(old + 4)), _InstanceObjects = I(old + 8), InstanceObjectCount = I(old + 12),
            ToolModeVisible = src[old + 16], ToolModeReadOnly = src[old + 17], IsBushLayer = src[old + 18], PS3Visible = src[old + 19],
            _LayerSetReferencedList = I(old + 0x14), FestivalID = BitConverter.ToUInt16(src, old + 0x18), FestivalPhaseID = BitConverter.ToUInt16(src, old + 0x1a),
            ObSetReferencedList = I(old + 0x1c), ObSetReferencedListCount = I(old + 0x20),
            ObSetEnableReferencedList = headerSize == 0x2c ? I(old + 0x24) : 0, ObSetEnableReferencedListCount = headerSize == 0x2c ? I(old + 0x28) : 0
        };
        if (layer.InstanceObjectCount < 0 || layer.InstanceObjectCount > 100000 || !Plausible(old, 0x1c)) throw new InvalidDataException("old layers: implausible layer header");
        reader.Position = old + layer._InstanceObjects;
        var offsets = reader.ReadInt32Array(layer.InstanceObjectCount);
        layer.InstanceObjects = new InstanceObject[layer.InstanceObjectCount];
        for (var k = 0; k < layer.InstanceObjectCount; k++)
        {
            reader.Position = old + layer._InstanceObjects + offsets[k];
            layer.InstanceObjects[k] = InstanceObject.Read(reader);
        }
        reader.Position = old + layer._LayerSetReferencedList;
        layer.LayerSetReferencedList = LayerSetReferencedList.Read(reader);
        layer.LayerSetReferences = new LayerSetReferenced[layer.LayerSetReferencedList.LayerSetCount];
        reader.Position = old + layer.LayerSetReferencedList.LayerSets;
        for (var k = 0; k < layer.LayerSetReferences.Length; k++) layer.LayerSetReferences[k] = LayerSetReferenced.Read(reader);
        layer.OBSetReferencedList = new OBSetReferenced[layer.ObSetReferencedListCount];
        reader.Position = old + layer.ObSetReferencedList;
        for (var k = 0; k < layer.OBSetReferencedList.Length; k++) layer.OBSetReferencedList[k] = OBSetReferenced.Read(reader);
        layer.OBSetEnableReferencedList = new OBSetEnableReferenced[layer.ObSetEnableReferencedListCount];
        reader.Position = old + layer.ObSetEnableReferencedList;
        for (var k = 0; k < layer.OBSetEnableReferencedList.Length; k++) layer.OBSetEnableReferencedList[k] = OBSetEnableReferenced.Read(reader);
        layers[i] = layer;
    }
    return layers;
}

void RegisterSource(string nativePath)
{
    if (sources.ContainsKey(nativePath)) return;
    var source = data.GetFile<Lumina.Data.FileResource>(nativePath)
        ?? throw new FileNotFoundException(nativePath);
    sources[nativePath] = new
    {
        bytes = source.Data.Length,
        sha256 = Convert.ToHexString(SHA256.HashData(source.Data)).ToLowerInvariant()
    };
}

float[] MatrixArray(Matrix4x4 matrix) =>
[
    matrix.M11,matrix.M12,matrix.M13,matrix.M14,
    matrix.M21,matrix.M22,matrix.M23,matrix.M24,
    matrix.M31,matrix.M32,matrix.M33,matrix.M34,
    matrix.M41,matrix.M42,matrix.M43,matrix.M44
];

Matrix4x4 LocalMatrix(Lumina.Data.Parsing.Common.Transformation transform)
{
    var values = new[] { transform.Translation.X, transform.Translation.Y, transform.Translation.Z,
        transform.Rotation.X, transform.Rotation.Y, transform.Rotation.Z,
        transform.Scale.X, transform.Scale.Y, transform.Scale.Z };
    if (values.Any(value => !float.IsFinite(value))) throw new InvalidDataException("Non-finite instance transform");
    return Matrix4x4.CreateScale(transform.Scale.X, transform.Scale.Y, transform.Scale.Z)
        * Matrix4x4.CreateRotationX(transform.Rotation.X)
        * Matrix4x4.CreateRotationY(transform.Rotation.Y)
        * Matrix4x4.CreateRotationZ(transform.Rotation.Z)
        * Matrix4x4.CreateTranslation(transform.Translation.X, transform.Translation.Y, transform.Translation.Z);
}

object LocalTransform(Lumina.Data.Parsing.Common.Transformation t) => new
{
    translation = new[] { t.Translation.X, t.Translation.Y, t.Translation.Z },
    rotation = new[] { t.Rotation.X, t.Rotation.Y, t.Rotation.Z },
    scale = new[] { t.Scale.X, t.Scale.Y, t.Scale.Z }
};

object Trigger(TriggerBoxInstanceObject box) => new
{
    shape = box.TriggerBoxShape.ToString(), priority = box.Priority, enabled = box.Enabled != 0
};


void Visit(Layer layer, Matrix4x4 parent, string instancePath, HashSet<string> ancestors, RootContext root, List<GroupLink> chain)
{
    foreach (var instance in layer.InstanceObjects ?? [])
    {
        var identity = instancePath + "/" + layer.LayerId + "/" + instance.InstanceId;
        Matrix4x4 matrix;
        try { matrix = LocalMatrix(instance.Transform) * parent; }
        catch (Exception error) { errors.Add(new { id = identity, reason = error.Message }); continue; }
        // Festival/temporary flags of the nearest layer and of the root layer are both kept.
        // Historical fields keep the nearest layer's own flags (existing consumers depend on
        // that); the effective values also consider the root LGB layer of a shared group.
        var festivalId = layer.FestivalID;
        var temporary = layer.IsTemporary != 0;
        var effectiveFestivalId = layer.FestivalID != 0 ? layer.FestivalID : root.FestivalId;
        var effectiveTemporary = layer.IsTemporary != 0 || root.Temporary;
        if (instance.Object is BGInstanceObject background)
        {
            if (string.IsNullOrWhiteSpace(background.AssetPath)) continue;
            instances.Add(new
            {
                id = identity,
                instance.InstanceId,
                instance.Name,
                layer = layer.Name,
                layerId = layer.LayerId,
                festivalId = (int)festivalId,
                temporary,
                visible = background.IsVisible != 0,
                modelPath = background.AssetPath,
                collisionPath = background.CollisionAssetPath,
                collisionType = background.CollisionType.ToString(),
                matrix = MatrixArray(matrix),
                // Additions (2026-12-04): root layer context, shared-group chain, render flags.
                rootLayerId = root.LayerId,
                rootLayer = root.LayerName,
                effectiveFestivalId = (int)effectiveFestivalId,
                effectiveTemporary,
                festivalPhaseId = layer.FestivalPhaseID != 0 ? layer.FestivalPhaseID : root.FestivalPhaseId,
                housing = layer.IsHousing != 0 || root.Housing,
                versionMask = root.VersionMask,
                layerSets = root.LayerSets,
                sharedGroups = chain.ToArray(),
                renderShadow = background.RenderShadowEnabled != 0,
                renderLightShadow = background.RenderLightShadowEnabled != 0,
                clipRange = float.IsFinite(background.RenderModelClipRange) ? background.RenderModelClipRange : (float?)null,
                attributeMask = background.AttributeMask,
                attribute = background.Attribute
            });
        }
        else if (instance.Object is SharedGroupInstanceObject shared)
        {
            if (ancestors.Count >= 16 || !ancestors.Add(shared.AssetPath))
            {
                errors.Add(new { id = identity, path = shared.AssetPath, reason = "Recursive or overly deep shared group", festivalId = (int)effectiveFestivalId, temporary = effectiveTemporary });
                continue;
            }
            try
            {
                if (!sharedGroups.TryGetValue(shared.AssetPath, out var groups))
                {
                    var resource = data.GetFile<SgbFile>(shared.AssetPath)
                        ?? throw new FileNotFoundException(shared.AssetPath);
                    groups = resource.LayerGroups;
                    sharedGroups[shared.AssetPath] = groups;
                    RegisterSource(shared.AssetPath);
                }
                chain.Add(new GroupLink(shared.AssetPath, instance.InstanceId, shared.InitialDoorState.ToString(),
                    shared.InitialRotationState.ToString(), shared.InitialTransformState.ToString(),
                    shared.InitialColorState.ToString(), shared.OverriddenMembersCount));
                foreach (var group in groups)
                    foreach (var child in group.Layers)
                        Visit(child, matrix, identity, ancestors, root, chain);
                chain.RemoveAt(chain.Count - 1);
            }
            catch (Exception error)
            {
                errors.Add(new { id = identity, path = shared.AssetPath, reason = error.Message, festivalId = (int)effectiveFestivalId, temporary = effectiveTemporary });
            }
            finally
            {
                ancestors.Remove(shared.AssetPath);
            }
        }
        else if (instance.Object is EnvSetInstanceObject or EnvLocationInstanceObject or LightInstanceObject)
        {
            environments.Add(new { id = identity, instance.Name, type = instance.AssetType.ToString(),
                layer = layer.Name, layerId = layer.LayerId, matrix = MatrixArray(matrix),
                nativeData = JsonSerializer.SerializeToElement(instance.Object, instance.Object.GetType(), jsonFields) });
        }
        else if (instance.Object is MapRangeInstanceObject range && (range.BGMEnabled != 0 || fullMarkers))
        {
            markers.Add(new { id = identity, instance.Name, type = range.BGMEnabled != 0 ? "MapRangeBGM" : "MapRange",
                layer = layer.Name, festivalId = (int)festivalId, temporary,
                matrix = MatrixArray(matrix), situation = range.BGM, zoneInOnly = range.BGMPlayZoneInOnly != 0,
                shape = range.ParentData.TriggerBoxShape.ToString(), range.ParentData.Priority,
                enabled = range.ParentData.Enabled != 0,
                // Additions
                instance.InstanceId, layerId = layer.LayerId, rootLayerId = root.LayerId, layerSets = root.LayerSets,
                transform = LocalTransform(instance.Transform),
                position = new[] { matrix.M41, matrix.M42, matrix.M43 },
                bgmEnabled = range.BGMEnabled != 0,
                nativeData = JsonSerializer.SerializeToElement(range, jsonFields) });
        }
        else if (instance.AssetType is LayerEntryType.PositionMarker or LayerEntryType.PopRange
                 or LayerEntryType.ExitRange or LayerEntryType.EventNPC or LayerEntryType.BattleNPC)
        {
            if (!fullMarkers)
            {
                markers.Add(new { id = identity, instance.Name, type = instance.AssetType.ToString(),
                    position = new[] { matrix.M41, matrix.M42, matrix.M43 },
                    nativeData = JsonSerializer.SerializeToElement(instance.Object, instance.Object.GetType(), jsonFields) });
                continue;
            }
            object? trigger = instance.Object is ExitRangeInstanceObject exit ? Trigger(exit.ParentData) : null;
            markers.Add(new { id = identity, instance.Name, type = instance.AssetType.ToString(),
                position = new[] { matrix.M41, matrix.M42, matrix.M43 },
                nativeData = JsonSerializer.SerializeToElement(instance.Object, instance.Object.GetType(), jsonFields),
                instance.InstanceId, layer = layer.Name, layerId = layer.LayerId, rootLayerId = root.LayerId,
                festivalId = (int)festivalId, temporary, effectiveFestivalId = (int)effectiveFestivalId, effectiveTemporary, layerSets = root.LayerSets,
                matrix = MatrixArray(matrix), transform = LocalTransform(instance.Transform), trigger });
        }
        else if (fullMarkers && instance.Object is not null)
        {
            // Every other parsed placement/trigger (CollisionBox, EventObject, EventRange,
            // Aetheryte, PrefetchRange, GimmickRange, ChairMarker, VFX, Sound, ...).
            object? trigger = instance.Object switch
            {
                CollisionBoxInstanceObject c => Trigger(c.ParentData),
                EventRangeInstanceObject e => Trigger(e.ParentData),
                PrefetchRangeInstanceObject p => Trigger(p.ParentData),
                GimmickRangeInstanceObject g => Trigger(g.ParentData),
                FateRangeInstanceObject f => Trigger(f.ParentData),
                _ => null
            };
            markers.Add(new { id = identity, instance.Name, type = instance.AssetType.ToString(),
                position = new[] { matrix.M41, matrix.M42, matrix.M43 },
                nativeData = JsonSerializer.SerializeToElement(instance.Object, instance.Object.GetType(), jsonFields),
                instance.InstanceId, layer = layer.Name, layerId = layer.LayerId, rootLayerId = root.LayerId,
                festivalId = (int)festivalId, temporary, effectiveFestivalId = (int)effectiveFestivalId, effectiveTemporary, layerSets = root.LayerSets,
                matrix = MatrixArray(matrix), transform = LocalTransform(instance.Transform), trigger });
        }
        else
        {
            var type = instance.AssetType.ToString();
            unsupported[type] = unsupported.GetValueOrDefault(type) + 1;
        }
    }
}

foreach (var layer in rootLayers)
{
    var sets = (layer.LayerSetReferences ?? []).Select(r => r.LayerSetId).ToArray();
    var context = new RootContext(layer.LayerId, layer.Name, layer.FestivalID, layer.FestivalPhaseID,
        layer.IsTemporary != 0, layer.IsHousing != 0, layer.VersionMask, sets);
    layers.Add(new
    {
        layer.LayerId, layer.Name, festivalId = (int)layer.FestivalID, festivalPhaseId = (int)layer.FestivalPhaseID,
        temporary = layer.IsTemporary != 0, housing = layer.IsHousing != 0, bush = layer.IsBushLayer != 0,
        toolModeVisible = layer.ToolModeVisible != 0, ps3Visible = layer.PS3Visible != 0, versionMask = (int)layer.VersionMask,
        layerSetReferenceType = layer.LayerSetReferencedList.ReferencedType.ToString(), layerSets = sets,
        obSetReferenced = (layer.OBSetReferencedList ?? []).Select(o => new { type = o.AssetType.ToString(), o.InstanceId, path = o.OBSetAssetPath }).ToArray(),
        obSetEnable = (layer.OBSetEnableReferencedList ?? []).Select(o => new { type = o.AssetType.ToString(), o.InstanceId, enable = o.OBSetEnable != 0, emissive = o.OBSetEmissiveEnable != 0 }).ToArray(),
        instanceObjects = layer.InstanceObjects?.Length ?? 0
    });
    Visit(layer, Matrix4x4.Identity, sourcePath, new HashSet<string>(StringComparer.Ordinal), context, []);
}

var report = new
{
    sourcePath,
    toolVersion = ToolVersion,
    fullMarkers,
    transformConvention = "System.Numerics row-vector scale * Rx * Ry * Rz * translation; hierarchy local * parent. Native Euler order awaits original-scene comparison.",
    sources,
    instances,
    markers,
    environments,
    layers,
    unsupported,
    errors,
    limitations = new[]
    {
        "Native light/environment metadata is retained, not executed. VFX, sound and terrain TERA are not reconstructed by this manifest reader.",
        "Conditional layers and shared-group overrides are preserved as metadata but not evaluated.",
        "Collision paths are references, not proof of native PCB collision parsing."
    }
};
Directory.CreateDirectory(Path.GetDirectoryName(output)!);
var reportJson = JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true, NumberHandling = System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals });
// Only files that needed a layout retry get the extra field, so output of files that parse normally is unchanged.
if (layoutVariant is not null) reportJson = reportJson.Insert(reportJson.IndexOf('{') + 1, Environment.NewLine + "  \"layoutVariant\": \"" + layoutVariant + "\",");
File.WriteAllText(output, reportJson);
Console.WriteLine(JsonSerializer.Serialize(new
{
    sourcePath, models = instances.Count, markers = markers.Count, environments = environments.Count,
    sharedSources = sharedGroups.Count, errors = errors.Count, output
}));
return errors.Count == 0 ? 0 : 3;

// Context of the root layer an instance (possibly inside nested shared groups) came from.
sealed record RootContext(uint LayerId, string LayerName, int FestivalId, int FestivalPhaseId, bool Temporary, bool Housing, int VersionMask, uint[] LayerSets);
sealed record GroupLink(string Path, uint InstanceId, string DoorState, string RotationState, string TransformState, string ColorState, int OverriddenMembers);
