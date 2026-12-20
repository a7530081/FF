using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;

internal static partial class Probe
{
    sealed record PairResult(int From,int To,int[] Prepared,int[] Historical,int Level,
        bool SameCharacter,bool DeniedBeforeClaim,bool Claimed,bool ReplayDenied,bool AcceptedNext,
        Evidence Previous,Evidence Next);

    sealed partial class Session
    {
        public PairResult Link(Row first,Row next,IReadOnlyCollection<Row> rows)
        {
            // A split chapter linearizes one branch before the other. Verify the
            // explicit prerequisite and the shared issuer, never infer a missing link.
            bool sibling = next.Order>first.Order+1 && next.Previous is [var parent] && parent==first.Id &&
                next.Steps[0] is { Op:"accept", Sites:[{ Kind:"npc" } issuer] } &&
                rows.Any(r=>r.Order==first.Order+1 && r.Previous.SequenceEqual(next.Previous) &&
                    r.Steps[0] is { Op:"accept", Sites:[{ Kind:"npc" } other] } &&
                    other.Territory==issuer.Territory && other.Actor==issuer.Actor && other.Instance==issuer.Instance);
            // A branch can have multiple distinct issuers. Verify the entire
            // consecutive branch and its common join, not geographic proximity.
            bool parallel=false;
            if (!sibling && next.Order>first.Order+1 && next.Previous.SequenceEqual(new[]{first.Id}))
            {
                var branches=rows.Where(r=>r.Previous.SequenceEqual(next.Previous)).OrderBy(r=>r.Order).ToArray();
                var ids=branches.Select(r=>r.Id).Order().ToArray();
                parallel=branches.Length>=2 && ids.Distinct().Count()==ids.Length &&
                    branches.Select(r=>r.Order).SequenceEqual(Enumerable.Range(first.Order+1,branches.Length)) &&
                    rows.Count(r=>r.Order==first.Order+branches.Length+1 && r.Previous.Order().SequenceEqual(ids))==1;
            }
            // Validate the other direction of a fork. All sibling branches must
            // share one parent and fill the exact contiguous range before the join.
            bool join=false;
            if (next.Previous.Length>1 && first.Previous.Length==1 && next.Previous.Contains(first.Id))
            {
                var siblings=rows.Where(r=>next.Previous.Contains(r.Id)).OrderBy(r=>r.Order).ToArray();
                int start=next.Order-next.Previous.Length;
                join=siblings.Length==next.Previous.Length &&
                    siblings.Select(r=>r.Order).SequenceEqual(Enumerable.Range(start,next.Previous.Length)) &&
                    siblings.All(r=>r.Previous.SequenceEqual(first.Previous)) &&
                    rows.Count(r=>r.Id==first.Previous[0] && r.Order==start-1)==1;
            }
            Require((first.Order+1==next.Order || sibling || parallel || join) && next.Previous.Contains(first.Id)
                && first.Steps.All(s=>s.Op!="blocked") && first.Steps[^1].Op=="complete" &&
                next.Steps[0].Op=="accept","not a verified direct handoff");
            var a=new Evidence(first);
            var b=new Evidence(next);
            foreach(var q in new[]{first,next})
            {
                Require(quests.Find(q.Id) is {IsTrial:true} def && def.Previous.SequenceEqual(q.Previous) &&
                    def.Level==q.Level && def.Steps.Select(s=>s.Seq).SequenceEqual(q.Steps.Select(s=>s.Seq)),
                    "handoff not registered");
            }
            first=Visits(first);
            a.Registered=b.Registered=true;
            a.OfferMapServed=world.Map(first.Steps[0].Sites.Single().Territory)!=null;
            b.OfferMapServed=world.Map(next.Steps[0].Sites.Single().Territory)!=null;
            Require(a.OfferMapServed && b.OfferMapServed,"handoff territory missing");
            int level=Math.Max(first.Level,next.Level);
            Fresh(first with {Level=level},"-to-"+next.Id);
            var actor=Id;
            int[] historical=first.Clears.Concat(next.Clears).Distinct().Order().ToArray();
            foreach(int duty in historical) runs.AwardDutyClear(Operation(),duty,0,0);
            var primary=first.Previous.Concat(Extras(first.Id)).Distinct().ToArray();
            var other=next.Previous.Concat(Extras(next.Id)).Where(id=>id!=first.Id && !primary.Contains(id)).Distinct().ToArray();
            var prepared=primary.Concat(other).Order().ToArray();
            Require(!prepared.Contains(first.Id) && !prepared.Contains(next.Id),"pair target was prepared");
            Seed(first,primary);
            Seed(next,other);
            a.Seeded=b.Seeded=prepared;
            a.CharacterReady=b.CharacterReady=true;
            Require(Read().ClientQuests!.Completed.SetEquals(prepared) && Read().ClientQuests!.Active.Count==0 &&
                Read().RewardedQuestIds.Count==0,"unearned handoff");
            Vector3 At(Stage step)
            {
                var site=step.Sites.Single();
                // During a handoff the previous report, next offer and the
                // before-claim refusal often use exactly the same actor. Stay on
                // the host's current floor when the actor is already in range.
                if (a.Progress.Count > 0 && Id == actor && site.Kind == "npc" &&
                    Zone == site.Territory && Vector3.DistanceSquared(Feet, site.Point) <= 36)
                {
                    lastWalk=0;
                    return Feet;
                }
                if(Place(site) is {} why) throw new InvalidDataException($"handoff {step.Seq}/{site.Territory} {why}");
                Require(Id==actor && Zone==site.Territory && (site.Kind=="arrival" || Vector3.DistanceSquared(Feet,site.Point)<=36),"wrong handoff position");
                return Feet;
            }
            void Step(Row q, Evidence ev, int i)
            {
                var s=q.Steps[i];
                if(s.Op is "kill" or "wild")
                {
                    var issue=Fight(q,s,q.Steps[i+1].Seq,ev);
                    Require(issue==null,$"handoff {q.Id}/{s.Seq} combat failed {issue}");
                    return;
                }
                var site=s.Sites.Single();
                if(s.Departure!=null)
                {
                    var issue=FromContact(q,s,ev);
                    Require(issue==null,$"handoff {q.Id}/{s.Seq} could not depart {issue}");
                }
                // After a post-reward warp, approach the next issuer directly
                // from the actual landing. Do not stage a replacement position.
                bool landed=i==0 && q.Id==next.Id && first.Steps[^1].Sites.Single().Move!=null;
                var feet=landed || s.Departure!=null ? Feet : At(s);
                if(landed)
                {
                    lastWalk=0;
                    if(ApproachLanding(site) is {} issue)
                        throw new InvalidDataException($"handoff {q.Id} after reward: {issue}");
                    feet=Feet;
                    Require(Id==actor && Zone==site.Territory && Vector3.DistanceSquared(feet,site.Point)<=36,
                        "next issuer out of range after walking from the reward landing");
                }
                if(s.Departure!=null) Require(Zone==site.Territory,"wrong arrival zone");
                var before=Read();
                Require(!before.ClientQuests!.Completed.Contains(q.Id) && !before.RewardedQuestIds.Contains(q.Id) &&
                    before.ClientQuests.Active.GetValueOrDefault(q.Id)?.Seq==(i==0?null:(int?)s.Seq),
                    "unexpected handoff state");
                var result=SendStage(q,s);
                Require((bool?)result["accepted"]==true,$"handoff {q.Id}/{s.Seq} refused {Reason(result)}");
                if(site.Move!=null) VerifyLanding(s,ev);
                var after=Read();
                int? seq=i+1<q.Steps.Length?q.Steps[i+1].Seq:null;
                if(seq!=null)
                {
                    Require(after.ClientQuests!.Active.TryGetValue(q.Id,out var entry) && entry.Seq==seq
                        && (int?)result["entry"]?["seq"]==seq && !after.RewardedQuestIds.Contains(q.Id) &&
                        result["reward"]==null && before.Gil==after.Gil && Lifetime(before)==Lifetime(after),
                        "handoff advanced or paid the wrong station");
                    if(s.Seq==0) ev.Accepted=true;
                }
                else
                {
                    Payout(q,ev,result,before,after);
                    Deny(q,s,ev,site.Move!=null && Vector3.DistanceSquared(Feet,site.Point)>36
                        ? "replayed-move" : "repeat-claim");
                    ev.ClaimReplayRejected=true;
                }
                ev.Progress.Add(new(s.Seq,s.Op,site.Territory,site.Instance,seq,Math.Round(Vector3.Distance(site.Point,feet),3),
                    site.Scenes,[feet.X,feet.Y,feet.Z],lastWalk));
            }

            for(int i=0;i<first.Steps.Length-1;i++) Step(first,a,i);
            Require(Read().ClientQuests!.Active[first.Id].Seq==255,"first quest not ready for handoff");
            At(next.Steps[0]);
            Deny(next,next.Steps[0],b,"missing-prerequisite");
            Require(Read().ClientQuests!.Completed.SetEquals(prepared) && Read().ClientQuests!.Active[first.Id].Seq==255,
                "second quest opened too early");
            Step(first,a,first.Steps.Length-1);
            Require(a.Paid && a.ClaimReplayRejected && Id==actor,"first claim missing");
            Step(next,b,0);
            var current=Read();
            Require(Id==actor && current.ClientQuests!.Completed.SetEquals(prepared.Append(first.Id)) &&
                current.RewardedQuestIds.SetEquals([first.Id]) && current.ClientQuests.Active.Count==1 &&
                current.ClientQuests.Active[next.Id].Seq==next.Steps[1].Seq && !b.Paid,"handoff state mismatch");
            b.StoppedAt=next.Steps[1].Seq;
            return new(first.Id,next.Id,prepared,historical,level,Id==actor,true,a.Paid,a.ClaimReplayRejected,b.Accepted,a,b);
        }
    }

