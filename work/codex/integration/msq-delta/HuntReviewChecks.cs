using Reimagined.Runs;
using System.Text.Json.Nodes;
using Reimagined.Combat;
internal static partial class Probe
{
    static int HuntReviewChecks(string stage,Row[] rows)
    {
        const string flag="OF_CHAPTER_HUNT_REVIEW";
        var old=Environment.GetEnvironmentVariable(flag);
        try
        {
            Environment.SetEnvironmentVariable(flag,"1");
            using var session=new Session();
            var results=new[]{69979,68056,68082}.Select(id=>session.RunHuntReview(rows.Single(q=>q.Id==id))).ToArray();
            var drop=FieldCollection.Find(398,4467,3570,52,0)!;
            var pending=new QuestProgress{BatchVersion=1,Seq=3};
            if(!drop.Apply(pending,4467,3570) || drop.Apply(pending,4467,3570) ||
                FieldCollection.Weakened(0,100) || FieldCollection.Weakened(25,100) ||
                !FieldCollection.Weakened(24,100)) throw new InvalidDataException("collection guard");
            var mixed=session.CheckMixed();
            var paired=new[]{68844,70461}.Select(id=>session.RunPaired(rows.Single(q=>q.Id==id))).ToArray();
            var dropRoute=session.RunDrop(rows.Single(q=>q.Id==67150));
            var collections=new[]{68847,69957}.Select(id=>session.RunCollection(rows.Single(q=>q.Id==id))).ToArray();
            CheckModules(stage);
            WriteNew("chapter-hunt.json",new {stage,release,modules,catalogHash,synthetic=true,
                liveClient=false,verifiedCombat=false,flag,results,collections,mixed,dropRoute,paired});
            return 0;
        }
        finally {Environment.SetEnvironmentVariable(flag,old);}
    }

    sealed partial class Session
    {
        void FightCollection(WildObjective t,int tool,int id,int expected)
        {
            bool collected=false;
            var field=fields.Territories[t.Zone];
            var leg=WildApproach(field,t,new()) ?? throw new InvalidDataException("no collection approach "+id);
            var start=leg.Start;
            Require(arrive.Invoke(host,[t.Zone,(double)start.X,(double)start.Y,(double)start.Z,0d,
                "quest item approach"]) is true,"collection travel");
            host.Drain();
            Ready();
            Act(new JsonObject {["type"]="pos",["x"]=(double)leg.End.X,["y"]=(double)leg.End.Y,
                ["z"]=(double)leg.End.Z,["rot"]=0d});
            var target=leg.Spawn.Id;
            var hp=leg.Spawn.Template.MaxHealth;
            var request=new JsonObject {["type"]="quest-subdue",["target"]=target,["subdueItem"]=tool};
            if(tool!=0) Require(!Act(request).Any(x=>(string?)x["type"]=="quest-update"),"healthy capture");
            try
            {
                FieldParty(true);
                Act(new JsonObject {["type"]="player-target",["target"]=target});
                for(int tick=0;tick<150*CombatWorld.TicksPerSecond;tick++)
                {
                    host.Tick();
                    var messages=host.Drain().ToArray();
                    var view=fields.View(Read(),Field<long>(host,"tick"))!;
                    var m=view.Monsters.FirstOrDefault(x=>x.Id==target);
                    if(tool!=0 && m!=null && FieldCollection.Weakened(m.Health,hp))
                    {
                        var result=Act((JsonObject)request.DeepClone());
                        Require(result.Any(x=>(int?)x["collection"]==tool && (int?)x["entry"]?["quest"]==id),
                            "capture refused "+id);
                    }
                    else if(!messages.Any(line=>line.Contains("\"collection\"",StringComparison.Ordinal)))
                    {
                        if(m?.Health==0 || view.Self.Down) throw new InvalidDataException("lost collection "+id);
                        continue;
                    }
                    Require(Read().ClientQuests!.Active[id].Seq==expected,"field progression "+id);
                    collected=true;
                    Console.WriteLine($"FIELD ITEM {id} site={leg.Spawn.InstanceId} tool={tool} seq={expected}");
                    break;
                }
                Require(collected,"field timeout "+id);
            }
            finally
            {
                if(host.Auto) FieldParty(false);
                for(int i=0;i<15*CombatWorld.TicksPerSecond && (fields.InCombat(Id)||fields.InCombatNow(Id));i++)
                {
                    host.Tick();
                    host.Drain();
                }
            }
            Require(!fields.InCombat(Id) && !fields.InCombatNow(Id),"combat did not clear "+id);
        }

