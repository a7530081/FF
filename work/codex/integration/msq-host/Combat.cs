using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Server;

internal static partial class Probe
{
    sealed record Defeat(int Range,int Wave,int Base,int NameId,string Monster,int Generation,long DeathTick,
        long UpdateTick,string Counter,int[] BatchSeen,int[] Vars,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        WildProof? Wild=null);

    static bool CombatStage(int id,Stage step)
    {
        if(step.Op=="wild") return id>0 && WildStage(step);
        if(step.Objectives!=null) return false;
        if(step is not {Op:"kill",Counter:null,Departure:null,Block:"",Sites.Length:>0}) return false;
        if (id<=0 || step.Seq is <=0 or >=255 || step.Sites.Length>8) return false;
        var sites=step.Sites;
        var triggers=step.Triggers??[];
        if(step.Triggers is {Length:0 or >3} ||
            step.HuntGroupCounter!=(triggers.Length>1 ? "UI8AH" : null)) return false;
        if(triggers.Length>0)
        {
            if(triggers.Length!=triggers.Select(t=>t.Instance).Distinct().Count() ||
                triggers.Length!=triggers.Select(t=>t.Actor).Distinct().Count() ||
                triggers.Any(t=>t is not {Kind:"eobj",Actor:>0,Instance:>0,Position.Length:3,
                    Scenes:[>0,_],Clips:[],Fade:false,Enemy:null,Move:null,Flag:null,EventAction:0,EventItem:0,SnipeScene:0} ||
                    t.Scenes[1]!=t.Scenes[0]+1 || t.Territory!=sites[0].Territory || !float.IsFinite(t.Point.LengthSquared()) ||
                    sites.Any(s=>s.Instance==t.Instance))) return false;
            if(triggers.SelectMany(t=>t.Scenes).Distinct().Count()!=triggers.Length*2 ||
                !triggers.Select(t=>t.Instance).ToHashSet().SetEquals(sites.Select(s=>s.Enemy?.Range??0)) ||
                sites.Select(s=>s.Enemy?.Counter).Distinct().Count()!=triggers.Length ||
                sites.Any(s=>s.Enemy is not {Wave:1,Radius:6,Center.Length:3,Counter:"UI8AL" or "UI8BL" or "UI8BH" or ""} e ||
                    e.Counter=="" && (triggers.Length!=1 || sites.Length!=2) ||
                    !triggers.Any(t=>t.Instance==e.Range && t.Scenes[^1]==e.Scene && t.Point==e.Origin))) return false;
        }
        return sites.Select(s=>s.Instance).Distinct().Count()==sites.Length &&
            sites.All(s=>s is {Kind:"enemy",Actor:>0,Instance:>0,Territory:>0,Position.Length:3,
                Scenes:[],Clips:[],Fade:false,Move:null,EventItem:0,EventAction:0,
                Enemy:{NameId:>0,Range:>0,Center.Length:3,Radius:>0,Wave:>=1 and <=8} e} &&
                s.Territory==sites[0].Territory && float.IsFinite(s.Point.LengthSquared()) && float.IsFinite(e.Origin.LengthSquared()) &&
                float.IsFinite(e.Radius) && (e.Counter is "" or "UI8AL" or "UI8BH" ||
                    triggers.Length>0 && e.Counter=="UI8BL")) &&
            sites.Select(s=>s.Enemy!).GroupBy(e=>e.Range).All(g=>
                g.Select(e=>e.Wave).Distinct().Order().SequenceEqual(Enumerable.Range(1,g.Max(e=>e.Wave))) &&
                g.All(e=>e.Origin==g.First().Origin &&
                    e.Radius==g.First().Radius && e.Counter==g.First().Counter && e.Scene==g.First().Scene));
    }

