// Same synthetic character after 67152. Duty results and host receipts are supplied by the probe.
void VerifyPeak(Func<R> open,int attempt)
{
    void PeakCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67153 attempt {attempt}: {why}");
    }
    void PeakNo(QuestOutcome outcome)=>PeakCheck(!outcome.Accepted && outcome.Reward==null,"unexpected change");
    void PeakHold(S.Ack ack)=>PeakCheck(!ack.Accepted && ack.Entry==null,"unexpected duty credit");
    var travel=TravelCatalog.Load("data/original-client/travel");
    const string seals="data/original-client/proposals/flight-currents/seals.json";
    var wind=new CurrentFlight("config/travel/flight.json",seals,travel.WithNativeCurrentTerritories(seals,true),true);
    var spec=JsonSerializer.Deserialize<Journey>(File.ReadAllBytes("walk.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
    var plan=R.WalkPlan.Peak;
    int credit=0,next=0,gil=0,tradeGuards=0,questions=0,actions=0;
    var visited=new List<int>();
    int wins=0,returns=0;
    PeakCheck(attempt is >=1 and <=30 && spec is {Quest:67153,Prior:67152,Following:67154,Cfc:37,Content:37,
        Area:400,ReceiverArea:400,Zone:1064,Wind:398,Required:9,Gil:5000,Stage:3},"itinerary");
    int[] completed;
    var x=spec;
    var k=new R.RouteKey("offline","10",x.Quest,attempt);
    var follow=k with {Attempt=attempt+1,Quest=x.Following};
    R.RouteLedger? gate=new(k,0,null,null,null);
    R OpenWalk()
    {
        var service=open();
        service.AttachRouteLedger((o,u,q)=>o==k.Owner && u==k.Actor && gate?.Key.Quest==q?gate:null);
        return service;
    }
    int Current(R svc)
    {
        var ch=svc.ListCharacters("offline").Single();
        PeakCheck(!ch.AttunedAetherCurrentIds.Any(),"unearned field current");
        PeakCheck(wind.Progress(ch,397) is {Attuned:1},"67144 credit changed");
        PeakCheck(wind.Progress(ch,400) is {Attuned:0},"unexpected return-area credit");
        var w=wind.Progress(ch,x.Wind)!;
        PeakCheck(w.Required==x.Required && wind.AreaAllowsFlight(ch,x.Wind,false)==false,"requirements");
        return w.Attuned;
    }
    R.WalkVisit Visit(R.RouteKey id,R.WalkSpot at)=>new(new(id,at.Target,at.Cast,0,true,true,true,false),
        at.Markers,at.Hidden,at.HasGate?0:null,at.HasGate?false:null,at.Action,at.Action==null?null:true,at.Ask?true:null,at.Prompt);
    IEnumerable<R.WalkVisit> Bad(R.WalkVisit at)
    {
        var v=at.Visit;
        var person=v.Target;
        var cast=v.Cast;
        foreach(var wrong in new[]{v with {Key=v.Key with {Attempt=77}},v with {Arrived=false},
            v with {Dispatched=null},v with {Cancelled=true},v with {Finished=null},v with {SeqZero=null},
            v with {Target=person with {Npc=x.Door.EObj}},v with {Target=person with {Area=x.Zone}},
            v with {Target=person with {Level=x.Door.Level}},v with {Target=person with {Slot=99}},
            v with {Cast=cast with {Scene=-1}},v with {Cast=cast with {Bound=cast.Bound.Length>0?[]:[person]}},
            v with {Cast=cast with {Movies=[0]}},v with {Cast=cast with {Created=[-1]}}})
            yield return at with {Visit=wrong};
        if(cast.Bound.Length>1)yield return at with {Visit=v with {Cast=cast with {Bound=cast.Bound.Reverse().ToArray()}}};
        if(at.Markers.Length>1)yield return at with {Markers=at.Markers.Reverse().ToArray()};
        if(at.Hidden.Length>0)yield return at with {Hidden=[]};
        yield return at with {Flag=true};
        yield return at with {AL=1};
        if(at.Yes!=null)
        {
            questions++;
            yield return at with {Yes=false};
            yield return at with {Yes=null};
        }
        if(at.Action!=null)
        {
            actions++;
            yield return at with {Action=at.Action+1};
            yield return at with {ActionSucceeded=false};
            yield return at with {ActionSucceeded=null};
        }
        if(at.Prompt!=null)yield return at with {Prompt=null};
    }
    void Accept(R svc,R.RouteKey id,R.WalkSpot spot)
    {
        var e=Visit(id,spot);
        var o=new R.WalkOffer(e,0,true,true,true);
        PeakNo(svc.BeginWalk(Op(),plan,id,o));
        foreach(var bad in Bad(e))PeakNo(svc.BeginWalk(Op(),plan,id,o with {Event=bad},true));
        PeakNo(svc.BeginWalk(Op(),plan,id,o with {Offered=false},true));
        PeakNo(svc.BeginWalk(Op(),plan,id,o with {Eligible=null},true));
        PeakNo(svc.BeginWalk(Op(),plan,id,o with {Accepted=false},true));
        var take=Op();
        var reply=svc.BeginWalk(take,plan,id,o,true);
        PeakCheck(reply.Accepted && reply.Entry?.Seq==1,"accept "+id.Quest+" "+reply.Reason);
        PeakCheck(svc.BeginWalk(take,plan,id,o,true).Accepted,"accept retry");
        PeakNo(svc.BeginWalk(Op(),plan,id,o,true));
    }
    long balance;
    using(var svc=OpenWalk())
    {
        var history=svc.GetQuestSnapshot(Op());
        PeakCheck(!history.Active.Any() && history.Completed.Contains(x.Prior) && !history.Completed.Contains(k.Quest),"prior");
        completed=history.Completed.Order().ToArray();
        PeakCheck(Current(svc)==0,"preexisting");
        balance=svc.GetInventorySnapshot(Op()).Gil;
        gate=new(follow,0,null,null,null);
        PeakNo(svc.BeginWalk(Op(),plan,follow,new(Visit(follow,x.Follow),0,true,true,true),true));
        gate=new(k,0,null,null,null);
        Accept(svc,k,x.Start);
        visited.Add(1);
    }
    for(int stage=1;stage<x.Stage;stage++)
    {
        using var svc=OpenWalk();
        var e=Visit(k,x.Steps[stage-1]);
        PeakNo(svc.AdvanceWalk(Op(),plan,k,stage,e,true));
        gate=new(k,stage,null,null,null);
        PeakNo(svc.AdvanceWalk(Op(),plan,k,stage,e));
        foreach(var bad in Bad(e))PeakNo(svc.AdvanceWalk(Op(),plan,k,stage,bad,true));
        PeakNo(svc.AdvanceWalk(Op(),plan,k,stage,Visit(k,x.Steps[stage%x.Steps.Length]),true));
        var op=Op();
        var step=svc.AdvanceWalk(op,plan,k,stage,e,true);
        PeakCheck(step.Accepted && step.Entry?.Seq==stage+1,"step "+stage+" "+step.Reason);
        PeakCheck(svc.AdvanceWalk(op,plan,k,stage,e,true).Accepted,"retry");
        PeakNo(svc.AdvanceWalk(Op(),plan,k,stage,e,true));
        visited.Add(stage+1);
    }
    var a=new S.Active(k.Owner,k.Actor,k.Quest,k.Attempt,501);
    var t=new S.Ticket(a,x.Stage,x.Cfc,x.Content,x.Zone);
    var entry=new P.Entry(t,t,x.Door,true,true,true,true,x.Zone);
    var display=new P.Display(k.Owner,k.Actor,k.Attempt,k.Quest,x.Stage,x.Steps.Last().Prompt!,true);
    var verdict=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",x.Slot,true,true,false);
    S.Win win;
    using(var svc=OpenWalk())
    {
        PeakHold(svc.WalkWon(Op(),plan,k,entry,display,verdict,enabled:true));
        gate=new(k,x.Stage,t,null,null);
        PeakHold(svc.WalkWon(Op(),plan,k,entry,display,verdict));
        PeakHold(svc.WalkWon(Op(),plan,k,entry with {Object=x.Door with {Guide=1900665}},display,verdict,enabled:true));
        PeakHold(svc.WalkWon(Op(),plan,k,entry with {Entered=t with {Session=a with {Instance=503}}},display,verdict,enabled:true));
        PeakHold(svc.WalkWon(Op(),plan,k,entry,display with {Seen=null},verdict,enabled:true));
        PeakHold(svc.WalkWon(Op(),plan,k,entry,display,verdict with {Won=false},enabled:true));
        PeakHold(svc.WalkWon(Op(),plan,k,entry,display,verdict with {Listener=x.AreaSlot},enabled:true));
        var accepted=svc.WalkWon(Op(),plan,k,entry,display,verdict,enabled:true);
        PeakCheck(accepted.Accepted && accepted.Entry?.Seq==x.Stage+1 && accepted.Checkpoint!=null,"win "+accepted.Reason);
        win=accepted.Checkpoint!;wins++;
        visited.Add(x.Stage+1);
    }
    var arrival=new S.Arrival(a,x.Stage+1,x.AreaSlot,1,5020000,x.Area,1,false,true,0);
    var back=new R.DirectBack(win,arrival,x.Before,x.Movies,true);
    var returned=Op();
    using(var svc=OpenWalk())
    {
        PeakHold(svc.WalkBack(Op(),plan,k,back,true));
        gate=new(k,x.Stage+1,t,win,null);
        PeakHold(svc.WalkBack(Op(),plan,k,back));
        foreach(var bad in new[]{back with {Movies=x.Movies[1..]},back with {BeforeScene=x.Scene},back with {MovieEnded=false},
            back with {Victory=win with {ReceiptId="other"}},back with {Arrival=arrival with {Territory=x.Zone}},
            back with {Arrival=arrival with {Kind=2}}})
            PeakHold(svc.WalkBack(Op(),plan,k,bad,true));
        var ack=svc.WalkBack(returned,plan,k,back,true);
        PeakCheck(ack.Accepted && ack.Entry?.Seq==255,"back "+ack.Reason);returns++;
        visited.Add(255);
    }
    var proof=new T.Proof(t,255,x.ReceiverSlot,x.Npc,x.ReceiverArea,x.Level,x.Scene,0,true,true,true,true,-1);
    var visit=Visit(k,x.End);
    var payment=Op();
    R.WalkTrade? trade=x.Item==0?null:new(t,visit.Visit.Target,x.Trade,x.Item,1,1,true,true,1,false);
    using(var svc=OpenWalk())
    {
        PeakNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,trade,true));
        gate=new(k,255,t,win,returned.Id);
        PeakNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,trade));
        PeakNo(svc.FinishWalk(Op(),plan,k,back,"wrong",visit,proof,trade,true));
        PeakNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof with {RewardAccepted=false},trade,true));
        foreach(var bad in Bad(visit))PeakNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,bad,proof,trade,true));
        if(trade!=null)
            foreach(var bad in new R.WalkTrade?[]{null,trade with {BH=0},trade with {Item=x.Item+1},trade with {Count=2},
                trade with {Result=0},trade with {Result=null},trade with {Cancelled=true},trade with {EventMode=false},
                trade with {Dispatched=null},trade with {Ticket=t with {Session=a with {Instance=502}}},
                trade with {Target=x.Start.Target},trade with {Scene=x.Scene}})
            {
                PeakNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,bad,true));tradeGuards++;
            }
        PeakCheck(svc.GetInventorySnapshot(Op()).Gil==balance && Current(svc)==0,"early payment");
        var ack=svc.FinishWalk(payment,plan,k,back,returned.Id,visit,proof,trade,true);
        PeakCheck(ack.Cleared && ack.Reward?.Gil==x.Gil,"payment "+ack.Reason);
    }
    using(var svc=OpenWalk())
    {
        PeakCheck(svc.FinishWalk(payment,plan,k,back,returned.Id,visit,proof,trade,true).Accepted,"pay retry");
        PeakNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,trade,true));
        gil=checked((int)(svc.GetInventorySnapshot(Op()).Gil-balance));
        credit=Current(svc);
        var done=svc.GetQuestSnapshot(Op());
        PeakCheck(!done.Active.Any() && done.Completed.Contains(k.Quest) && gil==x.Gil,"paid once");
        PeakCheck(done.Completed.Order().SequenceEqual(completed.Append(k.Quest).Order()),"history changed");
        gate=new(follow,0,null,null,null);
        Accept(svc,follow,x.Follow);
        next=svc.GetQuestSnapshot(Op()).Active.Single().Quest;
        PeakCheck(next==x.Following,"next");
    }
    using(var svc=OpenWalk())
    {
        var saved=svc.GetQuestSnapshot(Op());
        PeakCheck(saved.Active.Single().Quest==67154 && saved.Active.Single().Seq==1 &&
            saved.Completed.Order().SequenceEqual(completed.Append(k.Quest).Order()),"saved handoff");
        PeakCheck(Current(svc)==1 && svc.GetInventorySnapshot(Op()).Gil==balance+5000,"saved payout");
    }
    PeakCheck(wins==1 && returns==1 && credit==1 && next==67154 && tradeGuards==0 &&
        actions==1 && questions==0 && visited.SequenceEqual([1,2,3,4,255]),"coverage");
}
// RECORDS
record Journey(int Quest,int Prior,int Minimum,int Following,int Stage,int Cfc,int Content,int Zone,int Slot,int Area,int AreaSlot,
    int Before,int[] Movies,int Npc,int Level,int ReceiverArea,int ReceiverSlot,int Scene,int Gil,int Wind,int Required,
    int Trade,int Item,P.Entrance Door,R.WalkSpot Start,R.WalkSpot[] Steps,R.WalkSpot End,R.WalkSpot Follow);
