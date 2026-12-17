using System.Text.Json;
using System.Security.Cryptography;
using Reimagined.OriginalFront;

try
{
    if (args.Length != 2) return 2;
    int count = 0, failures = 0;
    void Check(bool ok, string label)
    {
        count++;
        if (ok) return;
        failures++;
        Console.Error.WriteLine("FAIL " + label);
    }

    // The checked-in action histories are evidence only. Never execute the reference Python or patches.
    string[] hashes = [
        "448ABC3A51ACDA695AEA68BAECEE46B871EC61836CF52D4623A003EA96C7CD98",
        "FEDE888FF6F439C9D553BF4ED8FF9C2CC2FF912E23BC54D4040AB914A02E5EDE",
        "8BA2DFF6A0ED3BB7007644313ABBDE27AEF60E68340A65C3EF868B6A4BE77084"
    ];
    var path = Path.Combine(args[0], "work/codex/systems/gold-saucer/activities/mahjong/solo-hand/replay.json");
    using var replay = JsonDocument.Parse(File.ReadAllBytes(path));
    Check(replay.RootElement.GetArrayLength() == 3, "three reference hands");
    for (int i = 0; i < 3; ++i)
    {
        var fixture = replay.RootElement[i];
        var bytes = JsonSerializer.SerializeToUtf8Bytes(fixture.GetProperty("actions"));
        Check(fixture.GetProperty("table").GetInt32() == i && Convert.ToHexString(SHA256.HashData(bytes)) == hashes[i],
            "reference actions for table " + i);
    }
    SaucerGamesActivity.SelfTest(args[0], args[1], Check);
    Console.WriteLine($"Saucer games checks {count - failures}/{count}, failed {failures}");
    return failures == 0 ? 0 : 1;
}
catch (Exception ex)
{
    Console.Error.WriteLine("Saucer games smoke test stopped: " + ex.GetType().Name + " " + ex.Message);
    return 1;
}
