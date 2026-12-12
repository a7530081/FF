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
int wrongChannel=0,steps=0,reports=0,routes=0,checks=0,n=0,rejected=0;
Operation Op()=>new($"rt-{++n}","test","10");
void Check(bool ok,string why){if(!ok)throw new Exception(why);checks++;}
using var cases=JsonDocument.Parse(File.ReadAllBytes("cases.json"));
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
            Check(s.ObserveJobDelivery(v,d,(_,_,_)=>d,true)==3,"delivery");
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
                Check(Trade(o,e,true)==after,"trade");break;}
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
Console.WriteLine(JsonSerializer.Serialize(new{checks,routes,steps,rejected,reports,wrongChannel}));
