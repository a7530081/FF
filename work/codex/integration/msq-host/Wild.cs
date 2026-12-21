using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Server;

internal static partial class Probe
{
    // Expansion observations have 64-bit placement ids. Milestone.Instance is
    // the objective's BNpcBase here, never a narrowed copy of the placement.
    sealed record WildProof(long Placement,int Level,int Item,string ReportCounter,int Count,long PlayerDamage);

    static bool WildStage(Stage step)
    {
        if(step is not {Op:"wild",Seq:>0 and <255,Sites:[],Block:"",Counter:null,Departure:null,
            Triggers:null,HuntGroupCounter:null,Objectives:{Length:1 or 2} goals}) return false;
        return goals.All(t=>t is {Zone:>0,BaseId:>0,NameId:>0,Quantity:>=1 and <=15,Levels.Length:>0,
                Counter:"UI8AL" or "UI8BL" or "UI8BH" or "UI8CH"} &&
                t.Levels.All(n=>n is >=50 and <=100) && t.Zone==goals[0].Zone &&
                (t.Item==0 ? t.ReportCounter=="" : t.Item is >=2_000_000 and <3_000_000 &&
                    t.ReportCounter is "UI8BL" or "UI8BH")) &&
            goals.Select(t=>t.Counter).Distinct().Count()==goals.Length &&
            goals.Select(t=>t.NameId).Distinct().Count()==goals.Length &&
            goals.Select(t=>t.Item).Distinct().Count()==goals.Length &&
            goals.Select(t=>t.ReportCounter).Distinct().Count()==goals.Length;
    }

    static WildObjective[] WildPlan(Stage step) =>
        step.Objectives!.SelectMany(t=>Enumerable.Repeat(t,t.Quantity)).ToArray();

    static int WildKey(WildObjective goal)=>goal.Item==0 ? -goal.NameId : goal.Item;

    static void CheckWildRoute(Row row)
    {
        var step=row.Steps[^2];
        Require(row.Steps.Count(s=>s.Op=="wild")==1 && WildStage(step) &&
            row.Steps.All(s=>s.Block=="") &&
            row.Steps[..^1].All(s=>s.Sites.All(t=>t.TradeItems==null && t.EventItem==0 && t.HeldFrom==0)) &&
            row.Steps[^1] is {Op:"complete",Seq:255,Sites:[{Kind:"npc",Move:null,Prompt:null,
                EventItem:0,HeldFrom:0}]},"unpaired wild step "+row.Id);
        var site=row.Steps[^1].Sites.Single();
        if(site.TradeItems is not {} items)
        {
            Require(site.Scenes is [>0] && site.RewardScene==0 && site.Clips.Length==0,"invalid field report");
            return;
        }
        Require(items.Length is 1 or 2 && items.SequenceEqual(step.Objectives!.Select(t=>t.Item)) &&
            items.All(id=>id is >=2_000_000 and <3_000_000) &&
            site.Scenes.Length is 2 or 3 && site.Scenes[0]>0 && site.RewardScene==site.Scenes[^1] &&
            site.Scenes.SequenceEqual(Enumerable.Range(site.Scenes[0],site.Scenes.Length)) &&
            (site.Clips.Length==0 || site.Scenes.Length==3 && (site.Clips.SequenceEqual(site.Scenes[1..2]) ||
                !site.Fade && site.Clips.SequenceEqual(site.Scenes[2..]))),
            "invalid field trade "+row.Id);
    }

    // Recompute the expected image independently from the observed kill prefix.
    // On the reporting step the same item may occupy a different nibble.
    static (Dictionary<int,int> Credits,Dictionary<string,int> Counters,int[] Vars) WildImage(WildObjective[] plan,int done)
    {
        var credits=new Dictionary<int,int>();
        var counters=new Dictionary<string,int>();
        foreach(var t in plan.Take(done))
        {
            int key=WildKey(t);
            credits[key]=credits.GetValueOrDefault(key)+1;
            var name=done==plan.Length ? t.ReportCounter : t.Counter;
            if(name.Length!=0) counters[name]=credits[key];
        }
        int Value(string counter)=>counters.GetValueOrDefault(counter);
        int[] vars=[Value("UI8AL"),Value("UI8BL") | Value("UI8BH")<<4,Value("UI8CH")<<4,0,0,0];
        return (credits,counters,vars);
    }

