using Lumina;
using Lumina.Data.Files;
using Lumina.Models.Materials;
using Lumina.Models.Models;
using System.IO.Compression;
using System.Numerics;
using System.Text;
using System.Text.Json;

if (args.Length < 3)
{
    Console.Error.WriteLine("Usage: AssetBridge <sqpack-directory> <native-model-path> <output-directory>");
    return 2;
}

var sourceDirectory = Path.GetFullPath(args[0]);
var nativePath = args[1];
var outputDirectory = Path.GetFullPath(args[2]);
var materialVariantArgument = Array.IndexOf(args, "--material-variant");
var materialVariant = materialVariantArgument >= 0 ? int.Parse(args[materialVariantArgument + 1]) : 1;
var materialsArgument = Array.IndexOf(args, "--material-overrides");
var materialOverrides = materialsArgument < 0 ? null :
    JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(args[materialsArgument + 1]));
if (materialVariant < 1 || materialVariant > 9999) throw new ArgumentOutOfRangeException("material-variant");
Directory.CreateDirectory(outputDirectory);
using var data = new GameData(sourceDirectory);
if (args.Contains("--uld"))
{
    var uld = data.GetFile<UldFile>(nativePath) ?? throw new FileNotFoundException(nativePath);
    var atlas = new List<object>();
    foreach (var asset in uld.AssetData)
    {
        var path = new string(asset.Path).TrimEnd('\0');
        if (string.IsNullOrEmpty(path)) continue;
        var texture = data.GetFile<TexFile>(path);
        if (texture is null) { atlas.Add(new { asset.Id, nativePath = path, missing = true }); continue; }
        var output = Path.Combine(outputDirectory, Path.GetFileNameWithoutExtension(path) + ".png");
        Png.Write(output, texture.Header.Width, texture.Header.Height, texture.ImageData, true);
        atlas.Add(new { asset.Id, nativePath = path, path = output, width = texture.Header.Width, height = texture.Header.Height, uvScale = 1,
            sha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(texture.Data)).ToLowerInvariant() });
    }
    var reportUld = new { nativePath, sourceSha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(uld.Data)).ToLowerInvariant(), atlas,
        parts = uld.Parts, widgets = uld.WidgetData, components = uld.Components,
        scope = "Mature Lumina ULD assets, original UV rectangles and native atlas decoding. Semantic element/state mapping and runtime gauge behavior remain unverified." };
    var uldOptions = new JsonSerializerOptions { WriteIndented = true, IncludeFields = true };
    uldOptions.Converters.Add(new RuntimeFieldConverter<Lumina.Data.Parsing.Uld.INode>());
    uldOptions.Converters.Add(new RuntimeFieldConverter<Lumina.Data.Parsing.Uld.IComponent>());
    uldOptions.Converters.Add(new RuntimeFieldConverter<Lumina.Data.Parsing.Uld.IKeyframe>());
    File.WriteAllText(Path.Combine(outputDirectory, Path.GetFileNameWithoutExtension(nativePath) + "-layout.json"), JsonSerializer.Serialize(reportUld, uldOptions));
    Console.WriteLine(JsonSerializer.Serialize(new { uld = nativePath, atlas = atlas.Count, parts = uld.Parts.Length }));
    return 0;
}
if (args.Contains("--texture-batch"))
{
    var requests = JsonSerializer.Deserialize<List<Dictionary<string, string>>>(File.ReadAllText(nativePath))!;
    var results = new List<object>();
    foreach (var request in requests)
    {
        var path = request["nativePath"];
        var selected = path.EndsWith(".tex", StringComparison.Ordinal) ? path[..^4] + "_hr1.tex" : path;
        var texture = data.GetFile<TexFile>(selected);
        if (texture is null) { selected = path; texture = data.GetFile<TexFile>(path); }
        if (texture is null) { results.Add(new { nativePath = path, error = "Missing native texture" }); continue; }
        var output = Path.Combine(outputDirectory, request["filename"]);
        Png.Write(output, texture.Header.Width, texture.Header.Height, texture.ImageData, true);
        results.Add(new { nativePath = selected, path = output, width = texture.Header.Width, height = texture.Header.Height, format = texture.Header.Format.ToString(),
            sourceSha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(texture.Data)).ToLowerInvariant(),
            outputSha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(output))).ToLowerInvariant(),
            color = "Native decoded BGRA to PNG RGBA channel reorder only; sRGB chunk; no tint, gamma transform or palette replacement." });
    }
    File.WriteAllText(Path.Combine(outputDirectory, "texture-export.json"), JsonSerializer.Serialize(results, new JsonSerializerOptions { WriteIndented = true }));
    Console.WriteLine(JsonSerializer.Serialize(new { textures = results.Count }));
    return 0;
}
var rawResource = data.GetFile<Lumina.Data.FileResource>(nativePath) ?? throw new FileNotFoundException(nativePath);
File.WriteAllBytes(Path.Combine(outputDirectory, "native-lumina.mdl"), rawResource.Data);
if (args.Contains("--raw")) return 0;
// Keep native skin material references unchanged. The convenience GetTTModel
// invokes a global race-migration tree that is not initialized by this standalone
// read-only bridge. Geometry/material merging itself does not need that state.
var rawModel = xivModdingFramework.Models.FileTypes.Mdl.GetXivMdl(rawResource.Data, nativePath);
var model = new xivModdingFramework.Models.DataContainers.TTModel
{
    Source = nativePath,
    MdlVersion = rawModel.MdlVersion
};
var stainArgument = Array.IndexOf(args, "--stains");
var stains = stainArgument < 0 ? null : new NativeStain(data, byte.Parse(args[stainArgument + 1]), byte.Parse(args[stainArgument + 2]));
xivModdingFramework.Models.Helpers.ModelModifiers.MergeGeometryData(model, rawModel);
xivModdingFramework.Models.Helpers.ModelModifiers.MergeAttributeData(model, rawModel);
xivModdingFramework.Models.Helpers.ModelModifiers.MergeMaterialData(model, rawModel);
xivModdingFramework.Models.Helpers.ModelModifiers.MergeFlags(model, rawModel);
var evidence = new List<object>();
var bgMaterials = new List<object>();
var images = new List<object>();
var textures = new List<object>();
var materials = new List<object>();

