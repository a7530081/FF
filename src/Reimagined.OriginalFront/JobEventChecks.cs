using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class JobEventBridge
{
    public static void SelfTest(string project, string directory, Action<bool,string> check)
    {
        var switches = new[] { "OF_CLASS_CHANGE", "OF_SOUL_CRYSTALS", "OF_QUEST_EVENT_ENEMIES", "OF_SCENES_NEW",
            "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_QUEST_LOCK_INTERIM", "OF_JOB_EVENT_TRIAL",
            "OF_QUEST_EXP_V0", "OF_QUEST_TRADE_MULTI" };
        var original = switches.ToDictionary(k=>k, Environment.GetEnvironmentVariable);
        try
        {
            foreach (var key in switches) Environment.SetEnvironmentVariable(key,"1");
            Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
            Environment.SetEnvironmentVariable("OF_QUEST_EXP_V0","0");
            Environment.SetEnvironmentVariable("OF_QUEST_TRADE_MULTI","0");
            Environment.SetEnvironmentVariable("OF_JOB_EVENT_TRIAL",null);
            Exercise(project,Path.Combine(directory,"job-events-"+Guid.NewGuid().ToString("N")),check);
        }
        finally
        {
            foreach (var pair in original) Environment.SetEnvironmentVariable(pair.Key,pair.Value);
        }
    }

    private static void Exercise(string root, string folder, Action<bool,string> check)
    {
        Directory.CreateDirectory(folder);
        var path = Path.Combine(folder,"synthetic.json");
        var data = Path.Combine(root,"data/original-client");
        var live = QuestCatalog.Load(Path.Combine(data,"quests/playable.json"));
        var review = QuestCatalog.LoadStationReview(Path.Combine(data,"quests/definitions-e25d.json"),(_,_)=>{},true);
        var items = ItemCatalog.Load(Path.Combine(data,"items/items.json"));
        var starters = StarterData.Load(root);
        var skills = JobData.LoadManifest(Path.Combine(root,"data/jobs"));
        var counter = 0;
        var actor = "eligibility";
        Operation Op(string action) => new($"event-{++counter}-{action}","local",actor);
        RunService Open()
        {
            var service = new RunService(skills,path,saveMode:SaveMode.Deferred)
                { OriginalKitRuns=true, OriginalSoulCrystals=true, QuestLockInterim=false };
            service.AttachItems(items,starters);
            return service;
        }
        void Ok(bool condition, string label)
        {
            check(condition,"job-event: "+label);
            if (!condition) throw new InvalidDataException("job-event: "+label);
        }

        // The unchanged 66621 definition must fail at step 4 today. The second, isolated
        // setup models a character qualified beforehand. It is never offered by Attach.
        int bag=0, slot=0;
        using (var seed = Open())
        {
            var source = review.Find(66621)!;
            Ok(source.Step(4) is { Type:"investigate",TargetNpcs:[1007834],TargetEobjs.Count:0 },
               "66621 NPC-only investigation is still unmapped");
            foreach (var variant in new[] {"blocked","eligible"})
            {
                actor = variant;
                var promo = variant=="blocked" ? source : source with { Steps=source.Steps.Select(s=>
                    s.Seq==4 ? s with { Type="talk" } : s).ToArray() };
                seed.AttachQuests(new QuestCatalog([promo],new Dictionary<int,HashSet<int>>()));
                seed.CreateCharacter(Op("new"),"ARC");
                seed.GrantCareerExperience(Op("level"),"ARC",Enumerable.Range(1,39).Sum(RunService.CareerExperienceToNext));
                Ok(!seed.QuestAccept(Op("early"),66621,1000200).Accepted,"no promotion without prior clears "+actor);
                seed.QuestGrant(Op("synthetic-prerequisites"),[65612,66049]);
                Ok(seed.QuestAccept(Op("start"),66621,1000200).Entry?.Seq==1 &&
                   seed.QuestTalk(Op("first"),66621,1006750).Entry?.Seq==2 &&
                   seed.QuestTalk(Op("second"),66621,1007834).Entry?.Seq==3 &&
                   seed.QuestInteract(Op("box"),66621,2002364).Entry?.Seq==4, "promotion setup "+actor);
                var next = seed.QuestTalk(Op("inspect"),66621,1007834);
                var report = seed.QuestComplete(Op("report"),66621,1006750,-1);
                if (variant=="blocked")
                {
                    Ok(!next.Accepted && next.Reason=="not-a-talk-step" && !report.Accepted && report.Reason=="not-ready" &&
                       !seed.GetCharacter("local",actor).Career.QualifiedJobs.Contains("BRD"),
                       "unmodified 66621 refused without class or reward");
                    continue;
                }
                Ok(next.Entry?.Seq==255 && report.Accepted && report.CompleteFlag,"isolated promotion setup");
                var stone = seed.GetInventorySnapshot(Op("find-stone")).Slots.Single(x=>x.ItemId==4546);
                bag=stone.Container;
                slot=stone.Slot;
                var equip = seed.InventoryOperate(Op("equip"),new("exchange",stone.Container,stone.Slot,0,0,
                    InvContainers.Equipped,13,0,0));
                Ok(equip.Result.Accepted && equip.Job=="BRD","physical crystal equipped");
            }
        }

        int zone = 153;
        Vector3? position = new Vector3(16.484f,6.752f,-7.323f);
        bool free = true, combat = false;
        var corpses = new HashSet<string>();
        IReadOnlyList<StoryQuestSpawn> desired = [];
        RunService host = Open();
        Career Current() => host.GetCharacter("local",actor).Career;
        JobEventBridge AttachHere(QuestCatalog? book=null, Func<int,bool>? maps=null) => Attach(book ?? live,root,maps ?? (_=>true),
            _=>{},items,host,Current,()=>zone,()=>position,()=>free,()=>combat,corpses.Contains);
        QuestHost Connect(JobEventBridge b)
        {
            host.AttachQuests(b.Catalog);
            return new QuestHost(host,Op,_=>{},s=>desired=s) { JobEvents=b, CurrentTerritory=()=>zone,
                FieldPosition=()=>position, StationEventEnemies=true };
        }
        try
        {
            var bridge = AttachHere();
            var front = Connect(bridge);
            static JsonObject Request(int q, string action)
            {
                var m = new JsonObject { ["type"]="quest-op", ["questId"]=q, ["op"]=action, ["ctx"]=7L };
                if (action=="abandon") return m;
                m["result"]=1;
                if (action=="interact")
                {
                    m["seq"]=1;
                    m["eobj"]=q==66622 ? 2002366 : 2002365;
                    m["instance"]=q==66622 ? 4305561 : 4305464;
                    m["action"]=12;
                    m["scene"]=3;
                    m["scenes"]=new JsonArray(3);
                }
                else
                {
                    bool start = action=="accept";
                    m["npc"]=1006750;
                    m["instance"]=4254700;
                    m["seq"]=start ? 0 : 255;
                    m["scene"]=start ? 1 : 4;
                    m["scenes"]=start ? new JsonArray(0,1) : new JsonArray(4);
                    if (!start) m["choice"]=-1;
                }
                return m;
            }
            JsonObject Ask(int id,string action,bool accepted, string label, Action<JsonObject>? alter=null)
            {
                var m=Request(id,action);
                alter?.Invoke(m);
                var answer=JsonSerializer.SerializeToNode(front.Handle(JsonNode.Parse(m.ToJsonString())!.AsObject()))!.AsObject();
                Ok((bool?)answer["accepted"]==accepted && (string?)answer["reason"]!="internal-error",
                   $"{id} {label} {(string?)answer["reason"]}");
                return answer;
            }
            void Choose(string? selection) => Environment.SetEnvironmentVariable("OF_JOB_EVENT_TRIAL",selection);
            Ok(ReferenceEquals(bridge.Catalog,live) && !bridge.Handles(66622),"disabled catalog unchanged");
            Ask(66622,"accept",false,"off");
            Choose("66622,99999");
            Ok(ReferenceEquals(AttachHere().Catalog,live),"unknown selection refused completely");
            Choose("66622");
            Ok(AttachHere().selected.Keys.SequenceEqual([66622]),"one selected");
            Choose("66622,66623");
            Ok(ReferenceEquals(AttachHere(maps:t=>t!=145).Catalog,live),"partial map refused completely");
            Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","1");
            Ok(ReferenceEquals(AttachHere().Catalog,live),"cannot use provisional skill unlock");
            Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
            bridge = AttachHere();
            front = Connect(bridge);
            Ok(bridge.selected.Count==2 && bridge.Catalog.Find(66621)==null &&
                bridge.Catalog.Find(66622)?.IsTrial==true && bridge.Catalog.Find(66623)?.IsTrial==true &&
                !bridge.Catalog.Reachable(66622) && !bridge.Catalog.Reachable(66623),"both isolated, no natural route claim");
            Ok(AttachHere(bridge.Catalog).selected.Count==0,"duplicate trial refused");
            actor = "blocked";
            Ask(66622,"accept",false,"unqualified archer");
            front.Handle(new JsonObject { ["type"]="quest-grant", ["quests"]=new JsonArray(66621,66622,66623) });
            Ok(!Current().ClientQuests!.Completed.Overlaps([66621,66622,66623]),"test grants blocked");
            actor = "eligible";
            var build = skills.Builds.First(b=>b.JobIds.Contains("BRD")).Id;
            void Kit(bool first, bool second, int cap=0)
            {
                var run = host.EnterFieldRun(Op("abilities"),"job-events",build,987UL,cap).Run!;
                Ok(run.JobId=="BRD" && run.Abilities.ContainsKey("brd.wardens_paean")==first &&
                   run.Abilities.ContainsKey("brd.armys_paeon")==second,
                   $"earned kit at cap {cap}, 3561={first}, 116={second}");
                host.EndFieldRun(Op("leave"),run.Id);
            }
            Kit(false,false);
            Ask(66623,"accept",false,"second route requires first");
            var nonce=0;
            foreach (var id in new[] {66622,66623})
            {
                var trial=bridge.selected[id];
                var npc=trial.Npc;
                var wait=trial.Wait;
                void Travel(JobEventTrial.Site where)
                {
                    zone=where.Zone;
                    position=where.Feet;
                    front.RefreshSpawns();
                }
                Travel(npc);
                Ask(id,"accept",false,"wrong actor",m=>m["npc"]=1006751);
                Ask(id,"accept",false,"missing acceptance",m=>m["scenes"]=new JsonArray(0));
                Ask(id,"accept",false,"cancelled",m=>m["cancelled"]=true);
                combat=true;
                Ask(id,"accept",false,"in battle");
                combat=false;
                position=npc.Feet+Vector3.UnitX*9;
                Ask(id,"accept",false,"too far");
                Travel(npc);
                Ask(id,"accept",true,"accept");
                Ask(id,"accept",false,"repeat");
                Ask(id,"complete",false,"cannot turn in before combat");
                Ask(id,"interact",false,"wrong territory");
                Travel(wait);
                Ok(desired.Count==0,"no spawn before witness");
                Ask(id,"interact",false,"wrong instance",m=>m["instance"]=0);
                Ask(id,"interact",false,"wrong action",m=>m["action"]=1);
                Ask(id,"interact",false,"no scene",m=>m.Remove("scene"));
                Ask(id,"interact",false,"name from client",m=>m["bnpcNameId"]=2051);
                Ask(id,"event-enemy-kill",false,"client cannot send kill");
                Ask(id,"talk",false,"client cannot send objective skip");
                Ask(id,"interact",false,"wrong object",m=>m["eobj"]=0);
                free=false;
                Ask(id,"interact",false,"pending map");
                free=true;
                Ask(id,"interact",true,"wait");
                Ask(id,"interact",false,"repeat wait");
                Ok(desired.Count==trial.Enemies.Count && desired.All(x=>x.QuestId==id && x.TerritoryId==zone) &&
                   desired.Select(x=>x.BNpcNameId).SequenceEqual(id==66622 ? new[]{2051,2051,2051} : [2049,2050]),
                   "quest-specific names and complete group");
                Ok(!host.QuestEventEnemyKill(Op("raw"),id,trial.Enemies[0].Row,trial.Enemies[0].Name).Accepted &&
                   !host.QuestComplete(Op("premature"),id,npc.Actor,-1).Accepted,"raw kill cannot advance");
                Ask(id,"abandon",true,"abandon clears witnesses");
                Ok(desired.Count==0 && !Current().ClientQuests!.Active.ContainsKey(id),"abandon despawn");
                Travel(npc);
                Ask(id,"accept",true,"fresh acceptance");
                Travel(wait);
                Ok(desired.Count==0,"new attempt needs own wait");
                Ask(id,"interact",true,"wait anew");
                var initial=desired.Reverse().ToArray();
                foreach (var s in initial)
                {
                    string who=$"qq{id}.1.{s.LayoutInstanceId}.{++nonce}";
                    var spawn=new FieldSpawn(who,s.LayoutInstanceId,"quest."+id,s.BNpcNameId,s.Name,s.BNpcBaseId,
                        s.Level,new((float)s.X,(float)s.Y,(float)s.Z),s.Yaw,"hearing",0,15,40,0,0,null,1,1,
                        new EnemyDefinition(who,s.Name,default,100),"synthetic-job-event");
                    var kill=new FieldKillView(90,who,s.BNpcNameId,s.Name,s.Level,zone,0);
                    var hit=new CombatEvent(8,25,"enemy-defeated",actor,who,null,0,0,null);
                    var receipt=Bridge.KillReceiptKey(who,kill.Generation,null);
                    var count=desired.Count;
                    Ok(front.OnEnemyDefeated(kill.BNpcNameId,"untrusted"+nonce,who).Count==0,
                        "missing authoritative death");
                    Ok(bridge.Observe(kill,spawn,actor,null)==null,"live enemy");
                    corpses.Add(who);
                    Ok(bridge.Observe(kill,spawn,actor,1)==null &&
                       bridge.Observe(kill,spawn,"wrong",null)==null &&
                       bridge.Observe(kill with {TerritoryId=153},spawn,actor,null)==null &&
                       bridge.Observe(kill,spawn with {BNpcBaseId=0},actor,null)==null &&
                       bridge.Observe(kill with {BNpcNameId=0},spawn,actor,null)==null &&
                       bridge.Observe(kill,spawn with {Home=spawn.Home+Vector3.UnitX*8},actor,null)==null &&
                       bridge.Observe(kill,spawn with {Home=spawn.Home+Vector3.UnitY*7},actor,null)==null &&
                       bridge.Observe(kill,spawn with {InstanceId=0},actor,null)==null,
                       "duty, character, map, template, unnamed and placement mismatch");
                    if (id==66623)
                        Ok(bridge.Observe(kill with {BNpcNameId=273},spawn with {BNpcNameId=273},actor,null)==null,
                           "ambient name cannot replace quest spawn");
                    using (bridge.Observe(kill,spawn,actor,null))
                    {
                        actor="blocked";
                        Ok(!bridge.Defeat(Op,id,1,(int)s.LayoutInstanceId,s.BNpcNameId,who,receipt).Accepted,
                           "actor changed during death");
                        actor="eligible";
                    }
                    using (bridge.Observe(kill,spawn,actor,null))
                        Ok(!bridge.Defeat(Op,id,1,(int)s.LayoutInstanceId,s.BNpcNameId,who,"stale").Accepted,
                            "receipt belongs to a different generation");
                    var accepted=Bridge.Defeated([hit],zone,90,25,[new FieldWorlds.FieldDeath(kill,spawn)]);
                    Ok(accepted.Length==1 && Bridge.Defeated([hit],zone,94,25,[new FieldWorlds.FieldDeath(kill,spawn)]).Length==0,
                       "only fresh combat defeat");
                    using (bridge.Observe(accepted[0].Kill,accepted[0].Spawn,actor,null))
                        Ok(front.OnEnemyDefeated(kill.BNpcNameId,receipt,who).Count==1,"one advance from matched defeat");
                    Ok(desired.Count==count-1 && front.OnEnemyDefeated(kill.BNpcNameId,receipt,who).Count==0 &&
                        bridge.Observe(kill,spawn,actor,null)==null,"one placement credited once");
                    if (count==initial.Length)
                    {
                        host.Dispose();
                        host=Open();
                        bridge=AttachHere();
                        front=Connect(bridge);
                        front.RefreshSpawns();
                        Ok(desired.Count==count-1 && !desired.Any(x=>x.LayoutInstanceId==s.LayoutInstanceId),
                            "partial reconnect keeps distinct credits");
                    }
                    if (desired.Count>0)
                    {
                        Travel(npc);
                        Ask(id,"complete",false,"missing group member");
                        Travel(wait);
                        Ok(desired.Count==count-1,"uncredited only on return");
                    }
                }
                Ok(Current().ClientQuests!.Active[id].Seq==255 && desired.Count==0,"entire group required");
                Ask(id,"complete",false,"wrong report map");
                Travel(npc);
                Ask(id,"complete",false,"wrong reward scene", m=>m["scenes"]=new JsonArray(5));
                Ask(id,"complete",false,"unexpected choice", m=>m["choice"]=0);
                var remove=host.InventoryOperate(Op("remove"),new("move",InvContainers.Equipped,13,0,0,bag,slot,0,0));
                Ok(remove.Result.Accepted && remove.Job=="ARC","crystal removed");
                Ask(id,"complete",false,"no matching job");
                var reEquip=host.InventoryOperate(Op("replace"),new("exchange",bag,slot,0,0,InvContainers.Equipped,13,0,0));
                Ok(reEquip.Result.Accepted && reEquip.Job=="BRD","crystal replaced");
                var before=Current();
                var outcome=Ask(id,"complete",true,"report");
                var after=Current();
                var expected=bridge.Catalog.QuestExp!.Career(400,trial.Entry.Level,before.Progress["ARC"].Level,
                    RunService.CareerExperienceToNext(before.Progress["ARC"].Level));
                Ok(expected>0 && (long?)outcome["reward"]?["exp"]==expected && after.Gil==before.Gil &&
                    after.ClientQuests!.Completed.Contains(id) && after.RewardedQuestIds.Contains(id) &&
                    after.JobQuests[id].Status=="completed" && after.UnlockFlags.Contains("jobquest."+id),
                    "source reward and permanent flag");
                Ask(id,"complete",false,"duplicate report");
                Kit(true,id==66623);
                Kit(false,false,34);
                Kit(true,false,35);
                Ok(Current().Progress["ARC"].Experience==after.Progress["ARC"].Experience &&
                    Current().Progress["ARC"].Level==after.Progress["ARC"].Level,"no repeat experience");
            }
            host.Dispose();
            host=Open();
            bridge=AttachHere();
            front=Connect(bridge);
            Ok(Current().RewardedQuestIds.IsSupersetOf([66621,66622,66623]) &&
               Current().ClientQuests!.Completed.IsSupersetOf([66621,66622,66623]) &&
               Current().SelectedJobId=="BRD","closed receipts survive reconnect");
            Ask(66623,"complete",false,"no duplicate after reconnect");
            Kit(true,true);
        }
        finally { host.Dispose(); }
    }
}
