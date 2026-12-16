// Adapted from contact-complete/Probe.cs for an already established synthetic character.
// Admission, victory, arrival and dialogue are supplied observations, not a live trial.
void VerifyTrial(Func<R> open,int attempt)
{
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67152 attempt {attempt}: {why}");
    }
    void Deny(QuestOutcome ack)=>Require(!ack.Accepted && ack.Reward==null && !ack.Cleared,"unexpected credit");
    void Hold(S.Ack ack)=>Require(!ack.Accepted && ack.Entry==null && ack.Checkpoint==null,"unexpected battle");
    var c=JsonSerializer.Deserialize<Case[]>(File.ReadAllBytes("contacts.json"),new JsonSerializerOptions(JsonSerializerDefaults.Web))!.Single();
    var leg=c.Legs.Single();
    Require(c.Quest==67152 && c.Prior==67151 && c.Next==67153 && c.LevelRequired==53 && c.Gil==5000 &&
        c.After==5 && c.Options.Length==0 && leg is {Stage:3,Cfc:86,Content:20031,Zone:432,Slot:10,Area:398,AreaSlot:20,
            Obj:{Zone:462,Level:5857159,EObj:2005447},Expected:not null},"case");
    var s=new M.Session("offline","10",c.Quest,attempt);
    var offer=new M.Offer(s,new(c.Start,c.StartLevel,c.StartZone,null),0,1,true,true,true,null,null,null,[]);
    var follow=new R.Following(s.Owner,s.Actor,c.Quest,c.Next,c.Issuer,c.IssuerLevel,c.IssuerArea,true,true,true);
    var take=Op();
    long balance;
    HashSet<int> prior;
    using(var svc=open())
    {
        var before=svc.GetQuestSnapshot(Op());
        prior=before.Completed.ToHashSet();
        Require(!before.Active.Any() && prior.Contains(c.Prior) && !prior.Contains(c.Quest) && !prior.Contains(c.Next),"prior");
        balance=svc.GetInventorySnapshot(Op()).Gil;
        Deny(svc.ContactOffer(Op(),s,offer));
        Deny(svc.ContactOffer(Op(),s,offer with {Issuer=offer.Issuer with {Npc=c.Start+1}},true));
        Deny(svc.ContactOffer(Op(),s,offer with {Accepted=false},true));
        Deny(svc.ContactOffer(Op(),s,offer with {Session=s with {Attempt=attempt+1}},true));
        var accepted=svc.ContactOffer(take,s,offer,true);
        Require(accepted.Accepted,"accept "+accepted.Reason);
        Deny(svc.AcceptFollowingContact(Op(),follow,true));
    }
    void At(R svc,int stage)
    {
        var log=svc.GetQuestSnapshot(Op());
        Require(log.Active.Single().Quest==c.Quest && log.Active.Single().Seq==stage &&
            prior.SetEquals(log.Completed) && svc.GetInventorySnapshot(Op()).Gil==balance,$"stage {stage}");
    }
    void Advance(M.Step step,params M.Step[] bad)
    {
        var action=Op();
        using(var svc=open())
        {
            At(svc,step.Stage);
            if(step.Stage==1)Require(svc.ContactOffer(take,s,offer,true).Accepted,"accept retry");
            Deny(svc.ContactPrologueStep(Op(),s,step));
            foreach(var v in bad.Concat(new[]{step with {Dispatched=null},step with {Succeeded=false},step with {Cancelled=true},
                     step with {Area=step.Area+1},step with {Slot=step.Slot+1},step with {Session=s with {Attempt=attempt+1}}}))
                Deny(svc.ContactPrologueStep(Op(),s,v,true));
            var ack=svc.ContactPrologueStep(action,s,step,true);
            Require(ack.Accepted,$"step {step.Stage} {ack.Reason}");
        }
        using(var svc=open())
        {
            Require(svc.ContactPrologueStep(action,s,step,true).Accepted,"prologue retry");
            Deny(svc.ContactPrologueStep(Op(),s,step,true));
            At(svc,step.Stage+1);
        }
    }
    var area=new M.Step(s,1,462,0,5020000,0,null,null,null,null,null,false,true,true,false,null,[],1);
    var range=new M.Step(s,2,462,2,5000000,5857247,6,20031,null,null,0,false,true,true,false,null,[]);
    Advance(area,range,area with {PlayerKind=2},area with {Level=5857232},area with {Flag=true});
    Advance(range,range with {Level=5857750},range with {Source=2005446},range with {AL=1},range with {Flag=null});

    var a=new S.Active(s.Owner,s.Actor,c.Quest,s.Attempt,1000+leg.Cfc);
    var t=new S.Ticket(a,leg.Stage,leg.Cfc,leg.Content,leg.Zone);
    var entry=new P.Entry(t,t,leg.Obj,true,true,true,true,leg.Zone);
    var display=new P.Display(s.Owner,s.Actor,s.Attempt,c.Quest,leg.Stage,leg.Expected!,true);
    var result=new S.Result(t,t,t,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",leg.Slot,true,true,false);
    var back=new S.Arrival(a,leg.Stage+1,leg.AreaSlot,1,5020000,leg.Area,1,false,true,leg.Zero?0:null);
    var victory=Op();
    var returned=Op();
    S.Win committed;
    using(var svc=open())
    {
        Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,entry,display,result,null));
        Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,entry with {Object=leg.Obj with {Level=leg.Obj.Level+1}},display,result,null,true));
        Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,entry,display,result with {Won=false},null,true));
        Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,entry,display,result with {Listener=leg.Slot+1},null,true));
        Hold(svc.ContactBattleWon(Op(),s with {Attempt=attempt+1},a,leg.Stage,entry,display,result,null,true));
        Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,entry,display with {Seen=false},result,null,true));
        Hold(svc.ContactBattleWon(Op(),s,a,leg.Stage,entry,display,result with {Reported=t with {Session=a with {Instance=a.Instance+1}}},null,true));
        At(svc,3);
        var won=svc.ContactBattleWon(victory,s,a,leg.Stage,entry,display,result,null,true);
        Require(won.Accepted && won.Checkpoint!=null,"battle "+won.Reason);
        committed=won.Checkpoint!;
    }
    using(var svc=open())
    {
        Require(svc.ContactBattleWon(victory,s,a,leg.Stage,entry,display,result,null,true).Checkpoint==committed,"victory retry");
        Hold(svc.StoryDutyReturned(Op(),a,committed with {ReceiptId="missing"},back,true));
        Hold(svc.StoryDutyReturned(Op(),a,committed,back with {Territory=leg.Zone},true));
        Hold(svc.StoryDutyReturned(Op(),a,committed,back with {Slot=leg.AreaSlot+1},true));
        At(svc,4);
        var arrived=svc.StoryDutyReturned(returned,a,committed,back,true);
        Require(arrived.Accepted,"return "+arrived.Reason);
    }
    var contact=new D.Talk(t,c.After,c.Npc,c.Level,c.Place,c.Contact,c.Scene,c.NeedsZero?0:null,0,false,true,true,true,false,null,c.Speaker,c.Guests);
    var claim=new R.ContactClaim(a,255,c.Receiver,c.Marker,c.ReceiverArea,c.EndSlot,c.EndScene,c.EndZero?0:null,true,true,true,true,-1);
    var talk=Op();
    var payment=Op();
    using(var svc=open())
    {
        Require(svc.StoryDutyReturned(returned,a,committed,back,true).Accepted,"arrival retry");
        Hold(svc.StoryDutyReturned(Op(),a,committed,back,true));
        At(svc,5);
        Deny(svc.StoryDutyTalk(Op(),a,contact with {Npc=c.Receiver},true));
        Require(svc.StoryDutyTalk(talk,a,contact,true).Accepted,"talk");
    }
    using(var svc=open())
    {
        Deny(svc.SettleContact(Op(),a,talk.Id,contact,claim with {Arrived=false},true));
        Deny(svc.SettleContact(Op(),a,returned.Id,contact,claim,true));
        At(svc,255);
        var settled=svc.SettleContact(payment,a,talk.Id,contact,claim,true);
        Require(settled.Cleared && settled.Reward?.Gil==c.Gil,"turn-in "+settled.Reason);
    }
    using(var svc=open())
    {
        Require(svc.SettleContact(payment,a,talk.Id,contact,claim,true).Accepted,"paid retry");
        Deny(svc.SettleContact(Op(),a,talk.Id,contact,claim,true));
        Deny(svc.AcceptFollowingContact(Op(),follow with {Accepted=false},true));
        var log=svc.GetQuestSnapshot(Op());
        Require(!log.Active.Any() && prior.Append(c.Quest).ToHashSet().SetEquals(log.Completed) &&
                svc.GetInventorySnapshot(Op()).Gil-balance==c.Gil,"saved settlement");
    }
}
// RECORDS
record Case(int Quest,int Prior,int LevelRequired,int Start,int StartLevel,int StartZone,Leg[] Legs,int After,
    int Npc,int Level,int Place,int Contact,int Scene,bool NeedsZero,int? Speaker,D.Guest[] Guests,
    int Receiver,int ReceiverArea,int Marker,int EndSlot,int EndScene,bool EndZero,long Gil,
    Option[] Options,int Next,int Issuer,int IssuerLevel,int IssuerArea);
record Option(int Slot,int ItemId,int Count,bool Hq);
record Leg(int Stage,int Cfc,int Content,int Zone,int Slot,int Area,int AreaSlot,bool Zero,P.Entrance Obj,
    P.Open? Expected,int[]? Candidate,int Todo,int[] Texts);
