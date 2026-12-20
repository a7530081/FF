using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Server;

internal static partial class Probe
{
    sealed record Defeat(int Range,int Wave,int Base,int NameId,string Monster,int Generation,long DeathTick,
        long UpdateTick,string Counter,int[] BatchSeen,int[] Vars);

    static bool CombatStage(int id,Stage step)
    {
        if(step is not {Op:"kill",Counter:null,Departure:null,Block:"",Sites.Length:>0}) return false;
        if (id<=0 || step.Seq is <=0 or >=255 || step.Sites.Length>8) return false;
        var sites=step.Sites;
        return sites.Select(s=>s.Instance).Distinct().Count()==sites.Length &&
            sites.All(s=>s is {Kind:"enemy",Actor:>0,Instance:>0,Territory:>0,Position.Length:3,
                Scenes:[],Clips:[],Fade:false,Move:null,EventItem:0,EventAction:0,
                Enemy:{NameId:>0,Range:>0,Center.Length:3,Radius:>0,Wave:>=1 and <=8} e} &&
                s.Territory==sites[0].Territory && float.IsFinite(s.Point.LengthSquared()) && float.IsFinite(e.Origin.LengthSquared()) &&
                float.IsFinite(e.Radius) && e.Counter is "" or "UI8AL" or "UI8BH") &&
            sites.Select(s=>s.Enemy!).GroupBy(e=>e.Range).All(g=>
                g.Select(e=>e.Wave).Distinct().Order().SequenceEqual(Enumerable.Range(1,g.Max(e=>e.Wave))) &&
                g.All(e=>e.Origin==g.First().Origin &&
                    e.Radius==g.First().Radius && e.Counter==g.First().Counter && e.Scene==g.First().Scene));
    }