    static IEnumerable<(int Seq,string Op)> EncounterActions(Stage step)
    {
        if(step.Op=="wild")
        {
            foreach(var target in step.Objectives!)
                for(int n=0;n<target.Quantity;n++) yield return (step.Seq,step.Op);
            yield break;
        }
        foreach(var area in step.Sites.GroupBy(s=>s.Enemy!.Range))
        {
            if(step.Triggers is {Length:>0}) yield return (step.Seq,"interact");
            foreach(var _ in area) yield return (step.Seq,"kill");
        }
    }

    static bool ValidDefeats(Stage step,Evidence ev)
    {
        if(step.Op=="wild") return ValidWildDefeats(step,ev);
        var actions=ev.Progress.Where(p=>p.Seq==step.Seq).ToArray();
        var planned=EncounterActions(step).ToArray();
        if(!actions.Select(p=>(p.Seq,p.Op)).SequenceEqual(planned.Take(actions.Length)) ||
            ev.Paid && actions.Length!=planned.Length) return false;
        var triggers=step.Triggers??[];
        var seen=new HashSet<int>();
        var kills=new HashSet<int>();
        int current=0;
        foreach(var p in actions)
        {
            if(!seen.Add(p.Instance)) return false;
            if(p.Op=="interact")
            {
                if(p.Kill!=null || p.Next!=step.Seq || !(p.Distance<=6) ||
                    !triggers.Any(t=>t.Instance==p.Instance && t.Territory==p.Zone && t.Scenes.SequenceEqual(p.Scenes)))
                    return false;
                current=p.Instance;
                continue;
            }
            if(p.Kill is not {Wild:null} hit || !kills.Add(p.Instance) || triggers.Length>0 && current!=hit.Range ||
                !step.Sites.Any(s=>s.Instance==p.Instance && s.Actor==hit.Base && s.Territory==p.Zone &&
                    s.Enemy is {} enemy && enemy.NameId==hit.NameId && enemy.Range==hit.Range && enemy.Wave==hit.Wave))
                return false;
            if(kills.Count<step.Sites.Length ? p.Next!=step.Seq || !hit.BatchSeen.SequenceEqual(seen.Order()) :
                p.Next==step.Seq || hit.BatchSeen.Length!=0) return false;
        }
        bool Refused(string name)=>ev.Refusals.Any(r=>r.Seq==step.Seq && r.Test==name);
        return (kills.Count==0 || Refused("direct-kill")) && (triggers.Length==0 || actions.Length==0 ||
            Refused("repeat-trigger") && Refused("wrong-trigger") && Refused("missing-trigger-scene") &&
            (!ev.Paid || Refused("repeat-trigger-after-login")));
    }

