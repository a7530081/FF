using System.Text.Json;
using Reimagined.Runs;
using Event = Reimagined.Runs.CheckedConversation.Receipt;
using Rule = Reimagined.Runs.CheckedConversation;
using Readout = Reimagined.Runs.TalkPredicate.Sample;

var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var groups=JsonSerializer.Deserialize<Dictionary<int,Group>>(File.ReadAllBytes("groups.json"),options)!;
var original=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/before.json"));
var updated=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/updated.json"));
var originalRules=new QuestRules(original);
var rules=new QuestRules(updated);
int checks=0,orders=0,messages=0,idx=0;
void Test(bool value,string reason)
{
    if(!value) throw new InvalidDataException(reason);
    checks++;
}
IEnumerable<int[]> Orders(int[] left)
{
    if(left.Length==0) {yield return [];yield break;}
    foreach(int i in left)
        foreach(var suffix in Orders(left.Where(k=>k!=i).ToArray()))
            yield return [i,..suffix];
}
string Json(QuestProgress p)=>JsonSerializer.Serialize(p);
var reports=new List<object>();
RunService Open()
{
    var svc=new RunService(JobData.LoadManifest("data/jobs"),Path.GetFullPath("synthetic.json"));
    svc.AttachQuests(updated);
    svc.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
    return svc;
}
foreach(var (id,g) in groups)
{
    var old=original.Find(id)!;
    var q=updated.Find(id)!;
    string owner="p"+id;
    Operation Op()=>new($"r-{++idx}","offline",owner);
    Event From(Person p,int rev)=>new(id,g.Seq,p.Npc,p.Level,p.Territory,p.Scene,true,p.Bound,p.Created,
        new Readout(owner,rev,id,g.Seq,p.Npc,p.Counter,0,p.Bit,false));
    var baseline=new ClientQuestLog();
    baseline.Active[id]=new QuestProgress {Seq=g.Seq};
    Test(originalRules.Talk(baseline,old,g.People[0].Npc).Entry?.Seq==g.Next,"earlier single target");
    Test(q.Step(g.Seq)!.Qty==1 && q.NextSeq(g.Seq)==g.Next,"definition");
    int job=id==67248?31:19;
    foreach(int j in Enumerable.Range(0,43))
    {
        var start=new QuestProgress {Seq=g.Seq,AcceptJob=j};
        bool expected=id==67248?j==31:j>0&&j<=7 || j>=19&&j<=42&&j!=36;
        Test((Rule.Credit(q,start,owner,0,From(g.People[0],0),true)==null)==expected,"category");
    }
    int n=0;
    foreach(var path in Orders(Enumerable.Range(0,g.People.Length).ToArray()))
    {
        var log=new ClientQuestLog();
        var p=log.Active[id]=new QuestProgress{Seq=g.Seq,AcceptJob=job,Slot=11,Flags=2};
        var hit=new HashSet<string>();
        var bytes=new int[6];
        int rev=0;
        foreach(int i in path)
        {
            var who=g.People[i];
            var e=From(who,rev);
            var before=Json(p);
            Test(Rule.Credit(q,p,owner,rev,e)=="off","default");
            var obs=e.Before!;
            foreach(var wrong in new[]{e with { Successful=false },e with { Quest=0 },e with { Npc=0 },e with { Sequence=0 },
                e with { Instance=who.Marker==who.Level?0:who.Marker },e with { Territory=0 },e with { Scene=-1 },
                e with { BoundLevels=[1] },e with { CreatedBases=[1] },e with { Before=null },
                e with { Before=obs with { Owner="other" } },e with { Before=obs with { Value=true } },
                e with { Before=obs with { Value=null } },e with { Before=obs with { Revision=rev+1 } },
                e with { Before=obs with { Bit=9 } },e with { Before=obs with { Count=1 } }})
                Test(Rule.Credit(q,p,owner,rev,wrong,true)!=null && Json(p)==before,"bad receipt");
            foreach(int wrongScene in who.Excluded)
                Test(Rule.Credit(q,p,owner,rev,e with { Scene=wrongScene },true)!=null && Json(p)==before,"wrong conversation");
            var why=Rule.Credit(q,p,owner,rev,e,true);
            Test(why==null,$"{id}/{i}: {why}");
            messages++;
            hit.Add(who.Counter);
            var after=Json(p);
            Test(Rule.Credit(q,p,owner,rev,e,true)!=null && Json(p)==after,"double credit");
            Test(p.Slot==11 && p.Flags==2 && p.AcceptJob==job,"unrelated progress");
            if(hit.Count<g.People.Length)
            {
                int k=Array.IndexOf(QuestCatalog.CounterNames,who.Counter);
                bytes[k/2]|=1<<(4*(k%2));
                Test(p.VarBytes().SequenceEqual(bytes),"counter");
                Test(p.Seq==g.Seq && p.Counters.Count==hit.Count && p.Credited?.Count==hit.Count,"advance");
                p=log.Active[id]=JsonSerializer.Deserialize<QuestProgress>(after)!;
                Test(rules.CompleteBlock(log,q,q.ReceiverNpc)=="not-ready","premature");
            }
            else Test(p.Seq==g.Next && p.Credited==null && p.Counters.Count==0,"transition");
            rev++;
        }
        orders++;
        n++;
    }
    var run="seeded";
    var prefix=new List<int>();
    if(id!=67248)
    {
        using(var svc=Open())
        {
            svc.CreateCharacter(Op(),"GLA");
            svc.PriorForReplay(Op(),q.Previous.ToArray());
            var accepted=svc.QuestAccept(Op(),id,q.IssuerNpc);
            Test(accepted.Accepted,"accept "+id+" "+accepted.Reason);
            int now=accepted.Entry!.Seq;
            while(now<g.Seq && q.Step(now) is {Type:"talk",TargetNpcs.Count:1} step)
            {
                var next=svc.QuestTalk(Op(),id,step.TargetNpcs.Single());
                Test(next.Accepted && next.Entry!.Seq>now,"prelude");
                prefix.Add(now);
                now=next.Entry!.Seq;
            }
            if(now==g.Seq)
            {
                run="replayed";
                var e=From(g.People[0],1);
                Test(!svc.CheckedConversationConfirmed(Op(),1,e).Accepted,"service off");
                Test(!svc.CheckedConversationConfirmed(Op(),2,e,true).Accepted,"stale interaction");
                var token=Op();
                Test(svc.CheckedConversationConfirmed(token,1,e,true).Entry?.Seq==g.Seq,"first at service");
                Test(svc.CheckedConversationConfirmed(token,1,e,true).Entry?.Seq==g.Seq,"cached receipt");
            }
            else run="prefix blocked at "+now;
        }
        if(run=="replayed")
        {
            using var reopened=Open();
            Test(reopened.GetQuestSnapshot(Op()).Active.Single().Counters.Count==1,"reload");
            Test(!reopened.CheckedConversationConfirmed(Op(),2,From(g.People[0],2),true).Accepted,"fresh duplicate");
            for(int i=1;i<g.People.Length;i++)
            {
                var outcome=reopened.CheckedConversationConfirmed(Op(),i+1,From(g.People[i],i+1),true);
                Test(outcome.Accepted && outcome.Entry?.Seq==(i==g.People.Length-1?g.Next:g.Seq),"service move");
            }
            Test(reopened.GetQuestSnapshot(Op()).Active.Single().Seq==g.Next,"endpoint");
        }
    }
    else run="pure MCH 31 only";
    reports.Add(new {id,orders=n,run,prefix,seq=g.Seq,next=g.Next});
}
Test(orders==74 && groups.Count==7,"total");
Console.WriteLine(JsonSerializer.Serialize(new {checks,orders,messages,reports}));
record Person(int Npc,int Level,int Marker,int Territory,int Scene,string Counter,int Bit,int[] Bound,int[] Created,int[] Excluded);
record Group(int Seq,int Next,Person[] People);
