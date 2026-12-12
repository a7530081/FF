using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;

var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var cases=JsonSerializer.Deserialize<Pair[]>(File.ReadAllBytes("paired.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
const string user="synthetic",actor="10";
int n=0,checks=0,rejected=0,opens=0,archiveReturns=0,twoSlots=0,direct=0,openSolo=0,trustBoundary=0;
var paths=new List<object>();
Operation Op()=>new($"double-{++n}",user,actor);
void Check(bool ok,string why)
{
    if(!ok)throw new InvalidDataException(why);
    checks++;
}
void Denied(S.Ack a,string why)
{
    Check(!a.Accepted && a.Entry==null && a.Checkpoint==null,why);
    rejected++;
}
foreach(var pair in cases)
{
    var b1=pair.First;
    var b2=pair.Second;
    int id=b1.Quest;
    var q=catalog.Find(id)!;
    var file=Path.GetFullPath($"isolated-{id}.json");
    long attempt=10000L+id;
    var a1=new S.Active(user,actor,id,attempt,101);
    var a2=a1 with {Instance=102};
    S.Result Evidence(Binding b,S.Active session)
    {
        var t=new S.Ticket(session,b.Stage,b.Cfc,b.Content,b.Zone);
        return new(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",b.Slot,true,true,false);
    }
    S.Arrival Area(Binding b,S.Active session)=>new(session,b.Stage+1,b.AreaSlot!.Value,1,5020000,b.Area!.Value,
        1,false,true,b.Zero?0:null);
    var e1=Evidence(b1,a1);
    var e2=Evidence(b2,a2);
    var r1=Area(b1,a1);
    var path=new List<int>();
    var archive=new Dictionary<(S.Active Session,string Operation),S.Win>();
    RunService Open()
    {
        var svc=new RunService(jobs,file);
        svc.AttachQuests(catalog);
        opens++;
        return svc;
    }
    void Status(RunService svc,int seq,bool mark=false)
    {
        var snapshot=svc.GetQuestSnapshot(Op());
        var entry=snapshot.Active.Single();
        Check(entry.Quest==id && entry.Seq==seq && snapshot.Completed.Count==0,$"{id} expected {seq}, got {entry.Seq}");
        if(mark)path.Add(seq);
    }
    void Remember(S.Active a,S.Ack ack)
    {
        var win=ack.Checkpoint!;
        var restored=JsonSerializer.Deserialize<S.Win>(JsonSerializer.Serialize(win))!;
        Check(restored==win,"checkpoint roundtrip");
        archive.Add((a,win.ReceiptId),restored);
    }
    void Attach(RunService svc)=>svc.AttachStoryDutyArchive((who,key)=>archive.GetValueOrDefault((who,key)));
    void Expire(RunService svc)
    {
        for(int j=0;j<12;j++)svc.GetQuestSnapshot(Op());
    }
    Check(b1.Quest==b2.Quest && b1.AfterType=="unresolved" && b1.After==b2.Stage,"not adjacent");
    Check(q.NextSeq(b1.Stage+1)==b2.Stage && q.InstanceCfcIds.Contains(b1.Cfc) &&
        q.InstanceCfcIds.Contains(b2.Cfc),"catalog");
    var op1=Op();
    var ret1=Op();
    S.Ack first;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.AtLastDuty(Op(),id,b1.Stage);
        Status(svc,b1.Stage,true);
        Denied(svc.StoryDutyWon(Op(),a1,e1),"off");
        Denied(svc.StoryDutyWon(Op(),a2,e2,true),"second first");
        Denied(svc.StoryDutyWon(Op(),a1,Evidence(b1,a2),true),"wrong session");
        Denied(svc.StoryDutyReturned(Op(),a1,null,r1,true),"early arrival");
        Status(svc,b1.Stage);
        first=svc.StoryDutyWon(op1,a1,e1,true);
        Check(first.Accepted && first.Entry?.Seq==b1.Stage+1 && first.Checkpoint?.ReceiptId==op1.Id,"first win");
        Remember(a1,first);
        Status(svc,b1.Stage+1,true);
    }
    var win1=first.Checkpoint!;
    using(var svc=Open())
    {
        Check(svc.StoryDutyWon(op1,a1,e1,true).Checkpoint==win1,"first receipt");
        Denied(svc.StoryDutyWon(Op(),a2,e2,true),"skip first return");
        Denied(svc.StoryDutyReturned(Op(),a1,win1,r1 with {Session=a2},true),"wrong instance");
        Denied(svc.StoryDutyReturned(Op(),a1,win1,r1 with {Slot=b1.AreaSlot!.Value+1},true),"wrong slot");
        Denied(svc.StoryDutyReturned(Op(),a1,win1 with {ReceiptId=ret1.Id},r1,true),"forged first receipt");
        Status(svc,b1.Stage+1);
        Attach(svc);
        var ack=svc.StoryDutyReturned(ret1,a1,win1,r1,true);
        Check(ack.Accepted && ack.Entry?.Seq==b2.Stage && ack.Checkpoint==null,"return to second duty "+ack.Reason);
        Status(svc,b2.Stage,true);
    }
    var op2=Op();
    S.Ack second;
    using(var svc=Open())
    {
        Check(svc.StoryDutyReturned(ret1,a1,win1,r1,true).Entry?.Seq==b2.Stage,"first return retry");
        try
        {
            svc.StoryDutyWon(ret1,a2,e2,true);
            Check(false,"changed request accepted");
        }
        catch(RuleException ex){Check(ex.Code=="operation-conflict",ex.Code);}
        Attach(svc);
        Denied(svc.StoryDutyReturned(Op(),a1,win1,r1,true),"double first return");
        Denied(svc.StoryDutyWon(Op(),a1,e1,true),"old win");
        Denied(svc.StoryDutyWon(Op(),a2,e1,true),"reused tickets");
        Denied(svc.StoryDutyWon(Op(),a2,Evidence(b2,a1),true),"old instance");
        Denied(svc.StoryDutyWon(Op(),a2,Evidence(b2,a2 with {Attempt=attempt+1}),true),"other attempt");
        Denied(svc.StoryDutyWon(Op(),a2,e2 with {Reported=e1.Reported},true),"mixed result");
        Denied(svc.StoryDutyWon(Op(),a2,e2 with {Won=false},true),"second failed");
        Status(svc,b2.Stage);
        second=svc.StoryDutyWon(op2,a2,e2,true);
        int seq=b2.Area==null?255:b2.Stage+1;
        Check(second.Accepted && second.Entry?.Seq==seq,"second victory "+second.Reason);
        if(b2.Area!=null)
        {
            Check(second.Checkpoint?.ReceiptId==op2.Id && second.Checkpoint.Evidence==e2,"second checkpoint");
            Remember(a2,second);
        }
        else Check(second.Checkpoint==null,"no second return");
        Status(svc,seq,true);
    }
    using(var svc=Open())
    {
        var retry=svc.StoryDutyWon(op2,a2,e2,true);
        Check(retry.Accepted && retry.Checkpoint==second.Checkpoint,"second receipt");
        Expire(svc);
        Denied(svc.StoryDutyReturned(Op(),a1,win1,r1,true),"expired first receipt");
        if(b2.Area!=null)
        {
            var win2=second.Checkpoint!;
            var r2=Area(b2,a2);
            Denied(svc.StoryDutyReturned(Op(),a2,win2,r2,true),"expired second receipt");
            Attach(svc);
            Denied(svc.StoryDutyReturned(Op(),a1,win1,r1,true),"first archive wrong stage");
            Denied(svc.StoryDutyReturned(Op(),a2,win1,r2,true),"wrong archive");
            Denied(svc.StoryDutyReturned(Op(),a2,win2 with {ReceiptId=win1.ReceiptId},r2,true),"receipt swap");
            Denied(svc.StoryDutyReturned(Op(),a2,win2,r2 with {Session=a1},true),"wrong origin");
            Denied(svc.StoryDutyReturned(Op(),a2,win2,r2 with {Session=a2 with {Attempt=attempt+1}},true),"wrong attempt");
            Denied(svc.StoryDutyReturned(Op(),a2,win2,r2 with {Dispatched=false},true),"no dispatch");
            if(b1.Area==b2.Area)
            {
                Check(b1.AreaSlot!=b2.AreaSlot,"same territory requires distinct slot");
                Denied(svc.StoryDutyReturned(Op(),a2,win2,r2 with {Slot=r1.Slot},true),"first slot in same map");
                twoSlots++;
            }
            Status(svc,b2.Stage+1);
            var ret2=Op();
            var ack=svc.StoryDutyReturned(ret2,a2,win2,r2,true);
            Check(ack.Accepted && ack.Entry?.Seq==b2.After && ack.Checkpoint==null,"last return "+ack.Reason);
            Check(svc.StoryDutyReturned(ret2,a2,win2,r2,true).Entry?.Seq==b2.After,"last retry");
            Denied(svc.StoryDutyReturned(Op(),a2,win2,r2,true),"duplicate return");
            Status(svc,b2.After,true);
            archiveReturns++;
        }
        else
        {
            Check(id==69179 && b2.After==255,"direct");
            Attach(svc);
            Denied(svc.StoryDutyReturned(Op(),a1,win1,r1,true),"old proof after direct");
            direct++;
        }
    }
    using(var svc=Open())
    {
        Status(svc,b2.After);
        Check(q.Step(b2.After)!.Type==b2.AfterType,"next role");
        Denied(svc.StoryDutyWon(Op(),a2,e2,true),"late second");
        if(id==70000)
        {
            Check(b2.After==5 && b2.AfterType=="unresolved","solo boundary");
            var a3=a2 with {Instance=103};
            var t3=new S.Ticket(a3,5,798,5047,pair.SoloZone);
            var solo=new S.Result(t3,t3,t3,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",0,true,true,false);
            Denied(svc.StoryDutyWon(Op(),a3,solo,true),"independent solo");
            openSolo++;
        }
        Status(svc,b2.After);
    }
    // This is deliberately outside the service. A self-consistent host assertion is trusted even
    // if it repeats the first instance. A host ledger must reject it before the service boundary.
    var probe=new QuestProgress{Seq=b2.Stage,AcceptJob=19};
    if(S.Victory(Op(),q,probe,a1,Evidence(b2,a1),true).Accepted)trustBoundary++;
    paths.Add(new {id,firstCfc=b1.Cfc,secondCfc=b2.Cfc,stages=path,end=b2.AfterType});
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,rejected,opens,archiveReturns,twoSlots,direct,openSolo,trustBoundary,paths}));
record Binding(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,int? Area,int? AreaSlot,bool Zero,int After,string AfterType);
record Pair(Binding First,Binding Second,int SoloZone);
