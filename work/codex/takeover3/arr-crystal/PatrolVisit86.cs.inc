// Reuse the character that finished the previous quest. Scene and trade receipts are synthetic.
void VerifyVisit86(Func<R> open,int id,int attempt)
{
    void VisitCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"visit {id} attempt {attempt}: {why}");
    }
    void VisitNo(QuestOutcome r)=>VisitCheck(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"unexpected credit");
    VisitCheck(id is 67186 or 67189 or 67190 && attempt is >=1 and <=30,"input");
    var path=JsonSerializer.Deserialize<R.IshgardVisitsPath[]>(File.ReadAllBytes("visits86.json"))!.Single(p=>p.Id==id);
    VisitCheck(path.Prior==id-1 && path.Level==57 && path.Fixed.Length==0 && path.Options.Length==0 &&
        path.Gil==(id==67186?533:id==67189?658:1329),"plan");
    VisitCheck(path.Steps.Select(s=>s.Stage).SequenceEqual(id==67189?new[]{0,1,1,255}:new[]{0,1,255}),"stages");
    if(id==67189){
        VisitCheck(path.Steps[1].Actor.Npc==1000691 && path.Steps[2].Actor.Npc==1000692 &&
            path.Steps[3].Movies.SequenceEqual([879,969]),"trade contacts");
        if(attempt%2==0)path=path with {Steps=[path.Steps[0],path.Steps[2],path.Steps[1],path.Steps[3]]};
    }
    var k=new R.RouteKey("offline","10",id,attempt);
    R.RouteLedger? host=null;
    R.IshgardTrade? trade=null;
    R.IshgardVisitsObservation? trace=null;
    R VisitOpen(){
        var svc=open();
        svc.AttachIshgardTrade(key=>key==k?trade:null);
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==id?host:null);
        svc.AttachIshgardVisits((key,seq)=>key==k && seq==trace?.Stage?trace:null);
        return svc;
    }
    long balance;
    int[] prior;
    using(var svc=VisitOpen()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        VisitCheck(!log.Active.Any() && prior.Contains(id-1) && !prior.Contains(id),"prior");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;
        bool dual=stage==1 && path.Id==67189;
        int Seen(int npc)=>path.Steps.Take(i).Count(x=>x.Stage==1 && x.Actor.Npc==npc);
        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.IshgardVisitsObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?(dual?Seen(1000692):0):null,dual?Seen(1000691):null,null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=VisitOpen()){
            trace=good;
            if(end && k.Quest==67189){
                var confirmed=new R.IshgardTrade(k,s.Actor.Npc,[2001798,2001799],[1,1],true,false);
                foreach(var x in new R.IshgardTrade?[]{null,confirmed with {Items=[2001798]},confirmed with {Counts=[1,0]},
                    confirmed with {Key=k with {Attempt=99}},confirmed with {Receiver=0},confirmed with {Cancelled=true},confirmed with {Committed=null}}){
                    trade=x;
                    var deniedTrade=svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true);
                    VisitNo(deniedTrade);VisitCheck(deniedTrade.Reason=="missing-trade","trade gate");
                }
                trade=confirmed;
            }
            VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=3},good with {AH=3},good with {BH=3},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=2};VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,2,choice,true));
            trace=good with {Answer=0};VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,bad,menu,choice,true));
            VisitCheck(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.IshgardVisitsVisit(op,k,stage,v,menu,choice,true);
            VisitCheck(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
        }
        using(var svc=VisitOpen()){
            VisitCheck(svc.IshgardVisitsVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true));
            if(stage==1 && path.Steps[i+1].Stage==1){
                trace=good with {AL=s.Actor.Npc==1000692?1:0,BH=s.Actor.Npc==1000691?1:0};
                VisitNo(svc.IshgardVisitsVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            VisitCheck(inv.Gil==balance+(end?path.Gil:0),"gil");
            var saved=svc.GetQuestSnapshot(Op());
            VisitCheck(saved.Completed.Order().SequenceEqual((end?prior.Append(id):prior).Order()),"saved history");
            VisitCheck(end?!saved.Active.Any():saved.Active.Single().Quest==id &&
                saved.Active.Single().Seq==path.Steps[i+1].Stage,"saved stage");
        }
    }
}