    static bool ValidWildDefeats(Stage step,Evidence ev)
    {
        if(!WildStage(step)) return false;
        var plan=WildPlan(step);
        var actions=ev.Progress.Where(p=>p.Seq==step.Seq).ToArray();
        if(actions.Length>plan.Length || ev.Paid && actions.Length!=plan.Length) return false;
        var unique=new HashSet<long>();
        for(int i=0;i<actions.Length;i++)
        {
            var p=actions[i];
            var t=plan[i];
            var image=WildImage(plan,i+1);
            if(p is not {Op:"wild",WalkMetres:>0,Distance:>=0 and <=12,Scenes:[],Feet.Length:3,
                Kill:{Range:0,Wave:0,Generation:>=0,DeathTick:>0,BatchSeen:[],
                    Wild:{Placement:>0,PlayerDamage:>0} proof} hit} ||
                !unique.Add(proof.Placement) || !p.Feet.All(float.IsFinite) ||
                p.Instance!=t.BaseId || p.Zone!=t.Zone || hit.Base!=t.BaseId || hit.NameId!=t.NameId ||
                hit.Monster!=$"m{t.Zone}.{proof.Placement}" || !t.Levels.Contains(proof.Level) ||
                hit.UpdateTick-hit.DeathTick is not (0 or 1) || hit.Counter!=t.Counter ||
                proof.Item!=t.Item || proof.ReportCounter!=t.ReportCounter ||
                proof.Count!=image.Credits[WildKey(t)] || !hit.Vars.SequenceEqual(image.Vars) ||
                p.Next!=(i+1==plan.Length ? 255 : step.Seq)) return false;
        }
        bool Refused(string name)=>ev.Refusals.Any(r=>r.Seq==step.Seq && r.Test==name && r.Reason=="batch-stage-blocked");
        return actions.Length==0 || Refused("direct-kill") && Refused("direct-wild") &&
            (actions.Length<2 || Refused("direct-wild-after-login")) &&
            (actions.Length<plan.Length || Refused("direct-wild-at-report"));
    }

    sealed partial class Session
    {
        void VerifyWildTurnIn(Row row)
        {
            var plan=WildPlan(row.Steps[^2]);
            var image=WildImage(plan,plan.Length);
            var state=Read();
            var raw=state.ClientQuests!.Active[row.Id];
            var current=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==row.Id);
            Require(current.Seq==255 && raw.Seq==255 && raw.WildCredits?.Count==image.Credits.Count &&
                image.Credits.All(k=>raw.WildCredits?.GetValueOrDefault(k.Key)==k.Value) &&
                raw.VarBytes().SequenceEqual(image.Vars) && current.Vars.SequenceEqual(image.Vars) &&
                current.Counters.Count==image.Counters.Count &&
                image.Counters.All(k=>current.Counters.GetValueOrDefault(k.Key)==k.Value) &&
                state.ClientInventory?.All().Any(e=>image.Credits.ContainsKey(e.Stack.ItemId))!=true,
                "field drops changed before turn-in");
        }

