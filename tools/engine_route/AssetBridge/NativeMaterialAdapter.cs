using System.Linq.Expressions;
using System.Reflection;
using Lumina;
using Lumina.Data.Files;
using SharpDX;
using xivModdingFramework.Materials.DataContainers;
using xivModdingFramework.Materials.FileTypes;
using xivModdingFramework.Models.DataContainers;
using xivModdingFramework.Models.ModelTextures;
using xivModdingFramework.Textures.Enums;

internal static class NativeMaterialAdapter
{
    internal sealed record Pixel(Color4 Diffuse, Color4 Normal, Color4 Emissive,
        float Alpha, float Roughness, float Metalness, float Occlusion);
    internal sealed record Baked(int Width, int Height, byte[] Albedo, byte[] Normal,
        byte[] Orm, byte[] Emissive, object Evidence);

    private sealed record Map(string Usage, string Path, TexFile Texture);

    public static Baked? BakeMaterial(GameData data, byte[] bytes, string path, bool allowBgPrimary = false, NativeStain? stains = null)
    {
        var material = Mtrl.GetXivMtrl(bytes, path);
        if (material.ShaderPackRaw is not ("character.shpk" or "characterlegacy.shpk" or "bg.shpk")) return null;
        if (material.ShaderPackRaw == "bg.shpk" && !allowBgPrimary) return null;
        var stain = stains?.Apply(material);
        var maps = new List<Map>();
        foreach (var entry in material.Textures)
        {
            var sampler = entry.Sampler?.SamplerId.ToString() ?? "";
            if (sampler.EndsWith("Map1", StringComparison.Ordinal)) continue;
            var usage = material.ResolveFullUsage(entry).ToString();
            if (usage is not ("Diffuse" or "Normal" or "Specular" or "Mask" or "Index")) continue;
            if (string.IsNullOrEmpty(entry.Dx11Path) || entry.Dx11Path.StartsWith("_EMPTY_SAMPLER", StringComparison.Ordinal)) continue; // empty sampler slot: no texture bound, no-op
            var texture = data.GetFile<TexFile>(entry.Dx11Path)
                ?? throw new FileNotFoundException(entry.Dx11Path);
            maps.Add(new Map(usage, entry.Dx11Path, texture));
        }
        if (maps.Count == 0) return null;
        var largest = maps.MaxBy(map => map.Texture.Header.Width * map.Texture.Header.Height)!.Texture;
        var width = largest.Header.Width;
        var height = largest.Header.Height;
        var diffuse = maps.FirstOrDefault(map => map.Usage == "Diffuse");
        var normal = maps.FirstOrDefault(map => map.Usage == "Normal");
        var mask = maps.FirstOrDefault(map => map.Usage is "Specular" or "Mask");
        var index = maps.FirstOrDefault(map => map.Usage == "Index");
        var shader = BuildMapper(material);
        string? mapperFallback = null;
        try { shader(Color4.White, new Color4(.5f, .5f, 1, 1), Color4.White, new Color4(1, 1, 0, 1)); }
        catch (Exception ex) when (ex is NullReferenceException or ArgumentException or IndexOutOfRangeException or InvalidOperationException)
        {
            // The framework mapper needs shader data this material does not carry (e.g. no colorset). Record and fall back to the plain diffuse/normal maps.
            mapperFallback = ex.GetType().Name + " in framework shader mapper for " + material.ShaderPackRaw + "; diffuse/normal passthrough, roughness 0.6, metalness 0, occlusion 1";
            shader = (d, n, m, i) => new Pixel(d, n, new Color4(0, 0, 0, 1), d.Alpha, .6f, 0f, 1f);
        }
        var albedo = new byte[width * height * 4];
        var normals = new byte[albedo.Length];
        var orm = new byte[albedo.Length];
        var emissive = new byte[albedo.Length];
        Parallel.For(0, height, y =>
        {
            for (int x = 0; x < width; x++)
            {
                var result = shader(Read(diffuse, x, y, width, height, Color4.White, true),
                    Read(normal, x, y, width, height, new Color4(.5f, .5f, 1, 1), false),
                    Read(mask, x, y, width, height, Color4.White, true),
                    Read(index, x, y, width, height, new Color4(1, 1, 0, 1), false));
                var offset = (y * width + x) * 4;
                Write(albedo, offset, result.Diffuse, true, result.Alpha);
                var nx = result.Normal.Red * 2 - 1;
                var ny = result.Normal.Green * 2 - 1;
                var nz = MathF.Sqrt(Math.Max(0, 1 - nx * nx - ny * ny));
                Write(normals, offset, new Color4(result.Normal.Red, result.Normal.Green,
                    nz * .5f + .5f, 1), false, 1);
                Write(orm, offset, new Color4(result.Occlusion, result.Roughness,
                    result.Metalness, 1), false, 1);
                Write(emissive, offset, result.Emissive, true, 1);
            }
        });
        return new Baked(width, height, albedo, normals, orm, emissive, new {
            path, shader = material.ShaderPackRaw,
            sourceSha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes)).ToLowerInvariant(),
            colorSetHalfCount = material.ColorSetData.Count,
            mapperFallback,
            mapper = "xivModdingFramework ModelTexture.GetShaderMapper, PBR mode, primary native samplers and native colorset",
            nativeStain = stain,
            textureSampling = "Nearest resampling to largest source map; index remains unfiltered",
            colorTransfer = "Framework square/square-root transfer retained; alpha stays linear",
            normal = "Native red/green tangent components with reconstructed positive Z; original Y convention awaits visual parity review",
            limitations = "CPU primary-layer material approximation. Secondary Map1 samplers remain unresolved. Does not execute original DX11 shader, tile material, anisotropy or scene lighting.",
            dependencies = maps.Select(map => new { map.Path, map.Usage,
                sha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(map.Texture.Data)).ToLowerInvariant() })
        });
    }

    private static Func<Color4, Color4, Color4, Color4, Pixel> BuildMapper(XivMtrl material)
    {
        var owner = typeof(ModelTexture);
        var settingsType = owner.GetNestedType("ShaderMapperSettings", BindingFlags.NonPublic)
            ?? throw new MissingMemberException("Pinned native material mapper settings changed");
        var settings = Activator.CreateInstance(settingsType, true)!;
        settingsType.GetField("GeneratePbrMaps")!.SetValue(settings, true);
        var method = owner.GetMethod("GetShaderMapper", BindingFlags.Static | BindingFlags.NonPublic)
            ?? throw new MissingMethodException("Pinned native material mapper changed");
        var mapper = (Delegate)method.Invoke(null, [new CustomModelColors(), material, settings, false])!;
        var inputs = Enumerable.Range(0, 4).Select(i => Expression.Parameter(typeof(Color4), "map" + i)).ToArray();
        var invoke = Expression.Invoke(Expression.Constant(mapper), inputs);
        var value = Expression.Variable(invoke.Type, "mapped");
        var fields = new[] { "Diffuse", "Normal", "Emissive", "Alpha", "Roughness", "Metalness", "Occlusion" };
        var constructor = typeof(Pixel).GetConstructors().Single();
        var block = Expression.Block([value], Expression.Assign(value, invoke),
            Expression.New(constructor, fields.Select(field => Expression.Field(value, field))));
        return Expression.Lambda<Func<Color4, Color4, Color4, Color4, Pixel>>(block, inputs).Compile();
    }

    private static Color4 Read(Map? map, int x, int y, int width, int height, Color4 fallback, bool srgb)
    {
        if (map is null) return fallback;
        var texture = map.Texture;
        var px = x * texture.Header.Width / width;
        var py = y * texture.Header.Height / height;
        var at = (py * texture.Header.Width + px) * 4;
        var data = texture.ImageData;
        var red = data[at + 2] / 255f;
        var green = data[at + 1] / 255f;
        var blue = data[at] / 255f;
        return new Color4(srgb ? red * red : red, srgb ? green * green : green,
            srgb ? blue * blue : blue, data[at + 3] / 255f);
    }

    private static void Write(byte[] pixels, int offset, Color4 color, bool srgb, float alpha)
    {
        static byte Channel(float value, bool srgb)
        {
            var clamped = float.IsFinite(value) ? Math.Clamp(value, 0, 1) : 0;
            return (byte)MathF.Round((srgb ? MathF.Sqrt(clamped) : clamped) * 255);
        }
        pixels[offset] = Channel(color.Blue, srgb);
        pixels[offset + 1] = Channel(color.Green, srgb);
        pixels[offset + 2] = Channel(color.Red, srgb);
        pixels[offset + 3] = Channel(alpha, false);
    }

    public static object Inspect(byte[] bytes, string path, TTModel model)
    {
        var material = Mtrl.GetXivMtrl(bytes, path);
        var vertices = model.MeshGroups.SelectMany(group => group.Parts)
            .SelectMany(part => part.Vertices).ToArray();
        var channels = Enumerable.Range(0, 4).Select(channel => new {
            channel,
            min = vertices.Min(vertex => vertex.VertexColor[channel]),
            max = vertices.Max(vertex => vertex.VertexColor[channel]),
            mean = vertices.Average(vertex => vertex.VertexColor[channel])
        }).ToArray();
        var colors = material.ColorSetData.Select(value => (float)value).ToArray();
        return new {
            path,
            shader = material.ShaderPackRaw,
            sourceSha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes)).ToLowerInvariant(),
            colorSetHalfCount = colors.Length,
            colorSetRows = colors.Chunk(colors.Length >= 1024 ? 32 : 16).ToArray(),
            shaderKeys = material.ShaderKeys.Select(key => new { id = key.KeyId.ToString("x8"), value = key.Value.ToString("x8") }),
            shaderConstants = material.ShaderConstants.Select(value => new { id = value.ConstantId.ToString("x8"), values = value.Values }),
            textures = material.Textures.Select(texture => new {
                path = texture.Dx11Path,
                usage = material.ResolveFullUsage(texture).ToString(),
                sampler = texture.Sampler?.SamplerId.ToString(),
                samplerId = texture.Sampler?.SamplerIdRaw.ToString("x8")
            }),
            vertexColors = channels
        };
    }
}