    sealed partial class Session
    {
        // Cross the actual Level 49 boundary on foot. The ordinary isolated
        // travel helper is used only for the approach from outside the sphere.
        string? EnterRange(Row row,int territory,EnemySpec range)
        {
            if(!fields.IsField(territory) || world.Map(territory) is not {} map) return "field-unavailable";
            var origin=range.Origin;
            var mover=map.Collision.Mover;
            for(int j=0;j<24;j++)
            {
                var angle=MathF.Tau*j/24;
                var direction=new Vector3(MathF.Cos(angle),0,MathF.Sin(angle));
                if(FieldTerritory.Stand(map.Collision,origin+direction*(range.Radius+1),3,5) is not {} outside ||
                    !mover.CanStandAt(outside) || Vector3.Distance(outside,origin)<=range.Radius ||
                    FieldTerritory.Stand(map.Collision,outside) is not {} stable ||
                    Vector3.DistanceSquared(stable,outside)>.02f) continue;
                var path=new List<Vector3>();
                var point=outside;
                for(int i=0;i<12;i++)
                {
                    var delta=origin-point;
                    delta.Y=0;
                    if(delta.LengthSquared()<.25f) break;
                    var next=mover.Move(point,Vector3.Normalize(delta)*Math.Min(1.4f,delta.Length())).Position;
                    if(!mover.CanStandAt(next) || Vector3.DistanceSquared(point,next)<.04f) break;
                    path.Add(next);
                    point=next;
                }
                if(path.Count==0 || !(Vector3.Distance(origin,point)<range.Radius*.8f)) continue;
                var actor=Id;
                Require(!host.Auto && !host.InDuty && !fields.InQuestBattle(actor),"busy field fixture");
                if(arrive.Invoke(host,[territory,(double)outside.X,(double)outside.Y,(double)outside.Z,0d,
                    "msq field approach"]) is not true) return "field-travel-refused";
                host.Drain();
                Ready();
                Require(Zone==territory && Id==actor && fields.Present(actor) &&
                    Vector3.Distance(Feet,origin)>range.Radius && Vector3.Distance(Feet,outside)<.3f,
                    "invalid field approach");
                // Wait for the field to load before testing that an outside
                // position is insufficient. No quest-spawn API is called here.
                for(int frame=0;frame<2;frame++)
                {
                    host.Tick();
                    Require(!host.Drain().Any(line=>line.Contains("\"quest-update\"",StringComparison.Ordinal)),
                        "credit outside event range");
                }
                Require(!fields.QuestMonsters(actor).Any(m=>m.State!="Dead" &&
                    m.Id.StartsWith($"qq{row.Id}.",StringComparison.Ordinal)),"enemy outside event range");
                Act(new JsonObject {["type"]="command",["name"]="recruit"});
                Act(new JsonObject {["type"]="command",["name"]="auto on"});
                lastWalk=0;
                foreach(var end in path)
                {
                    var start=Feet;
                    Act(new JsonObject {["type"]="pos",["x"]=(double)end.X,["y"]=(double)end.Y,
                        ["z"]=(double)end.Z,["rot"]=0d});
                    if(actor!=Id || Zone!=territory || !(Vector3.Distance(Feet,end)<.3f)) return "field-walk-refused";
                    lastWalk+=Vector3.Distance(start,Feet);
                }
                Require(host.Auto && Vector3.Distance(origin,Feet)<range.Radius,"missed event range");
                return null;
            }
            return "field-no-approach";
        }

        void DenyKill(Row row,Stage step,Evidence ev,Site site)
            => DenyManualDefeat(row,step,ev,site.Instance,"kill","direct-kill");

        void FieldParty(bool on)
        {
            Act(new JsonObject {["type"]="command",["name"]=on ? "recruit" : "auto off"});
            Act(new JsonObject {["type"]="command",["name"]=on ? "auto on" : "disband"});
            Require(host.Auto==on,"unexpected field auto state");
        }

        void DenyManualDefeat(Row row,Stage step,Evidence ev,long instance,string op,string test)
        {
            var before=Ledger(Read());
            var message=new JsonObject {["type"]="quest-op",["op"]=op,["questId"]=row.Id,
                ["seq"]=step.Seq,["instance"]=instance,["result"]=1};
            if(op=="kill") message["count"]=1;
            var reply=Send(message);
            var reason=Reason(reply);
            Require((bool?)reply["accepted"]==false && reason=="batch-stage-blocked" &&
                reply["reward"]==null && reply["entry"]==null && (bool?)reply["completeFlag"]!=true &&
                !lastFrames.Any(m=>(string?)m["type"]=="quest-update") && Ledger(Read())==before,
                test+" accepted or wrong refusal "+reason);
            ev.Refusals.Add(new(test,step.Seq,reason,null));
        }