        public object RunDrop(Row q)
        {
            var ev=Run(q);
            Require(ev.Accepted && !ev.Paid && ev.StoppedAt==1,"drop entry "+ev.Blocker);
            void Contact(int npc,int seq,int scene,int item=0)
            {
                var t=RunService.TradeLocation(q.Id,npc)!;
                var v=t.Position;
                Require(Place(new("npc",npc,t.Site,398,[v.X,v.Y,v.Z],[scene],[],false))==null,"drop npc "+npc);
                var site=new Site("npc",npc,t.Site,398,[v.X,v.Y,v.Z],seq==1?[scene]:[scene,28],[],false,EventItem:item);
                var stage=new Stage(seq,seq==1?"talk":"deliver",[site],"");
                var wrong=Request(q,stage);
                wrong["instance"]=1;
                Require((bool?)Send(wrong)["accepted"]==false,"wrong site "+npc);
                var reply=Send(Request(q,stage));
                Require((bool?)reply["accepted"]==true && (bool?)Send(Request(q,stage))["accepted"]==false,
                    "drop contact "+npc+" "+reply["reason"]);
            }
            Contact(1011930,1,9);
            Contact(1011928,1,7);
            Require(Read().ClientQuests!.Active[q.Id].Counters["UI8AL"]==2,"wrong contact count");
            Contact(1011929,1,8);
            var step=q.Steps[2];
            Require(Place(step.Sites.Single())==null && (bool?)Send(Request(q,step))["accepted"]==true,"drop briefing");
            var method=typeof(RunService).GetMethod("CollectFieldItem",
                System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance)!;
            bool Observe(int name) => ((QuestOutcome)method.Invoke(runs,[Operation(),398,4467,name,52,
                2039800349L,0,0,Guid.NewGuid().ToString("N")])!).Accepted;
            Require(!Observe(3571),"wrong enemy");
            FightCollection(new(4467,3570,398,[52],1,"UI8BH",2001579,"UI8BH"),0,q.Id,4);
            Require(!Observe(3570),"duplicate drop");
            Contact(1011931,4,27,2001579);
            var report=q.Steps[^1];
            Require(Place(report.Sites.Single())==null,"drop report");
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"drop claim");
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            return new {id=q.Id,ev.Paid,synthetic=true,replayDenied=true};
        }

