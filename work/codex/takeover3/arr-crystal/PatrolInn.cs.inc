// Same character across 67529..67531. Trade receipts are simulated, not inventory sources.
void VerifyInn(Func<R> open,int id,int attempt)
{
    void InnCheck(bool ok,string why){
        if(!ok)throw new InvalidDataException($"inn {id} attempt {attempt}: {why}");
    }
    void InnNo(QuestOutcome x)=>InnCheck(!x.Accepted && !x.Cleared && x.Entry==null && x.Reward==null,"unexpected credit");
    bool herb=id==67529;
    InnCheck(id is >=67529 and <=67531 && attempt is >=1 and <=30,"inputs");
    // Both route tables use the same serialized step fields.
    var path=herb?JsonSerializer.Deserialize<R.InnDeliveryPath>(File.ReadAllBytes("herb.json"))!:
        JsonSerializer.Deserialize<R.InnDeliveryPath[]>(File.ReadAllBytes("inn.json"))!.Single(p=>p.Id==id);
    int prior=herb?67174:id-1;
    int pick=herb?(attempt-1)%5:-1;
    int[] options=herb?[10680,10722,10764,10848,5825]:[];
    InnCheck(path.Id==id && path.Prior.SequenceEqual([prior]) && path.Level==56 && path.Gil==(herb?527:496) &&
        path.Fixed.Length==0 && path.Options.Select(x=>x.Id).SequenceEqual(options) &&
        path.Options.All(x=>x.Id==5825?x.Count==5 && !x.Hq:x.Count==1 && x.Hq),"rewards");
    InnCheck(path.Steps.Select(x=>x.Stage).SequenceEqual(herb?new[]{0,1,2,255}:new[]{0,1,255}),"stages");
    var k=new R.RouteKey("offline","10",id,attempt);
    InventorySnapshot before;
    int[] completed;
    using(var svc=open()){
        before=svc.GetInventorySnapshot(Op());
        var log=svc.GetQuestSnapshot(Op());
        completed=log.Completed.ToArray();
        InnCheck(!log.Active.Any() && completed.Contains(prior) && !completed.Contains(id),"previous");
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,trade=!herb && stage==1,guard=!end && s.Has;
        int? choice=end?pick:null;
        int item=id==67530?2001592:2001593;
        var visit=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.InnDeliveryObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,null,guard?false:null,null,choice,end?true:null,end?true:null,null,null,null,
            trade?item:null,trade?1:null,trade?true:null,trade?1:null,null,null,null,null);
        R.InnDeliveryObservation? trace=good;
        R.NorthernTrade? handoff=null;
        R OpenInn(){
            var svc=open();
            svc.AttachRouteLedger((o,c,q)=>o==k.Owner && c==k.Actor && q==id?new(k,stage,null,null,null):null);
            if(herb){
                svc.AttachNorthernTrade(key=>key==k?handoff:null);
                svc.AttachNorthernTalk((key,seq)=>key==k && seq==stage && trace is {} t?
                    new(t.Key,t.Stage,t.Actor,t.Eligible,t.Success,t.Cancelled,t.Arrived,t.Scenes,t.Films,
                        t.Counter,t.Confirmed,t.Flag,t.Answer,t.Choice,t.Completed,t.Reward):null);
            }else svc.AttachInnDelivery((key,seq)=>key==k && seq==stage?trace:null);
            return svc;
        }
        QuestOutcome Send(R svc,Operation op,R.SceneVisit v,int? chosen,bool enabled=true)=>herb
            ?svc.NorthernTalkVisit(op,k,stage,v,null,chosen,enabled)
            :svc.InnDeliveryVisit(op,k,stage,v,null,chosen,enabled);
        var token=Op();
        using(var svc=OpenInn()){
            void Reject(R.InnDeliveryObservation? fault){
                trace=fault;
                InnNo(Send(svc,Op(),visit,choice));
            }
            if(herb && end){
                var valid=new R.NorthernTrade(k,1011192,2001591,1,true,false);
                foreach(var bad in new R.NorthernTrade?[]{null,valid with {Count=0},valid with {Count=2},
                    valid with {Item=2001592},valid with {Receiver=1013196},valid with {Done=null},
                    valid with {Cancelled=true},valid with {Key=k with {Attempt=999}}}){
                    handoff=bad;
                    var denied=Send(svc,Op(),visit,choice);
                    InnNo(denied);
                    InnCheck(denied.Reason=="missing-trade","trade proof");
                }
                handoff=valid;
            }
            if(trade){
                Reject(good with {TradeItem=item==2001592?2001593:2001592});
                Reject(good with {Held=null});Reject(good with {Held=0});
                Reject(good with {Given=0});Reject(good with {Given=2});
                Reject(good with {Transferred=null});Reject(good with {Transferred=false});
            }
            Reject(null);
            foreach(var bad in new[]{good with {Key=k with {Attempt=999}},good with {Stage=88},
                good with {Eligible=null},good with {Success=false},good with {Arrived=null},
                good with {Cancelled=true},good with {Scenes=[]},good with {Films=[-1]},
                good with {Counter=11},good with {Flag=true},good with {Reward=false},good with {Completed=false}})
                Reject(bad);
            trace=good with {Choice=options.Length};
            InnNo(Send(svc,Op(),visit,options.Length));
            trace=good;
            InnNo(Send(svc,Op(),visit,choice,false));
            foreach(var wrong in new[]{visit with {Target=s.Actor with {Slot=77}},visit with {Cancelled=true},
                visit with {Target=s.Actor with {Area=999}},visit with {Target=s.Actor with {Level=0}},
                visit with {Cast=visit.Cast with {Bound=[s.Actor]}}})
                InnNo(Send(svc,Op(),wrong,choice));
            InnCheck(svc.GetInventorySnapshot(Op()).Gil==before.Gil,"early payment");
            var ack=Send(svc,token,visit,choice);
            InnCheck(ack.Accepted && (end?ack.Cleared && ack.Reward?.Gil==path.Gil:ack.Entry?.Seq==path.Steps[i+1].Stage),
                $"stage {stage} {ack.Reason}");
        }
        using(var svc=OpenInn()){
            InnCheck(Send(svc,token,visit,choice).Accepted,"saved retry");
            InnNo(Send(svc,Op(),visit,choice));
            var log=svc.GetQuestSnapshot(Op());
            InnCheck(log.Completed.Order().SequenceEqual((end?completed.Append(id):completed).Order()),"saved history");
            InnCheck(end?!log.Active.Any():log.Active.Single().Quest==id &&
                log.Active.Single().Seq==path.Steps[i+1].Stage,"saved stage");
            InnCheck(svc.GetInventorySnapshot(Op()).Gil==before.Gil+(end?path.Gil:0),"saved payment");
        }
    }
    if(herb)VerifySettlement(open,before,path.Gil,options,pick);
}
