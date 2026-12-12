using System.Text.Json;
using Reimagined.Runs;
Directory.SetCurrentDirectory(args[0]);
var catalog=QuestCatalog.Load(args[1]);
var q=catalog.Find(67747)!;var next=catalog.Find(67748)!;
var skills=JobData.LoadManifest("data/jobs");
using var svc=new RunService(skills,Path.GetFullPath("synthetic.json"));
svc.AttachQuests(catalog);svc.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"),StarterData.Load(Environment.CurrentDirectory));
int seq=0;string who="main";
Operation Op()=>new($"synthetic-{++seq}","owner-"+who,who);
void Check(bool ok,string what){if(!ok)throw new InvalidDataException(what);}
void Denied(QuestOutcome r,string why){Check(!r.Accepted && r.Reason==why && r.Reward==null,$"{r.Op}: {r.Reason} expected {why}");}
foreach(var name in new[]{"main","other","no-prior","under-level"}){
    who=name;svc.CreateCharacter(Op(),"GLA");
    svc.FixtureVeteran(Op(),name!="no-prior",name=="under-level"?59:60);
}
who="no-prior";Denied(svc.QuestAccept(Op(),q.Id,q.IssuerNpc),"prerequisite");
who="under-level";Denied(svc.QuestAccept(Op(),q.Id,q.IssuerNpc),"level");
who="main";
Check(!catalog.Reachable(q.Id),"optional candidate mistakenly advertised");
Denied(svc.QuestAccept(Op(),next.Id,next.IssuerNpc),"prerequisite");
Denied(svc.QuestAccept(Op(),q.Id,q.ReceiverNpc),"wrong-npc");
var entryOp=Op();
var accepted=svc.QuestAccept(entryOp,q.Id,q.IssuerNpc);
Check(accepted.Accepted && accepted.Entry?.Seq==255,"formal accept did not reach report");
Check(svc.QuestAccept(entryOp,q.Id,q.IssuerNpc).Entry?.Seq==255,"same receipt acceptance");
Denied(svc.QuestAccept(Op(),q.Id,q.IssuerNpc),"already-active");
File.WriteAllText("observed.json",JsonSerializer.Serialize(svc.GetQuestSnapshot(Op())));
var probe=new System.Diagnostics.ProcessStartInfo(args[2]) { UseShellExecute=false, CreateNoWindow=true };
foreach(var a in new[]{"-B","-X","utf8",args[3],args[1]})probe.ArgumentList.Add(a);
using var front=System.Diagnostics.Process.Start(probe)!;front.WaitForExit();
Check(front.ExitCode==0,"front predicate helper");
var gil=svc.GetInventorySnapshot(Op()).Gil;
var talk=svc.QuestTalk(Op(),q.Id,q.ReceiverNpc);
Denied(talk,"not-a-talk-step");
Check(svc.GetQuestSnapshot(Op()).Active.Single().Seq==255 && svc.GetInventorySnapshot(Op()).Gil==gil,"ordinary talk changed state");
Denied(svc.QuestComplete(Op(),q.Id,q.IssuerNpc,0),"wrong-npc");
who="other";Denied(svc.QuestComplete(Op(),q.Id,q.ReceiverNpc,0),"not-active");
who="main";
bool foreign=false;
try{svc.QuestComplete(new Operation("foreign","foreign-owner","main"),q.Id,q.ReceiverNpc,0);}
catch(RuleException ex) when(ex.Code=="character-owner-mismatch"){foreign=true;}
Check(foreign,"foreign character owner");
var turn=Op();
using var confirmed=JsonDocument.Parse(File.ReadAllBytes("conditional.json"));
var payload=confirmed.RootElement;
var reward=svc.QuestComplete(turn,payload.GetProperty("questId").GetInt32(),payload.GetProperty("npc").GetInt32(),payload.GetProperty("choice").GetInt32());
Check(reward.Accepted && reward.Reward?.Gil==1071,"conditional turn-in reward");
Check(svc.QuestComplete(turn,q.Id,q.ReceiverNpc,0).Reward?.Gil==1071,"same receipt reward replay");
Denied(svc.QuestComplete(Op(),q.Id,q.ReceiverNpc,0),"not-active");
Check(svc.GetInventorySnapshot(Op()).Gil==gil+1071,"duplicate payment");
var after=svc.GetQuestSnapshot(Op());
Check(after.Active.Count==0 && after.Completed.ToHashSet().SetEquals(new[]{67205,q.Id}),"conditional completion missing");
var nextAccept=svc.QuestAccept(Op(),next.Id,next.IssuerNpc);
Check(nextAccept.Accepted && nextAccept.Entry?.Seq==1,"successor failed rules check");
who="other";Denied(svc.QuestAccept(Op(),next.Id,next.IssuerNpc),"prerequisite");
Console.WriteLine(JsonSerializer.Serialize(new { quest=q.Id, priorHistory=67205, classJob="PLD",level=60,
    serviceAcceptSequence=accepted.Entry!.Seq,normalTalk=talk.Reason,catalogReachable=catalog.Reachable(q.Id),
    separateConditionalTurnInGil=reward.Reward!.Gil,successor=next.Id,conditionalSuccessorSequence=nextAccept.Entry!.Seq,
    activeSeeded=false,questGrantUsed=false,normalLiveRouteVerified=false }));
