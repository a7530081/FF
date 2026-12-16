// Synthetic 67163 scene and movie observations, continuing the 67162 character.
void VerifyObject63(Func<R> open,int attempt)
{
    void HornCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67163 attempt {attempt}: {why}");
    }
    void HornNo(QuestOutcome result)=>HornCheck(!result.Accepted && result.Entry==null &&
        result.Reward==null && !result.Cleared,"unexpected credit");
    var path=JsonSerializer.Deserialize<R.HighlandObjectPath>(File.ReadAllText("object63.json"))!;
    int[] items63=[10700,10742,10784,10868,5825];
    HornCheck(attempt is >=1 and <=30 && path.Id==67163 && path.Prior.SequenceEqual([67162]) &&
        path.Level==54 && path.Gil==755 && path.Fixed.Length==0 && path.Options.Select(x=>x.Id).SequenceEqual(items63)
        && path.Options.All(x=>x.Id==5825?!x.Hq && x.Count==5:x.Hq && x.Count==1),"plan");
    HornCheck(path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,255]) &&
        path.Steps.All(x=>x.Menu==0 && x.Actor.Area==400 && x.Has && !x.Gate) &&
        path.Steps[1].Actor is {Npc:2005459,Level:5858852,Slot:3} &&
        path.Steps[1].Scenes.SequenceEqual([5]) && path.Steps[1].Movies.SequenceEqual([825,826,827]),"route");
    int pick=(attempt-1)%items63.Length;
    var k=new R.RouteKey("offline","10",67163,attempt);
    R.RouteLedger? host=null;
    R.HighlandObjectObservation? trace=null;
    R OpenHorn(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==k.Quest?host:null);
        svc.AttachHighlandObject((key,stage)=>key==k && stage==trace?.Stage?trace:null);
        return svc;
    }
    InventorySnapshot before;
    int[] history;
    using(var svc=OpenHorn()){
        var log=svc.GetQuestSnapshot(Op());
        history=log.Completed.ToArray();
        HornCheck(history.Contains(67162) && !history.Contains(67163) && !log.Active.Any(),"prerequisite");
        before=svc.GetInventorySnapshot(Op());
    }
    foreach(var s in path.Steps){
        int stage=s.Stage;
        bool obj=stage==1,end=stage==255;
        int? choice=end?pick:null;
        host=new(k,stage,null,null,null);
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),0,true,true,true,false);
        var good=new R.HighlandObjectObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            end?null:0,null,end?null:false,null,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,null,null,null,null,null,null,null);
        var op=Op();
        using(var svc=OpenHorn()){
            void Reject(R.HighlandObjectObservation? bad){
                trace=bad;
                HornNo(svc.HighlandObjectVisit(Op(),k,stage,v,null,choice,true));
            }
            Reject(null);
            Reject(good with {Key=k with {Attempt=attempt+1}});
            Reject(good with {Success=false});
            Reject(good with {Cancelled=true});
            Reject(good with {Scenes=[]});
            Reject(good with {Counter=1});
            if(obj){
                Reject(good with {Instance=5859309});
                Reject(good with {Used=false});
                Reject(good with {Active=null});
                Reject(good with {Films=[825,826]});
                Reject(good with {Films=[825,827,826]});
            }
            if(end){
                Reject(good with {Reward=false});
                Reject(good with {Completed=null});
                trace=good with {Choice=5};
                HornNo(svc.HighlandObjectVisit(Op(),k,stage,v,null,5,true));
            }
            trace=good;
            HornNo(svc.HighlandObjectVisit(Op(),k,stage,v,null,choice));
            HornNo(svc.HighlandObjectVisit(Op(),k,stage,v with {Target=s.Actor with {Slot=99}},null,choice,true));
            HornNo(svc.HighlandObjectVisit(Op(),k,stage,v with {Cancelled=true},null,choice,true));
            HornCheck(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            var ok=svc.HighlandObjectVisit(op,k,stage,v,null,choice,true);
            HornCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==755:ok.Entry?.Seq==(obj?255:1)),
                $"step {stage} {ok.Reason}");
        }
        using(var svc=OpenHorn()){
            HornCheck(svc.HighlandObjectVisit(op,k,stage,v,null,choice,true).Accepted,"retry");
            HornNo(svc.HighlandObjectVisit(Op(),k,stage,v,null,choice,true));
            var log=svc.GetQuestSnapshot(Op());
            HornCheck(end?!log.Active.Any() && log.Completed.Order().SequenceEqual(history.Append(67163).Order()):
                log.Active.Single().Quest==67163 && log.Active.Single().Seq==(obj?255:1) &&
                log.Completed.Order().SequenceEqual(history.Order()),"saved history");
        }
    }
    VerifySettlement(open,before,755,items63,pick);
}
