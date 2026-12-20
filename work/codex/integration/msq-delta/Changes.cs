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
    // Resume only a failed run of this exact build, profile, baseline and data.
    // Successful rows retain their original receipts. Missing, changed or stale
    // evidence rejects the resume before any character is created.
    static List<Evidence> ResumePaid(string resume,string stage,string prior,string baselineHash,
        Dictionary<int,SceneStatus> old,Row[] rows)
    {
        var result=new List<Evidence>();
        if(resume=="-") return result;
        var key=resume.Split(':');
        Require(key.Length==2 && Regex.IsMatch(key[1],@"\A[a-f0-9]{64}\z"),"invalid retry key");
        var data=File.ReadAllBytes(Prior(key[0],"delta.json"));
        Require(Hash(data)==key[1],"retry digest mismatch");
        using var doc=JsonDocument.Parse(data);
        var root=doc.RootElement;
        string? Value(string name) => root.GetProperty(name).GetString();
        var hashes=root.GetProperty("modules").Deserialize<Dictionary<string,string>>(Wire)!;
        Require(root.GetProperty("schema").GetInt32()==1 && Value("mode")=="delta" &&
            Value("stage")==stage && Value("release")==release && Value("profile")==Profile &&
            Value("profileHash")==profileHash && Value("catalogHash")==catalogHash &&
            Value("baseline")==prior && Value("baselineHash")==baselineHash &&
            hashes.Count==modules.Count && hashes.All(k=>modules.GetValueOrDefault(k.Key)==k.Value) &&
            !root.GetProperty("liveClient").GetBoolean() && root.GetProperty("syntheticScenes").GetBoolean() &&
            root.GetProperty("assistedPlacement").GetBoolean(),"retry inputs changed");
        var changes=root.GetProperty("changes").Deserialize<DeltaOutcome[]>(Wire)!;
        Require(changes.Any(c=>c.Now.Fault!=null) &&
            changes.Select(c=>c.Id).Order().SequenceEqual(rows.Select(q=>q.Id).Order()), "retry scope changed");
        foreach(var c in changes)
        {
            var ev=c.Now;
            Require(c.Id==ev.Id && old.GetValueOrDefault(c.Id)==c.Before,"retry baseline row mismatch");
            if(ev.Fault!=null || !ev.Paid) continue;
            var row=rows.Single(q=>q.Id==c.Id);
            CheckOutcome(ev,Visits(row));
            Require(ev.Level==row.Level && ev.Accepted && ev.Version==versionOf[row.Id] &&
                ev.Required.SequenceEqual(row.Previous) && ev.Historical.SequenceEqual(row.Clears),
                "retry role mismatch");
            result.Add(ev);
        }
        return result;
    }

    static int Changed(string stage,string prior,string ids,Row[] catalog,string resume)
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
        var results=ResumePaid(resume,stage,prior,Hash(bytes),old,rows);
        var carried=results.Select(e=>e.Id).Order().ToArray();
        var run=rows.Where(q=>!carried.Contains(q.Id)).ToArray();
        int loads=0;
        foreach(var group in run.Chunk(36))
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
        foreach(var q in rows) CheckOutcome(fresh[q.Id],Visits(q));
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
            retrySource=resume=="-" ? null : resume,carried,executed=run.Select(q=>q.Id).Order().ToArray(),
            loads,skipped=catalog.Length-selected.Count,scope,totals,changes
        };
        WriteNew("delta.json",report);
        Progress.WriteLine(JsonSerializer.Serialize(new{stage,release,mode="delta",loads,report.skipped,report.executed,carried,totals,report.addedMaps,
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
