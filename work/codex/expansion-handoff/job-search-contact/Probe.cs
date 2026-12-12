using Reimagined.Runs;
using System.Text.Json;
using E=Reimagined.Runs.RunService.JobSearch;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int checks=0,n=0,credited=0,rejected=0;
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
Operation Op()=>new($"single-{++n}","test","10");
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var entry in cases.RootElement.EnumerateArray()){
    int V(int i)=>entry.GetProperty("identity")[i].GetInt32();
    int q=V(0),stage=V(1),next=entry.GetProperty("next").GetInt32();
    var path=Path.GetFullPath($"{q}-{stage}.json");
    RunService Open(){
        var s=new RunService(jobs,path);s.AttachQuests(book);return s;
    }
    var op=Op();
    var e=new E("test","10",11,op.Id,q,stage,V(2),V(3),V(4),V(5),V(6),true,0,false,true,true,true,true,false,false);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
        Check(!s.QuestTalk(Op(),q,e.Npc).Accepted,"generic "+q);
        Check(s.ObserveJobSearch(op,e,(_,_,_)=>e)==-1,"disabled");
        Check(s.ObserveJobSearch(op,e,null,true)==-1,"host missing");
        foreach(var x in new[]{e with{Attempt=0},e with{Owner="other"},e with{Character="11"},e with{Stage=255},
            e with{Npc=0},e with{Slot=99},e with{Zone=0},e with{Placement=0},e with{Counter=1},e with{Flag=true},
            e with{Active=false},e with{Accepted=false},e with{Dispatched=false},e with{Completed=false},
            e with{Cancelled=true},e with{Pending=true},e with{Placement=e.Marker},e with{Marker=e.Placement},e with{Found=false}}){
            var o=Op();var bad=x with{Operation=o.Id};
            Check(s.ObserveJobSearch(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
        }
        var stale=Op();var old=e with{Operation=stale.Id};
        Check(s.ObserveJobSearch(stale,old,(_,_,_)=>old with{Attempt=12},true)==-1,"stale");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"mutated");
        Check(s.ObserveJobSearch(op,e,(_,_,_)=>e,true)==next,"credit "+q);credited++;
    }
    using(var s=Open()){
        Check(s.ObserveJobSearch(op,e,(_,_,_)=>e,true)==next,"replay");
        var o=Op();var dup=e with{Operation=o.Id};
        Check(s.ObserveJobSearch(o,dup,(_,_,_)=>dup,true)==-1,"repeat");
        var log=s.GetQuestSnapshot(Op());
        Check(log.Active.Single().Seq==next && log.Completed.Count==0,"persistent");
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,credited,rejected}));