        // Incoming death notifications and quest-update entries are issued in
        // combat-event order. Check the field receipt and every intermediate
        // journal image before comparing the last one with persisted progress.
        string? Fight(Row row,Stage step,int following,Evidence ev)
        {
            Require(CombatStage(row.Id,step) && following>step.Seq,"invalid combat step");
            if(step.Op=="wild") return FightWild(row,step,following,ev);
            var actor=Id;
            var prefix=$"qq{row.Id}.";
            var triggers=step.Triggers??[];
            if(triggers.Length!=0)
                Require(quests.Find(row.Id)?.Step(step.Seq) is {Type:"batch-kill"} projected &&
                    projected.TargetEobjs.SequenceEqual(triggers.Select(t=>t.Actor)) &&
                    projected.TargetEobjPlacements.SetEquals(triggers.Select(t=>(t.Actor,t.Instance))),
                    "wrong trigger projection");
            var opened=new HashSet<int>();
            var credited=new HashSet<int>();
            bool resumed=false;
            var alive=new Dictionary<string,(Site Site,int Generation)>(StringComparer.Ordinal);
            var expected=new int[6];
            var pending=Array.Empty<int>();
            int next=step.Seq;
            void UpdateExpected()
            {
                expected=new int[6];
                pending=next==step.Seq ? opened.Concat(credited).Order().ToArray() : [];
                if(next!=step.Seq) return;
                foreach(var hit in step.Sites.Where(s=>credited.Contains(s.Instance)))
                {
                    if(hit.Enemy!.Counter=="UI8AL") expected[0]++;
                    if(hit.Enemy!.Counter=="UI8BL") expected[1]++;
                    if(hit.Enemy!.Counter=="UI8BH") expected[1]+=16;
                }
                if(step.HuntGroupCounter=="UI8AH")
                    expected[0]+=16*step.Sites.GroupBy(s=>s.Enemy!.Range).Count(g=>g.All(s=>credited.Contains(s.Instance)));
            }

            void CheckEntry(JsonObject entry)
            {
                Require((int?)entry["quest"]==row.Id && (int?)entry["seq"]==next &&
                    (entry["batchSeen"]?.AsArray().Select(v=>(int)v!).ToArray()??[]).SequenceEqual(pending) &&
                    entry["vars"]!.AsArray().Select(v=>(int)v!).SequenceEqual(expected) &&
                    ((int?)entry["counters"]?["UI8AL"]??0)==(expected[0]&15) &&
                    ((int?)entry["counters"]?["UI8AH"]??0)==expected[0]/16 &&
                    ((int?)entry["counters"]?["UI8BL"]??0)==(expected[1]&15) &&
                    ((int?)entry["counters"]?["UI8BH"]??0)==expected[1]/16,"incorrect field quest update");
            }

            void Journal()
            {
                var career=Read();
                var journal=career.ClientQuests!;
                var raw=journal.Active[row.Id];
                var sync=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==row.Id);
                Require(actor==Id && raw.Seq==next && sync.Seq==next && !career.RewardedQuestIds.Contains(row.Id) &&
                    !journal.Completed.Contains(row.Id) && raw.VarBytes().SequenceEqual(expected) &&
                    sync.Vars.SequenceEqual(expected) && (sync.BatchSeen??[]).SequenceEqual(pending) &&
                    (raw.Credited?.Select(k=>(int)(k & int.MaxValue)).Order().ToArray()??[]).SequenceEqual(pending) &&
                    (pending.Length==0 || raw.Credited?.SetEquals(step.Sites.Concat(triggers)
                        .Where(s=>pending.Contains(s.Instance)).Select(s=>((long)s.Actor<<32)|(uint)s.Instance))==true),
                    "field credit differs from journal");
            }

