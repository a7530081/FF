// Same synthetic character after 67182. Duty results and host receipts are supplied by the probe.
void VerifyTrial83(Func<R> open,int attempt)
{
    void KeyCheck(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67183 attempt {attempt}: {why}");
    }
    void KeyNo(QuestOutcome outcome)=>KeyCheck(!outcome.Accepted && outcome.Reward==null,"unexpected change");
    void KeyHold(S.Ack ack)=>KeyCheck(!ack.Accepted && ack.Entry==null,"unexpected duty credit");
    var travel=TravelCatalog.Load("data/original-client/travel");
    const string seals="data/original-client/proposals/flight-currents/seals.json";
    var wind=new CurrentFlight("config/travel/flight.json",seals,travel.WithNativeCurrentTerritories(seals,true),true);
    var spec=JsonSerializer.Deserialize<Journey>(File.ReadAllBytes("walk83.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
    var plan=R.WalkPlan.Key;
    int credit=0,next=0,gil=0,questions=0,actions=0;
    var visited=new List<int>();
    int wins=0,returns=0;
    KeyCheck(attempt is >=1 and <=30 && spec is {Quest:67183,Prior:67182,Following:67184,Cfc:88,Content:20033,
        Area:401,ReceiverArea:401,Zone:436,Wind:401,Required:9,Gil:5000,Stage:4,Slot:14,AreaSlot:20,ReceiverSlot:26,Item:0},"itinerary");
    int[] completed;
    var x=spec;
    KeyCheck(x.Minimum==57 && x.Before==21 && x.Movies.SequenceEqual([867,868,869,870]) &&
        x.Door is {Zone:401,Level:5861483,EObj:2005517} && x.Steps.Select(s=>s.Cast.Scene).SequenceEqual([3,6,11]) &&
        x.Steps.Last().Ask && x.Scene==27 && x.Npc==1014575 && x.Level==5932917,"key evidence");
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
        KeyCheck(!ch.AttunedAetherCurrentIds.Any(),"unearned field current");
        KeyCheck(wind.Progress(ch,397) is {Attuned:1},"67144 credit changed");
        KeyCheck(wind.Progress(ch,398) is {Attuned:1},"67153 credit changed");
        var w=wind.Progress(ch,x.Wind)!;
        KeyCheck(w.Required==x.Required && wind.AreaAllowsFlight(ch,x.Wind,false)==false,"requirements");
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
        KeyNo(svc.BeginWalk(Op(),plan,id,o));
        foreach(var bad in Bad(e))KeyNo(svc.BeginWalk(Op(),plan,id,o with {Event=bad},true));
        KeyNo(svc.BeginWalk(Op(),plan,id,o with {Offered=false},true));
        KeyNo(svc.BeginWalk(Op(),plan,id,o with {Eligible=null},true));
        KeyNo(svc.BeginWalk(Op(),plan,id,o with {Accepted=false},true));
        var take=Op();
        var reply=svc.BeginWalk(take,plan,id,o,true);
        KeyCheck(reply.Accepted && reply.Entry?.Seq==1,"accept "+id.Quest+" "+reply.Reason);
        KeyCheck(svc.BeginWalk(take,plan,id,o,true).Accepted,"accept retry");
        KeyNo(svc.BeginWalk(Op(),plan,id,o,true));
    }
    long balance;
    using(var svc=OpenWalk())
    {
        var history=svc.GetQuestSnapshot(Op());
        KeyCheck(!history.Active.Any() && history.Completed.Contains(x.Prior) && !history.Completed.Contains(k.Quest),"prior");
        completed=history.Completed.Order().ToArray();
        KeyCheck(Current(svc)==0,"preexisting");
        balance=svc.GetInventorySnapshot(Op()).Gil;
        gate=new(follow,0,null,null,null);
        KeyNo(svc.BeginWalk(Op(),plan,follow,new(Visit(follow,x.Follow),0,true,true,true),true));
        gate=new(k,0,null,null,null);
        Accept(svc,k,x.Start);
        visited.Add(1);
    }
    for(int stage=1;stage<x.Stage;stage++)
    {
        using var svc=OpenWalk();
        var e=Visit(k,x.Steps[stage-1]);
        KeyNo(svc.AdvanceWalk(Op(),plan,k,stage,e,true));
        gate=new(k,stage,null,null,null);
        KeyNo(svc.AdvanceWalk(Op(),plan,k,stage,e));
        foreach(var bad in Bad(e))KeyNo(svc.AdvanceWalk(Op(),plan,k,stage,bad,true));
        KeyNo(svc.AdvanceWalk(Op(),plan,k,stage,Visit(k,x.Steps[stage%x.Steps.Length]),true));
        var op=Op();
        var step=svc.AdvanceWalk(op,plan,k,stage,e,true);
        KeyCheck(step.Accepted && step.Entry?.Seq==stage+1,"step "+stage+" "+step.Reason);
        KeyCheck(svc.AdvanceWalk(op,plan,k,stage,e,true).Accepted,"retry");
        KeyNo(svc.AdvanceWalk(Op(),plan,k,stage,e,true));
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
        KeyHold(svc.WalkWon(Op(),plan,k,entry,display,verdict,enabled:true));
        gate=new(k,x.Stage,t,null,null);
        KeyHold(svc.WalkWon(Op(),plan,k,entry,display,verdict));
        KeyHold(svc.WalkWon(Op(),plan,k,entry with {Object=x.Door with {Level=2818119}},display,verdict,enabled:true));
        KeyHold(svc.WalkWon(Op(),plan,k,entry with {Entered=t with {Session=a with {Instance=503}}},display,verdict,enabled:true));
        KeyHold(svc.WalkWon(Op(),plan,k,entry,display with {Seen=null},verdict,enabled:true));
        KeyHold(svc.WalkWon(Op(),plan,k,entry,display,verdict with {Won=false},enabled:true));
        KeyHold(svc.WalkWon(Op(),plan,k,entry,display,verdict with {Listener=x.AreaSlot},enabled:true));
        var winOp=Op();
        var accepted=svc.WalkWon(winOp,plan,k,entry,display,verdict,enabled:true);
        KeyCheck(svc.WalkWon(winOp,plan,k,entry,display,verdict,enabled:true).Checkpoint==accepted.Checkpoint,"win retry");
        KeyCheck(accepted.Accepted && accepted.Entry?.Seq==x.Stage+1 && accepted.Checkpoint!=null,"win "+accepted.Reason);
        win=accepted.Checkpoint!;wins++;
        visited.Add(x.Stage+1);
    }
    var arrival=new S.Arrival(a,x.Stage+1,x.AreaSlot,1,5020000,x.Area,1,false,true,0);
    var back=new R.DirectBack(win,arrival,x.Before,x.Movies,true);
    var returned=Op();
    using(var svc=OpenWalk())
    {
        KeyHold(svc.WalkBack(Op(),plan,k,back,true));
        gate=new(k,x.Stage+1,t,win,null);
        KeyHold(svc.WalkBack(Op(),plan,k,back));
        foreach(var bad in new[]{back with {Movies=x.Movies[1..]},back with {BeforeScene=x.Scene},back with {MovieEnded=false},
            back with {Victory=win with {ReceiptId="other"}},back with {Arrival=arrival with {Territory=x.Zone}},
            back with {Arrival=arrival with {Kind=2}}})
            KeyHold(svc.WalkBack(Op(),plan,k,bad,true));
        var ack=svc.WalkBack(returned,plan,k,back,true);
        KeyCheck(ack.Accepted && ack.Entry?.Seq==255,"back "+ack.Reason);returns++;
        KeyCheck(svc.WalkBack(returned,plan,k,back,true).Accepted,"return retry");
        visited.Add(255);
    }
    var proof=new T.Proof(t,255,x.ReceiverSlot,x.Npc,x.ReceiverArea,x.Level,x.Scene,0,true,true,true,true,-1);
    var visit=Visit(k,x.End);
    var payment=Op();
    R.WalkTrade? trade=null;
    using(var svc=OpenWalk())
    {
        KeyNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,trade,true));
        gate=new(k,255,t,win,returned.Id);
        KeyNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,trade));
        KeyNo(svc.FinishWalk(Op(),plan,k,back,"wrong",visit,proof,trade,true));
        KeyNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof with {RewardAccepted=false},trade,true));
        foreach(var bad in Bad(visit))KeyNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,bad,proof,trade,true));
        KeyCheck(svc.GetInventorySnapshot(Op()).Gil==balance && Current(svc)==0,"early payment");
        var ack=svc.FinishWalk(payment,plan,k,back,returned.Id,visit,proof,trade,true);
        KeyCheck(ack.Cleared && ack.Reward?.Gil==x.Gil,"payment "+ack.Reason);
    }
    using(var svc=OpenWalk())
    {
        KeyCheck(svc.FinishWalk(payment,plan,k,back,returned.Id,visit,proof,trade,true).Accepted,"pay retry");
        KeyNo(svc.FinishWalk(Op(),plan,k,back,returned.Id,visit,proof,trade,true));
        gil=checked((int)(svc.GetInventorySnapshot(Op()).Gil-balance));
        credit=Current(svc);
        var done=svc.GetQuestSnapshot(Op());
        KeyCheck(!done.Active.Any() && done.Completed.Contains(k.Quest) && gil==x.Gil,"paid once");
        KeyCheck(done.Completed.Order().SequenceEqual(completed.Append(k.Quest).Order()),"history changed");
        gate=new(follow,0,null,null,null);
        Accept(svc,follow,x.Follow);
        next=svc.GetQuestSnapshot(Op()).Active.Single().Quest;
        KeyCheck(next==x.Following,"next");
    }
    using(var svc=OpenWalk())
    {
        var saved=svc.GetQuestSnapshot(Op());
        KeyCheck(saved.Active.Single().Quest==67184 && saved.Active.Single().Seq==1 &&
            saved.Completed.Order().SequenceEqual(completed.Append(k.Quest).Order()),"saved handoff");
        KeyCheck(Current(svc)==1 && svc.GetInventorySnapshot(Op()).Gil==balance+5000,"saved payout");
    }
    KeyCheck(wins==1 && returns==1 && credit==1 && next==67184 &&
        actions==0 && questions==1 && visited.SequenceEqual([1,2,3,4,5,255]),"coverage");
}
