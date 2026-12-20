using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Survey
{
    // The production map loader and the offline result projector are independent.
    // Neither loading a map nor observing a candidate actor grants a victory.
    static int CheckLeviathan()
    {
        const int quest=66897, cfc=72, territory=281, content=20017, marker=4600249;
        const int room=7101; // distinct from both CFC and InstanceContent
        const string bg="o1fa";
        Flags(false);
        string data=Path.Combine(Root,"data/original-client");
        string duties=Path.Combine(data,"duties");
        static JsonNode Read(string path)=>JsonNode.Parse(File.ReadAllBytes(path))!;
        static Vector3 Pos(JsonNode point)=>new((float)point[0]!, (float)point[1]!, (float)point[2]!);
        var sheet=Read(Path.Combine(duties,"cfc-72.json"));
        var row=sheet["duty"]!;
        var contract=Read(Path.Combine(duties,"result-contracts/72.json"));
        var objective=contract["objectives"]!.AsArray().Single()!;
        Need((int)row["cfc"]! == cfc && (int)row["territoryType"]! == territory &&
             (string?)row["bg"] == bg && (int)row["instanceContentRow"]! == content &&
             (int)row["unlock"]!["msqQuest"]!["id"]! == quest && (int)row["totalPlayers"]! == 8 &&
             (int)row["levelRequired"]! == 50 && (int)row["levelSync"]! == 50, "duty identity");
        Need((int)contract["cfc"]! == cfc && (int)contract["territory"]! == territory &&
             (int)contract["quest"]! == quest && (int)contract["partySize"]! == 8 &&
             (int)contract["clearSequence"]!.AsArray().Single()! == 1 && (int)objective["seq"]! == 1 &&
             (int)objective["result"]! == 5010000 && (bool)objective["acceptsClear"]! &&
             (int)objective["territories"]!.AsArray().Single()! == territory, "result row");
        var candidate=Read(Path.Combine(duties,"e27-2/cfc-72.json"));
        var boss=candidate["boss"]!;
        Need((bool?)contract["registered"] == false && contract.AsObject().ContainsKey("finalDeathBinding") &&
             contract["finalDeathBinding"]==null && (string?)candidate["registration"]!["state"]=="held" &&
             (bool?)candidate["registration"]!["registered"]==false && boss.AsObject().ContainsKey("finalBody") &&
             boss["finalBody"]==null && (string?)boss["nameVerdict"]=="candidate-conflicting" &&
             (int)boss["bnpcNameId"]! == 2550 && (int)boss["alsoNameRows"]!.AsArray().Single()! == 2505 &&
             boss["rejectedBases"]!.AsArray().Select(x=>(int)x!["bnpcBase"]!).Order().SequenceEqual([2696,2765]) &&
             boss["heldBodies"]!.AsArray().Select(x=>(int)x!["bnpcBase"]!).Order().SequenceEqual([2663,2695]) &&
             sheet["bosses"]!.AsArray().Count==0 && sheet["monsterGroups"]!.AsArray().Count==0 &&
             !File.Exists(Path.Combine(data,"spawns/encounters/281.json")), "review changed battle evidence");
        Need(!DutyCatalog.Load(duties).Duties.ContainsKey(cfc) &&
             QuestCatalog.Load(Path.Combine(data,"quests/playable.json")).Find(quest)==null,
             "unreviewed live registration");

        var packs=Read(Path.Combine(Root,"work/codex/integration/terrain-runtime/packs.json"))["packs"]!.AsArray();
        var pack=packs.Single(p=>(int)p!["territoryId"]! == territory)!;
        Need((int)pack["cfc"]! == cfc && (string?)pack["kind"]=="instance" && (string?)pack["bgName"]==bg &&
             (int)pack["sites"]!.AsArray().Single()! == marker && pack["pops"]!.AsArray().Count==0,
             "reviewed private site");
        var original=Read(Path.Combine(Root,"work/codex/cache/territories/o1fa/scene/markers.json"))["markers"]!;
        var mechanic=original["popRanges"]!.AsArray().Single()!;
        Need((int)mechanic["InstanceId"]! == 4621154 && (string?)mechanic["layer"]=="LVD_gimmick_01" &&
             sheet["entrance"]!["nearestPopRange"]==null, "mechanic marker is not an approved player start");
        var site=original["eventObjects"]!.AsArray().Single(x=>(int)x!["InstanceId"]! == marker)!;
        var eobj=sheet["eventObjects"]!.AsArray().Single(x=>(int)x!["instanceId"]! == marker)!;
        var arrival=sheet["entrance"]!["marker"]!;
        var point=Pos(arrival["position"]!);
        Need((int)site["nativeData"]!["ParentData"]!["BaseId"]! == 2000182 &&
             (int)eobj["eobjBase"]! == 2000182 && (int)arrival["instanceId"]! == marker &&
             Vector3.Distance(point,Pos(site["position"]!))<0.02f &&
             Vector3.Distance(point,Pos(eobj["position"]!))<0.02f &&
             (string?)sheet["entrance"]!["tier"]=="INFERRED", "candidate marker alignment");
        Need(TerritoryCatalog.Load(Root,false).Map(territory)==null, "baseline exposes private map");
        Environment.SetEnvironmentVariable("OF_EXPANSION_TERRAIN","1");
        var maps=TerritoryCatalog.Load(Root,false);
        Need(maps.Map(territory)==null && !maps.RegisterInstance(territory,"f1fb",null) &&
             !maps.RegisterInstance(374,bg,null) && maps.Map(territory)==null, "foreign map registration");
        Need(maps.RegisterInstance(territory,bg,(string?)row["placeName"]), "private map load");
        var map=maps.Map(territory)!;
        Need(map is {Kind:"instance", TerritoryId:territory, BgName:bg, Exits.Count:0, Pops.Count:0} &&
             map.BgPath==(string?)pack["bgPath"] && map.Collision.World.TriangleCount==2612 &&
             map.Collision.World.TriangleCount==(int)pack["triangles"]!, "collision and private bounds");
        var floor=FieldTerritory.Stand(map.Collision,point) ?? throw new InvalidDataException("no entry floor");
        Need(Vector3.Distance(floor,point)<=2 && maps.RegisterInstance(territory,bg,null) &&
             ReferenceEquals(map,maps.Map(territory)), "grounding and stable map identity");

        var catalog=QuestCatalog.LoadOfflineContinuation(Root);
        var q=catalog.Find(quest)!;
        Need(q is {IsTrial:true,IssuerNpc:1008693,ReceiverNpc:1002694} && q.Previous.SequenceEqual([66896]) &&
             q.InstanceCfcIds.SequenceEqual([cfc]) && q.Step(1)?.Type=="instance-entry" &&
             q.NextSeq(1)==255 && q.Step(255)?.Type=="report", "offline quest binding");
        var results=new DutyQuestResults(Path.Combine(duties,"result-contracts"));
        var def=new DutyDef(cfc,(string)row["tcName"]!,territory,8,50,50,(int)row["timeLimitMin"]!,
            quest,[],[],[floor.X,floor.Y,floor.Z],null,0) {InstanceContentRow=content};
        DutySession Attempt(int id=room,DutyDef? from=null)=>
            new(from??def,id,DutyParty.Plan(8,"damage")!,(0,0,0,0,0));
        string save=Path.Combine(Work,"leviathan-"+Guid.NewGuid().ToString("N")+".json");
        Need(!File.Exists(save), "new fixture path");
        var jobs=JobData.LoadManifest(Path.Combine(Root,"data/jobs"));
        var items=ItemCatalog.Load(Path.Combine(data,"items/items.json"));
        var starter=StarterData.Load(Root);
        RunService Open()
        {
            var runs=new RunService(jobs,save,saveMode:SaveMode.Deferred);
            runs.AttachItems(items,starter);
            runs.AttachQuests(catalog);
            return runs;
        }
        Operation Op()=>new($"tide-{++serial}","fixture","synthetic");
        (long Gil,int Items) Balance(RunService runs)
        {
            var bag=runs.GetInventorySnapshot(Op());
            return (bag.Gil,bag.Slots.Where(s=>s.ItemId==7060).Sum(s=>s.Quantity));
        }
        (long Gil,int Items) expected;
        using (var runs=Open())
        {
            runs.CreateCharacter(Op(),"PGL");
            runs.GrantCareerExperience(Op(),"PGL",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
            Need(!runs.QuestAccept(Op(),quest,q.IssuerNpc).Accepted, "missing prerequisite");
            runs.QuestGrant(Op(),[66896]); // only the preceding quest in this independent fixture
            Need(!runs.RegisterOfflineTrial(Op(),Attempt()), "registration before acceptance");
            Need(runs.QuestAccept(Op(),quest,q.IssuerNpc).Accepted, "quest accepted");
            int Stage()=>runs.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==quest).Seq;
            var before=Balance(runs);
            Need(Stage()==1 && !runs.QuestComplete(Op(),quest,q.ReceiverNpc,-1).Accepted &&
                 !runs.QuestDutyCleared(Op(),cfc).Accepted, "no early report or raw CFC result");

            var shortParty=Attempt();
            shortParty.Party.RemoveAt(1);
            Need(!runs.RegisterOfflineTrial(Op(),shortParty) && !runs.RegisterOfflineTrial(Op(),Attempt(0)) &&
                 !runs.RegisterOfflineTrial(Op(),Attempt(from:def with {Territory=374})) &&
                 !runs.RegisterOfflineTrial(Op(),Attempt(from:def with {InstanceContentRow=cfc})),
                 "bad identity or undersized party");
            var missing=Attempt();
            Need(missing.Enter(1)==null && !missing.DirectorCleared(room,territory,content),
                 "unregistered receipt");
            DutySession Enter(int number)
            {
                var trial=Attempt(number);
                Need(DutyParty.HasFullParty(trial.Party,8) && runs.RegisterOfflineTrial(Op(),trial) &&
                     !runs.RegisterOfflineTrial(Op(),trial) && trial.Enter(1)==null, "fresh full-party session");
                return trial;
            }
            QuestOutcome Apply(DutySession session,int observed=room,int zone=territory)=>
                runs.ClearOfflineTrial(Op(),session,results,zone,observed);
            var abandoned=Enter(room-2);
            Need(abandoned.Wipe()==null && !Apply(abandoned,room-2).Accepted && Stage()==1,
                 "wipe without a result");
            Need(abandoned.Leave()==null && !abandoned.DirectorCleared(room-2,territory,content) &&
                 !Apply(abandoned,room-2).Accepted && Stage()==1, "withdrawal cannot complete quest");
            var oldRoom=Enter(room-1);
            Need(oldRoom.DirectorCleared(room-1,territory,content), "synthetic previous room");
            var stale=Enter(room);
            Need(stale.DirectorCleared(room,territory,content), "synthetic superseded attempt");
            var current=Enter(room);
            Need(!Apply(oldRoom,room-1).Accepted && !Apply(oldRoom).Accepted, "different room");
            Need(!Apply(stale).Accepted, "different attempt reusing the same room");
            Need(!Apply(current).Accepted && !current.DirectorCleared(room+1,territory,content) &&
                 !current.DirectorCleared(room,374,content) && !current.DirectorCleared(room,territory,cfc),
                 "unearned or mismatched result");
            foreach(int name in new[]{2505,2550})
                foreach(int basis in new[]{2663,2695,2696,2765})
                    Need(current.BossDown(name,baseId:basis)=="not-a-boss" &&
                         current.Phase==DutyPhase.Entered && !current.BossesDown.Any(),
                         $"unproven name/base {name}/{basis}");
            var member=current.Party[^1];
            current.Party.RemoveAt(current.Party.Count-1);
            Need(!current.DirectorCleared(room,territory,content), "lost member before result");
            current.Party.Add(member);
            Need(current.DirectorCleared(room,territory,content) &&
                 !current.DirectorCleared(room,territory,content), "synthetic director result once");
            current.Party.RemoveAt(current.Party.Count-1);
            Need(!Apply(current).Accepted, "lost member before projection");
            current.Party.Add(member);
            Need(!Apply(current,room+1).Accepted && !Apply(current,zone:374).Accepted &&
                 !runs.QuestDutyCleared(Op(),cfc,current).Accepted, "projection requires bound observation");
            Need(Stage()==1 && Balance(runs)==before, "failed probes moved quest or awarded items");
            var moved=Apply(current);
            Need(moved.Accepted && moved.Entry is {Quest:quest,Seq:255} && Stage()==255 &&
                 !Apply(current).Accepted && current.Leave()==null, "one projection to report");
            Need(!runs.QuestComplete(Op(),quest,q.IssuerNpc,-1).Accepted && Balance(runs)==before,
                 "wrong receiver or award before report");
            expected=(before.Gil+2908,before.Items+5);
            Need(runs.QuestComplete(Op(),quest,q.ReceiverNpc,-1).Accepted &&
                 !runs.QuestComplete(Op(),quest,q.ReceiverNpc,-1).Accepted && Balance(runs)==expected,
                 "single quest award");
        }
        using (var restored=Open())
        {
            var log=restored.GetQuestSnapshot(Op());
            Need(log.Completed.Contains(quest) && log.Active.All(q=>q.Quest!=quest) &&
                 !restored.QuestComplete(Op(),quest,q.ReceiverNpc,-1).Accepted && Balance(restored)==expected,
                 "single award after reload");
        }
        var evidence=new
        {
            kind="offline-terrain-and-synthetic-quest-receipt", checks, quest, cfc, content, territory, bg,
            marker, markerKind="inferred-entry", grounded=new[]{floor.X,floor.Y,floor.Z},
            triangles=map.Collision.World.TriangleCount, mechanicPop=(int)mechanic["InstanceId"]!,
            verifiedPopRanges=map.Pops.Count,
            fullParty=8, from=1, to=255, questGil=2908, questItem=7060, quantity=5,
            wrongRoomDenied=true, staleAttemptDenied=true, duplicateRewardDenied=true, reloaded=true,
            hostRegistered=false, liveCombatVerified=false, finalBodyVerified=false
        };
        File.WriteAllText(Path.Combine(Work,"leviathan.json"),
            JsonSerializer.Serialize(evidence,new JsonSerializerOptions{WriteIndented=true})+"\n");
        Console.WriteLine($"PASS {checks} CFC72 checks: map 281 at {floor}, synthetic 66897 1 -> 255 -> report once. Live battle OPEN.");
        return 0;
    }
}
