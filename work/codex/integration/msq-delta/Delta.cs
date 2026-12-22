using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Reimagined.Server;

internal static class DeltaLauncher
{
    public static int Main(string[] args)=>Probe.DeltaMain(args);
}

internal static partial class Probe
{
    sealed record SceneStatus(int Id,string Hash,string? Blocker,int? Stop,int? Zone,bool Accepted,bool Paid);
    sealed record Saved(int Schema,string Stage,string Release,Dictionary<string,string> Modules,string ProfileHash,string CatalogHash,string EvidenceHash,int[] Served,SceneStatus[] Rows,
        Dictionary<int,MapStamp>? Terrain=null);
    static string Prior(string id,string file)
    {
        Require(Regex.IsMatch(id,@"\Amsq-host-[a-f0-9]{32}\z"),"bad prior name");
        var dir=new DirectoryInfo(Path.Combine(Directory.GetParent(Output)!.FullName,id));
        Require(dir.Exists && dir.LinkTarget==null && !dir.Attributes.HasFlag(FileAttributes.ReparsePoint),"prior redirected");
        var summary=new FileInfo(Path.Combine(dir.FullName,file));
        Require(summary.Exists && summary.LinkTarget==null && !summary.Attributes.HasFlag(FileAttributes.ReparsePoint)
            && summary.Length is >0 and <64_000_000,"missing or invalid prior result");
        return summary.FullName;
    }

    // Include every property in the pinned row, including unprojected identity fields.
    static Dictionary<int,string> Digests()
    {
        var hashes=new Dictionary<int,string>();
        var index=JsonSerializer.Deserialize<Index>(CanonicalBytes(Path.Combine(Inputs,"index.json")),Wire)!;
        foreach(var part in index.Versions)
        {
            var page=CanonicalBytes(Path.Combine(Inputs,part.Version+".json"));
            Require(Hash(page)==part.Sha256,"snapshot page changed");
            using var doc=JsonDocument.Parse(page);
            foreach(var r in doc.RootElement.GetProperty("quests").EnumerateArray())
            {
                int id=r.GetProperty("id").GetInt32();
                if(id!=Reserved) hashes.Add(id,Hash(Encoding.UTF8.GetBytes(part.Version+"\n"+r.GetRawText())));
            }
        }
        Require(Hash(CanonicalBytes(Path.Combine(Inputs,"index.json")))==catalogHash,"snapshot index changed");
        return hashes;
    }

    static int[] Served()
    {
        var map=TerritoryCatalog.Load(Root);
        return map.AllMaps.Select(m=>m.TerritoryId).Distinct().Order().ToArray();
    }

    static int Baseline(string stage,string prior,Row[] catalog)
    {
        var bytes=File.ReadAllBytes(Prior(prior,"summary.json"));
        using var doc=JsonDocument.Parse(bytes);
        var root=doc.RootElement;
        string? Value(string key)=>root.GetProperty(key).GetString();
        var dll=root.GetProperty("modules").Deserialize<Dictionary<string,string>>(Wire)!;
        Require(root.GetProperty("schema").GetInt32()==1 && Value("mode") is "combined" or "all"
            && stage!="source" && Value("stage")==stage && Value("release")==release
            && Value("catalogHash")==catalogHash && Value("profileHash")==profileHash &&
            dll.Count==modules.Count && dll.All(kv=>modules.GetValueOrDefault(kv.Key)==kv.Value),"baseline input mismatch");
        var evidence=root.GetProperty("rows").Deserialize<Evidence[]>(Wire)!.OrderBy(e=>e.Id).ToArray();
        Require(evidence.Select(e=>e.Id).SequenceEqual(catalog.Select(q=>q.Id).Order()) &&
            evidence.All(e=>e.Registered && e.Fault==null && e.Paid==e.ClaimReplayRejected),"incomplete prior result");
        var hashes=Digests();
        var terrainKey=TerrainKey();
        bool tracked=root.TryGetProperty("terrainKey",out var key);
        Require(!tracked || key.GetString()==terrainKey,"terrain changed after original summary");
        // Legacy coverage did not capture the declaration digests. Only a
        // future observation can establish a starting point for comparison.
        var maps=Served();
        var sources=tracked ? MapSources() : null;
        Require(terrainKey==TerrainKey() && (!tracked || sources!=null),"cannot verify terrain inputs");
        var facts=evidence.Select(e=>new SceneStatus(e.Id,hashes[e.Id],e.Blocker,e.StoppedAt,e.StoppedZone,e.Accepted,e.Paid)).ToArray();
        var summary=new Saved(1,stage,release,modules,profileHash,catalogHash,Hash(bytes),maps,facts,sources);
        CheckModules(stage);
        WriteNew("baseline.json",summary);
        Progress.WriteLine($"BASELINE {release} entries={facts.Length} servedMaps={maps.Length} terrainTracked={tracked} prior={prior} questsExecuted=0");
        return 0;
    }

