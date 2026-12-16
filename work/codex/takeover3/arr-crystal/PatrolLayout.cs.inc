// Adapted from 67151-layout/Probe.cs. Layer activation and scene completion are synthetic.
void VerifyLayout(Func<R> open,int attempt)
{
    void Check(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67151 attempt {attempt}: {why}");
    }
    var rows=JsonSerializer.Deserialize<int[][]>(File.ReadAllBytes("rows.json"))!;
    Check(attempt is >=1 and <=30 && rows.Length==10 && rows.All(x=>x.Length==2) &&
          rows.Select(x=>x[1]).Distinct().Count()==10,"placements");
    var k=new R.RouteKey("offline","10",67151,attempt);
    R Open()
    {
        var svc=open();
        svc.AttachTrailReport(true);
        return svc;
    }
    long balance;
    void Reject(R r,R.TrailEvent e,bool stale=false){
        var o=Op();
        var v=e with {Token=o.Id};
        var outcome=r.Trail(o,v,_=>stale?e:v,true);
        Check(!outcome.Accepted && outcome.Entry==null && outcome.Reward==null && !outcome.Cleared,"denial "+v);
    }
    void Credit(R r,R.TrailEvent e,int next){
        var o=new Operation(e.Token,k.Owner,k.Actor);
        Reject(r,e with {Area=397});Reject(r,e with {Cancelled=true});Reject(r,e,true);
        Check(!r.Trail(o,e,_=>throw new InvalidDataException("unexpected proof read")).Accepted,"off");
        var outcome=r.Trail(o,e,_=>e,true);
        Check(outcome.Accepted && outcome.Entry?.Seq==next && outcome.Reward==null && !outcome.Cleared,"credit "+e);
        Check(r.Trail(o,e,_=>throw new InvalidDataException("unexpected proof read"),true).Accepted,"retry");
        Reject(r,e);
    }
    using(var r=Open()){
        Check(r.GetQuestSnapshot(Op()).Completed.Contains(67150),"prerequisite");
        balance=r.GetInventorySnapshot(Op()).Gil;
        Check(r.QuestAccept(Op(),67151,1013582).Accepted,"accept");
    }
    foreach(int stage in new[]{1,3}){
        bool first=stage==1;
        int slot=first?2:12,need=first?4:6;
        var start=new R.TrailEvent(k,Op().Id,398,stage,slot,first?1012639:5000000,first?5856627:5864410,0,false,true,false,false);
        using(var r=Open()){
            if(!first){
                var talk=new R.TrailEvent(k,Op().Id,398,2,11,1013192,5864411,0,null,true,false,true);
                Reject(r,start);Reject(r,talk with {Key=k with {Attempt=999}});
                Credit(r,talk,3);
            }
            Reject(r,start with {PriorFlag=true});Reject(r,start with {Level=5856630});
            Credit(r,start,stage);
        }
        var rest=Enumerable.Range(0,need).ToList();
        int rank=first?(attempt-1)%24:(attempt-1)*23;
        for(int i=0;i<need;i++){
            using var r=Open();
            int j=rest[rank%rest.Count];
            rank/=rest.Count;
            rest.Remove(j);
            var x=rows[(first?0:4)+j];
            var e=start with {Token=Op().Id,Slot=slot+j+1,Actor=x[0],Level=x[1],AL=i,PriorFlag=null,StageCleared=i+1==need};
            Reject(r,e with {Key=k with {Attempt=999}});Reject(r,e with {Level=5856630});
            Reject(r,e with {StageCleared=!e.StageCleared});Reject(r,e with {AL=i+1});
            Credit(r,e,i+1==need?(first?2:255):stage);
            Reject(r,e with {AL=i+1});
        }
        using var saved=Open();
        Check(saved.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==67151).Seq==(first?2:255),"saved stage");
        Check(saved.GetInventorySnapshot(Op()).Gil==balance,"early payment");
    }
    var op=Op();
    var d=new R.Delivery(30,"QST_HeaVna314",true,true);
    var claim=new R.TrailEvent(k,op.Id,398,255,27,2006423,5941705,0,null,true,false,true,d);
    using(var r=Open()){
        var e=claim;
        Reject(r,e with {Level=5856631});Reject(r,e with {Level=5856306});
        Reject(r,e with {Actor=2005489});Reject(r,e with {Report=null});Reject(r,e,true);
        Reject(r,e with {Report=d with {Active=false}});Reject(r,e with {Report=d with {Scene=29}});
        Reject(r,e with {Report=d with {Layer="QST_HeaVna309"}});Reject(r,e with {Report=d with {Completed=false}});
        Reject(r,e with {Cancelled=true});Reject(r,e with {Key=k with {Attempt=999}});
        Check(!r.QuestComplete(Op(),67151,2006423,-1).Accepted,"bypass");
        Check(r.GetInventorySnapshot(Op()).Gil==balance,"early");
        Reject(r,e with {Slot=26});
        Check(!r.Trail(op,e,_=>throw new InvalidDataException("unexpected proof read")).Accepted,"off");
        var result=r.Trail(op,e,_=>e,true);
        Check(result.Cleared && result.Reward?.Gil==626,"pay "+result.Reason);
        Check(r.Trail(op,e,_=>throw new InvalidDataException("unexpected proof read"),true).Cleared,"replay");

    }
    using(var r=Open()){
        Check(r.Trail(op,claim,_=>throw new InvalidDataException("retried proof read"),true).Cleared,"retry after reload");
        Reject(r,claim);
        var saved=r.GetQuestSnapshot(Op());
        Check(saved.Completed.Contains(67151) && !saved.Active.Any(x=>x.Quest==67151),"completion");
        Check(r.GetInventorySnapshot(Op()).Gil==balance+626,"once");
        Check(!r.QuestComplete(Op(),67151,2006423,-1).Accepted,"duplicate");
    }
}