        // Use the ordinary map mover for the last stride. Prefer placements
        // with room for a single pull, so each update has one definite source.
        static (FieldSpawn Spawn,Vector3 Start,Vector3 End)? WildApproach(
            FieldTerritory field,WildObjective target,HashSet<long> used)
        {
            var map=field.Map.Collision;
            var mover=map.Mover;
            var candidates=field.Spawns.Where(s=>s.BNpcBaseId==target.BaseId && s.BNpcNameId==target.NameId &&
                target.Levels.Contains(s.Level) && s.InstanceId>0 && !used.Contains(s.InstanceId) &&
                s.Id==$"m{target.Zone}.{s.InstanceId}" && s.StatSource.Contains("estimated senses"))
                .OrderByDescending(s=>field.Spawns.Where(m=>m.Id!=s.Id)
                    .Select(m=>Vector3.DistanceSquared(m.Home,s.Home)).DefaultIfEmpty(float.MaxValue).Min())
                .ThenBy(s=>s.InstanceId);
            foreach(var spawn in candidates)
            for(int j=0;j<16;j++)
            {
                float angle=j*MathF.Tau/16;
                var dir=new Vector3(MathF.Cos(angle),0,MathF.Sin(angle));
                if(FieldTerritory.Stand(map,spawn.Home+dir*6.8f,2,2) is not {} start ||
                    !mover.CanStandAt(start) || FieldTerritory.Stand(map,start) is not {} stable ||
                    Vector3.DistanceSquared(start,stable)>.02f) continue;
                var end=mover.Move(start,-1.65f*dir).Position;
                var eye=Vector3.UnitY*1.4f;
                if(mover.CanStandAt(end) && Vector3.DistanceSquared(end,spawn.Home)<35f &&
                    map.World.HasLineOfSight(end+eye,spawn.Home+eye)) return (spawn,start,end);
            }
            return null;
        }

        string? FightWild(Row row,Stage step,int following,Evidence ev)
        {
            var actor=Id;
            var plan=WildPlan(step);
            var used=new HashSet<long>();
            Require(following==255 && ev.Accepted && visited.Contains(actor) &&
                quests.Find(row.Id)?.Step(step.Seq) is {Type:"batch-wild"} &&
                !runs.QuestFieldSpawns(Operation()).Any(s=>s.QuestId==row.Id),"unverified wild stage");

            FieldWorldView View()
            {
                var view=fields.View(Read(),Field<long>(host,"tick"))
                    ?? throw new InvalidDataException("left wild field");
                Require(actor==Id && view.Self.Id==actor && !view.Self.Down && view.Self.Health>0 &&
                    view.TerritoryId==Zone && !host.InDuty && !fields.InQuestBattle(actor),"lost wild actor");
                return view;
            }

            void CheckJournal(int done,JsonObject? entry=null)
            {
                int seq=done==plan.Length ? following : step.Seq;
                var image=WildImage(plan,done);
                var career=Read();
                var log=career.ClientQuests!;
                var raw=log.Active[row.Id];
                var sync=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==row.Id);
                Require(Id==actor && raw.Seq==seq && sync.Seq==seq && raw.BatchVersion==1 &&
                    !career.RewardedQuestIds.Contains(row.Id) && !log.Completed.Contains(row.Id) &&
                    raw.Credited is not {Count:>0} && sync.BatchSeen is not {Length:>0} &&
                    (raw.WildCredits?.Count??0)==image.Credits.Count &&
                    image.Credits.All(k=>raw.WildCredits?.GetValueOrDefault(k.Key)==k.Value) &&
                    raw.VarBytes().SequenceEqual(image.Vars) && sync.Vars.SequenceEqual(image.Vars) &&
                    raw.Counters.Count==image.Counters.Count && sync.Counters.Count==image.Counters.Count &&
                    image.Counters.All(k=>raw.Counters.GetValueOrDefault(k.Key)==k.Value &&
                        sync.Counters.GetValueOrDefault(k.Key)==k.Value),
                    $"wild journal mismatch {row.Id}/{done} seq={raw.Seq} vars={string.Join(',',raw.VarBytes())}");
                if(entry==null) return;
                Require((int?)entry["quest"]==row.Id && (int?)entry["seq"]==seq &&
                    entry["batchSeen"]?.AsArray() is not {Count:>0} &&
                    entry["vars"]!.AsArray().Select(v=>(int)v!).SequenceEqual(image.Vars) &&
                    entry["counters"] is JsonObject counters && counters.Count==image.Counters.Count &&
                    image.Counters.All(k=>(int?)counters[k.Key]==k.Value),"wild wire counters differ");
            }

