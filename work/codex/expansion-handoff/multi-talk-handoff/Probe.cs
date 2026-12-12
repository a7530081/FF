using Reimagined.Runs;
using System.Text.Json;
using Event=Reimagined.Runs.CheckedConversation.Receipt;
using Proof=Reimagined.Runs.GroupDialogue.Evidence;
using Sample=Reimagined.Runs.TalkPredicate.Sample;
using Gate=Reimagined.Runs.GroupDialogue;

var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var plans=JsonSerializer.Deserialize<Group[]>(File.ReadAllBytes("plans.json"),options)!;
var roles=JsonSerializer.Deserialize<Dictionary<int,int[]>>(File.ReadAllBytes("roles.json"),options)!;
var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var rules=new QuestRules(catalog);
int checks=0,orders=0,acceptedStages=0,blocked=0,acceptedTargets=0,rejectedTargets=0;
void Test(bool ok,string why)
{
    if(!ok) throw new InvalidDataException(why);
    checks++;
}
string Text(QuestProgress p)=>JsonSerializer.Serialize(p);
IEnumerable<Person[]> Orders(Person[] people)
{
    if(people.Length==0) { yield return []; yield break; }
    foreach(var p in people)
        foreach(var tail in Orders(people.Where(x=>x.Npc!=p.Npc).ToArray()))
            yield return [p,..tail];
}
Proof Receipt(Group g,Person p,string actor,long version)
{
    var sample=new Sample(actor,version,g.Quest,g.Seq,p.Npc,p.Counter,0,p.Bit,false);
    var talk=new Event(g.Quest,g.Seq,p.Npc,p.Level,p.Territory,p.Scene,true,p.Bound,p.Created,sample);
    return new Proof(talk,g.Quest==66711);
}
var all=new HashSet<(int,int)>();
Test(catalog.Quests.Count==5239 && roles.Count==17,"catalog");
foreach(var q in catalog.Quests.Values)
    foreach(var s in q.Steps)
        if(Gate.Covers(q.Id,s.Seq))all.Add((q.Id,s.Seq));
Test(all.SetEquals(plans.Select(p=>(p.Quest,p.Seq)).Append((67159,2))),"exact routing");
foreach(var (id,jobs) in roles)
    for(int i=0;i<=43;i++) Test(Gate.DirectRole(id,i)==jobs.Contains(i),"job");
