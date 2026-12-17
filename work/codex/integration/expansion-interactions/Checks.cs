using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

try { return Run(args); }
catch (Exception error)
{
    Console.Error.WriteLine(error.ToString());
    return 1;
}

static int Run(string[] args)
{
    const int delivery = 67122, encouragement = 67129;
    const string selection = "OF_EXPANSION_QUEST_TRIAL";
    if (args.Length != 2) throw new ArgumentException("Run check.ps1 from this project.");
    var root = Path.GetFullPath(args[0]);
    var scratch = Path.GetFullPath(args[1]);
    if (Path.GetDirectoryName(scratch) != Path.Combine(root,"work","e27","suite","results") ||
        !Path.GetFileName(scratch).StartsWith("xq-interactions-",StringComparison.Ordinal) ||
        !Guid.TryParseExact(Path.GetFileName(scratch)["xq-interactions-".Length..],"N",out _) ||
        Directory.Exists(Path.Combine(scratch,"synthetic")))
        throw new ArgumentException("Fresh isolated build directory required.");
    scratch = Directory.CreateDirectory(Path.Combine(scratch,"synthetic")).FullName;

    int checks=0, serial=0, settlements=0, fullBags=0, reopened=0;
    var breakdown=new Dictionary<string,int>();
    void Check(bool condition,string message)
    {
        if (!condition) throw new InvalidDataException(message);
        ++checks;
    }
    var data=Path.Combine(root,"data","original-client");
    var skills=JobData.LoadManifest(Path.Combine(root,"data","jobs"));
    var items=ItemCatalog.Load(Path.Combine(data,"items","items.json"));
    var starter=StarterData.Load(root);
    var original=QuestCatalog.Load(Path.Combine(data,"quests","playable.json"));
    string[] flags = ["OF_E27_EXPANSION_NPCS","OF_QUEST_VARS","OF_SCENES_NEW","OF_QUEST_ALLOW_HANDOVER",
        "OF_QUEST_ITEM_RECEIPTS","OF_QUEST_EMOTE"];
    static void Set(string name,string? value)=>Environment.SetEnvironmentVariable(name,value);
    static bool Served(int id)=>id is 397 or 401;
    foreach (var flag in flags) Set(flag,"1");
    Set(selection,"67122,67129");
    var trials=ExpansionQuestTrials.Load(original,root,"67122,67129",true,Served,items,Console.WriteLine);
    var expansion=ExpansionQuestBridge.Attach(original,root,Served,Console.WriteLine,items);
    Check(trials.Routes.Count==2 && expansion.Catalog.Quests.Count==original.Quests.Count+2,"registration");
    var book=expansion.Catalog;
    foreach (int prior in new[]{67121,67128})
    {
        // The predecessor has its own field test. This selection only includes its successor.
        Check(book.Find(prior)==null && expansion.Contains(prior),"unexpected prerequisite availability");
    }
    void Registrations(string? chosen,bool hasDelivery,bool hasEmote,Func<int,bool>? maps=null,ItemCatalog? inventory=null)
    {
        Set(selection,chosen);
        var test=ExpansionQuestBridge.Attach(original,root,maps??Served,_=>{},inventory??items);
        Check((test.Catalog.Find(delivery)!=null)==hasDelivery && test.Contains(delivery)==hasDelivery &&
            test.Contains(67121)==hasDelivery && (test.Catalog.Find(encouragement)!=null)==hasEmote &&
            test.Contains(encouragement)==hasEmote && test.Contains(67128)==hasEmote &&
            test.Catalog.Quests.Count==original.Quests.Count+(hasDelivery?1:0)+(hasEmote?1:0),
            $"unexpected selection {chosen}: delivery={hasDelivery}, emote={hasEmote}");
    }
    const string both="67122,67129";
    foreach (string? bad in new string?[]{null,"","*","67122,67122","67129,","67121,67121","67129,67130","067129","67122,0"})
        Registrations(bad,false,false);
    // The two field routes are valid choices now. Missing local switches close
    // only those routes, not their independently selected successors.
    Set("OF_HW_SUPPLY_397",null);
    Set("OF_HW_PATROL_401",null);
    Registrations("67121,67122",true,false);
    Registrations("67129,67128",false,true);
    Registrations("67122",true,false);
    Registrations("67129",false,true);
    Registrations(" 67129, 67122 ",true,true);
    Registrations(both,false,true,z=>z==401);
    Registrations(both,true,false,z=>z==397);
    Registrations(both,false,false,_=>false);
    foreach (var flag in flags)
    {
        Set(flag,null);
        Registrations(both,flag=="OF_QUEST_EMOTE",flag is "OF_QUEST_ALLOW_HANDOVER" or "OF_QUEST_ITEM_RECEIPTS");
        Set(flag,"1");
    }
    Set("OF_QUEST_VARS_SEED","off");
    Registrations(both,false,true);
    Set("OF_QUEST_VARS_SEED",null);
    Set("OF_QUEST_VARS_COMPLETE","first");
    Registrations(both,true,false);
    Set("OF_QUEST_VARS_COMPLETE",null);
    foreach (var (missing,hasDelivery,hasEmote) in new[]{(10684,false,true),(10873,true,false),(5825,false,false)})
    {
        var without=new ItemCatalog(items.Rows.Values.Where(x=>x.Id!=missing),
            new Dictionary<int,string[]>(),new Dictionary<string,int>());
        Registrations(both,hasDelivery,hasEmote,inventory:without);
    }
    Registrations(both,true,true);
    Check(original.Find(delivery)==null && original.Find(encouragement)==null,"base catalog changed");

    int[] Rewards(int id)=>id==delivery ? [10684,10726,10768,10852,5825] : [10705,10747,10789,10873,5825];
    var rules=new QuestRules(book);
    foreach (int id in new[]{delivery,encouragement})
    {
        var q=book.Find(id)!;
        Check(!expansion.Catalog.Reachable(id) && q.IsTrial && q.Level==50 && q.Previous.SequenceEqual([id-1]) &&
            q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,255]) && q.Steps[1].Type==(id==delivery?"deliver-item":"use-emote"),
            $"unexpected quest shape {id}");
        Check(q.Rewards.Items.Count==0 && q.Rewards.OptionalItems.Select(p=>p.ItemId).SequenceEqual(Rewards(id)) &&
            q.Rewards.OptionalItems.All(p=>p.ItemId==5825 ? p.Count==5 && !p.Hq : p.Count==1 && p.Hq) &&
            q.Rewards.Gil==(id==delivery?517:545) && q.Rewards.ExpFactor==400 &&
            book.QuestExp!.Original(q.Rewards.ExpFactor,q.Level)==46800,$"reward table {id}");
        // Standalone adversarial input to CompleteBlock, never written to a character.
        var log=new ClientQuestLog();
        var progress=new QuestProgress{Seq=255,ReportTradeConfirmed=q.ReceiverNpc};
        log.Active[id]=progress;
        foreach (var fake in new ExpansionStepProof?[]{null,new(id,1,0,[]),new(id,1,2001573,[1011904]),
            new(id,1,0,[1013498,1012359,1012359]),new(id,1,0,[1013498,1012359]),
            new(id,1,0,[1013498,1012359,1013499]),new(id+1,1,2001573,[1011903]),
            new(id+1,1,0,[1013498,1012359,1012360]),new(id,255,2001573,[1011903]),new(id,0,0,[1013498,1012359,1012360])})
        {
            progress.ExpansionReceipt=fake;
            Check(rules.CompleteBlock(log,q,q.ReceiverNpc)=="expansion-proof-required",$"forged report {id}");
        }
    }
    breakdown["gates"]=checks;
    Console.WriteLine($"Gates and untrusted inputs: {checks} checks");

    void Scenario(int id,int option,int[] order,SaveMode mode)
    {
        bool thorough=option==0 && mode==SaveMode.Deferred;
        var route=trials.Routes[id];
        var q=route.Definition;
        var offer=route.Sites[0];
        var report=route.Sites[^1];
        string label=$"{id}-{option}-{string.Concat(order)}-{mode}";
        string path=Path.Combine(scratch,label+".json");
        const string owner="offline",actor="trial";
        int zone=offer.Territory;
        Vector3? feet=offer.Position;
        void At(ExpansionQuestSite site) { zone=site.Territory; feet=site.Position; }
        Operation? payment=null, proof=null;
        Operation Op(string kind)
        {
            var operation=new Operation($"{kind}-{++serial}",owner,actor);
            if (kind=="quest-complete") payment=operation;
            if (kind is "quest-hand-over" or "expansion-emote") proof=operation;
            return operation;
        }
        RunService Open()
        {
            var service=new RunService(skills,path,saveMode:mode){QuestLockInterim=false};
            service.AttachItems(items,starter);
            service.AttachQuests(book);
            return service;
        }
        var runs=Open();
        try
        {
            QuestSnapshot Snapshot()=>runs.GetQuestSnapshot(Op("quest-sync"));
            QuestHost Host()=>new(runs,Op,_=>{})
            {
                CurrentTerritory=()=>zone, FieldPosition=()=>feet,
                ExpansionGate=(quest,op,m)=>!expansion.Contains(quest) || expansion.Allow(quest,op,m,zone,feet,Snapshot),
                ExpansionEmote=(code,target)=>expansion.EmoteTarget(code,target,zone,feet,Snapshot)
            };
            var host=Host();
            JsonObject Message(ExpansionQuestSite site)
            {
                var body = new JsonObject {
                    ["type"]="quest-op", ["ctx"]=(long)++serial, ["questId"]=id, ["op"]=site.Op,
                    ["seq"]=site.Seq, ["npc"]=site.Npc, ["instance"]=site.Instance,
                    ["scene"]=site.Scenes.LastOrDefault(), ["scenes"]=JsonSerializer.SerializeToNode(site.Scenes), ["result"]=1
                };
                if(site.Op=="complete") body["choice"]=option;
                if(site.Op=="hand-over")
                {
                    body["raw"]=new JsonArray(1,2001573,1,0);
                    body["items"]=new JsonArray(new JsonObject{["eventItemId"]=2001573,["count"]=1});
                }
                return body;
            }
            JsonObject Send(JsonObject m)=>JsonSerializer.SerializeToNode(host.Handle(JsonNode.Parse(m.ToJsonString())!.AsObject()))!.AsObject();
            JsonObject Receive(JsonObject m)
            {
                var answer=Send(m);
                Check((bool?)answer["accepted"]==true,$"rejected {label} {m["op"]} {answer["reason"]}");
                return answer;
            }
            QuestEntry Current()=>Snapshot().Active.Single(e=>e.Quest==id);
            void Entry(JsonObject response,int seq,params int[] vars)
            {
                var current=Current();
                var body=response["entry"]!;
                Check(current.Seq==seq && current.Vars.SequenceEqual(vars) &&
                    (int)body["seq"]! == seq && (int)body["quest"]! == id &&
                    body["vars"]!.AsArray().Select(x=>(int)x!).SequenceEqual(vars),
                    $"unexpected {label} seq {seq} vars: {body}");
                if (thorough) Console.WriteLine($"{label} phase={seq} vars=[{string.Join(',',vars)}]");
            }
            Career CareerState()=>runs.GetCharacter(owner,actor).Career;
            string Fingerprint()=>JsonSerializer.Serialize(CareerState());
            void Refuse(string reason,JsonObject candidate,string? expectedReason=null)
            {
                var before=Fingerprint();
                var result=Send(candidate);
                Check((bool?)result["accepted"]==false && result["reward"]==null &&
                    (expectedReason==null || (string?)result["reason"]==expectedReason) &&
                    Fingerprint()==before,$"{label} {reason} changed career or did not return {expectedReason}: {result}");
            }
            void Bad(ExpansionQuestSite site,string key,JsonNode? value)
            {
                var candidate=Message(site);
                if (value==null) candidate.Remove(key); else candidate[key]=value;
                Refuse($"{site.Op} {key}",candidate);
            }
            void BadStates(ExpansionQuestSite site,Func<QuestSnapshot,bool> allow)
            {
                var state=Snapshot();
                Check(allow(state),$"{label} blocked real state {site.Op}");
                foreach(var other in new[]{state with {Level=49},state with {Completed=[]},state with {Completed=[id-1,id]},
                    state with {Job="BLU"},state with {Job="CRP"},state with {Job="UNKNOWN"},
                    state with {Active=[new(1,id,site.Seq+1,0,2,[],new())]},
                    state with {Active=[new(1,id,site.Seq,0,2,[],new()),new(2,id,site.Seq,0,2,[],new())]}})
                    Check(!allow(other),$"{label} invalid state admitted at {site.Op}");
            }
            void SceneGuards(ExpansionQuestSite site)
            {
                At(site);
                var message=Message(site);
                BadStates(site,s=>expansion.Allow(id,site.Op,message,zone,feet,()=>s));
                zone=site.Territory+1;
                Refuse("wrong zone",message);
                zone=site.Territory;
                foreach (var badFeet in new Vector3?[]{null,site.Position+new Vector3(0,6.01f,0),
                    site.Position+new Vector3(6.01f,0,0),new Vector3(float.NaN,0,0)})
                {
                    feet=badFeet;
                    Refuse("invalid distance",message);
                }
                At(site);
                Bad(site,"npc",site.Npc+1);
                Bad(site,"instance",site.Instance+1);
                Bad(site,"seq",site.Seq+1);
                Bad(site,"scene",site.Scenes[^1]+1);
                Bad(site,"scenes",new JsonArray());
                Bad(site,"scenes",new JsonArray(999));
                if (site.Scenes.Length>1) Bad(site,"scenes",JsonSerializer.SerializeToNode(site.Scenes.Reverse()));
                Bad(site,"result",0);
                Bad(site,"result","1");
                Bad(site,"cancelled",true);
                Bad(site,"token","ignored");
                Bad(site,"cfcId",4);
                Bad(site,"emote",30);
                Bad(site,"eventAction",100);
                Bad(site,"cutsceneDone",new JsonArray(4));
                if (site.Op!="hand-over")
                {
                    Bad(site,"raw",new JsonArray(1,2001573,1,0));
                    Bad(site,"items",new JsonArray());
                }
            }
            void NotOwner(Func<Operation,QuestOutcome> attempt)
            {
                var before=Fingerprint();
                try { _=attempt(Op("cross-owner") with {OwnerId="not-owner"}); }
                catch(RuleException e) when(e.Code=="character-owner-mismatch")
                {
                    Check(Fingerprint()==before,label+" owner refusal changed actor");
                    return;
                }
                throw new InvalidDataException(label+" cross-owner not rejected");
            }
            void Reopen()
            {
                runs.Flush();
                string before=Fingerprint();
                runs.Dispose();
                runs=Open();
                host=Host();
                Check(Fingerprint()==before,label+" reload changed character");
                reopened++;
            }
            void ProofReplay(ExpansionQuestSite site)
            {
                var key=proof ?? throw new InvalidDataException("missing interaction operation");
                long revision=runs.Revision;
                var before=Fingerprint();
                QuestOutcome Apply(Operation op,bool changed)=>id==delivery
                    ? runs.QuestHandOver(op,id,site.Npc,new QuestRules.EventItemReceipt(1,changed?2001574:2001573,1))
                    : runs.QuestPlacedEmote(op,site,changed?31:30);
                var replay=Apply(key,false);
                Check(replay.Accepted && replay.Entry!=null && runs.Revision==revision && Fingerprint()==before,label+" proof replay");
                bool conflict=false;
                try { _=Apply(key,true); }
                catch(RuleException e) when(e.Code=="operation-conflict") { conflict=true; }
                Check(conflict && runs.Revision==revision && Fingerprint()==before,label+" changed proof reused an operation");
                NotOwner(o=>Apply(o,false));
                Check(!Apply(Op("different-proof"),false).Accepted && Fingerprint()==before,label+" proof accepted twice");
            }
            runs.CreateCharacter(Op("create"),"PGL");
            // Inventory is lazy. The isolated predecessor has no payout to initialise it.
            _=runs.GetInventorySnapshot(Op("fixture-inventory"));
            runs.GrantCareerExperience(Op("level"),"PGL",Enumerable.Range(1,48).Sum(RunService.CareerExperienceToNext));
            int previous=q.Previous.Single();
            Check(Snapshot().Level==49,label+" initial level");
            if(thorough)
            {
                // Either protected id must cause rejection of the entire batch.
                foreach(int forbidden in new[]{id,previous})
                {
                    var before=Fingerprint();
                    var test=Send(new JsonObject{["type"]="quest-grant",["quests"]=new JsonArray(12345,forbidden)});
                    Check((string?)test["type"]=="quest-state" && Fingerprint()==before,label+" protected id "+forbidden);
                }
                // A second character under the same owner must not inherit the selected character's completion.
                runs.CreateCharacter(Op("create-peer") with { CharacterId="peer" },"THM");
                runs.GrantCareerExperience(Op("peer-level") with {CharacterId="peer"},"THM",
                    Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
                Check(!runs.QuestAccept(Op("peer-no-prior") with {CharacterId="peer"},id,q.IssuerNpc).Accepted,
                    label+" prerequisite missing at level 50");
            }
            // Seed this synthetic actor only. The host's quest-grant rejection is checked above.
            Check(runs.QuestGrant(Op("fixture-prerequisite"),[previous]).Completed.Contains(previous),"prerequisite fixture");
            Check(Snapshot().Completed.Contains(previous) && !Snapshot().Completed.Contains(id),"fresh test actor");
            Refuse("level 49 with prerequisite",Message(offer));
            Check(!runs.QuestAccept(Op("below-level"),id,q.IssuerNpc).Accepted,label+" level gate");
            runs.GrantCareerExperience(Op("reach-level"),"PGL",RunService.CareerExperienceToNext(49));
            Check(Snapshot().Level==50,label+" target level");
            if (thorough)
            {
                SceneGuards(offer);
                NotOwner(o=>runs.QuestAccept(o,id,offer.Npc));
            }
            var start=Receive(Message(offer));
            if (id==delivery)
            {
                Entry(start,1,0,16,0,0,0,0);
                var item=route.Sites[1];
                At(item);
                At(offer);
                Refuse("repeat offer",Message(offer));
                At(report);
                Refuse("reward before delivery",Message(report));
                At(item);
                if(thorough)
                {
                    SceneGuards(item);
                    Bad(item,"op","talk");
                    Bad(item,"op","complete");
                    Bad(item,"raw",null);
                    Bad(item,"raw",new JsonArray(1));
                    Bad(item,"raw",new JsonArray(1,2001573,1));
                    Bad(item,"raw",new JsonArray(0,2001573,1,0));
                    Bad(item,"raw",new JsonArray(1,2001572,1,0));
                    Bad(item,"raw",new JsonArray(1,"2001573",1,0));
                    Bad(item,"raw",new JsonArray(1,2001573,2,0));
                    Bad(item,"raw",new JsonArray(1,2001573,1,8));
                    Bad(item,"raw",new JsonArray(1,2001573,1,0,1,67122));
                    Bad(item,"items",null);
                    Bad(item,"items",new JsonArray());
                    Bad(item,"items",new JsonArray(new JsonObject{["eventItemId"]=2001572,["count"]=1}));
                    Bad(item,"items",new JsonArray(new JsonObject{["eventItemId"]=2001573,["count"]=2}));
                    Bad(item,"items",new JsonArray(new JsonObject{["eventItemId"]=2001573},new JsonObject{["eventItemId"]=2001573}));
                    Bad(item,"slot",0);
                    Bad(item,"container",0);
                    Bad(item,"quantity",2);
                    Bad(item,"eventItem",2001572);
                    var early=Message(item);
                    early["scene"]=2;
                    early["scenes"]=new JsonArray(2);
                    Refuse("premature delivery",early);
                    var before=Fingerprint();
                    Check(!runs.QuestHandOver(Op("npc-only"),id,item.Npc).Accepted &&
                        !runs.QuestHandOver(Op("wrong-item"),id,item.Npc,new QuestRules.EventItemReceipt(1,2001572,1)).Accepted &&
                        !runs.QuestHandOver(Op("wrong-number"),id,item.Npc,new QuestRules.EventItemReceipt(1,2001573,2)).Accepted &&
                        Fingerprint()==before,label+" unverified direct handover");
                    Set("OF_QUEST_ITEM_RECEIPTS",null);
                    Refuse("handover disabled after registration",Message(item));
                    Set("OF_QUEST_ITEM_RECEIPTS","1");
                    Reopen();
                    Check(Current().Counters.GetValueOrDefault("UI8BH")==1,label+" item not preserved");
                }
                var pack=JsonSerializer.Serialize(CareerState().ClientInventory);
                Entry(Receive(Message(item)),255,0,0,0,0,0,0);
                ProofReplay(item);
                Check(JsonSerializer.Serialize(CareerState().ClientInventory)==pack,label+" event item changed ordinary inventory");
                Refuse("second handover",Message(item));
                Check(CareerState().ClientQuests!.Active[id].ExpansionReceipt is
                    {Quest:delivery, Seq:1, Item:2001573, Targets:[1011903]},label+" missing delivery proof");
            }
            else
            {
                Entry(start,1,0,0,0,0,0,0);
                int mask=0;
                foreach(int index in order)
                {
                    var site=route.Sites[index+1];
                    At(site);
                    string target=$"placed:{site.Npc}:{site.Instance}";
                    void RejectEmote(int code,string? placed)
                    {
                        string untouched=Fingerprint();
                        Check(host.OnEmote(code,placed)==null && Fingerprint()==untouched,label+" unexpected emote "+placed);
                    }
                    At(report);
                    Refuse("incomplete target set",Message(report));
                    At(site);
                    RejectEmote(30,site.Npc.ToString());
                    RejectEmote(30,$"placed:{site.Npc}:{site.Instance+1}");
                    RejectEmote(29,target);
                    if (thorough)
                    {
                        BadStates(site,s=>expansion.EmoteTarget(30,target,zone,feet,()=>s)!=null);
                        RejectEmote(30,null);
                        RejectEmote(30,"placed:1013499:5885258");
                        RejectEmote(30,$"placed:{site.Npc+1}:{site.Instance}");
                        RejectEmote(30,target+" ");
                        RejectEmote(30,target.ToUpperInvariant());
                        zone=402;
                        RejectEmote(30,target);
                        zone=401;
                        foreach(var bad in new Vector3?[]{null,site.Position+new Vector3(6.01f,0,0),
                            site.Position+new Vector3(0,6.01f,0),new Vector3(float.PositiveInfinity,0,0)})
                        {
                            feet=bad;
                            RejectEmote(30,target);
                        }
                        At(site);
                        Set("OF_QUEST_EMOTE",null);
                        RejectEmote(30,target);
                        Set("OF_QUEST_EMOTE","1");
                        Set("OF_QUEST_VARS_COMPLETE","first");
                        RejectEmote(30,target);
                        Set("OF_QUEST_VARS_COMPLETE",null);
                        var shortcut=Message(site);
                        shortcut["emote"]=30;
                        Refuse("quest-op injection",shortcut);
                        shortcut["op"]="talk";
                        shortcut.Remove("emote");
                        Refuse("conversation credit",shortcut);
                        var before=Fingerprint();
                        Check(!runs.QuestEmote(Op("plain-emote"),id,site.Npc,30).Accepted &&
                            !runs.QuestPlacedEmote(Op("wrong-instance"),site with { Instance=site.Instance+1 },30).Accepted &&
                            !runs.QuestPlacedEmote(Op("wrong-zone"),site with { Territory=397 },30).Accepted &&
                            !runs.QuestPlacedEmote(Op("wrong-emote"),site,35).Accepted &&
                            Fingerprint()==before,label+" invalid emote through rules");
                    }
                    var response=JsonSerializer.SerializeToNode(host.OnEmote(30,target))?.AsObject();
                    Check(response?["type"]?.GetValue<string>()=="quest-update",$"no credit {label} {target}");
                    mask|=1<<index;
                    int count=BitOperations.PopCount((uint)mask);
                    int a=count*16+((mask&2)>>1);
                    int b=(mask&1)+((mask&4)<<2);
                    if(mask==7) Entry(response!,255,0,0,0,0,0,0);
                    else Entry(response!,1,a,b,0,0,0,0);
                    ProofReplay(site);
                    RejectEmote(30,target);
                    if(count!=3)
                    {
                        var counters=Current().Counters;
                        Check(counters.GetValueOrDefault("UI8AH")==count &&
                              counters.GetValueOrDefault("UI8BL")== (mask&1) &&
                              counters.GetValueOrDefault("UI8AL")== ((mask&2)>>1) &&
                              counters.GetValueOrDefault("UI8BH")== ((mask&4)>>2) &&
                              CareerState().ClientQuests!.Active[id].ExpansionReceipt==null,label+" partial target counters");
                        if(count==1 || thorough)
                        {
                            Reopen();
                            RejectEmote(30,target);
                        }
                    }
                    else Check(CareerState().ClientQuests!.Active[id].ExpansionReceipt is
                        {Quest:encouragement,Seq:1,Item:0,Targets:[1013498,1012359,1012360]},label+" missing emote proof");
                }
            }
            At(report);
            Reopen();
            var p=CareerState().ClientQuests!.Active[id];
            Check(p.Seq==255 && p.ExpansionReceipt?.Quest==id && p.Counters.Values.All(v=>v==0),label+" missing report evidence after reload");
            if(thorough)
            {
                SceneGuards(report);
                foreach(var invalid in new[]{-1,5,999999,int.MinValue}) Bad(report,"choice",invalid);
                Bad(report,"choice",null);
                Bad(report,"choice","0");
                NotOwner(o=>runs.QuestComplete(o,id,report.Npc,option));
                Set("OF_QUEST_VARS",null);
                Refuse("disabled report",Message(report));
                Set("OF_QUEST_VARS","1");
            }
            // Observed host accepts either 0-based index or item id. Exercise both independently.
            int[] ids=Rewards(id);
            int award=ids[option], quantity=option==4 ? 5 : 1;
            bool hq=option!=4;
            int choice=mode==SaveMode.Deferred ? option : award;
            var claim=Message(report);
            claim["choice"]=choice;
            var cancelled=claim.DeepClone().AsObject();
            cancelled["cancelled"]=true;
            Refuse("cancelled claim",cancelled);
            if (option==4)
            {
                var inventory=CareerState().ClientInventory!;
                Check(inventory.Count(5825)==0,label+" existing silver pieces in new inventory");
                int free=InvContainers.Bags.Sum(c=>InvContainers.Capacity(c)) -
                    inventory.All().Count(x=>InvContainers.IsBag(x.Container));
                var filler=items.Rows.Values.Where(r=>r.Id>19 && r.Id!=5825 && !r.IsEquipment &&
                    !r.Indisposable && !r.Unique && r.Stack>0 && r.Stack<=999 && inventory.Count(r.Id)==0)
                    .MinBy(r=>r.Id)!;
                Check(free>0 && runs.GrantItem(Op("fill"),filler.Id,free*filler.Stack).Result.Accepted,label+" fill bags");
                var full=CareerState().ClientInventory!;
                Check(full.All().Count(x=>InvContainers.IsBag(x.Container))==140,label+" all bags full");
                Refuse("bag full",claim,"reward-bag-full");
                Reopen();
                Refuse("bag full after reload",claim,"reward-bag-full");
                var slot=full.All().First(x=>x.Stack.ItemId==filler.Id && InvContainers.IsBag(x.Container));
                var discard=new InventoryRequest("discard",slot.Container,slot.Slot,slot.Stack.Quantity,slot.Stack.ItemId);
                Check(runs.InventoryOperate(Op("make-room"),discard).Result.Accepted,label+" free one slot");
                ++fullBags;
            }
            var old=CareerState();
            int Count(Career c,int item,bool high)=>c.ClientInventory!.All()
                .Where(e=>e.Stack.ItemId==item && e.Stack.Hq==high).Sum(e=>e.Stack.Quantity);
            long LifetimeXp(Career c)
            {
                var progress=c.Progress[skills.ProgressionTrack("PGL")];
                return progress.Experience+Enumerable.Range(1,progress.Level-1).Sum(RunService.CareerExperienceToNext);
            }
            long xp=book.QuestExp!.Career(400,50,50,RunService.CareerExperienceToNext(50));
            long gil=id==delivery ? 517 : 545;
            var answer=Receive(claim);
            Check((bool?)answer["completeFlag"]==true && Snapshot().Completed.Contains(id),label+" completed");
            ++settlements;
            var key=payment ?? throw new InvalidDataException("No receipt operation");
            var fresh=CareerState();
            var reward=answer["reward"]!.AsObject();
            Check((long)reward["exp"]! == xp && LifetimeXp(fresh)-LifetimeXp(old)==xp &&
                (long)reward["gil"]! ==gil && fresh.Gil-old.Gil==gil && fresh.RewardedQuestIds.Contains(id) &&
                !fresh.ClientQuests!.Active.ContainsKey(id),label+" wrong payout or state");
            var listed=reward["items"]!.AsArray();
            Check(listed.Count==1 && (int)listed[0]!["item"]! ==award && (int)listed[0]!["qty"]! ==quantity,
                label+" wrong displayed award");
            foreach(int item in ids)
                foreach(bool high in new[]{false,true})
                    Check(Count(fresh,item,high)-Count(old,item,high)==(item==award && high==hq ? quantity : 0),
                          label+" unexpected inventory delta "+item+" "+high);
            void ReplayClaim()
            {
                long revision=runs.Revision;
                string before=Fingerprint();
                var repeated=runs.QuestComplete(key,id,report.Npc,choice);
                Check(repeated.Accepted && repeated.CompleteFlag && repeated.Reward is { Items:[var paid] } r &&
                    paid.ItemId==award && paid.Count==quantity && paid.Hq==hq && r.Gil==gil && r.Exp==xp &&
                    !r.Notes.Any(n=>n.Contains("skipped",StringComparison.Ordinal)) &&
                    runs.Revision==revision && Fingerprint()==before,label+" settlement replay");
                bool conflict=false;
                try { _=runs.QuestComplete(key,id,report.Npc,(option+1)%5); }
                catch(RuleException e) when(e.Code=="operation-conflict") { conflict=true; }
                Check(conflict && runs.Revision==revision && Fingerprint()==before,label+" different reward replay");
            }
            ReplayClaim();
            Reopen();
            ReplayClaim();
            if (thorough)
            {
                string peer=JsonSerializer.Serialize(runs.GetCharacter(owner,"peer").Career);
                string mine=Fingerprint();
                long revision=runs.Revision;
                foreach(var (modified,expected) in new[]{
                    (key with {CharacterId="peer"},"operation-conflict"),
                    (key with {OwnerId="foreign"},"character-owner-mismatch")})
                {
                    bool denied=false;
                    try { _=runs.QuestComplete(modified,id,report.Npc,choice); }
                    catch(RuleException e) when (e.Code==expected) { denied=true; }
                    Check(denied && runs.Revision==revision,label+" replay on another character or owner");
                }
                Check(!runs.QuestAccept(Op("still-missing") with { CharacterId="peer" },id,q.IssuerNpc).Accepted &&
                      !runs.QuestComplete(Op("other-actor") with { CharacterId="peer" },id,report.Npc,choice).Accepted &&
                      Fingerprint()==mine && JsonSerializer.Serialize(runs.GetCharacter(owner,"peer").Career)==peer,
                      label+" payout or prerequisite crossed character boundary");
            }
            Refuse("new claim after settlement",claim);
            var final=Fingerprint();
            Check(!runs.QuestComplete(Op("fresh-claim"),id,report.Npc,choice).Accepted &&
                Fingerprint()==final,label+" duplicate reward using a new operation");
            At(offer);
            Refuse("cannot accept completed quest",Message(offer));
        }
        finally { runs.Dispose(); }
    }

    int[][] orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
    foreach (var mode in new[]{SaveMode.Deferred,SaveMode.WriteThrough})
    {
        int before=checks;
        for (int option=0;option<5;++option)
        {
            Scenario(delivery,option,[],mode);
            foreach(var order in orders) Scenario(encouragement,option,order,mode);
        }
        breakdown[mode.ToString()]=checks-before;
        Console.WriteLine($"{mode}: {checks-before} checks, 5 handovers, 30 emote sequences, 7 bag-full retries");
    }
    Check(settlements==70 && fullBags==14,"incomplete scenario grid");
    var summary=new { checks,breakdown,settlements,fullBags,reopened,syntheticPrerequisites=new[]{67121,67128},
        actualClientTested=false, actualTerrainTested=false, connectedToService=false };
    File.WriteAllText(Path.Combine(scratch,"summary.json"),JsonSerializer.Serialize(summary)+"\n");
    Console.WriteLine($"Reloads {reopened}, full bags {fullBags}");
    Console.WriteLine($"PASS {settlements} settlements, {checks} checks");
    return 0;
}
