using Reimagined.Runs;
using System.Text.Json;
using W=Reimagined.Runs.RunService.JobWin;
using R=Reimagined.Runs.RunService.JobReturn;
var book=QuestCatalog.Load("guarded.json");
var normal=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
int stages=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"rt-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int q=row.GetProperty("identity")[0].GetInt32(),next=row.GetProperty("next").GetInt32();
    var r=row.GetProperty("route");
    int V(int i)=>r[i].GetInt32();
    var op=Op();
    var win=new W("test","10",7,41,op.Id,q,V(0),V(1),V(2),r[3].GetString()!,V(4),true,true,true,true,true,false);
    var ret=Op();
    var back=new R(win,ret.Id,V(0)+1,V(5),V(6),V(7),5020000,true,false,true,true);
    RunService Open(bool guarded=true){
        var s=new RunService(jobs,Path.GetFullPath($"job-{q}.json"));s.AttachQuests(guarded?book:normal);return s;
    }
    using(var s=Open(false)){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,V(0));
        var o=Op();var e=win with{Token=o.Id};
        Check(s.RecordJobWin(o,e,(_,_,_)=>e,true)==-1,"unguarded");
    }
    if(q==68098){
        var tx=Op();
        var t=new RunService.BattleTrade("test","10",tx.Id,7,q,5,16,1021866,137,6877305,22,2002195,1,0,true,true,false);
        using(var s=Open()){
            var pre=Op();var noTrade=win with{Token=pre.Id};
            Check(s.RecordJobWin(pre,noTrade,(_,_,_)=>noTrade,true)==-1,"win without trade");
            Check(s.RecordBattleTrade(tx,t,_=>t)==-1,"off");
            foreach(var x in new[]{t with{Actor="12"},t with{Stage=6},t with{Attempt=0},t with{Slot=17},t with{Npc=0},
                t with{Zone=0},t with{Place=0},t with{Scene=23},t with{Item=1},t with{Before=0},t with{After=1},
                t with{Active=false},t with{Committed=false},t with{Cancelled=true}}){
                var o=Op();var bad=x with{Token=o.Id};
                Check(s.RecordBattleTrade(o,bad,_=>bad,true)==-1,"invalid trade");rejected++;
            }
            Check(s.RecordBattleTrade(tx,t,_=>t,true)==5,"trade");
        }
        using(var s=Open()){
            Check(s.RecordBattleTrade(tx,t,_=>t,true)==5,"retry trade");
            var o=Op();var dup=t with{Token=o.Id};
            Check(s.RecordBattleTrade(o,dup,_=>dup,true)==-1,"second trade");
            var wrong=Op();var other=win with{Token=wrong.Id,Attempt=8};
            Check(s.RecordJobWin(wrong,other,(_,_,_)=>other,true)==-1,"wrong attempt");
        }
    }
    using(var s=Open()){
        Check(!s.QuestTalk(Op(),q,V(1)).Accepted,"generic");
        Check(!s.QuestInteract(Op(),q,V(1)).Accepted,"interact");
        Check(s.RecordJobWin(op,win,(_,_,_)=>win)==-1,"off");
        Check(s.RecordJobWin(op,win,null,true)==-1,"host");
        var early=Op();var first=back with{Token=early.Id};
        Check(s.RecordJobReturn(early,first,(_,_,_)=>first,true)==-1,"early");
        foreach(var x in new[]{win with{Instance=0},win with{Attempt=0},win with{Owner="x"},win with{Actor="11"},
            win with{Stage=0},win with{Target=0},win with{Scene=-1},win with{Family="invalid"},win with{Content=0},
            win with{Offered=false},win with{Accepted=false},win with{Admitted=false},win with{Dispatched=false},
            win with{Won=false},win with{Cancelled=true}}){
            var o=Op();var e=x with{Token=o.Id};
            Check(s.RecordJobWin(o,e,(_,_,_)=>e,true)==-1,"invalid");rejected++;
        }
        var stale=Op();var wrong=win with{Token=stale.Id};
        Check(s.RecordJobWin(stale,wrong,(_,_,_)=>wrong with{Instance=42},true)==-1,"admission");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==V(0),"changed");
        Check(s.RecordJobWin(op,win,(_,_,_)=>win,true)==back.Stage,"win "+q);
    }
    using(var s=Open()){
        Check(s.RecordJobWin(op,win,(_,_,_)=>win,true)==back.Stage,"retry");
        Check(s.RecordJobReturn(ret,back,(_,_,_)=>back)==-1,"off");
        foreach(var x in new[]{back with{Win=win with{Instance=42}},back with{Win=win with{Attempt=8}},
            back with{Win=win with{Token="other"}},back with{Win=win with{Won=false}},
            back with{Stage=0},back with{Slot=99},back with{Zone=0},back with{Marker=0},
            back with{Listener=0},back with{Player=false},back with{Flag=true},back with{Arrived=false},back with{Completed=false}}){
            var o=Op();var e=x with{Token=o.Id};
            Check(s.RecordJobReturn(o,e,(_,_,_)=>e,true)==-1,"bad return");rejected++;
        }
        var stale=Op();var wrong=back with{Token=stale.Id};
        Check(s.RecordJobReturn(stale,wrong,(_,_,_)=>wrong with{Arrived=false},true)==-1,"stale");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==back.Stage,"changed return");
        Check(s.RecordJobReturn(ret,back,(_,_,_)=>back,true)==next,"return");
    }
    using(var s=Open()){
        Check(s.RecordJobReturn(ret,back,(_,_,_)=>back,true)==next,"retry");
        var o=Op();var e=back with{Token=o.Id};
        Check(s.RecordJobReturn(o,e,(_,_,_)=>e,true)==-1,"duplicate");
        var log=s.GetQuestSnapshot(Op());
        Check(log.Active.Single().Seq==next && log.Completed.Count==0,"saved");stages++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,rejected}));
