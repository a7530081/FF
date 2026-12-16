// Offline continuation using the Wyrm and Song receipts. Victory, arrivals and films are synthetic.
void VerifyWyrm(Func<R> open,int attempt)
{
    void WyrmCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"67170 attempt {attempt}: {why}");
    }
    void WyrmNo(QuestOutcome r)=>WyrmCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    void WyrmHold(S.Ack r)=>WyrmCheck(!r.Accepted && r.Checkpoint==null && r.Entry==null,"duty changed");
    WyrmCheck(attempt is >=1 and <=30,"attempt");
    R.RouteLedger? host=null;
    R.SongTrace? trace=null;
    R OpenWyrm(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o=="offline" && c=="10" && q==host?.Key.Quest?host:null);
        svc.AttachSongTrace(k=>k==trace?.Key?trace:null);
        return svc;
    }
    long start;
    InventorySnapshot initial;
    int[] prior;
    {
    var k=new R.RouteKey("offline","10",67170,attempt);
    host=new(k,0,null,null,null);
    var first=new R.OpeningVisit(new(k,new(1012589,5852736,418,null),new(1,[],[],[]),null,true,true,true,false),null,null,0,true,true,null);
    using(var svc=OpenWyrm()){
        initial=svc.GetInventorySnapshot(Op());
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        WyrmCheck(!log.Active.Any() && prior.Contains(67169) && !prior.Contains(67170) && !prior.Contains(67171),"history");
        WyrmNo(svc.QuestAccept(Op(),67171,1012746));
        WyrmNo(svc.TakeWyrm(Op(),k,first,true));
        WyrmNo(svc.TakeWyrm(Op(),k,first,false,true));
        WyrmNo(svc.TakeWyrm(Op(),k,first with {Accepted=null},true,true));
        var take=Op();
        var ok=svc.TakeWyrm(take,k,first,true,true);
        WyrmCheck(svc.TakeWyrm(take,k,first,true,true).Accepted,"take retry");
        WyrmNo(svc.TakeWyrm(Op(),k,first,true,true));
        WyrmCheck(ok.Accepted && ok.Entry?.Seq==1,"offer "+ok.Reason);
    }
    var prompt=new P.Open(3,"LogMessageContentOpen",39,307);
    host=new(k,1,null,null,null);
    var talk=new R.SceneVisit(k,new(1013168,5860757,418,0),new(2,[new(1013169,5860758,418,2),new(1013170,5860759,418,3),new(1012745,5860756,418,1)],[],[]),0,true,true,true,false);
    var unlock=talk with {Cast=new(3,[],[],[945])};
    using(var s=OpenWyrm()){
        WyrmNo(s.WyrmTalk(Op(),k,talk,unlock,0,false,prompt));
        WyrmNo(s.WyrmTalk(Op(),k,talk,unlock,0,false,null,true));
        WyrmNo(s.WyrmTalk(Op(),k,talk,unlock,0,true,prompt,true));
        WyrmNo(s.WyrmTalk(Op(),k,talk,unlock,1,false,prompt,true));
        WyrmNo(s.WyrmTalk(Op(),k,talk,unlock with {Cast=new(3,[],[],[])},0,false,prompt,true));
        WyrmNo(s.WyrmTalk(Op(),k,talk with {Target=talk.Target with {Slot=7}},unlock,0,false,prompt,true));
        var dialog=Op();
        var ok=s.WyrmTalk(dialog,k,talk,unlock,0,false,prompt,true);
        WyrmCheck(s.WyrmTalk(dialog,k,talk,unlock,0,false,prompt,true).Accepted,"dialog retry");
        WyrmNo(s.WyrmTalk(Op(),k,talk,unlock,0,false,prompt,true));
        WyrmCheck(ok.Accepted && ok.Entry?.Seq==2,"talk "+ok.Reason);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,606);
    var t=new S.Ticket(a,2,39,39,1065);
    var entry=new P.Entry(t,t,new(418,5860760,2005463,852814,0,1900618),true,true,true,true,1065);
    var show=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,2,prompt,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5,true,true,false);
    host=new(k,2,t,null,null);
    S.Win win;
    using(var s=OpenWyrm()){
        WyrmHold(s.WyrmWon(Op(),k,entry,show,verdict));
        WyrmHold(s.WyrmWon(Op(),k,entry with {Object=entry.Object with {Zone=1065}},show,verdict,true));
        WyrmHold(s.WyrmWon(Op(),k,entry,show,null,true));
        WyrmHold(s.WyrmWon(Op(),k,entry,null,verdict,true));
        WyrmHold(s.WyrmWon(Op(),k with {Attempt=33},entry,show,verdict,true));
        WyrmHold(s.WyrmWon(Op(),k,entry,show,verdict with {Won=false},true));
        WyrmHold(s.WyrmWon(Op(),k,entry,show,verdict with {Listener=11},true));
        var won=Op();
        var ok=s.WyrmWon(won,k,entry,show,verdict,true);
        WyrmCheck(s.WyrmWon(won,k,entry,show,verdict,true).Checkpoint==ok.Checkpoint,"victory retry");
        WyrmCheck(ok.Accepted && ok.Entry?.Seq==3 && ok.Checkpoint!=null,"won "+ok.Reason);
        win=ok.Checkpoint!;
    }
    var arrival=new S.Arrival(a,3,11,1,5020000,400,1,false,true,null);
    var back=Op();
    host=new(k,3,t,win,null);
    using(var s=OpenWyrm()){
        WyrmHold(s.WyrmBack(Op(),k,win,arrival,10189408,13,[838,839,840,841,842],true));
        WyrmHold(s.WyrmBack(Op(),k,win,arrival,5860775,13,[838,839,840,841,842],true,true));
        WyrmHold(s.WyrmBack(Op(),k,win,arrival with {Slot=7},10189408,13,[838,839,840,841,842],true,true));
        WyrmHold(s.WyrmBack(Op(),k,win,arrival,10189408,13,[838,839,840,842],true,true));
        WyrmHold(s.WyrmBack(Op(),k,win,arrival with {PriorFlag=true},10189408,13,[838,839,840,841,842],true,true));
        WyrmHold(s.WyrmBack(Op(),k,win,arrival with {Territory=418},10189408,13,[838,839,840,841,842],true,true));
        var ok=s.WyrmBack(back,k,win,arrival,10189408,13,[838,839,840,841,842],true,true);
        WyrmCheck(ok.Accepted && ok.Entry?.Seq==255,"back "+ok.Reason);
    }

    var actor=new R.SceneActor(1012746,5860776,400,12);
    var visit=new R.SceneVisit(k,actor,new(14,[],[],[]),null,true,true,true,false);
    var pay=Op();
    var proof=new R.SingleSlotProof(k,pay.Id,actor,14,true,false,false,true,false,null,-1,0,null,1,2,3,4,5,6,[],[]);
    InventorySnapshot before;
    using(var s=OpenWyrm()){
        WyrmCheck(s.WyrmBack(back,k,win,arrival,10189408,13,[838,839,840,841,842],true,true).Accepted,"return retry");
        before=s.GetInventorySnapshot(Op());
        host=new(k,255,t,win,"fake");
        WyrmNo(s.WyrmReport(Op(),win,arrival,"fake",k,visit,(_,id)=>proof with {Operation=id},true));
        host=host with {ReturnedId=back.Id};
        WyrmNo(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof));
        WyrmNo(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {DefaultHandled=null},true));
        WyrmNo(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof with {Completed=4},true));
        var ok=s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true);
        WyrmCheck(ok.Accepted && ok.Cleared,"payment "+ok.Reason);
    }
    using(var s=OpenWyrm()){
        WyrmCheck(s.WyrmReport(pay,win,arrival,back.Id,k,visit,(_,_)=>proof,true).Accepted,"repeat");
        WyrmNo(s.WyrmReport(Op(),win,arrival,back.Id,k,visit,(_,id)=>proof with {Operation=id},true));
        var after=s.GetInventorySnapshot(Op());
        start=after.Gil;
        int Count(InventorySnapshot inv)=>inv.Slots.Where(x=>x.ItemId==12073 && !x.Hq).Sum(x=>x.Quantity);
        WyrmCheck(before.Gil==initial.Gil && Count(before)==Count(initial) && start-initial.Gil==5000 && Count(after)-Count(initial)==1 && s.GetQuestSnapshot(Op()).Completed.Contains(67170),"balance");
    }
    }
    var next=new R.RouteKey("offline","10",67171,attempt+1);
    var giver=new R.SceneActor(1012746,5860776,400,null);
    var v=new R.SceneVisit(next,giver,new(1,[],[],[]),null,true,true,true,false);
    var offer=new R.SongOffer(v,0,true,true,null,null);
    host=new(next,0,null,null,null);
    var accept=Op();
    using(var svc=OpenWyrm()){
        var log=svc.GetQuestSnapshot(Op());
        WyrmCheck(!log.Active.Any() && log.Completed.Order().SequenceEqual(prior.Append(67170).Order()),"saved history");
        WyrmNo(svc.TakeSong(Op(),next,offer,true));
        trace=new(next,0,true,true,true,false,[0,1],[],[]);
        WyrmNo(svc.TakeSong(Op(),next,offer));
        foreach(var bad in new[]{offer with {AL=1},offer with {Flag=true},offer with {Eligible=null},
            offer with {Accepted=false},offer with {Visit=v with {Cancelled=true}},
            offer with {Visit=v with {Target=giver with {Slot=1}}},
            offer with {Visit=v with {Target=giver with {Level=5899672}}}})
            WyrmNo(svc.TakeSong(Op(),next,bad,true));
        var ack=svc.TakeSong(accept,next,offer,true);
        WyrmCheck(ack.Accepted && ack.Entry?.Seq==255 && !ack.Cleared && ack.Reward==null,"accept "+ack.Reason);
    }
    using(var svc=OpenWyrm()){
        WyrmCheck(svc.TakeSong(accept,next,offer,true).Accepted,"retry");
        WyrmNo(svc.TakeSong(Op(),next,offer,true));
        var log=svc.GetQuestSnapshot(Op());
        WyrmCheck(log.Active.Single() is {Quest:67171,Seq:255} &&
            log.Completed.Order().SequenceEqual(prior.Append(67170).Order()),"handoff");
        WyrmCheck(svc.GetInventorySnapshot(Op()).Gil==start,"handoff balance");
    }
}
