using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Probe
{
    static int PrivateDuties(string stage,Row[] catalog,string? ids=null)
    {
        // Both flags must come from the actual launcher profile.
        Require(Environment.GetEnvironmentVariable("OF_DUTY")=="1" &&
            Environment.GetEnvironmentVariable("OF_EXPANSION_DUTIES")=="1","missing duty profile");
        using var session=new Session();
        var rows=ids==null ? session.Interiors(catalog) : session.Steps(catalog,ids);
        string mode=ids==null ? "private-duty" : "duty-steps";
        CheckModules(stage);
        WriteNew(mode+".json",new {schema=1,mode,baseProfile=Profile,stage,release,
            profileHash,catalogHash,modules,profileFlags=new[]{"OF_DUTY","OF_EXPANSION_DUTIES"},liveClient=false,loads=1,
            baselinePromotions=0,rows});
        Progress.WriteLine($"PRIVATE DUTY {release} mode={mode} tested={rows.Count} private=true admitted=0");
        return 0;
    }

    sealed partial class Session
    {
        JsonObject DutyCheck(string op,int cfc)
        {
            long ctx=++serial;
            var frames=Act(new JsonObject {["type"]="duty-op",["ctx"]=ctx,["op"]=op,["cfc"]=cfc});
            return frames.Single(v=>(string?)v["type"]=="duty-result" && (long?)v["ctx"]==ctx);
        }

        public List<object> Steps(Row[] catalog,string ids)
        {
            int[] selected=ids=="-" ? ExpansionDutySteps.Reviewed.Select(t=>t.Quest).ToArray()
                : ids.Split(',').Select(int.Parse).ToArray();
            Require(selected.Length>0 && selected.Distinct().Count()==selected.Length &&
                selected.All(n=>ExpansionDutySteps.ForQuest(n)!=null),"invalid duty pair list");
            var checks=new List<object>();
            var errors=new List<int>();
            foreach(int id in selected)
            try
            {
                var pair=ExpansionDutySteps.ForQuest(id)!;
                var bound=pair.ServerReport && pair.CandidateAvailable;
                var key=ExpansionDutyIndex.Keys.Single(k=>k.Cfc==pair.Cfc);
                var q=catalog.Single(r=>r.Id==id);
                var def=quests.Find(id) ?? throw new InvalidDataException("missing quest "+id);
                Require(pair.IsBound(def)==bound && q.Clears.Length==0 &&
                    q.Steps[^3].Seq==pair.Seq && q.Steps[^3].Block=="instance-entry" &&
                    q.Steps[^2].Seq==pair.Seq+1 && q.Steps[^2].Block=="instance-entry" &&
                    def.InstanceCfcIds.Count==(bound ? 1 : 0),"wrong projection "+id);
                var ev=Run(q);
                Require(ev.Accepted && ev.Blocker=="manifest/instance-entry" && ev.StoppedAt==pair.Seq &&
                    !ev.Paid && ev.Fault==null && Zone==pair.EntryZone && !host.InDuty,
                    $"before entry {id} {Zone} {ev.Fault ?? ev.Blocker} seq={ev.StoppedAt}");
                var prior=DutyCheck("expansion-check",pair.Cfc);
                var required=(int?)prior["availability"]?["itemLevelRequired"];
                int? actual=required.HasValue && bound ? EquipPrivateDuty(q,required.Value) : null;
                var ledger=Ledger(Read());
                var position=Feet;
                var profile=runs.ReadExpansionDutyProfile(Reimagined.OriginalFront.Bridge.Owner,Id,key);
                Console.WriteLine($"PAIR {id} expected={pair.Seq}/{bound}/{actual} actual={profile}");
                Require(profile.QuestSequence==pair.Seq && profile.StepBound==bound && !profile.Completed && !profile.Busy &&
                    (!actual.HasValue || profile.ItemLevel==actual),"wrong eligibility profile "+id);
                var request=DutyCheck("register",pair.Cfc);
                var blocked=request["blockers"]!.AsArray().Select(t=>t!.GetValue<string>()).ToArray();
                Require((bool?)request["accepted"]==false && (string?)request["action"]=="none" &&
                    !host.InDuty && !blocked.Contains("quest-not-active") && !blocked.Contains("quest-sequence-mismatch") &&
                    blocked.Contains("quest-step-unbound")!=bound && blocked.Contains("result-unbound") &&
                    blocked.Contains("item-level-too-low")== (profile.ItemLevel<required) &&
                    !blocked.Contains("duty-in-progress") && !blocked.Contains("level-too-low"),
                    "duty gate "+id+" "+string.Join(",",blocked));
                var sample=new ExpansionDutyEntry(key,false,"registered-inert",required);
                Require(sample.Blockers(profile,true).Contains("duty-in-progress") &&
                    sample.Blockers(profile with {Busy=true},false).Contains("duty-in-progress"),"overlapping duty "+id);
                var log=Read().ClientQuests!;
                var rules=new QuestRules(quests);
                Require(rules.DutyCleared(log,pair.Cfc).Count==0 && log.Active[id].Seq==pair.Seq &&
                    log.Active[id].PendingDutyReturn==null && Ledger(Read())==ledger && Feet==position,
                    "untrusted CFC or check changed character "+id);
                Require(!pair.MatchesEntry(pair.EntryZone,pair.EntryLevel,pair.Object,pair.Handler,pair.Option+1,pair.Guide)
                    && !pair.MatchesEntry(pair.EntryZone,pair.EntryLevel+1,pair.Object,pair.Handler,pair.Option,pair.Guide)
                    && pair.MatchesEntry(pair.EntryZone,pair.EntryLevel,pair.Object,pair.Handler,pair.Option,pair.Guide)==pair.CandidateAvailable,
                    "unreviewed entry event "+id);
                var review=ResultFlow(q,pair,key,ev);
                checks.Add(new {id,pair.Cfc,pair.Seq,pair.Party,pair.EntryZone,pair.ReturnZone,required,actual,bound,
                    ground=(bool?)prior["groundChecked"],blocked,liveRegistration=false,verifiedCombat=false,review});
                Progress.WriteLine($"DUTY PAIR quest={id} cfc={pair.Cfc} seq={pair.Seq} bound={bound} required={required} actual={actual}");
            }
            catch(Exception error)
            {
                errors.Add(id);
                Console.WriteLine($"PAIR ERROR {id} {error}");
            }
            Require(errors.Count==0,"duty pair failures "+string.Join(",",errors));
            return checks;
        }

        public List<object> Interiors(Row[] catalog)
        {
            var checks=new List<object>();
            var actor=catalog.Single(q=>q.Id==70427);
            Fresh(actor,"-private");
            var before=Ledger(Read());
            var here=Feet;
            var publicIds=world.AllMaps.Select(t=>t.TerritoryId).Order().ToArray();
            Require((bool?)DutyCheck("expansion-list",0)["accepted"]==true,"no duty catalog");
            foreach (var (cfc,zone,shared,bg,gateY,exitY) in new (int,int,int,string,float,float)[]{
                (714,898,918,"n4da",102.7087f,-200),(844,1050,1056,"m5d4",304.5f,-350),
                (896,1097,1119,"m5d5",366,-173),(824,1193,0,"y6d2",-10.0854f,378)})
            {
                var peer=shared==0 ? null : world.Map(shared);
                Require(world.Map(zone)==null && (shared==0 || peer is {Kind:"indoor"}) &&
                    world.PrivateDutyTerrain(cfc,zone+1)==null && world.PrivateDutyTerrain(0,zone)==null,
                    "wrong room before probe "+cfc);
                bool? loaded=peer?.CollisionLoaded;
                var rejected=DutyCheck("register",cfc);
                Require((bool?)rejected["accepted"]==false && rejected["groundChecked"]==null &&
                    (string?)rejected["action"]=="none" && loaded==peer?.CollisionLoaded && !host.InDuty,
                    "registration materialized or admitted "+cfc);
                var answer=DutyCheck("expansion-check",cfc);
                Require((bool?)answer["groundChecked"]==true && (bool?)answer["accepted"]==false &&
                    answer["blockers"]!.AsArray().Any(x=>(string?)x=="encounter-unbound"),
                    $"private query {cfc} ground={answer["groundChecked"]} reason={answer["reason"]} "+
                    string.Join(",",world.Issues.Where(x=>x.StartsWith(zone.ToString()))));
                var room=world.PrivateDutyTerrain(cfc,zone) ?? throw new InvalidDataException("missing private terrain");
                var map=room.Map;
                Require(ReferenceEquals(room,world.PrivateDutyTerrain(cfc,zone)) && map.BgName==bg &&
                    map.TerritoryId==zone && map.Kind=="instance" && map.Pops.Count==0 && map.Exits.Count==0 &&
                    room.SharedBackgroundWith==shared && !ReferenceEquals(peer,map) &&
                    (peer==null || ReferenceEquals(peer.Collision,map.Collision)) &&
                    Math.Abs(room.Gate.Y-gateY)<.05f && Math.Abs(room.Exit.Y-exitY)<.05f,
                    "layer, height or sharing "+cfc);
                var mover=map.Collision.Mover;
                float Exercise(Vector3 feet)
                {
                    Require(mover.CanStandAt(feet),"ground support");
                    foreach(var d in new[]{Vector3.UnitX,-Vector3.UnitX,Vector3.UnitZ,-Vector3.UnitZ})
                    {
                        var end=mover.Move(feet,.6f*d).Position;
                        if(!mover.CanStandAt(end) || Vector3.Dot(end-feet,d)<.5f) continue;
                        var back=mover.Move(end,-.6f*d).Position;
                        if(mover.CanStandAt(back) && Vector3.Distance(back,feet)<.08f)
                            return Vector3.Distance(end,feet);
                    }
                    throw new InvalidDataException($"no checked short step {cfc} {feet}");
                }
                float[] walks=[Exercise(room.Gate),Exercise(room.Shortcut),Exercise(room.Exit),Exercise(room.Ring)];
                Require(world.Map(zone)==null && !fields.IsField(zone) && !host.InDuty && here==Feet &&
                    Ledger(Read())==before && world.AllMaps.Select(t=>t.TerritoryId).Order().SequenceEqual(publicIds),
                    "query published private geometry or granted credit");
                checks.Add(new {cfc,zone,shared,bg,gate=room.Gate.Y,exit=room.Exit.Y,walks,admitted=false});
                Progress.WriteLine($"DUTY GROUND {cfc} zone={zone} shared={shared} gate={room.Gate.Y:F3} exit={room.Exit.Y:F3} walks={walks.Length}");
            }
            return checks;
        }
    }
}
