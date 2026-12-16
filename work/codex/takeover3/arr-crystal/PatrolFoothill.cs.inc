// Adapted from foothill-trades/Probe.cs. Same enemy and area, distinct synthetic grant and trade receipts.
void VerifyFoothill(Func<R> open,int id,int attempt)
{
    if(id is not (67148 or 67150) || attempt is <1 or >30)throw new InvalidDataException("foothill input");
    bool early=id==67148;
    int other=early?67150:67148;
    int otherItem=early?2001579:2001580;
    int pick=early?(attempt-1)%4:-1;
    string order=new[]{"012","021","102","120","201","210"}[(attempt-1)%6];
    var k=new R.RouteKey("offline","10",id,attempt);
    void Ensure(bool ok,string why){if(!ok)throw new InvalidDataException($"{id}/{attempt}: {why}");}
    InventorySnapshot baseline;
    int at=early?2:3,item=early?2001580:2001579,need=early?3:1;
    var ticket=Op();
    var claim=new R.FoothillVisit(k,ticket.Id,398,255,early?1012629:1013582,early?5856606:5887779,
        0,0,0,early?7:35,true,false,Choice:pick);
    var trade=new R.FoothillVisit(k,Op().Id,398,early?2:4,early?1012629:1011931,early?5856606:5802670,
        need,0,item,early?6:27,true,false,PriorFlag:early?null:false);
    void Reject(R r,R.FoothillVisit e,bool stale=false){
        var o=Op();
        var v=e with {Token=o.Id};
        var result=r.Foothill(o,v,_=>stale?e:v,true);
        Ensure(!result.Accepted && !result.Cleared && result.Reward==null && result.Entry==null,"denial "+v);
    }
    void Credit(R r,R.FoothillVisit e,int next){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,e with {Area=397});Reject(r,e with {Cancelled=true});Reject(r,e,true);
        Ensure(!r.Foothill(o,e,_=>throw new Exception()).Accepted,"off");
        Ensure(r.Foothill(o,e,_=>e,true).Entry?.Seq==next,"credit "+e);
        Ensure(r.Foothill(o,e,_=>throw new Exception(),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=open()){
        Ensure(r.GetQuestSnapshot(Op()).Completed.Contains(id-1),"previous");
        baseline=r.GetInventorySnapshot(Op());
        Ensure(r.QuestAccept(Op(),id,early?1012628:1012636).Accepted,"accept");
        if(!early){
            int[] positions=[5802613,5802616,5802668];
            for(int i=0;i<3;i++){
                int j=order[i]-'0';
                var e=new R.FoothillVisit(k,Op().Id,398,1,1011928+j,positions[j],i,i+1,0,0,true,false);
                Reject(r,e with {Npc=1014195});
                Credit(r,e,i==2?2:1);
                Reject(r,e with {Before=i+1,After=i+2});
            }
        }
        var t=new R.FoothillVisit(k,Op().Id,398,at-1,early?1011916:1011931,early?5796581:5802670,0,1,0,0,true,false,PriorFlag:early?null:false);
        Reject(r,t with {PriorFlag=true});
        Credit(r,t,at);
    }
    for(int i=0;i<need;i++){
        using var r=open();
        var e=new R.FoothillVisit(k,Op().Id,398,at,4467,5856638,i,i+1,item,0,true,false,100+i);
        Reject(r,trade);Reject(r,e with {Item=otherItem});
        Reject(r,e with {Key=k with {Quest=other},Item=otherItem,Stage=early?3:2});
        Reject(r,e with {Grant=0});Reject(r,e with {Before=i+1});Reject(r,e with {After=need+1});
        Reject(r,e with {Key=k with {Attempt=999}});
        if(i>0)Reject(r,e with {Grant=100});
        Credit(r,e,early?2:4);
    }
    using(var r=open()){
        Reject(r,claim);Reject(r,trade with {Scene=early?7:35});Reject(r,trade with {After=1});
        Reject(r,trade with {Before=need-1});Reject(r,trade with {Item=item+1});
        Reject(r,trade with {Key=k with {Attempt=998}});
        Reject(r,trade with {Item=otherItem});
        Credit(r,trade,255);
    }
    using(var r=open()){
        Ensure(!r.QuestComplete(Op(),id,claim.Npc,pick).Accepted,"bypass");
        Reject(r,claim with {Scene=trade.Scene});Reject(r,claim with {Choice=8});Reject(r,claim with {Key=k with {Attempt=998}});
        Ensure(r.GetInventorySnapshot(Op()).Gil==baseline.Gil,"early");
        var done=r.Foothill(ticket,claim,_=>claim,true);
        Ensure(done.Cleared && done.Reward?.Gil==(early?560:479),"pay");
    }
    using(var r=open()){
        Ensure(r.Foothill(ticket,claim,_=>throw new InvalidDataException("duplicate payment"),true).Cleared,"retry");
        Reject(r,claim);
        var snapshot=r.GetQuestSnapshot(Op());
        Ensure(snapshot.Completed.Contains(id) && !snapshot.Active.Any(x=>x.Quest==id),"completion");
        Ensure(!r.GetInventorySnapshot(Op()).Slots.Any(x=>x.ItemId==item || x.ItemId==otherItem),"event item leaked");
    }
    if(early)VerifySettlement(open,baseline,560,[10825,10909,10951,5825],pick);
    else VerifySettlement(open,baseline,479,[],0);
}