    static int Handoff(string stage,string ids,Row[] catalog)
    {
        var byId=catalog.ToDictionary(q=>q.Id);
        var pairs=ids.Split(',').Select(s=>s.Split('>').Select(t=>int.Parse(t)).ToArray()).ToArray();
        Require(pairs.Length>0 && pairs.All(p=>p.Length==2 && byId.ContainsKey(p[0]) && byId.ContainsKey(p[1])) &&
            pairs.Select(p=>(p[0],p[1])).Distinct().Count()==pairs.Length,"unknown pair");
        var results=new List<PairResult>();
        using(var session=new Session())
        {
            foreach(var pair in pairs)
            {
                var proof=session.Link(byId[pair[0]],byId[pair[1]],byId.Values);
                results.Add(proof);
                WriteNew($"pair-{proof.From}-{proof.To}.json",new {schema=1,stage,release,modules,catalogHash,
                    profileHash,profile=Profile,liveClient=false,assistedPlacement=true,syntheticScenes=true,proof});
                Progress.WriteLine($"HANDOFF {proof.From} -> {proof.To} before={proof.Next.Refusals.Single().Reason}, "+
                    $"paid={proof.Claimed} replayDenied={proof.ReplayDenied} sameCharacter={proof.SameCharacter} accepted={proof.AcceptedNext}");
            }
        }
        CheckModules(stage);
        WriteNew("handoff.json",new{schema=1,stage,release,modules,catalogHash,profileHash,profile=Profile,
            mode="handoff",assistedPlacement=true,syntheticScenes=true,liveClient=false,stopAfterNextAcceptance=true,pairs=results});
        return 0;
    }
}
