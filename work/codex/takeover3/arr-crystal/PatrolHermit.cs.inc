// Replay the eleven-talks 67149 proposal in the same store as the previous handoff.
void VerifyHermit(Func<R> open,int attempt)
{
    void Require(bool ok,string where)
    {
        if(!ok)throw new InvalidDataException($"67149 attempt {attempt}: {where}");
    }
    var plan=JsonSerializer.Deserialize<R.IshgardVisitsPath>(File.ReadAllText("hermit.json"))!;
    Require(plan.Id==67149 && plan.Prior==67148 && plan.Gil==473 && plan.Fixed.Length==0,"plan");
    int[] awards=[10983,11007,11031,11055,11079];
    Require(attempt is >=1 and <=30 && plan.Level==52 && plan.Options.Select(x=>x.Id).SequenceEqual(awards)
            && plan.Options.All(x=>x.Count==1 && x.Hq),"level and choices");
    int pick=(attempt-1)%awards.Length;
    Require(plan.Steps.Select(x=>x.Stage).SequenceEqual([0,1,255]) &&
            plan.Steps.Select(x=>x.Actor.Npc).SequenceEqual([1012629,1012671,1011928]) &&
            plan.Steps.All(x=>x.Has && x.Actor.Area==398) && plan.Steps.Select(x=>x.Actor.Level).SequenceEqual([5856606,5864394,5802613]) &&
            plan.Steps[0].Scenes.SequenceEqual([0,1]) && plan.Steps[1].Scenes.SequenceEqual([4]) &&
            plan.Steps[2].Scenes.SequenceEqual([8]) &&
            plan.Steps[0].Bound.Select(x=>x.Npc).SequenceEqual([1012630,1012631]) &&
            plan.Steps[2].Bound.Select(x=>x.Npc).SequenceEqual([1012671]),"steps");
    var k=new R.RouteKey("offline","10",67149,attempt);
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
                good with {Choice=awards.Length},good with {Answer=2}})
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
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==473:ok.Entry?.Seq==(stage==0?1:255)),
                $"stage {stage} {ok.Reason}");
        }
        using(var svc=Attach())
        {
            Require(svc.IshgardVisitsVisit(op,k,stage,visit,null,choice,true).Accepted,"retry");
            Denied(svc.IshgardVisitsVisit(Op(),k,stage,visit,null,choice,true));
        }
    }
    VerifySettlement(open,before,473,awards,pick);
    using var final=open();
    var snapshot=final.GetQuestSnapshot(Op());
    Require(snapshot.Completed.Contains(67149) && !snapshot.Active.Any(x=>x.Quest==67149) &&
            final.GetInventorySnapshot(Op()).Gil-before.Gil==473,"persisted settlement");
}
