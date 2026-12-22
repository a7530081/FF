using Reimagined.Runs;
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
            CheckModules(stage);
            WriteNew("chapter-hunt.json",new {stage,release,modules,catalogHash,synthetic=true,
                liveClient=false,verifiedCombat=false,flag,results});
            return 0;
        }
        finally {Environment.SetEnvironmentVariable(flag,old);}
    }

    sealed partial class Session
    {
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