            void Pulse(Site[] wave)
            {
                host.Tick();
                var lines=host.Drain();
                if(lines.Count==0) return;
                var deaths=new List<string>();
                var updates=new List<(int? Row,JsonObject Entry)>();
                foreach(var line in lines)
                {
                    if(!line.Contains("\"quest-update\"",StringComparison.Ordinal) &&
                       !line.Contains("\"death\"",StringComparison.Ordinal) &&
                       !(line.Contains("\"spawn\"",StringComparison.Ordinal) && line.Contains(prefix,StringComparison.Ordinal)))
                        continue;
                    var message=JsonNode.Parse(line)!.AsObject();
                    var type=(string?)message["type"];
                    if(type=="quest-update")
                    {
                        var entry=message["entry"]!.AsObject();
                        Require((int?)entry["quest"]==row.Id && message["reward"]==null &&
                            (bool?)message["completeFlag"]!=true,"unexpected quest update in combat");
                        updates.Add(((int?)message["hunt"],entry));
                        continue;
                    }
                    var id=(string?)message["id"];
                    Require(type!="death" || id!=actor,"field player down");
                    if(id==null || !id.StartsWith(prefix,StringComparison.Ordinal)) continue;
                    if(type=="spawn")
                    {
                        var parts=id.Split('.');
                        Require(parts.Length==4 && int.TryParse(parts[1],out int sequence) && sequence==step.Seq &&
                            long.TryParse(parts[3],out _),
                            "unexpected quest spawn key");
                        var site=wave.Single(s=>s.Instance.ToString()==parts[2]);
                        Require(!credited.Contains(site.Instance) && (int?)message["bnpcName"]==site.Enemy!.NameId &&
                            (int?)message["bnpcBase"]==site.Actor && (int?)message["hp"]>0 &&
                            alive.TryAdd(id,(site,(int)message["generation"]!)),"duplicate or wrong field spawn");
                    }
                    if(type=="death") deaths.Add(id);
                }
                Require(deaths.Count==updates.Count,"death and credit count differ");
                if(deaths.Count==0) return;
                var tick=Field<long>(host,"tick");
                var view=fields.View(Read(),tick)??throw new InvalidDataException("left combat field");
                Require(view.TerritoryId==step.Sites[0].Territory && view.Self.Id==actor && !view.Self.Down,"combat actor changed");
                for(int i=0;i<deaths.Count;i++)
                {
                    var id=deaths[i];
                    var (layout,entry)=updates[i];
                    Require(alive.Remove(id,out var victim),"death without a live spawn");
                    var site=victim.Site;
                    var enemy=site.Enemy!;
                    var receipt=view.RecentKills.Single(k=>k.MonsterId==id && k.Generation==victim.Generation);
                    Require(layout==site.Instance && receipt.TerritoryId==site.Territory && receipt.BNpcNameId==enemy.NameId &&
                        tick-receipt.Tick is 0 or 1 && credited.Add(site.Instance),"unconfirmed or repeated field kill");
                    next=credited.Count==step.Sites.Length ? following : step.Seq;
                    UpdateExpected();
                    CheckEntry(entry);
                    var at=Feet;
                    var kill=new Defeat(enemy.Range,enemy.Wave,site.Actor,enemy.NameId,id,victim.Generation,
                        receipt.Tick,tick,enemy.Counter,pending,expected);
                    ev.Progress.Add(new(step.Seq,step.Op,Zone,site.Instance,next,
                        Math.Round(Vector3.Distance(site.Point,at),3),site.Scenes,[at.X,at.Y,at.Z],Math.Round(lastWalk,3),kill));
                    lastWalk=0;
                }
                Journal();
            }

            // Before and after relog, compare the host's complete set of requested
            // placements. A hidden, unvisited group must not even be queued.
            bool Placements(Site[] wanted)
            {
                var requested=runs.QuestFieldSpawns(Operation()).Where(s=>s.QuestId==row.Id &&
                    s.TodoIndex==step.Seq).ToArray();
                Require(requested.Select(s=>s.LayoutInstanceId).Order().SequenceEqual(
                    wanted.Select(s=>(long)s.Instance).Order()),"unexpected field spawn request");
                foreach(var site in wanted)
                {
                    var spec=site.Enemy!;
                    var placed=requested.Single(s=>s.LayoutInstanceId==site.Instance);
                    if(placed.TriggerPosition is not {} p || new Vector3(p.X,p.Y,p.Z)!=spec.Origin ||
                        placed.TriggerRadius!=spec.Radius || placed.TerritoryId!=site.Territory ||
                        placed.BNpcBaseId!=site.Actor || placed.BNpcNameId!=spec.NameId)
                    {
                        Console.WriteLine($"FIELD {row.Id}/{step.Seq} detached={placed.TriggerPosition} expected={spec.Origin}");
                        return false;
                    }
                }
                return true;
            }