foreach (var materialReference in model.Materials)
{
    var resolvedPath = materialReference.StartsWith('/')
        ? nativePath[..nativePath.LastIndexOf("/model/", StringComparison.Ordinal)] + $"/material/v{materialVariant:D4}" + materialReference
        : materialReference;
    if (materialOverrides is not null && materialOverrides.TryGetValue(Path.GetFileName(materialReference), out var replaced))
    {
        if (!replaced.StartsWith("chara/", StringComparison.Ordinal) || !replaced.EndsWith(".mtrl", StringComparison.Ordinal)
            || data.GetFile<Lumina.Data.FileResource>(replaced) is null) throw new FileNotFoundException(replaced);
        resolvedPath = replaced;
    }
    var rawMaterial = data.GetFile<Lumina.Data.FileResource>(resolvedPath);
    if (rawMaterial is null && resolvedPath.Contains("/material/v0001/", StringComparison.Ordinal))
    {
        var unversionedPath = resolvedPath.Replace("/material/v0001/", "/material/", StringComparison.Ordinal);
        var unversioned = data.GetFile<Lumina.Data.FileResource>(unversionedPath);
        if (unversioned is not null)
        {
            resolvedPath = unversionedPath;
            rawMaterial = unversioned;
        }
    }
    if (rawMaterial is null && materialReference.StartsWith('/'))
    {
        var shared = System.Text.RegularExpressions.Regex.Match(materialReference, @"^/mt_c(?<race>\d{4})(?<kind>[bfh])(?<item>\d{4})_");
        if (shared.Success)
        {
            var kind=shared.Groups["kind"].Value;
            var folder=kind=="h"?"hair":kind=="f"?"face":"body";
            resolvedPath = $"chara/human/c{shared.Groups["race"].Value}/obj/{folder}/{kind}{shared.Groups["item"].Value}/material/v0001{materialReference}";
            rawMaterial = data.GetFile<Lumina.Data.FileResource>(resolvedPath);
        }
    }
    if (rawMaterial is null) throw new FileNotFoundException(resolvedPath);
    var materialBytes = rawMaterial.Data;
    if (args.Contains("--bg-layer-inputs") && BgModelPaths.IsBg(nativePath))
        bgMaterials.Add(NativeBgMaterial.Export(data, materialBytes, resolvedPath, outputDirectory, materials.Count));
    if (args.Contains("--material-audit"))
    {
        evidence.Add(NativeMaterialAdapter.Inspect(materialBytes, resolvedPath, model));
        continue;
    }

    var stringSize = BitConverter.ToUInt16(materialBytes, 8);
    var shaderOffset = BitConverter.ToUInt16(materialBytes, 10);
    var textureCount = materialBytes[12];
    var stringStart = 16 + 4 * (textureCount + materialBytes[13] + materialBytes[14]);
    if (stringStart + stringSize > materialBytes.Length) throw new InvalidDataException("Material string table outside resource");
    string ReadString(int relativeOffset)
    {
        if (relativeOffset < 0 || relativeOffset >= stringSize) throw new InvalidDataException("Material string offset outside table");
        var start = stringStart + relativeOffset;
        var end = Array.IndexOf(materialBytes, (byte)0, start, stringSize - relativeOffset);
        if (end < 0) throw new InvalidDataException("Unterminated material string");
        return Encoding.UTF8.GetString(materialBytes, start, end - start);
    }
    int? diffuseIndex = null;
    TexFile? normalTexture = null;
    var shader = ReadString(shaderOffset);
    for (int slot = 0; slot < textureCount; slot++)
    {
        var path = ReadString(BitConverter.ToUInt16(materialBytes, 16 + slot * 4));
        var texture = data.GetFile<TexFile>(path) ?? throw new FileNotFoundException(path);
        var filename = $"texture-{images.Count:D3}.png";
        Png.Write(Path.Combine(outputDirectory, filename), texture.Header.Width, texture.Header.Height, texture.ImageData);
        var usage = (path.EndsWith("_d.tex") || path.EndsWith("_base.tex")) ? "Diffuse" : (path.EndsWith("_n.tex") || path.EndsWith("_norm.tex")) ? "Normal" : path.EndsWith("_s.tex") ? "Specular" : "Auxiliary";
        if (usage == "Normal") normalTexture = texture;
        if (usage == "Diffuse" && diffuseIndex is null) diffuseIndex = textures.Count;
        images.Add(new { uri = filename });
        textures.Add(new { source = images.Count - 1 });
        evidence.Add(new { path, format = texture.Header.Format.ToString(), width = texture.Header.Width, height = texture.Header.Height, converted = filename, usage });
    }
    int AddMappedTexture(string label, byte[] pixels, int width, int height, bool srgb)
    {
        var filename = $"material-{materials.Count:D3}-{label}.png";
        Png.Write(Path.Combine(outputDirectory, filename), width, height, pixels, srgb);
        images.Add(new { uri = filename });
        textures.Add(new { source = images.Count - 1 });
        return textures.Count - 1;
    }
    int? mappedNormal = null;
    int? mappedOrm = null;
    int? mappedEmissive = null;
    var baked = args.Contains("--diffuse-only") ? null
        : NativeMaterialAdapter.BakeMaterial(data, materialBytes, resolvedPath, args.Contains("--bg-primary"), stains);
    if (baked is not null)
    {
        diffuseIndex = AddMappedTexture("albedo", baked.Albedo, baked.Width, baked.Height, true);
        mappedNormal = AddMappedTexture("normal", baked.Normal, baked.Width, baked.Height, false);
        mappedOrm = AddMappedTexture("orm", baked.Orm, baked.Width, baked.Height, false);
        mappedEmissive = AddMappedTexture("emissive", baked.Emissive, baked.Width, baked.Height, true);
        evidence.Add(baked.Evidence);
    }
    var pbr = new Dictionary<string, object> { ["metallicFactor"] = 0.0f, ["roughnessFactor"] = 0.85f };
    if (diffuseIndex is null && normalTexture is not null && shader is "hair.shpk" or "charactertattoo.shpk")
    {
        // These source shaders store coverage in the normal texture alpha.
        // The selected brown palette is an explicit preview customization value,
        // matching the framework default, not an inferred source character save.
        var normal = normalTexture.ImageData;
        var color = shader == "hair.shpk" && args.Contains("--neutral-hair") ? new byte[] { 255, 255, 255 }
            : shader == "hair.shpk" ? new byte[] { 35, 77, 110 } : new byte[] { 8, 24, 56 };
        var albedo = new byte[normal.Length];
        for (var pixel = 0; pixel < normal.Length; pixel += 4)
        {
            albedo[pixel] = color[0];
            albedo[pixel + 1] = color[1];
            albedo[pixel + 2] = color[2];
            albedo[pixel + 3] = normal[pixel + 3];
        }
        var filename = $"material-{materials.Count:D3}-coverage.png";
        Png.Write(Path.Combine(outputDirectory, filename), normalTexture.Header.Width, normalTexture.Header.Height, albedo);
        images.Add(new { uri = filename });
        textures.Add(new { source = images.Count - 1 });
        diffuseIndex = textures.Count - 1;
        evidence.Add(new { shader, converted = filename, method = "native normal-alpha coverage plus explicit preview palette", previewRgb = color.Reverse().ToArray() });
    }
    if (shader == "characterocclusion.shpk")
        pbr["baseColorFactor"] = new float[] { 1, 1, 1, 0 };
    if (diffuseIndex is not null) pbr["baseColorTexture"] = new { index = diffuseIndex.Value };
    var exportedMaterial = new Dictionary<string, object> {
        ["name"] = resolvedPath, ["pbrMetallicRoughness"] = pbr,
        ["doubleSided"] = true, ["alphaMode"] = "MASK", ["alphaCutoff"] = 0.2f
    };
    if (mappedNormal is not null) exportedMaterial["normalTexture"] = new { index = mappedNormal.Value };
    if (mappedOrm is not null)
    {
        pbr["metallicFactor"] = 1.0f;
        pbr["roughnessFactor"] = 1.0f;
        pbr["metallicRoughnessTexture"] = new { index = mappedOrm.Value };
        exportedMaterial["occlusionTexture"] = new { index = mappedOrm.Value };
    }
    if (mappedEmissive is not null)
    {
        exportedMaterial["emissiveTexture"] = new { index = mappedEmissive.Value };
        exportedMaterial["emissiveFactor"] = new float[] { 1, 1, 1 };
    }
    materials.Add(exportedMaterial);
    evidence.Add(new { path = resolvedPath, shader, converted = baked is null ? "base-color and coverage approximation" : "native primary-layer/color-set CPU bake with normal/ORM/emissive maps", unsupported = "full native shader, scene lighting, material tiling and multi-UV blend execution", diffuseSelection = baked is null ? "native filename suffix or documented coverage derivation" : "native sampler semantics through pinned mature mapper" });
}

