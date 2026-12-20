using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>One enemy placement of a solo instanced quest battle (data/original-client/quest-battles/instance-bindings.json).
/// Status: bound (BNpcName with placement evidence), candidate (REFERENCE name, TC text), open. E28 build-2: BindingLevel "data" = bound by the
/// blk-qb-enemies data-level evidence with the client nameplate check OPEN (accepted unless OF_QB_BIND=strict); Name = the bound TC name.</summary>
public sealed record QuestBattleInstanceEnemy(string Param, long LevelRow, int BNpcBaseId, double X, double Y, double Z, double Yaw, bool Boss,
    int BNpcNameId, int CandidateId, string? CandidateName, string Status)
{
    public string? Name { get; init; }
    public string BindingLevel { get; init; } = "";

    /// <summary>Bound for the gate now: status bound with a BNpcName id, and not a data-level row while OF_QB_BIND=strict.</summary>
    public bool BoundNow => Status == "bound" && BNpcNameId > 0 && !(QuestBattlePrompt.StrictBind && BindingLevel == "data");
}

/// <summary>One battle of instance-bindings.json: the battle territory (TerritoryType.QuestBattle), its CFC row, the QuestBattle sheet time limit
/// and level sync, the first PopRange of the territory (start, INFERRED), the quest's prompt / battle sequences and the prompt actor candidates.</summary>
public sealed record QuestBattleInstanceDef(int QuestBattleId, int QuestId, string QuestName, int QuestLevel, int TerritoryTypeId, string TerritoryName,
    int Cfc, int HostTerritoryId, string HostBg, int TimeLimitMin, int LevelSync, double StartX, double StartY, double StartZ, double StartYaw,
    int PromptSeq, int BattleSeq, IReadOnlyList<(string Kind, int Id)> PromptActors, IReadOnlyList<QuestBattleInstanceEnemy> Enemies)
{
    /// <summary>E28 qb-entry-ct9003 optional fields (defaults when absent): the prompt scene, the CT 9003 request kind (10 YesNoQuestBattle(qb),
    /// 11 YesNoQuestBattle(qb, true)) and the waiver flag (false keeps the quest closed, E27 review S7).</summary>
    public int? PromptScene { get; init; }
    public int RequestKind { get; init; } = 10;
    public bool Waive { get; init; } = true;
    public int ProtectedAllyLevelRow { get; init; }
    public IReadOnlyList<StoryBattleAlly> ScriptAllies { get; init; } = [];
    public IReadOnlyList<IReadOnlyList<string>> ScriptWaves { get; init; } = [];

    /// <summary>Every enemy is bound (AGENTS.md: a BNpcName row with placement evidence). E28 build-2: the four battles are bound at data level
    /// (blk-qb-enemies; nameplate check OPEN); OF_QB_BIND=strict counts those rows as unbound (read per call).</summary>
    public bool AllBound => Enemies.Count > 0 && Enemies.All(e => e.BoundNow);

    public static IReadOnlyDictionary<int, QuestBattleInstanceDef> Load(string path)
    {
        var result = new Dictionary<int, QuestBattleInstanceDef>();
        if (!File.Exists(path)) return result;
        foreach (var b in QuestBattlePrompt.Rows(path))
        {
            static string? S(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;
            static int N(JsonElement e, string k) => e.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0;
            var st = b.GetProperty("start"); var sp = st.GetProperty("position");
            var actors = b.GetProperty("promptActors").EnumerateArray().Select(a => (S(a, "kind") ?? "", N(a, "id"))).ToArray();
            var enemies = b.GetProperty("enemies").EnumerateArray().Select(e =>
            {
                var p = e.GetProperty("position");
                var c = e.TryGetProperty("candidate", out var cv) && cv.ValueKind == JsonValueKind.Object ? cv : default;
                return new QuestBattleInstanceEnemy(S(e, "param") ?? "", e.GetProperty("levelRow").GetInt64(), N(e, "bnpcBaseId"), p[0].GetDouble(), p[1].GetDouble(),
                    p[2].GetDouble(), e.GetProperty("yaw").GetDouble(), e.TryGetProperty("boss", out var bo) && bo.ValueKind == JsonValueKind.True, N(e, "bnpcNameId"),
                    c.ValueKind == JsonValueKind.Object ? N(c, "bnpcNameId") : 0, c.ValueKind == JsonValueKind.Object ? S(c, "name") : null, S(e, "status") ?? "open")
                    { Name = S(e, "name"), BindingLevel = S(e, "bindingLevel") ?? "" };
            }).ToArray();
            var def = new QuestBattleInstanceDef(N(b, "questBattleId"), N(b, "questId"), S(b, "questName") ?? "", N(b, "questLevel"), N(b, "territoryTypeId"),
                S(b, "territoryName") ?? "", N(b, "cfc"), N(b, "hostTerritoryId"), S(b, "hostBg") ?? "", N(b, "timeLimitMin"), N(b, "levelSync"),
                sp[0].GetDouble(), sp[1].GetDouble(), sp[2].GetDouble(), st.GetProperty("yaw").GetDouble(), N(b, "promptSeq"), N(b, "battleSeq"), actors, enemies)
            {
                ProtectedAllyLevelRow = N(b,"questBattleId")==58 ? N(b,"protectedAllyLevelRow") : 0,
                ScriptAllies = N(b,"questBattleId") is 12 or 13 or 24 or 36 or 38 or 39 or 45 or 46 or 47 or 48 or 57 or 58 && b.TryGetProperty("scriptAllies",out var party)
                    ? party.EnumerateArray().Select(a=>{
                        var p=a.GetProperty("position");
                        return new StoryBattleAlly(S(a,"param")!,N(a,"levelRow"),N(a,"bnpcBaseId"),S(a,"name")!,
                            "TC Level and bound name, client OPEN",p[0].GetDouble(),p[1].GetDouble(),p[2].GetDouble(),
                            a.GetProperty("yaw").GetDouble(),S(a,"role")!,N(b,"questBattleId") is 13 or >=45 and <=48 or 57 or 58 ? S(a,"role")! : "damage","adapted party",N(a,"wave"),N(a,"bnpcNameId"),"data");
                    }).ToArray() : [],
                ScriptWaves = N(b,"questBattleId") is 12 or 13 or 24 or 36 or 38 or 39 or 46 or 47 or 48 or 57 or 58 or 59 or 5060 && b.TryGetProperty("scriptWaves",out var packs)
                    ? packs.EnumerateArray().Select(w=>(IReadOnlyList<string>)w.EnumerateArray().Select(p=>p.GetString()!).ToArray()).ToArray() : [],
                PromptScene = b.TryGetProperty("promptScene", out var ps) && ps.ValueKind == JsonValueKind.Number ? ps.GetInt32() : null,
                RequestKind = b.TryGetProperty("requestKind", out var rk) && rk.ValueKind == JsonValueKind.Number ? rk.GetInt32() : 10,
                Waive = !(b.TryGetProperty("waive", out var wv) && wv.ValueKind == JsonValueKind.False)
            };
            result[def.QuestId] = def;
        }
        return result;
    }
}

/// <summary>A location (territory + point + facing) in the host's own terms.</summary>
public sealed record QuestBattleSpot(int Territory, double X, double Y, double Z, double Rot);

/// <summary>
/// E27 quest-battle (OF_QUEST_BATTLE=instance, default off; work/e26/specs/wp-quest-battle.md): the rules side of a solo instanced quest battle.
/// The prompt's Yes (quest-op battle-enter, through StationTrial.BattleEnter) is answered by <see cref="Enter"/>: the quest log is NOT changed
/// (seq=late, spec 3.2), the world enters the battle territory (port <see cref="EnterWorld"/>), and a `quest-battle-enter` message tells the front
/// to zone the client (it reuses the duty entry path). The battle ends won / lost / timeout / abandoned / stalemate (<see cref="Result"/>); only a
/// win applies the quest, in one sequence: the prompt step (talk / interact, as the aid-win path does) and then QuestBattleResult(won). Every other
/// end leaves the quest at the prompt step, so the prompt actor offers the battle again. The return is the duty envelope
/// (`duty-result {op leave|abandon, action return, kind quest-battle}`) so the front's director return path is reused unchanged.
///
/// Binding gate (AGENTS.md naming rule): a battle whose enemies are not all `bound` is refused (quest-battle-enemies-unbound) unless the labelled
/// TEST token of OF_QB_WIRE names it: `names=candidate` spawns the REFERENCE candidates with their TC names (each logged QB NAME UNBOUND), or
/// `noenemies` enters with no enemy at all (entry / exit measurement; the battle stays running until abandon, time limit or the test aid).
/// Other tokens: `seq=early` (A/B only: the prompt step is passed at entry, the aid-win order), `companions` (the regular companion rule
/// qb-companions-v1; default: solo, CFC ContentMemberType 1).
/// ENGINEERING CHECK ONLY: nothing here was run against the original client.
/// </summary>
public sealed class QuestBattleInstanceHost(IReadOnlyDictionary<int, QuestBattleInstanceDef> table, QuestCatalog quests, RunService runs,
    Func<string, Operation> op, Action<string> say, IReadOnlySet<string> tokens)
{
    public const string WireSwitch = "OF_QB_WIRE";
    public const string Rule = "qb-instance-v1";
    public const string TokenCandidates = "names=candidate", TokenNoEnemies = "noenemies", TokenSeqEarly = "seq=early", TokenCompanions = "companions";
    public static readonly IReadOnlyList<string> Tokens = [TokenCandidates, TokenNoEnemies, TokenSeqEarly, TokenCompanions];
    public const int HandlerKind = 0x8006;

    /// <summary>OF_QB_WIRE comma list -> the known tokens (unknown words are dropped by the caller after logging).</summary>
    public static IReadOnlySet<string> ParseTokens(string? wire) =>
        QuestBattlePrompt.ParseWire(wire);

    public sealed class Battle
    {
        public bool PickupSent { get; set; }
        public QuestContest.Attempt? Attempt { get; init; }
        public required QuestBattleInstanceDef Def { get; init; }
        public required int Npc, Eobj, Instance;
        public required QuestBattleSpot Launch { get; init; }
        public required string Enemies { get; init; }      // none | candidate | bound
        public required double StartedAt { get; init; }
        public required string Nonce { get; init; }
        public string Phase = "running";                    // running -> won | lost | timeout | abandoned | stalemate
        public bool PromptPassed;                           // seq=early only
    }

    public IReadOnlyDictionary<int, QuestBattleInstanceDef> Table => table;
    public IReadOnlySet<string> WireTokens => tokens;
    public Battle? Current { get; private set; }

    // ---- ports (set by the host program; the checks give fakes)
    public Func<bool> DutyOn { get; set; } = () => false;
    /// <summary>Another battle or an instanced duty is active (DutyHost.Active).</summary>
    public Func<bool> Busy { get; set; } = () => false;
    public Func<bool> InOpening { get; set; } = () => false;
    public QuestBattleSpot? IfritDestination { get; init; }
    public QuestBattleSpot? ArchonDestination { get; init; }
    internal Func<Battle,BattleStageReceipt?>? TakeArchonReceipt { get; init; }
    public Func<int>? SourceTerritory { get; set; }
    /// <summary>The active server attempt, bound only after a successful private world entry.</summary>
    public Func<QuestContest.Attempt?>? ReadContestAttempt { get; set; }
    public Func<double> Now { get; set; } = () => 0;
    /// <summary>Moves the rules world into the battle (launch saved first). Returns (refusal code or null, launch point).</summary>
    public Func<QuestBattleInstanceDef, StoryQuestBattle, bool, (string? Refused, QuestBattleSpot Launch)>? EnterWorld { get; set; }
    /// <summary>Owner test limit: OF_QB_TIME_LIMIT_S (seconds) instead of the sheet limit; 0 = the sheet value.</summary>
    public double TimeLimitOverrideS { get; set; }
    /// <summary>The adapted waves of a battle (param lists), normally <see cref="FileWaves"/>; null = <see cref="DefaultWaves"/>.</summary>
    public Func<int, IReadOnlyList<IReadOnlyList<string>>?>? WavesOf { get; set; }
    /// <summary>Check the actual terrain before leaving the launch world. Required for the solo finale.</summary>
    public Func<QuestBattleInstanceDef, StoryQuestBattle, bool>? PlacementReady { get; set; }

    private object? pendingEnter;
    private int nonce;

    /// <summary>The `quest-battle-enter` message of the last accepted entry (taken once, emitted right after the quest-result).</summary>
    public object? TakePendingEnter() { var p = pendingEnter; pendingEnter = null; return p; }

    internal static bool ValidArchonBinding(QuestBattleInstanceDef def) =>
        def is {QuestId:70057, QuestBattleId:5060, QuestLevel:49, HostTerritoryId:140, HostBg:"w1f1", TerritoryTypeId:1049,
                Cfc:865, PromptSeq:3, BattleSeq:3, PromptScene:7, RequestKind:11, LevelSync:50, TimeLimitMin:60, Waive:true,
                AllBound:true, ScriptAllies.Count:0, ProtectedAllyLevelRow:0,
                ScriptWaves:[["opening"],["a","b","c","d"],["return"]]} &&
        def.PromptActors.SequenceEqual([("eobj",2002252)]) &&
        def.Enemies.Select(e=>(e.Param,e.LevelRow,e.BNpcBaseId,e.BNpcNameId,e.Boss)).SequenceEqual([
            ("opening",4267191L,1439,2160,true),("a",4267201L,1872,2159,false),("b",4267202L,1872,2159,false),
            ("c",4267203L,1872,2159,false),("d",4267204L,1872,2159,false),("return",4267191L,1439,2160,true)]);

    private static QuestOutcome No(int q, string reason) => new("battle-enter", q, false, reason, null, false, false, null, []);

    /// <summary>Called by StationTrial.BattleEnter after its shared checks (quest known and active, the step is the prompt step or the battle step,
    /// the battle is the step's). Refusals never change the quest.</summary>
    /// <summary>Every refusal of <see cref="Enter"/> before the world is entered; (refusal, null) or (null, def, enemies mode). No state changes.</summary>
    private (string? Refused, QuestBattleInstanceDef? Def, string Enemies) Gate(QuestDef q, QuestEntry entry, QuestStepDef step, bool atBattle, int questBattleId, int npc, int eobj, int instance,
        out StoryQuestBattle? prepared)
    {
        prepared=null;
        var id = q.Id;
        if (!DutyOn()) return ("quest-battle-needs-duty", null, "");                       // the director code of the front is guarded by OF_DUTY=1
        if (!table.TryGetValue(id, out var def) || def.QuestBattleId != questBattleId) return ("not-in-allow-list", null, "");
        if (id==65856)
        {
            if (!q.IsTrial || !quests.Battles.Served(id)) return ("quest-battle-disabled",null,"");
            if (atBattle || entry.Seq!=4 || step.Type!="talk" || !step.TargetNpcs.SequenceEqual([1002955]) ||
                entry.Counters.GetValueOrDefault("UI8AL")!=0 || npc!=1002955 || instance!=3817007 ||
                eobj!=0 || SourceTerritory?.Invoke()!=141 || questBattleId!=18 || !def.AllBound ||
                def is not {PromptSeq:4,BattleSeq:5,HostTerritoryId:141,TerritoryTypeId:248,Cfc:312,LevelSync:13,
                    Enemies:[{Param:"INIT_POP_01",LevelRow:3872242,BNpcBaseId:549,BNpcNameId:30}]} ||
                tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)) return ("wrong-cookie-prompt",null,"");
        }
        else if (!def.Waive) return ("quest-battle-disabled", null, "");
        if (InOpening()) return ("opening-territory", null, "");
        if (Busy() || Current is not null) return ("quest-battle-busy", null, "");
        if (!atBattle && (entry.Seq != def.PromptSeq || q.NextSeq(entry.Seq) != def.BattleSeq)) return ("not-a-battle-prompt-step", null, "");
        if (atBattle && entry.Seq != def.BattleSeq) return ("not-a-battle-prompt-step", null, "");
        if (id==QuestContest.Quest && (!QuestContest.Ready(quests) || !atBattle ||
            step is not {Seq:1,Type:"talk",TargetNpcs:[QuestContest.Keeper]} ||
            (npc,eobj,instance,questBattleId)!=(QuestContest.Keeper,0,QuestContest.Marker,QuestContest.Battle) ||
            SourceTerritory?.Invoke()!=QuestContest.From || ReadContestAttempt==null ||
            def is not {QuestId:66347,QuestBattleId:59,PromptSeq:1,BattleSeq:1,HostTerritoryId:135,
                TerritoryTypeId:307,Cfc:354,LevelSync:34,PromptScene:2,RequestKind:10,TimeLimitMin:30,
                QuestLevel:30,AllBound:true,ScriptAllies.Count:0,
                StartX:703.811,StartY:65.783,StartZ:-291.175,StartYaw:-1.9807,
                Enemies:[{LevelRow:4295469,BNpcBaseId:1769,BNpcNameId:2073},
                         {LevelRow:4295470,BNpcBaseId:1770,BNpcNameId:2074},
                         {LevelRow:4295472,BNpcBaseId:1771,BNpcNameId:2075},
                         {LevelRow:4295473,BNpcBaseId:1772,BNpcNameId:1385}]} ||
            def.ScriptWaves is not [["INIT_POP_1_KAI_01","INIT_POP_1_ROC_01","INIT_POP_1_ROC_02"],["INIT_POP_2_BOM_01"]] ||
            !def.ScriptWaves.SelectMany(w=>w).SequenceEqual(def.Enemies.Select(e=>e.Param)) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly) || tokens.Contains(TokenCandidates)))
            return ("wrong-contest-prompt",null,"");
        if (id==65983 && (!q.IsTrial || entry.Seq!=2 || atBattle || questBattleId!=12 || npc!=1000456 ||
            eobj!=0 || SourceTerritory?.Invoke()!=148 || !step.TargetNpcs.Contains(npc) || !def.AllBound ||
            def.ScriptAllies.Count!=6 || !def.ScriptWaves.Select(w=>w.Count).SequenceEqual(new[]{6,6,2,2}) ||
            !def.ScriptWaves.SelectMany(w=>w).Order().SequenceEqual(def.Enemies.Select(e=>e.Param).Order()) ||
            def.Enemies.Count!=16 || def.Enemies.Any(e=>!e.Param.StartsWith("INIT_POP_",StringComparison.Ordinal)) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-guardian-prompt",null,"");
        if (id==65697 && (!q.IsTrial || entry.Seq!=3 || !atBattle || questBattleId!=14 ||
            npc!=1003002 || eobj!=0 || SourceTerritory?.Invoke()!=148 || !step.TargetNpcs.Contains(npc)))
            return ("wrong-relic-prompt",null,"");
        // QB38 has a separate, unbound diagnostic fixture. Only the scripted candidate may stage combat.
        if (id==66087 && (def.AllBound || def.ScriptWaves.Count>0) &&
            (!q.IsTrial || !quests.Battles.Served(id) || atBattle || entry.Seq!=2 || step.Type!="wait-at-location" ||
            entry.Counters.GetValueOrDefault("UI8AL")!=0 || SourceTerritory?.Invoke()!=141 ||
            npc!=0 || eobj!=2001427 || instance!=3978247 ||
            def is not {QuestId:66087,QuestBattleId:38,PromptSeq:2,BattleSeq:3,HostTerritoryId:141,
                TerritoryTypeId:271,Cfc:336,LevelSync:18,PromptScene:8,RequestKind:10,
                AllBound:true,Enemies.Count:16,ScriptAllies.Count:5} ||
            !def.ScriptWaves.Select(w=>w.Count).SequenceEqual([6,6,1,1,2]) ||
            !def.ScriptWaves.SelectMany(w=>w).Order().SequenceEqual(def.Enemies.Select(e=>e.Param).Order()) ||
            def.ScriptWaves[3][0]!="INIT_POP_1ST_BOSS" ||
            !def.ScriptWaves[4].SequenceEqual(["INIT_POP_2ND_01","INIT_POP_2ND_02"]) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-shadow-prompt",null,"");
        if (id==65872 && (!q.IsTrial || !quests.Battles.Served(id) || !atBattle || entry.Seq!=1 ||
            step.QuestBattleId!=39 || !step.TargetNpcs.SequenceEqual([1003816]) || entry.Counters.GetValueOrDefault("UI8AL")!=0 ||
            npc!=1003816 || instance!=3931797 || eobj!=0 || SourceTerritory?.Invoke()!=140 || questBattleId!=39 ||
            def is not {QuestId:65872,QuestBattleId:39,PromptSeq:1,BattleSeq:1,HostTerritoryId:140,
                TerritoryTypeId:273,Cfc:337,LevelSync:18,PromptScene:2,RequestKind:10,
                ScriptAllies:[{LevelId:4093947,BNpcBaseId:953,BNpcNameId:1378,Wave:1}]} || !def.AllBound ||
            !def.ScriptWaves.Select(w=>w.Count).SequenceEqual([1,1,1,1]) ||
            !def.ScriptWaves.SelectMany(w=>w).SequenceEqual(["INIT_POP_01","INIT_POP_02","INIT_POP_03","INIT_POP_04"]) ||
            !def.Enemies.OrderBy(e=>e.Param).Select(e=>(e.LevelRow,e.BNpcBaseId,e.BNpcNameId))
                .SequenceEqual([(4093955L,954,1381),(4093957L,955,1380),(4093961L,956,1277),(4093962L,956,1277)]) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-captain-prompt",null,"");
        if (id==69398 && q.IsTrial && (!quests.Battles.Served(id) || !atBattle || entry.Seq!=4 ||
            SourceTerritory?.Invoke()!=153 || !q.Previous.SequenceEqual([66274]) ||
            !step.TargetNpcs.SequenceEqual([1006203]) || (npc,eobj,instance,questBattleId)!=(1006203,0,4250774,13) ||
            def is not {QuestId:69398,QuestBattleId:13,PromptSeq:4,BattleSeq:4,HostTerritoryId:153,
                TerritoryTypeId:232,Cfc:311,LevelSync:27,PromptScene:8,RequestKind:10,TimeLimitMin:30,
                Enemies.Count:8,AllBound:true,ScriptAllies:[
                    {LevelId:4293097,BNpcBaseId:1646,BNpcNameId:80,Wave:1,Role:"tank"},
                    {LevelId:4293098,BNpcBaseId:1640,BNpcNameId:122,Wave:1,Role:"damage"},
                    {LevelId:4293125,BNpcBaseId:1641,BNpcNameId:139,Wave:2,Role:"damage"},
                    {LevelId:4293126,BNpcBaseId:1641,BNpcNameId:139,Wave:2,Role:"damage"},
                    {LevelId:4293127,BNpcBaseId:1641,BNpcNameId:139,Wave:2,Role:"damage"}]} ||
            def.ScriptAllies.Select(a=>a.Param).Distinct().Count()!=5 ||
            !def.ScriptWaves.Select(w=>w.Count).SequenceEqual([4,4]) ||
            !def.ScriptWaves.SelectMany(w=>w).Order().SequenceEqual(def.Enemies.Select(e=>e.Param).Order()) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-pursuit-prompt",null,"");
        if (id==66318 && q.IsTrial && (!quests.Battles.Served(id) || !atBattle || entry.Seq!=3 ||
            SourceTerritory?.Invoke()!=146 || !q.Previous.SequenceEqual([66314]) ||
            !step.TargetNpcs.SequenceEqual([1006230]) || (npc,eobj,instance,questBattleId)!=(1006230,0,4253834,58) ||
            def is not {QuestId:66318,QuestBattleId:58,PromptSeq:3,BattleSeq:3,HostTerritoryId:146,
                TerritoryTypeId:306,Cfc:353,LevelSync:31,PromptScene:13,RequestKind:10,TimeLimitMin:30,
                ProtectedAllyLevelRow:4251863,ScriptAllies.Count:5,Enemies.Count:16} ||
            def.ScriptAllies[0] is not {LevelId:4251863,BNpcBaseId:1984,BNpcNameId:2071,Wave:1} ||
            !def.ScriptAllies.Select(a=>a.Role).SequenceEqual(["damage","damage","damage","tank","healer"]) ||
            !def.ScriptWaves.Select(w=>w.Count).SequenceEqual([6,5,5]) ||
            !def.ScriptWaves.SelectMany(w=>w).SequenceEqual(def.Enemies.Select(e=>e.Param)) ||
            def.Enemies.Take(15).Any(e=>!e.BoundNow) ||
            def.Enemies[15] is not {LevelRow:4252790,BNpcBaseId:1979,Status:"candidate",CandidateId:249} ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-wilred-prompt",null,"");
        if (id==66260 && q.IsTrial && (!quests.Battles.Served(id) || !atBattle || entry.Seq!=3 ||
            SourceTerritory?.Invoke()!=152 || !q.Previous.SequenceEqual([66255]) ||
            !step.TargetNpcs.SequenceEqual([1002998]) || (npc,eobj,instance,questBattleId)!=(1002998,0,3853930,57) ||
            def is not {QuestId:66260,QuestBattleId:57,PromptSeq:3,BattleSeq:3,HostTerritoryId:152,
                TerritoryTypeId:303,Cfc:350,LevelSync:26,PromptScene:4,RequestKind:10,TimeLimitMin:30,
                ScriptAllies:[{LevelId:4255892,BNpcBaseId:1586,BNpcNameId:619,Role:"tank",Wave:1},
                              {LevelId:4255894,BNpcBaseId:1587,BNpcNameId:620,Role:"healer",Wave:1}]} ||
            def.Enemies.Count!=11 || def.Enemies.Take(10).Any(e=>!e.BoundNow) ||
            def.Enemies[10] is not {LevelRow:4261155,BNpcBaseId:1584,Status:"candidate",CandidateId:69} ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-claxio-prompt",null,"");
        if (q.IsTrial && CompanyRescue.For(id) is {} company &&
            (!company.Matches(q) || !quests.Battles.Served(id) || SourceTerritory?.Invoke()!=company.Zone ||
             (def.QuestId,def.QuestBattleId,def.HostTerritoryId,def.TerritoryTypeId,def.Cfc,def.PromptScene)!=
                (company.Quest,company.Battle,company.Zone,company.Arena,company.Cfc,company.Prompt) ||
             def is not {PromptSeq:2,BattleSeq:2,RequestKind:10,LevelSync:24,AllBound:true,Enemies.Count:9,ScriptAllies.Count:3} ||
             def.ScriptAllies.Any(a=>a.Wave!=1) || !def.ScriptAllies.Select(a=>a.Role).SequenceEqual(["tank","healer","damage"]) ||
             tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-company-prompt",null,"");
        if (id==65879 && q.IsTrial && (!quests.Battles.Served(id) || SourceTerritory?.Invoke()!=145 ||
            IfritDestination is not {Territory:146} || def is not {QuestBattleId:45,QuestId:65879,PromptSeq:2,BattleSeq:2,
                HostTerritoryId:145,TerritoryTypeId:275,Cfc:339,LevelSync:24,PromptScene:8,RequestKind:10,Enemies.Count:22} ||
            !def.ScriptAllies.Select(a=>(a.LevelId,a.BNpcBaseId,a.BNpcNameId,a.Role,a.Wave))
                .SequenceEqual([(4098743L,964,994,"tank",1),(4098744L,965,1007,"damage",1),
                    (4098745L,966,1005,"damage",1),(4098749L,963,993,"healer",1)]) ||
            !def.AllBound || def.Enemies.Select(e=>e.LevelRow).Distinct().Count()!=22 ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-ifrit-prompt",null,"");
        if (id==66196 && q.IsTrial && (!quests.Battles.Served(id) || atBattle || entry.Seq!=4 ||
            step.Type!="talk" || !step.TargetNpcs.SequenceEqual([1004621]) || step.Qty>1 || npc!=1004621 ||
            instance!=4088929 || eobj!=0 || SourceTerritory?.Invoke()!=130 || questBattleId!=44 ||
            def is not {QuestId:66196,QuestBattleId:44,PromptSeq:4,BattleSeq:5,HostTerritoryId:130,
                TerritoryTypeId:274,Cfc:338,LevelSync:21,PromptScene:10,RequestKind:10} || !def.AllBound ||
            !def.Enemies.Select(e=>(e.LevelRow,e.BNpcBaseId,e.BNpcNameId)).Order().SequenceEqual(
                new[]{(4094987L,960,991),(4094990L,961,989),(4094992L,962,990)}) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-copperbell-prompt",null,"");
        if (id==66080 && (!q.IsTrial || atBattle || entry.Seq!=2 || step.Type!="talk" ||
            !step.TargetNpcs.SequenceEqual([1003283]) || step.Qty>1 || npc!=1003283 || instance!=4102420 ||
            eobj!=0 || SourceTerritory?.Invoke()!=138 || questBattleId!=36 ||
            def is not {QuestId:66080, QuestBattleId:36, PromptSeq:2, BattleSeq:3, HostTerritoryId:138,
                TerritoryTypeId:280, Cfc:334, LevelSync:18, PromptScene:4} || !def.AllBound ||
            !def.ScriptAllies.Select(a=>a.LevelId).Order().SequenceEqual(new long[]{4102995,4102998,4103009,4103010,4103188}) ||
            !def.ScriptWaves.Select(w=>w.Count).SequenceEqual([6,6,1,2,1]) ||
            !def.ScriptWaves.SelectMany(w=>w).Order().SequenceEqual(def.Enemies.Select(e=>e.Param).Order()) ||
            def.Enemies.Select(e=>e.Param).Distinct().Count()!=16 ||
            def.Enemies.Any(e=>!e.Param.StartsWith("INIT_POP_",StringComparison.Ordinal)) ||
            !def.Enemies.Select(e=>e.LevelRow).Order().SequenceEqual(new long[]{4102991,4102992,4102993,4102994,
                4102999,4103000,4103001,4103160,4103161,4103168,4103169,4103170,4103171,4103180,4103186,4103187}) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-swiftperch-prompt",null,"");
        if (id==65950 && (!q.IsTrial || atBattle || entry.Seq!=3 || step.Type!="talk" ||
            !step.TargetNpcs.SequenceEqual([1002237]) || step.Qty>1 || npc!=1002237 || instance!=3766655 ||
            eobj!=0 || SourceTerritory?.Invoke()!=135 || questBattleId!=24 ||
            def is not {QuestId:65950, QuestBattleId:24, PromptSeq:3, BattleSeq:254, HostTerritoryId:135,
                TerritoryTypeId:249, Cfc:313, LevelSync:18, PromptScene:4} || !def.AllBound ||
            !def.ScriptAllies.Select(a=>a.LevelId).SequenceEqual(new long[]{3970427,3970428}) ||
            !def.ScriptWaves.Select(w=>w.Count).SequenceEqual([4,5,4]) ||
            !def.ScriptWaves.SelectMany(w=>w).Order().SequenceEqual(def.Enemies.Select(e=>e.Param).Order()) ||
            def.Enemies.Select(e=>e.Param).Distinct().Count()!=13 ||
            !def.Enemies.Select(e=>e.LevelRow).Order().SequenceEqual(new long[]{3970651,3970655,3970671,3970673,
                3970675,3970684,3970685,3970686,4103658,4167378,4167379,4167390,4167391}) ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-victory-prompt",null,"");
        if (id==66005 && q.IsTrial && (atBattle || entry.Seq!=4 || step.Type!="talk" ||
            !step.TargetNpcs.SequenceEqual([1002647]) || step.Qty>1 || npc!=1002647 || instance!=3949674 ||
            eobj!=0 || SourceTerritory?.Invoke()!=134 || questBattleId!=29 ||
            def is not {QuestId:66005, QuestBattleId:29, PromptSeq:4, BattleSeq:5, HostTerritoryId:134,
                TerritoryTypeId:272, Cfc:333, LevelSync:13} || !def.AllBound ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-betrayal-prompt",null,"");
        if (id==65665 && q.IsTrial && (entry.Seq!=3 || atBattle || questBattleId!=15 || npc!=1000740 ||
            eobj!=0 || SourceTerritory?.Invoke()!=148 || !def.AllBound || tokens.Contains(TokenNoEnemies) ||
            tokens.Contains(TokenSeqEarly))) return ("wrong-rescue-prompt",null,"");
        if (id == 65981 && (!q.IsTrial || entry.Seq!=1 || atBattle || questBattleId!=11 || npc!=0 ||
            eobj!=2000953 || instance!=3802075 || !step.TargetEobjPlacements.Contains((eobj,instance)) ||
            SourceTerritory?.Invoke()!=148 || tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly) ||
            !QuestBattlePrompt.ForestObjects || !def.AllBound ||
            def is not {HostTerritoryId:148,TerritoryTypeId:233,Cfc:296,LevelSync:9,PromptSeq:1,BattleSeq:2} ||
            def.Enemies.Count!=13 || def.Enemies.Select(e=>e.LevelRow).Distinct().Count()!=13))
            return ("wrong-qb11-site",null,"");
        if (id==70057)
        {
            if (!atBattle || !q.IsTrial || !quests.Battles.Served(id) || !runs.ArchonEntryReady(op("archon-ready")) ||
                entry.Seq!=3 || step is not {Type:"quest-battle",QuestBattleId:5060} ||
                (npc,eobj,instance)!=(0,2002252,4301817) || !step.TargetEobjPlacements.Contains((eobj,instance)) ||
                SourceTerritory?.Invoke()!=140 || ArchonDestination is not { Territory:140 } || TakeArchonReceipt==null)
                return ("wrong-archon-placement",null,"");
            if (!ValidArchonBinding(def) || tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly) ||
                tokens.Contains(TokenCandidates) || WavesOf?.Invoke(5060) is {Count:>0})
                return ("wrong-archon-content",null,"");
            prepared=Story(def,"bound",def.ScriptWaves);
            if (PlacementReady?.Invoke(def,prepared)!=true) return ("quest-battle-no-floor",null,"");
        }
        if (id==70058)
        {
            if (!q.IsTrial || !atBattle || entry.Seq!=6 || step.Type!="quest-battle" || step.QuestBattleId!=5061 ||
                npc!=1039201 || instance!=9164247 || eobj!=0 || !step.TargetNpcs.Contains(npc) ||
                SourceTerritory?.Invoke()!=1053) return ("wrong-finale-placement",null,"");
            if (def is not {QuestId:70058,QuestBattleId:5061,PromptSeq:6,BattleSeq:6,PromptScene:24,
                RequestKind:11,Cfc:867,TerritoryTypeId:1052}) return ("wrong-finale-content",null,"");
            if (!def.AllBound || tokens.Contains(TokenNoEnemies)) return ("quest-battle-enemies-unbound",null,"");
            // The generic 5061 proposal has no placements. Use only the reviewed
            // single-actor adaptation. Never reinterpret a conflicting nonempty plan.
            if (def.HostTerritoryId!=1044 || def.LevelSync!=50 ||
                def.Enemies is not [{ Param:"legacy4305720", LevelRow:4305720, BNpcBaseId:1976, BNpcNameId:2143, Boss:true }])
                return ("wrong-finale-content",null,"");
            var plan=WavesOf?.Invoke(questBattleId);
            if (plan is { Count:>0 } && plan is not [["legacy4305720"]])
                return ("wrong-finale-content",null,"");
            prepared=Story(def,"bound",plan);
            if (prepared.Enemies.Count!=1 || prepared.Waves.Count!=1 || prepared.Waves[0].Members.Count!=1 ||
                prepared.Allies.Count!=0) return ("quest-battle-enemies-unbound",null,"");
            if (PlacementReady?.Invoke(def,prepared)!=true) return ("quest-battle-no-floor",null,"");
        }
        // spec 3.1: the actor that played the prompt must be one of the battle's candidates (entry actor or the Codex/R10 clue); logged for L-1
        var actor = eobj > 0 ? ("eobj", eobj) : ("npc", npc);
        // A battle sharing its prompt sequence has no separate entry stage to bypass the actor check.
        if (def.PromptSeq == def.BattleSeq)
        {
            if (!atBattle || (step.Type != "quest-battle" && id!=QuestContest.Quest)) return ("not-a-battle-prompt-step", null, "");
            if (id == 70057)
            {
                if (prepared==null) return ("wrong-archon-content",null,"");
            }
            else if (id == 66057)
            {
                if (!q.IsTrial || entry.Seq!=5 || questBattleId!=65 || npc!=0 || eobj!=2002376 || instance!=4305420 ||
                    !step.TargetEobjPlacements.Contains((eobj,instance))) return ("wrong-tower-gate",null,"");
            }
            else if (id == 66503)
            {
                if (!q.IsTrial || entry.Seq!=3 || questBattleId!=86 || npc!=0 || eobj!=2002189 || instance!=4300218 ||
                    !step.TargetEobjPlacements.Contains((eobj,instance))) return ("wrong-campfire",null,"");
            }
            else if (id == 66540)
            {
                if (!q.IsTrial || entry.Seq!=2 || questBattleId!=63 || npc!=0 || eobj!=2002329 || instance!=4302067 ||
                    !step.TargetEobjPlacements.Contains((eobj,instance))) return ("wrong-patrol-site",null,"");
            }
            else if (id == 65879 && questBattleId == 45)
            {
                if (entry.Seq != 2 || npc != 0 || eobj != 2001592 || instance != 4092602 ||
                    !step.TargetEobjPlacements.Contains((eobj,instance))) return ("wrong-ambush-placement", null, "");
            }
            else if (id == 66318)
            {
                if (entry.Seq!=3 || questBattleId!=58 || npc!=1006230 || instance!=4253834 ||
                    eobj!=0 || !step.TargetNpcs.Contains(npc)) return ("wrong-wilred-placement", null, "");
            }
            else if (id is 66216 or 66217 or 66218)
            {
                if (entry.Seq != 2 || entry.Counters.GetValueOrDefault("UI8BH") != 1 || eobj != 0 ||
                    !step.TargetNpcs.Contains(npc) || (id,questBattleId,npc,instance) is not
                        ((66216,46,1004886,4126725) or (66217,48,1004888,4126875) or (66218,47,1004887,4126792)))
                    return ("company-rescue-not-ready", null, "");
            }
            else if (npc <= 0 || eobj != 0) return ("not-a-battle-prompt-step", null, "");
        }
        if ((!atBattle || def.PromptSeq == def.BattleSeq) && !def.PromptActors.Contains(actor)) return ("prompt-actor-unconfirmed", null, "");
        if (id==66079 && (atBattle || entry.Seq!=1 || step.Type!="interact-eobj" || npc!=0 ||
            questBattleId!=35 || eobj!=2001582 || instance!=4081044 || SourceTerritory?.Invoke()!=134 ||
            !step.TargetEobjPlacements.Contains((eobj,instance)) || !def.AllBound ||
            def is not {HostTerritoryId:134,TerritoryTypeId:252,Cfc:332,PromptSeq:1,BattleSeq:2,LevelSync:9} ||
            def.PromptScene is not (null or 3) || def.Enemies.Count!=7 ||
            tokens.Contains(TokenNoEnemies) || tokens.Contains(TokenSeqEarly)))
            return ("wrong-stele-prompt",null,"");
        // E28 (E27 review S1): a prompt step the win could not pass is refused before the battle, not after it
        if (!atBattle && !PromptPassable(step, npc, eobj, instance)) return ("prompt-step-not-passable", null, "");
        if (def.TerritoryTypeId <= 0 || def.Cfc <= 0 || def.HostTerritoryId <= 0 || def.LevelSync <= 0 || def.TimeLimitMin <= 0) return ("quest-battle-data-incomplete", null, "");
        string enemies;
        if (tokens.Contains(TokenNoEnemies)) enemies = "none";      // E28 build-2: the measurement token wins over a bound table (zone-in without enemies)
        else if (def.AllBound) enemies = "bound";
        else if (id==66318 && q.IsTrial && QuestBattlePrompt.WilredTrial) enemies="qb58-candidate";
        else if (id==66260 && q.IsTrial && QuestBattlePrompt.ClaxioTrial) enemies="qb57-candidate";
        else if (tokens.Contains(TokenCandidates) && def.Enemies.All(e => e.CandidateId > 0 && !string.IsNullOrEmpty(e.CandidateName))) enemies = "candidate";
        else return ("quest-battle-enemies-unbound", null, "");
        if (EnterWorld is null) return ("quest-battle-data-incomplete", null, "");
        return (null, def, enemies);
    }

    /// <summary>E28 qb-entry-ct9003: quest-op battle-check in instance mode = every refusal of <see cref="Enter"/> without entering the world.</summary>
    public QuestOutcome Check(QuestDef q, QuestEntry entry, QuestStepDef step, bool atBattle, int questBattleId, int npc, int eobj, int instance = 0)
    {
        var (refused, _, _) = Gate(q, entry, step, atBattle, questBattleId, npc, eobj, instance, out _);
        return new("battle-check", q.Id, refused is null, refused, null, false, false, null, []);
    }

    /// <summary>E28 (E27 review S1): the prompt step can be passed the way <see cref="PassPrompt"/> passes it, judged without calling the rules:
    /// a talk step with an NPC or an object (PassPrompt tries the object, then the step's only target NPC), or an object interaction (wait-at-location also needs a verified placement in Gate).
    /// Anything else can never be passed and is refused before the battle.</summary>
    public static bool PromptPassable(QuestStepDef step, int npc, int eobj, int instance = 0) =>
        (step.Type == "talk" && (npc > 0 || eobj > 0)) || (step.Type == "interact-eobj" && eobj > 0) ||
        (step.Type == "wait-at-location" && npc == 0 && instance > 0 && step.Qty <= 1 && step.TargetEobjs.Contains(eobj) &&
         step.TargetEobjPlacements.Contains((eobj, instance)));

    public QuestOutcome Enter(QuestDef q, QuestEntry entry, QuestStepDef step, bool atBattle, int questBattleId, int npc, int eobj, int instance)
    {
        var id = q.Id;
        var (gateRefused, gateDef, enemies) = Gate(q, entry, step, atBattle, questBattleId, npc, eobj, instance, out var prepared);
        if (gateRefused is not null) return No(id, gateRefused);
        var def = gateDef!;
        var actor = eobj > 0 ? ("eobj", eobj) : ("npc", npc);
        // The ordinary last-wave plan would make the competitor a kill target.
        var story = prepared ?? Story(def, enemies, id==QuestContest.Quest ? null : WavesOf?.Invoke(def.QuestBattleId));
        if (id==69398 && q.IsTrial && (!story.Waves.Select(w=>w.Members.Count).SequenceEqual([4,4]) ||
            story.Enemies.Count!=8 || story.Allies.Count!=5)) return No(id,"incomplete-pursuit-roster");
        if (id==66318 && q.IsTrial && (!story.Waves.Select(w=>w.Members.Count).SequenceEqual([6,5,5]) ||
            story.Enemies.Count!=16 || story.Allies.Count!=5 || story.ProtectedAllyLevelRow!=4251863))
            return No(id,"incomplete-wilred-roster");
        if (id==66260 && q.IsTrial && (!story.Waves.Select(w=>w.Members.Count).SequenceEqual([3,5,2,1]) ||
            story.Enemies.Count!=11 || story.Allies.Count!=2)) return No(id,"incomplete-claxio-roster");
        if (q.IsTrial && CompanyRescue.For(id)!=null && (!story.Waves.Select(w=>w.Members.Count).SequenceEqual([2,2,4,1]) ||
            story.Enemies.Count!=9 || story.Allies.Count!=3)) return No(id,"incomplete-company-roster");
        // Keep 5061 solo even when earlier adapted battles used the companion option.
        bool companions=id!=70057 && id!=QuestContest.Quest && story.Allies.Count==0 && tokens.Contains(TokenCompanions) && (id,questBattleId)!=(70058,5061) && (id,questBattleId)!=(66196,44) && !(id==69398 && q.IsTrial);
        var (refused, launch) = EnterWorld!(def, story, companions);
        if (refused is not null) return No(id, refused);
        var b = new Battle { Def = def, Npc = npc, Eobj = eobj, Instance = instance, Launch = launch, Enemies = enemies,
            StartedAt = Now(), Nonce = (++nonce).ToString(),
            Attempt = id==QuestContest.Quest ? ReadContestAttempt!() : null };
        Current = b;
        say($"quests: quest battle {def.QuestBattleId} of quest {id}: prompt Yes by {actor.Item1} {actor.Item2} (L-1 record); entering territory {def.TerritoryTypeId} "
            + $"(cfc {def.Cfc}, level sync {def.LevelSync}, limit {LimitSeconds(def):F0} s) with enemies {enemies}"
            + (enemies == "candidate" ? " [TEST TOKEN names=candidate: REFERENCE names, not bound]" : enemies == "none" ? " [TEST TOKEN noenemies]" : "")
            + $"; quest log unchanged until a win ({(tokens.Contains(TokenSeqEarly) ? "seq=early A/B" : "seq=late")}); {Rule}, never run live");
        if (enemies == "qb57-candidate")
            say("QB57 OF_QB57_NAMES=candidate: Level 4261155 uses 69, conflict with 68 OPEN");
        if (enemies == "candidate")
            foreach (var e in def.Enemies) say($"QB NAME UNBOUND (candidate) QB{def.QuestBattleId} {e.Param} Level {e.LevelRow}: BNpcName {e.CandidateId} {e.CandidateName}");
        QuestOutcome result = new("battle-enter", id, true, "enter-instance", null, false, false, null, []);
        if (tokens.Contains(TokenSeqEarly) && !atBattle)
        {
            var passed = PassPrompt(q, step, npc, eobj, instance);
            b.PromptPassed = passed.Accepted;
            if (passed.Accepted) result = passed with { Op = "battle-enter", Reason = "enter-instance" };
        }
        pendingEnter = new
        {
            type = "quest-battle-enter", questId = id, questBattleId = def.QuestBattleId, action = "enter-instance", territory = def.TerritoryTypeId, cfc = def.Cfc,
            instance = 1, x = def.StartX, y = def.StartY, z = def.StartZ, rot = def.StartYaw, timeLimitS = (int)LimitSeconds(def), timeLimitMin = def.TimeLimitMin,
            levelSync = def.LevelSync, handlerKind = HandlerKind, launch = new { territory = launch.Territory, x = launch.X, y = launch.Y, z = launch.Z, rot = launch.Rot },
            enemies, rule = Rule
        };
        return result;
    }

    public double LimitSeconds(QuestBattleInstanceDef def) => TimeLimitOverrideS > 0 ? TimeLimitOverrideS : def.TimeLimitMin * 60.0;

    /// <summary>The time limit has passed for the running battle: "timeout", else null.</summary>
    public string? Due() => Current is { Phase: "running" } b && Now() - b.StartedAt >= LimitSeconds(b.Def) ? "timeout" : null;

    /// <summary>The battle's result is in (world KO / win / stalemate, the time limit, the client's leave, a test aid). A win applies the quest
    /// (seq=late: prompt step then battle result); every other outcome changes nothing. Returns the quest answers to emit (ctx 0) and the
    /// `quest-battle-state` message. A second call is ignored (null).</summary>
    public (object State, IReadOnlyList<QuestOutcome> Quest)? Result(string outcome, QuestContest.Victory? victory=null)
    {
        if (Current is not { Phase: "running" } b) return null;
        bool contest=b.Def.QuestId==QuestContest.Quest;
        if (contest)
        {
            // "won" alone (e.g. a test aid) is never evidence. Hold the journal at
            // the prompt. Only the caller's verified return can apply this victory.
            if (outcome=="won" && (!QuestContest.Ready(quests) || b.Launch.Territory!=QuestContest.From ||
                b.Attempt is not {Active:true} || victory==null || !ReferenceEquals(victory.Attempt,b.Attempt)))
                outcome="lost";
            if (outcome!="won") b.Attempt?.Cancel();
        }
        b.Phase = outcome;
        var applied = new List<QuestOutcome>();
        if (!contest && outcome == "won")
        {
            var q = quests.Find(b.Def.QuestId);
            var entry = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == b.Def.QuestId);
            if (b.Def.QuestId==70057)
            {
                // Only the current private field can issue this ticket. The return transaction
                // closes the run first. Never accept an ordinary battle result for this route.
                if (q is {IsTrial:true} && entry?.Seq==3 && b.Def.QuestBattleId==5060 && b.Launch.Territory==140 &&
                    ArchonDestination is { Territory:140 } &&
                    TakeArchonReceipt?.Invoke(b)?.Replay() is { Accepted:true,Entry.Seq:4 } accepted)
                    applied.Add(accepted);
                else b.Phase=outcome="lost";
            }
            else if (b.Def.QuestId==70058)
            {
                // A disappeared or stale journal entry cannot yield a victory envelope.
                if (q is {IsTrial:true} && entry?.Seq==6 && b.Def.QuestBattleId==5061 &&
                    runs.QuestBattleResult(op("quest-battle-result"),q.Id,5061,true) is {Accepted:true,Entry.Seq:7} receipt)
                    applied.Add(receipt);
                else b.Phase=outcome="lost";
            }
            else if (b.Def.QuestId is 65950 or 66080)
            {
                var answer=runs.LimsaInstanceVictory(op("limsa-instance-victory"),b.Def.QuestId,b.Def.QuestBattleId,
                    b.Launch.Territory,b.Def.TerritoryTypeId,b.Npc,b.Instance);
                if (answer.Accepted) applied.Add(answer);
                else b.Phase=outcome="lost";
            }
            else if (b.Def.QuestId==66005 && q is {IsTrial:true})
            {
                var answer=runs.BetrayalVictory(op("betrayal-victory"),b.Def.QuestBattleId,b.Launch.Territory,
                    b.Def.TerritoryTypeId,b.Npc,b.Instance);
                if (answer.Accepted) applied.Add(answer);
                else b.Phase=outcome="lost";
            }
            else if (b.Def.QuestId==66079)
            {
                var answer=runs.SteleVictory(op("stele-victory"),b.Def.QuestBattleId,b.Launch.Territory,
                    b.Def.TerritoryTypeId,b.Eobj,b.Instance);
                if (answer.Accepted) applied.Add(answer);
                else b.Phase=outcome="lost";
            }
            else if (b.Def.QuestId==65981 && (q is not {IsTrial:true} || entry?.Seq!=1) ||
                b.Def.QuestId==69398 && q is {IsTrial:true} && entry?.Seq!=4 ||
                b.Def.QuestId is 66260 or 66318 && q is {IsTrial:true} && entry?.Seq!=3 ||
                b.Def.QuestId is 65879 or 66216 or 66217 or 66218 && q is {IsTrial:true} && entry?.Seq!=2 ||
                b.Def.QuestId==65872 && (q is null || entry?.Seq!=1) ||
                b.Def.QuestId==66087 && b.Def.ScriptWaves.Count>0 && (q is not {IsTrial:true} || entry?.Seq!=2))
                b.Phase=outcome="lost";
            else if (q is not null && entry is not null)
            {
                if (q.Id is 65981 or 65856 or 65872 or 66087 or 66196 or 65879 or 66216 or 66217 or 66218 or 66260 or 66318 or 69398 && q.IsTrial)
                {
                    var answer=q.Id==65981
                        ? runs.ForestVictory(op("forest-victory"),b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Eobj,b.Instance)
                        : q.Id==69398
                        ? runs.PursuitVictory(op("pursuit-victory"),b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Npc,b.Instance)
                        : q.Id==66318
                        ? runs.WilredVictory(op("wilred-victory"),b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Npc,b.Instance)
                        : q.Id==66260
                        ? runs.ClaxioVictory(op("claxio-victory"),b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Npc,b.Instance)
                        : q.Id is 66216 or 66217 or 66218
                        ? runs.CompanyVictory(op("company-victory"),q.Id,b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Npc,b.Instance)
                        : q.Id==65879
                        ? runs.IfritVictory(op("ifrit-victory"),b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Eobj,b.Instance)
                        : q.Id==66196
                        ? runs.CopperbellVictory(op("copperbell-victory"),b.Def.QuestBattleId,b.Launch.Territory,b.Def.TerritoryTypeId,b.Npc,b.Instance)
                        : runs.QuestBattleResult(op("quest-battle-result"),q.Id,b.Def.QuestBattleId,true);
                    if (answer.Accepted) applied.Add(answer);
                    else b.Phase=outcome="lost";
                }
                else if (b.Def.PromptSeq != b.Def.BattleSeq && entry.Seq == b.Def.PromptSeq && q.Step(entry.Seq) is { } step)
                {
                    var passed = PassPrompt(q, step, b.Npc, b.Eobj, b.Instance);
                    applied.Add(passed);
                    if (!passed.Accepted)
                    {
                        // E28 (E27 review S1): a won battle whose prompt step is refused (data changed in between) is reported lost, never a won
                        // state over an unchanged log; the prompt is offered again
                        say($"quests: quest battle {b.Def.QuestBattleId} won but the prompt step was refused: {passed.Reason}; reported as lost (prompt-step-refused)");
                        b.Phase = "lost";
                        var keep = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == b.Def.QuestId)?.Seq;
                        return (new { type = "quest-battle-state", phase = "lost", outcome = "prompt-step-refused", questId = b.Def.QuestId, questBattleId = b.Def.QuestBattleId,
                            questSeq = keep, rule = Rule }, Array.Empty<QuestOutcome>());
                    }
                }
                var now = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == b.Def.QuestId);
                if (!(q.Id is 65981 or 66087 or 65879 or 66216 or 66217 or 66218 or 66260 or 66318 or 69398 && q.IsTrial) && b.Def.QuestId is not (65856 or 65872 or 65950 or 66080) && now is not null && now.Seq == b.Def.BattleSeq)
                    applied.Add(runs.QuestBattleResult(op("quest-battle-result"), b.Def.QuestId, b.Def.QuestBattleId, true));
            }
        }
        var seq = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == b.Def.QuestId)?.Seq;
        say($"quests: quest battle {b.Def.QuestBattleId} of quest {b.Def.QuestId} ended {outcome}; " + (outcome == "won"
            ? $"quest now at seq {seq?.ToString() ?? "(done)"}" : $"quest unchanged at seq {seq} (the prompt is offered again)"));
        return (new { type = "quest-battle-state", phase = outcome == "won" ? "won" : outcome == "abandoned" ? "abandoned" : "lost", outcome,
            questId = b.Def.QuestId, questBattleId = b.Def.QuestBattleId, questSeq = seq, rule = Rule }, applied);
    }

    /// <summary>The return to the launch point (after the world's result delay). Clears the battle. Null when no battle.</summary>
    public object? Return()
    {
        if (Current is not { } b) return null;
        Current = null;
        if (b.Phase!="won") b.Attempt?.Cancel();
        var l = b is {Phase:"won",Def.QuestId:65879,Def.QuestBattleId:45} && quests.Find(65879)?.IsTrial==true
            ? IfritDestination ?? b.Launch
            : b is {Phase:"won",Def.QuestId:70057,Def.QuestBattleId:5060} ? ArchonDestination ?? b.Launch : b.Launch;
        return new { type = "duty-result", ctx = 0L, op = b.Phase == "abandoned" ? "abandon" : "leave", accepted = true, reason = (string?)null, action = "return",
            kind = "quest-battle", cfc = b.Def.Cfc, questBattleId = b.Def.QuestBattleId, outcome = b.Phase == "running" ? "abandoned" : b.Phase,
            returnTerritory = l.Territory, x = l.X, y = l.Y, z = l.Z, rot = l.Rot, mode = "alone", rule = Rule };
    }

    /// <summary>Prompt step as the aid-win path passes it: talk by the NPC that played the prompt; a prompt played on an event object of a talk step
    /// uses interact, and only when the rules refuse that, the step's single target NPC (INFERRED, logged).</summary>
    private QuestOutcome PassPrompt(QuestDef q, QuestStepDef step, int npc, int eobj, int instance)
    {
        if (step.Type is ("interact-eobj" or "wait-at-location") && eobj > 0) return runs.QuestInteract(op("quest-interact"), q.Id, eobj, instance, 0);
        if (step.Type == "talk" && npc > 0) return runs.QuestTalk(op("quest-talk"), q.Id, npc);
        if (step.Type == "talk" && eobj > 0)
        {
            var viaObject = runs.QuestInteract(op("quest-interact"), q.Id, eobj, instance, 0);
            if (viaObject.Accepted || step.TargetNpcs.Count != 1) return viaObject;
            say($"quests: quest battle prompt step {step.Seq} of {q.Id} passed as a talk with its only target NPC {step.TargetNpcs[0]} (prompt played on object {eobj}; INFERRED)");
            return runs.QuestTalk(op("quest-talk"), q.Id, step.TargetNpcs[0]);
        }
        return No(q.Id, "prompt-step-not-passable");
    }

    /// <summary>The battle for the field world's existing quest-battle machinery (FieldWorlds.StartQuestBattle, qb-adapt-v1 waves): the adapted
    /// waves of data/original-client/quest-battles/&lt;id&gt;.json (改編: waves then boss) over the placements of the binding file. No enemy for
    /// `none`; candidate names only under the test token. QB12 uses its validated story allies and waves. No battle dialogue.</summary>
    public static StoryQuestBattle Story(QuestBattleInstanceDef def, string enemies, IReadOnlyList<IReadOnlyList<string>>? waves = null)
    {
        bool legacy=def.QuestBattleId==5061 && def.QuestId==70058;
        bool contest=(def.QuestId,def.QuestBattleId)==(QuestContest.Quest,QuestContest.Battle);
        bool archon=(def.QuestId,def.QuestBattleId)==(70057,5060);
        var source=archon ? "data/original-client/quest-battles/instance-qb5060.json"
            : contest ? "data/original-client/quest-battles/instance-qb59.json"
            : def.QuestBattleId==13 && def.ScriptWaves.Count==2 ? "data/original-client/quest-battles/instance-qb13.json"
            : def.QuestBattleId==58 && def.ScriptAllies.Count==5 ? "data/original-client/quest-battles/instance-qb58.json"
            : def.QuestBattleId==57 && def.ScriptAllies.Count==2 ? "data/original-client/quest-battles/instance-qb57.json"
            : def.QuestBattleId is 46 or 47 or 48 && def.ScriptAllies.Count==3
            ? $"data/original-client/quest-battles/instance-qb{def.QuestBattleId}.json"
            : def.QuestBattleId==45 && def.ScriptAllies.Count==4 ? "data/original-client/quest-battles/instance-qb45.json"
            : def.QuestBattleId==38 && def.ScriptWaves.Count>0 ? "data/original-client/quest-battles/instance-qb38.json" : def.QuestBattleId==39 ? "data/original-client/quest-battles/instance-qb39.json" : def.QuestBattleId==36 ? "data/original-client/quest-battles/instance-qb36.json" : def.QuestBattleId==24 ? "data/original-client/quest-battles/instance-qb24.json" : def.QuestBattleId==12 ? "data/original-client/quest-battles/instance-qb12.json" : legacy ? "data/original-client/quest-battles/instance-qb5061.json" : "data/original-client/quest-battles/instance-bindings.json";
        bool Bound(QuestBattleInstanceEnemy e)=>enemies=="bound" || enemies is "qb57-candidate" or "qb58-candidate" && e.BoundNow;
        var list = enemies == "none" ? [] : def.Enemies.Select(e => new StoryBattleEnemy(e.Param, e.LevelRow, e.BNpcBaseId,
            Bound(e) ? e.BNpcNameId : e.CandidateId, Bound(e) && e.Name is { Length: > 0 } bn ? bn : enemies != "bound" || e.CandidateId == e.BNpcNameId ? e.CandidateName ?? "" : "",
            Bound(e) ? (archon ? "adapted historical w1f1_battle site and TC name, 1049 placement OPEN" : legacy ? "adapted 1044 legacy placement, TC BNpcName; 1052 placement OPEN" : e.BindingLevel == "data" ? "bound (data level: TC Level + observation + TC BNpcName; nameplate check OPEN)" : "bound") : enemies=="qb58-candidate" ? "OPEN 4252790 (OF_QB58_NAMES=candidate)" : enemies=="qb57-candidate" ? "OPEN 4261155 (OF_QB57_NAMES=candidate)" : "unbound-candidate (TEST TOKEN names=candidate)", source,
            0, e.Boss, e.X, e.Y, e.Z, e.Yaw, 0, 1.0)).ToList();
        if (archon || contest || (def.QuestBattleId,def.QuestId) is (12,65983) or (24,65950) or (36,66080) or (39,65872) || (def.QuestBattleId,def.QuestId) is (13,69398) or (38,66087) or (46,66216) or (47,66218) or (48,66217) or (57,66260) or (58,66318) && def.ScriptWaves.Count>0)
        {
            waves=def.ScriptWaves;
        }
        // Only 5061 has a separate reviewed solo binding and an empty generic file.
        if (legacy && enemies=="bound" && waves is { Count:0 }) waves=null;
        var groups = enemies == "none" ? [] : (waves ?? DefaultWaves(def)).Select(w => w.Where(p => list.Any(e => e.Param == p)).ToArray()).Where(w => w.Length > 0).ToList();
        var waveOf = groups.SelectMany((w, i) => w.Select(p => (p, i + 1))).ToDictionary(x => x.p, x => x.Item2, StringComparer.Ordinal);
        list = list.Select(e => e with { Wave = waveOf.GetValueOrDefault(e.Param) }).Where(e => e.Wave > 0).ToList();
        if (archon)
            return new StoryQuestBattle(def.QuestId,def.QuestName,def.QuestBattleId,def.TerritoryTypeId,def.TerritoryName,
                def.HostBg,0,0,0,null,def.QuestLevel,"quest level (adapted stats rule)","isolated stage receipt trial",
                def.StartX,def.StartY,def.StartZ,def.StartYaw,"walkable approach in shared terrain (INFERRED)",
                groups.Select((w,i)=>new StoryBattleWave(i+1,i==0?"battle-start":"previous-wave-defeated",w,"adapted")).ToArray(),
                list,["NO_ORDINARY_VICTORY"],"field stage receipt and survival","verified run result",
                "player-ko or interruption leaves journal unchanged",$"QuestBattle.TimeLimit {def.TimeLimitMin} (minutes INFERRED)",
                [],[],[],[],[source]);
        if (contest)
            return new StoryQuestBattle(def.QuestId,def.QuestName,def.QuestBattleId,def.TerritoryTypeId,def.TerritoryName,
                def.HostBg,0,1,2,null,def.QuestLevel,"quest level (adapted stats rule)",$"{Rule}: rock contest",
                def.StartX,def.StartY,def.StartZ,def.StartYaw,"Level 4295468, remaining non-enemy PopRange (INFERRED)",
                groups.Select((w,i)=>new StoryBattleWave(i+1,i==0?"battle-start":"contest-bomb",w,"adapted contest")).ToArray(),
                list,["NO_ORDINARY_VICTORY"],"break the large rock before the rival","verified contest return",
                "player-ko; contest lost; retry at prompt",$"QuestBattle.TimeLimit {def.TimeLimitMin} (minutes INFERRED)",
                [],[],[],[],[source]);
        var label = def.QuestBattleId==12 ? $"{Rule}: QB12 adapted waves with story allies, enemies {enemies}" :
            $"{Rule}: solo instanced quest battle QB{def.QuestBattleId} ({def.QuestName}); waves 改編 (project proposal: waves then boss); enemies {enemies}";
        return new StoryQuestBattle(def.QuestId, def.QuestName, def.QuestBattleId, def.TerritoryTypeId, def.TerritoryName, def.HostBg, 0, 0, 0, null,
            def.QuestLevel, "quest level (adapted stats rule)", label, def.StartX, def.StartY, def.StartZ, def.StartYaw, legacy ? "1053 PopRange 9163577 (INFERRED)" : "first PopRange of the battle territory (INFERRED)",
            groups.Select((w, i) => new StoryBattleWave(i + 1, i == 0 ? "battle-start" : "previous-wave-defeated", w, "改編")).ToArray(),
            list, groups.Count > 0 ? groups[^1] : [], def.QuestBattleId==60 ? "defeat the guards and pick up the rosary" : "defeat the last wave", "改編", "player-ko; retry: talk to the prompt actor again",
            $"QuestBattle.TimeLimit {def.TimeLimitMin} (minutes INFERRED), enforced by the host", def.ScriptAllies, [], [], [], [source])
            { ProtectedAllyLevelRow=def.ProtectedAllyLevelRow };
    }

    /// <summary>Waves without a battle file: numbered waves of the binding file are not kept there, so one wave of the non-boss placements and the boss last.</summary>
    private static IReadOnlyList<IReadOnlyList<string>> DefaultWaves(QuestBattleInstanceDef def)
    {
        var normal = def.Enemies.Where(e => !e.Boss).Select(e => e.Param).ToArray();
        var boss = def.Enemies.Where(e => e.Boss).Select(e => e.Param).ToArray();
        return new[] { normal, boss }.Where(w => w.Length > 0).Select(w => (IReadOnlyList<string>)w).ToArray();
    }

    /// <summary>The adapted waves of data/original-client/quest-battles/&lt;id&gt;.json (QuestBattleDef.Load), as param lists.</summary>
    public static IReadOnlyList<IReadOnlyList<string>>? FileWaves(string questBattleDir, int questBattleId)
    {
        var path = Path.Combine(questBattleDir, questBattleId + ".json");
        if (!File.Exists(path)) return null;
        return QuestBattleDef.Load(path).Waves.Select(w => (IReadOnlyList<string>)w.Select(e => e.Param).ToArray()).ToArray();
    }

    public string Describe() => $"{Rule}: {table.Count} battles ({string.Join(", ", table.Values.Select(d => $"QB{d.QuestBattleId}/{d.QuestId}"))}); tokens [{string.Join(",", tokens)}]";
}
