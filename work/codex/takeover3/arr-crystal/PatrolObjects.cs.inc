// Same synthetic store as 67127. Supply only the old encounter-routes observations.
void VerifyObjects(Func<R> open,int permutation,int pick)
{
    var plan=JsonSerializer.Deserialize<R.PatrolRoutePath>(File.ReadAllText("encounter.json"))!;
    int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
    void Require(bool ok,string message)
    {
        if(!ok)throw new InvalidDataException($"67128 {permutation}/{pick}: {message}");
    }
    Require(plan.Id==67128 && plan.Steps.Select(s=>s.Stage).SequenceEqual([0,1,2,2,2,255]),"steps");
    Require(plan.Gil==658 && plan.Options.Select(x=>x.Id).SequenceEqual([10824,10908,10950,5825]),"options");
    var groups=plan.Steps.Where(s=>s.Stage==2).ToArray();
    Require(groups.Select(s=>s.Actor.Level).SequenceEqual([5857517,5857520,5857522]),"object instances");
    Require(groups[0].Group is {Field:"BL",Limit:2,Enemies.Length:2} &&
            groups[1].Group is {Field:"BH",Limit:2,Enemies.Length:2} &&
            groups[2].Group is {Field:"AL",Limit:1,Enemies.Length:0},"group evidence");
    var steps=plan.Steps.Take(2).Concat(orders[permutation].Select(j=>groups[j])).Append(plan.Steps[^1]).ToArray();
    var key=new R.RouteKey("offline","10",67128,1+4*permutation+pick);
    InventorySnapshot before;
    using(var svc=open())
    {
        before=svc.GetInventorySnapshot(Op());
        Require(svc.QuestAccept(Op(),67129,book.Find(67129)!.IssuerNpc).Reason=="prerequisite","early handoff");
    }
    for(int i=1;i<steps.Length;i++)
    {
        var s=steps[i];
        bool obj=s.Stage==2,end=s.Stage==255,guard=!end && (s.Has || obj);
        int count=obj?i-2:0;
        int? choice=end?pick:null;
        var group=s.Group;
        var defeated=group?.Enemies;
        if(defeated?.Length==2 && permutation%2!=0)defeated=defeated.Reverse().ToArray();
        var visit=new R.SceneVisit(key,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            null,true,true,true,false);
        var good=new R.PatrolRouteObservation(key,s.Stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,null,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            group!=null?true:null,group?.Bit,group?.Field,group?.Limit,defeated,defeated?.Length>0?true:null);
        R Attach()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>new(key,s.Stage,null,null,null));
            svc.AttachPatrolRoute((k,t)=>good);
            return svc;
        }
        var op=Op();
        using(var svc=Attach())
        {
            void Deny(R.PatrolRouteObservation bad)
            {
                svc.AttachPatrolRoute((k,t)=>bad);
                var refusal=svc.PatrolRouteVisit(Op(),key,s.Stage,visit,null,bad.Choice,true);
                Require(!refusal.Accepted && !refusal.Cleared && refusal.Reward==null && refusal.Entry==null,"bad receipt");
            }
            Deny(good with {Cancelled=true});
            Deny(good with {Key=key with {Attempt=key.Attempt+1}});
            Deny(good with {Scenes=[-1]});
            if(end)Deny(good with {Choice=4});
            if(group!=null)
            {
                Deny(good with {ConfirmedGroup=null});
                Deny(good with {Used=false});
                Deny(good with {Active=null});
                Deny(good with {Instance=s.Actor.Level+1});
                Deny(good with {Counter=count+1});
                Deny(good with {Bit=group.Bit+1});
                Deny(good with {Field="ZZ"});
                Deny(good with {FinalCount=group.Limit-1});
                Deny(good with {Defeated=null});
                if(defeated!.Length>0)
                {
                    Deny(good with {AllDead=false});
                    Deny(good with {Defeated=[defeated[0]]});
                    Deny(good with {Defeated=[defeated[0],defeated[0]]});
                    Deny(good with {Defeated=[defeated[0] with {Slot=0},defeated[1]]});
                    Deny(good with {Defeated=[defeated[0] with {Level=0},defeated[1]]});
                }
                else
                {
                    Deny(good with {Defeated=[new(1,2,3)]});
                    Deny(good with {AllDead=true});
                }
            }
        }
        using(var svc=Attach())
        {
            Require(svc.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==67128).Seq==s.Stage,"stage after refusal");
            Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            Require(!svc.PatrolRouteVisit(Op(),key,s.Stage,visit,null,choice).Accepted,"default enabled");
            var result=svc.PatrolRouteVisit(op,key,s.Stage,visit,null,choice,true);
            Require(result.Accepted && (end?result.Cleared && result.Reward?.Gil==658:result.Entry?.Seq==steps[i+1].Stage),
                    $"step {i} {result.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.PatrolRouteVisit(op,key,s.Stage,visit,null,choice,true).Accepted,"retry");
            Require(!svc.PatrolRouteVisit(Op(),key,s.Stage,visit,null,choice,true).Accepted,"duplicate");
            if(obj && count<2)
            {
                svc.AttachPatrolRoute((k,t)=>good with {Counter=count+1});
                Require(!svc.PatrolRouteVisit(Op(),key,s.Stage,visit,null,choice,true).Accepted,"duplicate after counter update");
            }
        }
    }
    VerifySettlement(open,before,658,[10824,10908,10950,5825],pick);
    using var next=open();
    var accepted=next.QuestAccept(Op(),67129,book.Find(67129)!.IssuerNpc);
    Require(accepted.Accepted,$"67129 {accepted.Reason}");
}
