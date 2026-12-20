using System.Text.Json;
using System.Text.RegularExpressions;

internal static partial class Probe
{
    sealed record Selection(int Id,string[] Reasons);
    sealed record DeltaOutcome(int Id, SceneStatus? Before, Evidence Now);
    sealed record PairDigest(int From,int To,string Digest);

    static Dictionary<int,Row> SharedLinks(string request,Row[] rows,Row[] catalog)
    {
        var links=new Dictionary<int,Row>();
        if(request=="-") return links;
        var byId=catalog.ToDictionary(q=>q.Id);
        if(request=="auto")
        {
            var byOrder=catalog.ToLookup(q=>q.Order);
            foreach(var q in rows)
            {
                var destinations=byOrder[q.Order+1].Where(n=>Session.CanShare(q,n)).ToArray();
                if(destinations is [var next]) links.Add(q.Id,next);
            }
            return links;
        }
        foreach(var item in request.Split(','))
        {
            var ids=item.Split('>').Select(int.Parse).ToArray();
            Require(ids.Length==2 && rows.Any(r=>r.Id==ids[0]) && byId.ContainsKey(ids[1]) &&
                Session.CanShare(byId[ids[0]],byId[ids[1]]) && links.TryAdd(ids[0],byId[ids[1]]),
                $"cannot share {item} with this delta; use standalone Handoff");
        }
        return links;
    }


    sealed record Impact(int[] Maps,string[] Actions,bool Plan,bool Sample=false)
    {
        public static Impact Parse(string maps,string actions,string mode)
        {
            int[] ids=maps=="-" ? [] : maps.Split(',').Select(int.Parse).ToArray();
            string[] kinds=actions=="-" ? [] : actions.Split(',');
            Require(mode is "plan" or "run" or "sample-plan" or "sample" && ids.All(m=>m>0) && ids.Distinct().Count()==ids.Length &&
                kinds.Distinct().Count()==kinds.Length && kinds.All(s=>s is "accept" or "talk" or "complete" or
                    "wait" or "interact" or "arrival" or "kill" or "deliver" or "wild" or "mixed" or "say" or
                    "probe" or "move" or "depart" or "counter" or "trigger" or "trade"),"invalid map or action filter");
            bool sample=mode is "sample" or "sample-plan";
            Require(!sample || kinds.Length>0,"sample requires operations");
            return new Impact(ids,kinds,mode is "plan" or "sample-plan",sample);
        }
    }

    // Cover all positions a reachable action may use. A departure, the other
    // end of a transfer and the encounter's activator may be in different maps.
    static IEnumerable<Site> Contacts(Stage step)
    {
        if(step.Departure!=null) yield return step.Departure;
        foreach(var site in step.Sites) yield return site;
        foreach(var trigger in step.Triggers??[]) yield return trigger;
    }

    static IEnumerable<int> Areas(Stage step)
    {
        foreach(var site in Contacts(step))
        {
            yield return site.Territory;
            if(site.Move is {} move) yield return move.Territory;
        }
        foreach(var objective in step.Objectives??[]) yield return objective.Zone;
    }

    static bool Uses(Stage step,string action) => step.Op==action || action switch
    {
        "move"=>Contacts(step).Any(t=>t.Move!=null),
        "depart"=>step.Departure!=null,
        "counter"=>step.Counter!=null || step.HuntGroupCounter!=null,
        "trigger"=>step.Triggers is {Length:>0},
        "trade"=>step.Op=="deliver" || step.Op=="complete" && step.Sites.Any(t=>t.TradeItem>0),
        "wait"=>Contacts(step).Any(t=>t.EventAction>0),
        "talk"=>step.Op=="mixed" && step.Sites.Any(t=>t.Kind=="npc" && t.EventAction==0) ||
            step.Triggers?.Any(t=>t.Kind=="npc")==true,
        "interact"=>step.Triggers?.Any(t=>t.Kind=="eobj")==true,
        _=>false
    };