if (args.Contains("--material-audit"))
{
    var audit = new { nativePath, materialVariant, materials = evidence };
    File.WriteAllText(Path.Combine(outputDirectory, "material-audit.json"),
        JsonSerializer.Serialize(audit, new JsonSerializerOptions { WriteIndented = true, IncludeFields = true }));
    Console.WriteLine(JsonSerializer.Serialize(new { materials = evidence.Count }));
    return 0;
}

var bufferViews = new List<object>();
var accessors = new List<object>();
var primitives = new List<object>();
using var binary = new MemoryStream();
int AddFloats(float[] values, int components, bool bounds = false)
{
    while (binary.Position % 4 != 0) binary.WriteByte(0);
    int offset = checked((int)binary.Position);
    using (var writer = new BinaryWriter(binary, Encoding.UTF8, true)) foreach (var value in values) writer.Write(value);
    bufferViews.Add(new { buffer = 0, byteOffset = offset, byteLength = values.Length * sizeof(float), target = 34962 });
    var accessor = new Dictionary<string, object> { ["bufferView"] = bufferViews.Count - 1, ["componentType"] = 5126, ["count"] = values.Length / components, ["type"] = "VEC" + components };
    if (bounds)
    {
        accessor["min"] = Enumerable.Range(0, components).Select(component => values.Where((_, index) => index % components == component).Min()).ToArray();
        accessor["max"] = Enumerable.Range(0, components).Select(component => values.Where((_, index) => index % components == component).Max()).ToArray();
    }
    accessors.Add(accessor);
    return accessors.Count - 1;
}
int AddIndices(ushort[] values)
{
    while (binary.Position % 4 != 0) binary.WriteByte(0);
    int offset = checked((int)binary.Position);
    using (var writer = new BinaryWriter(binary, Encoding.UTF8, true)) foreach (var value in values) writer.Write(value);
    bufferViews.Add(new { buffer = 0, byteOffset = offset, byteLength = values.Length * sizeof(ushort), target = 34963 });
    accessors.Add(new { bufferView = bufferViews.Count - 1, componentType = 5123, count = values.Length, type = "SCALAR" });
    return accessors.Count - 1;
}
int vertexCount = 0, triangleCount = 0;
var skinParts = new List<object>();
var variantMaskOption = Array.IndexOf(args, "--weapon-attribute-mask");
int? weaponMask = variantMaskOption < 0 ? null : int.Parse(args[variantMaskOption + 1]);
if (weaponMask is not null && (!nativePath.StartsWith("chara/weapon/", StringComparison.Ordinal) || weaponMask is < 0 or > 1023))
    throw new ArgumentException("A weapon IMC attribute mask must have ten bits.");
