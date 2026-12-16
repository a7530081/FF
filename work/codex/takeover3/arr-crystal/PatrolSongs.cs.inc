// Continue the Wyrm character using synthetic Song observations and the same route identity.
void VerifySong(Func<R> open,int id,int attempt)
{
    void SongCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"song {id} attempt {attempt}: {why}");
    }
    void SongNo(QuestOutcome reply)=>SongCheck(!reply.Accepted && !reply.Cleared && reply.Entry==null && reply.Reward==null,"unexpected credit");
    SongCheck(id is 67171 or 67172 && attempt is >=1 and <=30,"input");
    bool a=id==67171;
    int pick=a?-1:(attempt-1)%4;
    var k=new R.RouteKey("offline","10",id,attempt+(a?1:2));
    R.RouteLedger? host=null;
    R.SongTrace? trace=null;
    R OpenSong(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==host?.Key.Quest?host:null);
        svc.AttachSongTrace(key=>key==trace?.Key?trace:null);
        return svc;
    }
    InventorySnapshot before;
    int[] prior;
    using(var svc=OpenSong()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        SongCheck(prior.Contains(id-1) && !prior.Contains(id),"prerequisite");
        SongCheck(a?log.Active.Single() is {Quest:67171,Seq:255}:!log.Active.Any(),"handoff");
        before=svc.GetInventorySnapshot(Op());
    }
    R.SceneActor giver=a?new(1012746,5860776,400,null):new(1014110,5899672,400,null);
    R.SceneActor receiver=a?new(1013172,5860836,400,0):new(1012750,5861457,418,1);
    R.SceneVisit Visit(R.SceneActor target,int scene)=>new(k,target,new(scene,[],[],[]),a?null:0,true,true,true,false);
    var v=Visit(giver,1);
    var offer=new R.SongOffer(v,0,true,true,a?null:0,a?null:false);
    if(!a){
        host=new(k,0,null,null,null);
        using(var svc=OpenSong()){
            trace=null;
            SongNo(svc.TakeSong(Op(),k,offer,true));
            trace=new(k,0,true,true,true,false,[0,1],[],[]);
            SongNo(svc.TakeSong(Op(),k,offer));
            foreach(var bad in new[]{offer with {AL=1},offer with {Flag=true},offer with {Eligible=null},
                offer with {Accepted=false},offer with {Visit=v with {Cancelled=true}},
                offer with {Visit=v with {Target=giver with {Slot=1}}},
                offer with {Visit=v with {Target=giver with {Level=a?5899672:5860776}}}})
                SongNo(svc.TakeSong(Op(),k,bad,true));
            var take=Op();
            var ack=svc.TakeSong(take,k,offer,true);
            SongCheck(ack.Entry?.Seq==255 && !ack.Cleared && ack.Reward==null,"accept "+ack.Reason);
            SongCheck(svc.TakeSong(take,k,offer,true).Accepted,"retry");
            SongNo(svc.TakeSong(Op(),k,offer,true));
        }
    }
    var x=Visit(receiver,4);
    var report=new R.SongReport(x,pick,true,true);
    var pay=Op();
    using(var svc=OpenSong()){
        var good=new R.SongTrace(k,255,true,true,true,false,[2,3,4],a?[5899672]:[],a?[843,844,845]:[846,847,849,850]);
        trace=good;
        SongNo(svc.PaySong(Op(),k,report,true));
        host=new(k,255,null,null,null);
        SongNo(svc.PaySong(Op(),k,report));
        foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=0},
            good with {Allowed=null},good with {Dispatched=false},good with {Finished=null},good with {Cancelled=true},
            good with {Scenes=[3,2,4]},good with {BoundLevels=[5860776]},good with {Films=good.Films[1..]},
            good with {Films=[846,847,848,849,850]}}){
            trace=bad;SongNo(svc.PaySong(Op(),k,report,true));
        }
        trace=good;
        foreach(var bad in new[]{report with {Accepted=false},report with {Completed=null},
            report with {Choice=a?0:-1},report with {Choice=4},report with {Visit=v},
            report with {Visit=x with {Cancelled=true}},report with {Visit=x with {Target=receiver with {Slot=2}}},
            report with {Visit=x with {Target=receiver with {Area=419}}},report with {Visit=x with {Target=giver}}})
            SongNo(svc.PaySong(Op(),k,bad,true));
        SongCheck(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"before");
        var ack=svc.PaySong(pay,k,report,true);
        SongCheck(ack.Accepted && ack.Cleared && ack.Reward?.Gil==(a?761:681),"report "+ack.Reason);
    }
    using(var svc=OpenSong()){
        SongCheck(svc.PaySong(pay,k,report,true).Accepted,"retry pay");
        SongNo(svc.PaySong(Op(),k,report,true));
        var log=svc.GetQuestSnapshot(Op());
        SongCheck(!log.Active.Any() && log.Completed.Order().SequenceEqual(prior.Append(id).Order()),"saved history");
    }
    int[] prizes=[10806,10890,10932,5825];
    if(!a)VerifySettlement(open,before,681,prizes,pick);
    else{
        using var svc=OpenSong();
        var after=svc.GetInventorySnapshot(Op());
        SongCheck(after.Gil==before.Gil+761,"saved gil");
        foreach(int item in prizes.Append(12073))
        foreach(bool high in new[]{false,true}){
            int Count(InventorySnapshot bag)=>bag.Slots.Where(s=>s.ItemId==item && s.Hq==high).Sum(s=>s.Quantity);
            SongCheck(Count(before)==Count(after),"unexpected item change");
        }
    }
}
