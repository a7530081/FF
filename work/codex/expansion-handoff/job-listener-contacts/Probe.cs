using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"listener-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));


foreach(var row in cases.RootElement.EnumerateArray()){
    int V(int i)=>row.GetProperty("identity")[i].GetInt32();
    int next=row.GetProperty("next").GetInt32();
    string path=Path.GetFullPath($"listener-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    var op=Op();
    var e=new S.ListenerContact("test","10",op.Id,9,V(0),V(1),V(2),V(3),V(4),V(5),V(6),0,1,true,true,true,false,false);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),e.Quest,e.Stage);
        void Bad(S.ListenerContact x){
            var o=Op();var bad=x with{Token=o.Id};
            Check(s.ObserveListenerContact(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
        }
        foreach(var x in new[]{e with{Owner="other"},e with{Actor="12"},e with{Attempt=0},e with{Zone=1},
            e with{Place=0},e with{Npc=0},e with{Stage=0},e with{Quest=0},e with{Slot=99},e with{Todo=99},
            e with{Near=false},e with{Dispatched=false},e with{Successful=false},e with{Cancelled=true},
            e with{Pending=true},e with{Before=1},e with{After=0},e with{After=2}})Bad(x);
        int marker=row.GetProperty("marker").GetInt32();
        if(marker!=e.Place)Bad(e with{Place=marker});
        Check(s.ObserveListenerContact(op,e,(_,_,_)=>e)==-1,"off");
        Check(s.ObserveListenerContact(op,e,null,true)==-1,"no host");
        var other=Op();var mismatch=e with{Token=other.Id};
        Check(s.ObserveListenerContact(other,mismatch,(_,_,_)=>mismatch with{Attempt=8},true)==-1,"host");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==e.Stage,"unchanged");
        Check(s.ObserveListenerContact(op,e,(_,_,_)=>e,true)==next,"credit");
        credits++;Bad(e);
    }
    using var after=Open();
    Check(after.ObserveListenerContact(op,e,(_,_,_)=>e,true)==next,"retry");
    Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==next,"reopen");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
