using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
using W=Reimagined.Runs.RunService.JobWin;
using R=Reimagined.Runs.RunService.ReleasedJobWin;
var book=QuestCatalog.Load("guarded.json");
var normal=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int steps=0,reports=0,routes=0,checks=0,n=0,rejected=0;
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
    var arrival=new S.JobReturn(win,ret.Id,V(0)+1,V(5),V(6),V(7),5020000,true,false,true,true);
    routes++;
    RunService Open(){
        var s=new S(jobs,Path.GetFullPath($"ret-{q}.json"));s.AttachItems(items,starter);s.AttachQuests(book);return s;
    }
    int turn=row.GetProperty("report").GetInt32();
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,V(0));
    }
    if(q==68098){
        var tx=Op();
        var t=new S.BattleTrade("test","10",tx.Id,7,q,5,16,1021866,137,6877305,22,2002195,1,0,true,true,false);
        using(var s=Open()){
            var pre=Op();var missing=win with{Token=pre.Id};
            Check(s.RecordJobWin(pre,missing,(_,_,_)=>missing,true)==-1,"missing trade");
            Check(s.RecordBattleTrade(tx,t,_=>t,true)==5,"trade");
        }
        using(var s=Open()){
            Check(s.RecordBattleTrade(tx,t,_=>t,true)==5,"retry trade");
            var wrong=Op();var stale=win with{Token=wrong.Id,Attempt=8};
            Check(s.RecordJobWin(wrong,stale,(_,_,_)=>stale,true)==-1,"trade attempt");
        }
    }
    using(var s=Open()){
        Check(s.RecordJobWin(op,win,(_,_,_)=>win,true)==V(0)+1,"win");
    }
    using(var s=Open()){
        Check(!s.QuestComplete(Op(),q,turn,0).Accepted,"early");
        var bad=Op();var stale=arrival with{Token=bad.Id,Win=win with{Instance=42}};
        Check(s.RecordJobReturn(bad,stale,(_,_,_)=>stale,true)==-1,"stale");
        Check(s.RecordJobReturn(ret,arrival,(_,_,_)=>arrival,true)==next,"arrival");
    }
    foreach(var step in row.GetProperty("steps").EnumerateArray()){
        using var s=Open();
        int I(int j)=>step.GetProperty("identity")[j].GetInt32();
        int after=step.GetProperty("after").GetInt32();
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==I(1),"resume");
        Check(!s.QuestComplete(Op(),q,turn,0).Accepted,"skip");
        var o=Op();
        switch(step.GetProperty("kind").GetString()){
            case "talk":{
                Check(s.QuestTalk(o,q,I(2)).Accepted,"talk "+q);
                Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==after,"after talk");break;}

            case "action":{
                var e=new S.PlacedAction("test","10",o.Id,7,42,q,I(1),I(2),I(3),I(4),I(5),I(6),0,true,true,false,false,true);
                Check(s.ObservePlacedAction(o,e,(_,_,_)=>e,true)==after,"action");break;}
            case "job-escort-info":{
                var e=new S.EscortInfo("test","10",o.Id,7,q,I(1),I(2),I(3),I(4),I(5),130,1046345,777,true,true,true,true,true,true,false,0,1,false,I(1)!=6);
                Check(s.ObserveEscortInfo(o,e,(_,_,_)=>e,true)==after,"escort");break;}
            case "job-single-contact":{
                var e=new S.JobContact("test","10",7,o.Id,q,I(1),I(2),I(3),I(4),I(5),0,false,true,true,true,true,false,false);
                Check(s.ObserveJobContact(o,e,(_,_,_)=>e,true)==after,"contact");break;}
            default: throw new Exception();
        }
        steps++;
    }
    using var back=Open();
    Check(back.GetQuestSnapshot(Op()).Active.Single().Seq==255,"ready");
    Check(!back.QuestComplete(Op(),q,0,0).Accepted,"wrong report");
    var claim=Op();var result=back.QuestComplete(claim,q,turn,0);
    Check(result.Accepted && result.Cleared,"report "+q+" "+result.Reason);
    Check(back.QuestComplete(claim,q,turn,0).Accepted,"retry");
    Check(!back.QuestComplete(Op(),q,turn,0).Accepted,"duplicate");
    reports++;
}

int actions=0,orders=0;
using var data=JsonDocument.Parse(File.ReadAllBytes("actions.json"));
foreach(var row in data.RootElement.EnumerateArray()){
    int I(string key)=>row.GetProperty(key).GetInt32();
    int q=I("q"),stage=I("s");actions++;
    var t=row.GetProperty("targets").EnumerateArray().ToArray();
    int[][] perms=t.Length==1?[[0]]:[[0,1,2],[1,0,2],[2,0,1],[0,2,1],[1,2,0],[2,1,0]];
    foreach(var perm in perms){
        orders++;
        S Open(){var s=new S(jobs,Path.GetFullPath($"action-{orders}.json"));s.AttachQuests(book);return s;}
        using(var s=Open()){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);}
        int prior=0;
        foreach(int j in perm){
            int V(int i)=>t[j][i].GetInt32();
            var op=Op();
            var e=new S.PlacedAction("test","10",op.Id,7,42,q,stage,V(0),V(1),V(2),V(3),I("action"),prior,true,true,false,false,true);
            int expected=prior+1==perm.Length?I("after"):stage;
            using(var s=Open()){
                Check(s.ObservePlacedAction(op,e,(_,_,_)=>e)==-1,"off");
                foreach(var x in new[]{e with{Instance=0},e with{Zone=0},e with{Level=0},e with{Action=0},e with{Target=0},
                    e with{Bit=0},e with{Cancelled=true},e with{Resolved=false},e with{Match=false},e with{FlagBefore=true},
                    e with{FlagAfter=false},e with{Actor="11"},e with{Prior=99}}){
                    var z=Op();var bad=x with{Token=z.Id};
                    Check(s.ObservePlacedAction(z,bad,(_,_,_)=>bad,true)==-1,"invalid");rejected++;
                }
                Check(s.ObservePlacedAction(op,e,(_,_,_)=>e,true)==expected,"record "+q);
            }
            using var after=Open();
            Check(after.ObservePlacedAction(op,e,(_,_,_)=>e,true)==expected,"retry");
            var o=Op();var dup=e with{Token=o.Id,Prior=++prior};
            Check(after.ObservePlacedAction(o,dup,(_,_,_)=>dup,true)==-1,"repeat");
            Check(after.GetQuestSnapshot(Op()).Active.Single().Seq==expected,"saved");
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,steps,rejected,reports,actions,orders}));
