using System.Reflection;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class SupplyField
{
    // Exercise the existing internal entry point only on this process's synthetic actor.
    // No private system state is read or changed. The result report never contains the actual receipts.
    private const BindingFlags Instance=BindingFlags.NonPublic|BindingFlags.Instance;
    private static readonly MethodInfo ClaimMethod=typeof(FieldWorlds)
        .GetMethod("TryTakeExpansionDeath",BindingFlags.NonPublic|BindingFlags.Static)!;
    private static readonly HashSet<string> SuccessfulClaims=[];
    private static int receiptRaces;
    private static (bool ok,string receipt) Claim(string id,object death)
    {
        object?[] args=[id,death,null];
        bool ok=(bool)ClaimMethod.Invoke(null,args)!;
        return (ok,(string)args[2]!);
    }
    private static void Rejected(string id,object death,string label) =>
        Check(Claim(id,death)==(false,string.Empty),label);

    private static void WindowControls(string actor,CombatWorld world,FieldSpawn real,FieldKillView kill)
    {
        // A genuine-looking defeat from an independent DefeatWindow is NOT a delivery from FieldWorlds.
        var t=typeof(FieldWorlds).GetNestedType("DefeatWindow",BindingFlags.NonPublic)!;
        var window=Activator.CreateInstance(t,Instance|BindingFlags.Public,null,[actor,world],null)!;
        object? Record(long tick,string cause)=>t.GetMethod("Record",Instance)!.Invoke(window,[real,tick,397,kill.Generation,cause]);
        Array Take(string id,long tick)=>(Array)t.GetMethod("Take",Instance)!.Invoke(window,[id,world,tick])!;
        Check(Record(90,"retreat")==null && Take(actor,90).Length==0,"Retreat never produces a death");
        Check(Record(91,"defeated") is FieldKillView && Take("wrong",91).Length==0 && Take(actor,90).Length==0,
            "Detached window rejects wrong actor and future event");
        var detached=Take(actor,92);
        Check(detached.Length==1 && Take(actor,92).Length==0,"Detached window still consumes exactly once");
        Rejected(actor,detached.GetValue(0)!,"Detached window does not mint a claim");
        Check(Record(93,"defeated")!=null && Take(actor,95).Length==0,"Two-tick-old event expired");
    }

    private static void CheckReceipts(string actor,CombatWorld world,Array batch,FieldKillView kill,FieldSpawn spawn)
    {
        var real=batch.GetValue(0)!;
        var type=real.GetType();
        if (receiptRaces==0) WindowControls(actor,world,spawn,kill);
        Rejected(actor,Activator.CreateInstance(type)!,"Default value");
        Rejected(actor,Activator.CreateInstance(type,kill,spawn)!,"Manual recreation with the very same references");
        Rejected(actor,Activator.CreateInstance(type,Instance,null,[real,new object()],null)!,"Untrusted stamp");
        Rejected("different-actor",real,"Wrong character must not consume");
        // Array.GetValue boxes fresh value copies. These mutations target those isolated copies only.
        object swappedKill=batch.GetValue(0)!, swappedSpawn=batch.GetValue(0)!;
        type.GetProperty("Kill")!.SetValue(swappedKill,kill with {});
        type.GetProperty("Spawn")!.SetValue(swappedSpawn,spawn with {});
        Rejected(actor,swappedKill,"Equal kill value but different identity");
        Rejected(actor,swappedSpawn,"Equal spawn value but different identity");
        object otherGeneration=batch.GetValue(0)!;
        type.GetProperty("Kill")!.SetValue(otherGeneration,kill with { Generation=kill.Generation+1 });
        Rejected(actor,otherGeneration,"Different generation on a stamped copy");

        using var ready=new Barrier(4);
        var runners=Enumerable.Range(0,4).Select(_=>Task.Factory.StartNew(()=>
        {
            var copy=batch.GetValue(0)!;
            if(!ready.SignalAndWait(TimeSpan.FromSeconds(15))) throw new TimeoutException("Claim race");
            return Claim(actor,copy);
        },CancellationToken.None,TaskCreationOptions.LongRunning,TaskScheduler.Default)).ToArray();
        Task.WaitAll(runners);
        var answers=runners.Select(x=>x.Result).ToArray();
        Check(answers.Count(r=>r.ok)==1 && answers.Count(r=>!r.ok && r.receipt==string.Empty)==3,"One claim winner");
        string text=answers.Single(x=>x.ok).receipt;
        Check(Guid.TryParseExact(text,"N",out var id) && id!=Guid.Empty && id.ToString("N")==text &&
              SuccessfulClaims.Add(text),"Anonymous 32-digit unique receipt");
        Rejected(actor,real,"Original value cannot be used after a copy has claimed");
        receiptRaces++;
    }

    private static object HoldReceipt(FieldWorlds fields,string actor,long tick,FieldSpawn expected)
    {
        var world=(CombatWorld)typeof(FieldWorlds).GetMethod("WorldOf",Instance)!.Invoke(fields,[actor])!;
        var taken=(Array)typeof(FieldWorlds).GetMethod("TakeDefeats",Instance)!.Invoke(fields,[actor,world,tick])!;
        Check(taken.Length==1,"One real defeat for an expiry test");
        var value=taken.GetValue(0)!;
        Check(ReferenceEquals(value.GetType().GetProperty("Spawn")!.GetValue(value),expected),"Expiry actor identity");
        Rejected("different-actor",value,"Wrong actor before expiration");
        return value;
    }
}