internal sealed partial class FieldObjectives
{
    private const string Owner="offline", Actor="field-check", Peer="other";
    private int id, option, zone, index;
    private long tick;
    private Vector3? feet;
    private RunService runs=null!;
    private FieldWorlds fields=null!;
    private QuestHost host=null!, peer=null!;
    private string path="";
    private readonly List<string> hostErrors=[];
    private readonly List<(string Character,string Key,FieldKillView Kill)> kills=[];
    private bool Thorough=>index==0;
    private Career Career(string actor=Actor)=>runs.GetCharacter(Owner,actor).Career;
    private string Fingerprint(string actor=Actor)=>JsonSerializer.Serialize(Career(actor));
    private Operation? payment;
    private Operation Op(string kind)
    {
        var operation=new Operation($"{kind}-{++serial}",Owner,Actor);
        if (kind is "supply-report" or "quest-complete") payment=operation;
        return operation;
    }
    private QuestSnapshot Snapshot(string actor=Actor)=>runs.GetQuestSnapshot(Op("sync") with {CharacterId=actor});
    private QuestEntry Current()=>Snapshot().Active.Single(e=>e.Quest==id);
    private void Open()
    {
        runs=new RunService(jobs,path,CombatCapabilities.Supports,saveMode:SaveMode.Deferred){ QuestLockInterim=false };
        runs.AttachItems(items,starter);
        runs.AttachQuests(book);
        var travel=new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"),Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(mirror,"absent-legacy-navigation"),kit.FieldRoutes,FieldFlight.Load(Path.Combine(root,"config/travel/flight.json")));
        fields=new FieldWorlds(maps,runs,jobs,travel,kit.Equipment,kit.FieldRoutes,
            z=>z==397?FieldWorlds.ReviewedSupplyDataset(root):null);
        fields.KillListener=(owner,c,key,kill)=>{
            if (owner!=Owner || c!=Actor) hostErrors.Add("Unexpected death owner");
            kills.Add((c,key,kill));
        };
        QuestHost Host(string actor)=>new(runs,kind=>Op(kind) with {CharacterId=actor},
            line=>{ if (line.Contains("failed",StringComparison.OrdinalIgnoreCase)) hostErrors.Add(line); },
            desired=>fields.SetQuestSpawns(actor,desired,originalClientEventEnemies:true))
        {
            StationEventEnemies=index%2==0, ExpansionPatrol=index%2==1,
            CurrentTerritory=()=>zone, FieldPosition=()=>feet,
            ExpansionGate=(q,op,m)=>!expansion.Contains(q) || expansion.Allow(q,op,m,zone,feet,()=>Snapshot(actor)),
            ExpansionEmote=(code,target)=>expansion.EmoteTarget(code,target,zone,feet,()=>Snapshot(actor))
        };
        host=Host(Actor);
        peer=Host(Peer);
    }
    private void Leave()
    {
        if (fields.Present(Actor)) fields.Leave(Actor,"objective-test",tick);
        Check(fields.QuestSpawnIssues.Count==0 && hostErrors.Count==0,
            "Field/host errors "+string.Join(" | ",hostErrors.Concat(fields.QuestSpawnIssues)));
    }
    private void Reload()
    {
        Leave();
        runs.Flush();
        string before=Fingerprint(), other=Fingerprint(Peer);
        runs.Dispose();
        Open();
        Check(Fingerprint()==before && Fingerprint(Peer)==other,"Character state changed on reload");
        host.RefreshSpawns();
        reloads++;
    }
    private void At(Site site)
    {
        zone=site.Territory;
        feet=site.Point;
    }
    private JsonObject Message(int quest,Site site,int choice=0)
    {
        var m=new JsonObject {
            ["type"]="quest-op",["ctx"]=(long)++serial,["op"]=site.Op=="interact-eobj"?"interact":site.Op,
            ["questId"]=quest,["seq"]=site.Seq,["npc"]=site.Npc,["instance"]=site.Instance,
            ["scene"]=site.Scenes?.LastOrDefault()??0,["scenes"]=JsonSerializer.SerializeToNode(site.Scenes),["result"]=1
        };
        if (site.Eobj!=0) m["eobj"]=site.Eobj;
        if (site.Op=="complete") m["choice"]=choice;
        if (site.Op=="hand-over" || quest==Supply && site.Op=="complete")
        {
            int item=quest==Supply?2001572:2001573, n=quest==Supply?3:1;
            m["raw"]=new JsonArray(1,item,n,0);
            m["items"]=new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=n});
        }
        return m;
    }
    private static JsonObject Send(QuestHost receiver,JsonObject m)=>
        JsonSerializer.SerializeToNode(receiver.Handle(JsonNode.Parse(m.ToJsonString())!.AsObject()))!.AsObject();
    private JsonObject Accept(JsonObject m,QuestHost? receiver=null)
    {
        var answer=Send(receiver??host,m);
        Check((bool?)answer["accepted"]==true,$"Expected {m["questId"]} {m["op"]} seq={m["seq"]}: {answer["reason"]}");
        return answer;
    }
    private JsonObject Play(int q,Site site,QuestHost? receiver=null)
    {
        At(site);
        return Accept(Message(q,site),receiver);
    }
    private void Reject(string why,JsonObject m,string? reason=null)
    {
        string before=Fingerprint();
        var reply=Send(host,m);
        Check((bool?)reply["accepted"]==false && reply["reward"]==null &&
            (reason==null || (string?)reply["reason"]==reason) && Fingerprint()==before,
            $"Unexpected acceptance or mutation ({why}): {reply}");
        refusals++;
    }
    private void Bad(Site site,string key,JsonNode? value)
    {
        var m=Message(id,site,option);
        if(value==null) m.Remove(key); else m[key]=value;
        Reject($"{site.Op}.{key}",m);
    }
    private void Guards(Site site)
    {
        At(site);
        var m=Message(id,site,option);
        zone=site.Territory==397?401:397;
        Reject("wrong territory",m);
        zone=site.Territory;
        foreach (var p in new Vector3?[]{null,site.Point+Vector3.UnitX*6.1f,site.Point+Vector3.UnitY*6.1f,
                                         new Vector3(float.NaN,0,0)})
        {
            feet=p;
            Reject("bad position",m);
        }
        At(site);
        string before=Fingerprint();
        var unguarded=new QuestHost(runs,Op,_=>{}){CurrentTerritory=()=>zone,FieldPosition=()=>feet,ExpansionPatrol=true};
        var noGate=Send(unguarded,m);
        Check((bool?)noGate["accepted"]==false && (string?)noGate["reason"]=="missing-expansion-gate" &&
              Fingerprint()==before,"Missing server scene filter was accepted");
        foreach(string flag in Common.Concat(id==Supply?Trade:PatrolFlags))
        {
            Set(flag,null);
            try { Reject("disabled at runtime "+flag,m); }
            finally { Set(flag,"1"); }
        }
        Bad(site,"npc",site.Npc+1);
        Bad(site,"instance",site.Instance+1);
        Bad(site,"seq",site.Seq+1);
        Bad(site,"scene",site.Scenes![^1]+1);
        Bad(site,"scenes",new JsonArray());
        Bad(site,"scenes",new JsonArray(999));
        Bad(site,"result",0);
        Bad(site,"cancelled",true);
        Bad(site,"token",123);
        Bad(site,"cfcId",4);
        Bad(site,"emote",30);
        Bad(site,"op","talk-skipped");
        if(site.Eobj!=0)
        {
            Bad(site,"op","talk");
            Bad(site,"eobj",null);
            Bad(site,"eobj",site.Eobj==2005411?2005409:site.Eobj+1);
            Bad(site,"raw",new JsonArray(1,2001572,3,0));
        }
        if(site.Op=="complete")
        {
            Bad(site,"choice",-1);
            Bad(site,"choice",null);
            Bad(site,"choice",4);
            Bad(site,"choice",999999);
            if (id==Supply)
            {
                Bad(site,"op","hand-over");
                Bad(site,"scenes",new JsonArray(6));
                Bad(site,"scenes",new JsonArray(6,5));
                foreach(string extra in new[]{"slot","slots","inventory","container","eventItem","quantity"})
                    Bad(site,extra,1);
                Bad(site,"raw",null);
                Bad(site,"items",null);
                Bad(site,"items",new JsonArray());
                foreach(var (item,n) in new[]{(2001573,3),(2001572,1),(2001572,2),(2001572,4),(2001572,0)})
                {
                    Bad(site,"raw",new JsonArray(1,item,n,0));
                    Bad(site,"items",new JsonArray(new JsonObject{["eventItemId"]=item,["count"]=n}));
                }
                Bad(site,"raw",new JsonArray(0,2001572,3,0));
                Bad(site,"raw",new JsonArray(1,2001572,3,1));
                Bad(site,"items",new JsonArray(new JsonObject{["eventItemId"]=2001572,["count"]=3},
                    new JsonObject{["eventItemId"]=2001572,["count"]=3}));
            }
        }
    }
    private void Prerequisite(string actor,QuestHost receiver)
    {
        int fixture=id==Supply?67120:67126;
        Operation Make()=>Op("fixture") with {CharacterId=actor};
        Check(runs.QuestAccept(Make(),fixture,11).Accepted && runs.QuestComplete(Make(),fixture,12,-1).Accepted,
            "Fixture prerequisite");
        if(id==Patrol)
        {
            foreach(var s in plans[67127]) Play(67127,s,receiver);
            Check(Snapshot(actor).Completed.Contains(67127),"67127 did not complete");
        }
    }
    private void Begin()
    {
        var offer=plans[id][0];
        var talk=plans[id][1];
        At(offer);
        runs.CreateCharacter(Op("create"),"THM");
        runs.CreateCharacter(Op("peer") with {CharacterId=Peer},"THM");
        long xp=Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext);
        runs.GrantCareerExperience(Op("level"),"THM",xp);
        runs.GrantCareerExperience(Op("peer-level") with {CharacterId=Peer},"THM",xp);
        Check(Snapshot().Level==50 && Snapshot(Peer).Level==50,"Level fixture");
        Reject("missing prerequisite",Message(id,offer));
        if(Thorough)
        {
            foreach(string actor in new[]{Peer,Actor})
            {
                var m=new JsonObject {["type"]="quest-grant",["quests"]=new JsonArray(id-1,id)};
                var before=Fingerprint(actor);
                var reply=Send(actor==Peer?peer:host,m);
                Check((string?)reply["type"]=="quest-state" && Fingerprint(actor)==before,"Protected grant "+actor);
            }
            // Keep the other character genuinely active at exactly the same objective.
            Prerequisite(Peer,peer);
            Play(id,offer,peer);
            Play(id,talk,peer);
            Check(Snapshot(Peer).Active.Single(e=>e.Quest==id).Seq==2,"Peer fixture");
        }
        Prerequisite(Actor,host);
        runs.GrantEquipment(Op("weapon"),"starter.thm.staff");
        runs.Equip(Op("equip"),kit.Equipment["starter.thm.staff"]);
        runs.SetAutoBattle(Op("auto"),true);
        runs.SetFieldCompanions(Op("party"),true);
        if(Thorough)
        {
            var fake=new ClientQuestLog();
            var state=new QuestProgress{ Seq=255 };
            fake.Active[id]=state;
            if(id==Supply) state.Counters["UI8BH"]=3;
            var rules=new QuestRules(book);
            var definition=book.Find(id)!;
            // These invalid objects exercise report validation in memory only, never in either career.
            foreach(var malformed in new ExpansionFieldProof?[]{
                null,new(0,0,[]),new(7,15,[]),new(3,15,[]),new(7,3,[]),new(7,15,["bad","id"]),
                new(0,0,["bad","item","list"]),new(0,0,Enumerable.Repeat(Guid.Empty.ToString("N"),3).ToArray()),
                new(7,15,Enumerable.Repeat(Guid.Empty.ToString("N"),4).ToArray())})
            {
                state.FieldProof=malformed;
                Check(rules.CompleteBlock(fake,definition,definition.ReceiverNpc)=="expansion-field-proof-required",
                    "Unproven seq 255 admitted");
            }
            Guards(offer);
        }
        Play(id,offer);
        Check(Current().Seq==1,"Offer did not open first phase");
        Reject("duplicate accept",Message(id,offer));
        if(Thorough) Guards(talk);
        Play(id,talk);
        Check(Current().Seq==2,"Talk did not open field phase");
        Reject("duplicate talk",Message(id,talk));
        if(Thorough)
        {
            At(plans[id][^1]);
            Reject("premature report",Message(id,plans[id][^1],option));
            int next=id+1;
            At(plans[next][0]);
            Reject("successor before payment",Message(next,plans[next][0]));
        }
    }
    private void Scenario(int quest,int number,int[] order)
    {
        id=quest;
        index=number;
        option=index%4;
        tick=1;
        label=$"{id}-{index}-{string.Concat(order)}";
        path=Path.Combine(output,label+".json");
        kills.Clear();
        hostErrors.Clear();
        int check0=checks, reload0=reloads, kill0=credits;
        Console.WriteLine($"Starting {label}");
        Open();
        try
        {
            Begin();
            if(id==Supply) TestSupply();
            else TestPatrol(order);
            Settle();
            ContinueChain();
            Leave();
            results.Add(new { quest,order,option,checks=checks-check0,reloads=reloads-reload0,credits=credits-kill0 });
            Check(credits-kill0==(id==Supply ? 3 : 4),"Unexpected number of confirmed field credits");
            Console.WriteLine($"Passed {label}, {checks-check0} checks");
        }
        finally { runs.Dispose(); }
    }
}