var hiddenParts = new List<string[]>();
foreach (var group in model.MeshGroups)
{
    foreach (var part in group.Parts)
    {
        if (weaponMask is int mask && part.Attributes.Any(attribute =>
            attribute.Length == 8 && attribute.StartsWith("atr_bv_", StringComparison.Ordinal)
            && attribute[7] is >= 'a' and <= 'j' && (mask & (1 << (attribute[7] - 'a'))) == 0))
        {
            hiddenParts.Add(part.Attributes.Order().ToArray());
            continue;
        }
        var positions = part.Vertices.SelectMany(vertex => new[] { vertex.Position.X, vertex.Position.Y, vertex.Position.Z }).ToArray();
        if (positions.Any(value => !float.IsFinite(value))) throw new InvalidDataException("Non-finite vertex position");
        if (part.TriangleIndices.Any(index => index < 0 || index >= part.Vertices.Count)) throw new InvalidDataException("Index outside vertex array");
        var attributes = new Dictionary<string, int>
        {
            ["POSITION"] = AddFloats(positions, 3, true),
            ["NORMAL"] = AddFloats(part.Vertices.SelectMany(vertex => new[] { vertex.Normal.X, vertex.Normal.Y, vertex.Normal.Z }).ToArray(), 3),
            ["TEXCOORD_0"] = AddFloats(part.Vertices.SelectMany(vertex => new[] { vertex.UV1.X, vertex.UV1.Y }).ToArray(), 2),
            ["TEXCOORD_1"] = AddFloats(part.Vertices.SelectMany(vertex => new[] { vertex.UV2.X, vertex.UV2.Y }).ToArray(), 2)
        };
        if (BgModelPaths.IsBg(nativePath) && args.Contains("--bg-layer-inputs") && !args.Contains("--diffuse-only"))
        {
            // Retain native RGBA for the explicit runtime BG shader adapter.
            // Default native BG paint ignores RGB; alpha controls Map0/Map1 blend.
            attributes["COLOR_0"] = AddFloats(part.Vertices.SelectMany(vertex => new[] {
                vertex.VertexColor[0] / 255f, vertex.VertexColor[1] / 255f,
                vertex.VertexColor[2] / 255f, vertex.VertexColor[3] / 255f }).ToArray(), 4);
        }
        primitives.Add(new { attributes, indices = AddIndices(part.TriangleIndices.Select(index => checked((ushort)index)).ToArray()), material = model.Materials.IndexOf(group.Material) });
        var weights = new List<float>();
        var joints = new List<int>();
        foreach (var vertex in part.Vertices)
        {
            var totalWeight = vertex.Weights.Sum(weight => (int)weight);
            for (var influence = 0; influence < vertex.BoneIds.Length; influence++)
            {
                var weight = vertex.Weights[influence];
                if (weight > 0 && vertex.BoneIds[influence] >= group.Bones.Count)
                    throw new InvalidDataException("Weighted joint lies outside native mesh bone palette");
                joints.Add(weight > 0 ? vertex.BoneIds[influence] : 0);
                weights.Add(totalWeight > 0 ? weight / (float)totalWeight : 0.0f);
            }
        }
        skinParts.Add(new { primitive = primitives.Count - 1, bones = group.Bones, nativeAttributes = part.Attributes.Order().ToArray(),
            vertices = part.Vertices.Count, influences = 8, joints, weights });
        vertexCount += part.Vertices.Count;
        triangleCount += part.TriangleIndices.Count / 3;
    }
}
if (primitives.Count == 0) throw new InvalidDataException("No main meshes in model");
if (weaponMask is not null)
    File.WriteAllText(Path.Combine(outputDirectory, "weapon-visibility.json"), JsonSerializer.Serialize(new { weaponMask, hiddenParts, displayedParts = primitives.Count }));
