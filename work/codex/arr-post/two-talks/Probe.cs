using System.Text.Json;
using Reimagined.Runs;
using Pair = Reimagined.Runs.TwoTalks.Receipt;
using Triple = Reimagined.Runs.ThreeTalks.Receipt;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/check.json"));
var q=book.Find(65855)!;
var rules=new QuestRules(book);
Pair a=new(65855,2,1002686,4037153,135,3,true), b=new(65855,2,1002713,4104708,135,4,true);
Triple[] later=[new(65855,1002689,4056584,135,24,true),new(65855,1002714,4104709,135,25,true),
                new(65855,1002715,4104711,135,26,true)];
int checks=0;
void Test(bool ok,string message)
{
    if (!ok) throw new Exception(message);
    checks++;
}
string Serialize(QuestProgress p)=>JsonSerializer.Serialize(p);
foreach (var (first,second,field) in new[]{(a,b,"UI8AL"),(b,a,"UI8BH")})
{
    var log=new ClientQuestLog();
    log.Active[q.Id]=new QuestProgress{Seq=2};
    Test(rules.Talk(log,q,first.Npc).Entry?.Seq==3,"baseline");
    var p=log.Active[q.Id]=new QuestProgress{Seq=2,Slot=11,Flags=5,AcceptJob=3};
    foreach (var e in new[]{first,second})
    {
        var saved=Serialize(p);
        Test(TwoTalks.Credit(q,p,e)=="off","off");
        Test(ThreeTalks.Credit(q,p,later[0],true)=="ineligible","wrong handler");
        foreach(var bad in new[]{e with {Quest=0},e with {Sequence=7},e with {Territory=0},
            e with {Instance=0},e with {Scene=99},e with {Npc=0},e with {Confirmed=false},
            e with {Npc=1002115, Scene=5},e with {Scene=e.Scene==3?4:3}})
            Test(TwoTalks.Credit(q,p,bad,true)!=null && Serialize(p)==saved,"wrong receipt");
        Test(TwoTalks.Credit(q,p,e,true)==null,"correct rejected");
        var after=Serialize(p);
        Test(TwoTalks.Credit(q,p,e,true)!=null && Serialize(p)==after,"duplicate changed");
        Test(rules.CompleteBlock(log,q,q.ReceiverNpc)=="not-ready","early report");
        Test(p.Slot==11 && p.Flags==5 && p.AcceptJob==3,"clobbered");
        if(e==first)
        {
            Test(p.Credited?.SetEquals([e.Npc])==true && p.Seq==2,"first");
            Test(p.Counters.Count==1 && p.Counters.GetValueOrDefault(field)==1,"counter");
            Test(p.VarBytes().Sum()==(field=="UI8AL"?1:16),"counter byte");
            p=log.Active[q.Id]=JsonSerializer.Deserialize<QuestProgress>(after)!;
            Test(TwoTalks.Credit(q,p,first,true)=="already-credited" && Serialize(p)==after,"reload duplicate");
        }
        else Test(p.Seq==3 && p.Credited==null && p.Counters.Count==0,"second");
    }
}
foreach(var p in new QuestProgress[]{new(){Seq=2,Credited=[123]},new(){Seq=2,Credited=[a.Npc]},
    new(){Seq=2,Counters={{"UI8AL",1}}},new(){Seq=2,Counters={{"UI8BL",1}}},
    new(){Seq=2,Credited=[a.Npc,b.Npc],Counters={{"UI8AL",1},{"UI8BH",1}}}})
{
    var before=Serialize(p);
    Test(TwoTalks.Credit(q,p,a,true)=="unknown-progress" && Serialize(p)==before,"invalid state");
}
// Independent Stage 7. No skipped stage counts as replayed.
var tail=new QuestProgress{Seq=7};
foreach(var e in later)
{
    var before=Serialize(tail);
    Test(TwoTalks.Credit(q,tail,a,true)=="ineligible" && Serialize(tail)==before,"stale pair");
    Test(ThreeTalks.Credit(q,tail,e,true)==null,"tail");
}
Test(tail.Seq==255 && tail.Counters.Count==0 && tail.Credited==null,"tail completion");
Console.WriteLine(JsonSerializer.Serialize(new {checks,orders=2,baseline=3,afterFirst=2,afterPair=3,independentTail=tail.Seq}));
