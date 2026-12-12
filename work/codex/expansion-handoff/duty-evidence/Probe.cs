using System.Text.Json;
using Reimagined.Runs;
using S=Reimagined.Runs.StoryDuty;
using D=Reimagined.Runs.DutyObjective;
var cases=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("cases.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
int n=0,checks=0,passed=0,held=0,marks=0,serviceHeld=0,returned=0;
Operation Op()=>new($"evt-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
foreach(var c in cases)
{
    var a=new S.Active("offline","10",c.Quest,21,1000+c.Cfc);
    var t=new S.Ticket(a,c.Stage,c.Cfc,c.Content,c.Zone);
    var foreign=t with {Session=a with {Instance=a.Instance+1}};
    var outcome=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",c.Listener,true,true,false);
    var observed=new D.Actor(t,321,c.Candidate?[0]??1,c.Candidate?[1]??1);
    var last=new D.Last(observed,observed,true);
    var targets=c.Texts.Select((v,i)=>new D.Mark(t,c.Todo,i,v,true)).ToArray();
    var e=new D.Evidence(targets,last,outcome);
    string label=c.Cfc.ToString();
    Check(D.Consistent(a,c.Stage,e)==null,"off");
    var save=Path.GetFullPath($"trial-{c.Cfc}.json");
    RunService Open()
    {
        var s=new RunService(jobs,save);
        s.AttachQuests(book);
        return s;
    }
    using var svc=Open();
    svc.CreateCharacter(Op(),"GLA");
    svc.AtLastDuty(Op(),c.Quest,c.Stage);
    Check(!svc.StoryDutyVerified(Op(),a,e).Accepted,label+" off service");
    if(c.Candidate is null)
    {
        Check(D.Consistent(a,c.Stage,e,true)==null,label+" no candidate");
        var forged=e with {Marks=[new D.Mark(t,1,0,1,true)]};
        Check(!svc.StoryDutyVerified(Op(),a,forged,true).Accepted,label+" forged");
        Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==c.Stage,label+" held");
        held++;
        continue;
    }
    Check(D.Consistent(a,c.Stage,e,true)==true,label+" consistent");
    Check(D.Consistent(a,c.Stage+1,e,true)==false,label+" wrong stage");
    foreach(int i in Enumerable.Range(0,targets.Length))
    {
        var m=targets[i];
        foreach(var bad in new[]{m with {Sub=i+1},m with {Text=m.Text+1},m with {Ticket=foreign},
            m with {Group=m.Group+1},m with {Completed=false},m with {Completed=null}})
        {
            var copy=targets.ToArray();
            copy[i]=bad;
            Check(D.Consistent(a,c.Stage,e with {Marks=copy},true)==false,label+" obj");
            marks++;
        }
    }
    foreach(var bad in new[]{
        e with {Marks=targets[..^1]},e with {Marks=targets.Reverse().ToArray()},
        e with {Last=last with {DeathConfirmed=false}},e with {Last=last with {DeathConfirmed=null}},
        e with {Last=last with {Defeated=observed with {RuntimeId=999}}},
        e with {Last=last with {Appeared=observed with {Ticket=foreign}}},
        e with {Verdict=outcome with {Entered=foreign}},e with {Verdict=outcome with {Won=false}},
        e with {Verdict=outcome with {Won=null}},e with {Verdict=outcome with {Dispatched=false}},
        e with {Verdict=outcome with {PriorFlag=true}}})
    {
        Check(D.Consistent(a,c.Stage,bad,true)==false,label+" reject");
        Check(!svc.StoryDutyVerified(Op(),a,bad,true).Accepted,label+" service reject");
        serviceHeld++;
    }
    foreach(var wrong in new[]{observed with {RuntimeId=0},observed with {BaseId=observed.BaseId+1},
        observed with {NameId=observed.NameId+1},observed with {Ticket=foreign}})
    {
        var bad=e with {Last=new D.Last(wrong,wrong,true)};
        Check(!svc.StoryDutyVerified(Op(),a,bad,true).Accepted,label+" false identity");
        serviceHeld++;
    }
    Check(!svc.StoryDutyVerified(Op(),a,e with {Verdict=outcome with {Listener=c.Listener+1}},true).Accepted,label+" wrong listener");
    Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==c.Stage,label+" early");
    var op=Op();
    var response=svc.StoryDutyVerified(op,a,e,true);
    Check(response.Accepted && response.Entry?.Seq==(c.Area==null?255:c.Stage+1),label+" progression");
    Check(svc.StoryDutyVerified(op,a,e,true).Accepted,label+" retry");
    Check(!svc.StoryDutyVerified(Op(),a,e,true).Accepted,label+" replay");
    try{svc.StoryDutyVerified(op,a,e with {Last=last with {DeathConfirmed=false}},true);Check(false,"rebound");}
    catch(RuleException ex){Check(ex.Code=="operation-conflict","conflict");}
    if(c.Area!=null)
    {
        var z=new S.Arrival(a,c.Stage+1,c.Slot!.Value,1,5020000,c.Area.Value,1,false,true,c.Zero?0:null);
        var arrived=svc.StoryDutyReturned(Op(),a,response.Checkpoint,z,true);
        Check(arrived.Accepted && arrived.Entry?.Seq==book.Find(c.Quest)!.NextSeq(c.Stage+1),label+" arrival");
        returned++;
    }
    Check(svc.GetQuestSnapshot(Op()).Completed.Count==0,label+" no award");
    passed++;
}
Console.WriteLine(JsonSerializer.Serialize(new {checks,passed,returned,marks,held,serviceHeld}));
record Case(int Quest,int Stage,int Content,int Zone,int Cfc,int Listener,int Todo,int[] Texts,int[]? Candidate,int? Area,int? Slot,bool Zero);
