using Reimagined.Runs;
using System.Text.Json;
using S=Reimagined.Runs.RunService;
using W=Reimagined.Runs.RunService.JobWin;
using R=Reimagined.Runs.RunService.ReleasedJobWin;
var hits=new List<int[]>();
void Hit(int q,int s)=>hits.Add([q,s]);
var results=new List<object>();
{
var book=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
int stages=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"pair-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("job-item-pairs.json"));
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
        Check(s.ObserveJobDelivery(ret,d,(_,_,_)=>d,true)==next,"trade");Hit(q,stage+1);
    }
    using(var s=Open()){
        Check(s.ObserveJobDelivery(ret,d,(_,_,_)=>d,true)==next,"retry");
        var o=Op();var bad=d with{Token=o.Id};
        Check(s.ObserveJobDelivery(o,bad,(_,_,_)=>bad,true)==-1,"duplicate");
        var p=s.GetQuestSnapshot(Op()).Active.Single();
        Check(p.Seq==next && p.Counters.GetValueOrDefault("UI8BH")==0,"end");stages++;
    }
}
results.Add(new{checks,stages,rejected});
}
{
var book=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"items-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("job-item-counts.json"));


foreach(var row in cases.RootElement.EnumerateArray()){
    int q=row.GetProperty("identity")[0].GetInt32();
    int start=row.GetProperty("identity")[1].GetInt32();
    var path=Path.GetFullPath($"count-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    using(var s=Open()){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,start);}
    foreach(var r in row.GetProperty("routes").EnumerateArray()){
        int V(int i)=>r[i].GetInt32();
        int stage=V(0);
        bool drop=q==67596 && stage==3,trade=stage!=start;
        int times=drop?3:1;
        for(int i=0;i<times;i++){
            var op=Op();
            int before=trade?V(6):i,after=drop?i+1:q==67596?0:1;
            var e=new S.ItemCountEvent("test","10",op.Id,8,q,stage,V(1),V(2),V(3),V(4),V(5),V(7),
                drop?77+i:0,before,after,trade?V(6):0,true,true,false,trade);
            int next=i+1==times?stage+1:stage;
            using(var s=Open()){
                void Bad(S.ItemCountEvent x){
                    var o=Op();var bad=x with{Token=o.Id};
                    Check(s.ObserveJobItemCount(o,bad,(_,_,_)=>bad,true)==-1,"invalid "+stage);rejected++;
                }
                foreach(var x in new[]{e with{Actor="12"},e with{Owner="other"},e with{Stage=255},e with{Attempt=0},
                    e with{Zone=0},e with{Place=1},e with{Slot=99},e with{Target=0},e with{Condition=11},
                    e with{Item=0},e with{Trade=!trade},e with{Offered=9},e with{Active=false},e with{Successful=false},
                    e with{Cancelled=true},e with{Before=9},e with{After=9},e with{Source=drop?0:1}})Bad(x);
                if(trade||i>0)Bad(e with{Attempt=9});
                if(trade)Bad(e with{After=after==0?1:0});
                if(drop && i>0)Bad(e with{Source=77});
                Check(s.ObserveJobItemCount(op,e,(_,_,_)=>e)==-1,"off");
                Check(s.ObserveJobItemCount(op,e,(_,_,_)=>e with{Attempt=10},true)==-1,"host");
                Check(s.ObserveJobItemCount(op,e,(_,_,_)=>e,true)==next,"credit");if(trade)Hit(q,stage);
                credits++;Bad(e);
            }
            using var afterOpen=Open();
            Check(afterOpen.ObserveJobItemCount(op,e,(_,_,_)=>e,true)==next,"retry");
            var p=afterOpen.GetQuestSnapshot(Op()).Active.Single();
            Check(p.Seq==next && p.Counters.GetValueOrDefault("UI8BH")==after,"quantity");
        }
    }
}
results.Add(new{checks,routes,rejected,credits});
}
{
var book=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
int routes=0,checks=0,n=0,rejected=0,credits=0;
Operation Op()=>new($"range-object-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("job-range-objects.json"));


int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
foreach(var row in cases.RootElement.EnumerateArray())
foreach(var order in orders){
    int V(int i)=>row.GetProperty("identity")[i].GetInt32();
    int q=V(0),stage=V(1);
    var path=Path.GetFullPath($"route-{++routes}.json");
    S Open(){var s=new S(jobs,path);s.AttachQuests(book);return s;}
    var op=Op();
    var kills=order.Select((j,i)=>{
        var r=row.GetProperty("enemies")[j];
        return new S.JobEnemyReceipt(45,r[0].GetInt32(),r[1].GetInt32(),20+j,20+j,i,i+1,true,true,true);
    }).ToArray();
    var e=new S.JobObjectEvent("test","10",8,op.Id,45,q,stage,V(4),V(5),V(6),V(7),V(8),0,true,false,true,true,false,true,kills);
    var x=new S.RangeObject(e,V(2),V(3),true,true,V(9),q==67598?1:0);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);
        void Bad(S.RangeObject a){
            var o=Op();var bad=a with{Event=a.Event with{Token=o.Id}};
            Check(s.ObserveRangeObject(o,bad,_=>bad,true)==-1,"invalid");rejected++;
        }
        Bad(x with{Entered=false});Bad(x with{FlagAfter=false});Bad(x with{Range=V(8)});
        Bad(x with{Received=2});Bad(x with{Item=1});
        foreach(var a in new[]{e with{FlagBefore=true},e with{Cancelled=true},e with{InteractionSucceeded=false},
            e with{ObjectId=q==67560?2006416:2006345},e with{Placement=V(8)},e with{Encounter=46},
            e with{Kills=kills[..2]},e with{Kills=[kills[0],kills[0] with{Before=1,After=2},kills[2]]},
            e with{Kills=[kills[0],kills[1],kills[2] with{Attributed=false}]}})
            Bad(x with{Event=a});
        Check(s.ObserveRangeObject(op,x,_=>x)==-1,"off");
        Check(s.ObserveRangeObject(op,x,_=>x,true)==stage+1,"complete");credits++;
        Bad(x);
    }
    using(var s=Open()){
        Check(s.ObserveRangeObject(op,x,_=>x,true)==stage+1,"retry");
        if(q==67560)Check(s.QuestTalk(Op(),q,1015197).Accepted,"rescue talk");
    }
    if(q!=67598)continue;
    foreach(int j in new[]{4,5}){
        using var s=Open();
        var o=Op();
        var t=new S.ItemCountEvent("test","10",o.Id,8,q,j,j==4?21:24,j==4?1011935:1015046,398,
            j==4?5810995:5931060,2001875,0,0,1,j==4?1:0,1,true,true,false,true);
        foreach(var a in new[]{t with{Attempt=9},t with{Target=0},t with{Cancelled=true},t with{Successful=false},
            t with{After=1-t.After},t with{Trade=false},t with{Item=0}}){
            var y=Op();var b=a with{Token=y.Id};
            Check(s.ObserveDragonTrade(y,b,_=>b,true)==-1,"bad trade");rejected++;
        }
        Check(s.ObserveDragonTrade(o,t,_=>t)==-1,"off trade");
        Check(s.ObserveDragonTrade(o,t,_=>t,true)==(j==4?5:255),"trade");Hit(q,j);
        var again=Op();var repeat=t with{Token=again.Id};
        Check(s.ObserveDragonTrade(again,repeat,_=>repeat,true)==-1,"duplicate trade");
        credits++;
    }
    using var after=Open();
    var p=after.GetQuestSnapshot(Op()).Active.Single();
    Check(p.Seq==255 && p.Counters.GetValueOrDefault("UI8BH")==0,"spent");
}
results.Add(new{checks,routes,rejected,credits});
}
{
var book=QuestCatalog.Load("guarded.json");
var normal=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int wrongChannel=0,steps=0,reports=0,routes=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"rt-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("job-battle-sweep.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int q=row.GetProperty("identity")[0].GetInt32(),next=row.GetProperty("next").GetInt32();
    var r=row.GetProperty("route");
    int V(int i)=>r[i].GetInt32();
    var op=Op();
    var win=new W("test","10",7,41,op.Id,q,V(0),V(1),V(2),r[3].GetString()!,V(4),true,true,true,true,true,false);

    int turn=row.GetProperty("report").GetInt32();
    routes++;
    RunService Open(){
        var s=new S(jobs,Path.GetFullPath($"all-{q}.json"));s.AttachItems(items,starter);s.AttachQuests(book);return s;
    }
    if(row.GetProperty("returnRequired").GetBoolean()){
    var ret=Op();
    var arrival=new S.JobReturn(win,ret.Id,V(0)+1,V(5),V(6),V(7),5020000,true,false,true,true);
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

        var z=Op();var cross=win with{Token=z.Id};
        Check(s.ObserveDirectJobWin(z,new R(cross,7,41,true,false),(_,_,_)=>new R(cross,7,41,true,false),true)==-1,"bypass return");wrongChannel++;
        Check(s.RecordJobWin(op,win,(_,_,_)=>win,true)==V(0)+1,"win");
    }
    using(var s=Open()){
        Check(!s.QuestComplete(Op(),q,turn,0).Accepted,"early");
        var bad=Op();var stale=arrival with{Token=bad.Id,Win=win with{Instance=42}};
        Check(s.RecordJobReturn(bad,stale,(_,_,_)=>stale,true)==-1,"stale");
        Check(s.RecordJobReturn(ret,arrival,(_,_,_)=>arrival,true)==next,"arrival");
    }

    }else{
    var ok=new R(win,7,41,true,false);
    using(var s=Open()){
        s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,q==67553?1:V(0));
        if(q==67553){
            int P(int j)=>row.GetProperty("pickup")[j].GetInt32();
            var u=Op();var v=Op();
            var a=new S.JobPickup("test","10",7,u.Id,q,1,P(2),P(3),P(4),P(5),P(6),true,true,true,0,1,0,null);
            var d=new S.JobDelivery(a,v.Id,2,P(7),P(8),P(9),P(10),P(11),P(2),1,0,1,true,true,true);
            Check(s.ObserveJobPickup(u,a,(_,_,_)=>a,true)==2,"pickup");
            Check(s.ObserveJobDelivery(v,d,(_,_,_)=>d,true)==3,"delivery");Hit(q,2);
        }
        Check(!s.QuestComplete(Op(),q,turn,0).Accepted,"early");
        var z=Op();var cross=win with{Token=z.Id};
        Check(s.RecordJobWin(z,cross,(_,_,_)=>cross,true)==-1,"wrong channel");wrongChannel++;
        Check(s.ObserveDirectJobWin(op,ok,(_,_,_)=>ok,true)==next,"win");
    }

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
            case "job-mixed-contact":{
                var e=new S.JobMixedContact("test","10",7,o.Id,42,q,I(1),I(2),I(3),I(4),I(5),I(6),I(7),true,false,true,true,false,true,[]);
                Check(s.ObserveJobMixedContact(o,e,(_,_,_)=>e,true)==after,"mixed");break;}
            case "site":{
                var e=new S.SiteCredit("test","10",o.Id,7,q,I(1),I(2),I(3),I(4),I(5),I(6),false,0,1,true,false,true);
                Check(s.ObserveJobSite(o,e,(_,_,_)=>e,true)==after,"site");break;}
            case "job-single-contact":{
                var e=new S.JobContact("test","10",7,o.Id,q,I(1),I(2),I(3),I(4),I(5),0,false,true,true,true,true,false,false);
                Check(s.ObserveJobContact(o,e,(_,_,_)=>e,true)==after,"contact");break;}
            case "job-search-contact":{
                var e=new S.JobSearch("test","10",7,o.Id,q,I(1),I(2),I(3),I(4),I(5),I(6),true,0,false,true,true,true,true,false,false);
                Check(s.ObserveJobSearch(o,e,(_,_,_)=>e,true)==after,"search");break;}
            case "trade":{
                var e=new S.PostWinTrade("test","10",o.Id,7,q,I(1),I(2),I(3),I(4),I(5),I(6),I(7),1,0,true,true,true,false);
                int Trade(Operation u,S.PostWinTrade t,bool on=false)=>q==68121?
                    s.ObservePostWinTrade(u,t,(_,_,_)=>t,on):s.ObserveTalkDelivery(u,t,(_,_,_)=>t,on);
                Check(Trade(o,e)==-1,"off");
                foreach(var x in new[]{e with{Before=0},e with{After=1},e with{Item=0},e with{Scene=0},e with{Npc=0},
                    e with{Cancelled=true},e with{Committed=false},e with{Dispatched=false},e with{Actor="11"}}){
                    var z=Op();var bad=x with{Token=z.Id};
                    Check(Trade(z,bad,true)==-1,"bad");rejected++;
                }
                Check(Trade(o,e,true)==after,"trade");Hit(q,I(1));break;}
            case "action":{
                var e=new S.PlacedAction("test","10",o.Id,7,42,q,I(1),I(2),I(3),I(4),I(5),I(6),0,true,true,false,false,true);
                Check(s.ObservePlacedAction(o,e,(_,_,_)=>e,true)==after,"action");break;}
            case "job-escort-info":{
                var e=new S.EscortInfo("test","10",o.Id,7,q,I(1),I(2),I(3),I(4),I(5),130,1046345,777,true,true,true,true,true,true,false,0,1,false,I(1)!=6);
                Check(s.ObserveEscortInfo(o,e,(_,_,_)=>e,true)==after,"escort");break;}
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
results.Add(new{checks,routes,steps,rejected,reports,wrongChannel});
}
{
var book=QuestCatalog.Load("guarded.json");
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int stages=0,checks=0,n=0,rejected=0,reports=0;
Operation Op()=>new($"items-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("job-item-progress.json"));
foreach(var row in cases.RootElement.EnumerateArray()){
    int I(string k)=>row.GetProperty(k).GetInt32();
    int q=I("q"),stage=I("stage"),after=I("after");
    var mode=row.GetProperty("mode").GetString()!;
    var lines=row.GetProperty("lines").EnumerateArray().Select(x=>{
        int qty=x[1].GetInt32();
        return new S.ItemProof(x[0].GetInt32(),qty,qty,mode=="use"?null:mode=="show"?qty:0);
    }).ToArray();
    var op=Op();
    var e=new S.ItemProgress("test","10",op.Id,7,41,q,stage,mode,I("target"),I("zone"),I("place"),
        true,true,true,false,mode=="use"?false:null,lines);
    bool resume=q==68115 && stage==6;
    S Open(string tag=""){
        var s=new S(jobs,Path.GetFullPath($"job-{q}-{(resume?5:stage)}{tag}.json"));
        s.AttachItems(items,starter);s.AttachQuests(book);return s;
    }
    if(resume){
        using var skip=Open("skip");skip.CreateCharacter(Op(),"GLA");skip.AtLastDuty(Op(),q,stage);
        Check(skip.ObserveItemProgress(op,e,(_,_,_)=>e,true)==-1,"missing show");
    }
    using(var s=Open()){
        if(!resume){s.CreateCharacter(Op(),"GLA");s.AtLastDuty(Op(),q,stage);}
        Check(s.ObserveItemProgress(op,e,(_,_,_)=>e)==-1,"disabled");
        Check(s.ObserveItemProgress(op,e,null,true)==-1,"no host");
        void Reject(S.ItemProgress x,bool stale=false){
            var u=Op();var bad=x with{Token=u.Id};
            Check(s.ObserveItemProgress(u,bad,(_,_,_)=>stale?bad with{Instance=42}:bad,true)==-1,"bad "+q);rejected++;
        }
        Reject(e,true);
        foreach(var x in new[]{e with{Attempt=0},e with{Instance=0},e with{Actor="11"},e with{Active=false},
            e with{Zone=0},e with{Place=0},e with{Target=0},e with{Mode="bad"},e with{Cancelled=true},
            e with{Resolved=false},e with{Dispatched=false},e with{PriorFlag=true},e with{Lines=[]}})Reject(x);
        if(resume)Reject(e with{Attempt=8});
        if(mode=="use")Reject(e with{PriorFlag=null});
        for(int i=0;i<lines.Length;i++){
            Reject(e with{Lines=lines.Where((_,j)=>j!=i).ToArray()});
            foreach(var line in new[]{lines[i] with{Held=0},lines[i] with{Offered=0},lines[i] with{After=9},lines[i] with{Item=0}}){
                var bad=lines.ToArray();bad[i]=line;Reject(e with{Lines=bad});
            }
        }
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==stage,"unchanged");
        Check(s.ObserveItemProgress(op,e,(_,_,_)=>e with{Lines=lines.ToArray()},true)==after,"record "+q+" "+stage);Hit(q,stage);
    }
    using var back=Open();
    Check(back.ObserveItemProgress(op,e,(_,_,_)=>e,true)==after,"retry");
    var o=Op();var dup=e with{Token=o.Id};
    Check(back.ObserveItemProgress(o,dup,(_,_,_)=>dup,true)==-1,"duplicate");
    var p=back.GetQuestSnapshot(Op()).Active.Single();
    Check(p.Seq==after,"saved");
    if(mode=="show")Check(p.Counters["UI8BH"]==1,"retained");
    foreach(var t in row.GetProperty("talks").EnumerateArray()){
        Check(back.GetQuestSnapshot(Op()).Active.Single().Seq==t[0].GetInt32(),"pre talk");
        Check(back.QuestTalk(Op(),q,t[1].GetInt32()).Accepted,"talk "+q);
    }
    Check(back.GetQuestSnapshot(Op()).Active.Single().Seq==I("end"),"end");
    if(I("end")==255){
        var claim=Op();var result=back.QuestComplete(claim,q,I("npc"),0);
        Check(result.Accepted && result.Cleared,"report "+q+" "+result.Reason);
        Check(back.QuestComplete(claim,q,I("npc"),0).Accepted,"retry claim");
        Check(!back.QuestComplete(Op(),q,I("npc"),0).Accepted,"twice");reports++;
    }else Check(!back.QuestComplete(Op(),q,I("npc"),0).Accepted,"premature");
    stages++;
}
results.Add(new{checks,stages,rejected,reports});
}
Console.WriteLine(JsonSerializer.Serialize(new{hits,results}));
