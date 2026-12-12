using System.Text.Json;
using Reimagined.Runs;
using Receipt = Reimagined.Runs.MogDialogues.Receipt;

const int id=67159;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/catalog.json"));
var published=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/playable.json"));
var q=book.Find(id)!;
var rules=new QuestRules(book);
int checks=0,orders=0,tests=0;
void Check(bool value,string reason)
{
    if(!value) throw new InvalidDataException(reason);
    checks++;
}
Check(published.Find(id)==null && book.Quests.Count==94 && q.Previous.SequenceEqual([67156,67157,67158]),"book");
using var doc=JsonDocument.Parse(File.ReadAllBytes("proof.json"));
var contacts=doc.RootElement.GetProperty("contacts").EnumerateArray().Select(t=>{
    int scene=t.GetProperty("scene").GetInt32();
    var e=new Receipt(id,1,t.GetProperty("npc").GetInt32(),t.GetProperty("level").GetInt32(),400,scene,true,0,
                      scene==5?5888314:0,scene==5?5888313:0);
    return (e,key:t.GetProperty("counter").GetString()!,alt:t.GetProperty("alternate").GetInt32());
}).ToArray();
Receipt take=new(id,0,1012077,5814707,400,0,true), finish=new(id,255,1012078,5814708,400,11,true);
Receipt movie=new(id,2,1012077,5814707,400,10,true,823);
foreach(var endpoint in new[]{take,finish})
{
    Check(!MogDialogues.Endpoint(endpoint) && MogDialogues.Endpoint(endpoint,true),"off");
    foreach(var bad in new[]{endpoint with { Successful=false },endpoint with { Placement=1 },endpoint with { Scene=1 },
                endpoint with { Sequence=1 },endpoint with { Quest=67160 },endpoint with { Npc=1013586 }})
        Check(!MogDialogues.Endpoint(bad,true),"wrong endpoint");
}
var original=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/proposals/hw-300-definitions.json"));
var unpatched=original.Find(id)!;
Check(unpatched.Step(1)!.Qty==0 && q.Step(1)!.Qty==1,"counter upgrade");
var originalLog=new ClientQuestLog();
originalLog.Active[id]=new QuestProgress {Seq=1};
Check(new QuestRules(original).Talk(originalLog,unpatched,contacts[0].e.Npc).Entry?.Seq==2,"reproduce original");
var baseline=new ClientQuestLog();
baseline.Active[id]=new QuestProgress {Seq=1};
Check(rules.Talk(baseline,q,contacts[0].e.Npc).Entry?.Seq==2,"reproduce first-person jump");
for(int mask=0;mask<8;mask++)
{
    var prior=new ClientQuestLog();
    for(int n=0;n<3;n++) if((mask&(1<<n))!=0)prior.Completed.Add(q.Previous[n]);
    Check(rules.AcceptBlock(prior,q,"PLD",54,19)==(mask==7?null:"prerequisite"),"required set");
}
IEnumerable<int[]> Orders(int[] remaining)
{
    if(remaining.Length==0) {yield return [];yield break;}
    foreach(int n in remaining)
        foreach(var suffix in Orders(remaining.Where(k=>k!=n).ToArray()))
            yield return [n,..suffix];
}
string Text(QuestProgress p)=>JsonSerializer.Serialize(p);
var distinct=new HashSet<string>();
foreach(var order in Orders([0,1,2,3,4]))
{
    Check(distinct.Add(string.Join(",",order)),"duplicate permutation");
    var log=new ClientQuestLog();
    log.Completed.UnionWith(q.Previous);
    var (p,entry)=rules.Accept(log,q,19);
    Check(entry.Seq==1,"start");
    int count=0;
    var expected=new int[6];
    foreach(int i in order)
    {
        var (e,key,other)=contacts[i];
        var before=Text(p);
        Check(MogDialogues.Credit(q,p,e)=="off","implicit enable");
        foreach(var bad in new[]{e with { Quest=0 },e with { Sequence=2 },e with { Scene=other },
            e with { Scene=7 },e with { Placement=e.Placement+1 },e with { Territory=1 },e with { Npc=1013591 },
            e with { Successful=false }, e with {CompletedCutscene=823},e with { BoundActor0=5888313,BoundActor1=5888314 },movie})
            Check(MogDialogues.Credit(q,p,bad,true)!=null && Text(p)==before,"invalid receipt");
        Check(MogDialogues.Credit(q,p,e,true)==null,"contact");
        tests++;
        var after=Text(p);
        Check(MogDialogues.Credit(q,p,e,true)!=null && Text(p)==after,"duplicate after credit");
        int pos=Array.IndexOf(QuestCatalog.CounterNames,key);
        expected[pos/2]|=1<<(4*(pos%2));
        if(++count<5)
        {
            Check(p.Seq==1 && p.Credited?.Count==count && p.Counters.Count==count,"count");
            Check(p.VarBytes().SequenceEqual(expected) && p.VarBytes()[5]==0,"stale route mask");
            p=log.Active[id]=JsonSerializer.Deserialize<QuestProgress>(after)!;
            Check(MogDialogues.Credit(q,p,e,true)=="already-credited" && Text(p)==after,"repeat after reload");
        }
        else Check(p.Seq==2 && p.Credited==null && p.Counters.Count==0,"handover");
        Check(rules.CompleteBlock(log,q,q.ReceiverNpc)=="not-ready","premature report");
    }
    var last=Text(p);
    foreach(var bad in new[]{movie with { Successful=false },movie with {CompletedCutscene=0},movie with {Scene=9},
            movie with {Npc=1012078},movie with {Placement=5814708},movie with {CompletedCutscene=822}})
        Check(MogDialogues.Credit(q,p,bad,true)!=null && Text(p)==last,"wrong movie");
    Check(MogDialogues.Credit(q,p,movie,true)==null && p.Seq==255 && rules.CompleteBlock(log,q,q.ReceiverNpc)==null,"report");
    orders++;
}
Check(orders==120 && tests==600,"missing permutations");
foreach(var p in new QuestProgress[]{new(){Seq=1,Credited=[1013586]},new(){Seq=1,Credited=[1013591]},
    new(){Seq=1,Counters={{"UI8CL",1}}},new(){Seq=1,Counters={{"UI8FL",8}}},
    new(){Seq=1,Credited=[1013586],Counters={{"UI8CL",2}}}})
{
    var before=Text(p);
    Check(MogDialogues.Credit(q,p,contacts[1].e,true)=="unknown-progress" && Text(p)==before,"unrecognized progress");
}
int index=0;
Operation New(string actor="one")=>new($"test-{++index}","offline",actor);
RunService Open()
{
    var s=new RunService(JobData.LoadManifest("data/jobs"),Path.GetFullPath("isolated.json"));
    s.AttachQuests(book);
    s.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
    return s;
}
long start;
var route=new[]{0,1,3,2,4};
using(var svc=Open())
{
    svc.CreateCharacter(New(),"GLA");
    svc.CreateCharacter(New("two"),"GLA");
    Check(svc.QuestAccept(New(),id,take.Npc).Reason=="level","level");
    svc.PriorForReplay(New(),q.Previous.ToArray());
    start=svc.GetInventorySnapshot(New()).Gil;
    Check(MogDialogues.Endpoint(take,true) && svc.QuestAccept(New(),id,take.Npc).Entry?.Seq==1,"service start");
    Check(!svc.MogDialogueConfirmed(New(),contacts[0].e).Accepted,"default enable");
    Check(!svc.MogDialogueConfirmed(New("two"),contacts[0].e,true).Accepted,"foreign");
    foreach(int i in route.Take(2))
    {
        var op=New();
        var e=contacts[i].e;
        var answer=svc.MogDialogueConfirmed(op,e,true);
        Check(answer.Accepted && answer.Entry?.Seq==1,"first two");
        Check(svc.MogDialogueConfirmed(op,e,true).Entry?.Seq==1,"same receipt");
    }
}
long change;
using(var svc=Open())
{
    var first=svc.GetQuestSnapshot(New()).Active.Single();
    Check(first.Seq==1 && first.Counters.Count==2,"service reload");
    Check(!svc.MogDialogueConfirmed(New(),contacts[0].e,true).Accepted,"duplicate on restart");
    Check(!svc.QuestComplete(New(),id,finish.Npc,0).Accepted,"early completion");
    foreach(int i in route.Skip(2))
        Check(svc.MogDialogueConfirmed(New(),contacts[i].e,true).Entry?.Seq==(i==4?2:1),"last three");
    Check(!svc.MogDialogueConfirmed(New(),movie with {CompletedCutscene=0},true).Accepted,"early cutscene");
    Check(svc.MogDialogueConfirmed(New(),movie,true).Entry?.Seq==255,"movie confirmation");
    Check(svc.GetInventorySnapshot(New()).Gil==start && MogDialogues.Endpoint(finish,true),"no early award");
    var op=New();
    var payment=svc.QuestComplete(op,id,finish.Npc,0);
    Check(payment.Accepted && payment.Cleared && payment.Reward?.Gil==485,"award");
    Check(svc.QuestComplete(op,id,finish.Npc,0).Accepted && !svc.QuestComplete(New(),id,finish.Npc,0).Accepted,"already paid");
    change=svc.GetInventorySnapshot(New()).Gil-start;
    var log=svc.GetQuestSnapshot(New());
    Check(change==485 && !log.Active.Any() && log.Completed.Contains(id),"net");
    var follow=book.Find(67160)!;
    var next=new ClientQuestLog();
    next.Completed.UnionWith(log.Completed);
    Check(follow.Previous.SequenceEqual([id]) && rules.AcceptBlock(next,follow,"PLD",60,19)==null,"next quest");
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,orders,tests,baselineAfterOne=2,serviceRoute=route,
    resumedAfter=2,cutsceneAssumed=823,netGil=change,unlockedByRules=67160}));
