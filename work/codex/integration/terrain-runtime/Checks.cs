using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Server;

var root = args[0];
var session = args[1];
bool batch = args.Length==3 && args[2] is "--msq" or "--review";
var oldBatch = Environment.GetEnvironmentVariable("OF_MSQ_BATCH");
const string cache = "work/codex/cache/territories";
var inputs = Path.Combine(session,"inputs.json");
var original=Environment.GetEnvironmentVariable("OF_EXPANSION_TERRAIN");
try
{
    Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN",null);
    Environment.SetEnvironmentVariable("OF_MSQ_BATCH",null);
    Probe();
    if (batch) return 0;
    Verify();
    VerifyRuntime();
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine($"Terrain check refused: {error.GetType().Name} {error.Message}");
    return 1;
}
finally
{
    Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN",original);
    Environment.SetEnvironmentVariable("OF_MSQ_BATCH",oldBatch);
}

void Probe()
{
    var rows = JsonNode.Parse(File.ReadAllBytes(inputs))!.AsArray();
    var locations = new List<object>();
    foreach (var row in rows) TestOne(row!.AsObject());
    var paired = rows.OfType<JsonObject>().SelectMany(x => x["exits"]!.AsArray().OfType<JsonObject>()
        .Select(e => (Id:(int)x["territoryId"]!, Exit:(int)e["exit"]!))).ToHashSet();
    foreach (var row in rows.OfType<JsonObject>())
    {
        var exits = row["exits"]!.AsArray();
        foreach (var e in exits.OfType<JsonObject>().ToArray())
            if (!paired.Contains(((int)e["destination"]!,(int)e["symmetricExit"]!))) exits.Remove(e);
    }
    var options = new JsonSerializerOptions { WriteIndented = true };
    File.WriteAllText(Path.Combine(session,"locations.json"), JsonSerializer.Serialize(locations, options));
    if (batch)
    {
        MsqChecks.Complete(root,session,rows,args[2]=="--review");
        return;
    }
    var approved = rows.Where(r => (string?)r!["kind"]=="instance"
        ? r["sites"]!.AsArray().Count==1 : r["pops"]!.AsArray().Count>0).ToArray();
    Console.WriteLine($"Eligible {approved.Length}/{rows.Count} packs, {approved.Sum(r=>r!["exits"]!.AsArray().Count)} directed exits");
    File.WriteAllText(Path.Combine(session,"packs.json"), JsonSerializer.Serialize(new {schema=1,packs=approved}, options).Replace("\r\n","\n")+"\n");

    void TestOne(JsonObject row)
    {
        var id=(int)row["territoryId"]!;
        var bg=(string)row["bgName"]!;
        var kind=(string)row["kind"]!;
        var basePath = batch ? Path.Combine(root,(string)row["folder"]!) : Path.Combine(root,cache,bg);
        if (batch) row.Remove("folder");
        var collision=TerritoryCollision.Load(Path.Combine(basePath,"collision/collision.rcol"), bg);
        var map=TerritoryCatalog.ReadMap(id,null,Path.Combine(basePath,"scene/markers.json"),collision);
        if (map.BgName!=bg || map.BgPath!=(string)row["bgPath"]!) throw new InvalidDataException(bg);
        var pops = row["pops"]!.AsArray();
        bool Safe(Vector3 p) => !map.Exits.Any(e=>e.Contains(p+Vector3.UnitY*.9f));
        foreach (var node in pops.ToArray())
        {
            var p=map.Pops[(long)node!].Position;
            if (FieldTerritory.Stand(collision,p) is not {} pos || !Safe(pos) ||
                Vector3.DistanceSquared(p,pos)>4 || pos.X!=p.X || pos.Z!=p.Z)
                pops.Remove(node);
        }
        var allowed=pops.Select(x=>(long)x!).ToHashSet();
        var triggers = row["triggers"]!.AsArray().Select(x=>(long)x!).ToHashSet();
        var exits = row["exits"]!.AsArray();
        foreach (var node in exits.OfType<JsonObject>().ToArray())
        {
            long exit=(long)node["exit"]!, back=(long)node["returnPop"]!;
            var e=map.Exits.SingleOrDefault(x=>x.InstanceId==exit);
            // Tall trigger boxes can be centered hundreds of metres above the actual crossing.
            // Search at the paired return's elevation, then inside the true horizontal footprint.
            Vector3? ground = null;
            if (e!=null && map.Pops.TryGetValue(back,out var pairedPop))
            {
                foreach (var x in new[]{0f,.45f,-.45f,.85f,-.85f})
                foreach (var z in new[]{0f,.45f,-.45f,.85f,-.85f})
                {
                    var near = Vector3.Transform(new(x,0,z),e.Matrix);
                    near.Y = pairedPop.Position.Y;
                    if (ground==null && FieldTerritory.Stand(collision,near,12,12) is {} p &&
                        e.Contains(p+Vector3.UnitY*.9f)) ground=p;
                }
            }
            if (!triggers.Contains(exit) || !allowed.Contains(back) || e==null ||
                e.DestinationTerritoryId!=(int)node["destination"]! || e.DestinationPopId!=(long)node["pop"]! ||
                e.ReturnPopId!=back || ground is not {} floor ||
                !e.Contains(floor+Vector3.UnitY*.9f))
            {
                Console.WriteLine($"Blocked {id}/{exit} trigger={triggers.Contains(exit)} pop={allowed.Contains(back)} floor={ground}");
                exits.Remove(node);
            }
        }
        row.Remove("triggers");
        var all=row["sites"]!.AsArray();
        var count=all.Count;
        var chosen = new SortedSet<int>();
        foreach (var site in all.OfType<JsonObject>().ToArray())
        {
            var xyz=site["xyz"]!.AsArray().Select(x=>(float)x!).ToArray();
            var p=new Vector3(xyz[0],xyz[1],xyz[2]);
            var feet=batch ? MsqChecks.Near(collision,p,Safe) : FieldTerritory.Stand(collision,p);
            var good=(bool)site["match"]! && feet is {} at && Safe(at) &&
                Vector3.Distance(p,at) <= (kind=="instance" ? 2 : 4);
            if (good) chosen.Add((int)site["id"]!);
            locations.Add(new { id, site, good, feet=feet is {} f ? new[]{f.X,f.Y,f.Z} : null });
        }
        row["sites"]=JsonSerializer.SerializeToNode(chosen);
        Console.WriteLine($"{id} {kind} {pops.Count} safe pops, {exits.Count} one-side checks, {row["sites"]!.AsArray().Count}/{count} unique approved sites");
    }
}