            void Relog(int done,long placement)
            {
                var before=Ledger(Read());
                RelogFixture();
                var state=Act(new JsonObject {["type"]="quest-sync"}).Single(f=>(string?)f["type"]=="quest-state");
                var entry=state["active"]!.AsArray().Single(n=>(int?)n!["quest"]==row.Id)!.AsObject();
                Require(actor==Id && Ledger(Read())==before,"wild credit changed on relog");
                CheckJournal(done,entry);
                DenyManualDefeat(row,step,ev,placement,"wild",
                    done==plan.Length ? "direct-wild-at-report" : "direct-wild-after-login");
            }

            // Observe Bridge output and the authoritative field receipt for the
            // same life. No direct quest mutation or death injection is used.
            string? Attack(int index,FieldSpawn spawn,FieldMonsterView live)
            {
                var t=plan[index];
                var at=Feet;
                var point=new Vector3((float)live.X,(float)live.Y,(float)live.Z);
                var distance=Vector3.Distance(at,point);
                Require(live is {QuestSpawn:null,Health:>0} && live.BNpcNameId==t.NameId &&
                    live.BNpcBaseId==t.BaseId && live.Level==spawn.Level && distance<=12 &&
                    live.Id==spawn.Id && !View().RecentKills.Any(k=>k.MonsterId==live.Id && k.Generation==live.Generation),
                    "wrong wild target");
                DenyManualDefeat(row,step,ev,spawn.InstanceId,"kill","direct-kill");
                DenyManualDefeat(row,step,ev,spawn.InstanceId,"wild","direct-wild");
                FieldParty(true);
                Act(new JsonObject {["type"]="player-target",["target"]=live.Id});
                var started=View();
                Require(started.Self.AutoBattle && started.Self.Companions &&
                    started.Monsters.Any(m=>m.Id==live.Id && m.Generation==live.Generation &&
                        m.State=="engaged" && m.Health>0),"wild target not engaged");
                long damage=0;
                for(int n=0;n<150*CombatWorld.TicksPerSecond;n++)
                {
                    host.Tick();
                    bool dead=false;
                    JsonObject? update=null;
                    foreach(var line in host.Drain())
                    {
                        if(line.Contains("field receipt",StringComparison.Ordinal))
                            Console.WriteLine("WILD_HOST "+line);
                        if(!line.Contains("\"quest-update\"",StringComparison.Ordinal) &&
                            !line.Contains("\"death\"",StringComparison.Ordinal) &&
                            !(line.Contains("\"effect\"",StringComparison.Ordinal) && line.Contains(live.Id,StringComparison.Ordinal)))
                            continue;
                        var m=JsonNode.Parse(line)!.AsObject();
                        switch((string?)m["type"])
                        {
                            case "effect" when (string?)m["source"]==actor && (string?)m["target"]==live.Id &&
                                (bool?)m["heal"]==false && (int?)m["amount"]>0:
                                damage+=(int)m["amount"]!;
                                break;
                            case "death":
                                Require((string?)m["id"]!=actor,"wild player down");
                                if((string?)m["id"]!=live.Id) break;
                                Require(!dead,"duplicate wild death");
                                dead=true;
                                break;
                            case "quest-update":
                                Require(dead && update==null && m["hunt"]?.GetValue<long>()==spawn.InstanceId &&
                                    m["wild"] is JsonArray binding &&
                                    binding.Select(v=>(int)v!).SequenceEqual([t.BaseId,t.NameId,live.Level]) &&
                                    m["reward"]==null && (bool?)m["completeFlag"]!=true,"unmatched wild update");
                                update=m["entry"]!.AsObject();
                                break;
                        }
                    }
                    if(!dead) continue;
                    var end=View();
                    var receipt=end.RecentKills.Single(k=>k.MonsterId==live.Id && k.Generation==live.Generation);
                    Require(update!=null && damage>0 && receipt.TerritoryId==t.Zone && receipt.Level==live.Level &&
                        receipt.BNpcNameId==t.NameId && end.ServerTick-receipt.Tick is 0 or 1 && used.Add(spawn.InstanceId),
                        $"missing wild credit {row.Id}/{live.Id} damage={damage} update={update!=null}");
                    CheckJournal(index+1,update);
                    var image=WildImage(plan,index+1);
                    var proof=new WildProof(spawn.InstanceId,live.Level,t.Item,t.ReportCounter,image.Credits[WildKey(t)],damage);
                    var defeat=new Defeat(0,0,t.BaseId,t.NameId,live.Id,live.Generation,receipt.Tick,end.ServerTick,
                        t.Counter,[],image.Vars,proof);
                    int next=index+1==plan.Length ? following : step.Seq;
                    ev.Progress.Add(new(step.Seq,step.Op,Zone,t.BaseId,next,Math.Round(distance,3),[],
                        [at.X,at.Y,at.Z],Math.Round(lastWalk,3),defeat));
                    lastWalk=0;
                    Console.WriteLine($"MSQ WILD {row.Id}/{step.Seq} {live.Id} life={live.Generation} " +
                        $"damage={damage} item={t.Item} count={proof.Count}/{t.Quantity} next={next}");
                    return null;
                }
                return "wild-combat-timeout";
            }

