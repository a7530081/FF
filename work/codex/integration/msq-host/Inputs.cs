using System.Diagnostics;
using System.Globalization;
using System.Numerics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Probe
{
    const int Reserved = 66726;
    const string Profile = "chapters-batch";
    static readonly string Root = Directory.GetCurrentDirectory();
    static readonly string Output = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../.."));
    static readonly string Inputs = Path.Combine(Root, "data/original-client/quests/msq-batch");
    static readonly TextWriter Progress = Console.Out;
    static readonly JsonSerializerOptions Wire = new(JsonSerializerDefaults.Web);
    static readonly string[] Versions = ["2x","3x","4x","5x","6x","7x"];
    static string release = "source", catalogHash = "", profileHash = "";
    static Dictionary<string,string> modules = [];
    static readonly Dictionary<int,string> versionOf = [];
    static int[] smoke = [];

    sealed record Index(int Schema, int Count, Part[] Versions);
    sealed record Part(string Version, int Count, string Sha256);
    sealed record Page(int Schema, string Version, Row[] Quests);
    sealed record Row(int Id, int Order, int Level, int Category, int[] Previous,
        int[] Checks, int[] Clears, Stage[] Steps, Reward Rewards);
    sealed record Stage(int Seq, string Op, Site[] Sites, string Block, string? Counter=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        Site? Departure=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        Site[]? Triggers=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? HuntGroupCounter=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        WildObjective[]? Objectives=null);
    sealed record WildObjective(int BaseId,int NameId,int Zone,int[] Levels,int Quantity,string Counter,int Item,string ReportCounter);
    sealed record Landing(int Territory, int Pop, float[] Position, float Yaw);

    // Reverse multi-contact groups. A field stage stays intact because a single
    // combat tick may defeat several members of the same wave in any order.
    static Row Visits(Row q) => q.Steps.All(s=>s.Sites.Length<=1 || s.Op=="kill") ? q :
        q with { Steps=q.Steps.SelectMany(s=>s.Sites.Length<=1 || s.Op=="kill" ? new[]{s} :
            s.Sites.Reverse().Select(site=>s with
            {
                // "mixed" is only a manifest grouping, never a wire operation.
                Op=s.Op=="mixed" ? (site.EventAction>0 ? "wait" : "talk") : s.Op, Sites=[site]
            })).ToArray() };
    sealed record EnemySpec(int NameId,string Name,int Model,float Scale,float Yaw,int Range,
        float[] Center,float Radius,string Counter,int Scene,int Wave,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        bool Human=false,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        JsonElement? Appearance=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SubdueItem=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? SubdueCounter=null)
    {
        internal Vector3 Origin => new(Center[0],Center[1],Center[2]);
    }
    sealed record Site(string Kind, int Actor, int Instance, int Territory, float[] Position,
        int[] Scenes, int[] Clips, bool Fade,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int EventAction=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int EventItem=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        Landing? Move=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int HeldFrom=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int RewardScene=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? Prompt=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        EnemySpec? Enemy=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? Flag=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SnipeScene=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SnipeAgain=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int ConsumeItem=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SelectItem=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SelectScene=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SelectFrom=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? SelectCounter=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        int[]? TradeItems=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int TradeCount=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int CollectSeq=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int CollectStart=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int CollectInstance=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? CollectField=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SayBit=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SayHint=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? SayText=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? SayMode=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        float SayRadius=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int ProbeItem=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        float Radius=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        float HalfHeight=0,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        string? TradeCounter=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        bool SearchOnly=false,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        string? SearchCounter=null)
    {
        internal Vector3 Point => new(Position[0], Position[1], Position[2]);
        internal int TradeItem => TradeItems?[0] ?? EventItem;
        internal string EncounterOp => Kind switch
        {
            "enemy"=>"kill", "npc"=>"talk", "eobj"=>"interact",
            _=>throw new InvalidDataException("unknown encounter site")
        };
    }
    sealed record Reward(long Gil, int ExpFactor, Item[] Items, Item[] Optional, string Block);
    sealed record Item(int Id, int Count, bool Hq);

    static void Require(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(label);
    }

    static string Hash(byte[] b) => Convert.ToHexString(SHA256.HashData(b)).ToLowerInvariant();
    static byte[] CanonicalBytes(string path)
    {
        var info = new FileInfo(path);
        Require(info.Exists && !info.Attributes.HasFlag(FileAttributes.ReparsePoint) &&
            info.Length is >0 and <=4_000_000, "invalid MSQ manifest");
        return Encoding.UTF8.GetBytes(File.ReadAllText(path, new UTF8Encoding(false,true))
            .Replace("\r\n", "\n", StringComparison.Ordinal));
    }

    static string[] TerrainIndexes() =>
    [
        Path.Combine(Root,TerritoryCatalog.ServedIndexPath),
        Path.Combine(Root,"work/codex/integration/terrain-runtime/packs.json"),
        Path.Combine(Root,"work/codex/integration/terrain-runtime/msq-packs.json")
    ];

    // Tie worker, smoke and summary to the declarations at run time. Do not
    // read the terrain meshes a second time just to build the comparison key.
    static string TerrainKey() => Hash(Encoding.ASCII.GetBytes(
        string.Concat(TerrainIndexes().Select(path=>Hash(CanonicalBytes(path))))));

    static void CheckRoot()
    {
        var dir = new DirectoryInfo(Output);
        Require(dir.Parent?.FullName == Path.GetFullPath(Path.Combine(Root,"work/e27/suite/results")) &&
            Regex.IsMatch(dir.Name, @"\Amsq-host-[0-9a-f]{32}\z"), "unexpected test root");
        for (var cursor = dir; cursor != null; cursor = cursor.Parent)
            Require(!cursor.Attributes.HasFlag(FileAttributes.ReparsePoint), "output redirected");
        Require(Environment.GetEnvironmentVariable("REIMAGINED_SAVE_VERIFY") == "1",
            "save verification must stay enabled");
    }

    static void CheckModules(string stage)
    {
        var current = new[] {typeof(Bridge), typeof(RunService), typeof(FieldWorlds), typeof(CombatWorld),
            typeof(Reimagined.Geometry.CharacterMover)}.ToDictionary(t => t.Assembly.GetName().Name! + ".dll",
            t => Hash(File.ReadAllBytes(t.Assembly.Location)));
        Require(modules.Count==0 || modules.Count==current.Count && current.All(kv=>
            modules.TryGetValue(kv.Key, out var old) && kv.Value==old), "host changed");
        modules = current;
        if (stage=="source") return;
        Require(Regex.IsMatch(stage, @"\Av2-[a-z0-9_-]{6,40}\z"), "invalid stage");
        var path = Path.Combine(Root, "work/e27/suite", stage, "package");
        using var meta = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(path, "manifest.json")));
        var manifest = meta.RootElement;
        var label = manifest.GetProperty("release").GetString()!;
        Require(Regex.IsMatch(label, @"\Av2-[a-f0-9]{16}\z") &&
            (release=="source" || label==release), "release changed");
        foreach(var (file, digest) in current)
            Require(manifest.GetProperty("sha256").GetProperty(file).GetString()==digest &&
                Hash(File.ReadAllBytes(Path.Combine(path,file)))==digest, "loaded assembly mismatch " + file);
        release = label;
    }

    static void Configure()
    {
        foreach (var k in Environment.GetEnvironmentVariables().Keys.OfType<string>()
            .Where(n=>n.StartsWith("OF_",StringComparison.OrdinalIgnoreCase)).ToArray())
            Environment.SetEnvironmentVariable(k,null);
        Environment.SetEnvironmentVariable("OF_CONTENT_PROFILE",Profile);
        Environment.SetEnvironmentVariable("OF_LOCAL_SERVICES","systems");
        var resolve = new ProcessStartInfo(Path.Combine(Root,"work/original-client-study/venv/Scripts/python.exe"))
        {
            UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, WorkingDirectory=Root
        };
        foreach (var arg in new[] {"-I","-S","-B","-X","utf8",Path.Combine(Root,"work/original-client-run/content_profiles.py")})
            resolve.ArgumentList.Add(arg);
        using var proc = Process.Start(resolve) ?? throw new InvalidOperationException("profile resolver");
        var settings = proc.StandardOutput.ReadToEnd();
        proc.WaitForExit();
        Require(proc.ExitCode==0, "profile refused");
        profileHash = Hash(Encoding.UTF8.GetBytes(settings));
        var flags = JsonSerializer.Deserialize<Dictionary<string,string>>(settings)!;
        foreach (var (key,value) in flags)
        {
            Require(Regex.IsMatch(key, @"\AOF_[0-9A-Z_]+\z") &&
                key is not ("OF_LOCAL_SERVICES" or "OF_CONTENT_PROFILE" or "OF_ARR_PROFILE" or "OF_PREGRANT") &&
                !key.Contains("_TEST_") && !key.Contains("_REPLAY") && !key.Contains("_GRANT") &&
                value.Length<=4096, "unexpected profile option");
            Environment.SetEnvironmentVariable(key,value);
        }
        // This uses the launcher and host profile selectors, without invoking either network entry point.
        var local=typeof(Bridge).Assembly.GetType("Reimagined.OriginalFront.LocalServiceProfile",true)!;
        Require((bool)local.GetMethod("Apply",BindingFlags.Static|BindingFlags.NonPublic)!.Invoke(null,null)!,
            "systems profile refused");
        foreach(var key in new[]{"MSQ_BATCH","EXPANSION_TERRAIN","E27_EXPANSION_NPCS","SCENES_NEW"})
            Require(Environment.GetEnvironmentVariable("OF_"+key)=="1", "missing "+key);
        Require(Environment.GetEnvironmentVariable("OF_MOOGLE_ESCORT")!="1" &&
            string.IsNullOrEmpty(Environment.GetEnvironmentVariable("OF_PREGRANT")), "conflicting trial profile");
    }

    // Keep the independent wire layout in low/high nibble order.
    static readonly string[] ContactFields = ["UI8AL","UI8AH","UI8BL","UI8BH","UI8CL","UI8CH"];

    static bool ContactStage(Stage step)
    {
        var sites=step.Sites;
        if(step.Op=="complete" && sites.Any(t=>t.EventAction==26) &&
            (sites is not [{Kind:"npc",Actor:>0,Instance:>0,EventAction:26,Scenes:[>0,>0],RewardScene:>0}] ||
             sites[0].Scenes[1]!=sites[0].Scenes[0]+1 || sites[0].RewardScene!=sites[0].Scenes[1] ||
             MsqWaitTicket.DurationSeconds(26)!=2)) return false;
        if(sites.Any(t=>t.SelectItem!=0) && (step.Op is not ("talk" or "interact") ||
            sites.Any(t=>t.SelectFrom<1 || t.SelectFrom>step.Seq || t.SelectItem is <2_000_000 or >=3_000_000 ||
                t.SelectCounter is not ("UI8BH" or "UI8CH") || t.SelectCounter==t.Flag || t.SelectCounter==step.Counter ||
                t.Scenes.Length!=(t.Fade?3:2) || !t.Scenes.SequenceEqual(Enumerable.Range(t.SelectScene,t.Scenes.Length)) ||
                t.SelectItem!=sites[0].SelectItem || t.SelectCounter!=sites[0].SelectCounter)))
            return false;
        if(step.Op=="wait" && sites.Any(s=>s.Kind=="npc"))
        {
            if(step.Departure!=null || sites.Any(site=>site is not {Kind:"npc",Actor:>0,Instance:>0,
                EventAction:35 or 53 or 72,Scenes:[>0,>0],Clips:[],Move:null,Flag:null} ||
                site.Scenes[1]!=site.Scenes[0]+1 ||
                MsqWaitTicket.DurationSeconds(site.EventAction)!=(site.EventAction==53 ? 2 : 5))) return false;
            if(step.Counter==null) return sites.Length==1 && sites[0].Fade==(sites[0].EventAction!=72);
            if(step.Counter!="UI8AL" || sites.Any(t=>t.Fade || t.EventAction==53 ||
                t.EventAction!=sites[0].EventAction) || sites.SelectMany(t=>t.Scenes).Distinct().Count()!=2*sites.Length)
                return false;
        }
        else if(step.Op=="wait" && sites.Any(s=>s.Kind!="eobj" || s.Instance<=0 || s.EventAction is 35 or 72 ||
                s.EventAction==53 && (s.Scenes.Length!=3 || !s.Fade || s.Clips.Length!=0) ||
                MsqWaitTicket.DurationSeconds(s.EventAction)<=0)) return false;
        bool rescue=step.Op=="mixed" && step.Counter=="" && sites.Length>=3 &&
            sites.Any(s=>s.EventAction==0) && sites.Any(s=>s.EventAction==26) &&
            sites.All(s=>s.Kind=="npc" && s.EventAction is 0 or 26 && s.Scenes.Length==(s.EventAction==26?2:1));
        bool survey=step.Op=="mixed" && step.Counter=="" && sites.Length==4 &&
            sites.Count(t=>t is {Kind:"npc",Flag:"UI8AL",EventAction:0})==2 &&
            sites.Count(t=>t is {Kind:"eobj",Flag:"UI8BH",EventAction:7 or 54})==2;
        if(step.Op=="mixed" && !rescue && (!survey && step.Counter!="UI8AH" || sites.Length<2 ||
            sites.Length==2 && !(sites.Any(t=>t is {Kind:"npc",Flag:"UI8AL"}) &&
                                  sites.Any(t=>t is {Kind:"eobj",Flag:"UI8BH",EventAction:54})) ||
            !sites.Any(s=>s.Kind=="npc") || !sites.Any(s=>s.Kind=="eobj") ||
            sites.Any(s=>s.Actor<=0 || s.Instance<=0 || s.Flag==null ||
                !(s is {Kind:"npc",Scenes:[>0],EventAction:0} ||
                  s is {Kind:"eobj",Scenes:[>0,>0]} && (survey || s.EventAction is 2 or 31 or 41 or 54) &&
                  MsqWaitTicket.DurationSeconds(s.EventAction)>0)))) return false;
        if(step.Counter==null) return sites is [{Flag:null}];
        if(step.Counter is not ("" or "UI8AL" or "UI8AH") || step.Op is not ("talk" or "interact" or "deliver" or "wait" or "mixed" or "say") ||
            step.Departure!=null || sites.Length is <2 or >5 || sites.Any(s=>s.Move!=null || s.Territory!=sites[0].Territory) ||
            sites.Select(s=>s.Actor).Distinct().Count()!=sites.Length ||
            sites.Select(s=>s.Instance).Distinct().Count()!=sites.Length) return false;
        if(sites.All(s=>s.Flag==null)) return step.Counter.Length>0;
        return (step.Op is "talk" or "wait" or "mixed" or "say" ||
            step.Op=="deliver" && sites.All(v=>v.TradeCount>0 && v.TradeCounter!=v.Flag) || step.Op=="interact" && sites.All(v=>v.SelectItem>0)) &&
            sites.All(s=>(step.Op=="mixed" || s.Kind==(step.Op is "wait" or "interact" ? "eobj" : "npc")) &&
            s.Flag is {} flag && ContactFields.Contains(flag) && flag!=step.Counter) &&
            (rescue || survey || sites.Select(s=>s.Flag).Distinct().Count()==sites.Length);
    }

    // The payable manifest contains item choices but no animation links.
    // Read the original quest reward and its matching TC emote independently.
    static (int Id,int Link)? ExpectedEmote(Row row)
    {
        var name=row.Id.ToString(CultureInfo.InvariantCulture)+".json";
        using var sheet=JsonDocument.Parse(CanonicalBytes(Path.Combine(Root,"data/story/msq/quests",name)));
        var quest=sheet.RootElement;
        Require(quest.GetProperty("id").GetInt32()==row.Id && quest.GetProperty("order").GetInt32()==row.Order,
            "wrong quest reward source");
        var reward=quest.GetProperty("rewards").GetProperty("emote");
        if(reward.ValueKind==JsonValueKind.Null) return null;
        int id=reward.GetProperty("id").GetInt32();
        using var table=JsonDocument.Parse(CanonicalBytes(Path.Combine(Root,"data/original-client/e27-sys-emotes/emotes.json")));
        var emote=table.RootElement.GetProperty("emotes").GetProperty(id.ToString(CultureInfo.InvariantCulture));
        int link=emote.GetProperty("unlockLink").GetInt32();
        Require(id>0 && link>0 && emote.GetProperty("timeline0").GetInt32()>0 &&
            emote.GetProperty("name").GetString()==reward.GetProperty("name").GetString(),"invalid quest emote");
        return (id,link);
    }

    static Row[] ReadRows()
    {
        var bytes = CanonicalBytes(Path.Combine(Inputs,"index.json"));
        catalogHash=Hash(bytes);
        var index = JsonSerializer.Deserialize<Index>(bytes,Wire)!;
        Require(index is { Schema:1, Count:724 } && index.Versions.Select(x=>x.Version).SequenceEqual(Versions), "unexpected index");
        var all=new List<Row>();
        foreach(var part in index.Versions)
        {
            bytes = CanonicalBytes(Path.Combine(Inputs,part.Version+".json"));
            Require(Hash(bytes)==part.Sha256, "page hash "+part.Version);
            var page=JsonSerializer.Deserialize<Page>(bytes,Wire)!;
            Require(page.Schema==1 && page.Version==part.Version && page.Quests.Length==part.Count, "version row count");
            foreach(var q in page.Quests)
            {
                Require(versionOf.TryAdd(q.Id,part.Version) && q is {Level:>=50 and <=100,Category:142} &&
                    q.Previous.Length>0 && !q.Previous.Contains(q.Id), "inconsistent row "+q.Id);
                if(q.Id==Reserved) continue;
                var seq=q.Steps.Select(s=>s.Seq).ToArray();
                Require(seq.Length>=2 && seq[0]==0 && seq[^1]==255 && seq.SequenceEqual(seq.Distinct().Order()), "stage order "+q.Id);
                foreach(var step in q.Steps)
                    Require(step.Departure?.Flag==null && step.Departure?.TradeItems==null &&
                        step.Departure?.SearchOnly!=true && step.Departure?.SearchCounter==null &&
                        step.Sites.All(t=>!t.SearchOnly && t.SearchCounter==null) &&
                        (step.Op=="wild" || step.Objectives==null) &&
                        (step.Op=="kill" || step.Triggers==null && step.HuntGroupCounter==null) &&
                        (step.Op=="complete" && q.Steps[^2].Op=="wild" || step.Sites.All(t=>t.TradeItems==null)) &&
                        (step.Op=="blocked" ? step.Block.Length>0 && step.Sites.Length==0 && step.Counter==null :
                        step.Op is "kill" or "wild" ? CombatStage(q.Id,step) && step.Sites.All(v=>v.Flag==null) :
                        step.Block=="" && step.Sites.All(v=>v is {Scenes.Length:>0, Position.Length:3,Enemy:null}) &&
                        ContactStage(step)),
                        "invalid step "+q.Id+"/"+step.Seq);
                if(q.Steps.Any(s=>s.Op=="wild")) CheckWildRoute(q);
                all.Add(q);
            }
        }
        Require(all.Count==723 && versionOf.Count==724 && versionOf.ContainsKey(Reserved), "unexpected batch count");
        smoke=Versions.Select(v=>all.Where(r=>versionOf[r.Id]==v && r.Steps[0].Op=="accept")
            .OrderBy(r=>r.Steps.Any(s=>s.Op=="blocked")).ThenBy(r=>r.Steps.Length).ThenBy(r=>r.Id).First().Id).ToArray();
        return all.ToArray();
    }

    static Row[] SelectRows(Row[] all, string mode, string selection)
    {
        Require((mode=="selected")==(selection!="-"),"invalid selection");
        var ids=mode switch
        {
            "selected"=>selection.Split(',').Select(x=>int.Parse(x,CultureInfo.InvariantCulture)).ToArray(),
            "all"=>all.Select(q=>q.Id).ToArray(),
            "smoke"=>smoke,
            "remaining"=>all.Select(q=>q.Id).Except(smoke).ToArray(),
            _=>throw new InvalidDataException("unknown mode")
        };
        var requested=ids.ToHashSet();
        var result=all.Where(q=>requested.Contains(q.Id)).OrderBy(q=>q.Steps[0].Sites.FirstOrDefault()?.Territory)
            .ThenBy(q=>q.Order).ToArray();
        Require(ids.Length>0 && ids.Length==requested.Count && result.Length==requested.Count,"unknown or duplicate IDs");
        return result;
    }
}
