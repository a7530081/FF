// Adapted from 67175-receipt. Host ledger, battle and arrival are synthetic.
void VerifyPass75(Func<R> open,int attempt)
{
    int refusals75=0,receiptRejects=0;
    void Pass75Check(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67175 attempt {attempt}: {why}");
    }
    void Pass75No(QuestOutcome r)
    {
        Pass75Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"unexpected credit");
        refusals75++;
    }
    var path=JsonSerializer.Deserialize<R.PassProofRoutePath>(File.ReadAllText("pass75.json"))!;
    Pass75Check(attempt is >=1 and <=30 && path.Id==67175 && path.Level==57 && path.Prior.SequenceEqual([67532]) &&
        path.Gil==939 && path.Fixed.Length==0 && path.Options.Length==0 && path.Steps.All(x=>x.Menu==0) &&
        path.Steps.Select(x=>x.Stage).SequenceEqual([0,1,2,3,4,255]) &&
        path.Steps.Select(x=>x.Actor.Level).SequenceEqual([5876299,5865260,5865259,5913109,5864722,5864734]),"plan");
    var k=new R.RouteKey("offline","10",path.Id,attempt);
    R.RouteLedger? host=null;
    R.PassProofRouteObservation? trace=null;
    R.PassProofCheckpoint? current=null;
    R.PassProofWin? victory=null;
    R OpenPass75(){
        var svc=open();
        svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==k.Quest?host:null);
        svc.AttachPassProofRoute((x,s)=>x==k && s==trace?.Stage?trace:null);
        svc.AttachPassProofLedger(x=>x==k?current:null);
        return svc;
    }
    long balance;
    int[] prior;
    using(var svc=OpenPass75()){
        var history=svc.GetQuestSnapshot(Op());
        prior=history.Completed.ToArray();
        Pass75Check(!history.Active.Any() && prior.Contains(67532) && !prior.Contains(67175),"prerequisite");
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool obj=(s.Kind=="interact-eobj"),end=stage==255,guard=!end && (s.Has || obj);
        int count=path.Steps.Take(i).Count(x=>x.Stage==stage);
        bool extra=!obj;
        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var op=Op();
        if(stage==4)victory=new(k,10000L+attempt,op.Id);
        current=stage switch {4=>new(victory!,null),255=>new(victory!,op.Id),_=>null};
        Operation TestOp()=>stage is 4 or 255?op:Op();
        var good=new R.PassProofRouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
            obj?true:null,obj?s.Actor.Level:null,obj?true:null,
            extra?true:null,stage is 4 or 255?109:null,stage is 4 or 255?458:null,
            stage==4?"DIRECTOR_RESULT_ID_QUEST_BATTLE_1":null,stage==4?true:null,stage==255?418:null,stage==255?true:null,current);

        using(var svc=OpenPass75()){
            void Reject(R.PassProofRouteObservation bad){
                trace=bad;
                Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,choice,true));
            }
            if(stage is 4 or 255){
                var active=current!;
                var old=active with {Win=active.Win with {Instance=active.Win.Instance-1}};
                int start=refusals75;
                Reject(good with {Proof=null});
                Reject(good with {Proof=old});
                Reject(good with {Proof=active with {Win=active.Win with {VictoryId="prior-win"}}});
                current=null;Reject(good);current=active;
                var staleOp=Op();
                trace=good with {Proof=stage==4?old with {Win=old.Win with {VictoryId=staleOp.Id}}:
                    old with {ReturnId=staleOp.Id}};
                Pass75No(svc.PassProofRouteVisit(staleOp,k,stage,v,menu,choice,true));
                if(stage==255){
                    Reject(good with {Proof=active with {ReturnId="prior-return"}});
                    // Even concordant event + ledger cannot replace the persisted victory.
                    current=old;Reject(good with {Proof=current});
                    current=active with {Win=active.Win with {VictoryId="missing-win"}};
                    Reject(good with {Proof=current});
                    current=active;
                }
                receiptRejects+=refusals75-start;
                Reject(good with {Battle=158});Reject(good with {BattleArea=418});
                if(stage==4){
                    Reject(good with {Won=false});Reject(good with {Won=null});Reject(good with {Director=null});
                    Reject(good with {Director="DIRECTOR_RESULT_ID_QUEST_BATTLE_2"});Reject(good with {ReturnArea=418});
                }else{
                    Reject(good with {ReturnArea=458});Reject(good with {TerritoryEvent=false});Reject(good with {Won=true});
                }
            }else Reject(good with {Battle=109});
            if(extra){
                Reject(good with {ActiveNpc=null});Reject(good with {ActiveNpc=false});
                var marker=s.Actor with {Level=5865255};
                trace=good with {Actor=marker};
                Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v with {Target=marker},menu,choice,true));
            }else Reject(good with {ActiveNpc=true});
            if(obj){
                Reject(good with {Used=false});Reject(good with {Instance=null});Reject(good with {Instance=s.Actor.Level+1});
                Reject(good with {Counter=count+1});
            }
            if(good.Active==true)Reject(good with {Active=null});
            trace=good;
            Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=attempt+1}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[-99]},
                good with {Films=[..s.Movies,-1]},good with {Counter=count+11},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                Pass75Check(bad!=good,"invalid negative fixture");trace=bad;
                Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=6};Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v,6,choice,true));
            trace=good with {Answer=0};Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=stage==255?5865255:0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                Pass75No(svc.PassProofRouteVisit(TestOp(),k,stage,bad,menu,choice,true));
            Pass75Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.PassProofRouteVisit(op,k,stage,v,menu,choice,true);
            Pass75Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
        }
        using(var svc=OpenPass75()){
            if(stage is 4 or 255){
                var active=current!;
                current=active with {Win=active.Win with {Instance=active.Win.Instance+1}};
                Pass75No(svc.PassProofRouteVisit(op,k,stage,v,menu,choice,true));
                receiptRejects++;
                current=active;
            }
            Pass75Check(svc.PassProofRouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            Pass75No(svc.PassProofRouteVisit(Op(),k,stage,v,menu,choice,true));
            if(obj && !end && path.Steps[i+1].Stage==stage){
                trace=good with {Counter=count+1};
                Pass75No(svc.PassProofRouteVisit(Op(),k,stage,v,menu,choice,true));
            }
            var inv=svc.GetInventorySnapshot(Op());
            Pass75Check(inv.Gil==balance+(end?path.Gil:0),"gil");
            var log=svc.GetQuestSnapshot(Op());
            Pass75Check(log.Completed.Order().SequenceEqual((end?prior.Append(67175):prior).Order()),"saved history");
            Pass75Check(end?!log.Active.Any():log.Active.Single().Quest==67175 &&
                log.Active.Single().Seq==path.Steps[i+1].Stage,"saved sequence");
        }
    }
    Pass75Check(receiptRejects==15,"receipt rejection coverage");
}
