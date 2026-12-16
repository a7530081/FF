// Continue the same character from VerifyAlly; menu cancel is distinct from event abort.
void VerifyChange(Func<R> open,int attempt)
{
    void ChangeCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"change attempt {attempt}: {why}");
    }
    void ChangeNo(QuestOutcome r)=>ChangeCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    ChangeCheck(attempt is >=1 and <=30,"attempt");
    int?[] answers=[1,2,3,0,null];
    int i=(attempt-1)%answers.Length;
    R.RouteLedger? host=null;
    R.ChangeProof? trace=null;
    R ChangeOpen(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o=="offline" && c=="10" && host?.Key.Quest==q?host:null);
        svc.AttachChangeProof(key=>trace);
        return svc;
    }
    long start;
    int[] prior;
    using(var svc=ChangeOpen()){
        var history=svc.GetQuestSnapshot(Op());
        prior=history.Completed.ToArray();
        ChangeCheck(history.Active.Single() is {Quest:67177,Seq:255} && prior.Contains(67176)
            && !prior.Contains(67177) && !prior.Contains(67178),"handoff");
        ChangeNo(svc.QuestAccept(Op(),67178,1013384));
        start=svc.GetInventorySnapshot(Op()).Gil;
    }
    foreach(bool a in new[]{true,false}){
        var k=new R.RouteKey("offline","10",a?67177:67178,attempt+(a?1:2));
        R.SceneActor who=a?new(1013227,5865011,419,null):new(1013384,5877112,418,null);
        R.SceneActor companion=a?new(1012580,5852706,419,0):new(1013076,5877111,418,0);
        var v=new R.SceneVisit(k,who,new(1,[companion],[],[]),0,true,true,true,false);
        host=new(k,0,null,null,null);
        var offer=new R.ChangeProof(k,0,true,true,true,false,[0,1],a?[5852706]:[5877111,5877111],[],[],null,null,null);
        if(!a)using(var svc=ChangeOpen()){
            trace=offer with {Bound=[5877111]};
            ChangeNo(svc.TakeChange(Op(),k,v,0,false,true));
            trace=offer;
            ChangeNo(svc.TakeChange(Op(),k,v,0,false));
            ChangeNo(svc.TakeChange(Op(),k,v,1,false,true));
            ChangeNo(svc.TakeChange(Op(),k,v,0,true,true));
            foreach(var bad in new[]{v with {Target=companion},v with {Cancelled=true},v with {SeqZero=null},
                v with {Cast=v.Cast with {Bound=[]}},v with {Cast=v.Cast with {Bound=[companion with {Slot=3}]}}})
                ChangeNo(svc.TakeChange(Op(),k,bad,0,false,true));
            var op=Op();
            ChangeCheck(svc.TakeChange(op,k,v,0,false,true).Entry?.Seq==255,"take");
            ChangeCheck(svc.TakeChange(op,k,v,0,false,true).Accepted,"retry");
            ChangeNo(svc.TakeChange(Op(),k,v,0,false,true));
        }
        int? input=a?answers[i]:null;
        var good=new R.ChangeProof(k,255,true,true,true,false,a?[3,4,5]:[4],[],
            a?[1011887,1012111,1008193]:[],a?[858,859,861,862]:[863],input,a?i==4:null,a?Math.Min(i+1,3):null);
        R.SceneActor person=a?new(1013183,5861241,428,1):new(1013261,5895763,418,2);
        var r=new R.SceneVisit(k,person,new(a?5:4,[],[],a?[]:[863]),0,true,true,true,false);
        var pay=Op();
        using(var svc=ChangeOpen()){
            var history=svc.GetQuestSnapshot(Op());
            ChangeCheck(history.Active.Single().Quest==k.Quest && history.Active.Single().Seq==255,"active report");
            trace=good;
            ChangeNo(svc.PayChange(Op(),k,r,input,true,true,true));
            host=new(k,255,null,null,null);
            ChangeNo(svc.PayChange(Op(),k,r,input,true,true));
            ChangeNo(svc.PayChange(Op(),k,r,input,false,true,true));
            ChangeNo(svc.PayChange(Op(),k,r,input,true,null,true));
            foreach(var bad in new[]{good with {Allowed=null},good with {Ended=false},good with {Confirmed=false},
                good with {Aborted=true},good with {Key=k with {Attempt=99}},good with {Scenes=[9]},
                good with {Branch=4},good with {Films=[858,859,860,861,862]},good with {Created=[1011887]},
                good with {MenuCancel=a?null:false},good with {Answer=7}}){
                trace=bad;ChangeNo(svc.PayChange(Op(),k,r,input,true,true,true));
            }
            if(a){
                trace=good with {MenuCancel=i!=4};
                ChangeNo(svc.PayChange(Op(),k,r,input,true,true,true));
                trace=good with {Branch=good.Branch==3?1:3};
                ChangeNo(svc.PayChange(Op(),k,r,input,true,true,true));
            }
            trace=good;
            foreach(var bad in new[]{r with {Cancelled=true},r with {Target=person with {Slot=3}},
                r with {Target=who},r with {Cast=r.Cast with {Scene=9}},r with {Target=person with {Area=419}}})
                ChangeNo(svc.PayChange(Op(),k,bad,input,true,true,true));
            ChangeCheck(svc.GetInventorySnapshot(Op()).Gil==start+(a?0:752),"before");
            var ack=svc.PayChange(pay,k,r,input,true,true,true);
            ChangeCheck(ack.Accepted && ack.Cleared && ack.Reward?.Gil==(a?752:470),"pay "+ack.Reason);
        }
        using(var svc=ChangeOpen()){
            ChangeCheck(svc.PayChange(pay,k,r,input,true,true,true).Accepted,"retry pay");
            ChangeNo(svc.PayChange(Op(),k,r,input,true,true,true));
            ChangeCheck(svc.GetInventorySnapshot(Op()).Gil==start+(a?752:1222),"double");
            var saved=svc.GetQuestSnapshot(Op());
            prior=prior.Append(k.Quest).ToArray();
            ChangeCheck(!saved.Active.Any() && saved.Completed.Order().SequenceEqual(prior.Order()),"saved history");
        }
    }
}
