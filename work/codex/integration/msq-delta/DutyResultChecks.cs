using System.Text.Json.Nodes;
using Reimagined.Runs;

internal static partial class Probe
{
    sealed partial class Session
    {
        // Candidate boss identities are local. Positive placement IDs and director
        // callbacks below are deliberately synthetic. Nothing is added to DutyCatalog,
        // map publication, production encounter files or the default baseline.
        object? ResultFlow(Row row,ExpansionDutySteps pair,ExpansionDutyKey key,Evidence ev)
        {
            int id=pair.Quest, cfc=pair.Cfc, zone=pair.Zone, content=pair.Content;
            if(!DutySession.HasExpansionObjectives(cfc))
            {
                Require(!pair.CandidateAvailable,"missing encounter "+cfc);
                return null;
            }
            // Independent local catalogue. Read objective IDs, including gaps, from
            // the source rather than copying the server's expected event numbers.
            var dir=Path.Combine(Root,"data","original-client","duties");
            var source=JsonNode.Parse(File.ReadAllText(Path.Combine(dir,"e27-"+key.Tag,$"cfc-{cfc}.json")))!;
            var body=source["boss"]!;
            var mids=body["midBosses"]!.AsArray().Select(n=>n!).ToList();
            if(cfc is 844 or 896) mids.Reverse();
            if(cfc==714) mids.RemoveAll(n=>(int)n["bnpcNameId"]! ==9261);
            if(cfc==777) mids.RemoveAll(n=>(int)n["bnpcNameId"]! ==10067);
            mids.Add(body["finalBody"]!);
            var actors=mids.Select(n=>((int)n["bnpcNameId"]!,(int)n["bnpcBase"]!)).ToArray();
            var events=source["objectiveText"]!["rows"]!.AsArray().Select(n=>(int)n!["id"]!).ToList();
            if(cfc is 657 or 832 or 182 or 219) events.Add(0);
            int count=events.Count;
            Require((int)source["territoryType"]! ==zone && (int)source["instanceContent"]! ==content &&
                actors.Length==(pair.Party==8?1:3) && (count==actors.Length || count==actors.Length*2),
                "duty content or roster mismatch");
            bool ground=world.PrivateDutyTerrain(cfc,zone)!=null;
            var main=DutyCatalog.Load(dir);
            Require(!main.Duties.ContainsKey(cfc),"unexpected live registration");
            int instance=700000+cfc;
            long Fake(int i)=>1_800_000_000L+10*cfc+i;
            var bosses=actors.Select((b,i)=>new DutyBoss(i==actors.Length-1?"final":"mid",b.Item1,"fixture")
                {RequiredSpawn=(Fake(i),b.Item2)}).ToArray();
            var duty=new DutyDef(cfc,"fixture",zone,pair.Party,key.Level,key.Sync,key.Minutes,id,
                bosses,[],null,null,0) {InstanceContentRow=content};
            var entrance=new ExpansionDutyEntrance(pair.EntryZone,pair.EntryLevel,pair.Object,pair.Handler,pair.Option,pair.Guide);
            DutySession Attempt(DutyDef d)=>new(d,instance,DutyParty.Plan(d.TotalPlayers,"damage")!,
                (Zone,Feet.X,Feet.Y,Feet.Z,0));
            var session=Attempt(duty);
            var original=Ledger(Read());
            var other=Attempt(duty);
            Require(other.Enter(0)!=null &&
                !host.RegisterExpansionEncounter(session,entrance with {Level=0}) &&
                !host.RegisterExpansionEncounter(Attempt(duty with {InstanceContentRow=cfc}),entrance) &&
                !host.RegisterExpansionEncounter(Attempt(duty with {Bosses=actors.Length==1 ? [] : bosses.Reverse().ToArray()}),entrance) &&
                !host.RegisterExpansionEncounter(Attempt(duty with {Bosses=[..bosses.SkipLast(1),bosses[^1] with {RequiredSpawn=null}]}),entrance)
                && original==Ledger(Read()),"invalid registration "+id);
            Require(host.RegisterExpansionEncounter(session,entrance) &&
                session.Enter(0)==null && !host.RegisterExpansionEncounter(session,entrance),"verified registration "+id);
            int refusals=6;
            QuestOutcome Claim(int run,int observed)=>host.CreditExpansionEncounter(session,run,observed);
            var start=Ledger(Read());
            Require(!Claim(instance,zone).Accepted && !session.DirectorCleared(instance,zone,content) &&
                session.BossDown(actors[^1].Item1,Fake(actors.Length-1),actors[^1].Item2)!=null && Ledger(Read())==start,
                "early award "+id);
            refusals+=3;
            for(int i=0;i<count;i++)
            {
                int index=count==actors.Length ? i : i/2;
                var (name,baseId)=actors[index];
                var obs=new ExpansionDutyEvent(instance,zone,content,events[i]);
                if(count==actors.Length || i%2==1) obs=obs with {Name=name,Base=baseId,Placement=Fake(index)};
                void Reject(ExpansionDutyEvent bad)
                {
                    Require(!session.ObserveExpansion(bad) && session.ExpansionObjectives==i &&
                        session.Phase==DutyPhase.Entered,"unexpected objective credit "+id+"/"+i);
                    refusals++;
                }
                Reject(obs with {Instance=instance-1});
                Reject(obs with {Zone=pair.ReturnZone});
                Reject(obs with {Content=cfc});
                Reject(obs with {Objective=count==1 ? 1 : events[(i+1)%count]});
                Reject(obs with {Placement=obs.Placement+1});
                Reject(obs with {Name=obs.Name+1});
                Reject(obs with {Base=obs.Base+1});
                var slot=session.Party[0];
                session.Party.RemoveAt(0);
                Reject(obs);
                session.Party.Insert(0,slot);
                Require(session.ObserveExpansion(obs) && session.ExpansionObjectives==i+1 &&
                    !session.ObserveExpansion(obs),"objective transition "+id+"/"+i);
                refusals++;
                if(i<count-1)
                {
                    Require(!session.DirectorCleared(instance,zone,content),"early director "+id);
                    refusals++;
                }
            }
            Require(Ledger(Read())==start && !Claim(instance,zone).Accepted &&
                !session.DirectorCleared(instance+1,zone,content) && !session.DirectorCleared(instance,zone,cfc) &&
                !session.DirectorCleared(instance,pair.ReturnZone,content) &&
                session.DirectorCleared(instance,zone,content) && !session.DirectorCleared(instance,zone,content) &&
                !Claim(instance+1,zone).Accepted && !Claim(instance,pair.ReturnZone).Accepted &&
                Ledger(Read())==start,"result binding "+id);
            refusals+=7;
            var member=session.Party[^1];
            session.Party.RemoveAt(session.Party.Count-1);
            Require(!Claim(instance,zone).Accepted && Ledger(Read())==start,"departed member "+id);
            session.Party.Add(member);
            refusals++;
            var credit=Claim(instance,zone);
            var pending=Ledger(Read());
            Require(credit is {Accepted:true,CompleteFlag:false,Reward:null} && credit.Entry?.Seq==pair.Seq+1 &&
                !Claim(instance,zone).Accepted && pending==Ledger(Read()),"pending return "+id);
            var arrival=new ExpansionDutyReturn(instance,pair.ReturnZone,pair.ReturnLevel,pair.ReturnSlot,true);
            void DenyArrival(ExpansionDutyReturn bad)
            {
                Require(!host.ReturnExpansionEncounter(session,bad).Accepted &&
                    Ledger(Read())==pending,"false return "+id);
                refusals++;
            }
            DenyArrival(arrival);
            Require(session.Leave()==null,"leave "+id);
            var report=row.Steps[^1];
            var target=report.Sites.Single();
            Require(Place(target)==null && Zone==pair.ReturnZone && Feet!=default &&
                target.Instance==pair.ReportLevel && target.Actor==pair.Receiver &&
                target.Scenes.SequenceEqual([pair.ReportScene]),"assisted return "+id);
            Require(Ledger(Read())==pending,"movement alone awarded progress "+id);
            Deny(row,report,ev,"return-not-confirmed");
            session.Party.RemoveAt(session.Party.Count-1);
            DenyArrival(arrival);
            session.Party.Add(member);
            DenyArrival(arrival with {DepartedInstance=instance+1});
            DenyArrival(arrival with {Zone=zone});
            DenyArrival(arrival with {Level=pair.ClearLevel});
            DenyArrival(arrival with {Slot=pair.ClearSlot});
            if(pair.NeedsSeqZero==1)
            {
                DenyArrival(arrival with {SequenceZeroExcluded=null});
                DenyArrival(arrival with {SequenceZeroExcluded=false});
            }
            var returned=host.ReturnExpansionEncounter(session,arrival);
            Require(returned is {Accepted:true,CompleteFlag:false,Reward:null,Entry.Seq:255} &&
                Read().ClientQuests!.Active[id].PendingDutyReturn==null &&
                !host.ReturnExpansionEncounter(session,arrival).Accepted,"return "+id);
            Deny(row,report,ev,"wrong-instance",req=>req["instance"]=pair.ReturnLevel);
            var old=Read();
            var paid=SendReport(row,Request(row,report));
            Require((bool?)paid["accepted"]==true,"report "+id+" "+(string?)paid["reason"]);
            Payout(row,ev,paid,old,Read());
            Deny(row,report,ev,"repeat-claim");
            Require(!host.InDuty && Read().FirstDutyClears?.Contains(cfc)!=true,"trial wrote a historical clear");
            Progress.WriteLine($"DUTY RESULT {id} events={count} paid={ev.Paid} blocked={refusals} synthetic=true");
            return new{syntheticPlacements=true,syntheticDirector=true,syntheticArrival=true,
                ground,nativeReportPredicate=pair.ReportKnown,verifiedCombat=false,objectives=session.ExpansionObjectives,refusals,credited=credit.Entry!.Seq,
                report=returned.Entry!.Seq,paid=ev.Paid,repeatRefused=true,actualDutyClear=false};
        }
    }
}
