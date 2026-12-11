using System.Security.Cryptography;
using System.Text.Json;
using Lumina;
using xivModdingFramework.Materials.FileTypes;

// Usage: MtrlFlags <sqpack-directory> <paths.txt> <output.json>
// Reads each .mtrl once (single-file reads through Lumina) and writes the two header flag words and the source hash.
// MaterialFlags bit 0x01 = HideBackfaces (xivModdingFramework EMaterialFlags1), so twoSided = (flags & 1) == 0.
if (args.Length != 3) { Console.Error.WriteLine("Usage: MtrlFlags <sqpack> <paths.txt> <out.json>"); return 2; }
using var data = new GameData(Path.GetFullPath(args[0]));
var result = new SortedDictionary<string, object>(StringComparer.Ordinal);
int missing = 0, failed = 0;
foreach (var line in File.ReadLines(args[1]))
{
    var path = line.Trim();
    if (path.Length == 0 || result.ContainsKey(path)) continue;
    var raw = data.GetFile<Lumina.Data.FileResource>(path);
    if (raw is null) { missing++; result[path] = new { error = "not in installation" }; continue; }
    try
    {
        var mtrl = Mtrl.GetXivMtrl(raw.Data, path);
        result[path] = new { flags = (int)mtrl.MaterialFlags, flags2 = (int)mtrl.MaterialFlags2,
            sha256 = Convert.ToHexString(SHA256.HashData(raw.Data)).ToLowerInvariant() };
    }
    catch (Exception e) { failed++; result[path] = new { error = e.GetType().Name + ": " + e.Message }; }
}
File.WriteAllText(args[2], JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = false }));
Console.WriteLine(JsonSerializer.Serialize(new { materials = result.Count, missing, failed }));
return 0;