void Verify()
{
    // Only this in-process checker sees this tiny synthetic index. The live
    // served-index, conversion tree, player state and production entrypoint are not used.
    var pinned=File.ReadAllText(Path.Combine(root,"work/codex/integration/terrain-runtime/packs.json"));
    var actual=File.ReadAllText(Path.Combine(session,"packs.json"));
    if (pinned.Replace("\r\n","\n")!=actual.Replace("\r\n","\n")) throw new InvalidDataException("Reviewed candidate catalog changed.");
    var rows=JsonNode.Parse(actual)!["packs"]!.AsArray().OfType<JsonObject>().ToArray();
    var byId=rows.ToDictionary(r=>(int)r["territoryId"]!);
    if (byId.Count!=27 || rows.Count(r=>(string?)r["kind"]=="instance")!=7 ||
        rows.Sum(r=>r["sites"]!.AsArray().Count)!=98) throw new InvalidDataException("Coverage");
    var positions=JsonNode.Parse(File.ReadAllBytes(Path.Combine(session,"locations.json")))!.
        AsArray().OfType<JsonObject>().ToArray();
    if (positions.Length!=101 || !positions.All(p=>(bool)p["good"]!) ||
        positions.Any(p=>!byId[(int)p["id"]!]["sites"]!.AsArray().Any(s=>(long)s! == (long)p["site"]!["id"]!)))
        throw new InvalidDataException("Not every interaction marker has safe ground");
    Console.WriteLine("PASS 101 grounded site assignments at 98 unique positions");
    foreach (var row in rows)
    {
        var id=(int)row["territoryId"]!;
        var exits=row["exits"]!.AsArray();
        var privateMap=(string?)row["kind"]=="instance";
        if (privateMap!=(row["cfc"]!=null) || privateMap && exits.Count!=0)
            throw new InvalidDataException("Instance exposed");
        foreach(var exit in exits.OfType<JsonObject>())
        {
            var other=byId[(int)exit["destination"]!];
            if ((string?)other["kind"]=="instance" || !other["pops"]!.AsArray().Any(x=>(int)x! == (int)exit["pop"]!) ||
                !other["exits"]!.AsArray().OfType<JsonObject>().Any(back =>
                    (int)back["exit"]! == (int)exit["symmetricExit"]! && (int)back["destination"]! == id &&
                    (int)back["pop"]! == (int)exit["returnPop"]! && (int)back["returnPop"]! == (int)exit["pop"]!))
                throw new InvalidDataException("Unpaired exit");
        }
    }
    var smoke=Path.Combine(session,"fixture");
    var index=new Dictionary<string, object>();
    foreach (var id in new[]{144,388,426})
    {
        var row=byId[id];
        var bg=(string)row["bgName"]!;
        var src=Path.Combine(root,cache,bg);
        var dest=Path.Combine(smoke,"state/conversion-cache/territories",bg);
        Directory.CreateDirectory(Path.Combine(dest,"scene"));
        Directory.CreateDirectory(Path.Combine(dest,"collision"));
        var scene=JsonNode.Parse(File.ReadAllBytes(Path.Combine(src,"scene/markers.json")))!;
        var pops=scene["markers"]!["popRanges"]!.AsArray();
        var ok=row["pops"]!.AsArray().Select(p=>(int)p!).ToHashSet();
        foreach (var p in pops.OfType<JsonObject>().ToArray())
            if (!ok.Contains((int)p["InstanceId"]!)) pops.Remove(p);
        File.WriteAllText(Path.Combine(dest,"scene/markers.json"),scene.ToJsonString());
        File.Copy(Path.Combine(src,"collision/collision.rcol"),Path.Combine(dest,"collision/collision.rcol"));
        if (id!=426) index[bg]=new { territoryId=id, served="indoor", placeName=(string)row["placeName"]! };
    }
    Directory.CreateDirectory(Path.Combine(smoke,"data/territories"));
    File.WriteAllText(Path.Combine(smoke,TerritoryCatalog.ServedIndexPath), JsonSerializer.Serialize(new{territories=index}));
    var catalog=TerritoryCatalog.Load(smoke,false);
    if (catalog.Maps.Count!=2 || catalog.FieldMaps.Count!=0 || catalog.Map(426)!=null ||
        !catalog.RegisterInstance(426,"z1e9","test") || catalog.Map(426) is not {Kind:"instance", Exits.Count:0} ||
        catalog.RegisterInstance(144,"w1eb","test"))
        throw new InvalidDataException("Unexpected map classification");
    foreach (var (zone,marker) in new[]{(144,5649379),(144,5448873),(388,5448900)})
    {
        var map=catalog.Maps[zone];
        var point=map.Pops[marker];
        if (FieldTerritory.Stand(map.Collision,point.Position) is not {} feet ||
            Vector3.Distance(feet,point.Position)>2 || map.Exits.Any(e=>e.Contains(feet+Vector3.UnitY*.9f)))
            throw new InvalidDataException("Landing");
    }
    Console.WriteLine("PASS 27 reviewed map packs, 7 isolated duties, reciprocal exits, two arcade maps and private instance fixture");
}

