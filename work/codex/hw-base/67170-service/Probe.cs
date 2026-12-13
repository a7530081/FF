#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;
using E=Reimagined.Runs.DutyObjective;
using P=Reimagined.Runs.PhysicalDuty;
using S=Reimagined.Runs.StoryDuty;
using T=Reimagined.Runs.DutyTurnIn;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0,following=0,wins=0,returned=0,targets=0;
Operation Op()=>new($"song67171-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
int[] prizes=[10806,10890,10932,5825];
for(int i=0;i<4;i++)
{
    R.RouteLedger? host=null;
    R.SongTrace? trace=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"song67171-{i}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachSongTrace(k=>trace);
        return svc;
    }
    long start;
    {
    var k=new R.RouteKey("offline","10",67170,100+i);
    host=new(k,0,null,null,null);
    var first=new R.OpeningVisit(new(k,new(1012589,5852736,418,null),new(1,[],[],[]),null,true,true,true,false),null,null,0,true,true,null);
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),67169,56);
        No(svc.TakeWyrm(Op(),k,first,true));
        No(svc.TakeWyrm(Op(),k,first,false,true));
        No(svc.TakeWyrm(Op(),k,first with {Accepted=null},true,true));
        var ok=svc.TakeWyrm(Op(),k,first,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"offer "+ok.Reason);
    }
    var prompt=new P.Open(3,"LogMessageContentOpen",39,307);
    host=new(k,1,null,null,null);
    var talk=new R.SceneVisit(k,new(1013168,5860757,418,0),new(2,[new(1013169,5860758,418,2),new(1013170,5860759,418,3),new(1012745,5860756,418,1)],[],[]),0,true,true,true,false);
    var unlock=talk with {Cast=new(3,[],[],[945])};
    using(var s=Open()){
        No(s.WyrmTalk(Op(),k,talk,unlock,0,false,prompt));
        No(s.WyrmTalk(Op(),k,talk,unlock,0,false,null,true));
        No(s.WyrmTalk(Op(),k,talk,unlock,0,true,prompt,true));
        No(s.WyrmTalk(Op(),k,talk,unlock,1,false,prompt,true));
        No(s.WyrmTalk(Op(),k,talk,unlock with {Cast=new(3,[],[],[])},0,false,prompt,true));
        No(s.WyrmTalk(Op(),k,talk with {Target=talk.Target with {Slot=7}},unlock,0,false,prompt,true));
        var ok=s.WyrmTalk(Op(),k,talk,unlock,0,false,prompt,true);
        Check(ok.Accepted && ok.Entry?.Seq==2,"talk "+ok.Reason);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,2,39,39,1065);
    var entry=new P.Entry(t,t,new(418,5860760,2005463,852814,0,1900618),true,true,true,true,1065);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,2,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5,true,true,false);
    host=new(k,2,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.WyrmWon(Op(),k,entry,show,verdict));
        Hold(s.WyrmWon(Op(),k,entry with {Object=entry.Object with {Zone=1065}},show,verdict,true));
        Hold(s.WyrmWon(Op(),k,entry,show,null,true));
        Hold(s.WyrmWon(Op(),k,entry,null,verdict,true));
        Hold(s.WyrmWon(Op(),k with {Attempt=33},entry,show,verdict,true));
        var ok=s.WyrmWon(Op(),k,entry,show,verdict,true);
        Check(ok.Accepted && ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);
        win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(a,3,11,1,5020000,400,1,false,true,null);
    var back=Op();
    host=new(k,3,t,win,null);
    using(var s=Open()){
        Hold(s.WyrmBack(Op(),k,win,arrival,10189408,13,[838,839,840,841,842],true));
        Hold(s.WyrmBack(Op(),k,win,arrival,5860775,13,[838,839,840,841,842],true,true));
        Hold(s.WyrmBack(Op(),k,win,arrival with {Slot=7},10189408,13,[838,839,840,841,842],true,true));
        Hold(s.WyrmBack(Op(),k,win,arrival,10189408,13,[838,839,840,842],true,true));
        Hold(s.WyrmBack(Op(),k,win,arrival with {PriorFlag=true},10189408,13,[838,839,840,841,842],true,true));
        var ok=s.WyrmBack(back,k,win,arrival,10189408,13,[838,839,840,841,842],true,true);
        Check(ok.Accepted && ok.Entry?.Seq==255,"back "+ok.Reason);
    }

    var actor=new R.SceneActor(1012746,5860776,400,12);
    var visit=new R.SceneVisit(k,actor,new(14,[],[],[]),null,true,true,true,false);
    var pay=Op();
    var proof=new R.SingleSlotProof(k,pay.Id,actor,14,true,false,false,true,false,null,-1,0,null,1,2,3,4,5,6,[],[]);
    InventorySnapshot before;
    using(var s=Open()){
        before=s.GetInventorySnapshot(Op());
        host=new(k,255,t,win,"fake");
        No(s.WyrmReport(Op(),win,arrival,"fake",k,visit,(_,id)=>proof with {Operation=id},true));
        host=host with {ReturnedId=back.Id};
        No(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof));
        No(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {DefaultHandled=null},true));
        No(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {Completed=4},true));
        var ok=s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true);
        Check(ok.Accepted && ok.Cleared,"payment "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true).Accepted,"repeat");
        No(s.WyrmReport(Op(),win,arrival,back.Id,k,visit,(_,id)=>proof with {Operation=id},true));
        var after=s.GetInventorySnapshot(Op());
        start=after.Gil;
        int Count(InventorySnapshot inv)=>inv.Slots.Where(x=>x.ItemId==12073 && !x.Hq).Sum(x=>x.Quantity);
        Check(start-before.Gil==5000 && Count(after)-Count(before)==1 && s.GetQuestSnapshot(Op()).Completed.Contains(67170),"balance");
        wins++;returned++;
    }
    }
    foreach(bool a in new[]{true,false}){
        var k=new R.RouteKey("offline","10",a?67171:67172,1+i);
        R.SceneActor giver=a?new(1012746,5860776,400,null):new(1014110,5899672,400,null);
        R.SceneActor receiver=a?new(1013172,5860836,400,0):new(1012750,5861457,418,1);
        R.SceneVisit Visit(R.SceneActor target,int scene)=>new(k,target,new(scene,[],[],[]),a?null:0,true,true,true,false);
        var v=Visit(giver,1);
        var offer=new R.SongOffer(v,0,true,true,a?null:0,a?null:false);
        host=new(k,0,null,null,null);
        using(var svc=Open()){
            trace=null;
            No(svc.TakeSong(Op(),k,offer,true));
            trace=new(k,0,true,true,true,false,[0,1],[],[]);
            No(svc.TakeSong(Op(),k,offer));
            foreach(var bad in new[]{offer with {AL=1},offer with {Flag=true},offer with {Eligible=null},
                offer with {Accepted=false},offer with {Visit=v with {Cancelled=true}},
                offer with {Visit=v with {Target=giver with {Slot=1}}},
                offer with {Visit=v with {Target=giver with {Level=a?5899672:5860776}}}})
                No(svc.TakeSong(Op(),k,bad,true));
            var take=Op();
            var ack=svc.TakeSong(take,k,offer,true);
            Check(ack.Entry?.Seq==255 && !ack.Cleared && ack.Reward==null,"accept "+ack.Reason);
            Check(svc.TakeSong(take,k,offer,true).Accepted,"retry");
            No(svc.TakeSong(Op(),k,offer,true));
        }
        var x=Visit(receiver,4);
        var report=new R.SongReport(x,a?-1:i,true,true);
        var pay=Op();
        using(var svc=Open()){
            var good=new R.SongTrace(k,255,true,true,true,false,[2,3,4],a?[5899672]:[],a?[843,844,845]:[846,847,849,850]);
            trace=good;
            No(svc.PaySong(Op(),k,report,true));
            host=new(k,255,null,null,null);
            No(svc.PaySong(Op(),k,report));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=0},
                good with {Allowed=null},good with {Dispatched=false},good with {Finished=null},good with {Cancelled=true},
                good with {Scenes=[3,2,4]},good with {BoundLevels=[5860776]},good with {Films=good.Films[1..]},
                good with {Films=[846,847,848,849,850]}}){
                trace=bad;No(svc.PaySong(Op(),k,report,true));
            }
            trace=good;
            foreach(var bad in new[]{report with {Accepted=false},report with {Completed=null},
                report with {Choice=a?0:-1},report with {Choice=4},report with {Visit=v},
                report with {Visit=x with {Cancelled=true}},report with {Visit=x with {Target=receiver with {Slot=2}}},
                report with {Visit=x with {Target=receiver with {Area=419}}},report with {Visit=x with {Target=giver}}})
                No(svc.PaySong(Op(),k,bad,true));
            Check(svc.GetInventorySnapshot(Op()).Gil==start+(a?0:761),"before");
            var ack=svc.PaySong(pay,k,report,true);
            Check(ack.Accepted && ack.Cleared && ack.Reward?.Gil==(a?761:681),"report "+ack.Reason);
            paid++;
        }
        using(var svc=Open()){
            Check(svc.PaySong(pay,k,report,true).Accepted,"retry pay");
            No(svc.PaySong(Op(),k,report,true));
            var inv=svc.GetInventorySnapshot(Op());
            Check(inv.Gil==start+(a?761:1442),"double");
            foreach(int id in prizes){
                var slots=inv.Slots.Where(s=>s.ItemId==id);
                Check(slots.Sum(s=>s.Quantity)==(!a && id==prizes[i]?(i==3?5:1):0) && slots.All(s=>s.Hq==(id!=5825)),"prize");
            }
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,prizes,wins,returned}));
