using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using D=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PairedAdmission;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var cases=JsonSerializer.Deserialize<Pair[]>(File.ReadAllBytes("matches.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
int checks=0,n=0,admitted=0,unsupported=0,wrongHost=0,wrongTrace=0;
var paths=new List<object>();
void Check(bool ok,string what){if(!ok)throw new InvalidDataException(what);checks++;}
Operation Op()=>new($"combo-{++n}","test","10");
D.Evidence Trace(Binding b,S.Active a)
{
    var t=new S.Ticket(a,b.Stage,b.Cfc,b.Content,b.Zone);
    var r=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",b.Listener,true,true,false);
    var actor=new D.Actor(t,101,b.Candidate?[0]??1,b.Candidate?[1]??1);
    var marks=b.Texts.Select((v,i)=>new D.Mark(t,b.Todo,i,v,true)).ToArray();
    if(marks.Length==0)marks=[new D.Mark(t,1,0,1,true)];
    return new(marks,new D.Last(actor,actor,true),r);
}
foreach(var pair in cases)
{
    var b=pair.First;
    int id=b.Quest;
    var first=new S.Active("test","10",id,7,4001);
    var second=first with {Instance=4002};
    var proof=Trace(b,first);
    var next=Trace(pair.Second,second);
    var area=new S.Arrival(first,b.Stage+1,b.Slot!.Value,1,5020000,b.Area!.Value,1,false,true,b.Zero?0:null);
    P.Snapshot? host=new(7,b.Stage,proof.Verdict.Registered,null,null);
    RunService Open(string kind)
    {
        var svc=new RunService(jobs,Path.GetFullPath($"s-{id}-{kind}.json"));
        svc.AttachQuests(book);
        return svc;
    }
    void Link(RunService svc)=>svc.AttachPairedAdmission((owner,actor,q)=>owner=="test" && actor=="10" && q==id?host:null);
    void At(RunService svc,int stage)
    {
        var log=svc.GetQuestSnapshot(Op());
        Check(log.Completed.SequenceEqual(new[]{id-1}) && log.Active.Single().Seq==stage,$"{id} wrong sequence");
    }
    S.Win? won=null;
    int issuer=id switch {69179=>1030295,70495=>1048011,70840=>1048161,_=>throw new Exception()};
    int[] talks=id switch {69179=>[1030294,1030302],70495=>[1048014],_=>[1053865]};
    using(var svc=Open("strict")){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeFirst(Op(),id-1,id==69179?79:100);
        Check(!svc.QuestAccept(Op(),id,issuer+1).Accepted,"wrong issuer");
        Check(svc.QuestAccept(Op(),id,issuer).Entry?.Seq==1,"accept "+id);
    }
    for(int i=0;i<talks.Length;i++){
        using var svc=Open("strict");
        At(svc,i+1);
        Check(!svc.QuestTalk(Op(),id,issuer).Accepted,"wrong contact");
        Check(svc.QuestTalk(Op(),id,talks[i]).Entry?.Seq==i+2,"talk");
    }
    using(var svc=Open("strict"))
    {
        At(svc,b.Stage);
        Check(!svc.PairedObjectiveWon(Op(),first,proof,true).Accepted,"no host");
        Link(svc);
        Check(!svc.PairedObjectiveWon(Op(),first,proof).Accepted,"off");
        Check(!svc.PairedObjectiveWon(Op(),first,null,true).Accepted,"missing");
        var valid=host;
        foreach(var h in new P.Snapshot?[]{null,valid with {CurrentAttempt=6},valid with {Stage=b.Stage+1},
            valid with {Admission=next.Verdict.Registered},valid with {Admission=proof.Verdict.Registered with {Session=second}}})
        {
            host=h;
            Check(svc.PairedObjectiveWon(Op(),first,proof,true).Reason=="unverified-admission","host");
            wrongHost++;
        }
        host=valid;
        if(b.Candidate is not null)
        {
            var dead=proof.Last.Defeated;
            foreach(var bad in new[]{proof with {Last=proof.Last with {DeathConfirmed=false}},
                proof with {Last=proof.Last with {Defeated=dead with {RuntimeId=102}}},
                proof with {Last=proof.Last with {Appeared=dead with {BaseId=1}}},
                proof with {Last=proof.Last with {Defeated=dead with {NameId=0}}},
                proof with {Marks=proof.Marks.Reverse().ToArray()},
                proof with {Verdict=proof.Verdict with {Won=false}},proof with {Verdict=proof.Verdict with {Dispatched=null}}})
            {
                Check(svc.PairedObjectiveWon(Op(),first,bad,true).Reason=="unverified-objective","trace");
                wrongTrace++;
            }
            At(svc,b.Stage);
            var op=Op();
            var ack=svc.PairedObjectiveWon(op,first,proof,true);
            won=ack.Checkpoint;
            Check(ack.Accepted && won!=null && svc.PairedObjectiveWon(op,first,proof,true).Checkpoint==won,"one receipt");
            try{svc.PairedObjectiveWon(op,first,proof with {Marks=proof.Marks.Reverse().ToArray()},true);Check(false,"changed");}
            catch(RuleException ex){Check(ex.Code=="operation-conflict","conflict");}
            At(svc,b.Stage+1);
            admitted++;
        }
        else
        {
            Check(svc.PairedObjectiveWon(Op(),first,proof,true).Reason=="unverified-objective","unknown first");
            At(svc,b.Stage);
            unsupported++;
        }
    }
    var ret=Op();
    if(won!=null)
    {
        using var svc=Open("strict");
        Link(svc);
        host=host with {Stage=b.Stage+1,Pending=won};
        Check(!svc.PairedDutyReturned(Op(),first,won,area with {Slot=area.Slot+1},true).Accepted,"wrong slot");
        var back=svc.PairedDutyReturned(ret,first,won,area,true);
        Check(back.Accepted && back.Entry?.Seq==pair.Second.Stage,"verified return");
        At(svc,pair.Second.Stage);
        host=new(7,pair.Second.Stage,next.Verdict.Registered,new(won,ret.Id,area,back),null);
    }
    using(var svc=Open("strict")){
        Link(svc);
        At(svc,pair.Second.Stage);
        Check(P.Authorizes(Op(),book.Find(id)!,pair.Second.Stage,second,host,next.Verdict,null,null),"second admission");
        Check(!svc.PairedObjectiveWon(Op(),second,proof,true).Accepted,"first reused");
        Check(svc.PairedObjectiveWon(Op(),second,next,true).Reason=="unverified-objective","no final objective");
        At(svc,pair.Second.Stage);
        unsupported++;
    }
    using(var svc=Open("strict"))At(svc,pair.Second.Stage);
    paths.Add(new{id,first=b.Cfc,firstAccepted=won!=null,second=pair.Second.Cfc,secondAccepted=false});
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,admitted,unsupported,wrongHost,wrongTrace,paths}));
record Binding(int Quest,int Stage,int Cfc,int Content,int Zone,int Listener,int Todo,int[] Texts,int[]? Candidate,
    int? Area,int? Slot,bool Zero);
record Pair(Binding First,Binding Second);
