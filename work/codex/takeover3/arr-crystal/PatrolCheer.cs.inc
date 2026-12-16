// Adapted from cheer-67129/Probe.cs. Action 30 and the host confirmations remain synthetic.
void VerifyCheer(Func<R> open,int permutation,int pick)
{
    void Require(bool condition,string what)
    {
        if(!condition)throw new InvalidDataException($"67129 {permutation}/{pick}: {what}");
    }
    var order=new[]{"012","021","102","120","201","210"}[permutation];
    (int npc,int level,int bit,string field)[] targets=[
        (1013498,5885258,1,"UI8BL"),(1012359,5857497,2,"UI8AL"),(1012360,5857501,3,"UI8BH")];
    var key=new R.RouteKey("offline","10",67129,1+5*permutation+pick);
    var ticket=Op();
    var claim=new R.CheerProof(key,ticket.Id,255,401,1012060,5814139,null,null,null,null,null,3,3,true,false,pick);
    void Reject(R svc,R.CheerProof evidence,bool stale=false)
    {
        var op=Op();
        var v=evidence with {Event=op.Id};
        var refused=svc.CheerVisit(op,v,_=>stale?evidence:v,true);
        Require(!refused.Accepted && !refused.Cleared && refused.Entry==null && refused.Reward==null,"credited "+v);
    }
    InventorySnapshot before;
    using(var svc=open())
    {
        before=svc.GetInventorySnapshot(Op());
        Require(svc.QuestAccept(Op(),67130,1012060).Reason=="prerequisite","early handoff");
    }
    for(int i=0;i<3;i++)
    {
        var x=targets[order[i]-'0'];
        var op=Op();
        var e=new R.CheerProof(key,op.Id,1,401,x.npc,x.level,30,x.bit,x.field,0,false,i,i+1,true,false,null);
        using(var svc=open())
        {
            Reject(svc,claim);Reject(svc,e with {Action=4220});Reject(svc,e with {PriorFlag=true});
            Reject(svc,e with {Npc=1013499});Reject(svc,e with {Level=5885259});Reject(svc,e with {Bit=4});
            Reject(svc,e with {Value=1});Reject(svc,e with {Before=i+1});Reject(svc,e with {Cancelled=true});
            Reject(svc,e with {Area=419});Reject(svc,e with {Key=key with {Actor="11"}});Reject(svc,e,true);
            Reject(svc,e with {Field="UI8AH"});Reject(svc,e with {Confirmed=null});Reject(svc,e with {After=i+2});
            Require(!svc.CheerVisit(op,e,_=>throw new InvalidDataException("disabled proof lookup")).Accepted,"default enabled");
            var result=svc.CheerVisit(op,e,_=>e,true);
            Require(result.Accepted && !result.Cleared && result.Entry?.Seq==(i==2?255:1),$"credit {i} {result.Reason}");
        }
        using(var svc=open())
        {
            Require(svc.CheerVisit(op,e,_=>throw new InvalidDataException("duplicate proof lookup"),true).Accepted,"retry");
            Reject(svc,e with {Before=i+1,After=i+2});
            Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
        }
    }
    using(var svc=open())
    {
        Reject(svc,claim with {Choice=5});Reject(svc,claim with {Npc=1013498});Reject(svc,claim,true);
        var result=svc.CheerVisit(ticket,claim,_=>claim,true);
        Require(result.Accepted && result.Cleared && result.Reward?.Gil==545,"payment "+result.Reason);
    }
    using(var svc=open())
    {
        Require(svc.CheerVisit(ticket,claim,_=>throw new InvalidDataException("duplicate claim lookup"),true).Cleared,"retry payment");
        Reject(svc,claim);
    }
    VerifySettlement(open,before,545,[10705,10747,10789,10873,5825],pick);
    using var next=open();
    var accepted=next.QuestAccept(Op(),67130,1012060);
    Require(accepted.Accepted,"67130 "+accepted.Reason);
}
