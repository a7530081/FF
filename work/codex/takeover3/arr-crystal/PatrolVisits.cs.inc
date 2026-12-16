// Replay the eleven-talks 67125 proposal in the same store as the battle return.
void VerifyVisits(Func<R> open,int attempt)
{
    void Require(bool ok,string where)
    {
        if(!ok)throw new InvalidDataException($"67125 attempt {attempt}: {where}");
    }
    var plan=JsonSerializer.Deserialize<R.IshgardVisitsPath>(File.ReadAllText("visits.json"))!;
    Require(plan.Id==67125 && plan.Prior==67124 && plan.Gil==517 && plan.Fixed.Length==0,"plan");
    Require(plan.Options.Select(x=>x.Id).SequenceEqual([5632,5672,5722]) &&
            plan.Options.All(x=>x.Count==1 && !x.Hq),"normal quality choices");
    Require(plan.Steps.Select(x=>x.Stage).SequenceEqual([0,1,255]) &&
            plan.Steps.Select(x=>x.Actor.Npc).SequenceEqual([1012348,1011231,1012328]),"steps");
    int pick=(attempt-1)%3;
    var k=new R.RouteKey("offline","10",67125,attempt);
    InventorySnapshot before;
    using(var svc=open())before=svc.GetInventorySnapshot(Op());
    foreach(var s in plan.Steps)
    {
        int stage=s.Stage;
        bool end=stage==255;
        int? choice=end?pick:null;
        var visit=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.IshgardVisitsObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,null,null,end?null:false,null,choice,end?true:null,end?true:null);
        R.IshgardVisitsObservation? trace=good;
        R Attach()
        {
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>new(k,stage,null,null,null));
            svc.AttachIshgardVisits((x,t)=>trace);
            return svc;
        }
        var op=Op();
        void Denied(QuestOutcome result)
        {
            Require(!result.Accepted && !result.Cleared && result.Entry==null && result.Reward==null,$"credited {stage}");
        }
        using(var svc=Attach())
        {
            Denied(svc.IshgardVisitsVisit(Op(),k,stage,visit,null,choice));
            trace=null;
            Denied(svc.IshgardVisitsVisit(Op(),k,stage,visit,null,choice,true));
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},
                good with {Eligible=null},good with {Success=false},good with {Arrived=null},good with {Cancelled=true},
                good with {Scenes=[]},good with {Films=[888]},good with {AL=3},good with {AH=3},good with {BH=3},
                good with {Flag=true},good with {Reward=false},good with {Completed=false},good with {Answer=0},
                good with {Choice=3}})
            {
                trace=bad;
                Denied(svc.IshgardVisitsVisit(Op(),k,stage,visit,bad.Answer,bad.Choice,true));
            }
            trace=good;
            foreach(var bad in new[]{visit with {Cancelled=true},visit with {Target=s.Actor with {Slot=77}},
                visit with {Target=s.Actor with {Level=0}},visit with {Target=s.Actor with {Area=999}},
                visit with {Cast=visit.Cast with {Created=[1]}},visit with {Cast=visit.Cast with {Bound=[s.Actor]}}})
                Denied(svc.IshgardVisitsVisit(Op(),k,stage,bad,null,choice,true));
            Require(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            var ok=svc.IshgardVisitsVisit(op,k,stage,visit,null,choice,true);
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==517:ok.Entry?.Seq==(stage==0?1:255)),
                $"stage {stage} {ok.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.IshgardVisitsVisit(op,k,stage,visit,null,choice,true).Accepted,"retry");
            Denied(svc.IshgardVisitsVisit(Op(),k,stage,visit,null,choice,true));
        }
    }
    VerifySettlement(open,before,517,[5632,5672,5722],pick,false);
    using var next=open();
    Require(next.QuestAccept(Op(),67133,book.Find(67133)!.IssuerNpc).Reason=="prerequisite","missing 67132");
}