            void NoSpawn()
            {
                for(int frame=0;frame<2;frame++)
                {
                    host.Tick();
                    Require(!host.Drain().Any(line=>line.Contains("\"quest-update\"",StringComparison.Ordinal) ||
                        line.Contains("\"spawn\"",StringComparison.Ordinal) && line.Contains(prefix,StringComparison.Ordinal)),
                        "quest activity without a trigger");
                }
                Require(fields.Present(actor) && fields.View(Read(),Field<long>(host,"tick"))?.Self.Loading==false &&
                    !fields.QuestMonsters(actor).Any(m=>m.State!="Dead" && m.Id.StartsWith(prefix,StringComparison.Ordinal)),
                    "field not ready or premature enemy");
                Journal();
            }

            // Between groups let normal server ticks restore health outside
            // the next trigger radius. Never heal or revive a downed actor here.
            void RestBetweenGroups()
            {
                Require(!host.Auto && alive.Count==0 && Placements([]),"rest with outstanding enemies");
                for(int seconds=0;seconds<=33;seconds++)
                {
                    var view=fields.View(Read(),Field<long>(host,"tick"))
                        ?? throw new InvalidDataException("left field during rest");
                    Require(view.Self.Id==actor && !view.Self.Down && view.Self.Health>0,"down during hunt rest");
                    if(!view.InCombat && view.Self.Health==view.Self.MaxHealth)
                    {
                        Console.WriteLine($"MSQ HUNT rest quest={row.Id} groups={opened.Count} seconds={seconds} hp={view.Self.Health}");
                        Journal();
                        return;
                    }
                    if(seconds<33)
                        for(int n=0;n<CombatWorld.TicksPerSecond;n++) Pulse([]);
                }
                throw new InvalidDataException("field recovery timed out");
            }

            string? Trigger(Site site,Site[] wave)
            {
                if(!fields.IsField(site.Territory)) return "field-unavailable";
                var action=new Stage(step.Seq,"interact",[site],"");
                if(Place(site,true) is {} far) return far;
                if(triggers.Length==3 && opened.Count>0) RestBetweenGroups();
                Deny(row,action,ev,"outside-range");
                if(Place(site) is {} near) return near;
                NoSpawn();
                DenyKill(row,step,ev,wave[0]);
                Deny(row,action,ev,"wrong-instance",m=>m["instance"]=wave[0].Instance);
                Deny(row,action,ev,"wrong-trigger",m=>m["eobj"]=site.Actor+1);
                Deny(row,action,ev,"cancelled",m=>m["result"]=0);
                Deny(row,action,ev,"missing-trigger-scene",m=>m["scenes"]=new JsonArray(site.Scenes[^1]));
                Deny(row,action,ev,"fabricated-count",m=>m["count"]=wave.Length);
                Require(Placements([]),"unopened group queued");
                var at=Feet;
                var reply=SendStage(row,action);
                Require((bool?)reply["accepted"]==true && (bool?)reply["completeFlag"]!=true &&
                    reply["reward"]==null && Zone==site.Territory && Feet==at && opened.Add(site.Instance),
                    "object trigger refused or changed location "+Reason(reply));
                UpdateExpected();
                CheckEntry(reply["entry"]!.AsObject());
                Journal();
                Deny(row,action,ev,"repeat-trigger");
                ev.Progress.Add(new(step.Seq,action.Op,Zone,site.Instance,step.Seq,
                    Math.Round(Vector3.Distance(site.Point,at),3),site.Scenes,[at.X,at.Y,at.Z],Math.Round(lastWalk,3)));
                lastWalk=0;
                if(!Placements(wave)) return "field-trigger-mismatch";
                FieldParty(true);
                return null;
            }

