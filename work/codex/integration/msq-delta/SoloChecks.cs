using Reimagined.Runs;

internal static partial class Probe
{
    static int[] SelectChapterIds(string ids,int[] allowed)
    {
        if(ids=="-") return allowed;
        var selected=ids.Split(',').Select(int.Parse).ToArray();
        Require(selected.Distinct().Count()==selected.Length && selected.All(allowed.Contains),
            "unknown or duplicate chapter id");
        return selected;
    }

    static int EscortChecks(string stage,Row[] rows,string ids)
    {
        var selected=SelectChapterIds(ids,[70132,70281,70900,69894,69903,69906,69914,69980,70068,70397,70398,69972,70470]);
        const string flag="OF_CHAPTER_ESCORT";
        var old=Environment.GetEnvironmentVariable(flag);
        try
        {
            Environment.SetEnvironmentVariable(flag,"1");
            using var session=new Session();
            var results=selected.Select(id=>session.EscortReview(rows.Single(r=>r.Id==id))).ToArray();
            CheckModules(stage);
            WriteNew(ids=="-"?"chapter-escort.json":"chapter-escort-subset.json",new {stage,release,modules,catalogHash,synthetic=true,
                liveClient=false,verifiedFollowing=false,flag,results});
            return 0;
        }
        finally { Environment.SetEnvironmentVariable(flag,old); }
    }

    static int SoloChecks(string stage,Row[] rows,string ids)
    {
        var selected=SelectChapterIds(ids,new[]{67775,67885,67999,68010,68563,69155,69167,69301,69551,69975,70130,70209,70419,70478,69174,67142,67180,68085});
        const string flag="OF_CHAPTER_SOLO";
        var before=Environment.GetEnvironmentVariable(flag);
        try
        {
            Environment.SetEnvironmentVariable(flag,"1");
            using var session=new Session();
            var results=new List<object>();
            foreach(int id in selected)
                results.Add(session.SoloReview(rows.Single(x=>x.Id==id)));
            CheckModules(stage);
            WriteNew(ids=="-"?"chapter-solo.json":"chapter-solo-subset.json",new {stage,release,modules,catalogHash,synthetic=true,
                verifiedCombat=false,liveClient=false,flag,results});
            return 0;
        }
        finally { Environment.SetEnvironmentVariable(flag,before); }
    }

    sealed partial class Session
    {
        public object EscortReview(Row q)
        {
            int id=q.Id,denied=0;
            var ev=Run(q);
            int seq=q.Steps.First(s=>RunService.EscortStep(id,s.Seq)!=null).Seq;
            Require(ev.Accepted && !ev.Paid && ev.StoppedAt==seq &&
                ev.Blocker is "manifest/qualification-status" or "manifest/mixed-objective" or "manifest/scene-action" or "manifest/scene-unbound",
                $"escort entry {id} {ev.Fault??ev.Blocker}");
            void Reject(ChapterEscortFact f)
            {
                var before=Ledger(Read());
                Require(!host.OnChapterEscort(f) && Ledger(Read())==before,$"escort denial {id}/{denied}");
                denied++;
            }
            void CheckContact(RunService.EscortStop stop)
            {
                var pos=stop.Position;
                string? issue=Place(new(stop.Area?"arrival":"npc",stop.Area?5020000:stop.Actor,
                    stop.Marker,stop.Zone,[pos.X,pos.Y,pos.Z],[],[],false));
                Require(issue==null && Zone==stop.Zone,$"escort location {id}/{seq} {issue}");
                var fact=stop.Expected(id,seq);
                Reject(fact with {Active=false});
                Reject(fact with {Territory=0});
                Reject(fact with {Second=fact.Second==0?1:0});
                Reject(fact with {Companion=0});
                Reject(fact with {Marker=0});
                Reject(fact with {Actor=0});
                Reject(fact with {Inside=false});
                Reject(fact with {Completed=false});
                Reject(fact with {Cancelled=true});
                Require(host.OnChapterEscort(fact),$"escort advance {id}/{seq}");
                Reject(fact);
            }
            while(seq!=255)
            {
                if(RunService.EscortContacts(id,seq) is {} group)
                {
                    int count=0;
                    foreach(var contact in group.Members.Reverse())
                    {
                        CheckContact(contact);
                        if(++count<group.Members.Length)
                        {
                            var journal=Read().ClientQuests!.Active[id];
                            Require(journal.Seq==seq && journal.Counters.GetValueOrDefault(group.Counter)==count,
                                "escort unique credit");
                        }
                    }
                    seq=group.Members[0].Next;
                }
                else if(RunService.EscortStep(id,seq) is {} stop)
                {
                    CheckContact(stop);
                    seq=stop.Next;
                }
                else break;
                Require(Read().ClientQuests!.Active[id].Seq==seq,"escort successor");
            }
            if(seq!=255)
            {
                var talk=q.Steps.Single(s=>s.Seq==seq);
                Require(id==69903 && seq==4 && Place(talk.Sites.Single())==null &&
                    (bool?)Send(Request(q,talk))["accepted"]==true,"post-escort talk");
            }
            var report=q.Steps[^1];
            Require(Read().ClientQuests!.Active[id].Seq==255 && Place(report.Sites.Single())==null,"escort report");
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"escort payment "+id);
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            Progress.WriteLine($"ESCORT {id} paid={ev.Paid} refused={denied} replayDenied=true synthetic=true");
            return new {id,ev.Paid,denied,replayDenied=true};
        }

