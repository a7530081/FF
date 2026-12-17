using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.OriginalFront.E27;

namespace Reimagined.OriginalFront;

// The two layout exports are the area index. An observed monster is corroboration of
// an event in that area, never proof of a kill, an enemy role or a live occurrence.
internal sealed class FateActivityCatalog
{
    internal sealed record Candidate(FateSession.Entry Entry, int Territory, int Range, Vector3 Centre,
        int Minimum, int Maximum, int Rule, bool Excluded, int? ObservedPairs = null)
    {
        internal int Id => Entry.FateId;
    }

    internal IReadOnlyDictionary<int, Candidate> Rows { get; }
    internal ILookup<int, Candidate> Areas { get; }
    private readonly HashSet<(int Territory, int Range)> shared;

    private FateActivityCatalog(Dictionary<int, Candidate> rows)
    {
        Rows = rows;
        Areas = rows.Values.ToLookup(row => row.Territory);
        shared = rows.Values.GroupBy(row => (row.Territory, row.Range))
            .Where(g => g.Count() > 1).Select(g => g.Key).ToHashSet();
    }

    internal bool Shared(Candidate row) => shared.Contains((row.Territory, row.Range));

    private static JsonDocument Read(string root, string path, string digest)
    {
        var source = new FileInfo(Path.Combine(root, "data/original-client", path));
        if (!source.Exists || source.Length is <= 0 or > 2_000_000)
            throw new InvalidDataException("FATE missing or oversized evidence");
        // The shipped files may be checked out as either LF or CRLF.
        var text = File.ReadAllText(source.FullName, new UTF8Encoding(false, true)).Replace("\r\n", "\n");
        if (!Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)))
            .Equals(digest, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("FATE evidence changed");
        return JsonDocument.Parse(text);
    }

    private static void ConfirmClosed(string root, string directory, string digest, string key, string flag)
    {
        using var doc = Read(root, directory + "/register.json", digest);
        var e = doc.RootElement;
        if (e.GetProperty("enabled").GetBoolean() || e.GetProperty(key).GetArrayLength() != 0 ||
            e.GetProperty("switch").GetString() != flag)
            throw new InvalidDataException("FATE scheduling has not been reviewed");
    }

    internal static FateActivityCatalog Load(string root)
    {
        ConfirmClosed(root, "e27-fate-1", "c55c95dc6bdbfd0b3e42f6b6815ca33f7726b04dd0e5526d4276d0accfd1f0fd",
            "playable", "OF_E27_FATE1");
        ConfirmClosed(root, "e27-fate-2", "c60a262145bea45ba31954a17b877a74d03593f7beda772b61fb608147acb017",
            "openFates", "OF_E27_FATE2");
        ConfirmClosed(root, "e27-sys-fates", "aad8e95a2d541f60ed78f8b9304f6a338025a66d0610a8b2e072fe4cd236ddbc",
            "openFates", FateSession.Switch);

        var result = new Dictionary<int, Candidate>();
        ReadAreas("e27-fate-1", "e7e0debb2ad027c85b5afc1a5b17bdd7cb25a5dc1f7177520851fb9b325e0e36", true);
        ReadAreas("e27-fate-2", "298913181dbaa6eee97067be9ea46ee6e5f6465241ea11799e85b68b3752f193", false);

        using var doc = Read(root, "e27-sys-fates/fates-2x.json",
            "fdf6ff9d4c2162fde7a8cfcb5c1909f8101c3ce25fef8f5eeec89073c959ee17");
        foreach (var item in doc.RootElement.GetProperty("fates").EnumerateArray())
        {
            var id = item.GetProperty("fateId").GetInt32();
            var columns = item.GetProperty("columns");
            if (!result.TryGetValue(id, out var row) || row.ObservedPairs != null ||
                item.GetProperty("open").GetBoolean() || !item.GetProperty("nameInRawExd").GetBoolean() ||
                item.GetProperty("name").GetString() != row.Entry.Name ||
                !item.GetProperty("observedTerritories").EnumerateArray().Any(t => t.GetInt32() == row.Territory) ||
                columns.GetProperty("locationInstance").GetInt32() != row.Range ||
                columns.GetProperty("classJobLevel").GetInt32() != row.Minimum ||
                columns.GetProperty("classJobLevelMax").GetInt32() != row.Maximum ||
                columns.GetProperty("rule").GetInt32() != row.Rule)
                throw new InvalidDataException("FATE observation does not match its area");
            var count = item.GetProperty("observedMonsters").EnumerateArray().Count(m =>
                !m.TryGetProperty("excluded", out _) && !string.IsNullOrWhiteSpace(m.GetProperty("tcName").GetString()) &&
                m.GetProperty("bnpcNameId").GetInt32() > 0 && m.GetProperty("bnpcBase").GetInt32() > 0);
            result[id] = row with { ObservedPairs = count };
        }
        return new(result);

        void ReadAreas(string directory, string digest, bool first)
        {
            using var table = Read(root, directory + "/fates.json", digest);
            foreach (var row in table.RootElement.GetProperty("fates").EnumerateArray())
            {
                var id = row.GetProperty("fateId").GetInt32();
                var territory = row.GetProperty("territory").GetProperty(first ? "id" : "territoryType").GetInt32();
                var range = row.GetProperty(first ? "location" : "position");
                var instance = range.GetProperty(first ? "instanceId" : "rangeInstanceId").GetInt32();
                var point = range.GetProperty(first ? "position" : "centre");
                var band = row.GetProperty("level");
                var min = band.GetProperty("min").GetInt32();
                var max = band.GetProperty("max").GetInt32();
                var rule = row.GetProperty(first ? "columns" : "rule").GetProperty(first ? "rule" : "ruleCol7").GetInt32();
                var name = row.GetProperty("name").GetString() ?? "";
                var excluded = string.IsNullOrWhiteSpace(name) || !first &&
                    (row.GetProperty("excluded").ValueKind != JsonValueKind.Null ||
                     row.GetProperty("seasonalFlags").EnumerateObject().Any(v => v.Value.GetBoolean()));
                if (id <= 0 || territory <= 0 || instance <= 0 || min < 1 || min > max ||
                    point.GetArrayLength() != 3 || point.EnumerateArray().Any(e => !float.IsFinite(e.GetSingle())) ||
                    range.GetProperty("shape").GetString() != "TriggerBoxShapeCylinder" ||
                    row.GetProperty(first ? "playable" : "open").GetBoolean())
                    throw new InvalidDataException("Invalid or unreviewed FATE layout");
                // A reference time limit is not a measured duration. Do not assign a default goal.
                if (first ? row.GetProperty("duration").GetProperty("seconds").ValueKind != JsonValueKind.Null ||
                            row.GetProperty("objective").GetProperty("goalCount").ValueKind != JsonValueKind.Null :
                            row.GetProperty("objectives").GetProperty("goalCount").GetString() != "OPEN" ||
                            row.GetProperty("objectives").GetProperty("durationSec").GetString() != "OPEN")
                    throw new InvalidDataException("Unexpected FATE goal or duration");
                var centre = new Vector3(point[0].GetSingle(), point[1].GetSingle(), point[2].GetSingle());
                if (!result.TryAdd(id, new(new(id, name, false, null, null), territory, instance, centre, min, max, rule, excluded)))
                    throw new InvalidDataException("Duplicate FATE identity");
            }
        }
    }
}