    // The same stage and catalog back every water result. Never merge these
    // into the dry comparison baseline or weaken its feature settings.
    static int WaterChecks(string stage,Row[] catalog,string mode,string ids)
    {
        int[] allowed=[68020,68022,68023,69183,69304,69951];
        var selected=mode switch
        {
            "rubydive"=>[68023],
            "water613"=>[68020],
            "water813"=>[69304],
            "water957"=>[69951],
            "waterbatch"=>ids=="-" ? allowed : ids.Split(',').Select(int.Parse).ToArray(),
            _=>throw new InvalidDataException("invalid water mode")
        };
        Require(selected.Length>0 && selected.Distinct().Count()==selected.Length &&
            selected.All(allowed.Contains) && (mode=="waterbatch" || ids=="-"),"invalid water selection");
        const string variable="OF_DIVE";
        var old=Environment.GetEnvironmentVariable(variable);
        var key=TerrainKey();
        try
        {
            Environment.SetEnvironmentVariable(variable,"1");
            using var session=new Session();
            var timer=System.Diagnostics.Stopwatch.StartNew();
            var proofs=new List<Evidence>();
            foreach(int id in selected)
            {
                var row=catalog.Single(q=>q.Id==id);
                var ev=session.Run(row);
                CheckOutcome(ev,Visits(row));
                proofs.Add(ev);
                Progress.WriteLine($"WATER {id} steps={ev.Progress.Count} paid={ev.Paid} stop={ev.Fault??ev.Blocker??"none"}");
            }
            CheckModules(stage);
            Require(key==TerrainKey() && catalogHash==Hash(CanonicalBytes(Path.Combine(Inputs,"index.json"))),
                "water inputs changed during verification");
            var rows=proofs.ToArray();
            var totals=Totals(rows);
            string label=mode=="waterbatch" ? "water-batch" : mode=="rubydive" ? "ruby-dive" : "deep-water";
            if(mode=="waterbatch")
                WriteNew(label+".json",new {schema=1,mode=label,baseProfile=Profile,stage,release,
                    profileHash,catalogHash,terrainKey=key,modules,optIn=variable,assistedPlacement=true,
                    syntheticScenes=true,liveClient=false,loads=1,elapsedMs=timer.ElapsedMilliseconds,totals,rows});
            else
                WriteNew(label+".json",new {schema=1,mode=label,baseProfile=Profile,stage,release,
                    profileHash,catalogHash,terrainKey=key,modules,optIn=variable,assistedPlacement=true,
                    syntheticScenes=true,liveClient=false,totals,proof=rows.Single()});
            Progress.WriteLine(JsonSerializer.Serialize(new{stage,release,mode=label,loads=1,totals}));
            Require(rows.All(p=>p.Fault==null && p.Paid && p.ClaimReplayRejected &&
                (p.Id==68020 ? p.Additional.Length==0 : p.Additional.SequenceEqual([68020]))),"water probe failed");
            return 0;
        }
        finally { Environment.SetEnvironmentVariable(variable,old); }
    }

    // Inspect only a registered destination. Do not enter the quest, synthesize a clear or move the player.
    static int LandingTerrain(string stage, Row[] catalog, string id)
    {
        var row=catalog.Single(q=>q.Id.ToString(System.Globalization.CultureInfo.InvariantCulture)==id);
        var step=row.Steps.Single(t=>t.Sites.Any(s=>s.Move!=null));
        var site=step.Sites.Single();
        var dest=site.Move!;
        var location=site with {Territory=dest.Territory,Instance=dest.Pop,Actor=0,Kind="pop",Position=dest.Position};
        var projected=row with {Steps=[step with {Sites=[location]}]};
        return Terrain(stage,[projected],projected);
    }

    public static int DeltaMain(string[] args)
    {
        try
        {
            CheckRoot();
            Require(args.Length==5 || args.Length is 6 or 9 && args[0]=="delta","invalid arguments");
            var stage=args[1];
            CheckModules(stage);
            Configure();
            var catalog=ReadRows();
            using var log=new StreamWriter(new FileStream(PathFor("focused.log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read)){AutoFlush=true};
            Console.SetOut(log);
            try
            {
                return args[0] switch
                {
                    "mapparity"=>CompareMaps(stage),
                    "privateduty"=>PrivateDuties(stage,catalog),
                    "solosteps"=>SoloChecks(stage,catalog,args[3]),
                    "escortsteps"=>EscortChecks(stage,catalog,args[3]),
                    "dialoguesteps"=>DialogueChecks(stage,catalog,args[3]),
                    "huntsteps"=>HuntReviewChecks(stage,catalog),
                    "gathertrade"=>TradeChecks(stage,catalog),
                    "dutysteps"=>PrivateDuties(stage,catalog,args[3]),
                    "senses"=>Senses(stage,catalog),
                    "fieldactions"=>FieldActions(stage),
                    "landing"=>LandingTerrain(stage,catalog,args[3]),
                    "rewardgear"=>RewardGear(stage,catalog),
                    "fields"=>Ambient(stage,catalog),
                    "shops"=>CheckShops(stage,catalog),
                    "rubydive" or "water613" or "water957" or "water813" or "waterbatch"=>
                        WaterChecks(stage,catalog,args[0],args[3]),
                    "baseline"=>Baseline(stage,args[2],catalog),
                    "handoff"=>Handoff(stage,args[4],catalog),
                    "delta"=>Changed(stage,args[2],args[3],args[4],catalog,args.Length>=6 ? args[5] : "-",
                        args.Length==9 ? Impact.Parse(args[6],args[7],args[8]) : new Impact([],[],false)),
                    _=>throw new InvalidDataException("unknown command")
                };
            }
            catch(Exception ex){Console.WriteLine(ex);throw;}
            finally {Console.SetOut(Progress);}
        }
        catch(Exception ex)
        {
            var failed=ex.GetBaseException();
            Console.Error.WriteLine("Focused MSQ test failed. "+(failed is InvalidDataException ? failed.Message : failed.GetType().Name));
            return 1;
        }
    }
}