    static Selection[] Scope(Row[] rows,Saved previous,Dictionary<int,string> current,int[] terrain,int[] requested,Impact impact)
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
            var reachable=q.Steps.TakeWhile(s=>s.Op!="blocked").ToArray();
            foreach(var action in impact.Actions)
                if(reachable.Any(s=>Uses(s,action))) reasons.Add("action-"+action);
            foreach(var zone in reachable.SelectMany(Areas).Distinct())
            {
                if(impact.Maps.Contains(zone)) reasons.Add("map-change-"+zone);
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
        Dictionary<int,SceneStatus> old,Row[] rows,Dictionary<int,Row> links,List<PairResult> pairs,Dictionary<int,MapStamp>? sources)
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
        Require(sources!=null && root.TryGetProperty("terrainInputs",out var stamp) &&
            SameSources(stamp.Deserialize<Dictionary<int,MapStamp>>(Wire),sources),"retry terrain inputs changed or not recorded");
        var changes=root.GetProperty("changes").Deserialize<DeltaOutcome[]>(Wire)!;
        Require(changes.Any(c=>c.Now.Fault!=null) &&
            changes.Select(c=>c.Id).Order().SequenceEqual(rows.Select(q=>q.Id).Order()), "retry scope changed");
        var digests=root.TryGetProperty("pairDigests",out var list) ?
            list.Deserialize<PairDigest[]>(Wire)!.ToDictionary(p=>p.From) : new Dictionary<int,PairDigest>();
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
            if(links.TryGetValue(c.Id,out var next))
            {
                // A paid row without the requested link is not a handoff.
                // Only replay that row if a new pair was requested on retry.
                if(!digests.TryGetValue(c.Id,out var entry) || entry.To!=next.Id) continue;
                var file=File.ReadAllBytes(Prior(key[0],$"pair-{c.Id}-{next.Id}.json"));
                Require(Hash(file)==entry.Digest,"retry pair digest mismatch");
                using var saved=JsonDocument.Parse(file);
                var pair=saved.RootElement;
                Require(pair.GetProperty("schema").GetInt32()==1 && pair.GetProperty("stage").GetString()==stage &&
                    pair.GetProperty("release").GetString()==release && pair.GetProperty("profileHash").GetString()==profileHash &&
                    pair.GetProperty("catalogHash").GetString()==catalogHash && !pair.GetProperty("liveClient").GetBoolean(),
                    "retry pair inputs changed");
                var link=pair.GetProperty("proof").Deserialize<PairResult>(Wire)!;
                Require(link.From==c.Id && link.To==next.Id && link.Next.Id==next.Id &&
                    link.Next.StoppedAt==next.Steps[1].Seq &&
                    JsonSerializer.Serialize(ev,Wire)==JsonSerializer.Serialize(link.Previous,Wire),
                    "retry pair source mismatch");
                pairs.Add(link);
            }
            result.Add(ev);
        }
        return result;
    }

    static int Changed(string stage,string prior,string ids,string requests,Row[] catalog,string resume,Impact impact)
    {
        var bytes=File.ReadAllBytes(Prior(prior,"baseline.json"));
        var previous=JsonSerializer.Deserialize<Saved>(bytes,Wire)!;
        Require(previous.Schema==1 && previous.Rows.Length==723 && previous.Rows.Select(x=>x.Id).Distinct().Count()==723 &&
            previous.Rows.All(x=>x.Id!=Reserved && Regex.IsMatch(x.Hash,@"\A[0-9a-f]{64}\z")) &&
            previous.Served.SequenceEqual(previous.Served.Distinct().Order()) && previous.Modules.Count==5 &&
            previous.EvidenceHash.Length==64,"invalid baseline");
        var old=previous.Rows.ToDictionary(x=>x.Id);
        var hashes=Digests();
        var explicitIds=ids=="-"? Array.Empty<int>() : ids.Split(',').Select(id=>int.Parse(id)).ToArray();
        var requestedMaps=impact.Maps;
        var modulesChanged=modules.Keys.Where(k=>previous.Modules.GetValueOrDefault(k)!=modules[k]).Order().ToArray();
        bool profileChanged=profileHash!=previous.ProfileHash;
        Require(!impact.Sample || resume=="-" && (requests is "-" or "auto"),"sample cannot retry or force a link");
        var sources=MapSources();
        string mapTracking=sources==null ? "missing" : previous.Terrain==null ? "first-observation" : "compared";
        var mapEdits=MapEdits(previous.Terrain,sources);
        if(mapEdits.Length!=0) impact=impact with {Maps=impact.Maps.Union(mapEdits).Order().ToArray()};
        var byRow=Scope(catalog,previous,hashes,previous.Served,explicitIds,impact);
        Selection[] Pick(Selection[] matches)=>impact.Sample ? SampleActions(matches,catalog,old) : matches;
        var initial=Pick(byRow);
        // Only start early when at least one task must execute. A no-op, an
        // explicit pair or a resume keeps its preflight before any host load.
        var timer=System.Diagnostics.Stopwatch.StartNew();
        using var first=!impact.Plan && initial.Length is >0 and <=36 && resume=="-" && (requests is "-" or "auto")
            ? new Session() : null;
        var reused=first?.LoadedMaps(previous.Served,sources);
        var terrain=impact.Plan && sources!=null ? sources.Keys.Order().ToArray() : reused ?? Served();
        var matches=terrain.SequenceEqual(previous.Served) ? byRow : Scope(catalog,previous,hashes,terrain,explicitIds,impact);
        var scope=ReferenceEquals(matches,byRow) ? initial : Pick(matches);
        var unmatchedMaps=requestedMaps.Where(id=>!matches.Any(s=>s.Reasons.Contains("map-change-"+id))).ToArray();
        var unmatchedActions=MissingActions(impact.Actions,scope);
        bool needsScope=scope.Length==0 && (profileChanged || modulesChanged.Length>0);
        var selection=new {matched=matches.Length,reduced=matches.Length-scope.Length,
            unmatchedMaps,unmatchedActions,needsScope,mapTracking};
        var selected=scope.Select(x=>x.Id).ToHashSet();
        var rows=catalog.Where(q=>selected.Contains(q.Id)).OrderBy(q=>q.Steps[0].Sites.Single().Territory)
            .ThenBy(q=>q.Order).ToArray();
        var links=SharedLinks(requests,rows,catalog);
        if(impact.Plan)
        {
            Require(resume=="-","preview cannot resume evidence");
            var planned=rows.Select(q=>q.Id).Order().ToArray();
            var plan=new {mode="plan",stage,release,profileHash,catalogHash,baseline=prior,impact,scope,mapEdits,selection,modulesChanged,profileChanged,
                terrainSource=sources==null?"standalone":"declarations",
                planned,skipped=catalog.Length-planned.Length,links=links.Select(p=>new {from=p.Key,to=p.Value.Id}),
                loads=0,questsExecuted=0,liveClient=false};
            WriteNew("plan.json",plan);
            Progress.WriteLine(JsonSerializer.Serialize(new {plan.mode,plan.loads,plan.questsExecuted,plan.skipped,
                selection,selected=planned.Length,ids=planned.Take(40),handoffs=links.Count,plan.terrainSource}));
            return 0;
        }
        var pairs=new List<PairResult>();
        var results=ResumePaid(resume,stage,prior,Hash(bytes),old,rows,links,pairs,sources);
        var carried=results.Select(e=>e.Id).Order().ToArray();
        var run=rows.Where(q=>!carried.Contains(q.Id)).ToArray();
        int loads=0,approachHits=0,groundHits=0,searches=0,peakEntries=0;
        foreach(var group in run.Chunk(36))
        {
            using var owned=loads==0 && first!=null ? null : new Session();
            var session=owned ?? first!;
            loads++;
            foreach(var role in group)
            {
                Evidence proof;
                if(links.TryGetValue(role.Id,out var next))
                {
                    var pair=session.Link(role,next,catalog,inline:true);
                    proof=pair.Previous;
                    if(pair.AcceptedNext) pairs.Add(pair);
                }
                else proof=session.Run(role);
                results.Add(proof);
                Console.WriteLine($"DELTA {role.Id} {proof.Progress.Count} actions {proof.Fault??proof.Blocker??"paid"}");
                if(results.Count>=3 && results.TakeLast(3).All(x=>x.Fault!=null)) throw new InvalidDataException("consecutive fixture failures");
            }
            var stats=session.TakePlacementStats();
            approachHits+=stats.ApproachHits;
            groundHits+=stats.GroundHits;
            searches+=stats.Searches;
            peakEntries=Math.Max(peakEntries,stats.Entries);
        }
        CheckModules(stage);
        Require(SameSources(sources,MapSources()),"terrain index changed during delta");
        var placements=new {approachHits,groundHits,searches,peakEntries};
        var pairDigests=new List<PairDigest>();
        foreach(var pair in pairs.OrderBy(p=>p.From))
        {
            SavePair(stage,pair);
            var file=PathFor($"pair-{pair.From}-{pair.To}.json");
            pairDigests.Add(new(pair.From,pair.To,Hash(File.ReadAllBytes(file))));
        }
        if(pairs.Count>0) SaveLinks(stage,pairs);
        Require(results.Select(r=>r.Id).Order().SequenceEqual(selected.Order()),"delta coverage");
        Require(catalogHash==Hash(CanonicalBytes(Path.Combine(Inputs,"index.json"))),"index changed during delta");
        var fresh=results.ToDictionary(e=>e.Id);
        var pendingLinks=links.Keys.Except(pairs.Select(p=>p.From)).Order().ToArray();
        Require(pendingLinks.All(id=>fresh[id].Fault!=null || !fresh[id].Paid),"missing paid handoff");
        foreach(var q in rows) CheckOutcome(fresh[q.Id],Visits(q));
        var changes=results.Select(e=>new DeltaOutcome(e.Id,old.GetValueOrDefault(e.Id),e)).ToArray();
        var totals=Totals(results.ToArray());
        var unverified=impact.Sample ? MissingActions(impact.Actions,scope,fresh) : Array.Empty<string>();
        var report=new
        {
            schema=1,mode="delta",stage,release,profile=Profile,profileHash,catalogHash,modules,
            baseline=prior,baselineHash=Hash(bytes),priorRelease=previous.Release,priorEvidenceHash=previous.EvidenceHash,
            addedMaps=terrain.Except(previous.Served).Order().ToArray(),lostMaps=previous.Served.Except(terrain).Order().ToArray(),
            removedRows=old.Keys.Except(hashes.Keys).Order().ToArray(),
            modulesChanged,profileChanged,selection,unverified,includesUnchangedEvidence=false,
            assistedPlacement=true,syntheticScenes=true,liveClient=false,
            retrySource=resume=="-" ? null : resume,carried,executed=run.Select(q=>q.Id).Order().ToArray(),
            loads,impact,mapEdits,terrainInputs=sources,sharedMapCatalog=reused!=null,skipped=catalog.Length-selected.Count,scope,totals,placements,elapsedMs=timer.ElapsedMilliseconds,
            requestedLinks=links.Count,pairDigests,pendingLinks,changes
        };
        WriteNew("delta.json",report);
        Progress.WriteLine(JsonSerializer.Serialize(new{stage,release,mode="delta",loads,selection,unverified,report.skipped,report.executed,carried,totals,report.addedMaps,
            report.lostMaps,report.elapsedMs,report.sharedMapCatalog,placements,linked=pairs.Count,pendingLinks,ids=selected.Order().Take(40).ToArray()},Wire));
        if(results.Any(e=>e.Fault!=null) || requests is not ("-" or "auto") && pendingLinks.Length>0) return 1;
        if(unmatchedMaps.Length>0 || unmatchedActions.Length>0 || needsScope || sources==null) return 1;
        // Samples never promote a comparison baseline. All named operations must
        // finish on a fresh role, including the duplicate reward refusal.
        if(impact.Sample) return unverified.Length==0 && !changes.Any(d=>d.Before?.Paid==true && !d.Now.Paid) ? 0 : 1;
        // The next baseline carries forward comparison facts only. The current
        // stage gets credit exclusively for its own entries in delta.json.
        var facts=catalog.OrderBy(q=>q.Id).Select(q=>fresh.TryGetValue(q.Id,out var e)
            ? new SceneStatus(e.Id,hashes[e.Id],e.Blocker,e.StoppedAt,e.StoppedZone,e.Accepted,e.Paid)
            : old[q.Id]).ToArray();
        WriteNew("baseline.json",new Saved(1,stage,release,modules,profileHash,catalogHash,
            Hash(File.ReadAllBytes(PathFor("delta.json"))),terrain,facts,sources));
        return 0;
    }
}