// Exercise the actual runtime loader, not a standalone parser or mock host.
void VerifyRuntime()
{
    var approved=JsonNode.Parse(File.ReadAllBytes(Path.Combine(session,"packs.json")))!["packs"]!
        .AsArray().OfType<JsonObject>().ToDictionary(r=>(int)r["territoryId"]!);
    var baseline=TerritoryCatalog.Load(root,false);
    if (approved.Keys.Any(id=>baseline.Map(id)!=null))
        throw new InvalidDataException("A candidate became part of the default catalog");
    Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN","1");
    var active=TerritoryCatalog.Load(root,false);
    foreach (var (id,row) in approved)
    {
        var bg=(string)row["bgName"]!;
        var kind=(string)row["kind"]!;
        if (kind=="instance")
        {
            if (active.Map(id)!=null || active.Collision(bg)!=null || active.RegisterInstance(id,"w1eb","wrong") ||
                active.RegisterInstance(999999,bg,"wrong") ||
                !active.RegisterInstance(id,bg,"checked") || !active.RegisterInstance(id,bg,"repeat") ||
                active.RegisterInstance(id,"invalid","reject") || !active.FieldMaps.ContainsKey(id))
                throw new InvalidDataException($"Private registration {id}");
        }
        else if (active.RegisterInstance(id,bg,"wrong") || active.RegisterInstance(999999,bg,"wrong") ||
                 active.FieldMaps.ContainsKey(id)!=(kind=="field"))
            throw new InvalidDataException($"Public classification {id}");
        var map=active.Map(id) ?? throw new InvalidDataException($"Missing {id}: "+
            string.Join(", ",active.Issues.Where(s=>s.StartsWith($"{id} ") || s.StartsWith("Expansion"))));
        if (map.Kind!=kind || map.BgName!=bg || map.CollisionLoaded ||
            !map.Pops.Keys.Order().SequenceEqual(row["pops"]!.AsArray().Select(x=>(long)x!).Order()) ||
            !map.Exits.Select(e=>e.InstanceId).Order().SequenceEqual(row["exits"]!.AsArray().Select(x=>(long)x!["exit"]!).Order()))
            throw new InvalidDataException($"Mismatch {id}");
    }
    if (active.AllMaps.Count()!=baseline.AllMaps.Count()+approved.Count ||
        !baseline.AllMaps.All(m=>active.Map(m.TerritoryId)?.BgName==m.BgName))
        throw new InvalidDataException("Default catalog changed");
    foreach (var (id,pop) in new[]{(144,5649379),(144,5448873),(388,5448900)})
    {
        var map=active.Maps[id];
        var point=map.Pops[pop].Position;
        if (FieldTerritory.Stand(map.Collision,point) is not {} feet || Vector3.Distance(point,feet)>2 ||
            map.Exits.Any(e=>e.Contains(feet+Vector3.UnitY*.9f))) throw new InvalidDataException($"Landing {id}@{pop}");
    }
    _=active.FieldMaps[426].Collision;
    if (active.CollisionsLoaded!=3) throw new InvalidDataException("Lazy loading");
    Console.WriteLine($"PASS actual loader {baseline.AllMaps.Count()} original maps, 20 additional public, "+
        $"7 private, 3 lazy loads, catalog {active.FieldLoadTime.TotalMilliseconds:F0} ms");
    VerifyPartialCache();
}

