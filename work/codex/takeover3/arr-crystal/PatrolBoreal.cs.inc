// Adapted from northern-receipts/Probe.cs for the continuous synthetic character.
void VerifyBoreal(Func<R> open,int attempt,int id)
{
    bool first=id==67133;
    if(!first && id!=67142)throw new ArgumentOutOfRangeException(nameof(id));
    void Require(bool ok,string where)
    {
        if(!ok)throw new InvalidDataException($"{id} attempt {attempt}: {where}");
    }
    void RejectCredit(QuestOutcome r)=>Require(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");
    var path=JsonSerializer.Deserialize<R.BorealTalkPath>(File.ReadAllText(first?"boreal.json":"theatre.json"))!;
    Require(path.Id==id && path.Steps.All(s=>s.Menu==0) && path.Gil==(first?1080:1096) &&
            (first?path.Fixed.SequenceEqual([12075]):path.Fixed.Length==0) && path.Options.Length==0,"plan");
    InventorySnapshot baseline;
    int battles=0,returns=0,receiptRejects=0,paid=0;
    var k=new R.RouteKey("offline","10",path.Id,attempt);
    R.RouteLedger? host=null;
    R.BorealTicket? ledger=null;
    R.BorealEvidence? battle=null;
    R.BorealWin? victory=null;
    R.BorealTalkObservation? trace=null;
    R Open(){
        var svc=open();
        svc.AttachBorealLedger(_=>ledger);
        svc.AttachBorealResult((x,s)=>battle);
        svc.AttachRouteLedger((o,c,q)=>host);
        svc.AttachBorealTalk((x,s)=>trace);
        return svc;
    }
    long balance;
    using(var svc=Open()){
        Require(svc.QuestAccept(Op(),id+1,book.Find(id+1)!.IssuerNpc).Reason=="prerequisite","early successor");
        baseline=svc.GetInventorySnapshot(Op());
        balance=svc.GetInventorySnapshot(Op()).Gil;
    }
    for(int i=0;i<path.Steps.Length;i++){
        var s=path.Steps[i];
        int stage=s.Stage;
        bool end=stage==255,guard=!end && s.Has;

        host=new(k,stage,null,null,null);
        int? menu=null,choice=end?-1:null;
        var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
            path.Steps[0].Has?0:null,true,true,true,false);
        var good=new R.BorealTalkObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
            guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null);
        var op=Op();
        using(var svc=Open()){
            trace=good;
            battle=null;ledger=null;
            bool win=stage==(first?3:1);
            bool back=stage==(first?255:2);
            if(win || back){
                if(win){
                    victory=new(k,stage,first?105:108,first?456:457,10000L+attempt,op.Id);
                    battles++;
                }else returns++;
                var active=new R.BorealTicket(victory!,win?null:op.Id);
                var prior=active with {Win=active.Win with {Instance=active.Win.Instance-1}};
                var result=win?new R.BorealEvidence(active,true,true,"DIRECTOR_RESULT_ID_QUEST_BATTLE_1",null,null,false):
                    new R.BorealEvidence(active,null,null,null,true,s.Actor.Area,false);
                ledger=active;
                void Reject(R.BorealEvidence? wrong,string reason="unconfirmed-battle"){
                    battle=wrong;
                    var refused=svc.BorealTalkVisit(op,k,stage,v,menu,choice,true);
                    RejectCredit(refused);Require(refused.Reason==reason,"wrong gate "+refused.Reason);
                    receiptRejects++;
                }
                Reject(null);Reject(result with {Cancelled=true});Reject(result with {Ticket=prior});
                ledger=null;Reject(result);
                foreach(var bad in new[]{active.Win with {Key=k with {Attempt=99}},active.Win with {Stage=0},
                    active.Win with {Battle=193},active.Win with {Area=1},active.Win with {Instance=0}}){
                    ledger=active with {Win=bad};Reject(result with {Ticket=ledger});
                }
                ledger=active;
                if(win){
                    Reject(result with {Entered=false});Reject(result with {Won=false});Reject(result with {Won=null});
                    Reject(result with {Director="DIRECTOR_RESULT_ID_QUEST_BATTLE_2"});Reject(result with {Returned=true});
                }else{
                    Reject(result with {Returned=false});Reject(result with {TargetArea=active.Win.Area});
                    Reject(result with {Ticket=active with {ReturnId="stale"}});Reject(result with {Won=true});
                    ledger=prior;Reject(result with {Ticket=prior},"missing-victory");
                    ledger=active with {Win=active.Win with {VictoryId="missing"}};
                    Reject(result with {Ticket=ledger},"missing-victory");
                }
                battle=result;ledger=active;
            }
            RejectCredit(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice));
            foreach(var bad in new[]{good with {Key=k with {Attempt=99}},good with {Stage=88},good with {Eligible=null},
                good with {Success=false},good with {Arrived=null},good with {Cancelled=true},good with {Scenes=[]},
                good with {Films=[888]},good with {AL=4},good with {Confirmed=false},good with {Flag=true},good with {Reward=false},good with {Completed=false}}){
                trace=bad;
                RejectCredit(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice,true));
            }
            trace=good with {Answer=4};RejectCredit(svc.BorealTalkVisit(Op(),k,stage,v,4,choice,true));
            trace=good with {Answer=0};RejectCredit(svc.BorealTalkVisit(Op(),k,stage,v,0,choice,true));
            trace=good with {Choice=path.Options.Length};RejectCredit(svc.BorealTalkVisit(Op(),k,stage,v,menu,path.Options.Length,true));
            trace=good;
            foreach(var bad in new[]{v with {Cancelled=true},v with {Target=s.Actor with {Slot=77}},
                v with {Target=s.Actor with {Level=0}},v with {Target=s.Actor with {Area=999}},
                v with {Cast=v.Cast with {Created=[1]}},v with {Cast=v.Cast with {Bound=[s.Actor]}}})
                RejectCredit(svc.BorealTalkVisit(Op(),k,stage,bad,menu,choice,true));
            Require(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
            var ok=svc.BorealTalkVisit(op,k,stage,v,menu,choice,true);
            Require(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                $"route {path.Id}/{stage} {ok.Reason}");
            if(end)paid++;
        }
        using(var svc=Open()){
            if(ledger is {} current){
                ledger=current with {Win=current.Win with {Instance=current.Win.Instance+1}};
                RejectCredit(svc.BorealTalkVisit(op,k,stage,v,menu,choice,true));
                receiptRejects++;
                ledger=current;
            }
            Require(svc.BorealTalkVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
            RejectCredit(svc.BorealTalkVisit(Op(),k,stage,v,menu,choice,true));
            var inv=svc.GetInventorySnapshot(Op());
            Require(inv.Gil==balance+(end?path.Gil:0),"gil");
            int Qty(InventorySnapshot bag,bool hq)=>bag.Slots.Where(x=>x.ItemId==12075 && x.Hq==hq).Sum(x=>x.Quantity);
            Require(Qty(inv,false)-Qty(baseline,false)==(end && first?1:0) && Qty(inv,true)==Qty(baseline,true),"fixed reward");
        }
    }
    Require(battles==1 && returns==1 && receiptRejects==31 && paid==1,"receipt coverage");
}
