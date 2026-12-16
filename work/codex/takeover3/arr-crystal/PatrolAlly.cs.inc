// Synthetic CFC 34 admission, win, return and two alternative post-duty scene receipts.
void VerifyAlly(Func<R> open,int attempt)
{
    void AllyCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"67176 attempt {attempt}: {why}");
    }
    void AllyNo(QuestOutcome a)=>AllyCheck(!a.Accepted && a.Reward==null && a.Entry==null && !a.Cleared,"unexpected credit");
    void AllyHold(S.Ack a)=>AllyCheck(!a.Accepted && a.Entry==null && a.Checkpoint==null,"unexpected victory");
    AllyCheck(attempt is >=1 and <=30,"attempt");
    int scene=attempt%2==1?21:24;
    int[] prior;
    var casts=JsonSerializer.Deserialize<int[][][]>(File.ReadAllText("casts.json"))!;
    R.SceneActor[] AllyBound(int i)=>casts[i].Select(x=>new R.SceneActor(x[0],x[1],x[2],x[3])).ToArray();
    var k=new R.RouteKey("offline","10",67176,attempt);
    var other=k with {Attempt=999};
    var next=k with {Quest=67177,Attempt=attempt+1};
    R.RouteLedger ledger=new(k,0,null,null,null);
    R AllyOpen(){
        var s=open();
        s.AttachRouteLedger((o,a,q)=>o==k.Owner && a==k.Actor && ledger.Key.Quest==q?ledger:null);
        return s;
    }
    R.SceneVisit AllyV(R.SceneActor actor,R.Appearance cast)=>new(k,actor,cast,0,true,true,true,false);
    var offer=new R.OpeningVisit(AllyV(new(1012780,5864734,418,null),new(1,AllyBound(0),[],[])),0,false,0,true,true,null);
    long gil;
    using(var s=AllyOpen()){
        var log=s.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        AllyCheck(!log.Active.Any() && prior.Contains(67175) && !prior.Contains(67176) && !prior.Contains(67177),"prior");
        gil=s.GetInventorySnapshot(Op()).Gil;
        AllyNo(s.TakeAlly(Op(),k,offer,true));
        AllyNo(s.TakeAlly(Op(),k,offer with {Offered=false},true,true));
        var take=Op();
        AllyCheck(s.TakeAlly(take,k,offer,true,true).Entry?.Seq==1,"accept");
        AllyCheck(s.TakeAlly(take,k,offer,true,true).Entry?.Seq==1,"accept retry");
        AllyNo(s.TakeAlly(Op(),k,offer,true,true));
    }
    var guard=new R.SceneActor(1013101,5858369,419,21);
    R.AllyTalk AllyTalk(int stage)=>stage switch{
        1=>new(AllyV(new(1012778,5864731,418,6),new(8,AllyBound(1),[],[])),0,false,null,null,null),
        2=>new(AllyV(new(1012212,5841298,419,13),new(15,[],[],[])),0,false,new(k.Owner,k.Actor,k.Attempt,67176,3,new(15,"LogMessageContentOpen",34,305),true),null,null),
        5=>new(AllyV(new(1012212,5841298,419,20),new(scene,[],[],[])),0,false,null,null,null),
        6=>new(AllyV(guard,new(22,[],[],[])),0,false,null,AllyV(guard,new(23,[],[],[857])),true),
        _=>throw new Exception()};
    R.AllyDispatch AllyContact(int stage){
        var e=AllyTalk(stage);var v=e.Visit;var op=Op();int to=stage==6?255:stage+1;
        var d=new R.AllyDispatch(k,op.Id,stage,to,v.Target,v.Cast.Scene,1,2,3,4,true,true);
        ledger=new(k,stage,null,null,null);
        using(var s=AllyOpen()){
            AllyNo(s.AllyContact(op,k,stage,e,(_,_)=>d));
            AllyNo(s.AllyContact(op,k,stage,e,null,true));
            foreach(var wrong in new[]{d with {Key=other},d with {Operation="stale"},d with {Scene=scene==21?24:21},
                d with {Successful=null},d with {Accepted=false},d with {Changed=3},d with {Next=2+to}})
                AllyNo(s.AllyContact(op,k,stage,e,(_,_)=>wrong,true));
            AllyNo(s.AllyContact(op,k,stage,e with {Visit=v with {Cancelled=true}},(_,_)=>d,true));
            AllyNo(s.AllyContact(op,k,stage,e with {Visit=v with {Finished=false}},(_,_)=>d,true));
            if(stage==5){
                foreach(var tgt in new[]{v.Target with {Npc=1012783},v.Target with {Slot=13},v.Target with {Slot=22}}){
                    AllyNo(s.AllyContact(op,k,stage,e with {Visit=v with {Target=tgt}},(_,_)=>d with {Target=tgt},true));
                }
                AllyNo(s.AllyContact(op,k,stage,e with {Visit=v with {Cast=new(17,[],[],[])}},(_,_)=>d with {Scene=17},true));
            }
            if(stage==6){
                AllyNo(s.AllyContact(op,k,stage,e with {Follow=null},(_,_)=>d,true));
                AllyNo(s.AllyContact(op,k,stage,e with {Ordered=false},(_,_)=>d,true));
            }
            var ack=s.AllyContact(op,k,stage,e,(_,_)=>d,true);
            AllyCheck(ack.Entry?.Seq==to,"stage "+stage+" "+ack.Reason);
        }
        using(var s=AllyOpen()){
            AllyCheck(s.AllyContact(op,k,stage,e,(_,_)=>d,true).Entry?.Seq==to,"retry");
            var dup=Op();
            AllyNo(s.AllyContact(dup,k,stage,e,(_,_)=>d with {Operation=dup.Id},true));
        }
        return d;
    }
    AllyContact(1);var last=AllyContact(2);
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,3,34,34,1066);
    var entry=new P.Entry(t,t,new(419,5864780,2005548,852836,0,1900621),true,true,true,true,1066);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",15,true,true,false);
    ledger=new(k,3,t,null,null);
    S.Win win;
    using(var s=AllyOpen()){
        AllyHold(s.AllyWon(Op(),k,entry,result,AllyTalk(2),last));
        AllyHold(s.AllyWon(Op(),k,entry,result,AllyTalk(2),last with {Changed=5},true));
        AllyHold(s.AllyWon(Op(),k,entry,result with {Won=false},AllyTalk(2),last,true));
        AllyHold(s.AllyWon(Op(),k,entry with {Selected=false},result,AllyTalk(2),last,true));
        var fight=Op();
        var ack=s.AllyWon(fight,k,entry,result,AllyTalk(2),last,true);
        AllyCheck(ack.Entry?.Seq==4 && ack.Checkpoint!=null,"win "+ack.Reason);
        win=ack.Checkpoint!;
        AllyCheck(s.AllyWon(fight,k,entry,result,AllyTalk(2),last,true).Checkpoint==win,"win retry");
        AllyHold(s.AllyWon(Op(),k,entry,result,AllyTalk(2),last,true));
    }
    ledger=new(k,4,t,win,null);
    var back=new R.DirectBack(win,new(a,4,18,1,5020000,419,1,false,true,0),19,[856],true);
    using(var s=AllyOpen()){
        AllyHold(s.AllyReturn(Op(),k,back,10181226));
        AllyHold(s.AllyReturn(Op(),k,back,5841298,true));
        AllyHold(s.AllyReturn(Op(),k,back with {MovieEnded=false},10181226,true));
        AllyHold(s.AllyReturn(Op(),k,back with {Arrival=back.Arrival with {Territory=418}},10181226,true));
        var returned=Op();
        var ack=s.AllyReturn(returned,k,back,10181226,true);
        AllyCheck(s.AllyReturn(returned,k,back,10181226,true).Entry?.Seq==5,"return retry");
        AllyHold(s.AllyReturn(Op(),k,back,10181226,true));
        AllyCheck(ack.Entry?.Seq==5,"back "+ack.Reason);
    }
    AllyContact(5);AllyContact(6);
    var report=AllyV(new(1013227,5865011,419,23),new(25,[],[],[]));
    var post=offer with {Visit=AllyV(new(1013227,5865011,419,null),new(1,[new(1012580,5852706,419,0)],[],[])) with {Key=next}};
    var pay=Op();
    using(var s=AllyOpen()){
        ledger=new(next,0,null,null,null);
        AllyNo(s.TakeAlly(Op(),next,post,true,true));
        ledger=new(k,255,null,null,null);
        AllyNo(s.AllyReport(Op(),k,report,true,true));
        AllyNo(s.AllyReport(Op(),k,report with {Target=new(1012776,5864726,418,23)},true,true,true));
        AllyNo(s.AllyReport(Op(),k,report,false,true,true));
        AllyCheck(s.GetInventorySnapshot(Op()).Gil==gil,"early payment");
        var done=s.AllyReport(pay,k,report,true,true,true);
        AllyCheck(done.Cleared && done.Reward?.Gil==5000,"claim "+done.Reason);
    }
    using(var s=AllyOpen()){
        AllyCheck(s.AllyReport(pay,k,report,true,true,true).Accepted,"retry payment");
        AllyNo(s.AllyReport(Op(),k,report,true,true,true));
        AllyCheck(s.GetInventorySnapshot(Op()).Gil==gil+5000,"payment");
        ledger=new(next,0,null,null,null);
        AllyNo(s.TakeAlly(Op(),next,post with {Visit=report with {Key=next}},true,true));
        var take=Op();
        AllyCheck(s.TakeAlly(take,next,post,true,true).Entry?.Seq==255,"following");
        AllyCheck(s.TakeAlly(take,next,post,true,true).Entry?.Seq==255,"following retry");
        AllyNo(s.TakeAlly(Op(),next,post,true,true));
    }
    using(var s=AllyOpen()){
        var saved=s.GetQuestSnapshot(Op());
        AllyCheck(saved.Completed.Order().SequenceEqual(prior.Append(67176).Order()),"saved history");
        AllyCheck(saved.Active.Single() is {Quest:67177,Seq:255} && s.GetInventorySnapshot(Op()).Gil==gil+5000,"handoff");
    }
}
