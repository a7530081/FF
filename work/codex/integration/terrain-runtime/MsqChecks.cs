using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Server;

internal static class MsqChecks
{
    // A table, counter or model can make an issuer's origin unsuitable for the
    // player. Never move the issuer. Probe actual ground inside interaction range.
    internal static Vector3? Near(TerritoryCollision collision, Vector3 p, Func<Vector3,bool> safe)
    {
        foreach (var radius in new[] {0f,1f,2f,3f})
        for (var n=0; n<(radius==0 ? 1:12); n++)
        {
            var theta=n*MathF.PI/6;
            var near=p+new Vector3(radius*MathF.Cos(theta),0,radius*MathF.Sin(theta));
            if (FieldTerritory.Stand(collision,near) is {} foot && safe(foot) &&
                Vector3.DistanceSquared(p,foot)<=16) return foot;
        }
        return null;
    }

    internal static void Complete(string root,string session,JsonArray input,bool review)
    {
        var rows=input.OfType<JsonObject>().ToArray();
        var packs=rows.Where(row=>(string?)row["cache"]!="peer").ToArray();
        var peers=rows.Where(row=>(string?)row["cache"]=="peer" && row["exits"]!.AsArray().Count!=0)
            .Select(row=>new{territoryId=(int)row["territoryId"]!,exits=row["exits"]}).ToArray();
        var actual=JsonSerializer.Serialize(new{schema=1,packs,peers},new JsonSerializerOptions{WriteIndented=true})
            .Replace("\r\n","\n",StringComparison.Ordinal)+"\n";
        const string name="msq-packs.json";
        File.WriteAllText(Path.Combine(session,name),actual);
        var positions=JsonNode.Parse(File.ReadAllBytes(Path.Combine(session,"locations.json")))!.AsArray()
            .OfType<JsonObject>().ToArray();
        var bad=positions.Where(p=>!(bool)p["good"]!).Select(p=>(int)p["site"]!["quest"]!).ToArray();
        var missing=packs.Where(r=>r["pops"]!.AsArray().Count==0).Select(r=>(int)r["territoryId"]!).ToArray();
        Console.WriteLine($"MSQ {packs.Length} packs, {packs.Sum(r=>r["pops"]!.AsArray().Count)} arrivals, "+
                          $"{positions.Length-bad.Length}/{positions.Length} grounded assignments, "+
                          $"{rows.Sum(r=>r["exits"]!.AsArray().Count)} directed links, {peers.Length} peers.");
        if (packs.Length!=51 || packs.Count(r=>(string?)r["cache"]=="existing")!=7 ||
            positions.Length!=333 || positions.Select(p=>((int)p["site"]!["quest"]!, (int?)p["site"]!["seq"]??0)).Distinct().Count()!=333 ||
            // Ruby Sea 68023 is a submerged handoff. It is deliberately not certified as walkable.
            !bad.SequenceEqual(new[]{68023}) || missing.Length>0)
            throw new InvalidDataException($"Ungrounded issuers [{string.Join(",",bad)}], no arrivals [{string.Join(",",missing)}]");
        if (review) return;
        var pinned=File.ReadAllText(Path.Combine(root,"work/codex/integration/terrain-runtime",name));
        if (actual!=pinned.Replace("\r\n","\n",StringComparison.Ordinal)) throw new InvalidDataException("MSQ pack index drift");
        Verify(root,packs,rows);
    }

    private static void Verify(string root,JsonObject[] packs,JsonObject[] rows)
    {
        TerritoryCatalog Load(bool expansion,bool batch)
        {
            Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN",expansion ? "1":null);
            Environment.SetEnvironmentVariable("OF_MSQ_BATCH",batch ? "1":null);
            return TerritoryCatalog.Load(root,false);
        }
        var baseline=Load(false,false);
        var msq=Load(false,true);
        var expansion=Load(true,false);
        var active=Load(true,true);
        if (!baseline.AllMaps.Select(x=>x.TerritoryId).Order().SequenceEqual(msq.AllMaps.Select(x=>x.TerritoryId).Order()))
            throw new InvalidDataException("One flag exposed terrain");
        foreach (var row in packs)
        {
            var id=(int)row["territoryId"]!;
            var map=active.Map(id) ?? throw new InvalidDataException($"Missing {id}: {string.Join(",",active.Issues.TakeLast(5))}");
            if (expansion.Map(id)!=null || map.Kind!=(string)row["kind"]! || map.BgName!=(string)row["bgName"]!
                || !map.Pops.Keys.Order().SequenceEqual(row["pops"]!.AsArray().Select(x=>(long)x!).Order()))
                throw new InvalidDataException($"Mismatched public map {id}");
        }
        var links=0;
        foreach (var row in rows)
        {
            var id=(int)row["territoryId"]!;
            var map=active.Map(id)!;
            foreach (var edge in row["exits"]!.AsArray().OfType<JsonObject>())
            {
                var exit=map.Exits.Single(x=>x.InstanceId==(long)edge["exit"]!);
                var dest=active.Map(exit.DestinationTerritoryId)!;
                if (!dest.Pops.ContainsKey((long)edge["pop"]!) || !dest.Exits.Any(x=>
                    x.InstanceId==(long)edge["symmetricExit"]! && x.DestinationTerritoryId==id &&
                    x.DestinationPopId==exit.ReturnPopId && x.ReturnPopId==exit.DestinationPopId))
                    throw new InvalidDataException("One-way exit");
                links++;
            }
        }
        foreach (var id in new[]{403,898,1050,1070,1097,1200,1201,1242})
            if (active.Map(id)!=null) throw new InvalidDataException("Duty alias exposed");
        if (active.AllMaps.Count()!=expansion.AllMaps.Count()+51) throw new InvalidDataException("Host count");
        _=active.Map(180)!.Collision;
        _=active.Map(1191)!.Collision;
        if (active.CollisionsLoaded!=2) throw new InvalidDataException("Eager load detected");
        Console.WriteLine($"PASS production catalog: baseline {baseline.AllMaps.Count()}, expansion {expansion.AllMaps.Count()}, "+
                          $"combined {active.AllMaps.Count()}, {links} directed exits, old and large pack lazy loads");
    }
}