        public object RunPaired(Row q)
        {
            var ev=Run(q);
            int id=q.Id,seq=id==68844?1:3,zone=id==68844?816:1190;
            Require(ev.Accepted && !ev.Paid && ev.StoppedAt==seq,"paired entry "+id+" "+ev.Blocker);
            void Touch(int site)
            {
                var c=RunService.HuntStart(id,seq,site)!;
                var v=c.Point;
                var issue=Place(new("eobj",c.Actor,site,zone,[v.X,v.Y,v.Z],[c.Scene],[],false));
                Require(issue==null,"paired place "+id+" "+issue);
                var f=new HuntObservation(id,seq,zone,c.Actor,site,c.Scene,true,false,true);
                Require(!host.OnHuntReview(f with {Scene=0}) && host.OnHuntReview(f) &&
                    !host.OnHuntReview(f),"paired contact "+site);
            }
            HuntObservation Death(int actor,int site)=>new(id,seq,zone,actor,site,0,true,true,true);
            void Kill(HuntObservation f)
            {
                Require(!host.OnHuntReview(f with {Owned=false}) && host.OnHuntReview(f) &&
                    !host.OnHuntReview(f),"paired credit "+f.Site);
            }
            Stage report=q.Steps[^1];
            if(id==68844)
            {
                var a=Death(10840,7946146);
                var b=Death(10840,7946156);
                Require(!host.OnHuntReview(b),"before contact");
                Touch(7946141);
                Require(!host.OnHuntReview(a),"other site");
                Kill(b);
                Require(Read().ClientQuests!.Active[id].Counters["UI8BL"]==1,"first item");
                Touch(7946136);
                Kill(a);
                report=new(255,"complete",[new Site("npc",1027655,7803868,816,[-424.647f,60.464f,490.093f],
                    [11,12],[],false,EventItem:2002535,RewardScene:12,TradeCount:2)],"");
            }
            else
            {
                Touch(10443246);
                Kill(Death(17699,10443293));
                Kill(Death(17700,10443301));
                Require(Read().ClientQuests!.Active[id].WildCredits==null,"early item");
                Kill(Death(17699,10443288));
                var deliver=new Stage(4,"deliver",[new Site("npc",1047356,10443232,1190,[-226.124f,0.809f,74.388f],
                    [35,36],[],false,EventItem:2003508)],"");
                var talk=new Stage(5,"talk",[new Site("npc",1046979,10443308,1190,[-156.648f,15.936f,-311.015f],
                    [42],[],false)],"");
                foreach(var step in new[]{deliver,talk})
                {
                    Require(Place(step.Sites.Single())==null,"paired travel "+step.Seq);
                    var answer=Send(Request(q,step));
                    Require((bool?)answer["accepted"]==true,"paired step "+step.Seq+" "+answer["reason"]);
                }
            }
            Require(Place(report.Sites.Single())==null,"paired report "+id);
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"paired report "+paid["reason"]);
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            return new {id,ev.Paid,synthetic=true,replayDenied=true};
        }

        public int[] CheckMixed()
        {
            var apply=typeof(RunService).GetMethod("ApplyHuntObservation",
                System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic)!
                .CreateDelegate<Func<QuestDef,QuestProgress,HuntObservation,bool>>();
            var ids=new[]{70475,70486};
            foreach(var id in ids)
            {
                var q=quests.Find(id)!;
                var seq=id==70475?5:2;
                var p=new QuestProgress{BatchVersion=1,Seq=seq};
                var t=RunService.HuntStart(id,seq)!;
                var touch=new HuntObservation(id,seq,t.Zone,t.Actor,t.Site,t.Scene,true,false,true);
                var kill=touch with {Dead=true,Scene=0,Actor=id==70475?17703:17704,Site=id==70475?10506389:10396008};
                Require(!apply(q,p,kill) && !apply(q,p,touch with {Scene=0}) &&
                    apply(q,p,touch) && !apply(q,p,touch) && !apply(q,p,kill with {Site=1}) &&
                    !apply(q,p,kill with {Owned=false}) && p.WildCredits==null &&
                    apply(q,p,kill) && !apply(q,p,kill) && p.Seq==(id==70475?255:3) &&
                    p.Counters["UI8BH"]==1 && p.WildCredits?[id==70475?2003577:2003504]==1,"mixed "+id);
            }
            return ids;
        }

        public object RunCollection(Row q)
        {
            var ev=Run(q);
            int id=q.Id;
            Require(ev.Accepted && !ev.Paid && ev.Blocker=="manifest/kill","collection prefix "+id+" "+ev.Blocker);
            var method=typeof(RunService).GetMethod("CollectFieldItem",
                System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance)!;
            var tool=id==68847?2002572:2003232;
            var zone=id==68847?816:961;
            var level=id==68847?72:86;
            bool Observe(int basis,int name,int item,int area) =>
                ((QuestOutcome)method.Invoke(runs,[Operation(),area,basis,name,level,900000961111L,0,item,
                    Guid.NewGuid().ToString("N")])!).Accepted;
            int basis=id==68847?10258:13448, name=id==68847?8581:10613;
            var before=Ledger(Read());
            Require(!Observe(basis,name,0,zone) && !Observe(basis,name+10,tool,zone) &&
                !Observe(basis,name,tool,zone+1) && Ledger(Read())==before,"invalid collection");
            FightCollection(new(basis,name,zone,[level],1,"UI8BL",tool+1,"UI8BH"),tool,id,2);
            Require(!Observe(basis,name,tool,zone),"duplicate species");
            if(id==69957)
            {
                Require(Read().ClientQuests!.Active[id].Seq==2,"early capture");
                FightCollection(new(13447,10612,zone,[level],1,"UI8CL",tool+1,"UI8BH"),tool,id,255);
            }
            var p=Read().ClientQuests!.Active[id];
            Require(p.Seq==(id==68847?2:255) && p.WildCredits?[tool+1]==(id==68847?1:2)
                && p.Counters["UI8BH"]==p.WildCredits[tool+1],"carry");
            if(id==68847)
            {
                var trade=new ChapterTradeFact(id,2,816,1029017,7921732,13,2002573,1,true);
                Require(Place(new("npc",trade.Actor,trade.Site,816,[-645f,35.862f,-223.09f],[13],[],false))==null,"recipient");
                var deliver=new Stage(2,"deliver",[new Site("npc",trade.Actor,trade.Site,816,
                    [-645f,35.862f,-223.09f],[13],[],false,EventItem:trade.Item)],"");
                var wrong=Request(q,deliver);
                wrong["eventItem"]=tool;
                Require((bool?)Send(wrong)["accepted"]==false,"wrong capture item");
                var reply=Send(Request(q,deliver));
                Require((bool?)reply["accepted"]==true && (bool?)Send(Request(q,deliver))["accepted"]==false,
                    "capture handover "+reply["reason"]);
                var report=q.Steps[^1];
                Require(Place(report.Sites.Single())==null,"collection report");
                var prior=Read();
                var paid=SendReport(q,Request(q,report));
                Require((bool?)paid["accepted"]==true,"collection claim");
                Payout(q,ev,paid,prior,Read());
                Deny(q,report,ev,"repeat-claim");
            }
            else
            {
                var site=new Site("npc",1039998,8960221,961,[206.063f,20.562f,629.153f],
                    [13,14,15],[],true,EventItem:2003233,RewardScene:15,TradeCount:2);
                var report=new Stage(255,"complete",[site],"");
                Require(Place(site)==null,"capture receiver");
                var prior=Read();
                var cancelled=Request(q,report);
                cancelled["tradeResult"]=0;
                Require((bool?)Send(cancelled)["accepted"]==false && Ledger(Read())==Ledger(prior),"capture cancel");
                var paid=SendReport(q,Request(q,report));
                Require((bool?)paid["accepted"]==true,"capture claim "+paid["reason"]);
                Payout(q,ev,paid,prior,Read());
                Deny(q,report,ev,"repeat-claim");
            }
            return new {id,p.Seq,ev.Paid,synthetic=true,replayDenied=true};
        }
        public object RunHuntReview(Row q)
        {
            var ev=Run(q);
            int id=q.Id,denied=0;
            int start=Array.FindIndex(q.Steps,s=>s.Op=="blocked");
            Require(ev.Accepted && !ev.Paid && ev.StoppedAt==start &&
                ev.Blocker=="manifest/"+q.Steps[start].Block,"hunt entry "+id);
            void Reject(HuntObservation f)
            {
                var before=Ledger(Read());
                Require(!host.OnHuntReview(f) && Ledger(Read())==before,$"hunt denial {id}/{denied}");
                denied++;
            }
            (int actor,int site,float[] xyz)[] enemies=id==69979?
                [(13983,8950446,[227.588f,-23.597f,111.833f])]:id==68056?
                [(7561,6869167,[554.131f,22.9343f,-689.937f]),(7561,6848182,[551.934f,23.0868f,-688.319f])]:
                [(7536,7005954,[144.42f,298.868f,397.346f]),(7494,7021942,[141.57f,298.469f,398.607f]),
                 (7565,7005952,[143.594f,298.422f,399.991f])];
            foreach(var s in q.Steps[start..^1])
            {
                if(s.Op=="talk")
                {
                    Require(Place(s.Sites.Single())==null && (bool?)Send(Request(q,s))["accepted"]==true,
                        $"hunt talk {id}/{s.Seq}");
                    continue;
                }
                if(RunService.HuntStart(id,s.Seq) is {} t)
                {
                    var v=t.Point;
                    var issue=Place(new(t.Actor>=2000000?"eobj":"npc",t.Actor,t.Site,t.Zone,[v.X,v.Y,v.Z],[t.Scene],[],false));
                    Require(issue==null && Zone==t.Zone,$"hunt contact {id} {issue}");
                    var f=new HuntObservation(id,s.Seq,t.Zone,t.Actor,t.Site,t.Scene,true,false,true);
                    Reject(f with {Finished=false});
                    Reject(f with {Scene=0});
                    if(s.Block=="kill") Reject(f with {Actor=enemies[0].actor,Site=enemies[0].site,Scene=0,Dead=true});
                    Require(host.OnHuntReview(f),"hunt trigger "+id);
                    Reject(f);
                }
                if(s.Block!="kill") continue;
                int credited=0;
                foreach(var (actor,site,pos) in enemies)
                {
                    int zone=id switch {68056=>614,69979=>956,_=>620};
                    var issue=Place(new("enemy",actor,site,zone,pos,[],[],false));
                    Require(issue==null && Zone==zone,$"hunt placement {site} {issue}");
                    var f=new HuntObservation(id,s.Seq,zone,actor,site,0,true,true,true);
                    Reject(f with {Owned=false});
                    Reject(f with {Finished=false});
                    Reject(f with {Site=0});
                    Reject(f with {Actor=0});
                    Reject(f with {Zone=0});
                    Reject(f with {Dead=false});
                    Require(host.OnHuntReview(f),"death "+site);
                    Reject(f);
                    var journal=Read().ClientQuests!.Active[id];
                    Require(journal.Seq==s.Seq+(++credited==enemies.Length?1:0),"early credit");
                }
            }
            var report=q.Steps[^1];
            Require(Read().ClientQuests!.Active[id].Seq==255 && Place(report.Sites.Single())==null,"report "+id);
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"claim "+id);
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            Progress.WriteLine($"HUNT {id} paid={ev.Paid} targets={enemies.Length} denied={denied}");
            return new {id,ev.Paid,denied,sites=enemies.Select(t=>t.site).ToArray(),replayDenied=true};
        }
    }
}
