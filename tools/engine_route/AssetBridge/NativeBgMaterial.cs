using Lumina;
using Lumina.Data.Files;
using xivModdingFramework.Materials.FileTypes;

internal static class NativeBgMaterial
{
    public static object Export(GameData data, byte[] bytes, string path, string directory, int index)
    {
        var material = Mtrl.GetXivMtrl(bytes, path);
        var textures = new List<object>();
        foreach (var entry in material.Textures)
        {
            var sampler = entry.Sampler?.SamplerId.ToString() ?? "";
            if (!sampler.StartsWith("g_Sampler", StringComparison.Ordinal)) continue;
            var texture = data.GetFile<TexFile>(entry.Dx11Path) ?? throw new FileNotFoundException(entry.Dx11Path);
            var filename = $"bg-{index:D3}-{sampler}.png";
            Png.Write(Path.Combine(directory, filename), texture.Header.Width, texture.Header.Height, texture.ImageData);
            textures.Add(new { sampler, nativePath = entry.Dx11Path, file = filename,
                format = texture.Header.Format.ToString(), sha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(texture.Data)).ToLowerInvariant() });
        }
        return new { name = path, shader = material.ShaderPackRaw,
            sourceSha256 = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(bytes)).ToLowerInvariant(),
            constants = material.ShaderConstants.ToDictionary(c => c.ConstantId.ToString("x8"), c => c.Values),
            keys = material.ShaderKeys.ToDictionary(k => k.KeyId.ToString("x8"), k => k.Value.ToString("x8")), textures,
            scope = "Original BG shader inputs. Dual-layer albedo blend verified against installed DXBC; full scene lighting and normal tangent parity remain pending." };
    }
}
