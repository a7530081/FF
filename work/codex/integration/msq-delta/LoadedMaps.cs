using System.Diagnostics;
using System.Text.Json;

internal static partial class Probe
{
    sealed record MapStamp(string Bg,string Kind,string Digest);

    // Only hash the small declarations here. They include collision and marker
    // digests for the expansion packs. A reciprocal exit can change separately.
    // Neither the preview nor these stamps ever certify a loaded map.
    static Dictionary<int,MapStamp>? MapSources()
    {
        try
        {
            var declared=new Dictionary<int,MapStamp>();
            var indexes=TerrainIndexes();
            using var main=JsonDocument.Parse(CanonicalBytes(indexes[0]));
            foreach(var row in main.RootElement.GetProperty("territories").EnumerateObject())
            {
                if(row.Value.GetProperty("served").GetString() is not {} kind) continue;
                declared.Add(row.Value.GetProperty("territoryId").GetInt32(),
                    new(row.Name,kind,Hash(JsonSerializer.SerializeToUtf8Bytes(row.Value))));
            }
            foreach(var index in indexes.Skip(1))
            {
                using var doc=JsonDocument.Parse(CanonicalBytes(index));
                var root=doc.RootElement;
                if(root.GetProperty("schema").GetInt32()!=1) return null;
                foreach(var row in root.GetProperty("packs").EnumerateArray())
                {
                    var kind=row.GetProperty("kind").GetString();
                    if(kind=="instance") continue;
                    if(kind==null || row.GetProperty("bgName").GetString() is not {} bg) return null;
                    declared.Add(row.GetProperty("territoryId").GetInt32(),
                        new(bg,kind,Hash(JsonSerializer.SerializeToUtf8Bytes(row))));
                }
                if(root.TryGetProperty("peers",out var peers))
                    foreach(var peer in peers.EnumerateArray())
                    {
                        int zone=peer.GetProperty("territoryId").GetInt32();
                        var source=declared[zone];
                        declared[zone]=source with {Digest=Hash(JsonSerializer.SerializeToUtf8Bytes(new {source.Digest,peer}))};
                    }
            }
            return declared;
        }
        catch(Exception ex) when(ex is IOException or JsonException or KeyNotFoundException or ArgumentException or
            InvalidOperationException or FormatException or InvalidDataException or UnauthorizedAccessException or OverflowException)
        { return null; }
    }

    static int[] MapEdits(Dictionary<int,MapStamp>? prior,Dictionary<int,MapStamp>? current) =>
        prior==null || current==null ? [] : current.Where(p=>prior.TryGetValue(p.Key,out var old) && p.Value!=old)
            .Select(p=>p.Key).Order().ToArray();

    static bool SameSources(Dictionary<int,MapStamp>? left,Dictionary<int,MapStamp>? right) =>
        left==null ? right==null : right!=null && left.Count==right.Count &&
            left.All(p=>right.GetValueOrDefault(p.Key)==p.Value);

    sealed partial class Session
    {
        // A host has also registered private arenas and temporary towns since
        // TerritoryCatalog.Load. Only an exact match can skip the second scan.
        public int[]? LoadedMaps(int[] previous,Dictionary<int,MapStamp>? sources)
        {
            if(sources==null || !previous.SequenceEqual(sources.Keys.Order())) return null;
            var unseen=sources.Keys.ToHashSet();
            foreach(var map in world.AllMaps)
            {
                if(sources.TryGetValue(map.TerritoryId,out var source))
                {
                    if(source.Bg!=map.BgName || source.Kind!=map.Kind || !unseen.Remove(map.TerritoryId)) return null;
                }
                else if(map.Kind is not ("instance" or "opening" or "mist-ferry") &&
                    (map.TerritoryId,map.BgName,map.Kind) is not
                    ((331,"r1fa","town") or (335,"l1f1","town") or (1053,"w1d5","town")))
                    return null;
            }
            return unseen.Count==0 ? previous : null;
        }
    }

    // One-time parity check when the catalog loader or the special rooms change.
    // There is no MSQ fixture, progression, combat or wait in this mode.
    static int CompareMaps(string stage)
    {
        using var session=new Session();
        var timer=Stopwatch.StartNew();
        var expected=Served();
        long standalone=timer.ElapsedMilliseconds;
        timer.Restart();
        var sources=MapSources() ?? throw new InvalidDataException("missing terrain declarations");
        var actual=session.LoadedMaps(expected,sources);
        long shared=timer.ElapsedMilliseconds;
        Require(actual!=null && actual.SequenceEqual(expected) && expected.Length>1,"loaded terrain set differs");
        Require(session.LoadedMaps(expected[1..],sources)==null &&
            session.LoadedMaps([..expected,int.MaxValue],sources)==null,"terrain set change was hidden");
        var changed=new Dictionary<int,MapStamp>(sources);
        int id=expected[0];
        changed[id]=changed[id] with {Digest=new string('0',64)};
        Require(MapEdits(sources,changed).SequenceEqual([id]) && !SameSources(sources,changed) &&
            SameSources(sources,MapSources()) && MapEdits(sources,sources).Length==0,"terrain input tracking");
        changed[id]=changed[id] with {Bg="wrong"};
        Require(session.LoadedMaps(expected,changed)==null,"wrong pack identity reused");
        CheckModules(stage);
        var result=new {mode="map-parity",stage,release,profileHash,modules,verified=expected.Length,
            standaloneMs=standalone,reusedMs=shared,questsExecuted=0,liveClient=false};
        WriteNew("map-parity.json",result);
        Progress.WriteLine(JsonSerializer.Serialize(new {result.mode,stage,release,result.verified,standalone,shared}));
        return 0;
    }
}
