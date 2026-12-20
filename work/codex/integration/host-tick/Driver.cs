using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

// Link the existing Archon Full route and its re-open checks. The build stages
// two test-only call-site substitutions. Production assemblies are unmodified.
internal static class HostTick
{
    public static int Main(string[] argv)
    {
        try { return Archon.Compare(argv); }
        catch (Exception e) { Console.Error.WriteLine(e); return 1; }
    }
}

public static partial class Archon
{
    static Meter active = null!;

    // Exactly one call to the original Tick. Draining, assertions, projection,
    // and hashing are deliberately outside the time/allocation interval.
    static void MeasuredTick(Bridge host) => active.Run(host);
    static List<string> Capture(List<string> rows)
    {
        active.Capture(rows);
        return rows;
    }

    sealed record Sample(long TickCount, long Nanoseconds, long AllocatedBytes,
        double MicrosecondsPerTick, double BytesPerTick, double P95us, double P99us, int OverBudget,
        int TickGaps, int Messages, int Snapshots, int Assertions, string MessagesSha256,
        string SnapshotsSha256, string MilestonesSha256);

    sealed class Meter : IDisposable
    {
        static readonly FieldInfo TickField = typeof(Bridge).GetField("tick",BindingFlags.NonPublic|BindingFlags.Instance)
            ?? throw new MissingFieldException("host tick");
        readonly StreamWriter trace = new(File.Open("messages.jsonl",FileMode.CreateNew,FileAccess.Write,FileShare.Read));
        readonly StreamWriter snapshotTrace = new(File.Open("snapshots.jsonl",FileMode.CreateNew,FileAccess.Write,FileShare.Read));
        readonly int thread = Environment.CurrentManagedThreadId;
        readonly IncrementalHash messages = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        readonly IncrementalHash snapshots = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        readonly Dictionary<string,string> runs = new(StringComparer.Ordinal);
        readonly List<long> samples = new(6000);
        readonly List<long> allocations = new(6000);
        public const int Warmup = 900, Size = 300, Blocks = 12;
        public sealed record Window(int First, int Last, double Us, double Bytes, double P95us, double P99us, int Late);
        public Window[] Windows()
        {
            if (samples.Count<Warmup+Size*Blocks || allocations.Count!=samples.Count)
                throw new InvalidDataException("combat route too short");
            return Enumerable.Range(0,Blocks).Select(i =>
            {
                int a=Warmup+i*Size;
                var times=samples.GetRange(a,Size);
                var bytes=allocations.GetRange(a,Size);
                times.Sort();
                double us=1e6/Stopwatch.Frequency;
                return new Window(a+1,a+Size,times.Average()*us,bytes.Average(),
                    times[(int)Math.Ceiling(Size*.95)-1]*us,times[(int)Math.Ceiling(Size*.99)-1]*us,
                    times.Count(t => t*CombatWorld.TicksPerSecond>Stopwatch.Frequency));
            }).ToArray();
        }
        long ticks, timer, allocated;
        int rows, frames, slow;
        public SortedDictionary<string,int> Types { get; } = new(StringComparer.Ordinal);

        public void Run(Bridge host)
        {
            long before = (long)TickField.GetValue(host)!;
            if(before!=ticks+1 || Environment.CurrentManagedThreadId!=thread)
                throw new InvalidDataException("non-contiguous tick or thread change before Tick");
            long startBytes = GC.GetAllocatedBytesForCurrentThread();
            long start = Stopwatch.GetTimestamp();
            host.Tick();
            long delta = Stopwatch.GetTimestamp() - start;
            long bytes = GC.GetAllocatedBytesForCurrentThread() - startBytes;
            long after = (long)TickField.GetValue(host)!;
            if(after!=before+1 || Environment.CurrentManagedThreadId!=thread || bytes<0 || delta<0)
                throw new InvalidDataException("non-contiguous tick or thread change");
            ticks++;
            allocated+=bytes;
            timer+=delta;
            samples.Add(delta);
            allocations.Add(bytes);
            if(delta*CombatWorld.TicksPerSecond>Stopwatch.Frequency) slow++;
            if(ticks==1 || ticks%CombatWorld.TicksPerSecond==0)
            {
                var snapshot=host.StudySnapshot() ?? throw new InvalidDataException("no combat snapshot");
                // Run ids differ between fresh characters. Preserve identity
                // relationships with an ordered local alias for each distinct run.
                string CanonicalRun(string id)
                {
                    if(!runs.TryGetValue(id,out var key)) runs.Add(id,key="run-"+runs.Count);
                    return key;
                }
                var canonical=snapshot with { Actors = snapshot.Actors.Select(a=>a with {RunId=CanonicalRun(a.RunId)}).ToArray() };
                byte[] bytesAtTick=JsonSerializer.SerializeToUtf8Bytes(new { ticks, canonical });
                snapshots.AppendData(bytesAtTick);
                snapshotTrace.WriteLine(Encoding.UTF8.GetString(bytesAtTick));
                frames++;
            }
        }