foreach(var g in plans)
{
    int id=g.Quest;
    var q=catalog.Find(id)!;
    var job=roles[id].First();
    string? refusal=id switch {66614=>"scene-open",69987=>"effect-observation-required",67189 or 68816=>"item-observation-required",_=>null};
    if(refusal!=null)
    {
        blocked++;
        foreach(var m in g.Members)
        {
            var p=new QuestProgress {Seq=g.Seq,AcceptJob=job};
            var saved=Text(p);
            var data=Receipt(g,m,"one",1);
            // A claimed positive scene number cannot turn an unresolved stage into a usable contact.
            foreach(var n in new[]{m.Scene,0,16,17,18,42})
            {
                var supplied=data with {Talk=data.Talk with {Scene=n}};
                Test(Gate.Credit(q,p,"one",1,supplied,true)==refusal && Text(p)==saved,"open");
            }
            rejectedTargets++;
        }
        continue;
    }
    acceptedStages++;
    acceptedTargets+=g.Members.Length;
    foreach(var order in Orders(g.Members))
    {
        var p=new QuestProgress {Seq=g.Seq,AcceptJob=job};
        var log=new ClientQuestLog();
        log.Active[id]=p;
        int version=0;
        foreach(var m in order)
        {
            var proof=Receipt(g,m,"one",version);
            var e=proof.Talk;
            var before=Text(p);
            Test(Gate.Credit(q,p,"one",version,proof)=="off","disabled");
            Test(Gate.Credit(q,p,"two",version,proof,true)!=null,"wrong actor");
            Test(Gate.Credit(q,p,"one",version+1,proof,true)!=null,"stale");
            foreach(var bad in new[]{e with {Successful=false},e with {Scene=0},e with {Instance=1},
                e with {Before=null},e with {Before=e.Before! with { Value=null }},
                e with {Before=e.Before! with { Value=true }},e with {Before=e.Before! with { Bit=0 }},
                e with {Before=e.Before! with { Field="UI8ZZ" }},e with {Before=e.Before! with { Count=1 }}})
                Test(Gate.Credit(q,p,"one",version,proof with {Talk=bad},true)!=null && Text(p)==before,"bad evidence");
            if(id==66711)Test(Gate.Credit(q,p,"one",version,proof with {InMainArea=false},true)!=null,"room");
            var reason=Gate.Credit(q,p,"one",version,proof,true);
            Test(reason==null,$"accepted {id}/{m.Npc} {reason}");
            string updated=Text(p);
            Test(Gate.Credit(q,p,"one",version,proof,true)!=null && Text(p)==updated,"already recorded");
            version++;
            if(version<g.Members.Length)
            {
                Test(p.Seq==g.Seq && p.Counters.Count==version && p.Counters[m.Counter]==1,"premature");
                p=log.Active[id]=JsonSerializer.Deserialize<QuestProgress>(updated)!;
                Test(rules.CompleteBlock(log,q,q.ReceiverNpc)=="not-ready","early payment");
            }
            else Test(p.Seq==g.After && p.Credited==null && p.Counters.Count==0,"transition");
        }
        orders++;
    }
}
Test(acceptedStages==14 && blocked==4 && orders==340 && acceptedTargets==46 && rejectedTargets==10,"coverage "+orders);
int serial=0;
var tested=new List<int>();
RunService Open()
{
    var s=new RunService(JobData.LoadManifest("data/jobs"),Path.GetFullPath("synthetic.json"));
    s.AttachQuests(catalog);
    s.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
    return s;
}
foreach(int id in new[]{66245,66433,66711,67159,69928})
{
    var group=plans.Single(x=>x.Quest==id);
    var q=catalog.Find(id)!;
    string hero="test-"+id;
    Operation New()=>new($"cmd-{++serial}","test-only",hero);
    using(var svc=Open())
    {
        svc.CreateCharacter(New(),"GLA");
        svc.PriorForReplay(New(),q.Previous.ToArray());
        var start=svc.QuestAccept(New(),id,q.IssuerNpc);
        Test(start.Entry?.Seq==1,$"start {id} {start.Reason}");
        var first=Receipt(group,group.Members[0],hero,1);
        Test(!svc.GroupDialogueConfirmed(New(),1,first).Accepted,"off");
        var on=first with {Talk=first.Talk with { Before=first.Talk.Before! with { Value=true } }};
        Test(!svc.GroupDialogueConfirmed(New(),1,on,true).Accepted,"flag");
        var op=New();
        Test(svc.GroupDialogueConfirmed(op,1,first,true).Entry?.Seq==1,"first");
        Test(svc.GroupDialogueConfirmed(op,1,first,true).Entry?.Seq==1,"same receipt");
    }
    using(var svc=Open())
    {
        Test(svc.GetQuestSnapshot(New()).Active.Single().Counters.Count==1,"reopen");
        Test(!svc.GroupDialogueConfirmed(New(),2,Receipt(group,group.Members[0],hero,2),true).Accepted,"duplicate");
        for(int i=1;i<group.Members.Length;i++)
        {
            var answer=svc.GroupDialogueConfirmed(New(),i+1,Receipt(group,group.Members[i],hero,i+1),true);
            Test(answer.Entry?.Seq==(i+1==group.Members.Length?group.After:1),"count");
        }
        if(id==67159)
        {
            var proof=new Proof(new Event(id,2,1012077,5814707,400,10,true,[],[],null),false,823);
            Test(!svc.GroupDialogueConfirmed(New(),6,proof with {CompletedCutscene=0},true).Accepted,"missing");
            Test(svc.GroupDialogueConfirmed(New(),6,proof,true).Entry?.Seq==255,"cutscene");
        }
        Test(svc.GetQuestSnapshot(New()).Active.Single().Seq==(id==69928?2:255),"end");
        tested.Add(id);
    }
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,acceptedStages,blocked,acceptedTargets,rejectedTargets,orders,tested}));
record Person(int Npc,int Level,int Territory,int Scene,string Counter,int Bit,int[] Bound,int[] Created);
record Group(int Quest,int Seq,int After,Person[] Members);
