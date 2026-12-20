using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Combat;

namespace Reimagined.Server;

/// <summary>Opt-in open-world observations. One small index per host, one pinned
/// dataset per visited field. These are not layout or quest-trigger identities.</summary>
public sealed class ExpansionFieldIndex
{
    private const string Digest = "dc0420ebd6e711662a68442d9ab25ac7d9ed50db93bf078805ad6cabe25c0437";
    private readonly Dictionary<int,(string Path,string Hash,HashSet<(int,int)> Pairs)> zones = new();
    private readonly Dictionary<(int Zone,int BaseId,int NameId,int Level),MonsterSkillTable.AmbientKit> actions = new();
    private readonly HashSet<int> passive = [], hearing = [];

    private ExpansionFieldIndex() { }

    private static string? Relative(int zone) => zone switch
    {
        >=397 and <=402 => $"e27-xter-hw/spawns/{zone}.json",
        612 or 613 or 614 or 620 or 621 or 622 => $"spawns-sb/{zone}.ambient.json",
        >=813 and <=818 => $"spawns-shb/{zone}.json",
        >=956 and <=961 => $"ew-territories/spawns-ew/{zone}.json",
        >=1187 and <=1192 => $"spawns-dt/{zone}.json",
        _ => null
    };

    private static JsonDocument Checked(string path, string digest)
    {
        var info = new FileInfo(path);
        if (!info.Exists || info.Length is <= 0 or > 2_000_000 || info.LinkTarget != null)
            throw new InvalidOperationException("missing or invalid field input");
        var bytes = File.ReadAllBytes(path);
        if (bytes.AsSpan().Contains((byte)'\r'))
            bytes = Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(bytes).Replace("\r\n","\n"));
        if (!Convert.ToHexString(SHA256.HashData(bytes)).Equals(digest,StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("field input changed");
        return JsonDocument.Parse(bytes);
    }

    internal static ExpansionFieldIndex? Open(string project)
    {
        try
        {
            var dir = Path.Combine(project,"data/original-client");
            using var doc = Checked(Path.Combine(dir,"ambient-expansion.json"),Digest);
            var root = doc.RootElement;
            if (root.GetProperty("version").GetInt32()!=1) return null;
            var index = new ExpansionFieldIndex();
            var sources = root.GetProperty("sources");
            foreach (var zone in root.GetProperty("zones").EnumerateObject())
            {
                var id = int.Parse(zone.Name,System.Globalization.CultureInfo.InvariantCulture);
                if (Relative(id) is not {} path) return null;
                var allowed = zone.Value.EnumerateArray().Select(pair=>(pair[0].GetInt32(),pair[1].GetInt32())).ToHashSet();
                index.zones.Add(id,(Path.Combine(dir,path),sources.GetProperty(zone.Name).GetString()!,allowed));
            }
            var rules = root.GetProperty("senses");
            index.passive.UnionWith(rules.GetProperty("passive").EnumerateArray().Select(v=>v.GetInt32()));
            index.hearing.UnionWith(rules.GetProperty("hearing").EnumerateArray().Select(v=>v.GetInt32()));
            foreach (var group in root.GetProperty("actions").EnumerateArray())
            {
                int zone = group.GetProperty("zone").GetInt32(), level = group.GetProperty("level").GetInt32();
                int baseId = group.GetProperty("baseId").GetInt32(), nameId = group.GetProperty("nameId").GetInt32();
                if (level is < 1 or > 100 || !index.zones.ContainsKey(zone) || !index.Allows(zone,baseId,nameId))
                    return null;
                var kit = MonsterSkillTable.ReadAmbient(nameId, group.GetProperty("actions"));
                if (!index.actions.TryAdd((zone,baseId,nameId,level),kit)) return null;
            }
            return index;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidOperationException or JsonException)
        {
            Console.WriteLine($"AMBIENT expansion index unavailable ({e.GetType().Name})");
            return null;
        }
    }

    internal string? Source(TerritoryMap map) =>
        map.Kind=="field" && zones.TryGetValue(map.TerritoryId,out var z) ? z.Path : null;

    internal JsonDocument? Read(TerritoryMap map, string path)
    {
        if (Source(map)!=path) return null;
        var document = Checked(path,zones[map.TerritoryId].Hash);
        if (document.RootElement.GetProperty("territory").GetProperty("bg").GetString()==map.BgName)
            return document;
        document.Dispose();
        return null;
    }

    internal bool Allows(int zone,int baseId,int nameId) =>
        (zone,baseId,nameId)!=(397,4803,3471) && zones[zone].Pairs.Contains((baseId,nameId));

    internal IReadOnlyList<EnemyAttackDefinition>? Attacks(int zone,int baseId,int nameId,int level,bool fieldRange)
    {
        if (!actions.TryGetValue((zone,baseId,nameId,level),out var kit)) return null;
        return fieldRange ? kit.Ranged : kit.Standard;
    }

    // The observation tools recorded passive placeholders for every group.
    // Retain consistent nonvisual families, otherwise estimate a 14 m cone.
    internal string Sense(int baseId) =>
        passive.Contains(baseId) ? "passive" : hearing.Contains(baseId) ? "hearing" : "vision";

    // A moving creature may be observed more than once. Resolve overlapping
    // homes only after grounding, ordered by stable 64-bit observation ID.
    internal static void Merge(List<FieldSpawn> existing, List<FieldSpawn> sites, List<string> issues)
    {
        int before = existing.Count;
        foreach (var site in sites.OrderBy(s=>s.InstanceId))
        {
            bool duplicate = false;
            foreach (var prev in existing)
            {
                var diff = prev.Home-site.Home;
                if (Math.Abs(diff.Y)>2) continue;
                var radiusSq = prev.BNpcBaseId==site.BNpcBaseId && prev.BNpcNameId==site.BNpcNameId ? 36 : 9;
                if (diff.X*diff.X+diff.Z*diff.Z<radiusSq) { duplicate=true; break; }
            }
            if (!duplicate) existing.Add(site);
        }
        var removed = before + sites.Count - existing.Count;
        if (removed>0) issues.Add($"ambient: suppressed {removed} overlapping observations");
    }
}
