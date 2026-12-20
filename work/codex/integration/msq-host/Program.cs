using System.Diagnostics;
using System.Globalization;
using System.Text.Json;

internal static partial class Probe
{
    sealed record PartResult(string Release,string ProfileHash,string CatalogHash,Dictionary<string,string> Modules,
        string Mode,int Worker,int Workers,int Loads,long DurationMs,Evidence[] Rows,string TerrainKey);
    static string PathFor(string name)=>Path.Combine(Output,name);
    static void WriteNew<T>(string file,T data)
    {
        using var output=new FileStream(PathFor(file),FileMode.CreateNew,FileAccess.Write,FileShare.Read);
        JsonSerializer.Serialize(output,data,Wire);
    }

    static Row[] Shard(Row[] rows,int index,int count) =>
        rows.Skip(index*rows.Length/count).Take((index+1)*rows.Length/count-index*rows.Length/count).ToArray();

    static int RunShard(string stage,string mode,Row[] rows,int worker,int workers)
    {
        using var log=new StreamWriter(new FileStream(PathFor($"worker-{worker}.log"),
            FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
        Console.SetOut(log);
        var watch=Stopwatch.StartNew();
        var terrainKey=TerrainKey();
        var results=new List<Evidence>();
        int loads=0;
        try
        {
            foreach(var group in Shard(rows,worker,workers).Chunk(36))
            {
                using var session=new Session();
                loads++;
                foreach(var row in group)
                {
                    var evidence=session.Run(row);
                    results.Add(evidence);
                    Console.WriteLine($"MSQ {row.Id} {evidence.Progress.Count} steps, {evidence.Fault??evidence.Blocker??"paid"}");
                    if(results.Count>=3 && results.TakeLast(3).All(x=>x.Fault!=null))
                        throw new InvalidDataException("Consecutive fixture faults. Check the worker log.");
                }
            }
            CheckModules(stage);
            Require(terrainKey==TerrainKey(),"terrain inputs changed during worker");
            WriteNew($"worker-{worker}.json",new PartResult(release,profileHash,catalogHash,modules,mode,
                worker,workers,loads,watch.ElapsedMilliseconds,results.ToArray(),terrainKey));
            Progress.WriteLine($"Worker {worker+1}/{workers} quests={results.Count} accepted={results.Count(r=>r.Accepted)} paid={results.Count(r=>r.Paid)} faults={results.Count(r=>r.Fault!=null)} in {watch.Elapsed.TotalSeconds:F1}s");
            return 0;
        }
        catch(Exception ex)
        {
            Console.WriteLine(ex);
            throw;
        }
        finally { Console.SetOut(Progress); }
    }

    static void CheckOutcome(Evidence ev,Row q)
    {
        if(ev.Fault!=null) return;
        var actions=q.Steps.SelectMany(s=>s.Op is "kill" or "wild" ? EncounterActions(s) : s.Departure==null
            ? new[]{(s.Seq,s.Op)} : new[]{(s.Seq,Op:"depart"),(s.Seq,s.Op)}).ToArray();
        var done=ev.Progress.Count;
        Require(ev.Registered && (ev.Paid==(ev.Blocker==null)) && ev.ClaimReplayRejected==ev.Paid &&
            ev.Accepted==ev.Progress.Any() && (!ev.Accepted || (ev.CharacterReady &&
            ev.Refusals.Any(t=>t.Test=="outside-range") && ev.Refusals.Any(t=>t.Test=="missing-prerequisite"))) &&
            !ev.Seeded.Contains(ev.Id) && ev.Progress.Select(p=>(p.Seq,p.Op)).SequenceEqual(actions.Take(done)) &&
            ev.Progress.All(p=>p.Op!="depart" || p.Next==p.Seq) &&
            ev.Progress.All(p=>(p.Op is "kill" or "wild")==(p.Kill!=null)) &&
            q.Steps.Where(s=>s.Op is "kill" or "wild").All(s=>ValidDefeats(s,ev)) &&
            (ev.Paid ? done==actions.Length : done<actions.Length && ev.StoppedAt==actions[done].Seq),
            "inconsistent outcome "+ev.Id);
    }

    static object Totals(Evidence[] rows)=>new
    {
        tested=rows.Length,
        registered=rows.Count(x=>x.Registered),
        offerMapServed=rows.Count(x=>x.OfferMapServed),
        qualified=rows.Count(x=>x.CharacterReady),
        deniedMissingPrerequisite=rows.Count(x=>x.Refusals.Any(r=>r.Test=="missing-prerequisite")),
        deniedOutsideRange=rows.Count(x=>x.Refusals.Any(r=>r.Test=="outside-range")),
        accepted=rows.Count(x=>x.Accepted),
        progressed=rows.Count(x=>x.Progress.Any(p=>p.Seq>0 && p.Seq<255)),
        operations=rows.Sum(x=>x.Progress.Count),
        intermediate=rows.Sum(x=>x.Progress.Count(p=>p.Seq>0 && p.Seq<255)),
        paid=rows.Count(x=>x.Paid),
        replayDenied=rows.Count(x=>x.ClaimReplayRejected),
        refusals=rows.Sum(x=>x.Refusals.Count),
        open=rows.Count(x=>x.Blocker!=null),
        faults=rows.Count(x=>x.Fault!=null)
    };

    static Evidence[] ReadSmoke(string stage,string mode,string from,Row[] catalog)
    {
        Require(mode=="remaining" && stage!="source" && System.Text.RegularExpressions.Regex.IsMatch(from,@"\Amsq-host-[a-f0-9]{32}\z"),
            "bad smoke result selection");
        var directory=new DirectoryInfo(Path.Combine(Directory.GetParent(Output)!.FullName,from));
        Require(directory.Exists && directory.LinkTarget==null && !directory.Attributes.HasFlag(FileAttributes.ReparsePoint),
            "unsafe previous result directory");
        var file=new FileInfo(Path.Combine(directory.FullName,"summary.json"));
        Require(file.Exists && file.LinkTarget==null && !file.Attributes.HasFlag(FileAttributes.ReparsePoint)
            && file.Length is >0 and <1_000_000,"unsafe previous summary");
        using var input=file.OpenRead();
        using var doc=JsonDocument.Parse(input);
        var summary=doc.RootElement;
        string? Value(string name)=>summary.GetProperty(name).GetString();
        var hashes=summary.GetProperty("modules").Deserialize<Dictionary<string,string>>(Wire)!;
        Require(summary.GetProperty("schema").GetInt32()==1 && Value("stage")==stage && Value("release")==release
            && summary.TryGetProperty("terrainKey",out var key) && key.GetString()==TerrainKey()
            && Value("mode")=="smoke" && Value("catalogHash")==catalogHash && Value("profile")==Profile
            && Value("profileHash")==profileHash && hashes.Count==modules.Count
            && hashes.All(kv=>modules.GetValueOrDefault(kv.Key)==kv.Value),"smoke inputs changed");
        var result=summary.GetProperty("rows").Deserialize<Evidence[]>(Wire)!;
        Require(result.Select(r=>r.Id).Order().SequenceEqual(SelectRows(catalog,"smoke","-").Select(q=>q.Id).Order())
            && result.All(r=>r.Fault==null && r.Registered && r.Accepted),"smoke incomplete");
        return result;
    }

    static int Summarize(string stage,string mode,Row[] rows,int workers,Row[] catalog)
    {
        var terrainKey=TerrainKey();
        var parts=Enumerable.Range(0,workers).Select(w=>
        {
            var file=new FileInfo(PathFor($"worker-{w}.json"));
            Require(file.Exists && file.LinkTarget==null && file.Length is >0 and <64_000_000,"missing shard");
            using var input=file.OpenRead();
            var part=JsonSerializer.Deserialize<PartResult>(input,Wire)!;
            Require(part.Release==release && part.ProfileHash==profileHash && part.CatalogHash==catalogHash
                && part.TerrainKey==terrainKey && part.Mode==mode && part.Worker==w && part.Workers==workers && part.Modules.Count==modules.Count &&
                part.Modules.All(kv=>modules.GetValueOrDefault(kv.Key)==kv.Value),"shard inputs changed");
            Require(part.Rows.Select(r=>r.Id).SequenceEqual(Shard(rows,w,workers).Select(q=>q.Id)),"shard coverage");
            return part;
        }).ToArray();
        var all=parts.SelectMany(p=>p.Rows).ToArray();
        Require(all.Select(r=>r.Id).SequenceEqual(rows.Select(q=>q.Id)),"coverage mismatch");
        var includeSmoke=Environment.GetEnvironmentVariable("MSQ_HOST_SMOKE_ID");
        if(!string.IsNullOrEmpty(includeSmoke))
        {
            var earlier=ReadSmoke(stage,mode,includeSmoke,catalog);
            all=all.Concat(earlier).OrderBy(r=>r.Id).ToArray();
            rows=catalog.OrderBy(q=>q.Id).ToArray();
            Require(all.Select(r=>r.Id).SequenceEqual(rows.Select(q=>q.Id)),"combined coverage");
            mode="combined";
        }
        foreach(var (ev,q) in all.Zip(rows.Select(Visits))) CheckOutcome(ev,q);
        CheckModules(stage);
        Require(terrainKey==TerrainKey(),"terrain inputs changed during summary");
        var totals=Totals(all);
        var blockers=all.Where(r=>r.Blocker!=null).GroupBy(r=>r.Blocker!).OrderByDescending(g=>g.Count())
            .ToDictionary(g=>g.Key,g=>g.Count());
        var faults=all.Where(r=>r.Fault!=null).Select(r=>new{r.Id,r.Fault,r.StoppedAt}).ToArray();
        var summary=new
        {
            schema=1,stage,release,mode,includeSmoke,profile=Profile,profileHash,catalogHash,terrainKey,modules,workers,
            loads=parts.Sum(p=>p.Loads), maxWorkerMs=parts.Max(p=>p.DurationMs),
            smokeIds=smoke, reserved=Reserved,
            verification=new
            {
                host="Bridge.Load/Handle",liveClient=false,network=false,assistedPlacement=true,
                syntheticSceneCompletions=true,syntheticPriorCompletions=true,
                role="THM",preparedCurrentObjective=false,optionalRewardIndex=0
            },
            totals,byVersion=all.GroupBy(r=>r.Version).OrderBy(g=>g.Key).ToDictionary(g=>g.Key,g=>Totals(g.ToArray())),
            blockers,faults,rows=all.OrderBy(r=>r.Id).ToArray()
        };
        WriteNew("summary.json",summary);
        Progress.WriteLine(JsonSerializer.Serialize(new{release,mode,totals,blockers,faults},Wire));
        return faults.Length==0?0:1;
    }

    public static int Main(string[] args)
    {
        try
        {
            CheckRoot();
            Require(args.Length==5,"invalid arguments");
            string stage=args[1], mode=args[0]=="summary"?args[3]:args[0];
            int workers=int.Parse(args[4],CultureInfo.InvariantCulture);
            Require(workers is >=1 and <=4,"invalid concurrency");
            CheckModules(stage);
            Configure();
            var catalog=ReadRows();
            if(args[0]=="terrain") return Terrain(stage,catalog,SelectRows(catalog,"selected",args[2]).Single());
            var rows=SelectRows(catalog,mode,args[2]);
            Require(rows.Length>=workers,"empty shard");
            if(args[0]=="summary") return Summarize(stage,mode,rows,workers,catalog);
            if(Environment.GetEnvironmentVariable("MSQ_HOST_SMOKE_ID") is {Length:>0} from)
                ReadSmoke(stage,mode,from,catalog);
            int worker=int.Parse(args[3],CultureInfo.InvariantCulture);
            Require(worker>=0 && worker<workers,"invalid worker");
            return RunShard(stage,mode,rows,worker,workers);
        }
        catch(Exception ex)
        {
            var failed=ex.GetBaseException();
            Console.Error.WriteLine("MSQ host test failed. "+(failed is InvalidDataException ? failed.Message : failed.GetType().Name));
            if(ex is not InvalidDataException) Console.Error.WriteLine(failed.StackTrace);
            return 1;
        }
    }
}