File.WriteAllBytes(Path.Combine(outputDirectory, "model.bin"), binary.ToArray());
var gltf = new { asset = new { version = "2.0", generator = "FFXIV Reimagined AssetBridge / Lumina + xivModdingFramework" }, scene = 0, scenes = new[] { new { nodes = new[] { 0 } } }, nodes = new[] { new { name = nativePath, mesh = 0 } }, meshes = new[] { new { primitives } }, buffers = new[] { new { uri = "model.bin", byteLength = binary.Length } }, bufferViews, accessors, materials, images, textures };
var jsonOptions = new JsonSerializerOptions { WriteIndented = true };
File.WriteAllText(Path.Combine(outputDirectory, "model.gltf"), JsonSerializer.Serialize(gltf, jsonOptions));
if (bgMaterials.Count > 0)
    File.WriteAllText(Path.Combine(outputDirectory, "bg-materials.json"), JsonSerializer.Serialize(new { nativePath, materials = bgMaterials }, jsonOptions));
File.WriteAllText(Path.Combine(outputDirectory, "skin-data.json"), JsonSerializer.Serialize(
    new { nativePath, parts = skinParts, source = "Original MDL mesh palettes and byte weights; normalized per vertex" }, jsonOptions));
var report = new { nativePath, mdlVersion = model.MdlVersion, mainMeshes = primitives.Count, vertices = vertexCount, triangles = triangleCount, boneNameCount = model.MeshGroups.SelectMany(group => group.Bones).Distinct().Count(), dependencies = evidence, validated = new[] { "native MDL parsing via xivModdingFramework", "high-LOD geometry", "index bounds", "finite positions", "material/texture path resolution", "native texture decoding" }, pending = new[] { "skeleton bind transforms", "skinning", "animation playback", "native shader reconstruction", "VFX", "scene assembly" } };
File.WriteAllText(Path.Combine(outputDirectory, "evidence.json"), JsonSerializer.Serialize(report, jsonOptions));
Console.WriteLine(JsonSerializer.Serialize(report, jsonOptions));
return 0;

