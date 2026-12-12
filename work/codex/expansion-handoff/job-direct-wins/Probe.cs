using Reimagined.Runs;
using System.Text.Json;
using W=Reimagined.Runs.RunService.JobWin;
using R=Reimagined.Runs.RunService.ReleasedJobWin;
var book=QuestCatalog.Load("guarded.json");
var normal=QuestCatalog.Load("data/original-client/quests/proposals/new-job-definitions.json");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int talks=0,reports=0,routes=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"rt-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int q=row.GetProperty("identity")[0].GetInt32(),next=row.GetProperty("next").GetInt32();
    var r=row.GetProperty("route");
    int V(int i)=>r[i].GetInt32();
    var op=Op();
    var win=new W("test","10",7,41,op.Id,q,V(0),V(1),V(2),r[3].GetString()!,V(4),true,true,true,true,true,false);
    var ok=new R(win,7,41,true,false);
    int npc=row.GetProperty("npc").GetInt32();
    routes++;
    RunService Open(bool guarded=true){
        var s=new RunService(jobs,Path.GetFullPath($"job-{q}.json"));s.AttachItems(items,starter);s.AttachQuests(guarded?book:normal);return s;
    }
    using(var s=Open(false)){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,V(0));
        var o=Op();var e=ok with{Win=win with{Token=o.Id}};
        Check(s.ObserveDirectJobWin(o,e,(_,_,_)=>e,true)==-1,"unguarded");
    }
    using(var s=Open()){
        Check(!s.QuestTalk(Op(),q,V(1)).Accepted,"generic");
        Check(!s.QuestInteract(Op(),q,V(1)).Accepted,"interact");
        Check(s.ObserveDirectJobWin(op,ok,(_,_,_)=>ok)==-1,"off");
        Check(s.ObserveDirectJobWin(op,ok,null,true)==-1,"host");
        void Reject(R bad,bool stale=false){
            var o=Op();var e=bad with{Win=bad.Win with{Token=o.Id}};
            Check(s.ObserveDirectJobWin(o,e,(_,_,_)=>stale?ok:e,true)==-1,"bad");rejected++;
        }
        Reject(ok with{Attempt=8});Reject(ok with{Instance=42});
        Reject(ok with{Aborted=true});Reject(ok with{Released=false});
        Reject(ok with{Attempt=8,Win=win with{Attempt=8}},true);
        foreach(var x in new[]{win with{Instance=0},win with{Attempt=0},win with{Owner="x"},win with{Actor="11"},
            win with{Stage=0},win with{Target=0},win with{Scene=-1},win with{Family="invalid"},win with{Content=0},
            win with{Offered=false},win with{Accepted=false},win with{Admitted=false},win with{Dispatched=false},
            win with{Won=false},win with{Cancelled=true}}){
            Reject(ok with{Win=x});
        }
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==V(0),"early");
        Check(s.ObserveDirectJobWin(op,ok,(_,_,_)=>ok,true)==next,"win "+q);
    }
    using(var s=Open()){
        Check(s.ObserveDirectJobWin(op,ok,(_,_,_)=>ok,true)==next,"retry");
        var o=Op();var e=ok with{Win=win with{Token=o.Id}};
        Check(s.ObserveDirectJobWin(o,e,(_,_,_)=>e,true)==-1,"duplicate");
        var log=s.GetQuestSnapshot(Op());
        Check(log.Active.Single().Seq==next && log.Completed.Count==0,"saved");
        switch(r[6].GetString()){
            case "report":
                var result=s.QuestComplete(Op(),q,npc,0);
                Check(result.Accepted && result.Cleared,"report "+q+" "+result.Reason);
                Check(!s.QuestComplete(Op(),q,npc,0).Accepted,"double");
                reports++;break;
            case "talk":
                Check(s.QuestTalk(Op(),q,npc).Accepted,"talk "+q);
                Check(s.GetQuestSnapshot(Op()).Active.Single().Seq>next,"talk step");
                talks++;break;
            default:
                Check(!s.QuestTalk(Op(),q,npc).Accepted,"skip");
                Check(!s.QuestComplete(Op(),q,npc,0).Accepted,"skip report");break;
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,rejected,talks,reports}));
