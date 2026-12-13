// Isolated rules experiment, derived from QuestTrial.Checks and IntroTour.Checks.
// One synthetic character per permutation. No grants, no event or scene simulation.
using Reimagined.Runs;
using Reimagined.OriginalFront;
using System.Text.Json;
using System.Text.Json.Nodes;

var root = Path.GetFullPath(args[0]);
OreCheck.Run(root);
var tmp = Path.GetFullPath(args[1]);
if (!tmp.StartsWith(Path.Combine(root, "work", "e27", "suite", "results") + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
    || Path.GetFileName(tmp) != "tmp") throw new ArgumentException("Expected suite scratch path.");
var sandbox = Directory.CreateDirectory(Path.Combine(tmp, "cities-" + Guid.NewGuid().ToString("N"))).FullName;
var itemsPath = Path.Combine(root, "data/original-client/items/items.json");
var items = ItemCatalog.Load(itemsPath);
var starter = StarterData.Load(root);
var shops = ShopCatalog.Load(Path.Combine(root, "data/original-client/items/shops.json"), itemsPath);
var skills = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
var towns = OpeningData.Load(root).ToDictionary(t => t.OpeningTerritory, t => t.CityTerritory);
var original = Path.Combine(root, "data/original-client/quests/playable.json");
var plain = QuestCatalog.Load(original);
var oldTable = IntroTourTable.Load(root);
void Need(bool b, string why) { if (!b) throw new InvalidDataException(why); }
int token = 0;
Operation Op() => new("city-" + ++token,"test-owner","test-character");
string? syntheticFile = null;
RunService Fresh(string job, QuestCatalog catalog, IntroTourTable? table, bool reload = false)
{
    if (!reload) syntheticFile = Path.Combine(sandbox,"synthetic",Guid.NewGuid().ToString("N"),"synthetic.json");
    var s = new RunService(skills, syntheticFile ?? throw new InvalidOperationException("no synthetic character"));
    s.AttachItems(items,starter);
    s.AttachQuests(catalog,shops);
    if (table != null) s.AttachIntroTour(table);
    if (!reload) s.CreateCharacter(Op(),job);
    return s;
}
void Yes(QuestOutcome action, string label) => Need(action.Accepted, $"{label}: {action.Reason}");
void No(QuestOutcome action, string label) => Need(!action.Accepted, label);
QuestOutcome ClassQuest(RunService s, string job)
{
    var plan=RunService.StarterRoute(job,true)!;
    var q=plan.Quest;
    Yes(s.QuestAccept(Op(),q,plan.Issuer), "starter accept");
    Yes(s.QuestTalk(Op(),q,plan.Mentor), "starter mentor");
    long death = 0;
    foreach (var hunt in plan.Hunts)
        for (int n=0;n<hunt.Count;n++)
            Yes(s.StarterDefeat(Op(),job,hunt.NameId,hunt.BaseId,hunt.Zones.First(),++death,true,true), "synthetic credit");
    var report=s.QuestComplete(Op(),q,plan.Receiver,-1);
    Yes(report,"starter report");
    return report;
}

Need(plain.Find(66207)==null && plain.Battles.ByQuest.ContainsKey(66086), "review changed catalog");
var merged = QuestTrial.Resolve(original,root,Path.Combine(sandbox,"catalog"),[66207],Console.WriteLine);
var trial = QuestCatalog.LoadTrial(merged,original);
Need(trial.Find(66207) is { Trade: not null, Vars: not null } &&
    trial.Battles.ByQuest.ContainsKey(66086) && trial.QuestExp!=null && plain.QuestExp!=null,"missing trial sidecar");
Need(trial.Quests.Keys.Except(plain.Quests.Keys).SequenceEqual(new[]{66207}) &&
    !plain.Quests.Keys.Except(trial.Quests.Keys).Any(),"unexpected trial delta");

var flags = new[]{TradeMulti.Switch,TradeMulti.HandOverSwitch,QuestVars.Switch,
    "OF_QB_PROMPT","OF_DUTY","OF_QUEST_BATTLE","OF_QB_WIRE","OF_QB_BIND"};
var before = flags.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
int cases=0;
try
{
    foreach(var flag in flags) Environment.SetEnvironmentVariable(flag,flag switch
    {
        "OF_QUEST_BATTLE" => "instance",
        "OF_QB_WIRE" or "OF_QB_BIND" => null,
        _ => "1"
    });
    var bindings = QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
    foreach(var (job,intro,starterId,followId) in new[] {
        ("GLA",66104,65789,65822), ("PGL",66105,66069,66089), ("THM",66106,65881,65882),
        ("LNC",65621,65559,65754), ("ARC",65659,65557,65755), ("CNJ",65660,65558,65747)})
    foreach(var order in new[]{"agm","amg","gam","gma","mag","mga"})
    {
        bool ul=intro>=66104;
        var cat=ul?trial:plain;
        int first=ul?66130:65575, issuer=ul?1003987:1001148, host=ul?1003988:1001140;
        int cityNpc=ul?1001353:1000100, station=ul?66131:65564, outpost=ul?1003995:1000421;
        var row=oldTable.Find(intro)!;
        var s=Fresh(job,cat,oldTable);
        var route=RunService.StarterRoute(job,true)!;
        int Level()=>s.GetQuestSnapshot(Op()).Level;
        void Reject(QuestOutcome result,string reason) =>
            Need(!result.Accepted && result.Reason==reason,$"{job}/{order}: expected {reason}, got {result.Reason}");
        long Finish(int id,int npc,bool choice=false)
        {
            if(choice) Reject(s.QuestComplete(Op(),id,npc,-1),"bad-reward-choice");
            var report=s.QuestComplete(Op(),id,npc,0);
            Yes(report,$"{job}/{order} report {id}");
            No(s.QuestComplete(Op(),id,npc,0),$"double report {id}");
            return report.Reward!.Exp;
        }
        Need(Level()==1 && !s.GetQuestSnapshot(Op()).Completed.Any(),"fresh character");
        Reject(s.QuestIntroAccept(Op(),intro,host),"prerequisite");
        Yes(s.QuestAccept(Op(),first,issuer),"first");
        long firstXp=Finish(first,host);
        int alternate=ul?(intro==66104?66105:66104):(intro==65621?65659:65621);
        Reject(s.QuestIntroAccept(Op(),alternate,host),"class");
        Yes(s.QuestIntroAccept(Op(),intro,host),"tour");
        Need(OpeningRules.ExitCity(cat.Find(intro)!,ul?182:183,towns)==(ul?130:132),"exit rule");
        Need(row.AetheryteId==(ul?9:2) && row.GuildNpc==route.Issuer,"tour data");
        QuestOutcome Credit(char code)=>code switch {
            'a'=>s.QuestIntroTodo(Op(),intro,"aetheryte",0,row.AetheryteId),
            'g'=>s.QuestIntroTodo(Op(),intro,"guild",row.GuildNpc,0),
            _=>s.QuestIntroTodo(Op(),intro,"merchant",row.MerchantNpc,0)
        };
        No(Credit('a'),"attune first");
        for(int i=0;i<3;i++)
        {
            if(order[i]=='a') Need(s.AetheryteAttune(Op(),row.AetheryteId).Accepted,"attune");
            var step=Credit(order[i]);
            Need(step.Accepted && step.Entry?.Seq==(i==2?255:1),$"{job}/{order} tour {i}: {step.Reason}");
            No(Credit(order[i]),"duplicate tour");
        }
        long introXp=Finish(intro,cityNpc);
        Need(firstXp==133 && introXp==178 && Level()==3,"welcome + tour EXP");
        Reject(s.QuestAccept(Op(),station,cityNpc),"level");
        Need(route.Quest==starterId && route.Follow==followId,"class route");
        // Synthetic kill credits only. No combat XP or direct character edits.
        var starterXp=ClassQuest(s,job).Reward!.Exp;
        Need(starterXp==190 && Level()==3,"starter EXP");
        Reject(s.QuestAccept(Op(),station,cityNpc),"level");
        var follow=cat.Find(followId)!;
        Yes(s.QuestAccept(Op(),followId,follow.IssuerNpc),"sibling prerequisite");
        No(s.QuestComplete(Op(),followId,follow.ReceiverNpc,0),"skip followup hunt");
        var kills=follow.Step(1)!.Kills;
        Need(kills.Any(),"missing followup objectives");
        foreach(var k in kills)
            for(int i=0;i<k.Qty;i++)
                Need(s.QuestKill(Op(),k.BNpcNameId).Any(x=>x.Quest==followId),"synthetic followup credit");
        Need(Level()==3,"kill credit changed level");
        long followXp=Finish(followId,follow.ReceiverNpc);
        Need(followXp==190 && Level()==4,"quest-only level 4");
        int next=ul?66207:65737;
        Reject(s.QuestAccept(Op(),next,outpost),"prerequisite");
        Yes(s.QuestAccept(Op(),station,cityNpc),"station");
        Finish(station,outpost,true);
        Yes(s.QuestAccept(Op(),next,outpost),"next");
        if(ul)
        {
            Need(s.TradeMultiHandles(66207),"per-NPC trade disabled");
            No(s.QuestHandOver(Op(),66207,outpost),"wrong guard");
            for(int i=0;i<3;i++)
            {
                int guard=1004599+"agm".IndexOf(order[i]);
                No(s.QuestComplete(Op(),66207,outpost,0),"early delivery");
                var trade=s.QuestHandOver(Op(),66207,guard);
                Need(trade.Accepted && trade.Entry?.Seq==(i==2?255:1),$"{job}/{order}: guard {guard} {trade.Reason}");
                if(i<2) Reject(s.QuestHandOver(Op(),66207,guard),"already-credited");
            }
            Reject(s.QuestAccept(Op(),66086,outpost),"prerequisite");
        }
        Finish(next,outpost,true);
        if(ul) Yes(s.QuestAccept(Op(),66086,outpost),"accept only; QB37 not run");
        var end=s.GetQuestSnapshot(Op());
        Need(ul ? end.Active.Count==1 && end.Active.Single().Quest==66086 && end.Active.Single().Seq==1
                : end.Active.Count==0,"final active set");
        var done=end.Completed;
        var restored = Fresh(job,cat,oldTable,true);
        var after = restored.GetQuestSnapshot(Op());
        Need(after.Level == end.Level && after.Completed.Order().SequenceEqual(done.Order())
             && after.Active.Select(e => (e.Quest,e.Seq)).SequenceEqual(end.Active.Select(e => (e.Quest,e.Seq))), "reload drift");
        No(restored.QuestComplete(Op(),next,outpost,0), "double report after reload");
        Need(done.Order().SequenceEqual(new[]{first,intro,starterId,followId,station,next}.Order()),"completed set");
        if (ul)
        {
            // Keep this route's character. Only the world response is synthetic.
            var questHost = new QuestHost(restored, _ => Op(), _ => {}, _ => {});
            var sw = StationTrial.Parse(null, "instance", "");
            int starts = 0;
            var battle = new QuestBattleInstanceHost(bindings, cat, restored, _ => Op(), _ => {},
                QuestBattleInstanceHost.ParseTokens(sw.QbWire))
            {
                DutyOn = () => true,
                EnterWorld = (def,story,comp) =>
                {
                    Need(story.Enemies.Count() == 7 && story.Enemies.Count(e=>e.Boss)==1, "invalid roster");
                    starts++;
                    return (null,new QuestBattleSpot(def.HostTerritoryId,1,2,3,0.5));
                }
            };
            var stationHost = new StationTrial(sw,cat,restored,_ => Op(),_ => {}) {Instance=battle};
            questHost.StationBattleEnter=stationHost.BattleEnter;
            questHost.StationBattleCheck=stationHost.BattleCheck;
            JsonObject Reply(object value) => JsonSerializer.SerializeToNode(value)!.AsObject();
            JsonObject Request(string action,int npc=1003996) => Reply(questHost.Handle(new JsonObject {
                ["type"]="quest-op",["ctx"]=5L,["op"]=action,["questId"]=66086,
                ["questBattleId"]=37,["npc"]=npc,["eobj"]=0,["instance"]=0,["kind"]=10 })!);
            int Seq() => restored.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66086).Seq;
            var denied=Request("battle-enter",1000740);
            Need(!(bool)denied["accepted"]! && (string)denied["reason"]! == "prompt-actor-unconfirmed",denied.ToJsonString());
            var prompt = Request("battle-check");
            Need((bool)prompt["accepted"]!, prompt.ToJsonString());
            Need(starts==0 && Seq()==1
                 && battle.TakePendingEnter()==null, "unanswered prompt must not enter");
            foreach(var outcome in new[]{"abandoned","lost","timeout","won"})
            {
                Need((bool)Request("battle-check")["accepted"]! && Seq()==1, "retry check");
                var entered=Request("battle-enter");
                Need((bool)entered["accepted"]!, entered.ToJsonString());
                var enteredZone=Reply(battle.TakePendingEnter()!);
                Need((int)enteredZone["territory"]! ==270 && (int)enteredZone["cfc"]! ==335
                     && (string)enteredZone["enemies"]! =="bound", "unexpected destination");
                var repeated = Request("battle-enter");
                Need(!(bool)repeated["accepted"]! && (string)repeated["reason"]! == "quest-battle-busy", repeated.ToJsonString());
                var result=battle.Result(outcome)!.Value;
                Need(result.Quest.Count==(outcome=="won"?2:0) && result.Quest.All(x=>x.Accepted), "result application");
                Need(battle.Result("won")==null, "duplicate result");
                Need((int)Reply(battle.Return()!)["returnTerritory"]! ==141, "return");
                Need(Seq()==(outcome=="won"?255:1), "wrong sequence");
            }
            Need(starts==4, "duplicate world creation");
            Yes(restored.QuestComplete(Op(),66086,outpost,0),"report after synthetic result");
            var final=Fresh(job,cat,oldTable,true);
            No(final.QuestComplete(Op(),66086,outpost,0),"duplicate report after second reload");
            var last=final.GetQuestSnapshot(Op());
            Need(last.Active.Count==0 && last.Completed.Order().SequenceEqual(done.Append(66086).Order()),"final completion");
            Yes(final.QuestAccept(Op(),65839,1001500),"post-battle handover");
            No(final.QuestHandOver(Op(),65839,1001541),"receiver before first delivery");
            Yes(final.QuestHandOver(Op(),65839,1001455),"first delivery");
            No(final.QuestHandOver(Op(),65839,1001455),"duplicate first delivery");
            Yes(final.QuestHandOver(Op(),65839,1001541),"report delivery");
            Yes(final.QuestComplete(Op(),65839,1001541,0),"report delivery");
            Yes(final.QuestAccept(Op(),69388,1001541),"next after handover");
            No(final.QuestComplete(Op(),69388,1001447,0),"cannot skip talk");
            Yes(final.QuestTalk(Op(),69388,1001447),"talk");
            No(final.QuestComplete(Op(),69388,1001447,-1),"missing choice");
            Yes(final.QuestComplete(Op(),69388,1001447,0),"report talk");
            var saved = Fresh(job,cat,oldTable,true);
            var proof = saved.GetQuestSnapshot(Op());
            Need(proof.Active.Count==0 && proof.Completed.Order().SequenceEqual(
                 done.Concat(new[]{66086,65839,69388}).Order()),"post-battle reload");
            No(saved.QuestComplete(Op(),69388,1001447,0),"double claim after reload");
        }
        Console.WriteLine(JsonSerializer.Serialize(new {job,order,first,intro,firstXp,introXp,starterId,
            starterXp,followId,followXp,station,next,accepted66086=ul,syntheticBattleResult=ul,syntheticKills=true,completedBeforeBattle=done,through=ul?69388:65737}));
        cases++;
    }
    Need(cases==36,"case count");
    Console.WriteLine("PASS 36 rules-only cases, reloads and synthetic kill credits");
}
finally
{
    foreach(var pair in before) Environment.SetEnvironmentVariable(pair.Key,pair.Value);
}
