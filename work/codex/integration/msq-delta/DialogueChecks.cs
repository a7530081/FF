using Reimagined.Runs;
internal static partial class Probe
{
    static int DialogueChecks(string stage,Row[] rows,string ids)
    {
        const string flag="OF_CHAPTER_DIALOGUE";
        var old=Environment.GetEnvironmentVariable(flag);
        var selected=SelectChapterIds(ids,[67783,68503,69299,69548,69954,70131,70280,70418,70440,68610,69179,69313,69934,70128,70415,70481,70495,70840,70907]);
        try
        {
            Environment.SetEnvironmentVariable(flag,"1");
            using var session=new Session();
            var results=selected.Select(id=>session.DialogueReview(rows.Single(r=>r.Id==id))).ToArray();
            CheckModules(stage);
            WriteNew(ids=="-"?"chapter-dialogue.json":"chapter-dialogue-subset.json",
                new {stage,release,modules,catalogHash,synthetic=true,liveClient=false,verifiedScenes=false,flag,results});
            return 0;
        }
        finally { Environment.SetEnvironmentVariable(flag,old); }
    }

    sealed partial class Session
    {
        public object DialogueReview(Row q)
        {
            int id=q.Id,denied=0,contacts=0;
            var ev=Run(q);
            int start=Array.FindIndex(q.Steps,s=>s.Op=="blocked");
            Require(start>0 && ev.Accepted && !ev.Paid && ev.StoppedAt==q.Steps[start].Seq &&
                ev.Blocker=="manifest/"+q.Steps[start].Block,"dialogue start "+id);
            void Reject(DialogueObservation f)
            {
                var before=Ledger(Read());
                Require(!host.OnChapterDialogue(f) && Ledger(Read())==before,$"denial {id}/{denied}");
                denied++;
            }
            foreach(var s in q.Steps[start..^1])
            {
                Require(Read().ClientQuests!.Active[id].Seq==s.Seq,"dialogue stage "+id);
                if(s.Block=="instance-entry")
                {
                    var journal=Read().ClientQuests!;
                    Require(!ev.Paid && !journal.Completed.Contains(id) &&
                        journal.Active[id].Seq==s.Seq,"premature completion");
                    Reject(new DialogueObservation(id,s.Seq,Zone,0,0,0,"",false,false,true,false));
                    Progress.WriteLine($"ENTRY {id} held={s.Seq} paid=false contacts={contacts} denied={denied}");
                    return new {id,paid=false,denied,contacts,entry=s.Seq,replayDenied=false};
                }
                if(s.Op=="talk")
                {
                    Require(Place(s.Sites.Single())==null && (bool?)Send(Request(q,s))["accepted"]==true,
                        $"normal talk {id}/{s.Seq}");
                    continue;
                }
                var targets=RunService.ChapterContacts(id,s.Seq).Reverse().ToArray();
                Require(s.Op=="blocked" && targets.Length>0,"unknown dialogue "+id);
                foreach(var t in targets)
                {
                    var v=t.Point;
                    var issue=Place(new("npc",t.Actor,t.Site,t.Zone,[v.X,v.Y,v.Z],[t.Scene],[],false));
                    Require(issue==null && Zone==t.Zone,$"contact {id}/{t.Site} {issue}");
                    var f=new DialogueObservation(id,s.Seq,t.Zone,t.Actor,t.Site,t.Scene,t.Clips,t.Choice,t.Motion,true,false);
                    Reject(f with {Cancelled=true});
                    Reject(f with {Finished=false});
                    Reject(f with {Actor=0});
                    Reject(f with {Site=0});
                    Reject(f with {Zone=0});
                    Reject(f with {Scene=-1});
                    Reject(f with {Clips="invalid"});
                    Reject(f with {ChoiceResolved=!t.Choice});
                    Reject(f with {MotionFinished=!t.Motion});
                    Require(host.OnChapterDialogue(f),$"contact failed {id}/{s.Seq}");
                    Reject(f);
                    contacts++;
                }
            }
            var report=q.Steps[^1];
            Require(Read().ClientQuests!.Active[id].Seq==255 && Place(report.Sites.Single())==null,"report "+id);
            var prior=Read();
            var paid=SendReport(q,Request(q,report));
            Require((bool?)paid["accepted"]==true,"claim "+id+" "+(string?)paid["reason"]);
            Payout(q,ev,paid,prior,Read());
            Deny(q,report,ev,"repeat-claim");
            Progress.WriteLine($"DIALOGUE {id} paid={ev.Paid} contacts={contacts} denied={denied}");
            return new {id,ev.Paid,denied,contacts,replayDenied=true};
        }
    }
}