            string? LoadWave(Site[] wave,int issueCount)
            {
                for(int n=0;n<12 && alive.Count<wave.Length;n++) Pulse(wave);
                var monsters=fields.QuestMonsters(actor).Where(m=>m.State!="Dead" &&
                    m.Id.StartsWith(prefix,StringComparison.Ordinal)).ToArray();
                if(fields.QuestSpawnIssues.Count!=issueCount) return "field-spawn-failed";
                if(alive.Count==0)
                {
                    var desired=runs.QuestFieldSpawns(Operation()).Where(s=>s.QuestId==row.Id).ToArray();
                    var tick=Field<long>(host,"tick");
                    var view=fields.View(Read(),tick);
                    Console.WriteLine($"FIELD {row.Id}/{step.Seq} missing actors={monsters.Length} pending={desired.Length} " +
                        $"positions={string.Join(',',desired.Select(s=>s.LayoutInstanceId))} feet={Feet} center={wave[0].Enemy!.Origin} " +
                        $"tick={tick} mounted={view?.Self.MountId} loading={view?.Self.Loading}");
                    return "field-wave-missing";
                }
                Require(alive.Values.Select(v=>v.Site.Instance).Order().SequenceEqual(
                    wave.Select(s=>s.Instance).Order()) && monsters.Length==wave.Length &&
                    monsters.All(m=>alive.TryGetValue(m.Id,out var live) && m.BNpcNameId==live.Site.Enemy!.NameId),
                    "field wave membership");
                if(triggers.Length==3)
                {
                    var view=fields.View(Read(),Field<long>(host,"tick"))
                        ?? throw new InvalidDataException("missing hunt party");
                    Require(view.Self.Id==actor && view.Self.Companions &&
                        view.Companions.Any(c=>c.JobId=="WAR" && c.Health>0) &&
                        view.Companions.Any(c=>c.JobId=="WHM" && c.Health>0),"missing hunt tank or healer");
                    Console.WriteLine($"MSQ HUNT ready quest={row.Id} group={opened.Count} hp={view.Self.Health}/{view.Self.MaxHealth} allies={string.Join(',',view.Companions.Select(c=>c.JobId))}");
                }
                Journal();
                DenyKill(row,step,ev,wave[0]);
                return null;
            }

            string? Rejoin(Site trigger,Site[] wave,int issueCount)
            {
                var survivors=wave.Where(s=>!credited.Contains(s.Instance)).ToArray();
                Require(survivors.Length>0 && (survivors.Length<wave.Length || wave.Length==1 && opened.Contains(trigger.Instance)) &&
                    alive.Values.Select(m=>m.Site.Instance).Order().SequenceEqual(survivors.Select(s=>s.Instance).Order()),
                    "no active group to restore");
                var old=alive.Keys.ToHashSet();
                FieldParty(false);
                var before=Ledger(Read());
                RelogFixture();
                var state=Act(new JsonObject {["type"]="quest-sync"}).Single(f=>(string?)f["type"]=="quest-state");
                CheckEntry(state["active"]!.AsArray().Single(e=>(int?)e!["quest"]==row.Id)!.AsObject());
                Require(Id==actor && Ledger(Read())==before && Placements(survivors),"relogin changed field credit");
                alive.Clear();
                // Reject replay while out of combat. Leave the sphere, then
                // return without issuing any interaction on the fresh approach.
                if(Place(trigger) is {} first) return first;
                Deny(row,new Stage(step.Seq,"interact",[trigger],""),ev,"repeat-trigger-after-login");
                if(Place(trigger,true) is {} far) return far;
                NoSpawn();
                if(Place(trigger) is {} near) return near;
                FieldParty(true);
                if(LoadWave(survivors,issueCount) is {} error) return error;
                Require(!old.Overlaps(alive.Keys),"relogin reused the old field actors");
                Console.WriteLine($"MSQ HUNT relog quest={row.Id} trigger={trigger.Instance} remaining={survivors.Length}");
                resumed=true;
                return null;
            }

