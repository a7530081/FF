namespace Reimagined.Runs;

// An event item is carried by the active quest, never a tradable inventory stack.
public sealed record FieldCollection(int Quest,int Seq,int Next,int Zone,int Level,int Tool,int Output,
    int Quantity,string ToolVar,string ResultVar,string CountVar,(int Base,int Name)[] Species)
{
    private static readonly FieldCollection[] Rules=[
        new(67150,3,4,398,52,0,2001579,1,"","UI8BH","UI8BH",[(4467,3570)]),
        new(68847,1,2,816,72,2002572,2002573,1,"UI8BH","UI8BL","UI8BL",[(10258,8581)]),
        new(69957,2,255,961,86,2003232,2003233,2,"UI8CH","UI8CL","UI8AH",
            [(13447,10612),(13448,10613),(13449,10614)])];

    public static FieldCollection? Find(int zone,int basis,int name,int level,int tool) =>
        Rules.SingleOrDefault(r=>r.Zone==zone && r.Level==level && r.Tool==tool &&
            r.Species.Contains((basis,name)));

    internal static void Supply(int id,QuestProgress p)
    {
        var rule=Rules.SingleOrDefault(r=>r.Quest==id && r.Seq==p.Seq && r.Tool!=0);
        if(rule!=null) p.Counters[rule.ToolVar]=1;
    }

    // Conservative provisional threshold. The field host supplies live HP.
    public static bool Weakened(int hp,int max) => hp>0 && 4L*hp<max;

    public bool Apply(QuestProgress p,int basis,int name)
    {
        if(p.Seq!=Seq || p.BatchVersion!=1 || !Species.Contains((basis,name)) ||
           p.Credited is {Count:>0} || Tool!=0 && p.Counters.GetValueOrDefault(ToolVar)!=1)
            return false;
        var ledger=p.WildCredits;
        int n=ledger?.Count??0;
        if(n>=Quantity || ledger!=null && (ledger.ContainsKey(-name) ||
            ledger.Any(k=>k.Value!=1 || !Species.Any(s=>-s.Name==k.Key))) ||
            p.Counters.GetValueOrDefault(ResultVar)!=n || p.Counters.GetValueOrDefault(CountVar)!=n)
            return false;
        (p.WildCredits??=[]).Add(-name,1);
        p.Counters[ResultVar]=p.Counters[CountVar]=n+1;
        return true;
    }
}

public sealed partial class RunService
{
    internal QuestOutcome CollectFieldItem(Operation op,int zone,int basis,int name,int level,
        long site,int generation,int tool,string receipt) =>
        store.Mutate(op,new {kind="field-collection",zone,basis,name,level,site,generation,tool,receipt},state=>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var rule=FieldCollection.Find(zone,basis,name,level,tool);
            if(rule==null || site<=0 || generation<0 || !Guid.TryParseExact(receipt,"N",out _) ||
                QRules().Catalog.Find(rule.Quest) is not {BatchRoute:true} def ||
                BatchProgressBlock(career,def,rule.Seq)!=null ||
                def.NextSeq(rule.Seq)!=rule.Next)
                return Refuse("collect",rule?.Quest??0,"batch-stage-invalid");
            var p=LogOf(career).Active[rule.Quest];
            if(!rule.Apply(p,basis,name)) return Refuse("collect",rule.Quest,"batch-wrong-target");
            if(p.WildCredits!.Count==rule.Quantity)
            {
                QuestRules.Advance(def,p);
                p.WildCredits=new() { [rule.Output]=rule.Quantity };
                p.Counters.Clear();
                p.Counters["UI8BH"]=rule.Quantity;
            }
            return new QuestOutcome("collect",rule.Quest,true,null,JournalView(rule.Quest,p),false,false,null,[],p.Slot);
        });
}
