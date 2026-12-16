// Adapted from early-trades/Probe.cs. Only confirmed synthetic item transactions count.
void VerifyParcel(Func<R> open,int attempt)
{
    const int id=67144,item=2001584,need=2,npc=1012670;
    bool batch=(attempt&1)==0;
    var k=new R.RouteKey("offline","10",id,attempt);
    var ticket=Op();
    var trade=new R.Parcel(k,ticket.Id,397,item,need,0,true,false,0,0,0,npc,5856207,7,-1);
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67144 attempt {attempt}: {why}");
    }
    void Reject(R svc,R.Parcel e,bool stale=false)
    {
        var op=Op();
        var row=e with {Event=op.Id};
        var refused=svc.ObserveParcel(op,row,_=>stale?e:row,true);
        Require(!refused.Accepted && !refused.Cleared && refused.Entry==null && refused.Reward==null,"credited "+row);
    }
    long balance;
    using(var svc=open())
    {
        balance=svc.GetInventorySnapshot(Op()).Gil;
        Require(svc.QuestAccept(Op(),id,1012764).Entry?.Seq==1,"accept");
    }
    for(int i=0;i<need;i+=batch?need:1)
    {
        var op=Op();
        int after=batch?need:i+1;
        var e=new R.Parcel(k,op.Id,397,item,i,after,true,false,101+i,3988,3479,0,0,0,null);
        using(var svc=open())
        {
            Reject(svc,trade);Reject(svc,e with {Base=0});Reject(svc,e with {Condition=0});
            Reject(svc,e with {Area=401});Reject(svc,e with {Item=item+1});Reject(svc,e with {Before=i+1});
            Reject(svc,e with {After=i});Reject(svc,e with {After=need+1});Reject(svc,e with {Confirmed=null});
            Reject(svc,e with {Cancelled=true});Reject(svc,e with {Key=k with {Actor="11"}});Reject(svc,e,true);
            if(i>0)
            {
                Reject(svc,e with {Grant=101});
                Reject(svc,e with {Key=k with {Attempt=attempt+1}});
            }
            Require(!svc.ObserveParcel(op,e,_=>throw new InvalidDataException("disabled read")).Accepted,"default enabled");
            var result=svc.ObserveParcel(op,e,_=>e,true);
            Require(result.Accepted && result.Entry?.Seq==(after==need?255:1),"grant "+result.Reason);
        }
        using(var svc=open())
        {
            Require(svc.ObserveParcel(op,e,_=>throw new InvalidDataException("retry read"),true).Accepted,"retry");
            Reject(svc,e);
            Require(svc.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq==(after==need?255:1),"persisted stage");
        }
    }
    using(var svc=open())
    {
        Require(!svc.QuestComplete(Op(),id,npc,-1).Accepted,"trade bypass");
        Reject(svc,trade with {Before=need-1});Reject(svc,trade with {After=1});Reject(svc,trade with {Npc=0});
        Reject(svc,trade with {Level=0});Reject(svc,trade with {Scene=0});Reject(svc,trade with {Choice=9});
        Reject(svc,trade with {Key=k with {Attempt=attempt+1}});Reject(svc,trade,true);
        Require(svc.GetInventorySnapshot(Op()).Gil==balance,"early payment");
        var done=svc.ObserveParcel(ticket,trade,_=>trade,true);
        Require(done.Accepted && done.Cleared && done.Reward?.Gil==867,"payment "+done.Reason);
    }
    using(var svc=open())
    {
        Require(svc.ObserveParcel(ticket,trade,_=>throw new InvalidDataException("retry read"),true).Cleared,"retry payment");
        Reject(svc,trade);
        var inv=svc.GetInventorySnapshot(Op());
        Require(inv.Gil==balance+867 && !inv.Slots.Any(x=>x.ItemId==item),"persisted payment");
        var final=svc.GetQuestSnapshot(Op());
        Require(final.Completed.Contains(id) && !final.Active.Any(x=>x.Quest==id),"completion");
    }
}
