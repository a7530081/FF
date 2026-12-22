using Reimagined.Runs;
internal static partial class Probe
{
    static int TradeChecks(string stage, Row[] rows)
    {
        const string flag="OF_CHAPTER_TRADE";
        var before=Environment.GetEnvironmentVariable(flag);
        try
        {
            Environment.SetEnvironmentVariable(flag,"1");
            using var session=new Session();
            var results=new[]{68045,70443,69307,70476,68041}.Select(id=>session.TradeReview(rows.Single(q=>q.Id==id))).ToArray();
            CheckModules(stage);
            WriteNew("chapter-trade.json",new {stage,release,modules,catalogHash,synthetic=true,
                liveClient=false,flag,results});
            return 0;
        }
        finally {Environment.SetEnvironmentVariable(flag,before);}
    }

    sealed partial class Session
    {
        public object TradeReview(Row q)
        {
            var ev=Run(q);
            int id=q.Id,denied=0;
            var (zone,seq,item,npc,scene,objects)=id switch
            {
                68045=>(622,3,2002207,1020687,24,Enumerable.Range(2008250,8).ToArray()),
                70443=>(1189,4,2003488,1047669,45,new[]{2013653,2013654,2013655,2013672,2013675}),
                69307=>(819,5,2003000,1033805,44,new[]{2011071,2011072,2011073}),
                68041=>(622,3,2002203,1020549,28,new[]{2008245,2008246,2008247,2008248}),
                _=>(1191,1,2003578,1048111,15,new[]{2013843,2013844,2013845,2013846,2013847})
            };
            int qty=objects.Length;
            Require(ev.Accepted && !ev.Paid && ev.StoppedAt==(id==68041?2:1) &&
                ev.Blocker==(id switch {70443=>"manifest/objective-quantity",69307 or 68045=>"manifest/scene-unbound",_=>"manifest/special-objective"}),"trade entry "+id+" "+ev.Blocker);
            ChapterTradeFact Approach(int actor,int step,int clip,int key,int count)
            {
                var site=RunService.TradeLocation(id,actor)!;
                var v=site.Position;
                var issue=Place(new(actor<2000000?"npc":"eobj",actor,site.Site,zone,[v.X,v.Y,v.Z],[],[],false));
                Require(issue==null && Zone==zone,$"approach {id}/{actor} {issue}");
                return new(id,step,zone,actor,site.Site,clip,key,count,true);
            }
            void Reject(ChapterTradeFact f)
            {
                var before=Ledger(Read());
                Require(!host.OnChapterTrade(f) && Ledger(Read())==before,$"trade denial {id}/{denied}");
                denied++;
            }
            int Held()=>Read().ClientQuests!.Active[id].Counters.GetValueOrDefault("UI8BH");
            if(id is 70443 or 69307)
            {
                foreach(int actor in id==70443?new[]{1047655,1047656,1047659,1047557}:new[]{1027226})
                {
                    var talk=Approach(actor,1,actor switch {1047655=>9,1047656=>10,1047659=>11,1047557=>12,_=>2},0,0)
                        with {Clip=id==69307?2316:0};
                    Reject(talk with {Clip=-1});
                    Reject(talk with {Scene=0});
                    Require(host.OnChapterTrade(talk),"pre-collection "+id);
                    Reject(talk);
                }
                foreach(var step in q.Steps.Where(s=>s.Seq>1 && s.Seq<seq))
                    Require(Place(step.Sites.Single())==null && (bool?)Send(Request(q,step))["accepted"]==true,
                        $"conversation {id}/{step.Seq}");
            }
            if(id==68045)
            {
                var start=Approach(npc,1,5,0,0);
                Reject(start with {Scene=6});
                Require(host.OnChapterTrade(start),"initial contact");
                var confirmation=Approach(1023089,2,6,0,0);
                Reject(confirmation with {Confirmed=false});
                Reject(confirmation with {Scene=23});
                Require(host.OnChapterTrade(confirmation),"descent confirmation");
                Reject(confirmation);
            }
            if(id==68041)
            {
                var talk=Approach(npc,2,8,0,0);
                Reject(talk with {Confirmed=false});
                Require(host.OnChapterTrade(talk),"pre-trade conversation");
            }
            for(int i=0;i<qty;i++)
            {
                var f=Approach(objects[qty-1-i],seq,0,item,1);
                Reject(f with {Confirmed=false});
                Reject(f with {Site=0});
                Reject(f with {Units=2});
                Reject(f with {Item=0});
                Require(host.OnChapterTrade(f) && Held()==i+1,$"pickup {id}/{i}");
                Reject(f);
            }
            var trade=Approach(npc,seq+1,scene,item,qty);
            Reject(trade with {Units=qty-1});
            Reject(trade with {Item=0});
            Reject(trade with {Scene=0});
            Reject(trade with {Confirmed=false});
            Require(Held()==qty && host.OnChapterTrade(trade) && Held()==0,"hand over "+id);
            Reject(trade);
            var last=q.Steps[^2];
            if(id is 70476 or 68041) Require(Place(last.Sites.Single())==null && (bool?)Send(Request(q,last))["accepted"]==true,"final talk "+id);
            var report=q.Steps[^1];
            Require(Place(report.Sites.Single())==null,"report "+id);
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"payment "+id+" "+(string?)paid["reason"]);
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            Progress.WriteLine($"TRADE {id} paid={ev.Paid} refused={denied} item={item} qty={qty} held=0");
            return new {id,ev.Paid,denied,item,qty,remaining=0,replayDenied=true};
        }
    }
}
