using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try
{
    CheckAll(args.Single());
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine($"Event-item audit failed: {error.GetType().Name}: {error.Message}");
    return 1;
}

static void CheckAll(string mode)
{
    bool proposal = mode=="proposal";
    var here = new DirectoryInfo(Environment.CurrentDirectory);
    if (here.Name!="handover-guard" || here.Parent?.Name!="integration" || mode!=(proposal ? "proposal" : "original"))
        throw new InvalidOperationException("Run via verify.ps1");
    var root = Path.GetFullPath(Path.Combine(here.FullName,"../../../.."));
    var privateRoot = Path.GetFullPath(Path.Combine(root,"work/e27/suite/handover-guard"));
    var trial = Path.Combine(privateRoot,mode);
    if (!AppContext.BaseDirectory.StartsWith(Path.Combine(privateRoot,"shared",".artifacts")+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))
        throw new InvalidOperationException("Use the designated scratch path");
    string FileQ(string file) => Path.Combine(root,"data/original-client/quests",file);
    static JsonNode Read(string file) => JsonNode.Parse(File.ReadAllBytes(file))!;
    int checks=0;
    void Check(bool ok, string why)
    {
        if (!ok) throw new InvalidDataException(why);
        ++checks;
    }

    foreach (string key in new[]{"OF_QUEST_ALLOW_HANDOVER","OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_REPORT_TRADE"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM","0");
    Environment.SetEnvironmentVariable("OF_QUEST_ITEM_RECEIPTS", proposal ? "1" : null);
    var table = Read(FileQ("playable.json"))["quests"]!.AsArray();
    var book = QuestCatalog.Load(FileQ("playable.json"));
    var rules = new QuestRules(book);
    var columns = new List<string> { "quest,seq,npc,type,reportNpc,reachable,wrongItemAccepted,emptyAndWrongAccepted,completeWithoutReceipt,completeAfterWrong,completeWithReportSwitchOff" };
    foreach(var row in table)
    {
        var q = book.Find((int)row!["questId"]!)!;
        foreach(var s in row["steps"]!.AsArray())
        {
            var seq=(int)s!["seq"]!;
            var st=q.Step(seq)!;
            if (st.Type!="deliver-item" && st.ReportTradeNpc==0 &&
                !(s["interactions"]?.AsArray().Any(i=>i!["handsOverItems"]?.GetValue<bool>()==true) ?? false)) continue;
            foreach(int npc in st.TargetNpcs)
            {
                // Deliberately independent stage probes, no reward API and no claim of reachability.
                var active = new QuestProgress { Seq=seq, AcceptJob=5 };
                var log = new ClientQuestLog();
                log.Active[q.Id]=active;
                var empty = rules.HandOver(log,q,npc,2999999).Ok;
                log.Active[q.Id]=active=new QuestProgress { Seq=seq, AcceptJob=5 };
                if(q.Vars?.At(seq) is { } source)
                    foreach(var x in source.Items) if(x.Seed.HasValue) active.Counters[x.Var]=x.Seed.Value;
                bool before = rules.CompleteBlock(log,q,npc)==null;
                Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE",null);
                bool switchOff = rules.CompleteBlock(log,q,npc)==null;
                Environment.SetEnvironmentVariable("OF_QUEST_REPORT_TRADE","1");
                bool wrong = rules.HandOver(log,q,npc,2999999).Ok;
                bool after = rules.CompleteBlock(log,q,npc)==null;
                columns.Add(string.Join(",",q.Id,seq,npc,st.Type,st.ReportTradeNpc,book.Reachable(q.Id),wrong,empty,before,after,switchOff));
            }
        }
    }
    File.WriteAllLines(Path.Combine(trial,"scope.csv"),columns);
    int CountRows(int field) => columns.Skip(1).Count(s=>s.Split(',')[field]=="True");
    var samples=new List<object>();
    var checkedRoutes = new[]{
        (Quest:65839,Seq:1,Npc:1001455,Scene:1,Item:2000199,Key:"UI8BH"),
        (Quest:65839,Seq:255,Npc:1001541,Scene:4,Item:2000238,Key:"UI8BL"),
        (Quest:65916,Seq:1,Npc:1001280,Scene:1,Item:2000186,Key:"UI8BH"),
        (Quest:65916,Seq:2,Npc:1000483,Scene:2,Item:2000187,Key:"UI8BL"),
        (Quest:65916,Seq:255,Npc:1000741,Scene:3,Item:2000188,Key:"UI8CH"),
        (Quest:65982,Seq:255,Npc:1000100,Scene:1,Item:2000240,Key:"UI8BH"),
        (Quest:65864,Seq:255,Npc:1002061,Scene:1,Item:2000368,Key:"UI8BH"),
        (Quest:66225,Seq:255,Npc:1000972,Scene:2,Item:2000520,Key:"UI8BH") };
    var requests = Read(Path.Combine(privateRoot,"proposal","scene-requests.json"));
    var results = new JsonObject();
    var skills=JobData.LoadManifest(Path.Combine(root,"data/jobs"));
    var scratch=Path.Combine(trial,".artifacts","synthetic-"+Guid.NewGuid().ToString("N")+".json");
    using var runs=new RunService(skills,scratch,saveMode:SaveMode.Deferred) { QuestLockInterim=false };
    runs.AttachQuests(book);
    var itemData = ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json"));
    var starter = StarterData.Load(root);
    if (proposal) runs.AttachItems(itemData,starter);
    var payouts = new List<(int Id,string Character,Operation Request,int Npc,int Choice,long Gil)>();
    string actor="";
    int serial=0;
    Operation Op(string key) => new($"delivery-{++serial}-{key}","offline",actor);
    var host = new QuestHost(runs,Op,_=>{});
    JsonNode Send(JsonObject m) => JsonSerializer.SerializeToNode(host.Handle(m))!;
    QuestEntry Active(int q) => runs.GetQuestSnapshot(Op("snapshot")).Active.Single(x=>x.Quest==q);

    foreach(var id in checkedRoutes.Select(s=>s.Quest).Distinct())
    {
        var q = book.Find(id)!;
        var lua = Read(Path.Combine(root,$"data/story/scenes/{id}.json"));
        var map = Read(FileQ($"scenes/{id}.json"));
        var rows=checkedRoutes.Where(x=>x.Quest==id).ToList();
        bool paired = id is 65864 or 66225;
        var sent = paired ? requests[id.ToString()]! : null;
        var answers = new JsonObject();
        if (paired) results[id.ToString()]=answers;
        actor=$"synthetic-{id}";
        runs.CreateCharacter(Op("new"),"ARC");
        runs.GrantCareerExperience(Op("level"),"ARC",Enumerable.Range(1,19).Sum(RunService.CareerExperienceToNext));
        Check(!runs.QuestAccept(Op("early"),id,q.IssuerNpc).Accepted,$"missing prerequisites {id}");
        runs.QuestGrant(Op("seed-previous"),q.Previous.ToArray());
        var accepted=runs.QuestAccept(Op("start"),id,q.IssuerNpc);
        Check(accepted.Accepted,$"accept {id} {accepted.Reason}");
        foreach(var row in rows)
        {
            var actorStep = q.Step(row.Seq)!;
            var call = lua["scenes"]!.AsArray().Single(s=>(int)s!["scene"]! == row.Scene)!["steps"]!
                .AsArray().Single(i=>(string)i!["method"]! == "NpcTrade")!["args"]!;
            string key=(string)call[3]!["define"]!;
            Check((string)call[0]!["define"]! == "NPC_TRADE_INVENTORY_MODE_EVENT" &&
                  (int)lua["defines"]![key]!["value"]! == row.Item && (int)call[4]! == 1 &&
                  actorStep.TargetNpcs.SequenceEqual([row.Npc]) && Active(id).Seq==row.Seq &&
                  Active(id).Counters.GetValueOrDefault(row.Key)==1,
                  $"literal item and server counter {id}/{row.Seq}");
            var descriptors=paired || id==65839
                ? map["interactions"]!.AsArray().Single(x=>(int)x!["sequence"]! == row.Seq && (int)x["actor"]!["id"]! == row.Npc)!["tradeItems"]!.DeepClone()
                : new JsonArray(new JsonObject {["define"]=key,["eventItemId"]=row.Item,["count"]=1});
            // Reconstruct only the existing scene -> host envelope. No packets, login or process startup.
            JsonObject Message() => new() {
                ["type"]="quest-op", ["op"]="hand-over", ["ctx"]=1L, ["questId"]=id,
                ["npc"]=row.Npc, ["seq"]=row.Seq, ["items"]=descriptors.DeepClone(),
                ["raw"]=new JsonArray(1,row.Item,1,0)
            };
            if (paired)
            {
                Check(q.Previous.SequenceEqual([id==65864 ? 66159 : 65950]) &&
                      q.IssuerNpc==(id==65864 ? 1002065 : 1002237) && q.NextSeq(0)==255 &&
                      actorStep.ReportTradeNpc==q.ReceiverNpc && q.ReceiverNpc==row.Npc &&
                      descriptors.AsArray().Count==2 && descriptors.AsArray().All(t=>
                        (string?)t!["define"]==key && (int)t["eventItemId"]! == row.Item && t["count"]==null) &&
                      JsonNode.DeepEquals(sent!["trade"], Message()), $"scene and source identity {id}");
                if (proposal)
                {
                    var career=JsonSerializer.Serialize(runs.GetCharacter("offline",actor).Career);
                    Check(!runs.QuestComplete(Op("premature"),id,row.Npc,0).Accepted &&
                          career==JsonSerializer.Serialize(runs.GetCharacter("offline",actor).Career),
                          $"no payment before trade {id}");
                }
            }
            bool Try(JsonObject body) => (bool)Send(body)["accepted"]!;
            var wrongNpc=Message();
            wrongNpc["npc"]=row.Npc+10000;
            Check(!Try(wrongNpc) && Active(id).Seq==row.Seq,$"wrong NPC {id}/{row.Seq}");
            var fromLog = new ClientQuestLog();
            var old=new QuestProgress{ Seq=row.Seq, ReportTradeConfirmed=row.Seq==255 ? row.Npc : 0 };
            old.Counters[row.Key]=1;
            fromLog.Active[id]=old;
            if(row.Seq==255)
               Check((rules.CompleteBlock(fromLog,q,row.Npc)!=null)==proposal,$"old NPC-only acknowledgment {id}");
            var wrong=Message();
            wrong["raw"]=new JsonArray(1,2999999,1,0);
            if (id==66225)
            {
                Check(QuestRules.View(id,old).ReportTradeConfirmed==(proposal ? 0 : row.Npc),
                      "NPC-only legacy marker must not skip a required receipt");
                Check(QuestRules.View(66226,old).ReportTradeConfirmed==row.Npc,"66226 resume unaffected");
            }
            if (paired) Check(JsonNode.DeepEquals(sent!["wrong"],wrong),$"negative request from scene {id}");
            var refused = Send(wrong);
            if (paired) answers["wrong"]=refused;
            bool allowedWrong=(bool)refused["accepted"]!;
            Check(allowedWrong!=proposal,$"wrong item {id}/{row.Seq}");
            int denied=0;
            if(proposal)
            {
                var before = JsonSerializer.Serialize(Active(id));
                void Negative(string reason,Action<JsonObject> amend)
                {
                    var body=Message();
                    amend(body);
                    Check(!Try(body) && JsonSerializer.Serialize(Active(id))==before,$"{id}/{row.Seq} {reason}");
                    denied++;
                }
                Negative("no raw",m=>m.Remove("raw"));
                Negative("bare yes",m=>m["raw"]=new JsonArray(1));
                Negative("cancel",m=>m["raw"]=new JsonArray(0,row.Item,1,0));
                Negative("wrong quantity",m=>m["raw"]=new JsonArray(1,row.Item,2,0));
                Negative("wrong sequence",m=>m["seq"]=row.Seq+1);
                Negative("unknown extra payload",m=>m["raw"]=new JsonArray(1,row.Item,1,99));
                Negative("partial response",m=>m["raw"]=new JsonArray(1,row.Item,1));
                Negative("cancelled",m=>m["cancelled"]=true);
                Negative("unknown count",m=>m["items"]![0]!["count"]=0);
                Negative("string item",m=>m["raw"]=new JsonArray(1,row.Item.ToString(),1,0));
                Negative("unmeasured slot",m=>m["slot"]=1);
                Negative("mixed slots",m=>m["slots"]=new JsonArray(2));
                Negative("inventory stack",m=>m["inventory"]=1);
                Negative("conflicting count",m=>m["quantity"]=2);
                Negative("excess descriptors",m=>m["items"]=new JsonArray(new JsonObject(),new JsonObject(),new JsonObject()));
                Negative("wrong descriptor",m=>m["items"]=new JsonArray(new JsonObject {["eventItemId"]=2999999}));
                Negative("conflicting explicit item",m=>m["eventItem"]=row.Item+1);
                Check(!runs.QuestHandOver(Op("npc-only"),id,row.Npc).Accepted,$"legacy NPC only {id}");
                if (paired)
                {
                    Negative("single descriptor",m=>m["items"]!.AsArray().RemoveAt(1));
                    Negative("wrong first reference",m=>m["items"]![0]!["eventItemId"]=row.Item+1);
                    Negative("wrong second reference",m=>m["items"]![1]!["eventItemId"]=row.Item+1);
                    Negative("second count",m=>m["items"]![1]!["count"]=2);
                    Negative("other direct route",m=>{
                        int other=id==65864 ? 2000520 : 2000368;
                        m["items"]![0]!["eventItemId"]=other;
                        m["items"]![1]!["eventItemId"]=other;
                        m["raw"]=new JsonArray(1,other,1,0);
                    });
                }
                else if (id!=65839)
                    Negative("duplicate on unique descriptor",m=>m["items"]!.AsArray().Add(m["items"]![0]!.DeepClone()));
                var acceptedTrade=Send(paired ? sent!["trade"]!.AsObject() : Message());
                Check((bool)acceptedTrade["accepted"]!,$"typed receipt accepted {id}/{row.Seq}");
                if (paired)
                {
                    answers["trade"]=acceptedTrade;
                    Check(acceptedTrade["entry"]!["reportTradeConfirmed"]?.GetValue<int>()==(id==66225 ? row.Npc : (int?)null),
                        $"reward reopen marker {id}");
                }
            }
            var entry=Active(id);
            Check(entry.Seq==(q.NextSeq(row.Seq)??255),$"state change {id}/{row.Seq}");
            if (proposal)
            {
                var proof=new QuestRules.EventItemReceipt(row.Seq,row.Item,1);
                old.Counters[row.Key]=0;
                Check(!rules.HandOver(fromLog,q,row.Npc,receipt:proof).Ok,$"missing owned count {id}/{row.Seq}");
                old.Counters[row.Key]=1;
                Check(rules.HandOver(fromLog,q,row.Npc,receipt:proof).Ok,$"verified identity {id}/{row.Seq}");
                if(row.Seq==255)
                {
                    Check(rules.CompleteBlock(fromLog,q,row.Npc)==null,$"verified report {id}");
                    old.Counters[row.Key]=0;
                    Check(rules.CompleteBlock(fromLog,q,row.Npc)=="trade-first",$"recheck count before reward {id}");
                    if (id==66225)
                    {
                        Check(QuestRules.View(id,old).ReportTradeConfirmed==0,"cannot reopen without holding");
                        old.Counters[row.Key]=1;
                        old.VerifiedReportItem++;
                        Check(QuestRules.View(id,old).ReportTradeConfirmed==0 &&
                              rules.CompleteBlock(fromLog,q,row.Npc)=="trade-first","cannot reopen with wrong item");
                    }
                }
            }
            if(row.Seq==255)
            {
                var again=Send(Message());
                if (paired) answers["retry"]=again;
                Check((bool)again["accepted"]! && JsonSerializer.Serialize(Active(id))==JsonSerializer.Serialize(entry),
                      $"same confirmation is idempotent {id}");
            }
            else
                Check(!Try(Message()),$"stale receipt denied {id}/{row.Seq}");
            samples.Add(new {quest=id, seq=row.Seq, item=row.Item, expectedNpc=row.Npc,
                             scene=row.Scene, wrongItemAccepted=allowedWrong,otherBadInputsRefused=denied});
        }
        if (proposal)
        {
            if (paired)
            {
                // Reload an isolated, just-created checkpoint before settlement. No production save is used.
                runs.Flush();
                string checkpoint=Path.ChangeExtension(scratch, $"{id}.pending.json");
                File.Copy(scratch,checkpoint);
                using var reopened=new RunService(skills,checkpoint,saveMode:SaveMode.Deferred){QuestLockInterim=false};
                reopened.AttachQuests(book);
                reopened.AttachItems(itemData,starter);
                var pending=reopened.GetQuestSnapshot(Op("pending")).Active.Single(x=>x.Quest==id);
                var owned=reopened.GetCharacter("offline",actor).Career;
                Check(pending.Seq==255 && pending.Counters.GetValueOrDefault("UI8BH")==1 &&
                      pending.ReportTradeConfirmed==(id==66225 ? 1000972 : 0) &&
                      !owned.RewardedQuestIds.Contains(id) && owned.ClientQuests!.Active[id].VerifiedReportItem==rows.Single().Item,
                      $"pending proof persisted without auto-reward {id}");
                var rehost=new QuestHost(reopened,Op,_=>{});
                var earned=JsonSerializer.SerializeToNode(rehost.Handle(sent!["complete"]!.AsObject()))!;
                answers["complete"]=earned;
                Check((bool)earned["accepted"]! && (bool)earned["cleared"]! &&
                      reopened.GetCharacter("offline",actor).Career.RewardedQuestIds.Contains(id),
                      $"complete from pending reload {id}");
                Check(!(bool)JsonSerializer.SerializeToNode(rehost.Handle(sent["complete"]!.AsObject()))!["accepted"]!,
                      $"duplicate completion after reload {id}");
            }
            var settle=Op("reward");
            int choice=paired || q.Rewards.OptionalItems.Count>0 ? 0 : -1;
            var receipt=runs.QuestComplete(settle,id,q.ReceiverNpc,choice);
            Check(receipt.Accepted && receipt.Cleared && receipt.Reward?.Gil==q.Rewards.Gil,
                $"settle item proof {id}: {receipt.Reason}");
            Check(receipt.Reward!.Notes.All(n=>!n.Contains("skipped")),$"no skipped reward {id}");
            var first=runs.GetCharacter("offline",actor);
            Check(first.Career.RewardedQuestIds.Contains(id) && first.Career.ClientQuests!.Completed.Contains(id) &&
                !first.Career.ClientQuests.Active.ContainsKey(id) && first.Career.Gil==receipt.Reward.GilAfter,$"settled {id}");
            var same=runs.QuestComplete(settle,id,q.ReceiverNpc,choice);
            Check(same.Accepted && JsonSerializer.Serialize(same)==JsonSerializer.Serialize(receipt) &&
                runs.Revision==first.Revision,$"same request replay {id}");
            Check(!runs.QuestComplete(Op("another"),id,q.ReceiverNpc,choice).Accepted &&
                JsonSerializer.Serialize(first.Career)==JsonSerializer.Serialize(runs.GetCharacter("offline",actor).Career),
                $"new request cannot claim twice {id}");
            payouts.Add((id,actor,settle,q.ReceiverNpc,choice,first.Career.Gil));
        }
    }
    if(proposal)
    {
        runs.Flush();
        runs.Dispose();
        using var verify = new RunService(skills,scratch,saveMode:SaveMode.Deferred) { QuestLockInterim=false };
        verify.AttachQuests(book);
        verify.AttachItems(itemData,starter);
        foreach(var item in payouts)
        {
            var persisted = verify.GetCharacter("offline",item.Character);
            Check(persisted.Career.RewardedQuestIds.Contains(item.Id) && persisted.Career.Gil==item.Gil,
                $"payment persisted {item.Id}");
            Check(verify.QuestComplete(item.Request,item.Id,item.Npc,item.Choice).Accepted &&
                  verify.Revision==persisted.Revision && verify.GetCharacter("offline",item.Character).Career.Gil==item.Gil,
                $"reload replay stable {item.Id}");
        }
    }
    // Use the existing offline Trial loader, with only the switches relevant to the three city profiles.
    var profiles=new List<object>();
    void Profile(string name, int[] ids, string[] switches)
    {
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL",string.Join(',',ids));
        foreach(string key in switches) Environment.SetEnvironmentVariable(key,"1");
        var original=FileQ("playable.json");
        var merged=QuestTrial.Resolve(original,root,Path.Combine(trial,".artifacts",name),ids,_=>{});
        var view=QuestCatalog.LoadTrial(merged,original);
        var loaded=ids.Where(i=>view.Find(i)!=null).ToArray();
        var probes=checkedRoutes.Select(x=>x.Quest).Distinct().Select(id=>
        {
            var def=view.Find(id)!;
            return new {id, previousListed=def.Previous.All(p=>view.Find(p)!=null),
               reachable=view.Reachable(id), ownCapabilities=def.Capabilities.All(c=>view.ServedFor(def,c)),
               allowedAfterPrevious=new QuestRules(view).AcceptBlock(
                   new ClientQuestLog{Completed=new SortedSet<int>(def.Previous)},def,"ARC",20,5)==null};
        }).ToArray();
        Check(ids.Length == loaded.Length, $"{name} missing {string.Join(',',ids.Except(loaded))}");
        profiles.Add(new {name,loadedCount=loaded.Length,missing=ids.Except(loaded).ToArray(),probes});
        foreach (string key in switches) Environment.SetEnvironmentVariable(key,null);
    }
    foreach(string key in new[]{"OF_OPENING","OF_QUEST_INTRO","OF_QUEST_SCENE_FLAGS","OF_QB_PROMPT",
             "OF_DUTY","OF_QUEST_EOBJ","OF_QUEST_EOBJ_SPAWN","OF_QUEST_EVENT_ENEMIES","OF_ROOM_WARP"})
        Environment.SetEnvironmentVariable(key,"1");
    Environment.SetEnvironmentVariable("OF_QUEST_CUTSCENE_FLAGS","0");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE","instance");
    Environment.SetEnvironmentVariable("OF_DUTY_WIRE","spawnid,acs-late");
    Profile("uldah-envoy",[66207,65843,65856,66039,69389,65872,66087,66088,66064],
            ["OF_QUEST_TRADE_MULTI","OF_QB18_TRIAL","OF_QB39","OF_QB38","OF_QUEST_VARS_SEED"]);
    Profile("gridania-forest",[65981,65711,69391,65665,65913,65915,65917,65923,65697,65983,65985,66043],
            ["OF_QB12","OF_QB14","OF_QB11"]);
    Profile("limsa-envoy",[65643,65645,66002,66003,66005,65938,65939,65951,65949,65950,66080,66081,66082],
            ["OF_QB35","OF_QUEST_EMOTE","OF_QUEST_SHIP_PARTS","OF_QB24","OF_QB36"]);
    if (proposal) File.WriteAllText(Path.Combine(trial,"scene-results.json"),results.ToJsonString());
    var data=new {mode, tableQuests=table.Count, targets=columns.Count-1,
        catalogReachableTargets=CountRows(5), wrongItemAccepted=CountRows(6), emptyAndWrongAccepted=CountRows(7),
        completeWithoutReceipt=CountRows(8), completeAfterWrong=CountRows(9),
        completeWithReportSwitchOff=CountRows(10), checks, host=samples, profiles,
        ordinaryInventorySlotsVerified=false, actualClientTested=false, syntheticSettlements=payouts.Count };
    File.WriteAllText(Path.Combine(trial,mode+".json"),JsonSerializer.Serialize(data,new JsonSerializerOptions { WriteIndented=true })+"\n");
    Console.WriteLine($"{mode}: {checks} checks, {columns.Count-1} target rows, {samples.Count} host cases.");
}
