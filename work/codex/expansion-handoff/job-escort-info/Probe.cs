using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"escort-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));



string path=Path.GetFullPath("escort.json");
S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
using(var s=Open()){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),70385,6);}
routes++;
foreach(var row in cases.RootElement.EnumerateArray()){
    int V(int i)=>row.GetProperty("identity")[i].GetInt32();
    int next=row.GetProperty("next").GetInt32();
    var op=Op();
    var e=new S.EscortInfo("test","10",op.Id,9,V(0),V(1),V(2),V(3),V(4),V(5),130,1046345,777,true,true,true,true,true,true,false,0,1,false,V(1)!=6);
    using(var s=Open()){
        void Bad(S.EscortInfo x){
            var o=Op();var bad=x with{Token=o.Id};
            Check(s.ObserveEscortInfo(o,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
        }
        foreach(var x in new[]{e with{Owner="other"},e with{Actor="12"},e with{Attempt=0},e with{Zone=1},
            e with{Place=0},e with{Npc=0},e with{Stage=0},e with{Quest=0},e with{Slot=99},e with{Marker=99},
            e with{Near=false},e with{Dispatched=false},e with{Success=false},e with{Cancelled=true},
            e with{LayerActive=false},e with{Before=1},e with{After=0},e with{After=2},e with{Effect=0},
            e with{Companion=0},e with{Following=false},e with{Qualified=false},e with{FlagBefore=true},
            e with{FlagAfter=!e.FlagAfter}})Bad(x);
        if(e.Stage!=6){
            Bad(e with{Effect=778});Bad(e with{Attempt=10});Bad(e with{Npc=e.Companion});Bad(e with{Place=e.Marker});
        }
        if(e.Stage==8)foreach(int id in new[]{1004332,2013567,2013568,5000000})Bad(e with{Npc=id});
        Check(s.ObserveEscortInfo(op,e,(_,_,_)=>e)==-1,"off");
        Check(s.ObserveEscortInfo(op,e,null,true)==-1,"no host");
        var other=Op();var mismatch=e with{Token=other.Id};
        Check(s.ObserveEscortInfo(other,mismatch,(_,_,_)=>mismatch with{LayerActive=false},true)==-1,"host");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==e.Stage,"unchanged");
        Check(s.ObserveEscortInfo(op,e,(_,_,_)=>e,true)==next,"credit");
        credits++;Bad(e);
    }
    using var after=Open();
    Check(after.ObserveEscortInfo(op,e,(_,_,_)=>e,true)==next,"retry");
    Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==next,"reopen");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
