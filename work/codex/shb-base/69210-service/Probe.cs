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
Operation Op()=>new($"hermit-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}
void Hold(S.Ack r){Check(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");denied++;}
for(int i=0;i<2;i++)
{
    R.RouteLedger? host=null;
    R Open(){
        var svc=new R(jobs,Path.GetFullPath($"hermit-{i}.json"));
        svc.AttachItems(items,starter);
        svc.AttachQuests(book);
        svc.AttachRouteLedger((o,c,q)=>host);
        return svc;
    }
    long start;
    {
    var k=new R.RouteKey("offline","10",69210,100+i);
    host=new(k,0,null,null,null);
    var first=new R.OpeningVisit(new(k,new(1032121,8147080,844,null),new(1,[new(1029566,8153168,844,0),new(1029567,8153169,844,1),new(1032218,8153170,844,2),new(1032219,8153171,844,3)],[],[]),0,true,true,true,false),0,false,0,true,true,null);
    using(var svc=Open()){
        svc.CreateCharacter(Op(),"GLA");
        svc.BeforeContactChain(Op(),69209,80,i==1);
        No(svc.TakeHermit(Op(),k,first,true));
        No(svc.TakeHermit(Op(),k,first,false,true));
        No(svc.TakeHermit(Op(),k,first with {Accepted=null},true,true));
        var ok=svc.TakeHermit(Op(),k,first,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"offer "+ok.Reason);
    }
    var prompt=new P.Open(6,"LogMessageContentOpen",73,834);
    host=new(k,1,null,null,null);
    var talk=new R.SceneVisit(k,new(1031726,8132062,813,4),new(6,[new(1031727,8132063,813,5),new(1031728,8132064,813,6),new(1031729,8132065,813,7)],[],[]),0,true,true,true,false);
    using(var s=Open()){
        No(s.HermitTalk(Op(),k,talk,0,false,prompt));
        No(s.HermitTalk(Op(),k,talk,0,false,null,true));
        No(s.HermitTalk(Op(),k,talk,0,true,prompt,true));
        No(s.HermitTalk(Op(),k,talk,1,false,prompt,true));
        No(s.HermitTalk(Op(),k,talk with {Cast=new(6,[],[],[])},0,false,prompt,true));
        No(s.HermitTalk(Op(),k,talk with {Target=talk.Target with {Slot=7}},0,false,prompt,true));
        var ok=s.HermitTalk(Op(),k,talk,0,false,prompt,true);
        Check(ok.Accepted && ok.Entry?.Seq==2,"talk "+ok.Reason);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,2,692,73,884);
    var entry=new P.Entry(t,t,new(813,8132066,2010808,854172,0,1900759),true,true,true,true,884);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,2,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",9,true,true,false);
    host=new(k,2,t,null,null);
    S.Win win;
    using(var s=Open()){
        Hold(s.HermitWon(Op(),k,entry,show,verdict));
        Hold(s.HermitWon(Op(),k,entry with {Object=entry.Object with {Zone=884}},show,verdict,true));
        Hold(s.HermitWon(Op(),k,entry,show,null,true));
        Hold(s.HermitWon(Op(),k,entry,null,verdict,true));
        Hold(s.HermitWon(Op(),k with {Attempt=33},entry,show,verdict,true));
        var ok=s.HermitWon(Op(),k,entry,show,verdict,true);
        Check(ok.Accepted && ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);
        win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(a,3,14,1,5020000,813,1,false,true,0);
    var back=Op();
    host=new(k,3,t,win,null);
    using(var s=Open()){
        Hold(s.HermitBack(Op(),k,win,arrival,8136666,15,2187,i,true));
        Hold(s.HermitBack(Op(),k,win,arrival,8136667,15,2187,i,true,true));
        Hold(s.HermitBack(Op(),k,win,arrival with {Slot=7},8136666,15,2187,i,true,true));
        Hold(s.HermitBack(Op(),k,win,arrival,8136666,15,2187,1-i,true,true));
        Hold(s.HermitBack(Op(),k,win,arrival with {PriorFlag=true},8136666,15,2187,i,true,true));
        var ok=s.HermitBack(back,k,win,arrival,8136666,15,2187,i,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==255,"back "+ok.Reason);
    }

    var actor=new R.SceneActor(1032451,8227883,813,15);
    var visit=new R.SceneVisit(k,actor,new(16,[],[],[]),null,true,true,true,false);
    var pay=Op();
    var proof=new R.SingleSlotProof(k,pay.Id,actor,16,true,false,false,true,false,null,-1,0,null,1,2,3,4,5,6,[],[]);
    var next=k with {Quest=69211,Attempt=400+i};
    var briefing=new R.OpeningVisit(new(next,actor with {Slot=null},new(1,[],[],[]),null,true,true,true,false),null,null,0,true,true,null);
    InventorySnapshot before;
    using(var s=Open()){
        host=new(next,0,null,null,null);
        No(s.TakePatientBriefing(Op(),next,briefing,true,true,true,true));
        before=s.GetInventorySnapshot(Op());
        host=new(k,255,t,win,"fake");
        No(s.HermitReport(Op(),win,arrival,"fake",k,visit,(_,id)=>proof with {Operation=id},true));
        host=host with {ReturnedId=back.Id};
        No(s.HermitReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof));
        No(s.HermitReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {DefaultHandled=null},true));
        No(s.HermitReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {Completed=4},true));
        var ok=s.HermitReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true);
        Check(ok.Accepted && ok.Cleared,"payment "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.HermitReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true).Accepted,"repeat");
        No(s.HermitReport(Op(),win,arrival,back.Id,k,visit,(_,id)=>proof with {Operation=id},true));
        var after=s.GetInventorySnapshot(Op());
        start=after.Gil;
        Check(start-before.Gil==4800 && s.GetQuestSnapshot(Op()).Completed.Contains(69210),"balance");
        Check(s.GetQuestSnapshot(Op()).Completed.Contains(68784)==(i==1),"history");
        Check(!s.GetQuestSnapshot(Op()).Active.Any(),"automatic acceptance");
        paid++;wins++;returned++;
    }
    host=new(next,0,null,null,null);
    using(var s=Open()){
        No(s.TakePatientBriefing(Op(),next,briefing,true,true,true));
        No(s.TakePatientBriefing(Op(),next,briefing,false,true,true,true));
        No(s.TakePatientBriefing(Op(),next,briefing,true,null,true,true));
        No(s.TakePatientBriefing(Op(),next,briefing,true,true,null,true));
        No(s.TakePatientBriefing(Op(),next,briefing with {Visit=visit},true,true,true,true));
        foreach(var wrong in new[]{actor,new R.SceneActor(1029566,8153168,844,0),new R.SceneActor(1031727,8132063,813,5)})
            No(s.TakePatientBriefing(Op(),next,briefing with {Visit=briefing.Visit with {Target=wrong}},true,true,true,true));
        var ok=s.TakePatientBriefing(Op(),next,briefing,true,true,true,true);
        Check(ok.Accepted && ok.Entry?.Seq==1,"next "+ok.Reason);
    }
    using(var s=Open()){
        Check(s.GetQuestSnapshot(Op()).Active.Single().Seq==1 && s.GetInventorySnapshot(Op()).Gil==start,"restart");
        following++;
    }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,paid,wins,returned,following}));