    static bool ValidDefeats(Stage step,Evidence ev)
    {
        var kills=ev.Progress.Where(p=>p.Seq==step.Seq && p.Op=="kill").ToArray();
        return kills.Select(k=>k.Instance).Distinct().Count()==kills.Length &&
            kills.All(k=>k.Kill is {} hit && step.Sites.Any(s=>s.Instance==k.Instance && s.Actor==hit.Base &&
                s.Enemy is {} enemy && enemy.NameId==hit.NameId && enemy.Range==hit.Range && enemy.Wave==hit.Wave)) &&
            (!ev.Paid || kills.Length==step.Sites.Length) &&
            (kills.Length==0 || ev.Refusals.Any(r=>r.Seq==step.Seq && r.Test=="direct-kill"));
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
        {
            var before=Ledger(Read());
            var reply=Send(new JsonObject {["type"]="quest-op",["op"]="kill",["questId"]=row.Id,
                ["seq"]=step.Seq,["instance"]=site.Instance,["count"]=1,["result"]=1});
            var reason=Reason(reply);
            Require((bool?)reply["accepted"]==false && reason=="batch-stage-blocked" &&
                reply["reward"]==null && reply["entry"]==null && (bool?)reply["completeFlag"]!=true &&
                !lastFrames.Any(m=>(string?)m["type"]=="quest-update") && Ledger(Read())==before,
                "direct kill accepted or wrong refusal "+reason);
            ev.Refusals.Add(new("direct-kill",step.Seq,reason,null));
        }

        // Incoming death notifications and quest-update entries are issued in
        // combat-event order. Check the field receipt and every intermediate
        // journal image before comparing the last one with persisted progress.
        string? Fight(Row row,Stage step,int following,Evidence ev)
        {
            Require(CombatStage(row.Id,step) && following>step.Seq,"invalid combat step");
            var actor=Id;
            var prefix=$"qq{row.Id}.";
            var credited=new HashSet<int>();
            var alive=new Dictionary<string,(Site Site,int Generation)>(StringComparer.Ordinal);
            var expected=new int[6];
            var pending=Array.Empty<int>();
            int next=step.Seq;
            void Journal()
            {
                var career=Read();
                var journal=career.ClientQuests!;
                var raw=journal.Active[row.Id];
                var sync=runs.GetQuestSnapshot(Operation()).Active.Single(e=>e.Quest==row.Id);
                Require(actor==Id && raw.Seq==next && sync.Seq==next && !career.RewardedQuestIds.Contains(row.Id) &&
                    !journal.Completed.Contains(row.Id) && raw.VarBytes().SequenceEqual(expected) &&
                    sync.Vars.SequenceEqual(expected) && (sync.BatchSeen??[]).SequenceEqual(pending) &&
                    (raw.Credited?.Select(k=>(int)(k & int.MaxValue)).Order().ToArray()??[]).SequenceEqual(pending),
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
                        Require(parts.Length==4 && int.TryParse(parts[1],out _) && long.TryParse(parts[3],out _),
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
                    pending=next==step.Seq ? credited.Order().ToArray() : [];
                    expected=new int[6];
                    foreach(var hit in step.Sites.Where(s=>pending.Contains(s.Instance)))
                    {
                        if(hit.Enemy!.Counter=="UI8AL") expected[0]++;
                        if(hit.Enemy!.Counter=="UI8BH") expected[1]+=16;
                    }
                    Require((int?)entry["seq"]==next &&
                        (entry["batchSeen"]?.AsArray().Select(v=>(int)v!).ToArray()??[]).SequenceEqual(pending) &&
                        entry["vars"]!.AsArray().Select(v=>(int)v!).SequenceEqual(expected) &&
                        ((int?)entry["counters"]?["UI8AL"]??0)==expected[0] &&
                        ((int?)entry["counters"]?["UI8BH"]??0)==expected[1]/16,"incorrect field quest update");
                    var at=Feet;
                    var kill=new Defeat(enemy.Range,enemy.Wave,site.Actor,enemy.NameId,id,victim.Generation,
                        receipt.Tick,tick,enemy.Counter,pending,expected);
                    ev.Progress.Add(new(step.Seq,step.Op,Zone,site.Instance,next,
                        Math.Round(Vector3.Distance(site.Point,at),3),site.Scenes,[at.X,at.Y,at.Z],Math.Round(lastWalk,3),kill));
                    lastWalk=0;
                }
                Journal();
            }

            Journal();
            var requested=runs.QuestFieldSpawns(Operation()).Where(s=>s.QuestId==row.Id).ToArray();
            foreach(var site in step.Sites.Where(s=>s.Enemy!.Wave==1))
            {
                var spec=site.Enemy!;
                var placed=requested.Single(s=>s.LayoutInstanceId==site.Instance);
                if(placed.TriggerPosition is not {} p || new Vector3(p.X,p.Y,p.Z)!=spec.Origin ||
                    placed.TriggerRadius!=spec.Radius)
                {
                    Console.WriteLine($"FIELD {row.Id}/{step.Seq} detached={placed.TriggerPosition} expected={spec.Origin}");
                    return "field-trigger-mismatch";
                }
            }
            foreach(var area in step.Sites.GroupBy(s=>s.Enemy!.Range))
            {
                var issueCount=fields.QuestSpawnIssues.Count;
                try
                {
                    if(EnterRange(row,area.First().Territory,area.First().Enemy!) is {} error) return error;
                    foreach(var group in area.GroupBy(s=>s.Enemy!.Wave).OrderBy(g=>g.Key))
                    {
                        var wave=group.ToArray();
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
                        Journal();
                        DenyKill(row,step,ev,wave[0]);
                        while(alive.Count>0)
                        {
                            var target=alive.Keys.First();
                            Act(new JsonObject {["type"]="player-target",["target"]=target});
                            Require(fields.QuestMonsters(actor).Any(m=>m.Id==target && m.State=="Engaged"),
                                "field target not engaged");
                            var count=alive.Count;
                            for(int n=0;n<150*CombatWorld.TicksPerSecond && alive.Count==count;n++) Pulse(wave);
                            if(alive.Count==count) return "field-combat-timeout";
                        }
                    }
                    Journal();
                }
                finally
                {
                    if(host.Auto)
                    {
                        Act(new JsonObject {["type"]="command",["name"]="auto off"});
                        Act(new JsonObject {["type"]="command",["name"]="disband"});
                    }
                }
            }
            Require(next==following && credited.Count==step.Sites.Length && ValidDefeats(step,ev),
                "missing field completion");
            return null;
        }
    }
}
