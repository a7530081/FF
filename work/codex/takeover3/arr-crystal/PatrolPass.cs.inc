// Adapted from shared-marker and patrol-events. Stage 4 uses the earlier probe's
// talk projection for investigate. The live interaction and report remain unverified.
void VerifyPass(Func<R> open,int attempt)
{
    var key=new R.RouteKey("offline","10",67140,attempt);
    void Require(bool ok,string what)
    {
        if(!ok)throw new InvalidDataException($"67140 attempt {attempt}: {what}");
    }
    var report=Op();
    var claim=new R.PatrolEvent(key,report.Id,397,5,5853266,-1,1012592,5853265,2,null,true,false,-1,null,true);
    void Reject(R svc,R.PatrolEvent e,bool stale=false)
    {
        var op=Op();
        var row=e with {Token=op.Id};
        var result=svc.Patrol(op,row,_=>stale?e:row,true);
        Require(!result.Accepted && !result.Cleared && result.Reward==null,"invalid receipt");
    }
    R.PatrolEvent Death(int j,int count)=>new(key,Op().Id,397,5,5853266,11+j,4383+j,5887477+j,count,null,true,false);
    InventorySnapshot before;
    var move=Op();
    var dispatch=new TerritoryDispatch.Witness(key.Owner,67140,1,attempt,2,0,true,5020000,1,433,null,null);
    var visit=new R.MarkerVisit(key.Actor,move.Id,5912488,true,false,dispatch);
    using(var svc=open())
    {
        before=svc.GetInventorySnapshot(Op());
        Require(svc.QuestAccept(Op(),67140,1012588).Entry?.Seq==1,"accept");
        Require(svc.SharedMarker(move,visit,(_,_,_)=>throw new Exception())==-1,"default marker");
        var missing=Op();
        Require(svc.SharedMarker(missing,visit with {EventId=missing.Id},(_,_,_)=>null,true)==-1,"missing host");
        Require(svc.SharedMarker(move,visit,(_,_,_)=>visit,true)==2,"arrival");
    }
    using(var svc=open())
    {
        Require(svc.SharedMarker(move,visit,(_,_,_)=>throw new Exception(),true)==2,"arrival retry");
        foreach(int npc in new[]{1013422,1011231,1012592})
            Require(svc.QuestTalk(Op(),67140,npc).Accepted,$"talk {npc}");
        var op=Op();
        var trigger=new R.PatrolEvent(key,op.Id,397,5,5853266,10,5000000,5853266,0,false,true,false);
        Reject(svc,Death(0,0));
        Reject(svc,trigger with {PriorFlag=true});
        Reject(svc,trigger with {Range=0});
        Require(!svc.Patrol(op,trigger,_=>trigger).Accepted,"default trigger");
        Require(svc.Patrol(op,trigger,_=>trigger,true).Accepted,"trigger");
        Reject(svc,trigger);
    }
    for(int i=0;i<2;i++)
    {
        var row=Death((attempt+i)%2,i);
        var op=new Operation(row.Token,key.Owner,key.Actor);
        using(var svc=open())
        {
            Reject(svc,claim);
            Reject(svc,row with {Level=5853266});
            Reject(svc,row with {Actor=0});
            Reject(svc,row with {Slot=0});
            Reject(svc,row with {Area=0});
            Reject(svc,row with {Confirmed=null});
            Reject(svc,row with {Key=key with {Attempt=attempt+1}});
            Reject(svc,row with {AL=i+1});
            Reject(svc,row with {Cancelled=true});
            Reject(svc,row,true);
            Require(svc.Patrol(op,row,_=>row,true).Accepted,"receipt");
        }
        using var retry=open();
        Require(retry.Patrol(op,row,_=>throw new Exception(),true).Accepted,"retry");
        Reject(retry,row with {AL=i+1});
    }
    using(var svc=open())
    {
        Require(!svc.QuestComplete(Op(),67140,1012592,-1).Accepted,"ordinary completion");
        Reject(svc,claim with {ReportReady=null});
        Reject(svc,claim with {Rescue=1});
        Reject(svc,claim with {Level=0});
        Reject(svc,claim with {Choice=9});
        Reject(svc,claim with {Key=key with {Attempt=attempt+1}});
        Reject(svc,claim,true);
        Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payout");
        var done=svc.Patrol(report,claim,_=>claim,true);
        Require(done.Accepted && done.Cleared && done.Reward?.Gil==753,"payment");
    }
    using(var svc=open())
    {
        Require(svc.Patrol(report,claim,_=>throw new Exception(),true).Cleared,"retry payment");
        Reject(svc,claim);
        Require(svc.GetQuestSnapshot(Op()).Completed.Contains(67140),"completion");
    }
    VerifySettlement(open,before,753,[10074],0,false);
}