        public void Capture(List<string> batch)
        {
            if(batch.Count==0) return;
            messages.AppendData(BitConverter.GetBytes(ticks));
            messages.AppendData(BitConverter.GetBytes(batch.Count));
            foreach(string text in batch)
            {
                var m=JsonNode.Parse(text)!.AsObject();
                var kind=(string)m["type"]!;
                Types[kind]=Types.GetValueOrDefault(kind)+1;
                // The clock timestamp does not affect in-game tick order.
                if(m.ContainsKey("hostT")) m["hostT"]=0;
                var encoded=JsonSerializer.SerializeToUtf8Bytes(m);
                messages.AppendData(encoded);
                trace.WriteLine(ticks+" "+Encoding.UTF8.GetString(encoded));
                rows++;
            }
        }

        public Sample Finish()
        {
            static string Hex(byte[] bytes) => Convert.ToHexString(bytes).ToLowerInvariant();
            if(samples.Count!=ticks || ticks<1000 || rows<100 || frames<10 ||
                Types.GetValueOrDefault("effect")==0 || Types.GetValueOrDefault("quest-result")==0)
                throw new InvalidDataException("incomplete timed route");
            var sorted=samples.Order().ToArray();
            double us=1e6/Stopwatch.Frequency;
            double Percentile(double p) => sorted[(int)Math.Ceiling(samples.Count*p)-1]*us;
            return new Sample(ticks,(long)Math.Round(timer*1000*us),allocated,timer*us/ticks,
                (double)allocated/ticks,Percentile(.95),Percentile(.99),slow,0,rows,frames,checks,
                Hex(messages.GetHashAndReset()), Hex(snapshots.GetHashAndReset()),
                Hex(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(Milestones))));
        }
        public void Dispose() { trace.Dispose(); snapshotTrace.Dispose(); messages.Dispose(); snapshots.Dispose(); }
    }

    static void Trial(string root,string output,Meter meter)
    {
        var fixture = Path.Combine(output,"of-selftest-"+Guid.NewGuid().ToString("N"));
        if (Directory.Exists(fixture)) throw new InvalidDataException("existing fixture");
        Directory.CreateDirectory(fixture);
        checks=0;
        serial=0;
        Milestones.Clear();
        var config=new Reimagined.OriginalFront.Args(root,fixture,0,212,true,0,true,"ArchonCheck",false,
            TestCareerLevel:50,ClientTimed:false,NativeMove:false){ExplicitTerritory=true};
        active=meter;
        using(var host=Open(config))
        {
            var test=new Scenario(host,fixture);
            test.Login(212);
            Full(host,test);
        }
        using(var resumed=Open(config with {Territory=Launch,TestCareerLevel=0}))
        {
            var replay=new Scenario(resumed,fixture);
            replay.Login(Launch);
            replay.VerifyPaid();
        }
        Save(Path.Combine(output,"route.json"),new { types=meter.Types, milestones=Milestones });
    }

    static void Save(string path,object value)
    {
        using var fs = new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read);
        JsonSerializer.Serialize(fs,value,new JsonSerializerOptions{WriteIndented=true});
    }
    public static int Compare(string[] argv)
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        if(argv.Length!=2)
            throw new ArgumentException("use check.ps1");
        var root=Path.GetFullPath(argv[0]);
        var home=new DirectoryInfo(Environment.CurrentDirectory);
        if(home.Parent?.FullName!=Path.Combine(root,"work","codex","integration","host-tick","bin") ||
            !Guid.TryParseExact(home.Name,"N",out _) || home.Attributes.HasFlag(FileAttributes.ReparsePoint) ||
            File.Exists(Path.Combine(home.FullName,"route.json")) ||
            Environment.GetEnvironmentVariable("REIMAGINED_SAVE_VERIFY")!="1" || CombatWorld.TicksPerSecond!=60)
            throw new InvalidDataException("fresh isolated output required");
        foreach (var key in new[]{"OF_DUTY","OF_DUTY_COMBAT","OF_QB_PROMPT","OF_SCENES_NEW","OF_QUEST_VARS",
            "OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_PARALLEL_WALK_GRAPH","OF_QB5060"})
            Environment.SetEnvironmentVariable(key,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","70057");
        Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
        Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
        var manifest=JsonNode.Parse(File.ReadAllBytes(Path.Combine(home.FullName,"manifest.json")))!.AsObject();
        if((string?)manifest["release"]!=argv[1]) throw new InvalidDataException("different release");
        var modules = new SortedDictionary<string,string>();
        foreach (var type in new[]{typeof(Bridge),typeof(FieldWorlds),typeof(CombatWorld),typeof(RunService)})
            _=type.Assembly.GetName().Name;
        using var meter=new Meter();
        using var log=new StreamWriter(File.Open(Path.Combine(home.FullName,"bridge.log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read));
        Console.SetOut(log);
        try
        {
            Trial(root,home.FullName,meter);
            var full=meter.Finish();
            var windows=meter.Windows();
            var fights=JsonSerializer.SerializeToNode(Milestones)!.AsArray().OfType<JsonObject>()
                .Where(m=>m.ContainsKey("battle")).ToArray();
            if(fights.Length!=2 || (string?)fights[0]["actual"]!="abandoned" ||
                (string?)fights[1]["actual"]!="won") throw new InvalidDataException("unexpected attempts");
            int first=(int)fights[0]["returned"]!+CombatWorld.TicksPerSecond;
            int end=first+(int)fights[1]["fieldEnded"]!;
            if(first>=windows[0].First || end<windows[^1].Last ||
                full.TickCount!=first+(int)fights[1]["returned"]!+CombatWorld.TicksPerSecond)
                throw new InvalidDataException("windows must be in the second fight");
            foreach(var assembly in AppDomain.CurrentDomain.GetAssemblies().Where(a =>
                a.GetName().Name?.StartsWith("Reimagined.",StringComparison.Ordinal)==true))
            {
                var file=Path.GetFileName(assembly.Location);
                var sha=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(assembly.Location))).ToLowerInvariant();
                if(sha!=(string?)manifest["sha256"]?[file]) throw new InvalidDataException("unexpected module "+file);
                modules.Add(file,sha);
            }
            if(modules.Count!=5) throw new InvalidDataException("missing loaded assembly");
            double Median(Func<Meter.Window,double> metric)
            {
                var x=windows.Select(metric).Order().ToArray();
                return (x[(x.Length-1)/2]+x[x.Length/2])/2;
            }
            var median=new { us=Median(s=>s.Us),bytes=Median(s=>s.Bytes),
                p95=Median(s=>s.P95us),p99=Median(s=>s.P99us),overBudget=windows.Sum(s=>s.Late) };
            Save(Path.Combine(home.FullName,"summary.json"),new {release=argv[1],modules,
                tps=CombatWorld.TicksPerSecond,Stopwatch.Frequency,full,windows,median});
            Report.WriteLine($"PASS {argv[1]} ticks={full.TickCount} n={windows.Length} median us/tick={median.us:F2} B/tick={median.bytes:F1}");
        }
        finally { Console.SetOut(Report); }
        return 0;
    }
}
