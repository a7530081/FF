using System.Text.Json;
using Reimagined.Runs;
using T=Reimagined.Runs.TwoDutyRoute;
using E=Reimagined.Runs.TwoDutyRoute.Evidence;
using Ticket=Reimagined.Runs.TwoDutyRoute.Ticket;
using Proof=Reimagined.Runs.GroupDialogue.Evidence;

const int id=68089;
const string actor="10";
var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var q=catalog.Find(id)!;
var next=catalog.Find(68498)!;
var rules=new QuestRules(catalog);
const string config="config/travel/flight.json",seals="data/original-client/proposals/flight-currents/seals.json";
int checks=0,serial=0,bad=0;
var travel=TravelCatalog.Load("data/original-client/travel");
var flight=new CurrentFlight(config,seals,travel.WithNativeCurrentTerritories(seals,true),true);
var disabled=new CurrentFlight(config,seals,travel);
void Wind(RunService svc,int count)
{
    var career=svc.ListCharacters("local").Single(x=>x.CharacterId==actor);
    var state=flight.Progress(career,621)!;
    Test(disabled.Progress(career,621)==null && state.Required==9 && state.Attuned==count,"wind count");
    Test(flight.AreaAllowsFlight(career,621,false)==false && flight.AreaAllowsFlight(career,621,true)==false,"no area unlock");
    Test(!career.AttunedAetherCurrentIds.Contains(2818158),"no physical attunement");
}
var plans=JsonSerializer.Deserialize<Group[]>(File.ReadAllBytes("plans.json"),options)!;
var group=plans.Single(s=>s.Quest==id && s.Seq==6);
var events=JsonSerializer.Deserialize<E[]>(File.ReadAllBytes("events.json"),options)!;
var progress=new List<int>();
void Test(bool ok,string why)
{
    if(!ok) throw new InvalidDataException(why);
    checks++;
}
Test(q.Previous.SequenceEqual([68088]) && q.Level==70 && next.Previous.SequenceEqual([68089]),"chain");
Test(q.InstanceCfcIds.ToHashSet().SetEquals([247,242,239]),"instances");
Test(q.Rewards.Gil==7500 && !q.Rewards.OptionalItems.Any() && !q.Rewards.Items.Any(),"gil");
var prior=new ClientQuestLog();
Test(rules.AcceptBlock(prior,q,"PLD",70,19)=="prerequisite","prev");
prior.Completed.Add(68088);
Test(rules.AcceptBlock(prior,q,"PLD",69,19)=="level","underlevel");
Test(rules.AcceptBlock(prior,q,"PLD",70,19)==null,"eligible");
Test(rules.AcceptBlock(prior,next,"PLD",90,19)=="prerequisite","premature follow");
foreach(var (seq,npc,area,level,scene) in new[]{(0,1021724,621,6870716,0),(255,1021728,635,6870806,57)})
{
    Test(T.Endpoint(seq,npc,area,level,scene,true,true) && !T.Endpoint(seq,npc,area,level,scene,true),"endpoint");
    Test(!T.Endpoint(seq,npc,area,level,scene,false,true),"cancel");
    Test(!T.Endpoint(seq,npc,area,level,scene+1,true,true),"adjacent");
    Test(!T.Endpoint(seq,1020356,621,6870785,scene,true,true),"same name");
}
IEnumerable<E> Wrong(E e)
{
    yield return e with { Quest=68088 };
    yield return e with { Seq=e.Seq==1?3:1 };
    yield return e with { Flag1=true };
    yield return e with { Flag1=null };
    yield return e with { Attempt=e.Attempt+1 };
    yield return e with { Owner="other" };
    yield return e with { Source=1023616 };
    yield return e with { Territory=0 };
    if(e.Duty is { } win)
    {
        yield return e with { Duty=null };
        yield return e with { Duty=win with { Won=false } };
        yield return e with { Duty=win with { InstanceContent=55 } };
        yield return e with { Duty=win with { Result=win.Result with { Owner="other" } } };
        yield return e with { Duty=win with { Registered=win.Registered with { Instance=0 } } };
        yield return e with { Duty=win with { Entered=win.Entered with { Instance=win.Registered.Instance+5 } } };
        yield return e with { Duty=win with { Result=win.Result with { Attempt=e.Attempt+1 } } };
        foreach(var (cfc,ic,territory) in new[]{(242,55,1145),(247,56,1146),(239,20045,679)})
        {
            if(cfc==win.Registered.Cfc) continue;
            var mismatch=win.Entered with {Cfc=cfc,Territory=territory};
            yield return e with {Territory=territory,Duty=new(mismatch,mismatch,mismatch,ic,true)};
        }
    }
    if(e.ObservedArea)
    {
        yield return e with { ObservedArea=false };
        yield return e with { Territory=e.Seq==2?621:727 };
        yield return e with { Kind=0 };
        yield return e with { Source=5010000 };
    }
    if(e.SceneConfirmed)
    {
        yield return e with { SceneConfirmed=false };
        yield return e with { Scene=e.Seq==5?45:16 };
        yield return e with { Scene=57,Source=1021728,Territory=635,Level=6870806 };
        yield return e with { PriorCounter=1 };
        yield return e with { PriorCounter=null };
    }
}
foreach(var e in events)
{
    var log=new ClientQuestLog();
    var p=log.Active[id]=new QuestProgress{Seq=e.Seq,AcceptJob=19};
    string before=JsonSerializer.Serialize(p);
    foreach(int c in new[]{247,239,242})
        Test(!rules.DutyCleared(log,c).Any() && JsonSerializer.Serialize(p)==before,"CFC by itself");
    Test(T.Credit(q,p,actor,e.Attempt,e)=="off","default");
    foreach(var invalid in Wrong(e))
    {
        Test(T.Credit(q,p,actor,e.Attempt,invalid,true)!=null && JsonSerializer.Serialize(p)==before,"tamper "+e.Seq);
        bad++;
    }
    Test(T.Credit(q,p,actor,e.Attempt,e,true)==null && p.Seq==(e.Seq==7?255:e.Seq+1),"positive");
    Test(T.Credit(q,p,actor,e.Attempt,e,true)!=null,"repeat");
}
RunService Open()
{
    var s=new RunService(JobData.LoadManifest("data/jobs"),Path.GetFullPath("synthetic.json"));
    s.AttachQuests(catalog);
    s.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
    return s;
}
Operation Op()=>new($"case-{++serial}","local",actor);
long start;
using(var svc=Open())
{
    svc.CreateCharacter(Op(),"GLA");
    svc.PriorForReplay(Op(),q.Previous.ToArray());
    start=svc.GetInventorySnapshot(Op()).Gil;
    Wind(svc,0);
    Test(T.Endpoint(0,q.IssuerNpc,621,6870716,0,true,true),"issuer");
    var accepted=svc.QuestAccept(Op(),id,q.IssuerNpc);
    Test(accepted.Entry?.Seq==1,"service accept "+accepted.Reason);
    progress.Add(1);
}
void Advance(E e)
{
    using var s=Open();
    Test(s.GetQuestSnapshot(Op()).Active.Single().Seq==e.Seq,"reopen");
    Test(!s.QuestComplete(Op(),id,q.ReceiverNpc,0).Accepted,"early");
    Test(!s.TwoDutyStage(Op(),e.Attempt,e).Accepted,"off request");
    Test(!s.TwoDutyStage(Op(),e.Attempt,e with {Flag1=null},true).Accepted,"missing flag");
    Test(s.GetInventorySnapshot(Op()).Gil==start,"early payment");
    var ticket=Op();
    var ack=s.TwoDutyStage(ticket,e.Attempt,e,true);
    int expected=e.Seq==7?255:e.Seq+1;
    Test(ack.Accepted && ack.Entry?.Seq==expected,"service rejection "+ack.Reason);
    Test(s.TwoDutyStage(ticket,e.Attempt,e,true).Entry?.Seq==expected,"original retry");
    Test(!s.TwoDutyStage(Op(),e.Attempt,e,true).Accepted,"new retry");
    progress.Add(expected);
}
foreach(var e in events.Where(x=>x.Seq<=5))Advance(e);
int count=0;
foreach(var who in group.Members.Reverse())
{
    using var svc=Open();
    var entry=svc.GetQuestSnapshot(Op()).Active.Single();
    Test(entry.Seq==6 && entry.Counters.Count==count,"resume talk");
    var obs=new TalkPredicate.Sample(actor,100+count,id,6,who.Npc,who.Counter,0,who.Bit,false);
    var proof=new Proof(new(id,6,who.Npc,who.Level,who.Territory,who.Scene,true,who.Bound,who.Created,obs));
    Test(!svc.GroupDialogueConfirmed(Op(),99+count,proof,true).Accepted,"stale");
    var ack=svc.GroupDialogueConfirmed(Op(),100+count,proof,true);
    count++;
    Test(ack.Accepted && ack.Entry?.Seq==(count==4?7:6),"group "+ack.Reason);
    progress.Add(ack.Entry!.Seq);
}
Advance(events.Single(e=>e.Seq==7));
long change;
using(var svc=Open())
{
    Wind(svc,0);
    Test(!svc.QuestComplete(Op(),id,1020356,0).Accepted,"earlier Lyse");
    Test(T.Endpoint(255,q.ReceiverNpc,635,6870806,57,true,true),"endpoint");
    var ticket=Op();
    var result=svc.QuestComplete(ticket,id,q.ReceiverNpc,0);
    Test(result.Accepted && result.Cleared && result.Reward?.Gil==7500,"completion "+result.Reason);
    Test(svc.QuestComplete(ticket,id,q.ReceiverNpc,0).Accepted,"receipt");
    Test(!svc.QuestComplete(Op(),id,q.ReceiverNpc,0).Accepted,"duplicate");
    change=svc.GetInventorySnapshot(Op()).Gil-start;
    Test(change==7500,"net cash");
    Wind(svc,1);
}
using(var svc=Open())
{
    Wind(svc,1);
    var end=svc.GetQuestSnapshot(Op());
    Test(end.Completed.Contains(id) && !end.Active.Any() && svc.GetInventorySnapshot(Op()).Gil-start==7500,"final reload");
    var following=svc.QuestAccept(Op(),next.Id,next.IssuerNpc);
    Test(following.Accepted,"next admission "+following.Reason);
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,bad,progress,change,following=next.Id,zone=621,current=2818158,attuned=1,required=9}));
record Person(int Npc,int Level,int Territory,int Scene,string Counter,int Bit,int[] Bound,int[] Created);
record Group(int Quest,int Seq,int After,Person[] Members);
