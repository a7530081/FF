using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;

var catalog=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var options=new JsonSerializerOptions(JsonSerializerDefaults.Web);
var cases=JsonSerializer.Deserialize<Binding[]>(File.ReadAllBytes("bindings.json"),options)!;
var track=new QuestRules(catalog);
int checks=0,won=0,returned=0,rejections=0,expired=0,checkpoints=0,opNo=0;
var after=new Dictionary<string,int>();
var paths=new List<object>();
void Test(bool success,string why)
{
    checks++;
    if(!success)throw new InvalidOperationException(why);
}
const string user="synthetic",hero="10";
Operation Op()=>new($"receipt-{++opNo}",user,hero);
var roster=new Dictionary<(int,int),S.Result>();
foreach(var b in cases)
{
    var a=new S.Active(user,hero,b.Quest,b.Quest*100L+1,b.Cfc*100L+b.Stage);
    var ticket=new S.Ticket(a,b.Stage,b.Cfc,b.Content,b.Zone);
    roster.Add((b.Quest,b.Stage),new S.Result(ticket,ticket,ticket,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",b.Slot,true,true,false));
}
foreach(var b in cases)
{
    int id=b.Quest;
    var q=catalog.Find(id)!;
    var e=roster[(id,b.Stage)];
    var t=e.Registered;
    var a=t.Session;
    string label=$"{id}/{b.Stage}";
    var trial=new ClientQuestLog();
    var p=trial.Active[id]=new QuestProgress{Seq=b.Stage,AcceptJob=19};
    string before=JsonSerializer.Serialize(p);
    void Denied(S.Ack v)
    {
        Test(!v.Accepted && v.Entry==null && v.Checkpoint==null && JsonSerializer.Serialize(p)==before,label+" wrong progression");
        rejections++;
    }
    Test(!track.DutyCleared(trial,b.Cfc).Any() && JsonSerializer.Serialize(p)==before,label+" bare CFC");
    foreach(var npc in q.Step(b.Stage)!.TargetNpcs)
        Test(!track.Talk(trial,q,npc).Ok && JsonSerializer.Serialize(p)==before,label+" adjacent talk");
    Denied(S.Victory(Op(),q,p,a,e));
    Denied(S.Victory(Op(),q,p,a,null,true));
    foreach(var bad in new[]{e with {Won=false},e with {Won=null},e with {Dispatched=false},e with {Dispatched=null},
        e with {PriorFlag=true},e with {PriorFlag=null},e with {Family="QUESTBATTLE"},e with {Listener=e.Listener+1}})
        Denied(S.Victory(Op(),q,p,a,bad,true));
    foreach(var bad in new[]{t with {Stage=t.Stage+1},t with {Cfc=t.Cfc+1},t with {Content=t.Content+1},
        t with {Zone=t.Zone+1},t with {Session=a with {Owner="other"}},t with {Session=a with {Actor="11"}},
        t with {Session=a with {Attempt=a.Attempt+1}},t with {Session=a with {Instance=a.Instance+1}},
        t with {Session=a with {Quest=id+1}}})
    {
        Denied(S.Victory(Op(),q,p,a,e with {Registered=bad},true));
        Denied(S.Victory(Op(),q,p,a,e with {Entered=bad},true));
        Denied(S.Victory(Op(),q,p,a,e with {Reported=bad},true));
        Denied(S.Victory(Op(),q,p,a,e with {Registered=bad,Entered=bad,Reported=bad},true));
    }
    foreach(var other in roster.Where(x=>x.Key.Item1==id && x.Key.Item2!=b.Stage))
        Denied(S.Victory(Op(),q,p,a,other.Value,true));
    Denied(S.Victory(Op(),q with {InstanceCfcIds=Array.Empty<int>()},p,a,e,true));
    Denied(S.Victory(Op(),q with {Steps=q.Steps.Select(x=>x.Seq==b.Stage ? x with {Type="instance-entry"} : x).ToArray()},p,a,e,true));
    p.Counters["AL"]=1;
    Test(!S.Victory(Op(),q,p,a,e,true).Accepted && p.Counters["AL"]==1,label+" counter");
    p.Counters.Clear();
    p.Credited=[17];
    Test(!S.Victory(Op(),q,p,a,e,true).Accepted && p.Credited.Contains(17),label+" credit");
    p.Credited=null;
    Test(S.Victory(Op(),q,p,a,e,true).Accepted && p.Seq==(b.Area==null?255:b.Stage+1),label+" pure win");
    before=JsonSerializer.Serialize(p);
    Denied(S.Victory(Op(),q,p,a,e,true));
    var save=Path.GetFullPath($"fixture-{id}-{b.Stage}.json");
    RunService Open(string filename)
    {
        var svc=new RunService(jobs,filename);
        svc.AttachQuests(catalog);
        return svc;
    }
    S.Ack ack;
    var victory=Op();
    using(var svc=Open(save))
    {
        svc.CreateCharacter(Op(),"GLA");
        svc.AtLastDuty(Op(),id,b.Stage);
        Test(!svc.StoryDutyWon(Op(),a,e).Accepted,label+" disabled");
        Test(!svc.StoryDutyWon(Op(),a,e with {Won=false},true).Accepted,label+" failure");
        Test(!svc.StoryDutyWon(Op(),a with {Instance=a.Instance+1},e,true).Accepted,label+" mismatched run");
        ack=svc.StoryDutyWon(victory,a,e,true);
        Test(ack.Accepted && ack.Entry?.Seq==p.Seq && ack.Entry.Quest==id,label+" accepted "+ack.Reason);
        Test(svc.StoryDutyWon(victory,a,e,true).Entry?.Seq==p.Seq,label+" retry");
        try{svc.StoryDutyWon(victory,a,e with {Won=false},true);Test(false,"payload changed");}
        catch(RuleException ex){Test(ex.Code=="operation-conflict",label+" changed request");}
        Test(!svc.StoryDutyWon(Op(),a,e,true).Accepted,label+" invalid second win");
        won++;
    }
    if(b.Area is null)
    {
        using var svc=Open(save);
        Test(ack.Checkpoint==null && p.Seq==255 && svc.GetQuestSnapshot(Op()).Active.Single().Seq==255,label+" direct report");
        Test(!svc.StoryDutyReturned(Op(),a,null,null,true).Accepted,label+" no arrival");
    }
    else
    {
        var checkpoint=ack.Checkpoint!;
        var arrival=new S.Arrival(a,b.Stage+1,b.AreaSlot!.Value,1,5020000,b.Area.Value,1,false,true,b.Zero?0:null);
        Test(checkpoint!=null && checkpoint!.ReceiptId==victory.Id && checkpoint.Evidence==e,label+" checkpoint");
        Test(!track.DutyCleared(trial,b.Cfc).Any(),label+" no double progress");
        foreach(var npc in q.Step(b.Stage+1)!.TargetNpcs)
            Test(!track.Talk(trial,q,npc).Ok && JsonSerializer.Serialize(p)==before,label+" arrival talk");
        Denied(S.Return(Op(),q,p,a,checkpoint,arrival));
        Denied(S.Return(Op(),q,p,a,null,arrival,true));
        Denied(S.Return(Op(),q,p,a,checkpoint,null,true));
        Denied(S.Return(Op(),q,p,a,checkpoint! with {Evidence=e with {Won=false}},arrival,true));
        Denied(S.Return(Op(),q,p,a,checkpoint! with {ArriveAt=255},arrival,true));
        foreach(var v in new[]{arrival with {Session=a with {Actor="11"}},arrival with {Session=a with {Attempt=0}},
            arrival with {Session=a with {Instance=1234567}},arrival with {Stage=b.Stage},arrival with {Slot=b.AreaSlot.Value+1},
            arrival with {Source=5010000},arrival with {Kind=2},arrival with {Bit=2},arrival with {Territory=0},
            arrival with {Dispatched=null},arrival with {Dispatched=false},arrival with {PriorFlag=true},arrival with {PriorFlag=null}})
            Denied(S.Return(Op(),q,p,a,checkpoint,v,true));
        if(b.Zero)foreach(int? zero in new int?[]{null,-1,256,b.Stage+1})
            Denied(S.Return(Op(),q,p,a,checkpoint,arrival with {SeqZero=zero},true));
        string slow=save+".delayed";
        File.Copy(save,slow);
        using(var svc=Open(save))
        {
            Test(svc.GetQuestSnapshot(Op()).Active.Single().Seq==b.Stage+1,label+" resumed");
            Test(!svc.StoryDutyReturned(Op(),a,checkpoint,arrival).Accepted,label+" off return");
            Test(!svc.StoryDutyReturned(Op(),a,checkpoint! with {ReceiptId="wrong"},arrival,true).Accepted,label+" fake id");
            Test(!svc.StoryDutyReturned(Op(),a,checkpoint,arrival with {Kind=0},true).Accepted,label+" not player");
            var change=Op();
            var arrivalAck=svc.StoryDutyReturned(change,a,checkpoint,arrival,true);
            Test(arrivalAck.Accepted && arrivalAck.Entry?.Seq==b.After && arrivalAck.Checkpoint==null,label+" arrived "+arrivalAck.Reason);
            Test(svc.StoryDutyReturned(change,a,checkpoint,arrival,true).Entry?.Seq==b.After,label+" retry arrival");
            Test(!svc.StoryDutyReturned(Op(),a,checkpoint,arrival,true).Accepted,label+" repeat arrival");
            checkpoints++;
        }
        using(var svc=Open(slow))
        {
            for(int i=0;i<10;i++)svc.GetQuestSnapshot(Op());
            Test(!svc.StoryDutyReturned(Op(),a,checkpoint,arrival,true).Accepted,label+" expired");
            Test(svc.GetQuestSnapshot(Op()).Active.Single().Seq==b.Stage+1,label+" held");
            var durable=JsonSerializer.Deserialize<S.Win>(JsonSerializer.Serialize(checkpoint))!;
            svc.AttachStoryDutyArchive((who,receipt)=>who==a && durable.ReceiptId==receipt?durable:null);
            Test(!svc.StoryDutyReturned(Op(),a,checkpoint! with {Evidence=e with {Listener=0}},arrival,true).Accepted,label+" tampered archive");
            Test(svc.StoryDutyReturned(Op(),a,checkpoint,arrival,true).Entry?.Seq==b.After,label+" trusted archive");
            expired++;
        }
        returned++;
    }
    using(var svc=Open(save))
    {
        var current=svc.GetQuestSnapshot(Op());
        Test(current.Active.Single().Seq==b.After && current.Completed.Count==0,label+" terminal");
        Test(svc.QuestAbandon(Op(),id).Accepted,label+" abandon");
        Test(!svc.StoryDutyWon(Op(),a,e,true).Accepted,label+" after abandon");
    }
    after[b.AfterType]=after.GetValueOrDefault(b.AfterType)+1;
    paths.Add(new {id,b.Stage,b.Cfc,arrival=ack.Checkpoint?.ArriveAt,b.After,b.AfterType});
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,won,returned,rejections,expired,checkpoints,after,paths}));
record Binding(int Quest,int Stage,int Cfc,int Content,int Zone,int Slot,int? Area,int? AreaSlot,bool Zero,int After,string AfterType);
