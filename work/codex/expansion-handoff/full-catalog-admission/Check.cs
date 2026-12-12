using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

Directory.SetCurrentDirectory(args[0]);
var trusted=args[1]; var candidatePath=args[2];
var admission=QuestCatalogAdmission.Compare(trusted,candidatePath);
var all=QuestCatalog.Load(candidatePath);
var rawRules=new QuestRules(all);
var live=QuestCatalog.Load(trusted);
var extra=all.Quests.Keys.Except(live.Quests.Keys).ToArray();
var options=all.Quests.Values.Where(q=>q.Capabilities.Contains("unverified-optional-quest")).ToArray();
var exposed=options.Where(q=>rawRules.AcceptBlock(new(),q,"PLD",100,19)==null).ToArray();
void Check(bool ok,string what){if(!ok)throw new InvalidDataException(what);}
Check(live.Quests.Keys.All(admission.Allows) && extra.All(q=>!admission.Allows(q)),"host selection");
Check(exposed.Length==825 && extra.Length==5052 && options.Length==3828,"unexpected fixture counts");
foreach (string change in new[]{"row","alias","experience"}) {
    var directory=Directory.CreateDirectory("changed-"+change).FullName;
    var clone=JsonNode.Parse(File.ReadAllBytes(trusted))!.AsObject();
    if(change=="row") clone["quests"]!.AsArray()[0]!["name"]="changed";
    if(change=="alias") clone["aliases"]!.AsObject().Clear();
    var changedPath=Path.Combine(directory,"catalog.json");
    File.WriteAllText(changedPath,clone.ToJsonString());
    if(change!="experience") File.Copy(Path.Combine(Path.GetDirectoryName(trusted)!,"quest-exp.json"),Path.Combine(directory,"quest-exp.json"));
    try { QuestCatalogAdmission.Compare(trusted,changedPath); throw new Exception("accepted a changed "+change); }
    catch(InvalidDataException) { }
}
var skills=JobData.LoadManifest("data/jobs");
var itemData=ItemCatalog.Load("data/original-client/items/items.json");
var startData=StarterData.Load(Environment.CurrentDirectory);
var finalStates=new List<string>();
foreach(bool active in new[]{false,true}) {
    using var service=new RunService(skills,Path.GetFullPath($"state-{active}.json"));
    service.AttachQuests(active?admission.HostCatalog:live);
    service.AttachItems(itemData,startData);
    string who="first";string? repeat=null;
    int id=0;
    Operation Op(string purpose) => new(purpose=="quest-complete" && repeat!=null?repeat:$"case-{++id}","fixture-owner",who);
    var host=new FixtureHost(new QuestHost(service,Op,_=>{}),active?admission:null);
    JsonElement Request(string op,int quest,int npc=0) =>
        JsonSerializer.SerializeToElement(host.Handle(new JsonObject {["type"]="quest-op",["op"]=op,["questId"]=quest,["npc"]=npc}));
    void Refused(JsonElement r,string reason) => Check(!r.GetProperty("accepted").GetBoolean() && r.GetProperty("reason").GetString()==reason,reason+": "+r);
    bool Accepted(JsonElement r)=>r.GetProperty("accepted").GetBoolean();
    foreach(var (character,job) in new[]{("first","THM"),("second","GLA")}) {
        who=character;service.CreateCharacter(Op("create"),job);
        if(active) {
            foreach(var q in extra) Refused(Request("accept",q,all.Find(q)!.IssuerNpc),"quest-not-admitted");
            foreach(var op in new[]{"talk","interact","abandon","complete","hand-over","battle-enter","battle-result","range","intro-todo"})
                Refused(Request(op,exposed[0].Id),"quest-not-admitted");
            var grant=JsonSerializer.SerializeToElement(host.Handle(new JsonObject{["type"]="quest-grant",["quests"]=new JsonArray(65575,exposed[0].Id)}));
            Check(grant.GetProperty("error").GetString()=="quest-not-admitted","mixed grant");
            var snap=service.GetQuestSnapshot(Op("check"));Check(snap.Active.Count==0 && snap.Completed.Count==0,"refusal mutated state");
            Check(service.QuestAccept(Op("service"),exposed[0].Id,exposed[0].IssuerNpc).Reason=="unknown-quest","raw accept attached to full catalog");
        }
    }
    who="first";
    var variant=live.Find(65881)!;
    Check(Accepted(Request("accept",variant.Id,variant.IssuerNpc)),"class variant accept");
    Refused(Request("accept",65880,live.Find(65880)!.IssuerNpc),"alias-taken");
    var target=variant.Step(1)!.TargetNpcs.First();
    Refused(Request("talk",variant.Id,-1),"wrong-npc");
    Check(Accepted(Request("talk",variant.Id,target)),"intermediate targeted talk");
    Refused(Request("complete",variant.Id,variant.ReceiverNpc),"not-ready");
    who="second";
    Refused(Request("talk",variant.Id,target),"not-active");
    Refused(Request("accept",variant.Id,variant.IssuerNpc),"class");
    who="first";
    var accepted=live.Find(65575)!;
    Check(Accepted(Request("accept",accepted.Id,accepted.IssuerNpc)),"ordinary acceptance");
    Refused(Request("accept",accepted.Id,accepted.IssuerNpc),"already-active");
    Refused(Request("complete",accepted.Id,-1),"wrong-npc");
    var originalGil=service.GetInventorySnapshot(Op("gil")).Gil;
    repeat="repeat-complete";
    var first=Request("complete",accepted.Id,accepted.ReceiverNpc);
    var duplicate=Request("complete",accepted.Id,accepted.ReceiverNpc);
    repeat=null;
    Check(Accepted(first) && first.GetRawText()==duplicate.GetRawText(),"receipt replay");
    Refused(Request("complete",accepted.Id,accepted.ReceiverNpc),"not-active");
    Check(service.GetInventorySnapshot(Op("gil")).Gil==originalGil+accepted.Rewards.Gil,"paid twice");
    who="second";
    Refused(Request("complete",accepted.Id,accepted.ReceiverNpc),"not-active");
    Check(service.GetQuestSnapshot(Op("snap")).Completed.Count==0,"cross-character state");
    who="first";
    finalStates.Add(JsonSerializer.Serialize(service.GetQuestSnapshot(Op("snap"))));
}
Check(finalStates.Distinct().Count()==1,"approved gameplay differs when enabled");
Console.WriteLine(JsonSerializer.Serialize(new { approved=live.Quests.Count,deniedCandidateIds=extra.Length,
    blockedOptional=options.Length,eligibleLowLevel=exposed.Length,deniedHostAcceptRequests=2*extra.Length,
    aliasPairs=live.Aliases.Count,approvedRewardGil=live.Find(65575)!.Rewards.Gil,existingCharacterOutcomesMatch=true }));

sealed class FixtureHost(QuestHost real, QuestCatalogAdmission? gate)
{
    // In-process fixture only. Approved calls use the unmodified production host and service.
    public object? Handle(JsonObject message)
    {
        var type=(string?)message["type"];
        var id=(int?)message["questId"]??0;
        if (gate!=null && type=="quest-op" && (string?)message["op"]!="duty-cleared" && !gate.Allows(id))
            return new { accepted=false, reason="quest-not-admitted" };
        if (gate!=null && type=="quest-grant" && message["quests"] is JsonArray ids && ids.Any(v=>!gate.Allows((int)v!)))
            return new { type="quest-state", error="quest-not-admitted" };
        return real.Handle(message);
    }
}