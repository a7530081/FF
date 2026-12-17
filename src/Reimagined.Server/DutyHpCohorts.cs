using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

// A fixed, offline review is the only way to add a cohort. The server validates
// the current duty and every declared point again. It never learns from a party,
// copies HP by name alone or registers any duty.
internal static class DutyHpCohorts
{
    internal const string Rule = "duty-hp-cohorts-v1";
    internal const string FileName = "duty-hp-cohorts.json";
    private const string Reviewed = "6D8C7A459FC224C827289A180F2FBA0B105C9FA137E666DEF1CA2E527A1928B8";

    private static void Require(bool ok, string reason)
    {
        if (!ok) throw new InvalidDataException($"{Rule}: {reason}");
    }

    private static int Number(JsonElement obj, string key)
    {
        int value = obj.GetProperty(key).GetInt32();
        Require(value > 0, $"invalid {key}");
        return value;
    }

    private static string Text(JsonElement obj, string key)
    {
        string value = obj.GetProperty(key).GetString() ?? "";
        Require(value.Length > 0 && value == value.Trim(), $"empty or malformed {key}");
        return value;
    }

    private static void UniqueKeys(JsonElement value)
    {
        if (value.ValueKind == JsonValueKind.Object)
        {
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var prop in value.EnumerateObject())
            {
                Require(seen.Add(prop.Name), "duplicate JSON key");
                UniqueKeys(prop.Value);
            }
        }
        else if (value.ValueKind == JsonValueKind.Array)
            foreach (var item in value.EnumerateArray()) UniqueKeys(item);
    }

    internal static JsonElement? Read(byte[] bytes, int territory)
    {
        // Git may change LF to CRLF. Do not otherwise normalize the reviewed bytes.
        var utf8 = new UTF8Encoding(false, true);
        var raw = utf8.GetString(bytes).Replace("\r\n", "\n", StringComparison.Ordinal);
        Require(Convert.ToHexString(SHA256.HashData(utf8.GetBytes(raw))) == Reviewed, "unreviewed input");
        using var doc = JsonDocument.Parse(raw);
        var root = doc.RootElement;
        UniqueKeys(root);
        Require(Text(root, "schema") == Rule, "unknown schema");
        var sources = root.GetProperty("sources");
        var areas = new HashSet<int>();
        var duties = new HashSet<int>();
        JsonElement? match = null;
        foreach (var zone in root.GetProperty("zones").EnumerateArray())
        {
            int id = Number(zone, "territory");
            Require(areas.Add(id) && duties.Add(Number(zone, "cfc")), "duplicate duty");
            if (id != territory) continue;
            foreach (var group in zone.GetProperty("groups").EnumerateArray())
                Text(sources, Text(group, "source"));
            match = zone.Clone();
        }
        return match;
    }

    private static double Height(JsonElement vector)
    {
        Require(vector.GetArrayLength() == 3 && vector.EnumerateArray().All(n => double.IsFinite(n.GetDouble())),
            "missing or invalid position");
        return vector[1].GetDouble();
    }

    private static void Phase(JsonElement catalog, int name, int basis, int body, long site, JsonElement point)
    {
        // CFC 830 has no monsterGroups. The legacy map and layout IDs are shared
        // with CFC 16. Only the two reviewed rooms have a matching observed body.
        Require(name == 2137 && (site, basis, body) is (4305689, 1974, 14587) or (4305719, 1975, 14592),
            "wrong phase body");
        var seen = catalog.GetProperty("observedOnlyNames").EnumerateArray().Single(o =>
            o.GetProperty("bnpcNameId").GetInt32() == name && o.GetProperty("bnpcBase").GetInt32() == body);
        Require(Number(seen, "rows") > 0 &&
            Math.Abs(Height(seen.GetProperty("centroid")) - Height(point.GetProperty("position"))) <= 2,
            "phase floor mismatch");
    }

    private static JsonElement Placement(JsonElement catalog, string key, int name, int basis, int body)
    {
        var group = catalog.GetProperty("monsterGroups").EnumerateArray().Single(g => Text(g, "groupKey") == key);
        var placement = group.GetProperty("placement");
        var model = group.GetProperty("model");
        var observed = model.GetProperty("observedBasesForThisName").EnumerateArray().Select(n => n.GetInt32()).ToArray();
        Require(Number(placement, "bnpcNameId") == name && Number(model, "bnpcBase") == basis &&
            observed.All(x => x > 0) && observed.Distinct().Count() == observed.Length &&
            body != 9020 && observed.Contains(body), $"unknown or ambiguous body {key}/{body}");
        return placement;
    }

    internal static Dictionary<long, DutyHpReferences.Entry> Parse(JsonElement area, JsonElement catalog, JsonElement dataset)
    {
        try
        {
            return Validate(area, catalog, dataset);
        }
        catch (Exception ex) when (ex is KeyNotFoundException or InvalidOperationException or FormatException
                                  or OverflowException or JsonException or ArgumentException)
        {
            throw new InvalidDataException($"{Rule}: malformed or ambiguous evidence", ex);
        }
    }

    private static Dictionary<long, DutyHpReferences.Entry> Validate(JsonElement area, JsonElement catalog, JsonElement dataset)
    {
        UniqueKeys(area);
        UniqueKeys(catalog);
        UniqueKeys(dataset);
        int territory = Number(area, "territory"), cfc = Number(area, "cfc");
        int level = Number(area, "level"), sync = Number(area, "sync");
        string bg = Text(area, "bg"), kind = Text(area, "kind");
        var duty = catalog.GetProperty("duty");
        var map = dataset.GetProperty("territory");
        bool phases = territory == 1048;
        Require(Number(map, "territoryType") == territory && Text(map, "bg") == bg &&
            Number(duty, "territoryType") == territory && Text(duty, "bg") == bg &&
            Number(duty, "cfc") == cfc && Text(duty, "dutyClass") == kind &&
            Number(duty, "levelRequired") == level && Number(duty, "levelSync") == sync &&
            level <= sync && sync <= 50 && Number(duty, "totalPlayers") == 4 && Number(duty, "parties") == 1 &&
            (phases ? cfc == 830 && kind == "trial" && bg == "w1d5" : kind == "dungeon" && cfc != 830),
            "map, duty, party or level mismatch");

        var placements = new Dictionary<long, (string Key, JsonElement Point)>();
        var keys = new HashSet<string>(StringComparer.Ordinal);
        foreach (var group in dataset.GetProperty("ambient").EnumerateArray())
        {
            int name = Number(group.GetProperty("bnpcName").GetProperty("id"), "value");
            int basis = Number(group.GetProperty("bnpcBase"), "value");
            string key = FormattableString.Invariant($"{territory}.ambient.{name}.{basis}");
            Require(Text(group, "groupKey") == key && keys.Add(key), "wrong or duplicate ambient identity");
            foreach (var point in group.GetProperty("points").EnumerateArray())
            {
                long id = point.GetProperty("instanceId").GetInt64();
                Require(id > 0 && placements.TryAdd(id, (key, point)), "invalid or duplicate ambient placement");
            }
        }

        var omitted = territory switch
        {
            1042 => DutyCatalog.VigilHeld(),
            1043 => new HashSet<long> { DutyCatalog.CastrumAlternate },
            1044 => DutyCatalog.PraetoriumHeld(),
            _ => new HashSet<long>()
        };
        var result = new Dictionary<long, DutyHpReferences.Entry>();
        var active = new HashSet<string>(StringComparer.Ordinal);
        foreach (var group in area.GetProperty("groups").EnumerateArray())
        {
            int name = Number(group, "name"), basis = Number(group, "base"), body = Number(group, "body");
            string key = FormattableString.Invariant($"{territory}.ambient.{name}.{basis}");
            string method = Text(group, "method"), role = Text(group, "role");
            Require(active.Add(key) && Number(group, "level") == level &&
                method is "layout-peer" or "encounter" or "consensus" or "mapped" or "blend" &&
                (method == "blend" ? !phases && ((territory is 1043 or 1044) == (body != basis)) :
                                    (method == "mapped") == (body != basis)) &&
                (phases ? role == "phase" : role is "normal" or "add" or "mid" ||
                    role == "final" && method == "blend" &&
                    (territory, name, basis, body) is (1043,2118,1438,14542) or (1044,2136,1441,14453)),
                $"duplicate or invalid group {key}");
            Text(group, "source");
            Text(group, "note");
            var entry = new DutyHpReferences.Entry(basis, name, level, Number(group, "hp"),
                FormattableString.Invariant($"{Rule} {method} body={body}"), Estimated: true);
            var source = phases ? default : Placement(catalog, key, name, basis, body);
            var layers = new HashSet<string>(StringComparer.Ordinal);
            foreach (var value in group.GetProperty("instances").EnumerateArray())
            {
                long id = value.GetInt64();
                if (!placements.TryGetValue(id, out var target))
                    throw new InvalidDataException($"{Rule}: unknown placement {id}");
                Require(target.Key == key && Number(target.Point, "level") == level && !omitted.Contains(id) &&
                    result.TryAdd(id, entry), $"wrong, omitted or repeated placement {id}");
                string layer = Text(target.Point, "layer");
                if (method == "blend")
                    Require(role switch {
                        "normal" => !layer.Contains("boss", StringComparison.OrdinalIgnoreCase),
                        "mid" => (territory,name,id) is (1041,1280,3992765) or (1041,1284,4102301) or (1044,2135,4305469),
                        "final" => (territory,id) is (1043,4302710) or (1044,4305650),
                        _ => false
                    }, $"wrong approximate role {id}");
                layers.Add(layer);
                if (phases) Phase(catalog, name, basis, body, id, target.Point);
                else
                {
                    var point = source.GetProperty("points").EnumerateArray().Single(p => p.GetProperty("instanceId").GetInt64() == id);
                    // The catalog records the level interval once per group.
                    // The ambient dataset gives the actual level of each point.
                    var bounds=source.GetProperty("level");
                    Require(bounds.GetArrayLength()==2 && bounds[0].GetInt32()==level && bounds[1].GetInt32()==level &&
                        Text(point, "layer") == layer, $"catalog mismatch {id}");
                }
            }
            var declared = group.GetProperty("layers").EnumerateArray().Select(x => x.GetString() ?? "").ToArray();
            Require(layers.Count > 0 && layers.Count == declared.Length && layers.SetEquals(declared), $"wrong layers {key}");
        }
        Require(result.Count > 0 && (!phases || result.Count == 2), "empty duty or incomplete phase pair");
        return result;
    }
}
