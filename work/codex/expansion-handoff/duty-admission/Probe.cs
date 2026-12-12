using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using P=Reimagined.Runs.PairedAdmission;

var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var cases=JsonSerializer.Deserialize<Pair[]>(File.ReadAllBytes("paired.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
const string user="synthetic",actor="10";
int n=0,checks=0,fullyReused=0,staleAttempt=0,expired=0;
var rejected=new Dictionary<string,int>();
var paths=new List<object>();
Operation Op()=>new($"pair-{++n}",user,actor);
void Check(bool ok,string why)
{
    if(!ok)throw new InvalidDataException(why);
    checks++;
}
void Denied(S.Ack a,string why)
{
    Check(!a.Accepted && a.Entry==null && a.Checkpoint==null,why);
    rejected[why]=rejected.GetValueOrDefault(why)+1;
}
foreach(var pair in cases)
{
    var b1=pair.First;
    var b2=pair.Second;
    int id=b1.Quest;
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
    P.Snapshot? trusted=null;
    var archive=new Dictionary<(S.Active,string),S.Win>();
    void Attach(RunService svc)
    {
        svc.AttachPairedAdmission((owner,who,q)=>owner==user && who==actor && q==id?trusted:null);
    }
    RunService Open()
    {
        var svc=new RunService(jobs,file);
        svc.AttachQuests(catalog);
        return svc;
    }
    void At(RunService svc,int seq)
    {
        var state=svc.GetQuestSnapshot(Op());
        var entry=state.Active.Single();
        Check(entry.Seq==seq && entry.Quest==id && state.Completed.Count==0,$"{id}: expected {seq}, got {entry.Seq}");
    }
    S.Win FirstReceipt(S.Ack ack,S.Active who)
    {
        var w=JsonSerializer.Deserialize<S.Win>(JsonSerializer.Serialize(ack.Checkpoint!))!;
        archive[(who,w.ReceiptId)]=w;
        return w;
    }
    void Restore(RunService svc)
    {
        Attach(svc);
        svc.AttachStoryDutyArchive((who,key)=>archive.GetValueOrDefault((who,key)));
    }

    S.Win first;
    using(var svc=Open())
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.AtLastDuty(Op(),id,b1.Stage);
        Denied(svc.PairedDutyWon(Op(),a1,e1,true),"missing-host");
        Attach(svc);
        Denied(svc.PairedDutyWon(Op(),a1,e1,true),"absent-record");
        trusted=new P.Snapshot(attempt,b1.Stage,e1.Registered,null,null);
        Denied(svc.PairedDutyWon(Op(),a1,e1),"disabled");
        var stale=a1 with {Attempt=attempt-1};
        var old=Evidence(b1,stale);
        trusted=trusted with {Admission=old.Registered};
        Denied(svc.PairedDutyWon(Op(),stale,old,true),"expired-at-first");
        trusted=trusted with {Admission=e1.Registered};
        Denied(svc.PairedDutyWon(Op(),a2,e2,true),"second-before-first");
        At(svc,b1.Stage);
        var op=Op();
        var won=svc.PairedDutyWon(op,a1,e1,true);
        Check(won.Accepted && won.Entry?.Seq==b1.Stage+1 && won.Checkpoint?.ReceiptId==op.Id,"first "+won.Reason);
        first=FirstReceipt(won,a1);
        Check(svc.PairedDutyWon(op,a1,e1,true).Checkpoint==first,"first retry");
    }
    P.FirstLeg leg;
    using(var svc=Open())
    {
        Restore(svc);
        trusted=new P.Snapshot(attempt,b1.Stage+1,e1.Registered,null,null);
        Denied(svc.PairedDutyReturned(Op(),a1,first,r1,true),"missing-pending");
        trusted=trusted with {Pending=first};
        Denied(svc.PairedDutyReturned(Op(),a1,first,r1 with {Dispatched=false},true),"no-dispatch");
        Denied(svc.PairedDutyReturned(Op(),a1,first with {ReceiptId="old"},r1,true),"stale-receipt");
        At(svc,b1.Stage+1);
        var op=Op();
        var back=svc.PairedDutyReturned(op,a1,first,r1,true);
        Check(back.Accepted && back.Entry?.Seq==b2.Stage,"first return "+back.Reason);
        leg=new P.FirstLeg(first,op.Id,r1,back);
        leg=JsonSerializer.Deserialize<P.FirstLeg>(JsonSerializer.Serialize(leg))!;
    }
    S.Ack final;
    using(var svc=Open())
    {
        Restore(svc);
        At(svc,b2.Stage);
        var valid=new P.Snapshot(attempt,b2.Stage,e2.Registered,leg,null);
        trusted=valid;
        Denied(svc.PairedDutyWon(Op(),a1,Evidence(b2,a1),true),"old-instance");
        var stale=a2 with {Attempt=attempt-1};
        var old=Evidence(b2,stale);
        Denied(svc.PairedDutyWon(Op(),stale,old,true),"old-session");
        trusted=valid with {Admission=old.Registered};
        Denied(svc.PairedDutyWon(Op(),stale,old,true),"expired-consistent-tickets");
        staleAttempt++;
        var reused=Evidence(b2,a1);
        trusted=valid with {Admission=reused.Registered};
        Denied(svc.PairedDutyWon(Op(),a1,reused,true),"fully-reused-instance");
        fullyReused++;
        foreach(var invalid in new[]{
            valid with {Stage=b1.Stage},valid with {First=null},valid with {Pending=first},
            valid with {CurrentAttempt=attempt-1},valid with {Admission=e1.Registered},
            valid with {First=leg with {ReturnId=leg.Victory.ReceiptId}},
            valid with {First=leg with {Returned=leg.Returned with {Accepted=false}}},
            valid with {First=leg with {Returned=leg.Returned with {Entry=null}}},
            valid with {First=leg with {Arrival=r1 with {Slot=r1.Slot+1}}},
            valid with {First=leg with {Arrival=r1 with {Dispatched=null}}},
            valid with {First=leg with {Victory=first with {Evidence=e1 with {Won=false}}}},
            valid with {First=leg with {Victory=first with {Evidence=Evidence(b1,a1 with {Attempt=attempt-1})}}}
        })
        {
            trusted=invalid;
            Denied(svc.PairedDutyWon(Op(),a2,e2,true),"invalid-ledger");
        }
        trusted=valid;
        Denied(svc.PairedDutyWon(Op(),a2,e2 with {Won=false},true),"lost");
        Denied(svc.PairedDutyWon(Op(),a2,e2 with {Reported=e1.Reported},true),"mixed");
        At(svc,b2.Stage);
        var op=Op();
        final=svc.PairedDutyWon(op,a2,e2,true);
        Check(final.Accepted && final.Entry?.Seq==(b2.Area==null?255:b2.Stage+1),"second win "+final.Reason);
        Check(svc.PairedDutyWon(op,a2,e2,true).Accepted,"second retry");
    }
    if(b2.Area!=null)
    {
        var second=FirstReceipt(final,a2);
        var r2=Area(b2,a2);
        using var svc=Open();
        Attach(svc);
        trusted=new P.Snapshot(attempt,b2.Stage+1,e2.Registered,leg,second);
        for(int i=0;i<12;i++)svc.GetQuestSnapshot(Op());
        Denied(svc.PairedDutyReturned(Op(),a2,second,r2,true),"no-archive");
        Restore(svc);
        Denied(svc.PairedDutyReturned(Op(),a1,first,r1,true),"return-first");
        Denied(svc.PairedDutyReturned(Op(),a2,first,r2,true),"wrong-leg");
        Denied(svc.PairedDutyReturned(Op(),a2,second,r2 with {Session=a1},true),"wrong-return-instance");
        At(svc,b2.Stage+1);
        var op=Op();
        var ack=svc.PairedDutyReturned(op,a2,second,r2,true);
        Check(ack.Accepted && ack.Entry?.Seq==b2.After,"second return "+ack.Reason);
        Check(svc.PairedDutyReturned(op,a2,second,r2,true).Accepted,"return retry");
        Denied(svc.PairedDutyReturned(Op(),a2,second,r2,true),"second-return-again");
        expired++;
    }
    using(var svc=Open())
    {
        Restore(svc);
        At(svc,b2.After);
        Denied(svc.PairedDutyWon(Op(),a2,e2,true),"replay-at-end");
        At(svc,b2.After);
    }
    paths.Add(new {id,after=b2.After,type=b2.AfterType});
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,rejected,fullyReused,staleAttempt,expired,paths}));
record Binding(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,int? Area,int? AreaSlot,bool Zero,int After,string AfterType);
record Pair(Binding First,Binding Second,int SoloZone);
