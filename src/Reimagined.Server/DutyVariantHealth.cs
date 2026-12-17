using System.Text.Json;

namespace Reimagined.Server;

// Reproduce the held-out-pack comparison in variant_estimator.py. Only the
// original layout may supply HP. Never use an estimate as another site's donor.
internal static class DutyVariantHealth
{
    private static void Require(bool valid, string reason)
    {
        if (!valid) throw new InvalidDataException("Variant HP: " + reason);
    }

    private static int Positive(JsonElement obj, string key)
    {
        int value = obj.GetProperty(key).GetInt32();
        Require(value > 0, "invalid " + key);
        return value;
    }

    private static void UniqueKeys(JsonElement node)
    {
        if (node.ValueKind == JsonValueKind.Object)
        {
            var keys = new HashSet<string>(StringComparer.Ordinal);
            foreach (var p in node.EnumerateObject())
            {
                Require(keys.Add(p.Name), "duplicate JSON key");
                UniqueKeys(p.Value);
            }
        }
        else if (node.ValueKind == JsonValueKind.Array)
            foreach (var item in node.EnumerateArray()) UniqueKeys(item);
    }

    // Ignore metadata only at its specified path. Preserve all other fields,
    // including new ones, array ordering, number spelling and nested links.
    private enum Scope { Point, Extra, Raw }
    private static bool Same(JsonElement left, JsonElement right, Scope scope = Scope.Raw)
    {
        if (left.ValueKind != right.ValueKind) return false;
        switch (left.ValueKind)
        {
            case JsonValueKind.Object:
                bool Keep(string key) => scope switch
                {
                    Scope.Point => key is not ("position" or "rotationRad" or "sourceRow" or "instanceId"),
                    Scope.Extra => key != "packId",
                    _ => true
                };
                int count = 0;
                foreach (var field in left.EnumerateObject())
                {
                    if (!Keep(field.Name)) continue;
                    count++;
                    var child = scope == Scope.Point && field.NameEquals("x_arr") ? Scope.Extra : Scope.Raw;
                    if (!right.TryGetProperty(field.Name, out var value) || !Same(field.Value, value, child))
                        return false;
                }
                return count == right.EnumerateObject().Count(p => Keep(p.Name));
            case JsonValueKind.Array:
                if (left.GetArrayLength() != right.GetArrayLength()) return false;
                int i = 0;
                foreach (var element in left.EnumerateArray())
                    if (!Same(element, right[i++])) return false;
                return true;
            case JsonValueKind.String:
                return left.GetString() == right.GetString();
            default:
                return left.GetRawText() == right.GetRawText();
        }
    }

    internal static int Validate(JsonElement row, JsonElement dataset, IReadOnlyDictionary<long,int> layout)
    {
        try
        {
            UniqueKeys(row);
            UniqueKeys(dataset.GetProperty("ambient"));
            UniqueKeys(dataset.GetProperty("territory"));
            Require(dataset.EnumerateObject().Count(k => k.NameEquals("territory") || k.NameEquals("ambient")) == 2,
                "duplicate dataset section");
            Require(Positive(row, "territory") == Positive(dataset.GetProperty("territory"), "territoryType"),
                "territory mismatch");
            int baseId = Positive(row, "base"), name = Positive(row, "name");
            int level = Positive(row, "level"), hp = Positive(row, "hp");
            long target = row.GetProperty("instance").GetInt64();
            Require(target > 0 && !layout.ContainsKey(target), "invalid target or existing layout HP");
            var declared = new HashSet<long>();
            foreach (var id in row.GetProperty("donorInstances").EnumerateArray())
            {
                long donor = id.GetInt64();
                Require(donor > 0 && donor != target && declared.Add(donor), "invalid or duplicate donor");
            }

            var sites = new HashSet<long>();
            var peers = new Dictionary<long, (JsonElement Point, string Pack)>();
            foreach (var group in dataset.GetProperty("ambient").EnumerateArray())
            {
                int b = Positive(group.GetProperty("bnpcBase"), "value");
                int n = Positive(group.GetProperty("bnpcName").GetProperty("id"), "value");
                foreach (var point in group.GetProperty("points").EnumerateArray())
                {
                    long id = point.GetProperty("instanceId").GetInt64();
                    Require(id > 0 && sites.Add(id), "invalid or duplicate placement");
                    int lv = Positive(point, "level");
                    if (b != baseId || n != name || lv != level) continue;
                    var pack = point.GetProperty("x_arr").GetProperty("packId").GetString();
                    Require(!string.IsNullOrWhiteSpace(pack) && pack == pack.Trim(), "invalid pack");
                    peers.Add(id, (point, pack!));
                    if (id != target) continue;
                    var observations = group.GetProperty("hp").GetProperty("value");
                    if (observations.ValueKind != JsonValueKind.Null)
                        foreach (var sample in observations.EnumerateArray())
                            Require(Positive(sample, "level") != level, "target already observed");
                }
            }
            Require(peers.TryGetValue(target, out var subject), "missing target or identity mismatch");
            var packs = new HashSet<string>(StringComparer.Ordinal);
            var donors = new HashSet<long>();
            foreach (var (site, value) in layout)
            {
                Require(sites.Remove(site) && value > 0, "unmatched, duplicate or invalid layout HP");
                if (!peers.TryGetValue(site, out var peer) || peer.Pack == subject.Pack ||
                    !Same(subject.Point, peer.Point, Scope.Point)) continue;
                Require(value == hp, "conflicting variant HP");
                packs.Add(peer.Pack);
                donors.Add(site);
            }
            Require(packs.Count >= 3 && donors.SetEquals(declared), "insufficient packs or donor mismatch");
            return hp;
        }
        catch (Exception ex) when (ex is KeyNotFoundException or InvalidOperationException or FormatException
                                   or JsonException or OverflowException)
        {
            throw new InvalidDataException("Variant HP: malformed evidence", ex);
        }
    }
}
