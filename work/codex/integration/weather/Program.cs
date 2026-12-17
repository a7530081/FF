using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using Reimagined.OriginalFront;

if (args.Length != 3) throw new ArgumentException("Expected project root, private scratch, and reference SHA-256.");
int passed = 0, failed = 0;
WeatherActivity.SelfTest(args[0], args[1], (ok, detail) =>
{
    if (ok) ++passed;
    else { ++failed; Console.Error.WriteLine("FAIL " + detail); }
});
Console.WriteLine($"Weather checks {passed}/{passed + failed}");
if (failed != 0 || passed == 0) return 1;

// Compare the actual consumer API and both routing modes with an independent run of the project's original Python front.
Environment.SetEnvironmentVariable(WeatherActivity.Switch, "1");
Environment.SetEnvironmentVariable("OF_WEATHER", "1");
Environment.SetEnvironmentVariable("OF_E27_WEATHER_DUTY", "1");
using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(args[0], "data/original-client/weather/weather-rates.json")));
var zones = doc.RootElement.GetProperty("territories").EnumerateObject()
    .Select(e => int.Parse(e.Name, CultureInfo.InvariantCulture)).Order().ToArray();
var loc = new RoomWarpState(0, default, false, false, false, false, false, new HashSet<int>());
var ctx = new ActivityContext(args[0], null!, _ => throw new InvalidOperationException(),
    () => throw new InvalidOperationException(), () => loc, () => DateTimeOffset.UnixEpoch, _ => { });
using var digest = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
byte[] stream = new byte[520];
int singles = 0;
foreach (var z in zones)
{
    loc = loc with { Territory = z };
    for (int i = 0; i < 519; i++)
    {
        var t = DateTimeOffset.FromUnixTimeSeconds(1400L * i);
        var w = WeatherActivity.At(ctx, loc, t) ?? throw new InvalidOperationException("Absent forecast for " + z);
        stream[i] = checked((byte)w.WeatherId);
    }
    var single = WeatherActivity.At(ctx, loc with { InDuty = true }, DateTimeOffset.UnixEpoch);
    if (single != null) singles++;
    stream[519] = checked((byte)(single?.WeatherId ?? 0));
    digest.AppendData(stream);
}
var actual = Convert.ToHexString(digest.GetHashAndReset());
Console.WriteLine($"Weather parity {zones.Length} territories x 519 periods and {singles} single-entry rates. SHA-256 {actual}");
if (!string.Equals(actual, args[2], StringComparison.OrdinalIgnoreCase))
{
    Console.Error.WriteLine("Weather mismatch with local Python front.");
    return 1;
}
return singles == 948 ? 0 : 1;