void VerifyPartialCache()
{
    // Only files created in this invocation's new fixture are ever corrupted.
    var fake=Path.Combine(session,"partial");
    var index=Path.Combine(fake,TerritoryCatalog.ExpansionIndex);
    Directory.CreateDirectory(Path.GetDirectoryName(index)!);
    Directory.CreateDirectory(Path.Combine(fake,"data/territories"));
    File.WriteAllText(Path.Combine(fake,TerritoryCatalog.ServedIndexPath),"{\"territories\":{}}");
    var text=File.ReadAllText(Path.Combine(root,TerritoryCatalog.ExpansionIndex)).Replace("\r\n","\n");
    File.WriteAllText(index,text.Replace("\n","\r\n"));
    foreach (var bg in new[]{"w1eb","w1ed","z1e9","g3t1"})
    {
        var src=Path.Combine(root,cache,bg);
        var dest=Path.Combine(fake,cache,bg);
        Directory.CreateDirectory(Path.Combine(dest,"scene"));
        Directory.CreateDirectory(Path.Combine(dest,"collision"));
        foreach (var relative in new[]{"scene/markers.json","collision/collision.rcol"})
            File.Copy(Path.Combine(src,relative), Path.Combine(dest,relative));
    }
    void Damage(string relative)
    {
        using var f=File.Open(Path.Combine(fake,cache,relative),FileMode.Open,FileAccess.ReadWrite,FileShare.None);
        var b=f.ReadByte();
        f.Position=0;
        f.WriteByte((byte)(b^1));
    }
    Damage("w1ed/scene/markers.json");
    Damage("z1e9/collision/collision.rcol");
    var partial=TerritoryCatalog.Load(fake,false);
    if (partial.AllMaps.Count()!=2 || partial.Map(144)==null || partial.Map(635) is not {Exits.Count:0} ||
        partial.RegisterInstance(426,"z1e9",null) ||
        partial.RegisterInstance(388,"w1ed",null) || partial.RegisterInstance(999999,"w1ed",null) ||
        !partial.Issues.Any(s=>s.StartsWith("388 w1ed: disabled terrain")) ||
        !partial.Issues.Any(s=>s.StartsWith("426 z1e9: disabled terrain")))
        throw new InvalidDataException("Damaged pack was not isolated");
    Damage("w1eb/collision/collision.rcol");
    try
    {
        _=partial.Maps[144].Collision;
        throw new InvalidOperationException("Loaded stale collision");
    }
    catch (InvalidDataException) { }
    File.AppendAllText(index," ");
    var invalid=TerritoryCatalog.Load(fake,false);
    if (invalid.AllMaps.Any() || !invalid.Issues.Any(s=>s.StartsWith("Expansion terrain index refused")))
        throw new InvalidDataException("Tampered catalog");
    Console.WriteLine("PASS independent pack isolation, missing peers remove exits, CRLF, corrupt/stale checks");
}
