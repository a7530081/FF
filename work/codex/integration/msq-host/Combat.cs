using System.Numerics;
using System.Reflection;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Probe
{
    sealed record Defeat(int Range,int Wave,int Base,int NameId,string Monster,int Generation,long DeathTick,
        long UpdateTick,string Counter,int[] BatchSeen,int[] Vars,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
        WildProof? Wild=null,
        [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
        int SubdueItem=0);

    const int BindingChain=2003231;

    static bool UsesChain(Stage step) => step.Sites.Any(s=>s.Enemy is {SubdueItem:>0});

    static bool CombatStage(int id,Stage step)
    {
        if(step.Op=="wild") return id>0 && WildStage(step);
        if(step.Objectives!=null) return false;
        if(step is not {Op:"kill",Counter:null,Departure:null,Block:"",Sites.Length:>0}) return false;
        if (id<=0 || step.Seq is <=0 or >=255 || step.Sites.Length>8) return false;
        var sites=step.Sites;
        var triggers=step.Triggers??[];
        // Subdual credit is separate from both the normal kill counter and
        // the four survey flags. No other stage may claim the held chain.
        if(id==69929 && step.Seq==6)
        {
            if(triggers.Length!=4 || sites.Length!=3 || triggers.Any(t=>t.Kind!="eobj" || t.EventAction!=50) ||
                !triggers.Any(t=>t is {Instance:8951220,SearchOnly:true,SearchCounter:"UI8AL"}) ||
                !sites.Any(s=>s is {Actor:14078,Instance:8952541,Enemy:{Range:8951218,Counter:"UI8BH",
                    SubdueItem:0,SubdueCounter:null}}) ||
                !sites.Any(s=>s is {Actor:14079,Instance:8952539,Enemy:{Range:8951219,Counter:"",
                    SubdueItem:BindingChain,SubdueCounter:"UI8BL"}}) ||
                !sites.Any(s=>s is {Actor:14080,Instance:8952540,Enemy:{Range:8951221,Counter:"",
                    SubdueItem:BindingChain,SubdueCounter:"UI8CH"}})) return false;
        }
        else if(sites.Any(s=>s.Enemy is not {SubdueItem:0,SubdueCounter:null})) return false;
        if(step.Triggers is {Length:0 or >4} ||
            step.HuntGroupCounter!=(triggers.Length>1 ? "UI8AH" : null)) return false;
        if(triggers.Length>0)
        {
            if(triggers.Length!=triggers.Select(t=>t.Instance).Distinct().Count() ||
                triggers.Length!=triggers.Select(t=>t.Actor).Distinct().Count() ||
                triggers.Any(t=>t is not {Actor:>0,Instance:>0,Position.Length:3,Clips:[],Fade:false,
                    Enemy:null,Move:null,Flag:null,EventItem:0,SnipeScene:0} ||
                    !(t is {Kind:"npc",Scenes:[>0],EventAction:0,SearchOnly:false} ||
                      triggers.Length==1 && t is {Kind:"eobj",Scenes:[],EventAction:56,SearchOnly:false} ||
                      t is {Kind:"eobj",Scenes:[>0,_],EventAction:0 or 50} && t.Scenes[1]==t.Scenes[0]+1) ||
                    t.Territory!=sites[0].Territory || !float.IsFinite(t.Point.LengthSquared()) ||
                    sites.Any(s=>s.Instance==t.Instance))) return false;
            if(triggers.SelectMany(t=>t.Scenes).Distinct().Count()!=triggers.Sum(t=>t.Scenes.Length) ||
                !triggers.Where(t=>!t.SearchOnly).Select(t=>t.Instance).ToHashSet()
                    .SetEquals(sites.Select(s=>s.Enemy?.Range??0)) ||
                sites.Any(s=>s.Enemy is not {Wave:>=1 and <=8,Radius:6,Center.Length:3,Counter:"UI8AL" or "UI8BL" or "UI8BH" or ""} e ||
                    !triggers.Any(t=>t.Instance==e.Range && t.Point==e.Origin &&
                        (t.EventAction==56 ? e is {Scene:-1, Counter:"", Wave:1} : t.Scenes[^1]==e.Scene &&
                            (t.EventAction==50 || e.Wave==1 && (t.Kind=="npc" || e.Counter.Length>0 ||
                            triggers.Length==1 && sites.Length==2))))))
                return false;
            // Count an empty counter as unbound. Each bound nibble belongs to one group.
            var counters=new HashSet<string>();
            foreach(var t in triggers)
            {
                if(t.SearchOnly)
                {
                    if(t.EventAction!=50 || t.SearchCounter is not ("UI8AL" or "UI8BH") ||
                        !counters.Add(t.SearchCounter)) return false;
                }
                else
                {
                    var enemy=sites.First(s=>s.Enemy!.Range==t.Instance).Enemy!;
                    var counter=enemy.SubdueCounter??enemy.Counter;
                    if(t.SearchCounter!=null || counter.Length>0 && !counters.Add(counter)) return false;
                }
            }
        }
        return sites.Select(s=>s.Instance).Distinct().Count()==sites.Length &&
            sites.All(s=>s is {Kind:"enemy",Actor:>0,Instance:>0,Territory:>0,Position.Length:3,
                Scenes:[],Clips:[],Fade:false,Move:null,EventItem:0,EventAction:0,
                Enemy:{NameId:>0,Range:>0,Center.Length:3,Radius:>0,Wave:>=1 and <=8} e} &&
                s.Territory==sites[0].Territory && float.IsFinite(s.Point.LengthSquared()) && float.IsFinite(e.Origin.LengthSquared()) &&
                (e.Human ? e.Model==0 : e.Model>0) && float.IsFinite(e.Radius) &&
                (e.Counter is "" or "UI8AL" or "UI8BH" ||
                    triggers.Length>0 && e.Counter=="UI8BL")) &&
            sites.Select(s=>s.Enemy!).GroupBy(e=>e.Range).All(g=>
                g.Select(e=>e.Wave).Distinct().Order().SequenceEqual(Enumerable.Range(1,g.Max(e=>e.Wave))) &&
                g.All(e=>e.Origin==g.First().Origin &&
                    e.Radius==g.First().Radius && e.Counter==g.First().Counter && e.Scene==g.First().Scene));
    }

    // Keep one search for the end so clearing the final wave cannot finish a mixed stage.
    // Earlier searches must survive both combat and reconnect.
    static IEnumerable<(Site? Trigger,Site[] Enemies)> Encounters(Stage step)
    {
        var triggers=step.Triggers??[];
        var searches=triggers.Where(t=>t.SearchOnly).ToArray();
        foreach(var site in searches.SkipLast(1)) yield return (site,[]);
        foreach(var area in step.Sites.GroupBy(s=>s.Enemy!.Range))
            yield return (triggers.SingleOrDefault(t=>t.Instance==area.Key),area.OrderBy(s=>s.Enemy!.Wave).ToArray());
        if(searches.Length>0) yield return (searches[^1],[]);
    }

    static IEnumerable<Site> EncounterOrder(Stage step)
    {
        foreach(var (trigger,enemies) in Encounters(step))
        {
            if(trigger!=null) yield return trigger;
            foreach(var enemy in enemies) yield return enemy;
        }
    }

    static int[] CombatVars(Stage step,int[] pending,bool active=true)
    {
        var vars=new int[6];
        if(!active) return vars;
        // UI8CL holds one reusable item for the entire stage, including
        // the empty initial journal. It clears only when the stage advances.
        if(UsesChain(step)) vars[2]=1;
        void Add(string? counter)
        {
            if(counter=="UI8AL") vars[0]++;
            if(counter=="UI8BL") vars[1]++;
            if(counter=="UI8BH") vars[1]+=16;
            if(counter=="UI8CH") vars[2]+=16;
        }
        foreach(var site in step.Sites.Where(s=>pending.Contains(s.Instance)))
            Add(site.Enemy!.SubdueCounter??site.Enemy!.Counter);
        foreach(var t in step.Triggers??[])
        {
            if(!pending.Contains(t.Instance)) continue;
            if(t.SearchOnly) Add(t.SearchCounter);
            if(step.HuntGroupCounter=="UI8AH" &&
                step.Sites.Where(s=>s.Enemy!.Range==t.Instance).All(s=>pending.Contains(s.Instance)))
                vars[0]+=16;
        }
        return vars;
    }

    static IEnumerable<(int Seq,string Op)> EncounterActions(Stage step)
    {
        if(step.Op=="wild")
        {
            foreach(var target in step.Objectives!)
                for(int n=0;n<target.Quantity;n++) yield return (step.Seq,step.Op);
            yield break;
        }
        foreach(var site in EncounterOrder(step))
            yield return (step.Seq,site.EncounterOp);
    }

    static bool ValidDefeats(Stage step,Evidence ev)
    {
        if(step.Op=="wild") return ValidWildDefeats(step,ev);
        var actions=ev.Progress.Where(p=>p.Seq==step.Seq).ToArray();
        var planned=EncounterOrder(step).ToArray();
        if(actions.Length>planned.Length || ev.Paid && actions.Length!=planned.Length) return false;
        var seen=new HashSet<int>();
        int triggers=0, timed=0, subdued=0;
        for(int i=0;i<actions.Length;i++)
        {
            var p=actions[i];
            var target=planned[i];
            bool last=i==planned.Length-1;
            if(!seen.Add(p.Instance) || p.Zone!=target.Territory || p.Next is not int next ||
                (last ? next<=step.Seq : next!=step.Seq)) return false;
            if(target.Enemy==null)
            {
                if(p.Op!=target.EncounterOp || p.Kill!=null || !(p.Distance<=6) ||
                    p.Instance!=target.Instance || !target.Scenes.SequenceEqual(p.Scenes)) return false;
                triggers++;
                if(target.EventAction>0) timed++;
                continue;
            }
            // Death order can vary within a wave, but no member of a later wave can be credited.
            if(p.Op!="kill" || p.Kill is not {Wild:null} hit ||
                hit.Range!=target.Enemy.Range || hit.Wave!=target.Enemy.Wave ||
                !step.Sites.Any(s=>s.Instance==p.Instance && s.Actor==hit.Base &&
                    s.Enemy is {} enemy && enemy.NameId==hit.NameId && enemy.Counter==hit.Counter &&
                    enemy.Range==hit.Range && enemy.Wave==hit.Wave && enemy.SubdueItem==hit.SubdueItem)) return false;
            if(hit.SubdueItem!=0)
            {
                if(hit.SubdueItem!=BindingChain || !(p.Distance<=6) || hit.DeathTick<=0 ||
                    hit.UpdateTick-hit.DeathTick is <0 or >1) return false;
                subdued++;
            }
            int[] pending=last ? [] : seen.Order().ToArray();
            if(!hit.BatchSeen.SequenceEqual(pending) || !hit.Vars.SequenceEqual(CombatVars(step,pending,!last))) return false;
        }
        int Refused(string name)=>ev.Refusals.Count(r=>r.Seq==step.Seq && r.Test==name);
        return (triggers==actions.Length || Refused("direct-kill")>0) &&
            Refused("wrong-subdue-item")==subdued && Refused("repeat-subdue")==subdued &&
            Refused("repeat-trigger")+Refused("repeat-stage")>=triggers && Refused("wrong-trigger")>=triggers &&
            Refused("missing-trigger-scene")>=triggers && Refused("missing-wait")>=timed &&
            Refused("early-wait")>=timed && Refused("spent-wait")>=timed && Refused("replaced-wait")>=timed &&
            (!ev.Paid || triggers==0 || Refused("repeat-trigger-after-login")>0);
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
            {
                var objects=triggers.Where(t=>t.Kind=="eobj").ToArray();
                var npcs=triggers.Where(t=>t.Kind=="npc").ToArray();
                var projected=quests.Find(row.Id)?.Step(step.Seq);
                Require(projected is {Type:"batch-kill"} &&
                    projected.TargetNpcs.SequenceEqual(npcs.Select(t=>t.Actor)) &&
                    projected.TargetEobjs.SequenceEqual(objects.Select(t=>t.Actor)) &&
                    projected.TargetEobjPlacements.SetEquals(objects.Select(t=>(t.Actor,t.Instance))),
                    "wrong trigger projection");
                // NPC positions are carried by the projected hunt rather than a separate placement set.
                if(npcs.Length!=0)
                {
                    var hunt=typeof(QuestStepDef).GetProperty("BatchHunt",
                        BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public)?.GetValue(projected);
                    Require(hunt is MsqBatchStage {Triggers:{} bound} &&
                        bound.Where(t=>t.Kind=="npc").Select(t=>(t.Actor,t.Instance,t.Territory,t.Position))
                            .SequenceEqual(npcs.Select(t=>(t.Actor,t.Instance,t.Territory,t.Point))),
                        "wrong NPC hunt placement");
                }
            }
            var opened=new HashSet<int>();
            var credited=new HashSet<int>();
            bool resumed=false;
            var alive=new Dictionary<string,(Site Site,int Generation)>(StringComparer.Ordinal);
            var expected=CombatVars(step,[]);
            var pending=Array.Empty<int>();
            int next=step.Seq;
            void UpdateExpected()
            {
                next=opened.Count==triggers.Length && credited.Count==step.Sites.Length ? following : step.Seq;
                pending=next==step.Seq ? opened.Concat(credited).Order().ToArray() : [];
                expected=CombatVars(step,pending,next==step.Seq);
            }

            void CheckEntry(JsonObject entry)
            {
                Require((int?)entry["quest"]==row.Id && (int?)entry["seq"]==next &&
                    (entry["batchSeen"]?.AsArray().Select(v=>(int)v!).ToArray()??[]).SequenceEqual(pending) &&
                    entry["vars"]!.AsArray().Select(v=>(int)v!).SequenceEqual(expected) &&
                    ((int?)entry["counters"]?["UI8AL"]??0)==(expected[0]&15) &&
                    ((int?)entry["counters"]?["UI8AH"]??0)==expected[0]/16 &&
                    ((int?)entry["counters"]?["UI8BL"]??0)==(expected[1]&15) &&
                    ((int?)entry["counters"]?["UI8BH"]??0)==expected[1]/16 &&
                    ((int?)entry["counters"]?["UI8CL"]??0)==(expected[2]&15) &&
                    ((int?)entry["counters"]?["UI8CH"]??0)==expected[2]/16,"incorrect field quest update");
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

            // A field KO may award ordinary combat XP. Compare the quest
            // ledger across the fall and the entire ledger across each denial.
            string? chainLedger=null;
            Vector3? observedPosition=null;
            string QuestLedger()
            {
                var career=Read();
                return Hash(System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new
                    { career.ClientQuests, career.RewardedQuestIds }));
            }

            JsonObject Subdue(Site site,string id,Vector3 point)
            {
                var item=site.Enemy!.SubdueItem;
                Require(item==BindingChain && chainLedger==QuestLedger() && !credited.Contains(site.Instance),
                    "downed enemy already changed quest credit");
                Journal();
                var body=site with { Position=[point.X,point.Y,point.Z] };
                Require(float.IsFinite(point.LengthSquared()) && ApproachLanding(body)==null &&
                    Zone==site.Territory && actor==Id && Vector3.DistanceSquared(point,Feet)<=36 &&
                    chainLedger==QuestLedger(),"binding chain out of reach or premature progress");

                JsonObject Use(int choice,bool deny)
                {
                    var frames=Act(new JsonObject {["type"]="quest-subdue",["questId"]=row.Id,
                        ["seq"]=step.Seq,["instance"]=site.Instance,["subdueItem"]=choice,["target"]=id});
                    var result=frames.Single(r=>(string?)r["type"] is "quest-subdue-result" or "quest-update");
                    Require((string?)result["type"]==(deny ? "quest-subdue-result" : "quest-update") &&
                        result["reward"]==null && (bool?)result["completeFlag"]!=true &&
                        !frames.Any(r=>(string?)r["type"] is "death" or "quest-downed" or "quest-result"),
                        "ambiguous subdue response");
                    return result;
                }

                void Reject(int choice,string test)
                {
                    var before=Ledger(Read());
                    var reply=Use(choice,true);
                    var reason=Reason(reply);
                    Require((bool?)reply["accepted"]==false && reason=="batch-subdue-denied" &&
                        reply["entry"]==null && Ledger(Read())==before,"unsafe "+test);
                    ev.Refusals.Add(new(test,step.Seq,reason,null));
                }

                Reject(item+1,"wrong-subdue-item");
                var update=Use(item,false);
                Require((int?)update["hunt"]==site.Instance && (int?)update["subdueItem"]==item &&
                    (string?)update["target"]==id && update["entry"] is JsonObject && chainLedger!=QuestLedger(),
                    "wrong target or no binding credit");
                Reject(item,"repeat-subdue");
                chainLedger=null;
                observedPosition=null;
                return update;
            }

            void Pulse(Site[] wave)
            {
                host.Tick();
                var lines=host.Drain();
                if(lines.Count==0) return;
                var deaths=new List<string>();
                var updates=new List<(int? Row,JsonObject Entry)>();
                JsonObject? downed=null;
                foreach(var line in lines)
                {
                    if(!line.Contains("\"quest-update\"",StringComparison.Ordinal) &&
                       !line.Contains("\"death\"",StringComparison.Ordinal) &&
                       !line.Contains("\"quest-downed\"",StringComparison.Ordinal) &&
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
                    if(type=="quest-downed")
                    {
                        Require(downed==null && id!=null && id.StartsWith(prefix,StringComparison.Ordinal) &&
                            (int?)message["questId"]==row.Id && (int?)message["seq"]==step.Seq &&
                            (int?)message["subdueItem"]==BindingChain,"unexpected or repeated downed enemy");
                        downed=message;
                        continue;
                    }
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
                            alive.TryAdd(id,(site,(int)message["generation"]!)),
                            $"duplicate or wrong field spawn {id} name={message["bnpcName"]}/{site.Enemy!.NameId} "+
                            $"base={message["bnpcBase"]}/{site.Actor} hp={message["hp"]} "+
                            $"generation={message["generation"]} existing={alive.ContainsKey(id)} credited={credited.Contains(site.Instance)}");
                    }
                    if(type=="death") deaths.Add(id);
                }
                Require(deaths.Count==updates.Count && (downed==null || deaths.Count==0),
                    "death and credit count differ or early subdue credit");
                if(downed!=null)
                {
                    var target=(string)downed["id"]!;
                    Require(alive.Count==1 && alive.TryGetValue(target,out var down) &&
                        down.Site.Enemy!.SubdueItem==BindingChain && (int?)downed["instance"]==down.Site.Instance &&
                        wave.Length==1 && wave[0].Instance==down.Site.Instance,"downed without matching live placement");
                    deaths.Add(target);
                }
                if(deaths.Count==0) return;
                var tick=Field<long>(host,"tick");
                var view=fields.View(Read(),tick)??throw new InvalidDataException("left combat field");
                Require(view.TerritoryId==step.Sites[0].Territory && view.Self.Id==actor && !view.Self.Down,"combat actor changed");
                for(int i=0;i<deaths.Count;i++)
                {
                    var id=deaths[i];
                    Require(alive.Remove(id,out var victim),"death without a live spawn");
                    var site=victim.Site;
                    var enemy=site.Enemy!;
                    var receipt=view.RecentKills.Single(k=>k.MonsterId==id && k.Generation==victim.Generation);
                    Require(receipt.TerritoryId==site.Territory && receipt.BNpcNameId==enemy.NameId &&
                        tick-receipt.Tick is 0 or 1 && !credited.Contains(site.Instance) &&
                        (downed!=null)==(enemy.SubdueItem!=0),"unconfirmed or repeated field kill");
                    var position=site.Point;
                    if(downed!=null)
                    {
                        if(downed["x"]!=null && downed["y"]!=null && downed["z"]!=null)
                            position=new Vector3((float)downed["x"]!,(float)downed["y"]!,(float)downed["z"]!);
                        else if(view.Monsters.SingleOrDefault(m=>m.Id==id && m.Generation==victim.Generation) is {} body)
                            position=new Vector3((float)body.X,(float)body.Y,(float)body.Z);
                        else position=observedPosition??throw new InvalidDataException("missing binding target position");
                        var subdue=Subdue(site,id,position);
                        updates.Add(((int?)subdue["hunt"],subdue["entry"]!.AsObject()));
                    }
                    var (layout,entry)=updates[i];
                    Require(layout==site.Instance && credited.Add(site.Instance),"misdirected field credit");
                    UpdateExpected();
                    CheckEntry(entry);
                    var at=Feet;
                    var kill=new Defeat(enemy.Range,enemy.Wave,site.Actor,enemy.NameId,id,victim.Generation,
                        receipt.Tick,tick,enemy.Counter,pending,expected,SubdueItem:enemy.SubdueItem);
                    ev.Progress.Add(new(step.Seq,step.Op,Zone,site.Instance,next,
                        Math.Round(Vector3.Distance(position,at),3),site.Scenes,[at.X,at.Y,at.Z],Math.Round(lastWalk,3),kill));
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
                var action=new Stage(step.Seq,site.EncounterOp,[site],"");
                if(Place(site,true) is {} far) return far;
                if(triggers.Length>=3 && credited.Count>0 && !site.SearchOnly) RestBetweenGroups();
                Deny(row,action,ev,"outside-range");
                if(Place(site) is {} near) return near;
                NoSpawn();
                var decoy=wave.FirstOrDefault()??step.Sites[0];
                DenyKill(row,step,ev,decoy);
                Deny(row,action,ev,"wrong-instance",m=>m["instance"]=decoy.Instance);
                Deny(row,action,ev,"wrong-trigger",m=>m[site.Kind]=site.Actor+1);
                if(site.Kind=="npc")
                {
                    Deny(row,action,ev,"fake-object",m=>m["eobj"]=site.Actor);
                    if(triggers.All(t=>t.Kind=="npc"))
                        Deny(row,action,ev,"wrong-trigger-op",m=>m["op"]="interact");
                }
                Deny(row,action,ev,"cancelled",m=>m["result"]=0);
                Deny(row,action,ev,"missing-trigger-scene",m=>m["scenes"]=
                    site.Scenes.Length<=1 ? new JsonArray() : new JsonArray(site.Scenes[^1]));
                Deny(row,action,ev,"fabricated-count",m=>m["count"]=Math.Max(1,wave.Length));
                Require(Placements([]),"unopened group queued");
                var at=Feet;
                var reply=SendStage(row,action,ev,out var nonce);
                Require((bool?)reply["accepted"]==true && (bool?)reply["completeFlag"]!=true &&
                    reply["reward"]==null && Zone==site.Territory && Feet==at && opened.Add(site.Instance),
                    "hunt trigger refused or changed location "+Reason(reply));
                UpdateExpected();
                CheckEntry(reply["entry"]!.AsObject());
                Journal();
                Deny(row,action,ev,next==step.Seq ? "repeat-trigger" : "repeat-stage",
                    nonce==null ? null : m=>m["waitNonce"]=nonce);
                if(nonce!=null && next==step.Seq) Deny(row,action,ev,"repeat-wait-begin",begin:true);
                ev.Progress.Add(new(step.Seq,action.Op,Zone,site.Instance,next,
                    Math.Round(Vector3.Distance(site.Point,at),3),site.Scenes,[at.X,at.Y,at.Z],Math.Round(lastWalk,3)));
                lastWalk=0;
                if(!Placements(wave)) return "field-trigger-mismatch";
                if(wave is [{Enemy:{SubdueItem:BindingChain}}])
                {
                    Require(chainLedger==null,"another binding is pending");
                    chainLedger=QuestLedger();
                }
                if(site.SearchOnly) NoSpawn();
                else FieldParty(true);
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
                if(triggers.Length>=3)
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
                Require(survivors.Length>0 && opened.Contains(trigger.Instance) &&
                    (survivors.Length<wave.Length || wave.Length==1 || wave[0].Enemy!.Wave>1) &&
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
                var action=new Stage(step.Seq,trigger.EncounterOp,[trigger],"");
                Deny(row,action,ev,"repeat-trigger-after-login");
                if(trigger.EventAction!=0) Deny(row,action,ev,"repeat-begin-after-login",begin:true);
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
            bool multiWave=triggers.Length>0 && step.Sites.Any(s=>s.Enemy!.Wave>1);
            foreach(var (trigger,area) in Encounters(step))
            {
                var issueCount=fields.QuestSpawnIssues.Count;
                try
                {
                    var issue=trigger==null ? EnterRange(row,area[0].Territory,area[0].Enemy!) :
                        Trigger(trigger,area.Where(s=>s.Enemy!.Wave==1).ToArray());
                    if(issue!=null) return issue;
                    foreach(var group in area.GroupBy(s=>s.Enemy!.Wave).OrderBy(g=>g.Key))
                    {
                        var wave=group.ToArray();
                        if(trigger!=null && !Placements(wave)) return "field-wave-mismatch";
                        if(LoadWave(wave,issueCount) is {} missing) return missing;
                        // Prefer the second wave so a reconnect must retain the first wave's clear.
                        // In a single wave, reconnect after the first kill when possible.
                        if(trigger!=null && !resumed && (multiWave ? group.Key==2 : wave.Length==1) &&
                            Rejoin(trigger,wave,issueCount) is {} waveError) return waveError;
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
                                if(chainLedger!=null)
                                    observedPosition=new Vector3((float)enemy.X,(float)enemy.Y,(float)enemy.Z);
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
                            if(trigger!=null && !multiWave && !resumed && alive.Count>0 &&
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
            Require(chainLedger==null && next==following && credited.Count==step.Sites.Length && opened.Count==triggers.Length &&
                (triggers.Length==0 || resumed) && ValidDefeats(step,ev),
                "missing field completion");
            return null;
        }
    }
}
