// Same character as 67136. The route is a synthetic batch, not persisted intermediate stages.
void VerifyRescuePayment(Func<R> open,int attempt,int pick)
{
    void Require(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67137 {attempt}/{pick}: {why}");
    }
    var key=new R.RouteKey("offline","10",67137,attempt);
    var plan=Reimagined.Runs.BattleTransition.Find(67137)!;
    var win=new Reimagined.Runs.BattleTransition.Event(key,1,1013028,8,plan.Family,106,400,460,555,"ask","won",true,true,true,false,true,true,null,null);
    var keys=JsonSerializer.Deserialize<Dictionary<string,string[]>>(File.ReadAllText("lines.json"))!;
    var cast=new Reimagined.Runs.RaubahnDialogue.Cast(5889540,5855011,1013070,5852818,1013024,1011896,1008181,1010832,1012450,true);
    Reimagined.Runs.RaubahnDialogue.Receipt Arrive(int stage,string id,string previous,int scene,int[] films)
    {
        var p=Reimagined.Runs.SnowfieldReturn.Find(67137,stage)!;
        var e=new Reimagined.Runs.SnowfieldReturn.Visit(key,stage,5020000,p.Slot,p.Area,p.Marker,0,555,"won",id,true,true,true,true,false);
        return new(key,stage,555,"won",id,previous,scene,films,true,true,true,new Reimagined.Runs.SnowfieldReturn.Ledger(win,e,false,true,true),null);
    }
    Reimagined.Runs.RaubahnDialogue.Receipt[] route=[
        Arrive(2,"east","won",15,[801,802]),
        new(key,3,555,"won","report","east",16,[],true,true,null,null,
            new Reimagined.Runs.RaubahnDialogue.Talk(1013071,5855012,145,13,0,false,true,true,true,false,keys["16"],cast)),
        new(key,4,555,"won","orders","report",19,[],true,true,null,null,
            new Reimagined.Runs.RaubahnDialogue.Talk(1013031,5855113,145,16,0,false,true,true,true,false,keys["19"],null)),
        Arrive(5,"sands","orders",26,[803])
    ];
    int[] awards=[10982,11006,11030,11054,11078];
    Require(pick>=0 && pick<awards.Length,"choice");
    var path=new Reimagined.Runs.RaubahnDialogue.Snapshot(win,route.Take(3).ToArray(),route[3],true,true,false,true);
    // Check rule projections independently. Never replace the character's stored quest log.
    var rules=new QuestRules(book);
    var projected=new ClientQuestLog();
    projected.Active.Add(67137,new QuestProgress{Seq=1,Slot=0,AcceptJob=1});
    Require(BattleTransition.Apply(rules,projected,key,win,_=>win,true)?.Seq==2,"project battle");
    foreach(var step in route)
    {
        var json=JsonSerializer.Serialize(projected);
        projected=JsonSerializer.Deserialize<ClientQuestLog>(json)!;
        Require(projected.Active[67137].Seq==step.Stage,"round-trip stage");
        var proof=path with {History=route.Take(step.Stage-2).ToArray(),Current=step};
        var recovered=JsonSerializer.Deserialize<RaubahnDialogue.Snapshot>(JsonSerializer.Serialize(proof))!;
        var broken=recovered with {Current=recovered.Current with {PreviousId="wrong"}};
        Require(RaubahnDialogue.Apply(rules,projected,key,step.Stage,step.EventId,_=>broken,true)==null &&
                JsonSerializer.Serialize(projected)==json,"invalid history");
        Require(RaubahnDialogue.Apply(rules,projected,key,step.Stage,step.EventId,_=>recovered,true)?.Seq==
                (step.Stage==5?255:step.Stage+1),"round-trip receipt");
    }
    Require(!projected.Completed.Contains(67137),"rule projection paid early");
    var claim=new R.RaubahnClaim(key,555,"sands","claim",1013038,5853022,212,31,34,pick,awards[pick],
        true,true,true,true,true,false);
    var host=new R.RaubahnLedger(path,claim,true,true,true,true,true);
    InventorySnapshot start;
    using(var svc=open())
    {
        Require(svc.GetQuestSnapshot(Op()).Completed.Contains(67136),"previous quest");
        Require(!svc.QuestAccept(Op(),67137,1013038).Accepted,"wrong issuer");
        var accepted=svc.QuestAccept(Op(),67137,1013028);
        Require(accepted.Accepted && accepted.Entry?.Seq==1,"accept "+accepted.Reason);
        start=svc.GetInventorySnapshot(Op());
    }
    void Unchanged(R svc)
    {
        var now=svc.GetInventorySnapshot(Op());
        Require(now.Gil==start.Gil && now.Slots.SequenceEqual(start.Slots),"early payment");
        var log=svc.GetQuestSnapshot(Op());
        Require(log.Active.Single(x=>x.Quest==67137).Seq==1 && !log.Completed.Contains(67137),"premature progress");
    }
    var ticket=Op();
    using(var svc=open())
    {
        Unchanged(svc);
        Require(!svc.QuestComplete(Op(),67137,1013038,pick).Accepted,"premature completion");
        int rejections=0;
        void Reject(R.RaubahnLedger? bad,int? choice=null)
        {
            var no=svc.RaubahnSettlement(Op(),key,bad?.Claim.EventId??"claim",choice??pick,_=>bad,true);
            Require(!no.Accepted && no.Reward==null && !no.Cleared && no.Entry==null,$"false credit {rejections}");
            rejections++;
        }
        Reject(null);
        Reject(host,-1);Reject(host,5);Reject(host,(pick+1)%5);
        foreach(var bad in new[]{claim with {Hq=false},claim with {Hq=null},claim with {Item=1},
            claim with {Scene=33},claim with {Slot=13},claim with {Npc=1013028},claim with {LevelRow=5855012},
            claim with {Territory=145},claim with {InRange=null},claim with {Dispatched=false},
            claim with {Cancelled=true},claim with {RewardAccepted=false},claim with {Completed=null},
            claim with {Instance=556},claim with {EventId="report"},claim with {EventId="sands"},
            claim with {Previous="orders"},claim with {Key=key with {Attempt=attempt+1}}})Reject(host with {Claim=bad});
        foreach(var bad in new[]{host with {Unspent=false},host with {Ordered=null},host with {OfferVerified=false},
            host with {CurrentAttempt=null},host with {ClassEligible=false},
            host with {Path=path with {Victory=win with {Won=false}}},
            host with {Path=path with {Consumed=true}},
            host with {Path=path with {History=[]}},
            host with {Path=path with {History=[route[0],route[2],route[1]]}},
            host with {Path=path with {Current=route[3] with {Instance=557}}}})Reject(bad);
        Require(rejections==32,"refusal coverage");
        Require(svc.RaubahnSettlement(ticket,key,"claim",pick,_=>throw new InvalidDataException("disabled read")).Reason=="off","default enabled");
        Unchanged(svc);
    }
    using(var svc=open())
    {
        Unchanged(svc);
        var ok=svc.RaubahnSettlement(ticket,key,"claim",pick,_=>host,true);
        Require(ok.Accepted && ok.Cleared && ok.Reward?.Gil==1753 && ok.Reward.Exp>0 &&
            ok.Reward.Items.SequenceEqual([new QuestRewardItemDef(claim.Item,1)]) &&
            ok.Reward.Changed.Any(s=>s.ItemId==claim.Item && s.Hq),"payment "+ok.Reason);
    }
    using(var svc=open())
    {
        Require(svc.RaubahnSettlement(ticket,key,"claim",pick,_=>null,true).Accepted,"retry");
        try
        {
            svc.RaubahnSettlement(ticket,key,"claim",(pick+1)%5,_=>host,true);
            throw new InvalidDataException("67137 choice changed");
        }
        catch(RuleException ex) when(ex.Code=="operation-conflict"){}
        Require(!svc.RaubahnSettlement(Op(),key,"claim",pick,_=>host,true).Accepted,"duplicate");
        Require(!svc.QuestComplete(Op(),67137,1013038,pick).Accepted,"duplicate completion");
        var final=svc.GetQuestSnapshot(Op());
        Require(final.Completed.Contains(67137) && !final.Active.Any(x=>x.Quest==67137),"saved completion");
    }
    VerifySettlement(open,start,1753,awards,pick);
}
