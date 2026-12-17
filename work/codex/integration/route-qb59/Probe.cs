using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    if (args is not ["guarded"]) throw new ArgumentException("Expected guarded");
    var root = Environment.CurrentDirectory;
    var data = Path.Combine(root,"data","original-client");
    var work = Path.Combine(root,"work","e27","suite","route-qb59");
    if (!Directory.Exists(work) || (File.GetAttributes(work) & FileAttributes.ReparsePoint) != 0)
        throw new InvalidOperationException("Missing isolated directory");
    var sandbox = Path.Combine(work,"of-selftest-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(sandbox);
    var path = Path.Combine(sandbox,"synthetic.json");
    int checks = 0;
    void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(label);
        checks++;
    }
    var quests = QuestCatalog.Load(Path.Combine(data,"quests","playable.json"));
    var source = quests.Find(66347) ?? throw new InvalidDataException("Quest not present");
    Need(source.Previous.SequenceEqual([66346]) && source.IssuerNpc == 1006264 &&
         source.ReceiverNpc == 1006266 && source.Step(1) is { Type:"talk", TargetNpcs:[1006265] } &&
         source.NextSeq(1) == 255, "unexpected quest shape");
    Need(!quests.Battles.Served(66347) && !quests.Reachable(66347), "battle became reachable; review guard");
    using var service = new RunService(JobData.LoadManifest(Path.Combine(root,"data/jobs")),path,saveMode:SaveMode.Deferred)
        { OriginalKitRuns=true, OriginalSoulCrystals=true, QuestLockInterim=false };
    service.AttachItems(ItemCatalog.Load(Path.Combine(data,"items/items.json")), StarterData.Load(root));
    service.AttachQuests(quests);
    int count=0;
    string actor="probe";
    Operation Op(string step) => new($"qb59-{++count}-{step}", "local", actor);
    void Setup(string id)
    {
        actor=id;
        service.CreateCharacter(Op("create"),"ACN");
        service.GrantCareerExperience(Op("level"),"ACN", Enumerable.Range(1,29).Sum(RunService.CareerExperienceToNext));
        var first = service.GetQuestSnapshot(Op("no-prerequisite"));
        Need(first.Level==30 && !first.Completed.Contains(66347), "fresh test setup");
        Need(!service.QuestAccept(Op("too-early"),66347,1006264).Accepted, "prerequisite not enforced");
        var ready = service.QuestGrant(Op("synthetic-prerequisite"), [66346]);
        Need(ready.Completed.Contains(66346) && !ready.Completed.Contains(66347), "synthetic prerequisite isolation");
    }
    var host = new QuestHost(service,Op,_=>{}) { StationEventEnemies = true };
    bool Request(string name,int npc,string? rejection=null)
    {
        var reply = host.Handle(new JsonObject {
            ["type"]="quest-op", ["questId"]=66347, ["op"]=name, ["ctx"]=(long)count+1,
            ["npc"]=npc, ["choice"]=-1, ["questBattleId"]=59, ["won"]=true
        });
        var message=JsonSerializer.SerializeToNode(reply)!;
        Need((string?)message["type"]=="quest-result" && (string?)message["op"]==name &&
            (int?)message["questId"]==66347, "unexpected response for "+name+" "+(string?)message["reason"]);
        if (rejection!=null)
            Need((string?)message["reason"]==rejection, "wrong refusal for "+name+" "+(string?)message["reason"]);
        return (bool)message["accepted"]!;
    }
    int Stage() => service.GetQuestSnapshot(Op("stage")).Active.FirstOrDefault(x=>x.Quest==66347)?.Seq ?? -1;
    bool Complete() => service.GetQuestSnapshot(Op("credit")).Completed.Contains(66347);
    {
        const string Deny="qb59-outcome-unavailable";
        Setup("new");
        Need(!Request("accept",1006264,Deny) && Stage()==-1 && !Complete(),"fresh offer was not refused");
        Setup("waiting");
        Need(service.QuestAccept(Op("synthetic-active"),66347,1006264).Accepted && Stage()==1, "active fixture");
        foreach (var operation in new[]{"talk","battle-check","battle-enter","battle-result","complete"})
            Need(!Request(operation,1006265,Deny) && Stage()==1 && !Complete(),"progress leak "+operation);
        host.StationEventEnemies = false;
        Need(!Request("abandon",0,"unknown-op") && Stage()==1 && !Complete(), "abandon was enabled unexpectedly");
        host.StationEventEnemies = true;
        Need(Request("abandon",0) && Stage()==-1 && !Complete(), "cannot abandon active fixture");
        Setup("stale");
        Need(service.QuestAccept(Op("synthetic-active"),66347,1006264).Accepted &&
            service.QuestTalk(Op("synthetic-stale"),66347,1006265).Accepted && Stage()==255, "stale fixture");
        Need(!Request("complete",1006266,Deny) && Stage()==255 && !Complete(),"unverified report gained credit");
        Need(Request("abandon",0) && Stage()==-1 && !Complete(),"cannot release stale fixture");
    }
    Console.WriteLine($"QB59 GUARD checks={checks} rewards=0 battles=0");
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine($"{ex.GetType().Name}: {ex.Message}");
    return 1;
}
