// Continue the same character from 67183. Scene and movie receipts are synthetic.
void VerifySky(Func<R> open,int attempt)
{
    void SkyCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"67184/67185 attempt {attempt}: {why}");
    }
    void SkyNo(QuestOutcome r)=>SkyCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"unexpected credit");
    SkyCheck(attempt is >=1 and <=30,"attempt");
    var ridgeKey=new R.RouteKey("offline","10",67184,attempt+1);
    var skyKey=ridgeKey with {Quest=67185,Attempt=attempt+2};
    R.RouteLedger? host=null;
    R.RidgeTrace? trace=null;
    R.SkyContact? contact=null;
    R OpenSky(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==skyKey.Owner && c==skyKey.Actor && host?.Key.Quest==q?host:null);
        svc.AttachRidge((k,s)=>k==ridgeKey && s==trace?.Stage?trace:null);
        svc.AttachSkyHost((k,s)=>k==skyKey && s==contact?.Stage?contact:null);
        return svc;
    }
    int Count(InventorySnapshot inv,bool high)=>inv.Slots.Where(x=>x.ItemId==12048 && x.Hq==high).Sum(x=>x.Quantity);
    InventorySnapshot before;
    int[] prior;
    using(var svc=OpenSky()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        SkyCheck(log.Active.Single() is {Quest:67184,Seq:1} && prior.Contains(67183)
            && !prior.Contains(67184) && !prior.Contains(67185),"start");
        before=svc.GetInventorySnapshot(Op());
    }
    void Balance(R svc,int gil){
        var inv=svc.GetInventorySnapshot(Op());
        SkyCheck(inv.Gil==before.Gil+gil && Count(inv,false)==Count(before,false)+(gil==0?0:1)
            && Count(inv,true)==Count(before,true),"gil or minion");
    }
    void RidgeStep(int stage,R.SceneActor target,int[] scenes,R.SceneActor[] bound,int[] made,int[] films){
        bool final=stage==255;
        host=new(ridgeKey,stage,null,null,null);
        var v=new R.SceneVisit(ridgeKey,target,new(scenes.Last(),bound,made,[]),0,true,true,true,false);
        var good=new R.RidgeTrace(ridgeKey,stage,scenes,films,true,true,false,final?null:0,final?null:false,final?true:null,final?true:null);
        var op=Op();
        using(var svc=OpenSky()){
            trace=null;
            SkyNo(svc.RidgeContact(Op(),ridgeKey,stage,v,true));
            trace=good;
            SkyNo(svc.RidgeContact(Op(),ridgeKey,stage,v));
            foreach(var bad in new[]{v with {Target=target with {Level=5858220}},v with {Target=target with {Slot=23}},
                v with {Target=target with {Area=403}},v with {Cancelled=true},v with {Dispatched=false},
                v with {Cast=v.Cast with {Bound=[target]}},v with {Cast=v.Cast with {Created=[1]}}})
                SkyNo(svc.RidgeContact(Op(),ridgeKey,stage,bad,true));
            foreach(var bad in new[]{good with {Key=ridgeKey with {Attempt=90}},good with {Scenes=[]},good with {Movies=[1]},
                good with {Reward=false},good with {Cleared=false},good with {Dispatched=null},good with {Success=false}}){
                trace=bad;SkyNo(svc.RidgeContact(Op(),ridgeKey,stage,v,true));
            }
            trace=good;
            Balance(svc,0);
            var ack=svc.RidgeContact(op,ridgeKey,stage,v,true);
            SkyCheck(ack.Accepted && (final?ack.Cleared && ack.Reward?.Gil==658:ack.Entry?.Seq==255),"ridge "+stage+" "+ack.Reason);
        }
        using(var svc=OpenSky()){
            SkyCheck(svc.RidgeContact(op,ridgeKey,stage,v,true).Accepted,"ridge retry");
            SkyNo(svc.RidgeContact(Op(),ridgeKey,stage,v,true));
            var log=svc.GetQuestSnapshot(Op());
            SkyCheck(final?!log.Active.Any():log.Active.Single() is {Quest:67184,Seq:255},"saved stage");
            SkyCheck(log.Completed.Order().SequenceEqual((final?prior.Append(67184):prior).Order()),"ridge history");
            Balance(svc,final?658:0);
        }
    }
    RidgeStep(1,new(1013100,5859449,401,3),[2,6],[],[],[871]);
    RidgeStep(255,new(1012195,5938118,401,10),[13],[new(1014573,5931576,401,11),new(1014564,5920875,401,12)],[1011887,1008193,1012494],[]);
    IEnumerable<R.SkyContact> WrongSky(R.SkyContact c){
        yield return c with {Key=skyKey with {Attempt=99}};
        yield return c with {Arrived=null};
        yield return c with {Triggered=false};
        yield return c with {Finished=null};
        yield return c with {Allowed=false};
        yield return c with {Cancelled=true};
        yield return c with {Instance=5860776};
        yield return c with {Slot=9};
        yield return c with {Zone=400};
        yield return c with {Kind=45};
        yield return c with {SeqZero=1};
        yield return c with {Base=c.Base+1};
        yield return c with {AL=1};
        yield return c with {Flag=true};
    }
    var giver=new R.SkyContact(skyKey,0,8,1013386,5883615,401,null,true,true,true,true,false,0,0,false);
    var receiver=new R.SkyContact(skyKey,255,8,1013111,5862283,419,5,true,true,true,true,false,0,null,null);
    var start=new R.SkyOpening(giver,0,1,true,[1011887,1008193,1012494,1012492,1012125]);
    var end=new R.SkyEnding(receiver,2,[872,873],8,8,true,true,true,-1);
    host=new(skyKey,0,null,null,null);
    using(var svc=OpenSky()){
        contact=giver;
        SkyNo(svc.TakeSky(Op(),skyKey,start));
        foreach(var bad in WrongSky(giver).Append(receiver)){
            contact=bad;
            SkyNo(svc.TakeSky(Op(),skyKey,start with {Source=bad},true));
        }
        contact=null;
        SkyNo(svc.TakeSky(Op(),skyKey,start,true));
        contact=giver;
        foreach(var bad in new[]{start with {Created=start.Created[1..]},start with {Accepted=null},
            start with {Offer=1},start with {AcceptedScene=2},start with {Created=[1011887]}})
            SkyNo(svc.TakeSky(Op(),skyKey,bad,true));
        var take=Op();
        var row=svc.TakeSky(take,skyKey,start,true);
        SkyCheck(row.Accepted && row.Entry?.Seq==255 && row.Reward==null,"take "+row.Reason);
        SkyCheck(svc.TakeSky(take,skyKey,start,true).Accepted,"retry take");
        SkyNo(svc.TakeSky(Op(),skyKey,start,true));
    }
    var claim=Op();
    using(var svc=OpenSky()){
        SkyCheck(svc.GetQuestSnapshot(Op()).Active.Single() is {Quest:67185,Seq:255},"saved offer");
        contact=receiver;
        SkyNo(svc.FinishSky(Op(),skyKey,end,true));
        host=new(skyKey,255,null,null,null);
        SkyNo(svc.FinishSky(Op(),skyKey,end));
        foreach(var bad in WrongSky(receiver).Append(giver).Append(giver with {Stage=255,Slot=receiver.Slot})){
            contact=bad;
            SkyNo(svc.FinishSky(Op(),skyKey,end with {Source=bad},true));
        }
        SkyNo(svc.FinishSky(Op(),skyKey,end,true));
        contact=receiver;
        foreach(var bad in new[]{end with {Movies=end.Movies[1..]},end with {Movies=end.Movies.Reverse().ToArray()},
            end with {Completed=false},end with {RewardAccepted=false},end with {CreditPending=false},
            end with {Completed=null},end with {Choice=0},end with {MovieScene=1},
            end with {RewardScene=3},end with {CompletionScene=2}})
            SkyNo(svc.FinishSky(Op(),skyKey,bad,true));
        Balance(svc,658);
        var ack=svc.FinishSky(claim,skyKey,end,true);
        SkyCheck(ack.Cleared && ack.Reward?.Gil==564,"pay "+ack.Reason);
    }
    using(var svc=OpenSky()){
        SkyCheck(svc.FinishSky(claim,skyKey,end,true).Accepted,"retry");
        SkyNo(svc.FinishSky(Op(),skyKey,end,true));
        Balance(svc,658+564);
        var log=svc.GetQuestSnapshot(Op());
        SkyCheck(!log.Active.Any() && log.Completed.Order().SequenceEqual(prior.Append(67184).Append(67185).Order()),"sky history");
    }
}