            Journal();
            if(!Placements(triggers.Length==0 ? step.Sites.Where(s=>s.Enemy!.Wave==1).ToArray() : []))
                return "field-trigger-mismatch";
            foreach(var area in step.Sites.GroupBy(s=>s.Enemy!.Range))
            {
                var issueCount=fields.QuestSpawnIssues.Count;
                try
                {
                    var trigger=triggers.SingleOrDefault(t=>t.Instance==area.Key);
                    var issue=trigger==null ? EnterRange(row,area.First().Territory,area.First().Enemy!) :
                        Trigger(trigger,area.ToArray());
                    if(issue!=null) return issue;
                    foreach(var group in area.GroupBy(s=>s.Enemy!.Wave).OrderBy(g=>g.Key))
                    {
                        var wave=group.ToArray();
                        if(LoadWave(wave,issueCount) is {} missing) return missing;
                        // A single enemy cannot survive a partial clear. Verify the trigger before attacking it.
                        if(trigger!=null && !resumed && wave.Length==1 &&
                            Rejoin(trigger,wave,issueCount) is {} singleError) return singleError;
                        while(alive.Count>0)
                        {
                            var target=alive.Keys.First();
                            // An interaction may spawn a monster just outside the targeting radius.
                            // Close the gap with the real position handler, keeping the active group.
                            for(int n=0;n<8;n++)
                            {
                                var view=fields.View(Read(),Field<long>(host,"tick"));
                                var enemy=view?.Monsters.SingleOrDefault(m=>m.Id==target);
                                if(enemy==null) return "field-target-not-visible";
                                var start=Feet;
                                var gap=new Vector3((float)enemy.X-start.X,0,(float)enemy.Z-start.Z);
                                if(gap.Length()<=FieldWorlds.TargetRadius-.25) break;
                                var mover=world.Map(Zone)!.Collision.Mover;
                                var end=mover.Move(start,Vector3.Normalize(gap)*1.4f).Position;
                                if(!mover.CanStandAt(end) || Vector3.Distance(start,end)<.2f) return "field-target-path";
                                Act(new JsonObject {["type"]="pos",["x"]=(double)end.X,["y"]=(double)end.Y,
                                    ["z"]=(double)end.Z,["rot"]=0d});
                                if(actor!=Id || Zone!=view!.TerritoryId || !(Vector3.Distance(Feet,end)<.3f))
                                    return "field-target-walk-refused";
                                lastWalk+=Vector3.Distance(start,Feet);
                            }
                            Act(new JsonObject {["type"]="player-target",["target"]=target});
                            Require(fields.QuestMonsters(actor).Any(m=>m.Id==target && m.State=="Engaged"),
                                "field target not engaged");
                            var count=alive.Count;
                            for(int n=0;n<150*CombatWorld.TicksPerSecond && alive.Count==count;n++) Pulse(wave);
                            if(alive.Count==count) return "field-combat-timeout";
                            if(trigger!=null && !resumed && alive.Count>0 &&
                                Rejoin(trigger,wave,issueCount) is {} error) return error;
                        }
                    }
                    Journal();
                    if(trigger!=null) Require(Placements([]),"pending actors after group clear");
                }
                finally
                {
                    if(host.Auto) FieldParty(false);
                }
            }
            Require(next==following && credited.Count==step.Sites.Length && opened.Count==triggers.Length &&
                (triggers.Length==0 || resumed) && ValidDefeats(step,ev),
                "missing field completion");
            return null;
        }
    }
}