static class BgModelPaths
{
    // Scene models live under bg/ (zone-specific) and bgcommon/ (shared props, same bg.shpk materials and MDL vertex layout).
    public static bool IsBg(string nativePath) =>
        nativePath.StartsWith("bg/", StringComparison.Ordinal) || nativePath.StartsWith("bgcommon/", StringComparison.Ordinal);
}

sealed class RuntimeFieldConverter<T> : System.Text.Json.Serialization.JsonConverter<T>
{
    public override T? Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options) => throw new NotSupportedException();
    public override void Write(Utf8JsonWriter writer, T value, JsonSerializerOptions options) => JsonSerializer.Serialize(writer, value, value!.GetType(), options);
}

static class Png
{
    public static void Write(string path, int width, int height, byte[] bgra, bool srgb = false)
    {
        if (bgra.Length < width * height * 4) throw new InvalidDataException("Truncated decoded image");
        using var file = File.Create(path);
        file.Write(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 });
        var header = new byte[13];
        System.Buffers.Binary.BinaryPrimitives.WriteInt32BigEndian(header.AsSpan(0, 4), width);
        System.Buffers.Binary.BinaryPrimitives.WriteInt32BigEndian(header.AsSpan(4, 4), height);
        header[8] = 8; header[9] = 6;
        Chunk(file, "IHDR", header);
        if (srgb) Chunk(file, "sRGB", new byte[] { 0 });
        using var compressed = new MemoryStream();
        using (var stream = new ZLibStream(compressed, CompressionLevel.Fastest, true))
        {
            var row = new byte[width * 4 + 1];
            for (int y = 0; y < height; y++)
            {
                for (int x = 0; x < width; x++)
                {
                    int source = (y * width + x) * 4, target = 1 + x * 4;
                    row[target] = bgra[source + 2]; row[target + 1] = bgra[source + 1]; row[target + 2] = bgra[source]; row[target + 3] = bgra[source + 3];
                }
                stream.Write(row);
            }
        }
        Chunk(file, "IDAT", compressed.ToArray());
        Chunk(file, "IEND", []);
    }
    private static void Chunk(Stream stream, string type, byte[] data)
    {
        Span<byte> length = stackalloc byte[4];
        System.Buffers.Binary.BinaryPrimitives.WriteInt32BigEndian(length, data.Length);
        stream.Write(length);
        var name = Encoding.ASCII.GetBytes(type); stream.Write(name); stream.Write(data);
        uint crc = 0xffffffff;
        foreach (var value in name.Concat(data))
        {
            crc ^= value;
            for (int bit = 0; bit < 8; bit++) crc = (crc & 1) != 0 ? 0xedb88320 ^ (crc >> 1) : crc >> 1;
        }
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(length, crc ^ 0xffffffff);
        stream.Write(length);
    }
}






