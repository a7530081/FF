using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using Lumina;
using Lumina.Data.Files;
using Lumina.Data.Parsing.Scd;

if (args.Length != 3)
{
    Console.Error.WriteLine("Usage: AudioBridge <sqpack-directory> <native-scd-path> <output-directory>");
    return 2;
}

var sqpack = Path.GetFullPath(args[0]);
var nativePath = args[1];
var outputDirectory = Path.GetFullPath(args[2]);
using var data = new GameData(sqpack);
var resource = data.GetFile<ScdFile>(nativePath) ?? throw new FileNotFoundException(nativePath);
var sourceHash = Convert.ToHexString(SHA256.HashData(resource.Data)).ToLowerInvariant();
Directory.CreateDirectory(outputDirectory);
var reportPath = Path.Combine(outputDirectory, "audio-evidence.json");
var assembly = typeof(GameData).Assembly;
string HashFile(string path)
{
    using var file = File.OpenRead(path);
    return Convert.ToHexString(SHA256.HashData(file)).ToLowerInvariant();
}
var libraryHash = HashFile(assembly.Location);
var converterHash = HashFile(Assembly.GetExecutingAssembly().Location);
if (File.Exists(reportPath))
{
    var cached = File.ReadAllText(reportPath);
    try
    {
        using var document = JsonDocument.Parse(cached);
        var record = document.RootElement;
        bool Matches(string key, string value) =>
            record.TryGetProperty(key, out var property) && property.ValueKind == JsonValueKind.String && property.GetString() == value;
        if (Matches("nativePath", nativePath) && Matches("sourceSha256", sourceHash) &&
            Matches("librarySha256", libraryHash) && Matches("converterSha256", converterHash) &&
            record.GetProperty("outputCount").GetInt32() == record.GetProperty("outputs").GetArrayLength() &&
            record.GetProperty("outputs").EnumerateArray().All(entry =>
            {
                if (entry.GetProperty("status").GetString() != "container-decoded") return true;
                var index = entry.GetProperty("index").GetInt32();
                var path = Path.Combine(outputDirectory, $"{sourceHash}-{index:D3}.ogg");
                return path == entry.GetProperty("output").GetString() && File.Exists(path) &&
                       HashFile(path) == entry.GetProperty("sha256").GetString();
            }))
        {
            Console.WriteLine(cached);
            return 0;
        }
    }
    catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
    {
        // Older or interrupted conversion records can be rebuilt from the read-only source.
    }
}
var outputs = new List<object>();

for (var index = 0; index < resource.AudioDataCount; index++)
{
    var audio = resource.GetAudio(index);
    var descriptor = audio.AudioBasicDesc;
    if (descriptor.Format == AudioFormat.Empty)
    {
        continue;
    }
    if (descriptor.Format != AudioFormat.OggVorbis)
    {
        outputs.Add(new
        {
            index,
            format = descriptor.Format.ToString(),
            status = "identified-unconverted",
            channels = descriptor.Channel,
            sampleRate = descriptor.Rate,
            bytes = audio.AudioData.Length
        });
        continue;
    }

    if (audio.AudioData.Length < 4 || !audio.AudioData.AsSpan(0, 4).SequenceEqual("OggS"u8))
    {
        throw new InvalidDataException($"Audio section {index} did not decode to an Ogg container.");
    }
    var path = Path.Combine(outputDirectory, $"{sourceHash}-{index:D3}.ogg");
    var temporary = path + "." + Guid.NewGuid().ToString("N") + ".partial";
    try
    {
        File.WriteAllBytes(temporary, audio.AudioData);
        File.Move(temporary, path, overwrite: true);
    }
    finally
    {
        if (File.Exists(temporary))
        {
            File.Delete(temporary);
        }
    }
    outputs.Add(new
    {
        index,
        format = descriptor.Format.ToString(),
        status = "container-decoded",
        output = path,
        sha256 = Convert.ToHexString(SHA256.HashData(audio.AudioData)).ToLowerInvariant(),
        channels = descriptor.Channel,
        sampleRate = descriptor.Rate,
        loopStart = descriptor.LoopStart,
        loopEnd = descriptor.LoopEnd,
        loopUnit = "source SCD descriptor offsets; sample interpretation unverified",
        bytes = audio.AudioData.Length
    });
}

var report = new
{
    nativePath,
    sourceSha256 = sourceHash,
    library = assembly.GetName().Name,
    libraryVersion = assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion,
    librarySha256 = libraryHash,
    converterSha256 = converterHash,
    audioSections = resource.AudioDataCount,
    outputCount = outputs.Count,
    outputs,
    limitations = new[]
    {
        "Container decoding is not proof of engine playback or native mixing behavior.",
        "Source sound routing, attenuation, event timing and loop semantics require client integration."
    }
};
var json = JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true });
var temporaryReport = reportPath + "." + Guid.NewGuid().ToString("N") + ".partial";
File.WriteAllText(temporaryReport, json);
File.Move(temporaryReport, reportPath, overwrite: true);
Console.WriteLine(json);
return 0;
