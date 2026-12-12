using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
var book=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int stages=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"pair-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int V(int i)=>row.GetProperty("identity")[i].GetInt32();
    int q=V(0),stage=V(1),next=row.GetProperty("next").GetInt32();
    var op=Op();var ret=Op();
    S.JobEnemyReceipt? enemy=V(12)==0?null:new(42,V(12),V(13),101,101,0,1,true,true,true);
    var a=new S.JobPickup("test","10",8,op.Id,q,stage,V(2),V(3),V(4),V(5),V(6),true,true,true,0,1,enemy==null?0:42,enemy);
    var d=new S.JobDelivery(a,ret.Id,stage+1,V(7),V(8),V(9),V(10),V(11),V(2),1,0,1,true,true,true);
    S Open(string mode="main"){
        var s=new S(jobs,Path.GetFullPath($"pair-{q}-{mode}.json"));s.AttachQuests(book);return s;
    }
    using(var s=Open("no-pickup")){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage+1);
        Check(s.ObserveJobDelivery(ret,d,(_,_,_)=>d,true)==-1,"missing");
    }
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
        Check(s.ObserveJobPickup(op,a,(_,_,_)=>a)==-1,"off");
        Check(!s.QuestInteract(Op(),q,a.Target).Accepted && !s.QuestTalk(Op(),q,a.Target).Accepted,"generic");
        var casesBad=new List<S.JobPickup>{a with{Actor="11"},a with{Attempt=0},a with{Stage=0},a with{Item=0},
            a with{Slot=99},a with{Target=0},a with{Zone=0},a with{Place=0},a with{Before=1},a with{After=0},
            a with{Active=false},a with{Dispatched=false},a with{Success=false},a with{Encounter=21}};
        if(enemy!=null){
            casesBad.Add(a with{Enemy=null});
            foreach(var k in new[]{enemy with{Defeated=false},enemy with{Appeared=false},enemy with{Attributed=false},
                enemy with{Encounter=5},enemy with{Base=0},enemy with{Placement=0},enemy with{Death=99}})
                casesBad.Add(a with{Enemy=k});
        }
        foreach(var x in casesBad){
            var o=Op();var bad=x with{Token=o.Id};
            Check(s.ObserveJobPickup(o,bad,(_,_,_)=>bad,true)==-1,"bad source");rejected++;
        }
        var stale=Op();var wrong=a with{Token=stale.Id};
        Check(s.ObserveJobPickup(stale,wrong,(_,_,_)=>wrong with{Attempt=9},true)==-1,"stale");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"changed");
        Check(s.ObserveJobPickup(op,a,(_,_,_)=>a,true)==stage+1,"pickup");
    }
    using(var s=Open()){
        Check(s.ObserveJobPickup(op,a,(_,_,_)=>a,true)==stage+1,"retry");
        Check(s.ObserveJobDelivery(ret,d,(_,_,_)=>d)==-1,"disabled");
        Check(!s.QuestTalk(Op(),q,d.Npc).Accepted,"generic");
        foreach(var x in new[]{d with{Pickup=a with{Attempt=7}},d with{Pickup=a with{Token="other"}},d with{Item=0},
            d with{Slot=99},d with{Place=0},d with{Zone=0},d with{Npc=0},d with{Scene=0},d with{Result=0},
            d with{Active=false},d with{Dispatched=false},d with{Committed=false},d with{Before=0},d with{After=1}}){
            var o=Op();var bad=x with{Token=o.Id};
            Check(s.ObserveJobDelivery(o,bad,(_,_,_)=>bad,true)==-1,"bad trade");rejected++;
        }
        var stale=Op();var wrong=d with{Token=stale.Id};
        Check(s.ObserveJobDelivery(stale,wrong,(_,_,_)=>wrong with{Committed=false},true)==-1,"stale");
        var p=s.GetQuestSnapshot(Op()).Active.Single();
        Check(p.Seq==stage+1 && p.Counters["UI8BH"]==1,"carry");
        Check(s.ObserveJobDelivery(ret,d,(_,_,_)=>d,true)==next,"trade");
    }
    using(var s=Open()){
        Check(s.ObserveJobDelivery(ret,d,(_,_,_)=>d,true)==next,"retry");
        var o=Op();var bad=d with{Token=o.Id};
        Check(s.ObserveJobDelivery(o,bad,(_,_,_)=>bad,true)==-1,"duplicate");
        var p=s.GetQuestSnapshot(Op()).Active.Single();
        Check(p.Seq==next && p.Counters.GetValueOrDefault("UI8BH")==0,"end");stages++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,rejected}));
