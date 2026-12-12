using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"gate-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}

const int q=69609;
foreach(int scene in new[]{4,10,12}){
    var path=Path.GetFullPath($"arrival-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    var op=Op();
    var a=new S.GateConsent("test","10",7,Op().Id,q,1036632,131,8777001,scene,true,true,false);
    var e=new S.GateArrival(a,op.Id,7,5,5020000,971,8792120,true,true,false,0,1,true);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,1);
        Check(s.QuestTalk(Op(),q,1036634).Accepted,"first");
        var o=Op();var early=e with{Token=o.Id};
        Check(s.ObserveGateArrival(o,early,_=>early,true)==-1,"early");
        Check(s.QuestTalk(Op(),q,a.Npc).Accepted,"second");
    }
    using(var s=Open()){
        Check(!s.QuestTalk(Op(),q,a.Npc).Accepted,"duplicate talk");
        void Bad(S.GateArrival x){
            var o=Op();var bad=x with{Token=o.Id};
            Check(s.ObserveGateArrival(o,bad,_=>bad,true)==-1,"invalid");rejected++;
        }
        foreach(var b in new[]{a with{Actor="12"},a with{Zone=971},a with{Place=8792120},a with{Npc=1036635},
            a with{Scene=7},a with{Cancelled=true},a with{Accepted=false},a with{Dispatched=false},a with{Token=""}})
            Bad(e with{Consent=b});
        foreach(var x in new[]{e with{Attempt=8},e with{Slot=8},e with{Listener=a.Npc},e with{Zone=131},e with{Marker=0},
            e with{Player=false},e with{Arrived=false},e with{FlagBefore=true},e with{Before=1},e with{After=0},
            e with{Completed=false}})Bad(x);
        Check(s.ObserveGateArrival(op,e,_=>e)==-1,"off");
        Check(s.ObserveGateArrival(op,e,null,true)==-1,"host");
        var stale=Op();var old=e with{Token=stale.Id};
        Check(s.ObserveGateArrival(stale,old,_=>old with{Consent=a with{Cancelled=true}},true)==-1,"stale");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==3,"unchanged");
        Check(s.ObserveGateArrival(op,e,_=>e,true)==255,"arrival");credits++;
        Bad(e);
    }
    using var after=Open();
    Check(after.ObserveGateArrival(op,e,_=>e,true)==255,"retry");
    Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==255,"saved");
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,credits}));
