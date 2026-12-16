// Adapted from shared-marker/Probe.cs. The host arrival and SEQ_0 remain synthetic.
void VerifyMarker(Func<R> open,int attempt)
{
    const int id=67138;
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67138 attempt {attempt}: {why}");
    }
    var ticket=Op();
    var d=new TerritoryDispatch.Witness("offline",id,2,attempt,12,0,true,5020000,1,433,null,null);
    var v=new R.MarkerVisit("10",ticket.Id,5912488,true,false,d);
    long balance;
    using(var r=open())
    {
        balance=r.GetInventorySnapshot(Op()).Gil;
        void Reject(R.MarkerVisit a,bool stale=false)
        {
            var o=Op();
            var x=a with {EventId=o.Id};
            Require(r.SharedMarker(o,x,(_,_,_)=>stale?v:x,true)==-1,"credited "+x);
        }
        Reject(v);
        Require(r.QuestAccept(Op(),id,1013038).Entry?.Seq==1,"accept");
        Reject(v);
        Require(r.QuestTalk(Op(),id,1014644).Entry?.Seq==2,"talk");
        Require(!r.QuestComplete(Op(),id,1012579,-1).Accepted,"early");
        Require(r.SharedMarker(ticket,v,(_,_,_)=>throw new InvalidDataException("disabled lookup"))==-1,"off");
        Reject(v with {Actor="11"});Reject(v with {Arrived=null});Reject(v with {Cancelled=true});
        Reject(v with {Marker=5912489});Reject(v,true);
        foreach(var bad in new[]{d with {Owner="foreign"},d with {Attempt=0},d with {SeqZero=null},
            d with {SeqZero=2},d with {Dispatched=false},d with {Source=5000000},
            d with {Kind=0},d with {Territory=418},d with {Slot=2},
            d with {Seq=1},d with {Quest=67140,Seq=1,Slot=2}})
            Reject(v with {Dispatch=bad});
    }
    using(var r=open())
    {
        Require(r.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id).Seq==2,"rejected marker advanced");
        Require(r.GetInventorySnapshot(Op()).Gil==balance,"early reward");
        Require(r.SharedMarker(ticket,v,(owner,actor,q)=>owner=="offline" && actor=="10" && q==id?v:null,true)==255,"advance");
    }
    using(var r=open())
    {
        Require(r.SharedMarker(ticket,v,(_,_,_)=>throw new InvalidDataException("retry lookup"),true)==255,"retry");
        var again=Op();
        var stale=v with {EventId=again.Id};
        Require(r.SharedMarker(again,stale,(_,_,_)=>stale,true)==-1,"duplicate");
        var result=r.QuestComplete(Op(),id,1012579,-1);
        Require(result.Accepted && result.Cleared && result.Reward?.Gil==972,"reward");
    }
    using(var r=open())
    {
        Require(!r.QuestComplete(Op(),id,1012579,-1).Accepted,"double");
        var final=r.GetQuestSnapshot(Op());
        Require(final.Completed.Contains(id) && !final.Active.Any(x=>x.Quest==id),"completion");
        Require(r.GetInventorySnapshot(Op()).Gil==balance+972,"balance");
    }
}
