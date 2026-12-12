namespace Reimagined.Runs;

public sealed partial class RunService
{
    public sealed record StarterHunt(int NameId,int BaseId,string Counter,int Count,int[] Zones);
    public sealed record StarterClass(string Job,int Quest,int Guild,int Join,int Follow,int Issuer,int Mentor,int Receiver,
        int[] Scenes,StarterHunt[] Hunts);
    public static StarterClass? StarterRoute(string job,bool enabled=false) => !enabled?null:job switch {
        "GLA"=>new("GLA",65789,65713,65821,65822,1002277,1001739,1001739,[0,1,5],[new(262,351,"UI8AL",3,[140,141]),new(632,385,"UI8BH",3,[141]),new(318,205,"UI8BL",3,[141])]),
        "PGL"=>new("PGL",66069,65714,66068,66089,1001286,1003817,1003817,[0,3,4],[new(262,351,"UI8AL",3,[140,141]),new(632,385,"UI8BH",3,[141]),new(318,205,"UI8BL",3,[141])]),
        "MRD"=>new("MRD",65847,65715,65846,65848,1000926,1000927,1000927,[0,3,4],[new(417,347,"UI8AL",2,[134,135]),new(392,338,"UI8BH",2,[134]),new(49,49,"UI8BL",1,[134,135,140,148,154])]),
        "LNC"=>new("LNC",65559,65716,65668,65754,1000251,1000254,1000254,[0,1,2],[new(37,37,"UI8AL",3,[148,154]),new(49,49,"UI8BH",3,[134,135,140,148,154]),new(47,47,"UI8BL",3,[148])]),
        "ARC"=>new("ARC",65557,65717,65667,65755,1000197,1000200,1000200,[0,1,2],[new(37,37,"UI8AL",3,[148,154]),new(49,49,"UI8BH",3,[134,135,140,148,154]),new(47,47,"UI8BL",3,[148])]),
        "CNJ"=>new("CNJ",65558,65718,65669,65747,1000323,1000692,1000692,[0,1,2],[new(37,37,"UI8AL",3,[148,154]),new(49,49,"UI8BH",3,[134,135,140,148,154]),new(47,47,"UI8BL",3,[148])]),
        "THM"=>new("THM",65881,65719,65880,65882,1002279,1001709,1001708,[0,3,4],[new(262,351,"UI8AL",3,[140,141]),new(632,385,"UI8BH",3,[141]),new(318,205,"UI8BL",3,[141])]),
        "ACN"=>new("ACN",65989,65987,65988,65990,1000895,1000909,1000909,[0,2,3],[new(417,347,"UI8AL",3,[134,135]),new(563,324,"UI8BH",3,[135]),new(49,49,"UI8BL",3,[134,135,140,148,154])]),
        _=>null
    };

    // The caller supplies the actual job and one operation per successful scene or credited death.
    // Do not additionally call the unguarded quest methods for the same observation.
    public QuestOutcome StarterVisit(Operation op,string job,int stage,int npc,int scene,bool? succeeded,bool enabled=false)
    {
        var plan=StarterRoute(job,enabled);
        if(plan==null || succeeded!=true)return Refuse("starter",plan?.Quest??0,"unconfirmed");
        int index=stage switch {0=>0,1=>1,255=>2,_=>-1};
        if(index<0 || plan.Scenes[index]!=scene || npc!=(index==0?plan.Issuer:index==1?plan.Mentor:plan.Receiver))
            return Refuse("starter",plan.Quest,"wrong-visit");
        if(QRules().Catalog.Find(plan.Quest) is not {Level:1} q || q.StartClassJobId!=QuestCatalog.ClassJobIds.GetValueOrDefault(job)
           || q.Rewards.ExpFactor!=400 || q.Rewards.OptionalItems.Count!=0 ||
           q.Rewards.Items.Any(x=>ItemRules().Items.Find(x.ItemId)==null))
            return Refuse("starter",plan.Quest,"catalog-mismatch");
        return stage switch {
            0=>QuestAccept(op,q.Id,npc),
            1=>QuestTalk(op,q.Id,npc),
            _=>QuestComplete(op,q.Id,npc,-1)
        };
    }

    public QuestOutcome StarterDefeat(Operation op,string job,int nameId,int baseId,int zone,long deathId,bool? credited,bool enabled=false)
    {
        var plan=StarterRoute(job,enabled);
        if(plan==null || credited!=true || deathId<=0 ||
           plan.Hunts.SingleOrDefault(x=>x.NameId==nameId && x.BaseId==baseId && x.Zones.Contains(zone)) is not {} target)
            return Refuse("starter",plan?.Quest??0,"unconfirmed-death");
        return store.Mutate(op,new {kind="starter-death",op.CharacterId,job,nameId,baseId,zone,deathId},state=>{
            var c=Own(state,op);
            var rules=QRules();
            var log=LogOf(c);
            if(c.SelectedJobId!=job || c.OriginalClass!=job ||
               !log.Active.TryGetValue(plan.Quest,out var p) || p.Seq!=2 ||
               rules.Catalog.Find(plan.Quest)?.Step(2) is not {Type:"kill"} step ||
               !step.Kills.Any(x=>x.BNpcNameId==nameId && x.Counter==target.Counter && x.Qty==target.Count && !x.IsEventEnemy) ||
               p.Counters.GetValueOrDefault(target.Counter)>=target.Count || p.Credited?.Contains(deathId)==true)
                return Refuse("starter",plan.Quest,"wrong-step-or-duplicate");
            (p.Credited??=[]).Add(deathId);
            var entries=rules.Kill(log,nameId);
            var main=entries.Single(x=>x.QuestId==plan.Quest).Entry;
            return new QuestOutcome("starter",plan.Quest,true,null,main,false,false,null,entries.Select(x=>x.Entry).ToList(),main.Slot);
        });
    }
}