            CheckJournal(0);
            for(int i=0;i<plan.Length;i++)
            {
                var t=plan[i];
                ev.StoppedZone=t.Zone;
                if(!fields.IsField(t.Zone)) return "wild-field-unavailable";
                var field=fields.Territories[t.Zone];
                if(WildApproach(field,t,used) is not {} leg) return "wild-no-approach";
                Require(actor==Id && !host.Auto && !host.InDuty && !fields.InQuestBattle(actor),"busy wild fixture");
                var start=leg.Start;
                if(arrive.Invoke(host,[t.Zone,(double)start.X,(double)start.Y,(double)start.Z,0d,
                    "msq wild approach"]) is not true) return "wild-travel-refused";
                host.Drain();
                Ready();
                if(Zone!=t.Zone || actor!=Id || !fields.Present(actor) || !(Vector3.Distance(Feet,start)<.3f))
                    return "wild-wrong-landing";
                var before=Feet;
                Act(new JsonObject {["type"]="pos",["x"]=(double)leg.End.X,["y"]=(double)leg.End.Y,
                    ["z"]=(double)leg.End.Z,["rot"]=0d});
                lastWalk=Vector3.Distance(before,Feet);
                if(lastWalk<.5 || Zone!=t.Zone || actor!=Id || !(Vector3.Distance(Feet,leg.End)<.3f) ||
                    !(Vector3.DistanceSquared(Feet,leg.Spawn.Home)<36f)) return "wild-walk-refused";
                FieldMonsterView? live=null;
                for(int frame=0;frame<12 && live==null;frame++)
                {
                    host.Tick();
                    Require(!host.Drain().Any(line=>line.Contains("\"quest-update\"",StringComparison.Ordinal) ||
                        line.Contains("\"death\"",StringComparison.Ordinal)),"wild progress before attack");
                    var view=View();
                    if(!view.Self.Loading) live=view.Monsters.SingleOrDefault(m=>m.Id==leg.Spawn.Id);
                }
                if(live==null) return "wild-placement-invisible";
                CheckJournal(i);
                try
                {
                    if(Attack(i,leg.Spawn,live) is {} problem) return problem;
                }
                finally
                {
                    if(host.Auto) FieldParty(false);
                }
                if(i==0 || i+1==plan.Length) Relog(i+1,leg.Spawn.InstanceId);
                if(i==0 && plan.Length>1)
                {
                    var report=row.Steps[^1];
                    if(Place(report.Sites.Single()) is {} failure) return failure;
                    Deny(row,report,ev,"unfinished-hunt");
                    CheckJournal(1);
                }
            }
            Require(used.Count==plan.Length && ValidWildDefeats(step,ev),"missing wild completion");
            return null;
        }
    }
}
