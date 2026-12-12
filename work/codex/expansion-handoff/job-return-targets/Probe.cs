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
        if(row.TryGetProperty("extra",out var extra)){
            foreach(var a in extra.EnumerateArray()){
                var badOp=Op();var bad=back with{Token=badOp.Id,Listener=a.GetInt32()};
                Check(s.RecordJobReturn(badOp,bad,(_,_,_)=>bad,true)==-1,"auxiliary");rejected++;
            }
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

{
    const int id=69613;
    RunService Start(){
        var s=new RunService(jobs,Path.GetFullPath("arrival.json"));s.AttachQuests(book);return s;
    }
    var op=Op();
    var e=new RunService.JobArrival("test","10",op.Id,7,id,7,19,5020000,971,8792120,true,false,true,true);
    using(var s=Start()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),id,6);
        var early=Op();var bad=e with{Token=early.Id};
        Check(s.ObserveHeadquarters(early,bad,_=>bad,true)==-1,"early");
        Check(s.QuestTalk(Op(),id,1036654).Accepted,"prior talk");
    }
    using(var s=Start()){
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==7,"talk saved");
        Check(s.ObserveHeadquarters(op,e,_=>e)==-1,"off");
        Check(s.ObserveHeadquarters(op,e,null,true)==-1,"no host");
        foreach(var x in new[]{e with{Quest=69614},e with{Stage=2},e with{Attempt=0},e with{Actor="11"},
            e with{Owner="unknown"},e with{Slot=20},e with{Listener=1036631},e with{Zone=141},e with{Marker=0},
            e with{Player=false},e with{FlagBefore=true},e with{Arrived=false},e with{Completed=false}}){
            var o=Op();var bad=x with{Token=o.Id};
            Check(s.ObserveHeadquarters(o,bad,_=>bad,true)==-1,"invalid");rejected++;
        }
        var stale=Op();var mismatch=e with{Token=stale.Id};
        Check(s.ObserveHeadquarters(stale,mismatch,_=>mismatch with{Attempt=6},true)==-1,"stale");
        Check(s.ObserveHeadquarters(op,e,_=>e,true)==255,"arrival");
    }
    using(var s=Start()){
        Check(s.ObserveHeadquarters(op,e,_=>e,true)==255,"retry");
        var other=Op();var again=e with{Token=other.Id};
        Check(s.ObserveHeadquarters(other,again,_=>again,true)==-1,"duplicate");
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==255,"arrival saved");stages++;
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,stages,rejected}));
