using System.Text.Json;
using System.Text.RegularExpressions;

internal static partial class Probe
{
    sealed record Selection(int Id,string[] Reasons);
    sealed record DeltaOutcome(int Id, SceneStatus? Before, Evidence Now);

    static Selection[] Scope(Row[] rows,Saved previous,Dictionary<int,string> current,int[] terrain,int[] requested)
    {
        var before=previous.Rows.ToDictionary(r=>r.Id);
        var all=rows.Select(q=>q.Id).ToHashSet();
        Require(requested.Distinct().Count()==requested.Length && requested.All(all.Contains),"duplicate or unknown request");
        var added=terrain.Except(previous.Served).ToHashSet();
        var lost=previous.Served.Except(terrain).ToHashSet();
        var manual=requested.ToHashSet();
        var selected=new List<Selection>();
        foreach(var q in rows)
        {
            var reasons=new List<string>();
            if(manual.Contains(q.Id)) reasons.Add("explicit");
            if(!before.TryGetValue(q.Id,out var prior)) reasons.Add("added");
            else if(prior.Hash!=current[q.Id]) reasons.Add("row-changed");
            // A later map beyond an unresolved objective cannot change the current prefix.
            // Changed data for the objective itself is already covered by row-changed.
            var contacts=q.Steps.TakeWhile(s=>s.Op!="blocked").SelectMany(s=>
                s.Departure is {} gate ? s.Sites.Append(gate) : s.Sites);
            foreach(var zone in contacts.SelectMany(s=>s.Move is {} p ?
                new[]{s.Territory,p.Territory} : new[]{s.Territory}).Distinct())
            {
                if(added.Contains(zone) && (prior==null || prior is {Blocker:"territory-unavailable"} && prior.Zone==zone))
                    reasons.Add("map-added-"+zone);
                if(lost.Contains(zone)) reasons.Add("map-lost-"+zone);
            }
            if(reasons.Count>0) selected.Add(new(q.Id,reasons.ToArray()));
        }
        return selected.ToArray();
    }

    // Entry points are fixture names, never paths to save data.
    static int Changed(string stage,string prior,string ids,Row[] catalog)
    {
        var bytes=File.ReadAllBytes(Prior(prior,"baseline.json"));
        var previous=JsonSerializer.Deserialize<Saved>(bytes,Wire)!;
        Require(previous.Schema==1 && previous.Rows.Length==723 && previous.Rows.Select(x=>x.Id).Distinct().Count()==723 &&
            previous.Rows.All(x=>x.Id!=Reserved && Regex.IsMatch(x.Hash,@"\A[0-9a-f]{64}\z")) &&
            previous.Served.SequenceEqual(previous.Served.Distinct().Order()) && previous.Modules.Count==5 &&
            previous.EvidenceHash.Length==64,"invalid baseline");
        var old=previous.Rows.ToDictionary(x=>x.Id);
        var terrain=Served();
        var hashes=Digests();
        var explicitIds=ids=="-"? Array.Empty<int>() : ids.Split(',').Select(id=>int.Parse(id)).ToArray();
        var scope=Scope(catalog,previous,hashes,terrain,explicitIds);
        var selected=scope.Select(x=>x.Id).ToHashSet();
        var rows=catalog.Where(q=>selected.Contains(q.Id)).OrderBy(q=>q.Steps[0].Sites.Single().Territory)
            .ThenBy(q=>q.Order).ToArray();
        var results=new List<Evidence>();
        int loads=0;
        foreach(var group in rows.Chunk(36))
        {
            using var session=new Session();
            loads++;
            foreach(var role in group)
            {
                var proof=session.Run(role);
                results.Add(proof);
                Console.WriteLine($"DELTA {role.Id} {proof.Progress.Count} actions {proof.Fault??proof.Blocker??"paid"}");
                if(results.Count>=3 && results.TakeLast(3).All(x=>x.Fault!=null)) throw new InvalidDataException("consecutive fixture failures");
            }
        }
        CheckModules(stage);
        Require(results.Select(r=>r.Id).Order().SequenceEqual(selected.Order()),"delta coverage");
        Require(catalogHash==Hash(CanonicalBytes(Path.Combine(Inputs,"index.json"))),"index changed during delta");
        var fresh=results.ToDictionary(e=>e.Id);
        var changes=results.Select(e=>new DeltaOutcome(e.Id,old.GetValueOrDefault(e.Id),e)).ToArray();
        var totals=Totals(results.ToArray());
        var report=new
        {
            schema=1,mode="delta",stage,release,profile=Profile,profileHash,catalogHash,modules,
            baseline=prior,baselineHash=Hash(bytes),priorRelease=previous.Release,priorEvidenceHash=previous.EvidenceHash,
            addedMaps=terrain.Except(previous.Served).Order().ToArray(),lostMaps=previous.Served.Except(terrain).Order().ToArray(),
            removedRows=old.Keys.Except(hashes.Keys).Order().ToArray(),
            modulesChanged=modules.Keys.Where(k=>previous.Modules.GetValueOrDefault(k)!=modules[k]).Order().ToArray(),
            profileChanged=profileHash!=previous.ProfileHash,includesUnchangedEvidence=false,
            assistedPlacement=true,syntheticScenes=true,liveClient=false,
            loads,skipped=catalog.Length-selected.Count,scope,totals,changes
        };
        WriteNew("delta.json",report);
        Progress.WriteLine(JsonSerializer.Serialize(new{stage,release,mode="delta",loads,report.skipped,totals,report.addedMaps,
            report.lostMaps,ids=selected.Order().Take(40).ToArray()},Wire));
        if(results.Any(e=>e.Fault!=null)) return 1;
        // The next baseline carries forward comparison facts only. The current
        // stage gets credit exclusively for its own entries in delta.json.
        var facts=catalog.OrderBy(q=>q.Id).Select(q=>fresh.TryGetValue(q.Id,out var e)
            ? new SceneStatus(e.Id,hashes[e.Id],e.Blocker,e.StoppedAt,e.StoppedZone,e.Accepted,e.Paid)
            : old[q.Id]).ToArray();
        WriteNew("baseline.json",new Saved(1,stage,release,modules,profileHash,catalogHash,
            Hash(File.ReadAllBytes(PathFor("delta.json"))),terrain,facts));
        return 0;
    }
}
