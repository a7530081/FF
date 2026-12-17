using System.Diagnostics;
using System.Reflection;
using System.Text.Json;
using Reimagined.Runs;

// Offline catalog construction only. Definitions, files, job data and terrain
// are already in memory. Never treat this as a gameplay throughput measurement.
internal static class CatalogCost
{
    internal static void Report(QuestCatalog baseline, QuestCatalog production, int[] ids,
        string manifestSha256, string output)
    {
        // Bind once. There is no reflection, validation of results or I/O in the measured portion.
        var method=typeof(QuestCatalog).GetMethod("WithIsolatedTrials",
            BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,
            new[]{typeof(IReadOnlyList<QuestDef>),typeof(QuestExpTable)})
            ?? throw new MissingMethodException("WithIsolatedTrials");
        var batch=method.CreateDelegate<Func<QuestCatalog,IReadOnlyList<QuestDef>,QuestExpTable?,QuestCatalog>>();
        var defs=ids.Select(id=>production.Find(id) ?? throw new InvalidDataException("missing definition")).ToArray();
        var exp=production.QuestExp;
        int oldCount=baseline.Quests.Count;
        QuestCatalog Single()
        {
            var cat=baseline;
            foreach(var def in defs) cat=cat.WithIsolatedTrial(def,exp);
            return cat;
        }
        QuestCatalog Multiple()=>batch(baseline,defs,exp);
        void Same(QuestCatalog candidate)
        {
            if (candidate.Quests.Count!=oldCount+ids.Length ||
                !ReferenceEquals(candidate.Battles,baseline.Battles) ||
                !ReferenceEquals(candidate.QuestExp,exp) || candidate.Aliases.Count!=baseline.Aliases.Count ||
                baseline.Aliases.Any(kv=>!candidate.Aliases.TryGetValue(kv.Key,out var set) ||
                    ReferenceEquals(set,kv.Value) || !set.SetEquals(kv.Value)) ||
                production.Quests.Any(kv=>!ReferenceEquals(kv.Value,candidate.Find(kv.Key))) ||
                baseline.Quests.Count!=oldCount || ids.Any(id=>baseline.Find(id)!=null))
                throw new InvalidDataException("Catalog or aliases differ after trial registration");
        }
        void MustRefuse(QuestDef[] group)
        {
            try { batch(baseline,group,exp); }
            catch (ArgumentException) { return; }
            throw new InvalidDataException("Invalid trial group accepted");
        }
        MustRefuse([]);
        MustRefuse([defs[0],defs[0]]);
        MustRefuse([defs[0],baseline.Quests.Values.First()]);
        var warmups=3;
        const int pairs=21;
        var perRow=new (double Microseconds,long Bytes)[pairs];
        var whole=new (double Microseconds,long Bytes)[pairs];
        (double Microseconds,long Bytes) Sample(Func<QuestCatalog> register)
        {
            long before=GC.GetAllocatedBytesForCurrentThread();
            long t0=Stopwatch.GetTimestamp();
            var cat=register();
            long ticks=Stopwatch.GetTimestamp()-t0;
            long bytes=GC.GetAllocatedBytesForCurrentThread()-before;
            Same(cat);
            return (ticks*(1_000_000.0/Stopwatch.Frequency),bytes);
        }
        for (int n=0;n<warmups;n++) { Sample(Single); Sample(Multiple); }
        for (int i=0;i<pairs;++i)
        {
            if (i%2==0) { perRow[i]=Sample(Single); whole[i]=Sample(Multiple); }
            else        { whole[i]=Sample(Multiple); perRow[i]=Sample(Single); }
        }
        static T Median<T>(IEnumerable<T> values)=>values.Order().ElementAt(pairs/2);
        long singleBytes=Median(perRow.Select(x=>x.Bytes));
        long batchBytes=Median(whole.Select(x=>x.Bytes));
        double singleUs=Median(perRow.Select(x=>x.Microseconds));
        double batchUs=Median(whole.Select(x=>x.Microseconds));
        var measurement=new { manifestSha256,ids,warmups,pairs,baselineCount=oldCount,
            aliases=baseline.Aliases.Count,definitionCount=ids.Length,resultCount=production.Quests.Count,
            sameResult=true,singleBytes,batchBytes,medianSingleUs=singleUs,medianBatchUs=batchUs,
            allocationReductionPct=Math.Round(100.0*(1-(double)batchBytes/singleBytes),2),
            clockRatio=Math.Round(singleUs/batchUs,2),includesFileIo=false,includesGame=false };
        var series=Enumerable.Range(0,pairs).Select(i=>new {
            singleFirst=i%2==0,singleUs=perRow[i].Microseconds,batchUs=whole[i].Microseconds,
            singleBytes=perRow[i].Bytes,batchBytes=whole[i].Bytes });
        File.WriteAllText(Path.Combine(output,"catalog-cost.json"),
            JsonSerializer.Serialize(new { measurement,series })+"\n");
        Console.WriteLine(JsonSerializer.Serialize(measurement));
    }
}