        public object SoloReview(Row q)
        {
            var ev=Run(q);
            int id=q.Id;
            bool look=id==67180;
            var pair=RunService.PairedSolo(id);
            int zone=pair?.Prompt.Territory ?? id switch {69174=>814,67142=>397,67180=>401,_=>621};
            var expectedBlock=pair!=null?"manifest/scene-reply":id switch {69174=>"manifest/listener-conflict",67142=>"manifest/scene-target-count",_=>"manifest/quest-battle"};
            int stage=pair?.Prompt.Sequence ?? (look?2:1);
            Require(ev.Accepted && !ev.Paid && ev.StoppedAt==(pair?.Prompt.Sequence??1) && ev.Blocker==expectedBlock,
                $"solo entry {id} {ev.Fault??ev.Blocker}");
            void Move(Site site)
            {
                string? cause=Place(site);
                Require(cause==null && Zone==site.Territory,$"solo approach {id} {site.Instance} {cause}");
            }
            int denied=0;
            void Reject(Func<bool> check)
            {
                var old=Ledger(Read());
                Require(!check() && Ledger(Read())==old,$"solo rejection {id}/{denied}");
                denied++;
            }
            if(pair?.Contact is {} pos)
            {
                var f=pair.Prompt;
                Move(new("npc",f.Actor,f.Level,zone,[pos.X,pos.Y,pos.Z],[f.Scene],[],false));
                Reject(()=>host.OnChapterPrompt(f with {ReplyAccepted=false},101)!=null);
                Reject(()=>host.OnChapterPrompt(f with {ReplyScene=0},101)!=null);
                Reject(()=>host.OnChapterPrompt(f with {ClipIds=null},101)!=null);
            }
            else if(look)
            {
                // Stage on the terrain beneath the map hints. Active range membership
                // and the emote are synthetic observations, not a measured client range.
                Move(new("eobj",5010000,5859635,401,[-709.528f,-63.544f,118.759f],[3],[],false));
                var first=new ChapterSoloFact(id,1,401,5010000,5859631,3,true,true,false,22,true,true);
                Reject(()=>host.OnChapterLook(first with {Inside=false}));
                Reject(()=>host.OnChapterLook(first with {Emote=21}));
                Require(host.OnChapterLook(first),"first lookout");
                Reject(()=>host.OnChapterLook(first));
                Move(new("eobj",5010000,5859638,401,[-765.067f,-49.813f,90.369f],[10],[],false));
            }
            else if(id==69174) Move(new("npc",1030239,7943557,814,[-467.765f,417.229f,-648.829f],[3],[],false));
            else if(id==67142) Move(new("npc",1011905,5789885,397,[617.503f,78.429f,217.308f],[5],[],false));
            else Move(new("npc",1021705,6870612,621,[-649.866f,50,-1.968f],[7],[],false));
            var prompt=pair!=null?pair.Prompt:id==69174?new ChapterSoloFact(id,1,814,1030239,7943557,3,true,true,false):
                id==67142?new ChapterSoloFact(id,1,397,1011905,5789885,5,true,true,false):look?new ChapterSoloFact(id,2,401,5010000,5859634,10,true,true,false,22,true,true)
                :new ChapterSoloFact(id,1,621,1021705,6870612,7,true,true,false);
            Reject(()=>host.OnChapterPrompt(prompt with {Cancelled=true},101)!=null);
            Reject(()=>host.OnChapterPrompt(prompt with {Dispatched=false},101)!=null);
            Reject(()=>host.OnChapterPrompt(prompt with {Scene=0},101)!=null);
            Reject(()=>host.OnChapterPrompt(prompt with {Level=0},101)!=null);
            var firstTry=host.OnChapterPrompt(prompt,101)??throw new InvalidDataException("start "+id);
            var (battle,cfc,arena)=pair!=null?(pair.Battle,pair.Cfc,pair.Arena):id switch {69174=>(192,665,864),67142=>(108,397,457),67180=>(107,401,461),_=>(158,467,686)};
            var loss=new ChapterSoloResult(id,battle,cfc,arena,101,firstTry.Token,true,false);
            Reject(()=>host.OnChapterPrompt(prompt,102)!=null);
            Require(host.OnChapterDirector(loss) && Read().ClientQuests!.Active[id].Seq==stage,"loss");
            var retry=host.OnChapterPrompt(prompt,102)??throw new InvalidDataException("retry");
            Reject(()=>host.OnChapterDirector(loss with {Won=true}));
            var win=loss with {Instance=102,Token=retry.Token,Won=true};
            Reject(()=>host.OnChapterDirector(win with {Complete=false}));
            Reject(()=>host.OnChapterDirector(win with {Arena=zone}));
            Reject(()=>host.OnChapterDirector(win with {Battle=0}));
            Reject(()=>host.OnChapterDirector(win with {Cfc=0}));
            Reject(()=>host.OnChapterDirector(win with {Token=firstTry.Token}));
            Require(host.OnChapterDirector(win),"director "+id);
            Reject(()=>host.OnChapterDirector(win));
            if(id is 67142 or 67775)
            {
                var talk=q.Steps[^2];
                Move(talk.Sites.Single());
                Require((bool?)Send(Request(q,talk))["accepted"]==true,"post-battle talk");
            }
            if(id==68085)
            {
                Require(Read().ClientQuests!.Active[id].Seq==2,"pending return");
                Move(new("arrival",5020000,6872405,621,[-696.804f,57.292f,-16.136f],[16],[],false));
                var arrival=new ChapterSoloFact(id,2,621,5020000,6872405,16,true,true,false);
                Reject(()=>host.OnChapterReturn(arrival,firstTry));
                Reject(()=>host.OnChapterReturn(arrival with {Level=0},retry));
                Require(host.OnChapterReturn(arrival,retry),"arrival");
                Reject(()=>host.OnChapterReturn(arrival,retry));
            }
            var report=q.Steps[^1];
            Require(Read().ClientQuests!.Active[id].Seq==255,"report stage");
            Move(report.Sites.Single());
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"report "+id+" "+(string?)paid["reason"]);
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            Progress.WriteLine($"SOLO {id} paid={ev.Paid} refused={denied} replayDenied=true synthetic=true");
            return new {id,ev.Paid,denied,replayDenied=true};
        }
    }
}
