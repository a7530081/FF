// Same synthetic character and store as the patrol probe. Evidence is supplied, not live.
void VerifyTrades(Func<R> open, int attempt, int order, int patrolChoice)
{
    void Expect(bool ok, string where)
    {
        if(!ok)throw new InvalidDataException($"patrol {order}/{patrolChoice} trade: {where}");
    }
    InventorySnapshot Inventory()
    {
        using var svc=open();
        return svc.GetInventorySnapshot(Op());
    }
    void VerifyPay(InventorySnapshot before, int gil, int[] options, int pick)
    {
        var after=Inventory();
        Expect(after.Gil-before.Gil==gil,"gil");
        foreach(int item in options)
        foreach(bool hq in new[]{true,false})
        {
            int Qty(InventorySnapshot inv)=>inv.Slots.Where(s=>s.ItemId==item && s.Hq==hq).Sum(s=>s.Quantity);
            int expected=item==options[pick] && hq==(item!=5825)?(hq?1:5):0;
            Expect(Qty(after)-Qty(before)==expected,$"item {item} quality {hq}");
        }
        Expect(!after.Slots.Any(s=>s.ItemId is 2001572 or 2001573),"event item leaked");
    }
    var prior=Inventory();
    var key=new R.RouteKey("offline","10",67121,attempt);
    int pick=(order/2+patrolChoice)%4;
    bool batch=order%2==0;
    using(var svc=open())
    {
        Expect(svc.QuestTalk(Op(),67121,1011241).Accepted,"initial conversation");
        Expect(svc.QuestAccept(Op(),67122,1011241).Reason=="prerequisite","early next");
    }
    var report=Op();
    var delivery=new R.Parcel(key,report.Id,397,2001572,3,0,true,false,0,0,0,1011241,5787644,5,pick);
    void Reject(R svc,R.Parcel row,bool stale=false)
    {
        var op=Op();
        var request=row with {Event=op.Id};
        Expect(!svc.ObserveParcel(op,request,_=>stale?row:request,true).Accepted,"bad parcel");
    }
    for(int i=0;i<3;i+=batch?3:1)
    {
        var op=Op();
        int after=batch?3:i+1;
        var row=new R.Parcel(key,op.Id,397,2001572,i,after,true,false,101+i,4803,3471,0,0,0,null);
        using(var svc=open())
        {
            Reject(svc,delivery);
            Reject(svc,row with {Area=401});
            Reject(svc,row with {Condition=0});
            Reject(svc,row with {Cancelled=true});
            Reject(svc,row with {After=4});
            Reject(svc,row with {Key=key with {Actor="11"}});
            Reject(svc,row,true);
            if(i>0)Reject(svc,row with {Grant=101});
            Expect(!svc.ObserveParcel(op,row,_=>row).Accepted,"default off");
            var grant=svc.ObserveParcel(op,row,_=>row,true);
            Expect(grant.Accepted && grant.Entry?.Seq==(after==3?255:2),"credit");
        }
        using(var svc=open())
        {
            Expect(svc.ObserveParcel(op,row,_=>throw new Exception(),true).Accepted,"credit retry");
            Reject(svc,row);
        }
    }
    using(var svc=open())
    {
        Expect(svc.QuestComplete(Op(),67121,1011241,pick).Reason=="pending-event-item-transfer","report bypass");
        Reject(svc,delivery with {Before=2});
        Reject(svc,delivery with {After=1});
        Reject(svc,delivery with {Choice=4});
        Reject(svc,delivery with {Level=0});
        Reject(svc,delivery with {Scene=0});
        Reject(svc,delivery with {Key=key with {Attempt=attempt+1}});
        Expect(svc.ObserveParcel(report,delivery,_=>delivery,true).Cleared,"first payout");
    }
    using(var svc=open())
    {
        Expect(svc.ObserveParcel(report,delivery,_=>throw new Exception(),true).Cleared,"report retry");
        Reject(svc,delivery);
    }
    VerifyPay(prior,545,[10803,10887,10929,5825],pick);

    prior=Inventory();
    int second=(patrolChoice+order)%5;
    VerifyGate(open,67122,attempt,second);
    VerifyPay(prior,517,[10684,10726,10768,10852,5825],second);
    using(var svc=open())
        Expect(svc.QuestAccept(Op(),67123,book.Find(67123)!.IssuerNpc).Accepted,"67123 prerequisite");
}

void VerifyGate(Func<R> open,int id,int attempt,int pick)
{
    void Expect(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"{id} {why}");
    }
    var path=JsonSerializer.Deserialize<R.GateArrivalPath>(File.ReadAllText($"gate-{id}.json"))!;
    var k=new R.RouteKey("offline","10",id,attempt);
    foreach(var s in path.Steps.Skip(id==67126?1:0))
    {
        bool trade=id==67122 && s.Stage==1,end=s.Stage==255,move=(id,s.Stage) is (67126,2) or (67135,1);
        bool guard=!end && s.Has;
        int? choice=end?pick:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.GateArrivalObservation(k,s.Stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,null,choice,end?true:null,end?true:null,null,null,null,
            trade?2001573:null,trade?1:null,trade?true:null,trade?1:null,move?(id==67135?198:401):null,move?(id==67135?1:4):null,move?true:null,move?true:null);
        var op=Op();
        R Attach()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>new(k,s.Stage,null,null,null));
            svc.AttachGateArrival((x,t)=>good);
            return svc;
        }
        using(var svc=Attach())
        {
            void Deny(R.GateArrivalObservation bad)
            {
                svc.AttachGateArrival((x,t)=>bad);
                Expect(!svc.GateArrivalVisit(Op(),k,s.Stage,v,null,choice,true).Accepted,"bad trade");
            }
            Deny(good with {Destination=418});
            Deny(good with {Cancelled=true});
            if(s.Gate) Deny(good with {Confirmed=false});
            if(move)
            {
                Deny(good with {Destination=419});
                Deny(good with {Arrived=false});
                Deny(good with {TransferSlot=5});
                Deny(good with {Dispatched=false});
                Deny(good with {ActiveSource=null});
            }
            if(trade)
            {
                Deny(good with {TradeItem=2001572});
                Deny(good with {Given=0});
                Deny(good with {Held=0});
                Deny(good with {Transferred=null});
            }
            svc.AttachGateArrival((x,t)=>good);
            Expect(!svc.GateArrivalVisit(Op(),k,s.Stage,v,null,choice).Accepted,"trade default off");
            var res=svc.GateArrivalVisit(op,k,s.Stage,v,null,choice,true);
            Expect(res.Accepted && (end?res.Cleared && res.Reward?.Gil==path.Gil:res.Entry?.Seq==path.Steps.First(x=>x.Stage>s.Stage).Stage),$"stage {s.Stage} {res.Reason}");
        }
        using(var svc=Attach())
        {
            Expect(svc.GateArrivalVisit(op,k,s.Stage,v,null,choice,true).Accepted,"trade retry");
            Expect(!svc.GateArrivalVisit(Op(),k,s.Stage,v,null,choice,true).Accepted,"duplicate");
        }
    }
}
