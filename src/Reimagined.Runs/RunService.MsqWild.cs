using System.Text.Json;

namespace Reimagined.Runs;

// Ordinary open-world targets reuse existing actors. They are never projected
// as quest spawns or clickable sites and have no client-side increment command.
public sealed record MsqWildTarget(int Zone, int BaseId, int NameId, int[] Levels, int Quantity,
    string Counter, int Item, string ReportCounter)
{
    internal int LedgerKey => Item==0 ? -NameId : Item;
    internal bool Matches(int zone,int basis,int name,int level) =>
        Zone==zone && BaseId==basis && NameId==name && Levels.Contains(level);
}

public sealed partial class MsqBatchCatalog
{
    private static MsqBatchStage Wild(JsonElement value,int seq)
    {
        Shape(value,"seq","op","sites","block","objectives");
        Need(seq is >0 and <255 && Number(value,"seq")==seq && Text(value,"block")=="" &&
             value.GetProperty("sites").GetArrayLength()==0,"invalid field objective");
        var targets=value.GetProperty("objectives").EnumerateArray().Select(row=>
        {
            Shape(row,"zone","baseId","nameId","levels","quantity","counter","item","reportCounter");
            var t=new MsqWildTarget(Number(row,"zone"),Number(row,"baseId"),Number(row,"nameId"),
                Ints(row,"levels"),Number(row,"quantity"),Text(row,"counter"),Number(row,"item"),Text(row,"reportCounter"));
            Need(t.Zone>0 && t.BaseId>0 && t.NameId>0 && t.Levels.Length>0 && t.Levels.All(l=>l is >=50 and <=100) &&
                t.Quantity is >=1 and <=15 && t.Counter is "UI8AL" or "UI8BL" or "UI8BH" or "UI8CH" &&
                (t.Item==0 ? t.ReportCounter=="" : t.Item is >=2_000_000 and <3_000_000 &&
                 t.ReportCounter is "UI8BH" or "UI8BL"),"invalid field objective binding");
            return t;
        }).ToArray();
        Need(targets.Length is 1 or 2 && targets.Select(t=>t.Zone).Distinct().Count()==1 &&
            targets.Select(t=>t.Counter).Distinct().Count()==targets.Length &&
            targets.Select(t=>t.NameId).Distinct().Count()==targets.Length &&
            targets.Select(t=>t.Item).Distinct().Count()==targets.Length &&
            targets.Select(t=>t.ReportCounter).Distinct().Count()==targets.Length,"ambiguous field objective");
        return new(seq,"wild",[],""){Objectives=Array.AsReadOnly(targets)};
    }

    private static void ValidateWild(MsqBatchStage[] steps, MsqBatchSite? receiver)
    {
        var rows=steps.Where(s=>s.Objectives!=null).ToArray();
        if (rows.Length==0 && receiver?.TradeItems==null) return;
        Need(rows.Length==1 && steps.Length>=3 && ReferenceEquals(rows[0],steps[^2]) &&
            steps.All(s=>s.Block=="") && steps[^1].Op=="complete" &&
            receiver is {Kind:"npc",HeldFrom:0,Move:null} && steps.Take(steps.Length-1).All(s=>
            s.Sites.All(t=>t.EventItem==0 && t.TradeItems==null)),"unpaired field objective");
        var wanted=rows[0].Objectives!.Where(t=>t.Item>0).Select(t=>t.Item).ToArray();
        Need(receiver!.TradeItems is not {} items || items.SequenceEqual(wanted),"wrong field turn-in");
    }
}

public sealed partial class RunService
{
    private static bool ValidWild(QuestProgress p,IReadOnlyList<MsqWildTarget> targets,bool report)
    {
        int found=0, counters=0;
        if (p.BatchVersion!=1 || p.Credited is {Count:>0}) return false;
        foreach(var t in targets)
        {
            var n=p.WildCredits?.GetValueOrDefault(t.LedgerKey) ?? 0;
            if (n<0 || n>t.Quantity || report && n!=t.Quantity) return false;
            if (n>0) found++;
            var key=report?t.ReportCounter:t.Counter;
            if (key.Length==0) continue;
            if (p.Counters.GetValueOrDefault(key)!=n) return false;
            if (n>0) counters++;
        }
        return (p.WildCredits?.Count??0)==found && p.Counters.Count==counters;
    }

    internal sealed record WildMatch(int Id,int Seq);
    internal WildMatch? ActiveWild(Operation op,int zone,int basis,int name,int level) =>
        store.Read<WildMatch?>(state =>
        {
            var career=Own(state,op);
            foreach(var (id,p) in LogOf(career).Active)
                if (p.BatchVersion==1 && QRules().Catalog.Find(id)?.Step(p.Seq)?.WildTargets is {} targets &&
                    targets.Any(t=>t.Matches(zone,basis,name,level) && p.Counters.GetValueOrDefault(t.Counter)<t.Quantity))
                    return new WildMatch(id,p.Seq);
            return null;
        });

    // Accessible only from the one-use FieldDeath consumer. Journal quantities
    // and their trade representation change in the same durable transaction.
    internal QuestOutcome WildDefeat(Operation op, int id, int seq, int zone, long site,
        int basis,int name,int level,int generation,string receipt) =>
        store.Mutate(op,new {kind="msq-wild-defeat",op.CharacterId,id,seq,zone,site,basis,name,level,generation,receipt},state =>
    {
        var career=Own(state,op);
        RequireOutsideRunOrField(state,career);
        if (site<=0 || generation<0 || !Guid.TryParseExact(receipt,"N",out _) ||
            QRules().Catalog.Find(id) is not {BatchRoute:true} def ||
            def.Step(seq)?.WildTargets is not {} targets || BatchProgressBlock(career,def,seq)!=null)
            return Refuse("wild",id,"batch-stage-invalid");
        var p=LogOf(career).Active[id];
        var match=targets.SingleOrDefault(t=>t.Matches(zone,basis,name,level));
        if (match==null || !ValidWild(p,targets,false) ||
            p.Counters.GetValueOrDefault(match.Counter)>=match.Quantity)
            return Refuse("wild",id,"batch-wrong-target");
        var ledger=p.WildCredits??=[];
        ledger[match.LedgerKey]=p.Counters[match.Counter]=p.Counters.GetValueOrDefault(match.Counter)+1;
        if (targets.All(t=>ledger.GetValueOrDefault(t.LedgerKey)==t.Quantity))
        {
            QuestRules.Advance(def,p);
            p.Counters.Clear();
            foreach (var t in targets.Where(t=>t.Item>0))
                p.Counters[t.ReportCounter]=ledger[t.LedgerKey];
        }
        return new QuestOutcome("wild",id,true,null,JournalView(id,p),false,false,null,[],p.Slot);
    });
}
