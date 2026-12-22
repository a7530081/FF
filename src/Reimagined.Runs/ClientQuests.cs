using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>Opt-in selection for automatic field pulls. Null keeps the ordinary
/// selection policy. An empty set must not fall through to a random field target.</summary>
public static class QuestRoam
{
    public static IReadOnlySet<int>? Wanted(QuestCatalog? catalog, ClientQuestLog? log, bool enabled)
    {
        if (!enabled) return null;
        var result = new HashSet<int>();
        if (catalog is null || log is null) return result;
        foreach (var (id, progress) in log.Active)
        {
            if (catalog.Find(id)?.Step(progress.Seq) is not { } step) continue;
            foreach (var kill in step.Kills)
                if (!kill.IsEventEnemy && kill.BNpcNameId > 0 && !string.IsNullOrEmpty(kill.Counter) &&
                    progress.Counters.GetValueOrDefault(kill.Counter) < kill.Qty)
                    result.Add(kill.BNpcNameId);
        }
        return result;
    }
}

// Rules-side quest log of the original-client route (docs/original-client-event-packets.md section 5, work/lane-events/PATCH.md).
// Data: data/original-client/quests/playable.json (work/lane-events/tools/build_playable.py from docs/original-client-quests.md records).
// Everything here is an engineering model: no quest was played in the client. Evidence tiers: client-sheet = TC sheet, REFERENCE = emulator
// source, implementation_choice = no source (named IC-Qxxx-n).

/// <summary>One kill target of a step (BNpcName verbatim from the TC sheet; the binding is INFERRED in the quest data).</summary>
public sealed record QuestKillDef(int BNpcNameId, string Name, int Qty, string Counter)
{
    /// <summary>E25-D K1: an event enemy (Quest listener ToDo 255, spawned by the quest at a TC Level row of Type 9). It has no ToDo counter
    /// (Counter is ""), one member per distinct Level row (Qty 1), and it is credited by that Level row only (never by a field kill of the same
    /// BNpcName). 0 = an ordinary counted kill.</summary>
    public int EventLevelRow { get; init; }
    public bool IsEventEnemy => EventLevelRow != 0;
    public QuestEnemyPlacement? Placement { get; init; }
}

/// <summary>One sequence of a quest (0 accept, N, 255 report).</summary>
public sealed record QuestStepDef(int Seq, string Type, IReadOnlyList<int> TargetNpcs, IReadOnlyList<QuestKillDef> Kills)
{
    /// <summary>E24: EObj targets of an interact-eobj / wait-at-location / investigate / enter-area step (playable.json "targetEobj", optional;
    /// EObj base ids from the class quest records, client-sheet ToDo Level rows).</summary>
    public IReadOnlyList<int> TargetEobjs { get; init; } = [];
    internal MsqBatchStage? BatchHunt { get; init; }
    internal IReadOnlyList<MsqWildTarget>? WildTargets { get; init; }
    public IReadOnlySet<(int Base, int LevelRow)> TargetEobjPlacements { get; init; } = new HashSet<(int, int)>();

    /// <summary>E25-B: the step's ToDo quantity (largest Quest-sheet ToDo qty of the step; 0/1 = one objective) and the UI8 counter of that ToDo.
    /// A talk / emote / interact step with Qty &gt; 1 needs that many distinct targets (client-sheet quantities; distinctness IC-QSTEP-1).</summary>
    public int Qty { get; init; }
    public string? TodoCounter { get; init; }
    /// <summary>E25-B: use-emote step emote ids (records emoteIds, client-lua-static), use-action-at-location action ids, quest-battle id.</summary>
    public IReadOnlyList<int> EmoteIds { get; init; } = [];
    public IReadOnlyList<int> ActionIds { get; init; } = [];
    // Null keeps legacy instance-entry definitions. Zero denotes a result outside the dungeon.
    public int ArrivalTerritory { get; init; }
    public int? DutyClearCfcId { get; init; }
    public int QuestBattleId { get; init; }
    public int ReportTradeNpc { get; init; }
}

public sealed record QuestEnemyPlacement(int TerritoryId, int BNpcBaseId, double X, double Y, double Z, double Yaw);

public sealed record QuestRewardItemDef(int ItemId, int Count)
{
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool Hq { get; init; }
}

public sealed record QuestRewardDef(long Gil, int ExpFactor, IReadOnlyList<QuestRewardItemDef> Items, IReadOnlyList<QuestRewardItemDef> OptionalItems);

public sealed record QuestDef(int Id, string Name, int Level, string CategoryName, int StartClassJobId, IReadOnlyList<int> Previous, string PreviousJoin,
    int IssuerNpc, int ReceiverNpc, IReadOnlyList<QuestStepDef> Steps, QuestRewardDef Rewards)
{
    /// <summary>Quest.ClassJobUnlock (requirements.classJobUnlock; client-sheet): the class a guild-join quest admits, 0 when none.</summary>
    public int ClassJobUnlock { get; init; }

    /// <summary>E24 playable.json capabilities (cutscene, attune, eobj-interact, emote, quest-battle, hand-over, guild-join, scene-zone-move).</summary>
    public IReadOnlyList<string> Capabilities { get; init; } = [];
    // The original E25-D extract collapses four members to a single row. Only the corrected trials carry this route.
    public bool IsTrial { get; init; }
    internal bool CompiledRoute { get; init; }
    internal bool BatchRoute { get; init; }
    internal int BatchItemFrom { get; init; }
    internal int BatchCarryUntil { get; init; }
    internal MsqBatchStage? BatchPicker { get; init; }
    internal IReadOnlyDictionary<int,MsqDeliveryBalance>? BatchDeliveries { get; init; }
    internal bool HwJobRoute { get; init; }
    // The legacy replay is separate from the opt-in field route and its duty registration.
    internal bool OfflineLeviathan { get; init; }
    internal bool LeviathanHasDuty { get; init; }
    internal bool OfflineMoogle { get; init; }
    internal bool MoogleStopAtDuty { get; init; }
    internal bool MoogleHasDuty { get; init; }
    public bool ShipParts { get; init; }
    public bool SearchTrial => IsTrial && Id is 66054 or 66345 or 66346 or 66463;
    public bool VineyardTrial => IsTrial && Id is 66384 or 66386;
    public bool EggTrial => IsTrial && Id==69401;
    public readonly record struct BaitRoute(int Seq,int Site,int Placement,int Item,int Wait,int WaitPlacement,
        int Enemy,int Name,int Territory,int Base);
    public BaitRoute? Bait => !IsTrial ? null : Id switch
    {
        66348 => new(1,2002035,4291559,2000636,2002639,4334884,4292674,1976,137,1887),
        66357 => new(1,2002044,4293183,2000643,2002045,4293184,4293187,1977,146,1889),
        66358 => new(2,2002046,4293189,2000645,2002576,4330140,4293190,1978,146,1890),
        _ => null
    };

    /// <summary>E25-B: ContentFinderCondition ids of the quest's instance-entry duties and its QuestBattle ids (records "instances" / "questBattles").</summary>
    public IReadOnlyList<int> InstanceCfcIds { get; init; } = [];
    public IReadOnlyList<int> QuestBattleIds { get; init; } = [];

    /// <summary>E26-opening: TerritoryType of the issuer / receiver ENpc placement (playable.json issuer.territoryId / receiver.territoryId, the
    /// client-sheet Level rows); 0 when the record has none. Read by the opening -> city move (OpeningRules.ExitCity) only.</summary>
    public int IssuerTerritory { get; init; }
    public int ReceiverTerritory { get; init; }

    /// <summary>E27-handover: the quest's row of data/original-client/quests/trade-multi.json (null for every quest without one). Read by
    /// QuestRules only while TradeMulti.On (OF_QUEST_TRADE_MULTI=1 and OF_QUEST_ALLOW_HANDOVER=1).</summary>
    public TradeRow? Trade { get; init; }

    /// <summary>E28 quest-var-sync: the quest's row of data/original-client/quests/quest-vars.json (null without one). Read only while
    /// QuestVars.On (OF_QUEST_VARS=1).</summary>
    public QvQuest? Vars { get; init; }

    public QuestStepDef? Step(int seq) => Steps.FirstOrDefault(s => s.Seq == seq);

    /// <summary>The sequence after <paramref name="seq"/> in the sheet order (255 last); null at the end.</summary>
    public int? NextSeq(int seq)
    {
        var i = Steps.ToList().FindIndex(s => s.Seq == seq);
        return i >= 0 && i + 1 < Steps.Count ? Steps[i + 1].Seq : null;
    }
}

public sealed partial class QuestCatalog
{
    private readonly Dictionary<int, QuestDef> quests;
    private readonly Dictionary<int, HashSet<int>> aliases;
    public IReadOnlyDictionary<int, QuestDef> Quests => quests;
    /// <summary>E21 original quest EXP (null without quest-exp.json: the IC-QEXP-1 fallback applies).</summary>
    public QuestExpTable? QuestExp { get; private set; }
    /// <summary>Sibling variants satisfy each other's prerequisites (implementation_choice IC-QUEST-ALIAS: same name and issuer, one is the start-class variant).</summary>
    public IReadOnlyDictionary<int, HashSet<int>> Aliases => aliases;
    /// <summary>ClassJob ids by abbreviation (standard numbering; THM 7 is sheet-checked in E1, the rest INFERRED for TC).</summary>
    public static IReadOnlyDictionary<string, int> ClassJobIds => ActiveClassIds();
    internal static bool DohEnabled => Environment.GetEnvironmentVariable("OF_DOH") == "1";
    internal static readonly (string Abbr, int Id, string Name)[] DohClasses =
    [
        ("CRP", 8, "木工師"), ("BSM", 9, "鍛造師"), ("ARM", 10, "甲冑師"), ("GSM", 11, "金工師"),
        ("LTW", 12, "皮革師"), ("WVR", 13, "裁縫師"), ("ALC", 14, "鍊金術師"), ("CUL", 15, "烹調師"),
        ("MIN", 16, "採掘師"), ("BTN", 17, "園藝師"), ("FSH", 18, "漁師")
    ];
    private static readonly IReadOnlyDictionary<string, int> CombatClassIds = new Dictionary<string, int>
    { ["GLA"] = 1, ["PGL"] = 2, ["MRD"] = 3, ["LNC"] = 4, ["ARC"] = 5, ["CNJ"] = 6, ["THM"] = 7, ["PLD"] = 19, ["MNK"] = 20, ["WAR"] = 21, ["DRG"] = 22,
      ["BRD"] = 23, ["WHM"] = 24, ["BLM"] = 25, ["ACN"] = 26, ["SMN"] = 27, ["SCH"] = 28, ["ROG"] = 29, ["NIN"] = 30 };
    private static readonly IReadOnlyDictionary<string, int> AllClassIds = CombatClassIds
        .Concat(DohClasses.Select(c => KeyValuePair.Create(c.Abbr, c.Id))).ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal);
    /// <summary>The 12 counter names of the six variable bytes, low nibble first (REFERENCE Sapphire Common.h QuestData.b).</summary>
    public static readonly string[] CounterNames = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"];

    public QuestCatalog(IEnumerable<QuestDef> defs, IDictionary<int, HashSet<int>> aliasMap)
    {
        quests = defs.ToDictionary(q => q.Id);
        aliases = new Dictionary<int, HashSet<int>>(aliasMap);
    }

    public QuestDef? Find(int id) => quests.GetValueOrDefault(id);

    // Isolated replays extend a loaded catalog without losing its companion tables.
    public QuestCatalog WithIsolatedTrial(QuestDef trial, QuestExpTable? expansionExp = null) =>
        WithIsolatedTrials([trial], expansionExp);

    internal QuestCatalog WithIsolatedTrials(IReadOnlyList<QuestDef> trials, QuestExpTable? expansionExp = null)
    {
        var ids = new HashSet<int>();
        if (trials.Count == 0 || trials.Any(q => !q.IsTrial || quests.ContainsKey(q.Id) || !ids.Add(q.Id)))
            throw new ArgumentException("Expected distinct new trial definitions", nameof(trials));
        return new QuestCatalog(quests.Values.Concat(trials),
            aliases.ToDictionary(pair => pair.Key, pair => pair.Value.ToHashSet()))
            { Battles = this.Battles, QuestExp = expansionExp ?? this.QuestExp };
    }

    /// <summary>E24: the capabilities the original-client front serves (= work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES; hand-over
    /// additionally needs OF_QUEST_ALLOW_HANDOVER=1 on the front). A quest with another capability is listed but never offered.</summary>
    public static readonly IReadOnlySet<string> FrontServedCapabilities = new HashSet<string>(StringComparer.Ordinal) { "guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-var-sync", "quest-battle", "event-abort-cleanup" };

    /// <summary>E28: a listed capability is served only while its switch is on (quest-var-sync: OF_QUEST_VARS=1; quest-battle: OF_QB_PROMPT=1 with
    /// OF_QUEST_BATTLE=instance and OF_DUTY=1, <see cref="QuestBattlePrompt.On"/>); the front applies the same rule (event_flow.served_capabilities).
    /// E28 build-3: event-abort-cleanup only while OF_EVENT_ABORT is on (<see cref="EventAbort.On"/>; no quest definition carries it).
    /// Every other listed capability is served as before.</summary>
    public static bool Served(string capability) => FrontServedCapabilities.Contains(capability) && (capability != QuestVars.Capability || QuestVars.On)
        && (capability != QuestBattlePrompt.Capability || QuestBattlePrompt.On) && (capability != EventAbort.Capability || EventAbort.On);

    /// <summary>E28 qb-entry-ct9003: the instance battles of instance-bindings.json (next to playable.json; empty when absent or for a catalog built in code).</summary>
    public QuestBattlePrompt.BattleTable Battles { get; set; } = QuestBattlePrompt.BattleTable.Empty;

    /// <summary>E28: <see cref="Served(string)"/> for one quest: quest-battle is served per quest only, when its battle passes
    /// <see cref="QuestBattlePrompt.BattleTable.Served"/> (front: event_flow.unsupported_capabilities).</summary>
    public bool ServedFor(QuestDef q, string capability) =>
        q.Id==66897 && !q.OfflineLeviathan && !q.BatchRoute && capability=="instance-duty" ? QuestRules.LeviathanDutyReady(q) :
        q.Id==66726 && !q.OfflineMoogle && capability=="instance-duty" ? QuestRules.MoogleDutyReady(q) :
        q.Id==66726 && !q.OfflineMoogle && capability is "eobj-interact" or "escort" ? QuestRules.MoogleShape(q) :
        q.Id is 67121 or 67128 && q.Capabilities.Contains(capability) ? ExpansionField.Ready(q) :
        q.Id==67129 && capability=="emote" || q.Id==67122 && capability=="hand-over" ? ExpansionInteractions.Ready(q) :
        capability is "quest-battle" or "eobj-interact" && q.Id==70057 ? QuestRules.ArchonShape(q) && Battles.Served(q.Id) :
        capability is "instance-duty" or "eobj-interact" && q.Id==69421 && q.IsTrial ? QuestRules.ThunderReady(q) :
        capability=="eobj-interact" && q.Id is >=65957 and <=65960 && q.IsTrial ? QuestRules.ForkReady(q) :
        capability=="eobj-interact" && q.Id==65962 && q.IsTrial ? QuestRules.BanquetReady(q) :
        capability=="eobj-interact" && q.Id==65956 && q.IsTrial ? QuestRules.Search65956Ready(q) :
        capability=="eobj-interact" && q.Id==65965 ? QuestRules.OathReady(q) :
        capability=="eobj-interact" && q.Id==65901 ? QuestRules.CrateReady(q) :
        capability=="instance-duty" && q.Id==65899 ? QuestRules.PillarsReady(q) :
        capability is "eobj-interact" or "instance-duty" && q is {Id:65879,IsTrial:true} ?
            Battles.Served(q.Id) && q.Step(2) is {Type:"quest-battle",QuestBattleId:45} wait &&
            wait.TargetEobjPlacements.SetEquals([(2001592,4092602)]) &&
            q.Step(4) is {Type:"instance-entry",DutyClearCfcId:56} && q.InstanceCfcIds.SequenceEqual([56]) :
        capability=="eobj-interact" && q is {Id:66047,IsTrial:true} ? QuestRules.SpeechReady(q) :
        capability=="eobj-interact" && q is {Id:66158,IsTrial:true} ? LeafletReady(q) :
        capability=="eobj-interact" && q is {Id:66156,IsTrial:true} ? BurialReady(q) :
        capability=="instance-duty" && q is {Id:65620,IsTrial:true} ? QuestRules.IceReady(q) :
        capability=="instance-duty" && q.Id==65905 && q.IsTrial ? QuestRules.RiftReady(q) :
        capability=="instance-duty" && q.Id==65902 && q.IsTrial ? QuestRules.TowerReady(q) :
        capability=="instance-duty" && q is {Id:65611,IsTrial:true} ? QuestRules.SnowReady(q) :
        capability=="instance-duty" && q is {Id:65781 or 66213 or 66196,IsTrial:true}
            ? Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
              (q.Id==66196
                  ? q.Step(3) is {Type:"instance-entry",DutyClearCfcId:3} && q.InstanceCfcIds.SequenceEqual([3])
                  : q.Id==66213
                  ? q.Step(2) is {Type:"instance-entry",DutyClearCfcId:2} && q.InstanceCfcIds.SequenceEqual([2])
                  : q.Step(4) is {Type:"instance-entry",DutyClearCfcId:4} && q.InstanceCfcIds.SequenceEqual([4]))
            : Served(capability) && (capability != QuestBattlePrompt.Capability || Battles.Served(q.Id));

    internal static bool LeafletReady(QuestDef q) =>
        QuestVars.On && QuestVars.SeedOn && TradeMulti.On && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        q.Previous.SequenceEqual([66157]) && q.IssuerNpc==1003929 && q.ReceiverNpc==1003929 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1003977]} &&
        q.Step(2) is {Type:"interact-eobj"} paper && paper.TargetEobjPlacements.SetEquals([(2001410,3975264)]) &&
        q.Step(3) is {Type:"deliver-item",TargetNpcs:[1003977]} && q.Step(4) is {Type:"deliver-item",TargetNpcs:[1004323]} &&
        q.Step(5) is {Type:"talk",TargetNpcs:[1003978]} &&
        q.Vars?.At(3)?.Items is [{EventItemId:2000390,Var:"UI8BH",Seed:1}] &&
        q.Vars?.At(4)?.Items is [{EventItemId:2000390,Var:"UI8BH",Seed:1}];

    internal static bool BurialReady(QuestDef q) =>
        QuestVars.On && QuestVars.SeedOn && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        q.Previous.SequenceEqual([66155]) && q.IssuerNpc==1003929 && q.ReceiverNpc==1003929 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1005136]} &&
        q.Step(2) is {Type:"interact-eobj"} place && place.TargetEobjPlacements.SetEquals([(2001657,4101645)]) &&
        q.Step(3) is {Type:"interact-eobj"} bury && bury.TargetEobjPlacements.SetEquals([(2001658,4101646)]) &&
        q.Step(4) is {Type:"talk",TargetNpcs:[1005136]} && q.Step(5) is {Type:"talk",TargetNpcs:[1003969]} &&
        q.Vars?.At(2)?.Items is [{EventItemId:2000517,Var:"UI8BH",Seed:1}] &&
        q.Vars?.At(3)?.Items is [{EventItemId:2000517,Var:"UI8BH",Seed:0}];

    /// <summary>E24 (IC-QGEN-1): a quest a new player can actually finish on this route: listed, every capability served by the front, and its
    /// previous quests (join all/any, aliases count) reachable the same way. Used by the interim skill-lock rule, so listing a quest whose chain
    /// is still blocked never locks its skills.</summary>
    public bool Reachable(int id) => Reachable(id, new Dictionary<int, bool>());

    private bool Reachable(int id, Dictionary<int, bool> memo)
    {
        if (memo.TryGetValue(id, out var known)) return known;
        memo[id] = false;   // cycle guard
        if (!quests.TryGetValue(id, out var q) || q.Capabilities.Any(c => !ServedFor(q, c))) return false;
        bool Prev(int p) => Reachable(p, memo) || (aliases.TryGetValue(p, out var al) && al.Any(a => Reachable(a, memo)));
        var ok = q.Previous.Count == 0 || (q.PreviousJoin == "any" ? q.Previous.Any(Prev) : q.Previous.All(Prev));
        memo[id] = ok;
        return ok;
    }

    // Only a single receiver with a structural trade -> confirmed return -> reward plan.
    private static int ReportTradeNpc(int questId, JsonElement step, List<int> targets)
    {
        if (targets.Count != 1 || step.GetProperty("type").GetString() != "report" ||
            !step.TryGetProperty("interactions",out var rows) || rows.ValueKind != JsonValueKind.Array) return 0;
        static int? Number(JsonElement obj, string key) => obj.ValueKind == JsonValueKind.Object &&
            obj.TryGetProperty(key, out var value) && value.ValueKind == JsonValueKind.Number &&
            value.TryGetInt32(out var n) ? n : null;
        var matches = rows.EnumerateArray().Where(r => Number(r,"actorId") == targets[0]).ToArray();
        if (matches.Length != 1) return 0;
        var row = matches[0];
        // First Contact: the item exchange precedes a separate dialogue and reward.
        // Keep the original single-scene definition (no trial) unchanged.
        if (questId==66251)
            return targets[0]==1000580 && Number(row,"headScene")==7 &&
                row.TryGetProperty("handsOverItems",out var hands) && hands.ValueKind==JsonValueKind.True &&
                row.TryGetProperty("tradeItems",out var pair) && pair.ValueKind==JsonValueKind.Array &&
                pair.GetArrayLength()==2 && Number(pair[0],"eventItemId")==2000573 && Number(pair[1],"eventItemId")==2000574 &&
                Number(pair[0],"count")==1 && Number(pair[1],"count")==1 &&
                row.TryGetProperty("playPlan",out var scenes) && scenes.ValueKind==JsonValueKind.Array && scenes.GetArrayLength()==3 &&
                Number(scenes[0],"scene")==7 && Number(scenes[1],"playAfter")==7 && Number(scenes[1],"scene")==8 &&
                Number(scenes[2],"playAfter")==8 && Number(scenes[2],"scene")==9 &&
                scenes[1].TryGetProperty("when",out var gate) && Number(gate,"returnIndex")==0 && Number(gate,"value")==1 &&
                gate.TryGetProperty("op",out var compare) && compare.GetString()=="==" ? targets[0] : 0;
        // The extracted reports omit the trade before their sole reward scene.
        if (questId==65982 && Number(step,"seq")==255 && targets[0]==1000100 && Number(row,"headScene")==100)
            return targets[0]; // Scene 1 trades ITEM0 x1.
        if (questId==65916 && Number(step,"seq")==255 && targets[0]==1000741 && Number(row,"headScene")==96)
            return targets[0]; // Scene 3 trades ITEM2 before the sole reward scene.
        if (questId==65915 && Number(step,"seq")==255 && targets[0]==1000748 && Number(row,"headScene")==94)
            return targets[0];
        if (!row.TryGetProperty("handsOverItems",out var trade) || trade.ValueKind != JsonValueKind.True ||
            !row.TryGetProperty("confidence",out var source) || source.ValueKind != JsonValueKind.String ||
            !row.TryGetProperty("playPlan",out var plan) || plan.ValueKind != JsonValueKind.Array || plan.GetArrayLength()!=(questId==66054?3:2) ||
            Number(plan[0],"scene") is not int first || Number(plan[1],"scene") is not int second || first == second ||
            !plan[1].TryGetProperty("when",out var condition) || condition.ValueKind != JsonValueKind.Object) return 0;
        if (questId==69412 && (targets[0]!=1006530 || Number(step,"seq")!=255 ||
            first!=4 || second!=5 || Number(row,"headScene")!=4 ||
            !row.TryGetProperty("tradeItems",out var planItems) || planItems.ValueKind!=JsonValueKind.Array ||
            planItems.GetArrayLength()!=1 || Number(planItems[0],"eventItemId")!=2002997 ||
            (planItems[0].TryGetProperty("count",out _) && Number(planItems[0],"count")!=1))) return 0;
        if (questId==65610 && (targets[0]!=1006444 || first!=21 || second!=22 ||
            !row.TryGetProperty("tradeItems",out var parchment) || parchment.ValueKind!=JsonValueKind.Array ||
            parchment.GetArrayLength()!=1 || Number(parchment[0],"eventItemId")!=2001470 || Number(parchment[0],"count")!=1))
            return 0;
        if (questId==66054 && (targets[0]!=1006355 || first!=5 || second!=6 ||
            Number(plan[2],"scene")!=7 || Number(plan[2],"playAfter")!=6 ||
            !plan[2].TryGetProperty("when",out var reward) || Number(reward,"returnIndex")!=0 ||
            Number(reward,"value")!=1 || !reward.TryGetProperty("op",out var eq) || eq.GetString()!="==")) return 0;
        // The missing-MSQ extract labels 66280 as inferred. Restrict this exception to
        // the single letter and the specific trade -> reward scenes.
        if (source.GetString()!="structure" &&
            !(questId==66280 && source.GetString()=="e27-inferred" && Number(step,"seq")==255 &&
              targets[0]==1000168 && first==7 && second==8 &&
              row.TryGetProperty("tradeItems",out var items) && items.ValueKind==JsonValueKind.Array &&
              items.GetArrayLength()==1 && Number(items[0],"eventItemId")==2000596 && Number(items[0],"count")==1))
            return 0;
        return Number(plan[1],"playAfter") == first && Number(condition,"returnIndex") == 0 &&
            condition.TryGetProperty("op",out var op) && op.ValueKind == JsonValueKind.String && op.GetString()=="==" &&
            Number(condition,"value") == 1 ? targets[0] : 0;
    }

    private static QuestEnemyPlacement? ParsePlacement(JsonElement kill, int row)
    {
        if (row == 0 || !kill.TryGetProperty("eventEnemy", out var ev) || !ev.TryGetProperty("placement", out var p) || p.ValueKind != JsonValueKind.Object) return null;
        if (!p.TryGetProperty("levelId", out var id) || id.ValueKind != JsonValueKind.Number || !id.TryGetInt32(out var level) || level != row || !p.TryGetProperty("levelType", out var t) || t.ValueKind != JsonValueKind.Number || !t.TryGetInt32(out var kind) || kind != 9) return null;
        if (!p.TryGetProperty("position", out var pos) || pos.ValueKind != JsonValueKind.Array || pos.GetArrayLength() != 3) return null;
        if (pos.EnumerateArray().Any(x => x.ValueKind != JsonValueKind.Number)) return null;
        var xyz = pos.EnumerateArray().Select(x => x.GetDouble()).ToArray();
        if (!p.TryGetProperty("territoryId", out var terr) || terr.ValueKind != JsonValueKind.Number || !terr.TryGetInt32(out var territory)) return null;
        var bnpc = kill.TryGetProperty("bnpcBaseId", out var b) && b.ValueKind == JsonValueKind.Number ? b.GetInt32() : 0;
        var yaw = p.TryGetProperty("yaw", out var y) && y.ValueKind == JsonValueKind.Number ? y.GetDouble() : 0;
        if (territory <= 0 || bnpc <= 0 || xyz.Any(x => !double.IsFinite(x)) || !double.IsFinite(yaw)) return null;
        return new(territory, bnpc, xyz[0], xyz[1], xyz[2], yaw);
    }

    private static int NpcTerritory(JsonElement npc) =>
        npc.ValueKind == JsonValueKind.Object && npc.TryGetProperty("territoryId", out var t) && t.ValueKind == JsonValueKind.Number && t.TryGetInt32(out var id) ? id : 0;

    public static QuestCatalog Load(string playableJsonPath) => LoadCore(playableJsonPath, null);

    // Offline review only. Host registration, admission and capabilities stay untouched.
    public static QuestCatalog LoadStationReview(string path, Action<int,string> rejected, bool enabled=false)
    {
        if(!enabled)return Load(path);
        ArgumentNullException.ThrowIfNull(rejected);
        return LoadCore(path,rejected);
    }

    private static string? StationIssue(JsonElement q)
    {
        foreach(var step in q.GetProperty("steps").EnumerateArray())
        foreach(var k in step.GetProperty("kills").EnumerateArray())
        {
            if(!k.TryGetProperty("bnpcNameId",out var name) || name.ValueKind!=JsonValueKind.Number ||
               !name.TryGetInt32(out int id) || id<=0)return "missing-bnpc-name";
            var counter=k.TryGetProperty("counter",out var cv) && cv.ValueKind==JsonValueKind.String?cv.GetString():null;
            if(counter is null)
            {
                if(!k.TryGetProperty("eventEnemy",out var ev) || ev.ValueKind!=JsonValueKind.Object ||
                   !ev.TryGetProperty("levelRow",out var lv) || lv.ValueKind!=JsonValueKind.Number ||
                   !lv.TryGetInt32(out int row) || row<=0)return "missing-counter-or-event-placement";
            }
            else if(!CounterNames.Contains(counter))return "unknown-counter";
            else if(!k.TryGetProperty("qty",out var qty) || qty.ValueKind!=JsonValueKind.Number ||
                    !qty.TryGetInt32(out var required) || required<=0)return "missing-kill-quantity";
        }
        return null;
    }

    // Trial JSON may live outside the project. Resolve companion tables from the original
    // catalog only, never from an old trial directory or a different checkout above it.
    public static QuestCatalog LoadTrial(string mergedPath, string originalPath) =>
        LoadCore(mergedPath, null, Path.GetFullPath(originalPath));

    private static QuestCatalog LoadCore(string playableJsonPath, Action<int,string>? rejected, string? originalPath = null, byte[]? projection = null)
    {
        using var doc = JsonDocument.Parse(projection ?? File.ReadAllBytes(playableJsonPath));
        var root = doc.RootElement;
        var defs = new List<QuestDef>();
        bool multiTalk = Environment.GetEnvironmentVariable("OF_TALK_COUNTER_MAX") == "1";
        var dataDir = Path.GetDirectoryName(originalPath ?? playableJsonPath) ?? ".";
        var trades = TradeTable.Load(originalPath is null ? TradeTable.Discover(playableJsonPath) : Path.Combine(dataDir, TradeTable.FileName));   // E27-handover (missing file = empty: no quest gets a row)
        var qvars = QuestVarTable.Load(originalPath is null ? QuestVarTable.Discover(playableJsonPath) : Path.Combine(dataDir, QuestVarTable.FileName));   // E28 quest-var-sync (missing file = empty)
        foreach (var q in root.GetProperty("quests").EnumerateArray())
        {
            if(rejected!=null && StationIssue(q) is { } issue)
            {
                rejected(q.GetProperty("questId").GetInt32(),issue);
                continue;
            }
            var req = q.GetProperty("requirements");
            var steps = new List<QuestStepDef>();
            foreach (var s in q.GetProperty("steps").EnumerateArray())
            {
                var targets = s.GetProperty("targetEnpc").EnumerateArray().Select(t => t.GetProperty("enpcBaseId").GetInt32()).ToList();
                var kills = new List<QuestKillDef>();
                foreach (var k in s.GetProperty("kills").EnumerateArray())
                {
                    var counter = k.TryGetProperty("counter", out var cv) && cv.ValueKind == JsonValueKind.String ? cv.GetString() : null;
                    // E25-D K1: an event enemy has no counter but its own Level row (playable.json kills[].eventEnemy.levelRow); the same row listed
                    // twice (several Quest listener rows for one spawn) is one member. A kill with neither stays a data error.
                    var row = counter is null && k.TryGetProperty("eventEnemy", out var ev) && ev.ValueKind == JsonValueKind.Object
                        && ev.TryGetProperty("levelRow", out var lr) && lr.ValueKind == JsonValueKind.Number ? lr.GetInt32() : 0;
                    if (counter is null && row == 0) throw new InvalidDataException("kill without counter");
                    if (row != 0 && kills.Any(x => x.EventLevelRow == row)) continue;
                    kills.Add(new QuestKillDef(k.GetProperty("bnpcNameId").GetInt32(), k.GetProperty("name").GetString() ?? "", row != 0 ? 1 : k.GetProperty("qty").GetInt32(), counter ?? "")
                        { EventLevelRow = row, Placement = ParsePlacement(k, row) });
                }
                foreach (var k in kills)
                    if (!k.IsEventEnemy && Array.IndexOf(CounterNames, k.Counter) < 0) throw new InvalidDataException($"quest {q.GetProperty("questId").GetInt32()}: unmapped counter {k.Counter}");
                var eobjs = s.TryGetProperty("targetEobj", out var te) && te.ValueKind == JsonValueKind.Array
                    ? te.EnumerateArray().Select(t => t.ValueKind == JsonValueKind.Number ? t.GetInt32() : (t.TryGetProperty("eobjId", out var ei) ? ei : t.GetProperty("eobjBaseId")).GetInt32()).ToList() : [];
                var placements = new HashSet<(int, int)>();
                if (te.ValueKind == JsonValueKind.Array)
                    foreach (var target in te.EnumerateArray())
                        if (target.ValueKind == JsonValueKind.Object && target.TryGetProperty("levelRow", out var row)
                            && row.ValueKind == JsonValueKind.Number && row.TryGetInt32(out int placement) && placement > 0)
                        {
                            var baseId = target.TryGetProperty("eobjId", out var id) ? id : target.GetProperty("eobjBaseId");
                            placements.Add((baseId.GetInt32(), placement));
                        }
                // E25-B: ToDo quantity / counter, emote and action ids, quest battle (all optional keys; older lists simply lack them)
                var qty = 0; string? todoCounter = null;
                if (s.TryGetProperty("todos", out var tds) && tds.ValueKind == JsonValueKind.Array)
                    foreach (var t in tds.EnumerateArray())
                    {
                        var tq = t.TryGetProperty("qty", out var tqv) && tqv.ValueKind == JsonValueKind.Number ? tqv.GetInt32() : 0;
                        var tc = t.TryGetProperty("counter", out var tcv) && tcv.ValueKind == JsonValueKind.String ? tcv.GetString() : null;
                        if (multiTalk && tq == 0 && tds.GetArrayLength() == 1 && s.GetProperty("type").GetString() == "talk"
                            && t.TryGetProperty("counterMax", out var max) && max.ValueKind == JsonValueKind.Number
                            && max.TryGetInt32(out int distinct) && distinct is > 1 and <= 15 && distinct <= targets.Distinct().Count())
                            tq = distinct;
                        if (tq > qty && tc is not null && Array.IndexOf(CounterNames, tc) >= 0) { qty = tq; todoCounter = tc; }
                    }
                int[] Ints(string n) => s.TryGetProperty(n, out var a) && a.ValueKind == JsonValueKind.Array ? a.EnumerateArray().Where(x => x.ValueKind == JsonValueKind.Number).Select(x => x.GetInt32()).ToArray() : [];
                steps.Add(new QuestStepDef(s.GetProperty("seq").GetInt32(), s.GetProperty("type").GetString() ?? "", targets, kills)
                {
                    ReportTradeNpc = ReportTradeNpc(q.GetProperty("questId").GetInt32(),s,targets),
                    TargetEobjs = eobjs.Distinct().ToArray(), TargetEobjPlacements = placements, Qty = Math.Min(qty, 15), TodoCounter = todoCounter, EmoteIds = Ints("emoteIds"), ActionIds = Ints("actionIds"),
                    ArrivalTerritory = s.TryGetProperty("arrivalTerritory", out var arrival) ? arrival.GetInt32() : 0,
                    DutyClearCfcId = s.TryGetProperty("dutyClearCfcId", out var dutyResult) ? dutyResult.GetInt32() : null,
                    QuestBattleId = s.TryGetProperty("questBattleId", out var qbv) && qbv.ValueKind == JsonValueKind.Number ? qbv.GetInt32() : 0
                });
            }
            int[] QInts(string n, string k) => q.TryGetProperty(n, out var a) && a.ValueKind == JsonValueKind.Array
                ? a.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.Number ? x.GetInt32() : x.TryGetProperty(k, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetInt32() : 0).Where(x => x > 0).ToArray() : [];
            var rw = q.GetProperty("rewards");
            var hwReward = q.GetProperty("questId").GetInt32() is 67117 or 67118 &&
                q.TryGetProperty("trial",out var hwTrial) && hwTrial.ValueKind==JsonValueKind.Object;
            QuestRewardItemDef[] Items(string n) => rw.GetProperty(n).EnumerateArray().Select(i =>
                new QuestRewardItemDef(i.GetProperty("itemId").GetInt32(), i.GetProperty("count").GetInt32())
                { Hq = hwReward && i.TryGetProperty("hq",out var hq) && hq.ValueKind==JsonValueKind.True }).ToArray();
            defs.Add(new QuestDef(q.GetProperty("questId").GetInt32(), q.GetProperty("name").GetString() ?? "", q.GetProperty("level").GetInt32(),
                req.GetProperty("categoryName").GetString() ?? "", req.TryGetProperty("startClassJobId", out var sc) && sc.ValueKind == JsonValueKind.Number ? sc.GetInt32() : 0,
                req.GetProperty("previous").EnumerateArray().Select(p => p.GetInt32()).ToArray(), req.GetProperty("previousJoin").GetString() ?? "all",
                q.GetProperty("issuer").GetProperty("enpcBaseId").GetInt32(), q.GetProperty("receiver").GetProperty("enpcBaseId").GetInt32(), steps,
                new QuestRewardDef(rw.GetProperty("gil").GetInt64(), rw.GetProperty("expFactor").GetInt32(), Items("items"), Items("optionalItems")))
            {
                ClassJobUnlock = req.TryGetProperty("classJobUnlock", out var cu) && cu.ValueKind == JsonValueKind.Number ? cu.GetInt32() : 0,
                IsTrial = q.TryGetProperty("trial",out var pilot) && pilot.ValueKind==JsonValueKind.Object,
                LeviathanHasDuty = q.GetProperty("questId").GetInt32()==66897 && QuestRules.LeviathanMetadata(q,pilot),
                MoogleStopAtDuty = q.GetProperty("questId").GetInt32()==66726 && QuestRules.MoogleMetadata(q,pilot),
                MoogleHasDuty = q.GetProperty("questId").GetInt32()==66726 && QuestRules.MoogleDutyMetadata(q,pilot),
                ShipParts = ShipPartsRoute.Read(q,steps),
                Capabilities = q.TryGetProperty("capabilities", out var cp) && cp.ValueKind == JsonValueKind.Array ? cp.EnumerateArray().Select(x => x.GetString() ?? "").ToArray() : [],
                InstanceCfcIds = QInts("instances", "cfcId"), QuestBattleIds = QInts("questBattles", "questBattleId"),
                IssuerTerritory = NpcTerritory(q.GetProperty("issuer")), ReceiverTerritory = NpcTerritory(q.GetProperty("receiver")),
                Trade = trades.Find(q.GetProperty("questId").GetInt32()),
                Vars = qvars.Find(q.GetProperty("questId").GetInt32())
            });
        }
        var alias = new Dictionary<int, HashSet<int>>();
        if (root.TryGetProperty("aliases", out var a))
            foreach (var p in a.EnumerateObject()) alias[int.Parse(p.Name)] = p.Value.EnumerateArray().Select(x => x.GetInt32()).ToHashSet();
        bool limsaTools=StationTurnIn.LimsaTools;
        var cat = new QuestCatalog(defs.Select(q=>StationTurnIn.Project66004(q,limsaTools)), alias) { Battles = QuestBattlePrompt.BattleTable.Load(QuestBattlePrompt.Discover(originalPath ?? playableJsonPath)) };   // E28 qb-entry-ct9003
        var expPath = Path.Combine(dataDir, "quest-exp.json");
        if (File.Exists(expPath))
        {
            using var ed = JsonDocument.Parse(File.ReadAllBytes(expPath));
            int[] Arr(string n) => ed.RootElement.GetProperty(n).EnumerateArray().Select(x => x.GetInt32()).ToArray();
            cat.QuestExp = new QuestExpTable(Arr("expToNext"), Arr("scaledQuestXp"), Arr("questExpModifier"));
        }
        return cat;
    }
}

/// <summary>E21 rule original-front-quest-exp-v1 (data/original-client/quests/quest-exp.json, TC ParamGrow columns 0/6/14, T1; formula shape
/// community datamining, INFERRED): original EXP = floor(ExpFactor x ScaledQuestXP(Lq) x QuestExpModifier(Lq) / 100), paid in the rules' career
/// units as the same share of the player's level: round(original x CareerToNext(Lp) / ExpToNext(Lp)).</summary>
public sealed record QuestExpTable(int[] ExpToNext, int[] ScaledQuestXp, int[] QuestExpModifier)
{
    public long Original(int expFactor, int questLevel)
    {
        var i = Math.Clamp(questLevel, 1, ScaledQuestXp.Length) - 1;
        return (long)expFactor * ScaledQuestXp[i] * QuestExpModifier[i] / 100;
    }
    public long Career(int expFactor, int questLevel, int playerLevel, long careerToNext) =>
        (long)Math.Round(Original(expFactor, questLevel) * (double)careerToNext / ExpToNext[Math.Clamp(playerLevel, 1, ExpToNext.Length) - 1]);
}

/// <summary>An accepted quest: slot in the client's 30-entry work area, sequence and the counters by nibble name.</summary>
public sealed class QuestProgress
{
    // A saved stage from an older trial must not authorize a batch report or the reverse.
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int BatchVersion { get; set; }
    // Per-quest event items (positive IDs) or defeat counts (negative name IDs).
    // Reporting and abandonment remove the quest and its entire ledger together.
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public Dictionary<int,int>? WildCredits { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public QuestContest.Progress? Contest { get; set; }
    // Populated only by the explicitly enabled, offline 70057 collector.
    [System.Text.Json.Serialization.JsonInclude]
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    internal Guid Trial5060Attempt { get; set; }
    public int Slot { get; set; }
    public int Seq { get; set; }
    public int Flags { get; set; }
    public int AcceptJob { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public DutyReturnReceipt? PendingDutyReturn { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ExpansionDutyRegistration? ExpansionRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ChapterSoloVisit? ChapterSolo { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? IceRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int IceInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool IceReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? TowerRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int TowerInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool TowerReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? RiftRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int RiftInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool RiftArrived { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool RiftReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public string? ThunderRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int ThunderInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool ThunderArrived { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool ThunderReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore]
    internal Guid? EscortAttempt { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool MoogleRoute { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? MoogleRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int MoogleInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool MoogleReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool LeviathanRoute { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? LeviathanRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int LeviathanInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool LeviathanCleared { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool LeviathanReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore]
    internal string? TrialRegistration { get; set; }
    [System.Text.Json.Serialization.JsonIgnore]
    internal int TrialInstance { get; set; }
    public string? SnowRegistration { get; set; }
    public int SnowInstance { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool CrateDelivered { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int BanquetObjects { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool Search65956Found { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int ForkObjectRow { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool OathWitnessed { get; set; }
    // Kept across logout so only the lender for the current leg can renew the ride.
    [System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int BatchRideLeg { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool FlowersTrial { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int FlowerTrades { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public BridgeDefense? BridgeAttempt { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public HwTransfer? GatewayTransfer { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool BridgeReturned { get; set; }
    public bool CouncilConfirmed { get; set; }
    public bool SnowReturned { get; set; }
    [System.Text.Json.Serialization.JsonIgnore]
    internal Marshal101? CurrentMarshal { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool Marshal101Won { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool MarshalPrompt { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? MarshalSession { get; set; }
    // Only a running server attempt can produce a receipt. Reload permits a new attempt.
    [System.Text.Json.Serialization.JsonIgnore]
    internal Duel89? CurrentDuel { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool Duel89Won { get; set; }
    public SortedDictionary<string, int> Counters { get; set; } = new(StringComparer.Ordinal);
    /// <summary>E25-B: targets already credited on the current multi-target step (IC-QSTEP-1); null otherwise, so older saves keep their bytes.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public SortedSet<long>? Credited { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ShipPartsProgress? ShipParts { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public StationJournal? Station { get; set; }
    [System.Text.Json.Serialization.JsonInclude]
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    internal StationObjectives.Proof[]? HwContacts { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? EnvoyAcceptance { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int ReportTradeConfirmed { get; set; }

    // A character who started a guarded route cannot switch to an unguarded host to turn it in.
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool DawnRoute { get; set; }

    // Old acknowledgements only record an NPC. Do not reuse them as item evidence.
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int VerifiedReportItem { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ExpansionStepProof? ExpansionReceipt { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ExpansionFieldProof? FieldProof { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? ManorRun { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool ManorReturned { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool ManorCleared { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? TotoRun { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool TotoReturned { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool TotoCleared { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool TotoGift { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool AmbushLetter { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool UndergroundLetter { get; set; }

    // Empty on acceptance, then one field generation per whisker. Null denotes
    // the unmodified route; a switch change must not bypass either trade.
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public List<string>? WineDeaths { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public List<string>? AntelopeDeaths { get; set; }

    // Bind this acceptance to the two-trade route across restarts.
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool KeepsakeTrial { get; set; }

    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool ReportEmoteConfirmed { get; set; }

    /// <summary>The six variable bytes (+0xa..+0xf of the QuestWork entry): twelve 4-bit counters, low nibble first.</summary>
    public int[] VarBytes()
    {
        var b = new int[6];
        foreach (var (name, v) in Counters)
        {
            var i = Array.IndexOf(QuestCatalog.CounterNames, name);
            if (i < 0 || v is < 0 or > 15) throw new InvalidDataException($"counter {name}={v}");
            b[i / 2] |= (v & 0xF) << (4 * (i % 2));
        }
        return b;
    }
}

/// <summary>Per character quest state of the original-client route. Persisted on the career (State.cs hunk in PATCH.md).</summary>
public sealed class ClientQuestLog
{
    public const int Slots = 30;
    public SortedDictionary<int, QuestProgress> Active { get; set; } = new();
    public SortedSet<int> Completed { get; set; } = [];
    /// <summary>Attuned aetheryte ids (Aetheryte sheet rows).</summary>
    public SortedSet<int> Attuned { get; set; } = [];

    public int FreeSlot()
    {
        var used = Active.Values.Select(a => a.Slot).ToHashSet();
        for (var i = 0; i < Slots; i++) if (!used.Contains(i)) return i;
        return -1;
    }
}

/// <summary>JSON-safe views (the save store round-trips operation results through JSON).</summary>
public sealed record QuestEntry(int Slot, int Quest, int Seq, int Flags, int AcceptJob, int[] Vars, SortedDictionary<string, int> Counters)
{
    // Rebuilt from step credits. Preserve non-empty lists across SaveStore's JSON result copy.
    [System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public int[]? BatchSeen { get; init; }
    [System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int PatrolMask { get; init; }
    [System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int ReportTradeConfirmed { get; init; }
    public bool ReportEmoteConfirmed { get; init; }
}
/// <summary>E25-D: one uncredited event enemy of the current step (JSON-safe view for the front).</summary>
public sealed record QuestEventEnemyView(int LevelRow, int BNpcNameId, string Name);
public sealed record QuestMountGrant(int Row, int Order);
public sealed record QuestRewardOutcome(long Exp, long Gil, List<QuestRewardItemDef> Items, List<SlotChange> Changed, long GilAfter, List<string> Notes)
{
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public QuestMountGrant? Mount { get; init; }
}
public sealed record QuestOutcome(string Op, int QuestId, bool Accepted, string? Reason, QuestEntry? Entry, bool Cleared, bool CompleteFlag,
    QuestRewardOutcome? Reward, List<QuestEntry> Updated, int Slot = -1)
{
    /// <summary>E27-handover: the trade NPCs credited on the current step; set only while OF_QUEST_TRADE_MULTI=1 for a quest with a trade row
    /// (null otherwise, and then not written, so receipts and host answers keep their bytes).</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public int[]? TradeDone { get; init; }
}
public sealed record QuestSnapshot(List<QuestEntry> Active, List<int> Completed, List<int> Attuned, int Level, string Job, int JobId);

/// <summary>Pure rules over the log (no persistence): availability, accept, talk, kill credit, completion checks.</summary>
public sealed partial class QuestRules(QuestCatalog catalog)
{
    public QuestCatalog Catalog { get; } = catalog;

    public static bool IsDawnQuest(int id) => id is 69410 or 69411 or 69412 or 69413 or 66725;
    public static bool DawnRequested => Environment.GetEnvironmentVariable("OF_DAWN")=="1";
    public static bool DawnEnabled => DawnRequested && RunService.ChaseEnabled &&
        Environment.GetEnvironmentVariable(TradeMulti.HandOverSwitch)=="1";

    internal bool DawnReady(QuestDef q) => DawnEnabled && Catalog.Find(69410) is {} initial && RunService.ChaseReady(initial) &&
        q.Level==50 && q.Trade==null && q.Rewards.OptionalItems.Count==4 && q switch
        {
            {Id:69410} => RunService.ChaseReady(q),
            {Id:69411,Previous:[69410],IssuerNpc:1007739,ReceiverNpc:1006693,
                Steps:[{Seq:0,Type:"accept",TargetNpcs:[1007739]},{Seq:255,Type:"report",TargetNpcs:[1006693]}]} => true,
            {Id:69412,Previous:[69411],IssuerNpc:1006693,ReceiverNpc:1006530,
                Steps:[{Seq:0,Type:"accept",TargetNpcs:[1006693]},{Seq:1,Type:"talk",TargetNpcs:[1006693]},
                    {Seq:255,Type:"report",TargetNpcs:[1006530],ReportTradeNpc:1006530}]} =>
                q.Vars?.At(255)?.Items is [{EventItemId:2002997,Var:"UI8BH",Seed:1}],
            {Id:69413,Previous:[69412],IssuerNpc:1006530,ReceiverNpc:1000168,
                Steps:[{Seq:0,Type:"accept",TargetNpcs:[1006530]},{Seq:1,Type:"talk",TargetNpcs:[1003785]},
                    {Seq:2,Type:"talk",TargetNpcs:[1006693]},{Seq:255,Type:"report",TargetNpcs:[1000168]}]} => true,
            {Id:66725,Previous:[69413],IssuerNpc:1000168,ReceiverNpc:1000692,
                Steps:[{Seq:0,Type:"accept",TargetNpcs:[1000168]},{Seq:1,Type:"talk",TargetNpcs:[1003027]},
                    {Seq:255,Type:"report",TargetNpcs:[1000692]}]} => true,
            _ => false
        };

    public static bool UndergroundOn => Environment.GetEnvironmentVariable("OF_UNDERGROUND")=="1";
    private static bool UndergroundReady(QuestDef q) => UndergroundOn && ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        q.Previous.SequenceEqual([66897]) && q.IssuerNpc==1001029 && q.ReceiverNpc==1008694 && q.NextSeq(0)==255 &&
        q.Trade==null && q.Step(255) is {Type:"report",ReportTradeNpc:1008694} &&
        q.Vars?.At(255)?.Items is [{EventItemId:2001216,Var:"UI8BH",Seed:1}];

    private bool AmbushRoute => Catalog.Find(66311)?.IsTrial==true && Catalog.Find(66314)?.IsTrial==true;
    private bool AmbushLetterReady(QuestDef q) => q.Id==66312 && AmbushRoute && RunService.AmbushEnabled &&
        q.Previous.SequenceEqual([66311]) && q.IssuerNpc==1000332 && q.ReceiverNpc==1006215 && q.NextSeq(0)==255 &&
        q.Trade==null && q.Step(255) is {Type:"report",ReportTradeNpc:1006215} &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000614,Var:"UI8BH",Seed:1}];

    private bool GiftRoute => Catalog.Find(66050) is {IsTrial:true};
    private bool GiftReady(QuestDef q) => GiftRoute && RunService.TotoEnabled && ReportTrades &&
        QuestVars.On && QuestVars.SeedOn && q.Id==66279 && q.Previous.SequenceEqual([66050]) &&
        q.IssuerNpc==1000590 && q.ReceiverNpc==1000576 && q.NextSeq(0)==255 && q.Trade==null &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1000576} &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000595,Var:"UI8BH",Seed:1}] &&
        q.Rewards is {Gil:1201,OptionalItems:[{ItemId:3804,Count:1},{ItemId:3802,Count:1},
            {ItemId:3806,Count:1},{ItemId:5825,Count:1}]};

    private bool HornRoute => Catalog.Find(66292) is {IsTrial:true};
    private bool HornReady(QuestDef q) => HornRoute && RunService.BeaconEnabled && q.Id==66310 &&
        q.Previous.SequenceEqual([66301]) && q.IssuerNpc==1000332 && q.ReceiverNpc==1006680 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
        q.Step(1) is {Type:"kill",Kills:[{BNpcNameId:4,Qty:4,Counter:"UI8BH",IsEventEnemy:false}]} &&
        q.Step(2) is {Type:"deliver-item",TargetNpcs:[1000332]} && q.Step(3) is {Type:"deliver-item",TargetNpcs:[1000590]} &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1006680} &&
        q.Vars?.At(2)?.Items is [{EventItemId:2000612,Var:"UI8BH"}] &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000612,Var:"UI8BH"},{EventItemId:2000613,Var:"UI8BL"}] &&
        q.Rewards.OptionalItems is [{ItemId:3579,Count:1},{ItemId:3581,Count:1},{ItemId:3576,Count:1},{ItemId:5825,Count:1}];

    private static bool FourHorns(QuestProgress p) => p.AntelopeDeaths is {Count:4} deaths && deaths.Distinct().Count()==4;

    public static bool WineOn => Environment.GetEnvironmentVariable("OF_WINE")=="1";

    private static bool WineReady(QuestDef q) => WineOn && ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        q.IssuerNpc==1006193 && q.Trade==null && q.Id switch
        {
            69397=>q.Previous.SequenceEqual([69396]) && q.ReceiverNpc==1006193 &&
                q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,255]) &&
                q.Step(1) is {Type:"kill",Kills:[{BNpcNameId:28,Qty:3,Counter:"UI8BH",IsEventEnemy:false}]} &&
                q.Step(255) is {Type:"report",ReportTradeNpc:1006193} &&
                q.Vars?.At(1)?.Items is [{EventItemId:2003009,Var:"UI8BH",Seed:null}] &&
                q.Vars?.At(255)?.Items is [{EventItemId:2003009,Var:"UI8BH",Seed:3}] &&
                q.Rewards.Items is [{ItemId:31330,Count:1}] && q.Rewards.OptionalItems.Count==0,
            66273=>q.Previous.SequenceEqual([69397]) && q.ReceiverNpc==1000590 &&
                q.Steps.Select(s=>s.Seq).SequenceEqual([0,255]) &&
                q.Step(255) is {Type:"report",ReportTradeNpc:1000590} &&
                q.Vars?.At(255)?.Items is [{EventItemId:2000594,Var:"UI8BH",Seed:1}] &&
                q.Rewards.OptionalItems is [{ItemId:3574,Count:1},{ItemId:3570,Count:1},{ItemId:3572,Count:1},{ItemId:5824,Count:2}],
            _=>false
        };

    private static bool WineRoute(QuestDef q,QuestProgress p) =>
        q.Id is 69397 or 66273 && (WineOn || p.WineDeaths!=null);

    private static bool WineReport(QuestDef q,QuestProgress p,int npc) =>
        WineReady(q) && p.Seq==255 && npc==q.ReceiverNpc && p.WineDeaths is {} receipts &&
        receipts.Count==(q.Id==69397 ? 3 : 0) && receipts.Distinct().Count()==receipts.Count;

    public static bool KeepsakeOn => Environment.GetEnvironmentVariable("OF_KEEPSAKE")=="1";

    private static bool KeepsakeReady(QuestDef q) => q.Id==69396 && KeepsakeOn && ReportTrades && QuestVars.On &&
        QuestVars.SeedOn && q.Previous.SequenceEqual([69395]) && q.IssuerNpc==1000590 && q.ReceiverNpc==1006193 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1003272]} && q.Step(2) is {Type:"deliver-item",TargetNpcs:[1001208]} &&
        q.Step(3) is {Type:"talk",TargetNpcs:[1007721]} && q.Step(4) is {Type:"talk",TargetNpcs:[1003393]} &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1006193} && q.Trade==null &&
        q.Rewards.OptionalItems is [{ItemId:27653,Count:1},{ItemId:2725,Count:1},{ItemId:2719,Count:1},{ItemId:5825,Count:1}] &&
        new[]{1,2}.All(seq=>q.Vars?.At(seq)?.Items is [{EventItemId:2003007,Var:"UI8BH"},{EventItemId:2003008,Var:"UI8BL"}]) &&
        new[]{3,4,255}.All(seq=>q.Vars?.At(seq)?.Items is [{EventItemId:2003008,Var:"UI8BH"}]);

    private static bool KeepsakeItems(QuestProgress p) => p.KeepsakeTrial && p.ReportTradeConfirmed==0 &&
        p.Counters.GetValueOrDefault("UI8BL")== (p.Seq<=2 ? 1 : 0) &&
        p.Counters.GetValueOrDefault("UI8BH")== (p.Seq==1 ? 0 : 1);

    // The two item timelines suggest the earring at acceptance and the egg at
    // scene 2. After the egg trade the earring changes from BL to BH.
    private static void SetKeepsakeItems(QuestProgress p)
    {
        p.Counters["UI8BL"]=p.Seq<=2 ? 1 : 0;
        p.Counters["UI8BH"]=p.Seq==1 ? 0 : 1;
    }

    public static bool TavernOn => Environment.GetEnvironmentVariable("OF_TAVERN")=="1";

    // Keep the original playable catalog entry. The older isolated proof fixture
    // uses a different step type and still receives its own simulated receipts.
    internal static bool TavernRoute(QuestDef q) => q.Id==69395 && q.Step(1)?.Type=="talk";
    internal static bool TavernReady(QuestDef q) => TavernOn && TavernRoute(q) && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" && q.Previous.SequenceEqual([66261]) &&
        q.IssuerNpc==1000590 && q.ReceiverNpc==1000590 && q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,255]) &&
        q.Step(1) is {TargetNpcs:[1002934]} && q.Step(255) is {Type:"report",TargetNpcs:[1000590]} &&
        q.Vars?.At(1)?.Items is [{EventItemId:2003006,Var:"UI8BH"}] && q.Trade==null;

    public static bool MushroomsEnabled => ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_MUSHROOMS")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1";

    private static bool MushroomsReady(QuestDef q) => MushroomsEnabled && q.Id==69394 && q.IsTrial &&
        q.Previous.SequenceEqual([69393]) && q.IssuerNpc==1006675 && q.ReceiverNpc==1000580 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,255]) && q.Step(1) is {Type:"talk",TargetNpcs:[1000584]} &&
        q.Step(2) is {} mix && MushroomStage(mix) && q.Step(255) is {Type:"report",ReportTradeNpc:1000580} &&
        q.Vars?.At(2) is {Status:"sheet-counted",Items:[{EventItemId:2003005,Var:"UI8CH",Seed:0}]} &&
        q.Vars?.At(255)?.Items is [{EventItemId:2003005,Var:"UI8BH",Seed:3}] &&
        q.Trade==null && q.Rewards.OptionalItems.Count==0;

    public static bool FlowersOn => Environment.GetEnvironmentVariable("OF_FLOWERS")=="1";
    public static bool FlowersEnabled => FlowersOn && QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable(TradeMulti.HandOverSwitch)=="1";
    private static bool FlowersReady(QuestDef q) => FlowersEnabled &&
        q is {Id:65906,Previous:[65965],IssuerNpc:1010897,ReceiverNpc:1010930,Trade:null,
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010897]},
                {Seq:1,Type:"talk",TargetNpcs:[1010903]},
                {Seq:2,Type:"deliver-item",TargetNpcs:[1001304]},
                {Seq:3,Type:"deliver-item",TargetNpcs:[1010929]},
                {Seq:255,Type:"report",TargetNpcs:[1010930]}]} &&
        q.Vars?.At(2)?.Items is [{EventItemId:2001546,Var:"UI8BH",Seed:1},{EventItemId:2001547,Var:"UI8BL"}] &&
        q.Vars?.At(3)?.Items is [{EventItemId:2001547,Var:"UI8BH",Seed:1}];
    public static bool Search65956Enabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_SEARCH65956")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        QuestBattlePrompt.TrialSelected("65956");

    internal static bool Search65956Ready(QuestDef q) => Search65956Enabled &&
        q is {Id:65956,IsTrial:true,Level:50,Previous:[70127],IssuerNpc:1010897,ReceiverNpc:1008969,
            Trade:null,InstanceCfcIds:[],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010897]},
                {Seq:1,Type:"interact-eobj",TargetEobjs:[2005060]},
                {Seq:2,Type:"talk",TargetNpcs:[1011612]},
                {Seq:3,Type:"talk",TargetNpcs:[1010979]},
                {Seq:255,Type:"report",TargetNpcs:[1008969]}],
            Rewards:{Gil:517,ExpFactor:20,Items:[],OptionalItems:[]}} &&
        q.Steps[1].TargetEobjPlacements.SetEquals([(2005060,5607483)]) &&
        q.Capabilities.Contains("eobj-interact");

    public static bool OathEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_OATH")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        QuestBattlePrompt.TrialSelected("65965");

    internal static bool OathReady(QuestDef q) => OathEnabled &&
        q is {Id:65965,IsTrial:true,Level:50,Previous:[65905],IssuerNpc:1011000,ReceiverNpc:1010897,
            Trade:null,InstanceCfcIds:[],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1011000]},
                {Seq:1,Type:"interact-eobj",TargetEobjs:[2005045]},
                {Seq:255,Type:"report",TargetNpcs:[1010897]}],
            Rewards:{Gil:7000,ExpFactor:20,Items:[],OptionalItems:[]}} &&
        q.Steps[1].TargetEobjPlacements.SetEquals([(2005045,5580959)]) &&
        q.Capabilities.Contains("eobj-interact") && q.Capabilities.Contains("scene-zone-move");

    public static bool CrateEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_CRATE")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        Environment.GetEnvironmentVariable(TradeMulti.HandOverSwitch)=="1" && QuestBattlePrompt.TrialSelected("65901");

    internal static bool CrateReady(QuestDef q) => CrateEnabled &&
        q is {Id:65901,IsTrial:true,Level:50,Previous:[65900],IssuerNpc:1010849,ReceiverNpc:1010891,
            Trade:null,InstanceCfcIds:[],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010849]},
                {Seq:1,Type:"interact-eobj",TargetEobjs:[2005113]},
                {Seq:2,Type:"deliver-item",TargetNpcs:[1010850]},
                {Seq:3,Type:"talk",TargetNpcs:[1010853]},
                {Seq:255,Type:"report",TargetNpcs:[1010891]}],
            Rewards:{Gil:1077,ExpFactor:20,Items:[],OptionalItems:[]}} &&
        q.Steps[1].TargetEobjPlacements.SetEquals([(2005113,5581649)]) &&
        q.Capabilities.Contains("eobj-interact") && q.Capabilities.Contains("hand-over") &&
        q.Vars?.At(2)?.Items is [{EventItemId:2001498,Var:"UI8BH",Seed:1}];

    public static bool PillarsEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_PILLARS")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestBattlePrompt.TrialSelected("65899");

    internal static bool PillarsReady(QuestDef q) => PillarsEnabled &&
        q is {Id:65899,IsTrial:true,Level:50,Previous:[65625],IssuerNpc:1008969,ReceiverNpc:1010845,
            Trade:null,InstanceCfcIds:[59,60,61],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1008969]},{Seq:1,Type:"talk",TargetNpcs:[1010844]},
                {Seq:255,Type:"report",TargetNpcs:[1010845]}],
            Rewards:{Gil:802,ExpFactor:20,Items:[],OptionalItems:[]}} && q.Capabilities.Contains("instance-duty");

    public static bool MarshalEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_MARSHAL")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestBattlePrompt.TrialSelected("65624");

    public static bool ScholarEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_SCHOLAR")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        QuestBattlePrompt.TrialSelected("65618");

    internal static bool ScholarReady(QuestDef q) => q.Id==65618 && q.IsTrial && ScholarEnabled &&
        q.Previous.SequenceEqual([69423]) && q.IssuerNpc==1010147 && q.ReceiverNpc==1010147 && q.Trade==null &&
        q.Steps is [{Seq:0,Type:"accept",TargetNpcs:[1010147]}, {Seq:1,Type:"wait-at-location",TargetEobjs:[2004661]} wait,
            {Seq:2,Type:"talk",TargetNpcs:[1010039]}, {Seq:255,Type:"report",TargetNpcs:[1010147]}] &&
        wait.TargetEobjPlacements.SetEquals([(2004661,5035253)]) &&
        q.Rewards is {Gil:658,Items:[{ItemId:9335,Count:1}],OptionalItems:[]};

    public static bool TraitorEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_TRAITOR")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1" &&
        QuestBattlePrompt.TrialSelected("65605");

    private static bool TraitorReady(QuestDef q) => q.Id==65605 && q.IsTrial && TraitorEnabled &&
        q.Previous.SequenceEqual([65598]) && q.IssuerNpc==1006444 && q.ReceiverNpc==1006444 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,255]) &&
        q.Step(0)?.Type=="accept" && q.Step(255) is {Type:"report",TargetNpcs:[1006444]} &&
        q.Steps.Where(s=>s.Seq is >=1 and <=4).All(s=>s.Type==(s.Seq==4 ? "interact-eobj" : "wait-at-location") &&
            s.TargetEobjs.SequenceEqual([2004651+s.Seq]) &&
            s.TargetEobjPlacements.SetEquals([(2004651+s.Seq,s.Seq==4 ? 5033631 : 5033625+s.Seq)])) &&
        q.Rewards is {Gil:517,Items:[{ItemId:9331,Count:1}],OptionalItems:[{ItemId:7324,Count:1},
            {ItemId:7334,Count:1},{ItemId:7344,Count:1},{ItemId:5825,Count:2}]};

    public static bool IceEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_ICE")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        QuestBattlePrompt.TrialSelected("65620");

    internal static bool IceReady(QuestDef q) => q.Id==65620 && q.IsTrial && IceEnabled &&
        q.Previous.SequenceEqual([65618]) && q.IssuerNpc==1008969 && q.ReceiverNpc==1010042 && q.Trade==null &&
        q.InstanceCfcIds.SequenceEqual([79]) &&
        q.Steps is [{Seq:0,Type:"accept",TargetNpcs:[1008969]}, {Seq:1,Type:"talk",TargetNpcs:[1009996]},
            {Seq:2,Type:"talk",TargetNpcs:[1009996]}, {Seq:3,Type:"talk",TargetNpcs:[1010054]},
            {Seq:4,Type:"instance-entry",DutyClearCfcId:79},
            {Seq:5,Type:"instance-entry",DutyClearCfcId:null,ArrivalTerritory:155},
            {Seq:255,Type:"report",TargetNpcs:[1010042]}] &&
        q.Rewards is {Gil:3108,Items:[],OptionalItems:[]};

    public static bool BridgeEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_BRIDGE5063")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestBattlePrompt.TrialSelected("70127");

    internal static bool BridgeReady(QuestDef q) => BridgeEnabled &&
        q is {Id:70127,IsTrial:true,Level:50,Previous:[65954],IssuerNpc:1006454,ReceiverNpc:1010897,
            Trade:null,InstanceCfcIds:[],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1006454]},
                {Seq:1,Type:"talk",TargetNpcs:[1006454],DutyClearCfcId:BridgeDefense.Cfc},
                {Seq:2,Type:"instance-entry",DutyClearCfcId:null,ArrivalTerritory:155},
                {Seq:3,Type:"talk",TargetNpcs:[1010978]},
                {Seq:255,Type:"report",TargetNpcs:[1010897]}],
            Rewards:{Gil:3306,ExpFactor:20,Items:[],OptionalItems:[{ItemId:5717,Count:1},{ItemId:5722,Count:1}]}};

    internal static bool BridgeWon(QuestProgress p) =>
        p.BridgeAttempt is {Won:true,Failed:false,Objective:34810,ElapsedSeconds:>=0 and <BridgeDefense.TimeLimitSeconds} b &&
        !string.IsNullOrWhiteSpace(b.RunId);
    public static bool RiftEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_RIFT")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        QuestBattlePrompt.TrialSelected("65905");

    internal static bool ArchonShape(QuestDef q) =>
        q is {Id:70057, IsTrial:true, Level:49, Previous:[66058], PreviousJoin:"all", QuestBattleIds:[5060], InstanceCfcIds:[],
            Rewards:{Gil:3463,ExpFactor:400,Items:[],OptionalItems:[{ItemId:3183,Count:1},{ItemId:3191,Count:1},
                {ItemId:27677,Count:1},{ItemId:5826,Count:2}]},
            IssuerNpc:1006690, ReceiverNpc:1006578, IssuerTerritory:212, ReceiverTerritory:140, Trade:null,
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1006690]}, {Seq:1,Type:"talk",TargetNpcs:[1006578]},
                {Seq:2,Type:"talk",TargetNpcs:[1006633]},
                {Seq:3,Type:"quest-battle",QuestBattleId:5060,TargetEobjs:[2002252]},
                {Seq:4,Type:"enter-area",ArrivalTerritory:140}, {Seq:255,Type:"report",TargetNpcs:[1006578]}]} &&
        q.Steps[3].TargetEobjPlacements.SetEquals([(2002252,4301817)]) &&
        q.Capabilities.Order().SequenceEqual(["cutscene","eobj-interact","quest-battle"]);

    // Trial admission and isolated replay share the same immutable stage contract.
    public static bool ThunderTrial => Environment.GetEnvironmentVariable("OF_DUTY_THUNDER_TRIAL")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" && QuestBattlePrompt.TrialSelected("69421") &&
        QuestRangeTable.SwitchOn;

    public static bool ThunderReady(QuestDef q) =>
        (Environment.GetEnvironmentVariable("OF_THUNDER_REPLAY")=="1" || ThunderTrial) && QuestRangeTable.SwitchOn &&
        q is {Id:69421, IsTrial:true, Level:50, Previous:[66984], IssuerNpc:1009097, ReceiverNpc:1009097,
            Trade:null, InstanceCfcIds:[77], QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1009097]}, {Seq:1,Type:"talk",TargetNpcs:[1009098]},
                {Seq:2,Type:"talk",TargetNpcs:[1033555]}, {Seq:3,Type:"talk",TargetNpcs:[1009119]},
                {Seq:4,Type:"enter-area"}, {Seq:5,Type:"instance-entry",DutyClearCfcId:null},
                {Seq:6,Type:"instance-entry",DutyClearCfcId:null}, {Seq:255,Type:"report",TargetNpcs:[1009097]}]};


    internal static bool RiftReady(QuestDef q) => RiftEnabled &&
        q is {Id:65905,IsTrial:true,Level:50,Previous:[65904],IssuerNpc:1006646,ReceiverNpc:1011000,
            Trade:null,InstanceCfcIds:[84],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1006646]}, {Seq:1,Type:"talk",TargetNpcs:[1010879]},
                {Seq:2,Type:"instance-entry",DutyClearCfcId:null,ArrivalTerritory:351},
                {Seq:3,Type:"instance-entry",DutyClearCfcId:84},
                {Seq:4,Type:"instance-entry",DutyClearCfcId:null,ArrivalTerritory:351},
                {Seq:255,Type:"report",TargetNpcs:[1011000]}],
            Rewards:{Gil:2064,ExpFactor:20,Items:[],OptionalItems:[{ItemId:5667,Count:1},
                {ItemId:5672,Count:1},{ItemId:5677,Count:1}]}};

    public static bool TowerEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_TOWER")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        QuestBattlePrompt.TrialSelected("65902");

    internal static bool TowerReady(QuestDef q) => TowerEnabled &&
        q is {Id:65902,IsTrial:true,Level:50,Previous:[65901],IssuerNpc:1010891,ReceiverNpc:1010858,
            Trade:null,InstanceCfcIds:[32],QuestBattleIds:[],
            Steps:[{Seq:0,Type:"accept",TargetNpcs:[1010891]}, {Seq:1,Type:"talk",TargetNpcs:[1008969]},
                {Seq:2,Type:"talk",TargetNpcs:[1010881]},
                {Seq:3,Type:"instance-entry",DutyClearCfcId:32},
                {Seq:4,Type:"instance-entry",DutyClearCfcId:null,ArrivalTerritory:156},
                {Seq:5,Type:"talk",TargetNpcs:[1010881]}, {Seq:6,Type:"talk",TargetNpcs:[1010857]},
                {Seq:255,Type:"report",TargetNpcs:[1010858]}],
            Rewards:{Gil:2486,ExpFactor:20,Items:[],OptionalItems:[]}};

    private static bool TowerReturnConfirmed(QuestProgress p) => p.TowerReturned && p.TowerInstance>0 &&
        !string.IsNullOrEmpty(p.TowerRegistration) && p.PendingDutyReturn==null;

    public static bool SnowEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_SNOW")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_COMBAT")!="0" &&
        QuestBattlePrompt.TrialSelected("65611");

    internal static bool SnowReady(QuestDef q) => q.Id==65611 && q.IsTrial && SnowEnabled &&
        q.Previous.SequenceEqual([65610]) && q.IssuerNpc==1006444 && q.ReceiverNpc==1009996 && q.Trade==null &&
        q.InstanceCfcIds.SequenceEqual([27]) &&
        q.Steps is [{Seq:0,Type:"accept",TargetNpcs:[1006444]}, {Seq:1,Type:"talk",TargetNpcs:[1010001]},
            {Seq:2,Type:"talk",TargetNpcs:[1009996]}, {Seq:3,Type:"talk",TargetNpcs:[1010054]},
            {Seq:4,Type:"instance-entry",DutyClearCfcId:27},
            {Seq:5,Type:"instance-entry",DutyClearCfcId:null,ArrivalTerritory:155},
            {Seq:255,Type:"report",TargetNpcs:[1009996]}] &&
        q.Rewards is {Gil:2908,Items:[],OptionalItems:[]};

    public static bool CouncilEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_COUNCIL")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestBattlePrompt.TrialSelected("65614");

    internal static bool CouncilReady(QuestDef q) => q.Id==65614 && q.IsTrial && CouncilEnabled &&
        q.Previous.SequenceEqual([65613]) && q.IssuerNpc==1010191 && q.ReceiverNpc==1010010 && q.Trade==null &&
        q.Steps is [{Seq:0,Type:"accept",TargetNpcs:[1010191]}, {Seq:1,Type:"talk",TargetNpcs:[1010191]},
            {Seq:2,Type:"talk",TargetNpcs:[1009130]}, {Seq:3,Type:"talk",TargetNpcs:[1000460]},
            {Seq:4,Type:"talk",TargetNpcs:[1009130]}, {Seq:255,Type:"report",TargetNpcs:[1010010]}] &&
        q.Rewards is {Gil:1101,Items:[{ItemId:9334,Count:1}],OptionalItems:[{ItemId:7295,Count:1},{ItemId:7305,Count:1},
            {ItemId:7311,Count:1},{ItemId:5825,Count:2}]};

    public static bool ScribeEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_SCRIBE")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestBattlePrompt.TrialSelected("65588");

    private static bool ScribeReady(QuestDef q) => q.Id==65588 && q.IsTrial && ScribeEnabled &&
        q.Previous.SequenceEqual([66996]) && q.IssuerNpc==1008969 && q.ReceiverNpc==1008700 && q.Trade==null &&
        q.Steps is [{Seq:0,Type:"accept",TargetNpcs:[1008969]}, {Seq:1,Type:"talk",TargetNpcs:[1010078]},
            {Seq:2,Type:"talk",TargetNpcs:[1009959]}, {Seq:255,Type:"report",TargetNpcs:[1008700]}] &&
        q.Rewards is {Gil:901,Items:[],OptionalItems:[{ItemId:7296,Count:1},{ItemId:7306,Count:1},
            {ItemId:7312,Count:1},{ItemId:5825,Count:2}]};

    public static bool UniformsEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_UNIFORMS")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_ALLOW_HANDOVER")=="1" && QuestBattlePrompt.TrialSelected("66996");

    // This sheet-counted row shares AL across all eight recipients. The UI counter alone
    // cannot identify which recipients already received a uniform.
    private static bool UniformsReady(QuestDef q) => q.Id==66996 && q.IsTrial && UniformsEnabled &&
        q.Previous.SequenceEqual([66995]) && q.IssuerNpc==1006530 && q.ReceiverNpc==1008969 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1008997]} && q.Step(3) is {Type:"talk",TargetNpcs:[1009021]} &&
        q.Step(255) is {Type:"report",TargetNpcs:[1008969]} &&
        q.Step(2) is {Type:"deliver-item",TodoCounter:"UI8AL",Qty:8} trade &&
        trade.TargetNpcs.SequenceEqual(Enumerable.Range(1009141,8)) &&
        QuestVars.Row(q)?.At(2) is {Kind:"shared",Status:"sheet-counted",Todo:[{Var:"UI8AL",Max:8}],
            Items:[{EventItemId:2001315,Var:"UI8BH",Seed:8}]} row &&
        row.Targets.Select(t=>t.Id).SequenceEqual(trade.TargetNpcs) &&
        row.Targets.All(t=>t is {Var:"UI8AL",Threshold:8,TradeCount:1}) &&
        q.Rewards is {Gil:7000,Items:[],OptionalItems:[{ItemId:7320,Count:1},{ItemId:7330,Count:1},
            {ItemId:7340,Count:1},{ItemId:5825,Count:2}]};

    public static bool RecruitmentEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_RECRUITMENT")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        QuestBattlePrompt.TrialSelected("66993");

    // Keep the original target order for each city's bit mask. NPC 1009132 has two distinct briefings.
    private sealed record RecruitVisit(int Seq,int Npc,int Row,int Zone,int Scene,System.Numerics.Vector3 Position);
    private static readonly RecruitVisit[] RecruitmentVisits =
    [
        new(0,1009021,4853161,351,0,new(2.918f,-1.999f,-42.13f)),
        new(1,1009128,4867564,129,2,new(1.173f,20f,-15.611f)),
        new(2,1009133,4867562,128,3,new(-189.132f,41.25f,179.416f)),
        new(2,1003282,4102426,128,4,new(-3.037f,48.142f,-261.707f)),
        new(2,1000915,4055708,128,6,new(18.387f,47.593f,-162.097f)),
        new(2,1000918,1904987,128,8,new(84.114f,44.428f,132.36f)),
        new(2,1001000,1673111,128,10,new(-32.012f,41.5f,208.397f)),
        new(3,1009129,4867563,128,12,new(-22.086f,92f,-11.622f)),
        new(4,1009130,4867572,133,13,new(-156.981f,4f,-20.171f)),
        new(5,1009138,4867579,133,14,new(-35.317f,7.117f,-110.736f)),
        new(5,1009139,4867576,133,15,new(-14.319f,9.995f,-262.669f)),
        new(5,1000248,1141267,133,17,new(143.081f,14.25f,-250.719f)),
        new(5,1006263,4258824,133,19,new(36.83f,16.352f,-334.585f)),
        new(6,1009131,4867571,132,22,new(25.864f,-19.028f,98.691f)),
        new(7,1009132,4867567,131,25,new(-5.141f,29.984f,19.29f)),
        new(8,1009135,4867584,131,26,new(-89.298f,7.004f,-10.023f)),
        new(8,1009136,4867585,131,27,new(65.382f,14.005f,102.474f)),
        new(8,1001679,3862196,131,29,new(140.49f,3.952f,-59.77f)),
        new(8,1001657,2654303,131,31,new(94.835f,7.98f,-34.013f)),
        new(8,1001691,2682191,131,33,new(142.168f,7.431f,104.723f)),
        new(9,1009132,4867567,131,35,new(-5.141f,29.984f,19.29f)),
        new(255,1009021,4853161,351,38,new(2.918f,-1.999f,-42.13f))
    ];

    public static bool RecruitmentSite(int seq,int npc,int row,int zone,int scene,System.Numerics.Vector3 feet) =>
        RecruitmentEnabled && RecruitmentVisits.Any(v=>v.Seq==seq && v.Npc==npc && v.Row==row && v.Zone==zone &&
            v.Scene==scene && System.Numerics.Vector3.DistanceSquared(v.Position,feet)<=36);

    private static bool RecruitmentReady(QuestDef q) => q.Id==66993 && q.IsTrial && RecruitmentEnabled &&
        q.Previous.SequenceEqual([66992]) && q.IssuerNpc==1009021 && q.ReceiverNpc==1009021 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,6,7,8,9,255]) &&
        q.Steps.All(s=>s.Type==(s.Seq switch {0=>"accept",255=>"report",_=>"talk"}) &&
            s.TargetNpcs.SequenceEqual(RecruitmentVisits.Where(v=>v.Seq==s.Seq).Select(v=>v.Npc)) &&
            (s.Seq is not (2 or 5 or 8) || s.TodoCounter=="UI8AL" && s.Qty==s.TargetNpcs.Count)) &&
        q.Rewards is {Gil:5000,Items:[],OptionalItems:[]};

    public static bool UnrestEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_UNREST")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EMOTE")=="1" &&
        QuestBattlePrompt.TrialSelected("66979");

    private static bool UnrestReady(QuestDef q) => q.Id==66979 && q.IsTrial && UnrestEnabled &&
        q.Previous.SequenceEqual([66978]) && q.IssuerNpc==1008623 && q.ReceiverNpc==1009049 && q.Trade==null &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1008700]} && q.Step(2) is {Type:"talk",TargetNpcs:[1004576]} &&
        q.Step(3) is {Type:"talk",Qty:2,TodoCounter:"UI8AL",TargetNpcs:[1001484,1001605]} &&
        q.Step(4) is {Type:"talk",TargetNpcs:[1006359]} && q.Step(5) is {Type:"talk",TargetNpcs:[1009049]} &&
        q.Step(255) is {Type:"report",TargetNpcs:[1009049],EmoteIds:[35]} &&
        q.Rewards is {Gil:517,Items:[],OptionalItems:[{ItemId:7303,Count:1},{ItemId:7319,Count:1},{ItemId:7329,Count:1},{ItemId:5825,Count:2}]};

    public static bool ContactEnabled => ReportTrades && QuestVars.On && QuestVars.SeedOn &&
        Environment.GetEnvironmentVariable("OF_CONTACT")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EMOTE")=="1";

    private static bool ContactReady(QuestDef q) => ContactEnabled && q.Id==66251 && q.IsTrial &&
        q.Previous.SequenceEqual([66246]) && q.IssuerNpc==1000540 && q.ReceiverNpc==1000580 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,255]) &&
        q.Step(1) is {Type:"talk",TargetNpcs:[1006188]} && q.Step(2) is {Type:"talk",TargetNpcs:[1000580]} &&
        q.Step(3) is {Type:"use-emote",TargetNpcs:[1000580],EmoteIds:[11]} &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1000580} &&
        q.Rewards.OptionalItems is [{ItemId:4576,Count:3},{ItemId:4577,Count:3},{ItemId:4578,Count:3}] &&
        q.Trade==null && q.Vars?.At(3)?.Items is [{EventItemId:2000573,Var:"UI8BH"},{EventItemId:2000574,Var:"UI8BL"}];

    private static bool HasContactItems(QuestProgress p) => p.Counters.GetValueOrDefault("UI8BH")==1 &&
        p.Counters.GetValueOrDefault("UI8BL")==1;

    public static QuestEntry View(int questId, QuestProgress p)
    {
        var counters=new SortedDictionary<string,int>(p.Counters);
        if (p.HwContacts!=null && (questId,p.Seq) is (67232,3) or (67548,2))
            counters["hwSeen"]=RunService.HwSeen(p);
        // UI8AL is shared. Rebuild the private front-end mask on every sync without
        // adding a second persistent counter or changing the client's quest bytes.
        if (questId==66895 && RunService.GatesEnabled && p.Seq is >=1 and <=3) RunService.GateCounters(p,counters);
        if (questId==66894 && RunService.ScoutsEnabled && p.Station is {} scouts)
        {
            if (p.Seq==2)
            {
                counters["scoutsStarted"]=scouts.History.Any(h=>h.Kind==StationObjectives.ActionKind.EnterRange) ? 1 : 0;
                counters["scoutsKills"]=scouts.History.Count(h=>h.Kind==StationObjectives.ActionKind.Defeat);
            }
            if (p.Seq==3) counters["scoutsMask"]=RunService.ScoutMask(scouts.History);
        }
        if (questId==65610 && RunService.StrikeEnabled && p.Seq==1) RunService.StrikeCounters(p,counters);
        if (questId==65589 && RunService.FourthEnabled && p.Seq is 3 or 4) RunService.FourthCounters(p,counters);
        if (questId is 65958 or 65959 && ForkEnabled(questId)) RunService.ForkCounters(questId,p,counters);
        if (questId==65954 && RunService.CrossroadsEnabled && p.Seq is 4 or 5) RunService.CrossroadsCounters(p,counters);
        if (questId==65904 && RunService.InterceptEnabled && p.Seq is 3 or 4) RunService.InterceptCounters(p,counters);
        if (questId==65900 && RunService.MarketEnabled && p.Seq==2 && p.Station is {} market)
        {
            counters["marketStarted"]=market.History.Length>0 ? 1 : 0;
            counters["marketKills"]=market.History.Count(h=>h.Kind==StationObjectives.ActionKind.Defeat);
        }
        if (questId==65613 && RunService.HarriersEnabled && p.Seq==5 && p.Station is {} harriers)
        {
            counters["harriersStarted"]=harriers.History.Length>0 ? 1 : 0;
            counters["harriersKills"]=harriers.History.Count(h=>h.Kind==StationObjectives.ActionKind.Defeat);
        }
        if (questId==66995 && RunService.FrostEnabled && p.Seq==3 && p.Station is {} frost)
        {
            counters["frostStarted"]=frost.History.Length>0 ? 1 : 0;
            counters["frostKills"]=frost.History.Count(h=>h.Kind==StationObjectives.ActionKind.Defeat);
        }
        if (questId==69419 && RunService.UprisingEnabled && p.Seq==1 && p.Station is {} uprising)
        {
            counters["uprisingStarted"]=uprising.History.Length>0 ? 1 : 0;
            counters["uprisingKills"]=uprising.History.Count(h=>h.Kind==StationObjectives.ActionKind.Defeat);
        }
        if (questId==66888 && RunService.CaravanEnabled && p.Seq==2 && p.Station is {} caravan)
            counters["caravanStarted"]=caravan.History.Length>0 ? 1 : 0;
        if (questId==66882 && RunService.CrystalTheftEnabled && p.Seq==2 && p.Station is {} theft)
        {
            counters["theftStarted"]=theft.History.Length>0 ? 1 : 0;
            counters["theftKills"]=theft.History.Count(h=>h.Kind==StationObjectives.ActionKind.Defeat);
        }
        if (questId==66728 && RunService.WhiteTrailEnabled && p.Seq is >=2 and <=6 && p.Station is {} trail)
        {
            counters["trailStarted"]=trail.History.Any(h=>h.Context.Sequence==p.Seq) ? 1 : 0;
            counters["trailKills"]=trail.History.Count(h=>h.Context.Sequence==p.Seq && h.Kind==StationObjectives.ActionKind.Defeat);
        }
        if (questId==66996 && UniformsEnabled && p.Seq==2)
        {
            int mask=0;
            for (int i=0;i<8;i++)
                if (p.Credited?.Contains(1009141+i)==true) mask|=1<<i;
            counters["uniformMask"]=mask;
        }
        if (questId==66993 && RecruitmentEnabled && p.Seq is 2 or 5 or 8)
        {
            int bit=1, mask=0;
            foreach (var visit in RecruitmentVisits.Where(v=>v.Seq==p.Seq))
            {
                if (p.Credited?.Contains(visit.Npc)==true) mask|=bit;
                bit<<=1;
            }
            counters["recruitmentMask"]=mask;
        }
        if (questId==66979 && UnrestEnabled)
        {
            if (p.Seq==3) counters["guardMask"]=(p.Credited?.Contains(1001484)==true ? 1 : 0) |
                (p.Credited?.Contains(1001605)==true ? 2 : 0);
            if (p.Seq==255) counters["soothed"]=p.ReportEmoteConfirmed ? 1 : 0;
        }
        if (questId==69410 && RunService.ChaseEnabled && p.Station is {} chase)
        {
            if (p.Seq==3)
                counters["chaseMask"]=(p.Credited?.Contains(1006309)==true ? 1 : 0) |
                    (p.Credited?.Contains(1006306)==true ? 2 : 0);
            if (p.Seq==5) counters["chaseStarted"]=chase.History.Length>0 ? 1 : 0;
        }
        if (questId==66335 && p.Seq==1 && RunService.JoinEnabled && p.Station is {} investigationBody)
            counters["joinStarted"]=investigationBody.History.Length>0 ? 1 : 0;
        if (questId==66322 && p.Seq==1 && RunService.FloatingEnabled && p.Station is {} search)
            counters["floatingStarted"]=search.History.Length==1 ? 1 : 0;
        if (questId==66323 && p.Seq==2 && RunService.FloatingEnabled && p.Station!=null)
            counters["crystalMask"]=Enumerable.Range(0,5).Where(i=>p.Credited?.Contains(2001984+i)==true)
                .Aggregate(0,(mask,i)=>mask|(1<<i));
        if (questId==66318 && p.Seq==1 && QuestBattlePrompt.WilredTrial && p.Station is {} clues)
            counters["wilredMask"]=clues.History.Aggregate(0,(mask,h)=>mask|(1<<h.Slot));
        if ((questId,p.Seq) is (66311,3) or (66314,1) && RunService.AmbushEnabled && p.Station is {} ambush)
        {
            counters["ambushStarted"]=ambush.History.Length>0 ? 1 : 0;
            counters["ambushMask"]=RunService.AmbushMask(ambush);
        }
        if (questId==69398 && QuestBattlePrompt.PursuitTrial && p.Seq==2 && p.Station is {} pursuit)
            counters["pursuitStarted"]=pursuit.History.Length==1 ? 1 : 0;
        if (questId==66274 && RunService.SurveyEnabled && p.Seq==1 && p.Station is {} investigation)
        {
            int mask=0,kills=0;
            foreach(var receipt in investigation.History)
                if (receipt.Kind==StationObjectives.ActionKind.Search) mask|=1<<receipt.Slot;
                else if (receipt.Kind==StationObjectives.ActionKind.Defeat) kills|=1<<receipt.Slot;
            counters["surveyMask"]=mask;
            counters["surveyKills"]=kills;
        }
        if (questId==66255 && RunService.SupplyEnabled)
        {
            if (p.Seq==1)
            {
                int[] witnesses=[1000585,1000277,1000553,1000545];
                int mask=0;
                for(int i=0;i<witnesses.Length;i++)
                    if (p.Credited?.Contains(witnesses[i])==true) mask|=1<<i;
                counters["supplyMask"]=mask;
            }
            // Advance clears Credited after the fourth witness. The next step
            // can only have been reached with all four interviews.
            else if (p.Seq==2) counters["supplyMask"]=15;
            if (p.Seq==3) counters["supplyStarted"]=p.Station is {History.Length:>0} ? 1 : 0;
        }
        if (questId==69394 && p.Seq==2 && MushroomsEnabled)
        {
            int mask=0;
            for (int i=0;i<3;i++)
                if (p.Credited?.Contains(2001913+i)==true) mask|=1<<i;
            counters["mushroomMask"]=mask;
        }
        if (questId==66110 && p.Seq==1)
        {
            int mask=0;
            int[] villagers=[1003947,1004325,1004327,1004506,1004556];
            for (int i=0;i<villagers.Length;i++)
                if (p.Credited?.Contains(villagers[i])==true) mask|=1<<i;
            counters["campTalkMask"]=mask;
        }
        return new(p.Slot, questId, p.Seq, p.Flags, p.AcceptJob, p.VarBytes(), counters)
        {
            BatchSeen = p.BatchVersion==1 && p.Credited is { Count: >0 } seen
                ? seen.Select(k => (int)(k & int.MaxValue)).Order().ToArray() : null,
            PatrolMask = questId==67128 ? p.FieldProof?.Sites ?? 0 : 0,
            ReportEmoteConfirmed = p.ReportEmoteConfirmed,
            ReportTradeConfirmed = questId==65962 && BanquetEnabled(questId) && p.Seq==255 &&
                p.BanquetObjects==3 && p.ReportTradeConfirmed==1001353 &&
                p.Counters.TryGetValue("UI8BH", out var bottle) && bottle==0
                ? 1001353 : questId==69412 && DawnEnabled && p.Seq==255 &&
                p.ReportTradeConfirmed==1006530 && p.VerifiedReportItem==2002997 && p.Counters.GetValueOrDefault("UI8BH")==1
                ? 1006530 : questId==66003 && p.Seq==255 && TradeMulti.On && p.Credited?.Contains(1002631)==true
                ? 1002631 : questId==65938 && p.Seq==255 && TradeMulti.On && p.Credited?.Contains(1003244)==true
                ? 1003244 : questId is 66225 or 66226 && ReportTrades && p.Seq==255 && p.ReportTradeConfirmed==1000972 &&
                  (questId!=66225 || !RequiresEventItem(questId) ||
                      p.VerifiedReportItem==2000520 && p.Counters.GetValueOrDefault("UI8BH")==1)
                ? 1000972 : (questId==65610 && RunService.StrikeEnabled || questId==66898 && p.UndergroundLetter || questId==66894 && RunService.ScoutsEnabled || questId==66335 && RunService.JoinEnabled || questId==66336 && RunService.ManorEnabled ||
                questId is 66292 or 66310 && RunService.BeaconEnabled ||
                questId==66280 && RunService.SylphLetterEnabled || questId==66323 && RunService.FloatingEnabled || questId==66312 && p.AmbushLetter || questId==66279 && p.TotoGift || questId is 69397 or 66273 && WineOn || questId==69396 && KeepsakeOn || questId==65808 && ExchangeOn || questId==66246 && RunService.MilkrootEnabled || questId==66251 && ContactEnabled ||
                questId==69394 && MushroomsEnabled || questId==66255 && RunService.SupplyEnabled) ? p.ReportTradeConfirmed : 0
        };
    }

    // Initial enlistment only. A transfer or conflicting history cannot be inferred from these flags.
    public static int InitialCompany(IEnumerable<int>? completed)
    {
        if (completed is null || Environment.GetEnvironmentVariable("OF_E27_GC") != "1") return 0;
        var flags = completed.Where(q => q is >= 66216 and <= 66221).Distinct().Order().ToArray();
        return flags switch { [66216,66219] => 2, [66217,66220] => 1, [66218,66221] => 3, _ => 0 };
    }

    private bool Done(ClientQuestLog log, int id) =>
        log.Completed.Contains(id) || (Catalog.Aliases.TryGetValue(id, out var al) && al.Any(log.Completed.Contains));

    /// <summary>Why the quest cannot be accepted now (null: it can). Level and class use the selected job; categories are the TC ClassJobCategory names.</summary>
    public string? AcceptBlock(ClientQuestLog log, QuestDef q, string jobAbbr, int level, int originalClassJobId)
    {
        if (log.Completed.Contains(q.Id)) return "already-completed";
        if (log.Active.ContainsKey(q.Id)) return "already-active";
        if (q.BatchRoute) return MsqBatchCatalog.Enabled ? MsqBatchEligibility.Block(q, log, jobAbbr, level) : "batch-disabled";
        if (q.Id==66897 && !q.OfflineLeviathan &&
            (!LeviathanDutyReady(q) || !log.Completed.Contains(66896) || jobAbbr=="BLU")) return "leviathan-unavailable";
        if (q.Id==66726 && !q.OfflineMoogle)
        {
            if (!MoogleReady(q)) return "moogle-unavailable";
            if (!log.Completed.Contains(66725)) return "prerequisite";
            if (jobAbbr=="BLU") return "class";
        }
        if (IsDawnQuest(q.Id) && DawnRequested)
        {
            if (!DawnReady(q)) return "dawn-unavailable";
            var legacy=q.Id switch {69411=>66714,69412=>66715,69413=>66717,_=>0};
            if (legacy!=0 && log.Active.ContainsKey(legacy)) return "legacy-dawn-active";
        }
        if (q.Id==69421 && ThunderTrial && log.Active.ContainsKey(66985)) return "legacy-thunder-active";
        // Scene 0 cancels for an active legacy quest, not for its completed record.
        // Accepted chocobo quests select reminder dialogue. They are not unlocks.
        if (q.Id==70057 && log.Active.ContainsKey(66572)) return "legacy-archon-active";
        if (q.Id==70057 && !log.Completed.Overlaps([66236,66237,66238]))
            return "personal-chocobo-required";
        if (q.Id==70057 && !log.Completed.Contains(66058)) return "prerequisite";
        if (q.Id==70057 && jobAbbr=="BLU") return "class";
        if (UnlockRouteTrials.Blocked(q, log)) return "unlock-route-exclusive";
        if (q.Id == QuestContest.Quest && (!QuestContest.Ready(Catalog) || !QuestContest.Shape(q)))
            return "qb59-outcome-unavailable";
        if (q.Id is 67121 or 67128 && !ExpansionField.Ready(q)) return "expansion-field-disabled";
        if (q.Id is 67122 or 67129 && !ExpansionInteractions.Ready(q)) return "expansion-interaction-disabled";
        if (RequiresEventItem(q.Id) && !EventItemRouteReady(q)) return "event-item-route-disabled";
        if (q.Id==65906 && FlowersOn && !FlowersReady(q)) return "flowers-unavailable";
        if (q.Id is >=65957 and <=65960 && q.IsTrial && !ForkReady(q)) return "fork-unavailable";
        if (q.Id is 65962 or 65963 && q.IsTrial && !BanquetReady(q)) return "banquet-unavailable";
        if (q.Id==65956 && q.IsTrial && !Search65956Ready(q)) return "search-unavailable";
        if (q.Id==65965 && !OathReady(q)) return "oath-unavailable";
        if (q.Id==65901 && !CrateReady(q)) return "crate-unavailable";
        if (q.Id==65899 && !PillarsReady(q)) return "pillars-unavailable";
        if (q.Id==65624 && (!MarshalEnabled || !Marshal101.Ready(q))) return "marshal-unavailable";
        if (q.Id==66992 && (!Duel89.Ready(q) || log.Active.ContainsKey(66990) || log.Active.ContainsKey(66991)))
            return "duel-unavailable";
        // Scene 0 cancels for IsQuestAccepted(QST_ACCEPT_CHECK), not completion.
        if (q.Id==69394 && q.IsTrial && (!MushroomsReady(q) || log.Active.ContainsKey(66254))) return "forest-unavailable";
        if (q.Id==66292 && q.IsTrial && (!RunService.BeaconReady(q) || log.Active.ContainsKey(66288)))
            return "beacon-unavailable";
        if (q.Id==66310 && HornRoute && !HornReady(q)) return "horns-unavailable";
        if (q.Id is 66280 or 66282 && q.IsTrial && !RunService.SylphLetterReady(q)) return "sylph-unavailable";
        if (q.Id is 66322 or 66323 && q.IsTrial && (!RunService.FloatingReady(q) ||
            Catalog.Find(q.Id==66322 ? 66323 : 66322) is not {IsTrial:true})) return "floating-unavailable";
        if (q.Id==66318 && q.IsTrial && (!RunService.WilredReady(q) || !Catalog.Battles.Served(q.Id))) return "wilred-unavailable";
        if (q.Id is 66311 or 66314 && q.IsTrial && (!AmbushRoute || !RunService.AmbushReady(q))) return "ambush-unavailable";
        if (q.Id==66898 && UndergroundOn && !UndergroundReady(q)) return "underground-unavailable";
        if (q.Id==66312 && AmbushRoute && !AmbushLetterReady(q)) return "letter-unavailable";
        if (q.Id==66279 && GiftRoute && !GiftReady(q)) return "gift-unavailable";
        // 69415 scene 0 checks the active legacy quest, not its completion.
        if (q.Id==69415 && q.IsTrial && log.Active.ContainsKey(66881)) return "legacy-mission-active";
        if (q.Id==66883 && q.IsTrial && !RunService.InquiryReady(q)) return "inquiry-unavailable";
        if (q.Id==65610 && !RunService.StrikeReady(q)) return "strike-unavailable";
        if (q.Id==65589 && !RunService.FourthReady(q)) return "fourth-unavailable";
        if (q.Id==65954 && q.IsTrial && !RunService.CrossroadsReady(q)) return "crossroads-unavailable";
        if (q.Id==65904 && !RunService.InterceptReady(q)) return "intercept-unavailable";
        if (q.Id==65900 && !RunService.MarketReady(q)) return "market-unavailable";
        if (q.Id==65613 && !RunService.HarriersReady(q)) return "harriers-unavailable";
        if (q.Id==66995 && !RunService.FrostReady(q)) return "frost-unavailable";
        if (q.Id==69419 && (!RunService.UprisingReady(q) || log.Active.ContainsKey(66980))) return "uprising-unavailable";
        if (q.Id==65618 && q.IsTrial && !ScholarReady(q)) return "scholar-unavailable";
        if (q.Id==65605 && !TraitorReady(q)) return "traitor-unavailable";
        if (q.Id==69421 && !ThunderReady(q)) return "thunder-unavailable";
        if (q.Id==65620 && q.IsTrial && !IceReady(q)) return "ice-unavailable";
        if (q.IsTrial && q.Id is >=67116 and <=67119 && !HwGatewayReady(q)) return "hw-gateway-unavailable";
        if (q.Id==70127 && !BridgeReady(q)) return "bridge-unavailable";
        if (q.Id==65905 && q.IsTrial && !RiftReady(q)) return "rift-unavailable";
        if (q.Id==65902 && q.IsTrial && !TowerReady(q)) return "tower-unavailable";
        if (q.Id==65611 && q.IsTrial && !SnowReady(q)) return "snow-unavailable";
        if (q.Id==65614 && q.IsTrial && !CouncilReady(q)) return "council-unavailable";
        if (q.Id==65588 && !ScribeReady(q)) return "scribe-unavailable";
        if (q.Id==66996 && !UniformsReady(q)) return "uniforms-unavailable";
        if (q.Id==66993 && !RecruitmentReady(q)) return "recruitment-unavailable";
        if (q.Id==66979 && !UnrestReady(q)) return "unrest-unavailable";
        if (q.Id==66895 && q.IsTrial && !RunService.GatesReady(q)) return "gates-unavailable";
        if (q.Id==66894 && q.IsTrial && (!RunService.ScoutsReady(q) || log.Active.ContainsKey(66893))) return "scouts-unavailable";
        if (q.Id==66888 && (!RunService.CaravanReady(q) || log.Active.ContainsKey(66887))) return "caravan-unavailable";
        if (q.Id==66882 && !RunService.CrystalTheftReady(q)) return "theft-unavailable";
        if (q.Id==66728 && !RunService.WhiteTrailReady(q)) return "trail-unavailable";
        // The scene checks 66712. The second define (66713) alone is not a rejection.
        if (q.Id==69410 && q.IsTrial && (!RunService.ChaseReady(q) || log.Active.ContainsKey(66712)))
            return "chase-unavailable";
        if (q.Id==66335 && q.IsTrial && (!RunService.JoinReady(q) || Catalog.Find(66322)?.IsTrial!=true ||
            Catalog.Find(66323)?.IsTrial!=true)) return "join-unavailable";
        if (q.Id==66337 && q.IsTrial && (!RunService.ManorReady(q) || Catalog.Find(66336)?.IsTrial!=true)) return "manor-unavailable";
        if (q.Id==66050 && q.IsTrial && !RunService.TotoReady(q)) return "toto-unavailable";
        if (q.Id==69398 && q.IsTrial && (!RunService.PursuitReady(q) || !Catalog.Battles.Served(69398) ||
            log.Active.ContainsKey(66276))) return "pursuit-unavailable";
        if (q.Id==66274 && q.IsTrial && !RunService.SurveyReady(q)) return "survey-unavailable";
        if (q.Id==66251 && q.IsTrial && !ContactReady(q)) return "contact-unavailable";
        if (q.Id is 69397 or 66273 && WineOn && (!WineReady(q) ||
            q.Id==69397 && log.Active.ContainsKey(66270))) return "wine-unavailable";
        if (q.Id==69396 && KeepsakeOn && (!KeepsakeReady(q) || log.Active.ContainsKey(66269))) return "keepsake-unavailable";
        if (TavernOn && TavernRoute(q) && (!TavernReady(q) || log.Active.ContainsKey(66262))) return "tavern-unavailable";
        if (q.Id==66047 && q.IsTrial && !SpeechReady(q)) return "speech-unavailable";
        if (q.Id==65808 && ExchangeOn && !ExchangeReady(q)) return "exchange-unavailable";
        if (q.Id==65856 && q.IsTrial && (!Catalog.Battles.Served(q.Id) ||
            q.Trade?.At(2) is not {PerNpc:true,Need:4,ItemVar:"UI8CL",Counter:"UI8AH"} ||
            q.Step(3) is not {Type:"talk",TargetNpcs:[1002947]} ||
            q.Step(4) is not {Type:"talk",TargetNpcs:[1002955]} ||
            q.Step(5) is not {Type:"quest-battle",QuestBattleId:18} ||
            q.Step(6) is not {Type:"talk",TargetNpcs:[1002947]})) return "cookie-route-unavailable";
        if (q.Id==65879 && q.IsTrial && (!Catalog.ServedFor(q,"instance-duty") || !q.Previous.SequenceEqual([65808]) ||
            q.IssuerNpc!=1005116 || q.ReceiverNpc!=1005012 || !q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,255]) ||
            q.Step(1) is not {Type:"talk",TargetNpcs:[1004584]} || q.Step(3) is not {Type:"talk",TargetNpcs:[1005017]} ||
            q.Step(5) is not {Type:"talk",TargetNpcs:[1005156]})) return "ifrit-route-unavailable";
        if (q.Id==66196 && q.IsTrial && (!Catalog.ServedFor(q,"instance-duty") || !Catalog.Battles.Served(q.Id) ||
            q.NextSeq(3)!=4 || q.Step(4) is not {Type:"talk",TargetNpcs:[1004621]} ||
            q.NextSeq(4)!=5 || q.Step(5) is not {Type:"quest-battle",QuestBattleId:44} || q.NextSeq(5)!=255))
            return "copperbell-unavailable";
        if (q.Id==66213 && q.IsTrial && (!Catalog.ServedFor(q,"instance-duty") || q.NextSeq(2)!=255))
            return "tam-tara-unavailable";
        if (q.Id==65781 && q.IsTrial && (!Catalog.ServedFor(q,"instance-duty") || q.NextSeq(4)!=255))
            return "sastasha-unavailable";
        if (q.Id==66087 && q.IsTrial && (!Catalog.Battles.Served(q.Id) ||
            q.Step(1) is not {Type:"deliver-item",TargetNpcs:[1004002]} ||
            q.Step(2) is not {Type:"wait-at-location"} site || !site.TargetEobjPlacements.Contains((2001427,3978247)) ||
            q.Step(3) is not {Type:"quest-battle",QuestBattleId:38} || q.NextSeq(3)!=255))
            return "shadow-route-unavailable";
        if (q.Id==65872 && (!q.IsTrial || !Catalog.Battles.Served(q.Id) ||
            q.Step(1) is not {Type:"quest-battle",QuestBattleId:39,TargetNpcs:[1003816]} || q.NextSeq(1)!=255))
            return "captain-route-unavailable";
        if (q.Id==66158 && q.IsTrial && !QuestCatalog.LeafletReady(q)) return "leaflet-route-unavailable";
        if (q.Id==66156 && q.IsTrial && !QuestCatalog.BurialReady(q)) return "burial-route-unavailable";
        if (StoneRoute(q) && !StoneReady(q)) return "stone-route-unavailable";
        if (q.Id==65843 && q.IsTrial && q.Step(1) is {Type:"kill"} ore && !OreStep(ore)) return "ore-invalid-placement";
        if (q.Id==65697 && q.IsTrial && log.Active.ContainsKey(65692)) return "relic-conflict";
        if (q.Id==65923 && q.IsTrial && log.Active.ContainsKey(65695)) return "cargo-conflict";
        // The three airship rescues are mutually exclusive but cannot satisfy each other's prerequisites.
        if (q.Id is 66216 or 66217 or 66218 &&
            new[]{66216,66217,66218}.Any(id => id != q.Id && (log.Active.ContainsKey(id) || log.Completed.Contains(id))))
            return "company-quest-locked";
        if (level < q.Level) return "level";
        if (q.Previous.Count > 0)
        {
            var met = q.Previous.Select(p => Done(log, p)).ToList();
            if (q.PreviousJoin == "any" ? !met.Any(x => x) : !met.All(x => x)) return "prerequisite";
        }
        if (!ClassAllows(q, jobAbbr, originalClassJobId)) return "class";
        if (log.FreeSlot() < 0) return "quest-log-full";
        return null;
    }

    /// <summary>E24 (generalises the E14 咒術士 rule): the TC ClassJobCategory names of the class and job quest chains (client-sheet names, verbatim from
    /// data/original-client/quests/class-*.json requirements.classJobCategory) and the jobs each admits. Membership INFERRED: a class category admits the
    /// class and the job(s) it becomes (as the E14 咒術士 -> THM/BLM rule); the per-class columns of ClassJobCategory were not re-read. Other names
    /// (所有職業, 所有（除設限特職）...) do not restrict.</summary>
    public static IReadOnlyDictionary<string, string[]> CategoryJobs => QuestCatalog.DohEnabled ? AllCategories : CombatCategories;
    private static readonly IReadOnlyDictionary<string, string[]> CombatCategories = new Dictionary<string, string[]>(StringComparer.Ordinal)
    {
        ["劍術士"] = ["GLA", "PLD"], ["格鬥士"] = ["PGL", "MNK"], ["斧術士"] = ["MRD", "WAR"], ["槍術士"] = ["LNC", "DRG"], ["弓術士"] = ["ARC", "BRD"],
        ["幻術士"] = ["CNJ", "WHM"], ["咒術士"] = ["THM", "BLM"], ["巴術士"] = ["ACN", "SMN", "SCH"], ["雙劍士"] = ["ROG", "NIN"],
        ["騎士"] = ["PLD"], ["武僧"] = ["MNK"], ["戰士"] = ["WAR"], ["龍騎士"] = ["DRG"], ["吟遊詩人"] = ["BRD"], ["白魔道士"] = ["WHM"],
        ["黑魔道士"] = ["BLM"], ["召喚士"] = ["SMN"], ["學者"] = ["SCH"], ["忍者"] = ["NIN"]
    };
    private static readonly IReadOnlyDictionary<string, string[]> AllCategories = CombatCategories
        .Concat(QuestCatalog.DohClasses.Select(c => KeyValuePair.Create(c.Name, new[] { c.Abbr })))
        .ToDictionary(p => p.Key, p => p.Value, StringComparer.Ordinal);

    /// <summary>E24 EObj / location objective (interact-eobj, wait-at-location, investigate, enter-area): the EObj must be a target of the current
    /// step. Advances to the next sequence. The front decides when the objective happened (client EventStart on the EObj, or the server-side
    /// arrival rule IC-QAREA-1 for wait/enter steps); the rules only check the step and the target.</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) Interact(ClientQuestLog log, QuestDef q, int eobj, int instance = 0, int action = 0, int eventItem = 0)
    {
        if (q.Id is 67121 or 67128) return (false,"confirmed-field-action-required",null);
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        if (q.Id==66726 && (!q.OfflineMoogle || p.MoogleRoute)) return (false,"moogle-field-required",null);
        if (q.Id is >=65957 and <=65960 && q.IsTrial) return (false,"fork-scene-required",null);
        if (q.Id==65962 && q.IsTrial) return (false,"banquet-scene-required",null);
        if (q.Id==65956 && q.IsTrial) return (false,"search-scene-required",null);
        if (q.Id==65965) return (false,"oath-scenes-required",null);
        if (q.Id==65901)
        {
            if (!CrateReady(q) || p.CrateDelivered || p.Counters.GetValueOrDefault("UI8BH")!=0 ||
                (p.Seq,eobj,instance,action,eventItem)!=(1,2005113,5581649,2,0)) return (false,"invalid-crate-site",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id is 66087 or 66196 or 65879 && q.IsTrial) return (false,"instance-result-required",null);
        var st = q.Step(p.Seq);
        if (q.Id==65900)
        {
            if (!RunService.MarketReady(q) || (p.Seq,eobj,instance,action,eventItem)!=(3,2005112,5581446,12,0) ||
                !RunService.WaitForMarket(p)) return (false,"invalid-market-wait",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65613)
        {
            if (!RunService.HarriersReady(q) || (p.Seq,eobj,instance,action,eventItem)!=(3,2004657,5040259,1,0) ||
                p.Station is not {History.Length:0}) return (false,"invalid-harriers-search",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65610)
        {
            if (!RunService.StrikeReady(q) || (p.Seq,eobj,instance,action,eventItem)!=(2,2005002,5391928,1,0) ||
                !RunService.SearchStrike(p)) return (false,"invalid-strike-search",null);
            Advance(q,p);
            p.Counters["UI8BH"]=1;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65618 && q.IsTrial)
        {
            if (!ScholarReady(q) || (p.Seq,eobj,instance,action,eventItem)!=(1,2004661,5035253,12,0) ||
                p.Counters.GetValueOrDefault("UI8AL")!=0) return (false,"invalid-scholar-wait",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65605)
        {
            // Quest parameters identify the event action, not a player emote or combat action.
            if (!TraitorReady(q) || p.Seq is <1 or >4 || eventItem!=0 || action!=(p.Seq==4 ? 41 : 12) ||
                st?.TargetEobjPlacements.Contains((eobj,instance))!=true) return (false,"invalid-traitor-action",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (StoneRoute(q))
        {
            if (!StoneReady(q) || p.Seq!=1 || action!=0 || eventItem!=0 ||
                !StoneSites.Any(s=>s.Object==eobj && s.Site==instance)) return (false,"wrong-stone-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(instance)) return (false,"stone-already-searched",null);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65843 && q.IsTrial && st?.Type=="kill")
        {
            if (!OreStep(st) || !QuestVars.On || !QuestVars.SeedOn ||
                (eobj,instance,action,eventItem)!=(2000268,3505674,0,2000212) ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Credited?.Count>0)
                return (false,"ore-placement-required",null);
            p.Credited=[3505674];
            p.Counters["UI8BH"]=0;
            p.Counters["UI8AL"]=0;
            return (true,null,View(q.Id,p));
        }
        if(q.ShipParts)
            return action==0 && eventItem==0 ? ShipPartsRoute.Inspect(q,p,eobj,instance) : (false,"wrong-ship-action",null);
        if (q.IsTrial && q.Id==65923)
        {
            if (!ReportTrades || !QuestVars.On || st is not {Seq:1,Type:"kill",Qty:2} || eventItem!=0 ||
                (eobj,instance) is not ((2001016,3842564) or (2001018,3875402)) ||
                !st.TargetEobjPlacements.Contains((eobj,instance))) return (false,"wrong-cargo-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-credited",null);
            int collected=p.Credited.Count(key=>key is 2001016 or 2001018);
            if (collected==2) Advance(q,p);
            else p.Counters["UI8AL"]=collected;
            p.Counters["UI8BH"]=collected;
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==69391)
        {
            // The planner instance has no TC Level row.
            if (st is not {Seq:1,Type:"kill",TargetEobjs:[2000010]} || (eobj,instance)!=(2000010,1450121) ||
                eventItem!=0 || !QuestVars.On || !ReportTrades) return (false,"wrong-egg-site",null);
            if (p.Counters.GetValueOrDefault("UI8AL")!=0) return (false,"already-credited",null);
            p.Counters["UI8AL"]=p.Counters["UI8BL"]=1;
            if (KillStepDone(q,st,p)) Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==65711)
        {
            if (p.Seq!=1 || st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
                !ReportTrades || !QuestVars.On || eventItem!=0) return (false,"wrong-survey-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-credited",null);
            int book=p.Credited.Contains(2000141)?1:0, rope=p.Credited.Contains(2000149)?1:0;
            int boxes=p.Credited.Count(id=>id is 2000147 or 2000148);
            if (book==1 && boxes==2 && rope==1)
            {
                Advance(q,p);
                // GetEventItems switches to a different set of counters at report.
                p.Counters["UI8BH"]=book;
                p.Counters["UI8BL"]=boxes;
                p.Counters["UI8CH"]=rope;
            }
            else
            {
                p.Counters["UI8AL"]=p.Counters["UI8CH"]=book;
                p.Counters["UI8BH"]=p.Counters["UI8CL"]=boxes;
                p.Counters["UI8BL"]=p.Counters["UI8DH"]=rope;
            }
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==65981 && (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
            (p.Seq,eobj,instance,action,eventItem)!=(3,2001194,4202446,0,0) ||
            !ReportTrades || !QuestVars.On || !QuestVars.SeedOn)) return (false,"wrong-qb11-object",null);
        if (q.IsTrial && q.Id==66492)
        {
            if (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) || !ReportTrades || !QuestVars.On || !QuestVars.SeedOn ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 ||
                (p.Seq,eobj,instance,eventItem,p.Counters.GetValueOrDefault("UI8BL")) is not
                    ((1,2002327,4299848,2000742,1) or (2,2002501,4335308,2000837,0)))
                return (false,"wrong-crystal-item-or-site",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66476 &&
            (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
             (p.Seq,eobj,instance) is not ((4,2002174,4297161) or (5,2002175,4297163)) ||
             !ReportTrades || !QuestVars.On || !QuestVars.SeedOn || p.Counters.GetValueOrDefault("UI8BH")!=1))
            return (false,"wrong-snow-evidence",null);
        if (q.IsTrial && q.Id==66475)
        {
            if (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) || !ReportTrades || !QuestVars.On || !QuestVars.SeedOn)
                return (false,"wrong-snow-object",null);
            if (p.Seq==1 && (eobj,instance)==(2002170,4297129))
            {
                if (!SearchReady(q,st,p) || !K1Done(st,p) || p.Counters.GetValueOrDefault("UI8AL")!=3)
                    return (false,"snow-guarded",null);
                Advance(q,p);
                // UI8AL changes meaning here, even under the optional counter carry mode.
                p.Counters["UI8AL"]=0;
                return (true,null,View(q.Id,p));
            }
            if (p.Seq==2 && (eobj,instance)==(2002590,4330878)) return Credit(q,p,st,eobj,1);
            return (false,"wrong-snow-stage",null);
        }
        if (q.IsTrial && q.Id==66517)
        {
            if (st is not {Type:"interact-eobj"} || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
                (p.Seq,eobj,instance) is not ((1,2002196,4301694) or (2,2002197,4301697) or (3,2002198,4301701)
                    or (4,2002199,4301704) or (5,2002200,4301713)))
                return (false,"wrong-footprint",null);
            return Credit(q,p,st,eobj,1);
        }
        if (q.IsTrial && q.Id==66447)
        {
            if (p.Seq!=3 || st==null || !ReportTrades || !QuestVars.SeedOn || eobj is <2002139 or >2002141 ||
                instance!=4293141+(eobj-2002139) || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
                QuestVars.Rule8(q,3) is not {Kind:"per-target",Targets.Count:3} crates || crates.Target(eobj)==null)
                return (false,"wrong-rosary-crate",null);
            var result=Credit(q,p,st,eobj,3);
            if (!result.Ok || p.Seq!=3) return result;
            // Count both Haillenarte crates. The Dzemael crate counts only for the search.
            p.Counters["UI8CH"]=p.Credited!.Count(k=>k is 2002139 or 2002140);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66425)
        {
            if (st==null || !CargoAmbush(q,st) || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
                !QuestVars.On || !QuestVars.SeedOn) return (false,"wrong-cargo-site",null);
            if (eobj==2002261 && (!SearchReady(q,st,p) || !K1Done(st,p) || p.Counters.GetValueOrDefault("UI8BL")!=3))
                return (false,"cargo-guarded",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-credited",null);
            if (eobj!=2002261) p.Counters[eobj==2002111?"UI8AL":"UI8BH"]=1;
            // Item order inferred from matching EOBJECT and ITEM suffixes.
            p.Counters[eobj switch {2002261=>"UI8CH",2002111=>"UI8CL",_=>"UI8DH"}]=1;
            p.Counters["UI8AH"]=st.TargetEobjs.Count(obj=>p.Credited.Contains(obj));
            if (p.Counters["UI8AH"]==3) Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66393)
        {
            if (p.Seq!=1 || st==null || (eobj,instance)!=(2002086,4293686) || !st.TargetEobjPlacements.Contains((eobj,instance)))
                return (false,"wrong-titan-crystal",null);
            return Credit(q,p,st,eobj,1);
        }
        if (q.IsTrial && q.Id is 66391 or 66392)
        {
            if (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) || !QuestVars.On || !QuestVars.SeedOn)
                return (false,"invalid-banquet-site",null);
            if (q.Id==66391 && p.Seq==2 && (eobj,instance)==(2002598,4331560))
                return Credit(q,p,st,eobj,1);
            if (q.Id==66392 && p.Seq==1 && eobj is >=2002083 and <=2002085 && instance==4293527+(eobj-2002083)
                && QuestVars.Rule8(q,1) is {Kind:"per-target",Targets.Count:3} whistle && whistle.Target(eobj)!=null)
                return Credit(q,p,st,eobj,3);
            return (false,"wrong-banquet-object",null);
        }
        if (q.VineyardTrial)
        {
            if (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) || !ReportTrades || !QuestVars.On || !QuestVars.SeedOn)
                return (false,"vineyard-site-unavailable",null);
            if (q.Id==66384 && p.Seq==1 && eobj is >=2002059 and <=2002061 && instance==4293291+(eobj-2002059)
                && QuestVars.Rule8(q,1) is {Kind:"per-target",Targets.Count:3} fruit && fruit.Target(eobj)!=null)
                return Credit(q,p,st,eobj,3);
            if (q.Id!=66386 || p.Seq!=2 || (eobj,instance)!=(2002062,4293296) ||
                st.Kills is not [{EventLevelRow:4293297,BNpcNameId:2002,Placement:{BNpcBaseId:1910,TerritoryId:137}}])
                return (false,"wrong-vineyard-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-waited",null);
            return (true,null,View(q.Id,p));
        }
        if (q.EggTrial)
        {
            if (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) || eventItem!=0 ||
                !QuestVars.On || !QuestVars.SeedOn) return (false,"egg-site-unavailable",null);
            if (p.Seq==1 && (eobj,instance)==(2002646,4335236) &&
                st.Kills is [{EventLevelRow:4292977,BNpcNameId:34,Placement:{TerritoryId:153,BNpcBaseId:1888}}])
            {
                p.Credited ??= [];
                if (!p.Credited.Add(eobj)) return (false,"already-searched",null);
                return (true,null,View(q.Id,p));
            }
            if (p.Seq!=2 || (eobj,instance)!=(2002574,4330015)) return (false,"wrong-egg-stage",null);
            return Credit(q,p,st,eobj,1);
        }
        if (q.Bait is { } bait)
        {
            if (st==null || !st.TargetEobjPlacements.Contains((eobj,instance)) || !ReportTrades || !QuestVars.On || !QuestVars.SeedOn)
                return (false,"coast-site-unavailable",null);
            if (p.Seq==bait.Seq && (eobj,instance,eventItem)==(bait.Site,bait.Placement,bait.Item) &&
                p.Counters.GetValueOrDefault("UI8BH")==1)
                Advance(q,p);
            else if (p.Seq==bait.Seq+1 && (eobj,instance,eventItem)==(bait.Wait,bait.WaitPlacement,0) &&
                st.Kills is [{Placement:{ } target} enemy] &&
                (enemy.EventLevelRow,enemy.BNpcNameId,target.TerritoryId,target.BNpcBaseId)==(bait.Enemy,bait.Name,bait.Territory,bait.Base))
            {
                p.Credited ??= [];
                if (!p.Credited.Add(eobj)) return (false,"already-waited",null);
            }
            else return (false,"wrong-coast-interaction",null);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66538)
        {
            if (st==null || !SaluteAmbush(q,st) || (eobj,instance)!=(2002238,4300142) ||
                !SearchReady(q,st,p) || !K1Done(st,p) || p.Counters.GetValueOrDefault("UI8AL")!=2)
                return (false,"salute-not-ready",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66537)
        {
            if (st==null || !RelayStep(st) || !st.TargetEobjPlacements.Contains((eobj,instance)) ||
                !ReportTrades || !QuestVars.On || !QuestVars.SeedOn || eventItem!=2000766 ||
                p.Counters.GetValueOrDefault("UI8DH")!=1)
                return (false,"wrong-meter-or-relay",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-surveyed",null);
            UpdateRelays(q,st,p);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66522)
        {
            if (st is {Seq:2,Type:"interact-eobj",TargetEobjs:[2002202]} &&
                (eobj,instance)==(2002202,4301946) && st.TargetEobjPlacements.Contains((eobj,instance)))
                return Credit(q,p,st,eobj,1);
            if (st==null || !MarshSearch(st) || (eobj,instance)!=(2002201,4301936))
                return (false,"wrong-marsh-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-searched",null);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66518)
        {
            if (st==null || !CaveSearch(st) || (eobj,instance)!=(2002265,4301773))
                return (false,"wrong-cave-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-searched",null);
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==69406)
        {
            if (st==null || !GuardianStep(st) || (eobj,instance,eventItem)!=(2002195,4300667,2003019) ||
                !ReportTrades || !QuestVars.On || !QuestVars.SeedOn || p.Counters.GetValueOrDefault("UI8BH")!=1)
                return (false,"wrong-guardian-item-or-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-searched",null);
            return (true,null,View(q.Id,p));
        }
        if (q.SearchTrial && p.Seq==1)
        {
            var site=SearchSite(q.Id);
            if (st is null || (eobj,instance)!=site || !st.TargetEobjPlacements.Contains(site) || !SearchGroup(q.Id,st))
                return (false,"wrong-search-site",null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false,"already-searched",null);
            return (true,null,View(q.Id,p));
        }
        if (q.Id == 69394 && p.Seq == 2)
        {
            if (q.IsTrial && !MushroomsReady(q)) return (false,"forest-unavailable",null);
            if (st is null || !MushroomStage(st) || eobj is < 2001913 or > 2001915 ||
                instance != 4268626 + (eobj - 2001913))
                return (false, "wrong-mushroom-site", null);
            p.Credited ??= [];
            if (!p.Credited.Add(eobj)) return (false, "already-credited", null);
            p.Counters["UI8CH"] = p.Counters["UI8AL"] = st.TargetEobjs.Count(t => p.Credited.Contains(t));
            if (KillStepDone(q,st,p)) Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (st is null || st.Type is not ("interact-eobj" or "wait-at-location" or "investigate" or "enter-area" or "use-action-at-location")) return (false, "not-an-interact-step", null);
        if (!st.TargetEobjs.Contains(eobj)) return (false, "wrong-eobj", null);
        if (q.IsTrial && q.Id==65915 && (p.Seq,eobj,instance,eventItem)!=(2,2000689,3687684,0))
            return (false,"wrong-pouch-site",null);
        // E25-B: use-action-at-location also names the action (records actionIds, client-lua-static); no ids in the data = refused, not guessed
        if (st.Type == "use-action-at-location" && !st.ActionIds.Contains(action)) return (false, st.ActionIds.Count == 0 ? "no-action-data" : "wrong-action", null);
        if (q.Id == 66047 && p.Seq == 2)
        {
            if (!SpeechTargets(q,st)) return (false, "speech-targets-unavailable", null);
            if (!st.TargetEobjPlacements.Contains((eobj,instance))) return (false, "wrong-eobj-instance", null);
        }
        // The leaflet is bound by its quest layer's layout ID, with no sheet Level row.
        if (q.Id == 66158 && p.Seq == 2 && (eobj != 2001410 || instance != 3975264))
            return (false, "wrong-eobj-instance", null);
        if (q.Id==66337 && q.IsTrial && (!RunService.ManorReady(q) || p.Seq!=1 || eventItem!=0))
            return (false,"invalid-manor-gate",null);
        if (q.Id == 66337 && p.Seq == 1 && (eobj != 2001999 || instance != 4273865))
            return (false, "wrong-eobj-instance", null);
        if (q.Id==66323 && q.IsTrial && (p.Seq!=2 || eventItem!=0 || !RunService.FloatingReady(q) ||
            !RunService.FloatingCleared(66323,p) || p.Counters.GetValueOrDefault("UI8DH")!=0 ||
            p.Counters.GetValueOrDefault("UI8DL")!=(p.Credited?.Count??0))) return (false,"crystal-not-ready",null);
        if (q.Id == 66323 && p.Seq == 2 && q.Step(1)?.Type=="station-proof" &&
            (!st.TargetEobjPlacements.Contains((eobj,instance)) || QuestVars.Rule8(q,2)?.Target(eobj) is null))
            return (false, "unverified-fragment", null);
        // Two overlapping burial objects represent different stages. Require the matching placement.
        if (q.Id==66156 && q.IsTrial && (!QuestCatalog.BurialReady(q) ||
            (p.Seq,eobj,instance,eventItem,p.Counters.GetValueOrDefault("UI8BH")) is not
            ((2,2001657,4101645,2000517,1) or (3,2001658,4101646,0,0))))
            return (false,"wrong-burial-item",null);
        if (q.Id == 66156 && p.Seq is 2 or 3 && !st.TargetEobjPlacements.Contains((eobj, instance)))
            return (false, "wrong-eobj-instance", null);
        // When the request names a placement, reject a Level row explicitly bound to a different target.
        if (instance > 0 && st.TargetEobjPlacements.Any(p => p.LevelRow == instance)
            && !st.TargetEobjPlacements.Contains((eobj, instance))) return (false, "wrong-eobj-instance", null);
        long key = eobj;
        if (st.TargetEobjs.Count < st.Qty)
        {
            // Several credits from the same base require stable instance identity. Legacy rows without
            // placement metadata keep their explicit positive instance key.
            if (instance <= 0) return (false, "missing-eobj-instance", null);
            if (st.TargetEobjPlacements.Count > 0 && !st.TargetEobjPlacements.Contains((eobj, instance)))
                return (false, "wrong-eobj-instance", null);
            key = ((long)eobj << 32) | (uint)instance;
            return Credit(q, p, st, key, st.Qty, countInstances: true);
        }
        return Credit(q, p, st, key, st.Qty);
    }

    /// <summary>E25-B (generic step machinery): one objective of the current step happened for <paramref name="key"/>. A step whose ToDo quantity is
    /// &gt; 1 counts distinct keys on its ToDo UI8 counter (client-sheet quantity, shown by the client's to-do list) and advances when the counter
    /// reaches the quantity; any other step advances at once. IC-QSTEP-1 (implementation_choice): which targets count as distinct.</summary>
    private static (bool Ok, string? Reason, QuestEntry? Entry) Credit(QuestDef q, QuestProgress p, QuestStepDef st, long key, int need, bool countInstances = false)
    {
        // E28 quest-var-sync rule 8 (OF_QUEST_VARS=1, OF_QUEST_VARS_COMPLETE not "first"): a sequence whose targets have their own nibbles
        // (quest-vars.json, client-lua-static gates) advances when every target is credited, whatever the sheet ToDo quantity (qty 0 steps
        // ended on the first NPC before). INFERRED. A key that is not a table target keeps the rule below.
        if (QuestVars.Rule8(q, p.Seq) is { } row && row.Target(QuestVars.IdOf(key)) is not null)
        {
            p.Credited ??= [];
            if (!p.Credited.Add(key)) return (false, "already-credited", null);
            if (need > 1 && st.TodoCounter is { } tc)
                p.Counters[tc] = Math.Min(15, Math.Max(p.Counters.GetValueOrDefault(tc), p.Credited.Count(k => row.Target(QuestVars.IdOf(k)) is not null)));
            QuestVars.MarkTarget(q, p, key);
            if (!QuestVars.StepDone(row, p)) return (true, null, View(q.Id, p));
            Advance(q, p);
            return (true, null, View(q.Id, p));
        }
        if (need > 1 && st.TodoCounter is { } c)
        {
            p.Credited ??= [];
            if (!p.Credited.Add(key)) return (false, "already-credited", null);
            QuestVars.MarkTarget(q, p, key);   // E28 (OF_QUEST_VARS=1 with OF_QUEST_VARS_COMPLETE=first only; no-op otherwise)
            // Old EObj progress may contain only a base key (or only a display counter). Preserve
            // that visible progress, but finish only after enough distinct placements are verified.
            int prior = p.Counters.GetValueOrDefault(c);
            int count = countInstances ? p.Credited.Count(k => k > uint.MaxValue) : prior + 1;
            p.Counters[c] = Math.Min(15, Math.Max(prior, count));
            if (count < need) return (true, null, View(q.Id, p));
        }
        Advance(q, p);
        return (true, null, View(q.Id, p));
    }

    internal static void Advance(QuestDef q, QuestProgress p)
    {
        var before = QuestVars.Keep ? new Dictionary<string, int>(p.Counters) : null;
        p.Seq = q.NextSeq(p.Seq) ?? 255;
        if (q.Id == 70057 && q.IsTrial) p.Trial5060Attempt = default;
        p.PendingDutyReturn = null;
        p.Credited = null;
        // Preserve the original acceptance when the briefing leads to a station.
        if (p.Station != null && !(q.Id is 69398 or 66311 or 66314 or 66318 or 66322 or 66323 or 66335 or 66337 or 69410 or 66728 or 66882 or 66888 or 66894 or 66895 or 65958 or 65959 or 65954 or 65904 or 65900 or 65613 or 66995 or 65589 or 65610 or 69419 && q.IsTrial) && (RunService.ReceiptRoute(q.Id) is not { } route ||
            p.Seq > route.Seq || q.Step(route.Seq)?.Type != "station-proof")) p.Station = null;
        p.ReportTradeConfirmed = 0;
        p.VerifiedReportItem = 0;
        p.ReportEmoteConfirmed = false;
        InitCounters(q, p);
        if (q.Trade is not null && TradeMulti.On) TradeMulti.Seed(q, p);   // E27-handover (off: unchanged)
        QuestVars.Seed(q, p);                                                // E28 quest-var-sync (off: unchanged)
        if (before is not null) QuestVars.KeepAfterAdvance(q, p, before);    // E28 OF_QUEST_VARS_ADVANCE=keep variant only
        if (q.Id==65906 && p.FlowersTrial)
        {
            // The inferred sequence 2 seed lists both the payment and its purchase.
            // Only the payment is held until the florist hands over the flowers.
            p.Counters["UI8BL"]=0;
            p.Counters["UI8BH"]=p.Seq is 2 or 3 ? 1 : 0;
        }
        if (q.Id==69396 && p.KeepsakeTrial) SetKeepsakeItems(p);
        // The keep variant must not restore the used bucket or its completed objective.
        if (TavernRoute(q) && TavernOn && p.Seq==255)
        {
            p.Counters.Remove("UI8BH");
            p.Counters.Remove("UI8AL");
        }
        if (q.Id==66255 && q.IsTrial && p.Seq is 2 or 3) p.Counters["UI8AL"]=0;
        // BH tracks species 2157 during the hunt and the three red mushrooms on report.
        if (q.Id==69394 && q.IsTrial && p.Seq==255)
        {
            p.Counters["UI8BH"]=3;
            p.Counters["UI8BL"]=p.Counters["UI8CH"]=p.Counters["UI8AL"]=0;
        }
        // Tataru and Limsa both use UI8AL. Never carry briefing credit into a speech.
        if (q.Id==66047 && q.IsTrial && p.Seq==2)
            p.Counters["UI8AL"]=p.Counters["UI8BH"]=p.Counters["UI8BL"]=0;
        // GetEventItems switches from BL to BH after both objectives. BH was the defeat count.
        if (q.IsTrial && q.Id==69391 && p.Seq is 2 or 255) p.Counters["UI8BH"]=1;
        // Only the pouch is collected. The other object is a repeatable clue.
        if (q.IsTrial && q.Id==65915 && p.Seq==255) p.Counters["UI8BH"]=1;
    }

    /// <summary>E25-B use-emote step (14 steps in the 2.0 records): the NPC must be a target of the step and the emote one of the step's emote ids
    /// (records emoteIds; Lua static). Qty &gt; 1 (e.g. 69393: three NPCs) needs that many distinct NPCs.</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) Emote(ClientQuestLog log, QuestDef q, int npc, int emote)
    {
        if (q.Id==67129) return (false,"verified-placement-required",null);
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        var st = q.Step(p.Seq);
        if (q.Id==66979)
        {
            if (!UnrestReady(q) || p.Seq!=255 || npc!=1009049 || emote!=35 || p.ReportEmoteConfirmed)
                return (false,"invalid-unrest-emote",null);
            p.ReportEmoteConfirmed=true;
            p.Counters["UI8AL"]=1;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==69399 && p.Seq==255 && st?.Type=="report")
        {
            if (npc!=1006240 || !st.TargetNpcs.SequenceEqual([npc])) return (false,"wrong-npc",null);
            if (emote!=35 || !st.EmoteIds.SequenceEqual([35])) return (false,"wrong-emote",null);
            if (p.ReportEmoteConfirmed) return (false,"already-credited",null);
            p.ReportEmoteConfirmed=true;
            return (true,null,View(q.Id,p));
        }
        if (st is null || st.Type != "use-emote") return (false, "not-an-emote-step", null);
        if (!st.TargetNpcs.Contains(npc)) return (false, "wrong-npc", null);
        if (st.EmoteIds.Count == 0) return (false, "no-emote-data", null);
        if (!st.EmoteIds.Contains(emote)) return (false, "wrong-emote", null);
        if (q.Id==66251 && q.IsTrial)
        {
            if (!ContactReady(q) || p.Seq!=3 || !HasContactItems(p)) return (false,"contact-items-required",null);
            Advance(q,p);
            p.Counters["UI8BH"]=p.Counters["UI8BL"]=1;
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66057)
        {
            if (emote!=59 || !QuestVars.On || !QuestVars.SeedOn)
                return (false,"escape-salute-unavailable",null);
            if (p.Seq==2 && npc is 1006567 or 1006568 or 1006569 &&
                QuestVars.Rule8(q,2) is {Kind:"per-target",Targets.Count:3} guards && guards.Target(npc)!=null)
                return Credit(q,p,st,npc,3);
            if (p.Seq!=3 || npc!=1007611 || q.NextSeq(3)!=4) return (false,"wrong-patrol",null);
            Advance(q,p);
            // ITEM0 (2000773) uses UI8BH only after the third guard's flag has expired.
            p.Counters["UI8BH"]=1;
            return (true,null,View(q.Id,p));
        }
        return Credit(q, p, st, npc, Math.Min(st.Qty, Math.Max(1, st.TargetNpcs.Count)));
    }

    /// <summary>E25-B quest-battle step: the battle's result. A win advances the sequence; a loss (KO or time limit) leaves the quest where it was
    /// (adapted rule of data/original-client/quest-battles/*.json winLose, 改編). The battle must be the step's (or, without a step id, one of the quest's).</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) BattleResult(ClientQuestLog log, QuestDef q, int questBattleId, bool won)
    {
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        if (q.Id == QuestContest.Quest) return (false, "contest-return-required", null);
        if (q.Id is 65981 or 66005 && q.IsTrial) return (false,"instance-result-required",null);
        if (q.Id==65624) return (false,"marshal-replay-required",null);
        if (q.Id==66992) return (false,"duel-required",null);
        if (q.Id==70057) return (false,"phase-replay-required",null);
        var st = q.Step(p.Seq);
        if (q.Id==66318 && q.IsTrial && (!RunService.WilredReady(q) || !RunService.WilredClues(p) ||
            !Catalog.Battles.Served(q.Id) || p.Seq!=3 || questBattleId!=58)) return (false,"wrong-wilred-instance",null);
        if (q.Id==69398 && q.IsTrial && (!RunService.PursuitReady(q) || !RunService.PursuitGuard(p.Station) ||
            !Catalog.Battles.Served(q.Id) || p.Seq!=4 || questBattleId!=13)) return (false,"wrong-pursuit-instance",null);
        if (q.Id==65856 && q.IsTrial)
        {
            if (!Catalog.Battles.Served(q.Id) || questBattleId!=18 || p.Seq!=4 || st?.Type!="talk" ||
                !st.TargetNpcs.SequenceEqual([1002955]) || p.Counters.GetValueOrDefault("UI8AL")!=0 ||
                q.NextSeq(4)!=5 || q.Step(5) is not {Type:"quest-battle",QuestBattleId:18} ||
                q.NextSeq(5)!=6 || q.Step(6) is not {Type:"talk",TargetNpcs:[1002947]})
                return (false,"wrong-cookie-battle",null);
            if (!won) return (false,"battle-lost",View(q.Id,p));
            Advance(q,p);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66087 && q.IsTrial)
        {
            if (!Catalog.Battles.Served(q.Id) || p.Seq!=2 || st?.Type!="wait-at-location" ||
                !st.TargetEobjPlacements.Contains((2001427,3978247)) || p.Counters.GetValueOrDefault("UI8AL")!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=0 || q.NextSeq(2)!=3 ||
                q.Step(3) is not {Type:"quest-battle",QuestBattleId:38} || q.NextSeq(3)!=255 || questBattleId!=38)
                return (false,"wrong-shadow-battle",null);
            if (!won) return (false,"battle-lost",View(q.Id,p));
            // Commit the waiting prompt and the result together. Never save an orphaned sequence 3.
            Advance(q,p);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66196 && q.IsTrial)
        {
            if (!Catalog.Battles.Served(q.Id) || p.Seq!=4 || st is not {Type:"talk",TargetNpcs:[1004621]} ||
                q.NextSeq(4)!=5 || q.Step(5) is not {Type:"quest-battle",QuestBattleId:44} ||
                q.NextSeq(5)!=255 || questBattleId!=44) return (false,"wrong-copperbell-battle",null);
            if (!won) return (false,"battle-lost",View(q.Id,p));
            // Only the victory advances the prompt and the battle, in one transaction.
            Advance(q,p);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        // Only the instance victory can advance both the Swiftperch prompt and the result listener.
        if (q.Id==66080 && q.IsTrial)
        {
            if (p.Seq!=2 || st?.Type!="talk" || !st.TargetNpcs.SequenceEqual([1003283]) ||
                q.NextSeq(2)!=3 || q.Step(3) is not {Type:"quest-battle",QuestBattleId:36} ||
                q.NextSeq(3)!=255 || questBattleId!=36 || p.Counters.GetValueOrDefault("UI8BH")!=0)
                return (false,"wrong-swiftperch-battle",null);
            if (!won) return (false,"battle-lost",View(q.Id,p));
            Advance(q,p);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        // The sheet has no journal step for QB24. Never persist or emit the internal battle node.
        if (q.Id==65950 && q.IsTrial)
        {
            if (p.Seq!=3 || st?.Type!="talk" || !st.TargetNpcs.SequenceEqual([1002237]) ||
                q.NextSeq(3)!=254 || q.Step(254) is not {Type:"quest-battle",QuestBattleId:24} ||
                q.NextSeq(254)!=4 || questBattleId!=24) return (false,"wrong-shipyard-battle",null);
            if (!won) return (false,"battle-lost",View(q.Id,p));
            Advance(q,p);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (st is null || st.Type != "quest-battle") return (false, "not-a-battle-step", null);
        var known = st.QuestBattleId != 0 ? [st.QuestBattleId] : q.QuestBattleIds;
        if (questBattleId <= 0 || !known.Contains(questBattleId)) return (false, "wrong-battle", null);
        if (q.Id==65872 && (!q.IsTrial || !Catalog.Battles.Served(q.Id) || questBattleId!=39 ||
            p.Seq!=1 || p.Counters.GetValueOrDefault("UI8AL")!=0)) return (false,"captain-battle-unavailable",null);
        if (q.Id is 66216 or 66217 or 66218 && (p.Seq != 2 || p.Counters.GetValueOrDefault("UI8BH") != 1 ||
            (q.Id,questBattleId) is not ((66216,46) or (66217,48) or (66218,47))))
            return (false, "company-range-required", null);
        if (!won) return (false, "battle-lost", View(q.Id, p));
        Advance(q, p);
        return (true, null, View(q.Id, p));
    }

    /// <summary>E25-B instance-entry step: a cleared duty (ContentFinderCondition id) advances every active quest whose current step is an
    /// instance-entry step of that duty (records instances, client-sheet). Several quests may wait for the same duty.</summary>
    public List<(int QuestId, QuestEntry Entry)> DutyCleared(ClientQuestLog log, int cfcId) =>
        ProjectDutyClear(log, cfcId, null);

    internal List<(int QuestId, QuestEntry Entry)> ProjectDutyClear(ClientQuestLog log, int cfcId, int? clearedTerritory)
    {
        var res = new List<(int, QuestEntry)>();
        foreach (var (qid, p) in log.Active)
            if (Catalog.Find(qid) is { } q && q.Step(p.Seq) is { Type: "instance-entry" } step
                && (qid!=66726 || q.OfflineMoogle && !p.MoogleRoute ||
                    MoogleDutyReady(q) && p.MoogleRoute && p.MoogleRegistration!=null &&
                    p.MoogleInstance>0 && !p.MoogleReturned && clearedTerritory==1067)
                && DutyQuestResults.AllowsProjection(q,p.Seq,cfcId,clearedTerritory)
                // 66897 requires the projected result, never just a CFC notification.
                && (qid != 66897 || (p.Seq == 1 && cfcId == 72 && clearedTerritory == 281
                    && step.DutyClearCfcId == 72 && q.NextSeq(1) == 255 && q.Step(255)?.Type == "report"
                    && (q.OfflineLeviathan && !p.LeviathanRoute || q.LeviathanHasDuty && LeviathanTrial &&
                        p is { LeviathanRoute:true,LeviathanRegistration:not null,LeviathanInstance:>0,
                            LeviathanCleared:false,LeviathanReturned:false })))
                && q.InstanceCfcIds.Contains(cfcId) && (step.DutyClearCfcId is null || step.DutyClearCfcId == cfcId))
            {
                Advance(q, p);
                res.Add((qid, View(qid, p)));
            }
        return res;
    }

    public (QuestProgress Progress, QuestEntry Entry) Accept(ClientQuestLog log, QuestDef q, int acceptJob)
    {
        var next = q.NextSeq(0) ?? 255;
        var p = new QuestProgress { Slot = log.FreeSlot(), Seq = next, AcceptJob = acceptJob };
        if (q.BatchRoute)
        {
            p.BatchVersion = 1;
            InitCounters(q, p);
            QuestVars.Seed(q, p);
            log.Active.Add(q.Id, p);
            return (p, View(q.Id, p));
        }
        if (q.Id==66897 && !q.OfflineLeviathan) p.LeviathanRoute=true;
        if (q.Id==66726 && !q.OfflineMoogle) p.MoogleRoute=true;
        if (DawnRequested && IsDawnQuest(q.Id)) p.DawnRoute=true;
        if (q.Id == QuestContest.Quest) p.Contest = new(Guid.NewGuid());
        if(q.ShipParts) p.ShipParts=new(Random.Shared.NextInt64(1,long.MaxValue));
        InitCounters(q, p);
        if (q.Trade is not null && TradeMulti.On) TradeMulti.Seed(q, p);   // E27-handover (off: unchanged)
        QuestVars.Seed(q, p);                                                // E28 quest-var-sync (off: unchanged)
        // ITEM0 uses BH in sequence 1. One dose on acceptance is inferred.
        if (q.Id==66894 && RunService.ScoutsReady(q)) p.Counters["UI8BH"]=1;
        if (q.Id==66318 && q.IsTrial) p.Counters.Clear();
        if (q.Id==66292 && q.IsTrial) p.Counters["UI8BH"]=1;
        if (q.Id==66310 && HornReady(q)) p.AntelopeDeaths=[];
        if (q.Id==66898 && UndergroundReady(q)) p.UndergroundLetter=true;
        if (q.Id==66312 && AmbushLetterReady(q)) p.AmbushLetter=true;
        if (q.Id==66279 && GiftReady(q)) p.TotoGift=true;
        if (q.Id is 69397 or 66273 && WineReady(q))
        {
            p.WineDeaths=[];
            // The scene export lists ITEM0 twice for 66273; the single
            // UI8BH seed and one trade support a single bottle.
            p.Counters["UI8BH"]=q.Id==69397 ? 0 : 1;
        }
        if (q.Id==65906 && FlowersReady(q)) p.FlowersTrial=true;
        if (KeepsakeReady(q))
        {
            p.KeepsakeTrial=true;
            SetKeepsakeItems(p);
        }
        // ITEM0 is assigned to UI8BH. One usable item at acceptance is inferred.
        if (TavernReady(q)) p.Counters["UI8BH"]=1;
        // Trial assumption: Hawthorne hands over the new milkroot at acceptance.
        if (q.Id==66251 && q.IsTrial && next==1)
        {
            p.Counters["UI8BH"]=1;
            p.Counters["UI8BL"]=0;
        }
        // SubWil064: GetEventItems identifies BH, the initial single ore is inferred.
        if (q.IsTrial && q.Id==65843 && q.Step(next) is { } ore && OreStep(ore) && QuestVars.On && QuestVars.SeedOn)
            p.Counters["UI8BH"]=1;
        // Trial: one reusable meter. The item variable is known, its initial value is inferred.
        if (q.IsTrial && q.Id==66537 && next==1 && QuestVars.On && QuestVars.SeedOn) p.Counters["UI8DH"]=1;
        log.Active[q.Id] = p;
        return (p, View(q.Id, p));
    }

    private static void InitCounters(QuestDef q, QuestProgress p)
    {
        p.Counters.Clear();
        if (q.Step(p.Seq) is not { } st) return;
        // A reusable quest item is available only for this encounter. It never
        // creates inventory, and leaving the stage clears it with the other flags.
        if (st.BatchHunt?.NeedsSubdueItem==true) p.Counters["UI8CL"]=1;
        foreach (var k in st.Kills.Where(k => !k.IsEventEnemy)) p.Counters[k.Counter] = 0;
        // E25-B: a multi-target objective shows its ToDo counter from 0 (client to-do list "0/3")
        if (st.Kills.Count == 0 && st.Qty > 1 && st.TodoCounter is { } c && IsObjectiveType(st.Type)) p.Counters[c] = 0;
    }

    private static bool IsObjectiveType(string t) => t is "talk" or "use-emote" or "interact-eobj" or "wait-at-location" or "investigate" or "enter-area" or "use-action-at-location";

    private static bool MushroomStage(QuestStepDef st) =>
        st.Type == "kill" && st.Qty == 3 && st.TodoCounter == "UI8AL" &&
        st.TargetEobjs.Order().SequenceEqual([2001913,2001914,2001915]) &&
        st.Kills.Count == 2 && st.Kills.Any(k => k is { BNpcNameId:223, Counter:"UI8BL", Qty:1 }) &&
        st.Kills.Any(k => k is { BNpcNameId:2157, Counter:"UI8BH", Qty:1 });

    private static bool KillStepDone(QuestDef q, QuestStepDef st, QuestProgress p) =>
        (!q.IsTrial || q.Id!=69391 || (p.Counters.GetValueOrDefault("UI8AL")==1 && p.Counters.GetValueOrDefault("UI8BL")==1))
        && (q.Id != 69394 || p.Seq != 2 || (MushroomStage(st) && st.TargetEobjs.All(t => p.Credited?.Contains(t) == true)))
        && st.Kills.Count > 0 && !st.Kills.Any(k => k.IsEventEnemy)
        && st.Kills.All(k => p.Counters.GetValueOrDefault(k.Counter) >= k.Qty);

    /// <summary>E25-D rule K1 (IC-E25D-K1-1; INFERRED from Sapphire 3.3 ManFst401 onBNpcKill: layout Enemy0 -> setUI8 + setSeq, reference): a step
    /// with event enemies and no ENpc target completes when every member of its group (distinct Level rows) is dead and every counted kill of
    /// the step is full. A step with event enemies AND an ENpc target is K2: whether the kills are required is OPEN, so it never completes by
    /// kills (its quests are not listed).</summary>
    public static bool IsK1Step(QuestStepDef st) => st.Kills.Any(k => k.IsEventEnemy) && st.TargetNpcs.Count == 0;

    private static (int,int) SearchSite(int id) => id switch
    {
        66463=>(2002158,4293213), 66054=>(2002105,4296977), 66345=>(2002033,4286266), 66346=>(2002034,4286899),
        _=>throw new ArgumentOutOfRangeException(nameof(id))
    };
    private static bool SearchGroup(int id, QuestStepDef st)
    {
        if (id==66463)
            return st is {Type:"kill",Seq:1,Kills:[{EventLevelRow:4293214,BNpcNameId:2060,
                Placement:{TerritoryId:155,BNpcBaseId:2196}}]} && IsK1Step(st);
        if (id==66054)
            return st is {Type:"kill",Seq:1,Kills:[{EventLevelRow:4296987,BNpcNameId:1988,
                Placement:{TerritoryId:145,BNpcBaseId:1902}}]} && IsK1Step(st);
        int[] rows=id==66345 ? [4291274,4291279,4291283,4291284,4291285] : [4291318];
        return st is {Type:"kill",Seq:1} && IsK1Step(st) &&
            st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(rows) &&
            st.Kills.All(k=>k.Placement is {TerritoryId:135} site && (site.BNpcBaseId,k.BNpcNameId)==
                (k.EventLevelRow switch {4291285=>(2240,678),4291318=>(1900,1986),_=>(2239,417)}));
    }

    internal static bool RiderAmbush(QuestDef q,QuestStepDef st) =>
        q.IsTrial && q.Id==66422 && st is {Type:"kill",Seq:1,TargetNpcs:[1006731],TodoCounter:"UI8AL",Qty:2}
        && st.Kills.Count==2 && st.Kills.All(k=>k.IsEventEnemy && k.BNpcNameId==1989 && k.Placement?.TerritoryId==155)
        && st.Kills.Any(k=>k.EventLevelRow==4289901 && k.Placement?.BNpcBaseId==724)
        && st.Kills.Any(k=>k.EventLevelRow==4289905 && k.Placement?.BNpcBaseId==725);

    internal static bool SaluteAmbush(QuestDef q,QuestStepDef st) =>
        q.IsTrial && q.Id==66538 && st is {Seq:1,Type:"kill",TargetNpcs:[],TargetEobjs:[2002238]} &&
        st.TargetEobjPlacements.Contains((2002238,4300142)) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(new[]{4300144,4300145}) &&
        st.Kills.All(k=>k is {IsEventEnemy:true,BNpcNameId:57,Placement:{TerritoryId:156,BNpcBaseId:55}});

    internal static bool SnowAmbush(QuestDef q,QuestStepDef st) =>
        q.IsTrial && q.Id==66475 && st is {Seq:1,Type:"kill",TargetNpcs:[],TargetEobjs:[2002170]} &&
        st.TargetEobjPlacements.Contains((2002170,4297129)) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(new[]{4297103,4297104,4297106}) &&
        st.Kills.All(k=>k is {BNpcNameId:46,Placement:{TerritoryId:155,BNpcBaseId:46}});

    internal static bool CargoAmbush(QuestDef q,QuestStepDef st) =>
        q.IsTrial && q.Id==66425 && st is {Type:"kill",Seq:1,TodoCounter:"UI8AH",Qty:3,TargetNpcs:[]}
        && st.TargetEobjPlacements.Count()==3 && st.TargetEobjPlacements.Contains((2002261,4291275))
        && st.TargetEobjPlacements.Contains((2002111,4290066)) && st.TargetEobjPlacements.Contains((2002110,4290065))
        && st.Kills.Count==3 && Enumerable.Range(0,3).All(i=>st.Kills.Any(k=>k.IsEventEnemy && k.BNpcNameId==1989
            && k.EventLevelRow==4290078+i && k.Placement?.TerritoryId==155 && k.Placement.BNpcBaseId==724+i));

    private static bool RelayStep(QuestStepDef st) =>
        st is {Seq:1,Type:"kill",TargetNpcs:[]} &&
        st.TargetEobjPlacements.SetEquals([(2002230,4300103),(2002231,4300104),(2002232,4300105),(2002233,4300106),(2002234,4300107)]) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(new[]{4300120,4300124,4300125,4300128}) &&
        st.Kills.All(k=>k is {IsEventEnemy:true,BNpcNameId:46,Placement:{TerritoryId:156,BNpcBaseId:46}});

    // Inferred from the two encounter messages and the nearest TC Level points.
    private static int RelayOwner(int row) => row switch
    {
        4300120 or 4300124 or 4300125 => 2002230,
        4300128 => 2002232,
        _ => 0
    };

    private static void UpdateRelays(QuestDef q,QuestStepDef st,QuestProgress p)
    {
        var done=p.Credited!;
        foreach (var (site,key) in new[]{(2002231,"UI8AL"),(2002233,"UI8BH"),(2002234,"UI8BL")})
            if (done.Contains(site)) p.Counters[key]=1;
        int count=st.TargetEobjs.Count(site=>done.Contains(site) &&
            st.Kills.Where(k=>RelayOwner(k.EventLevelRow)==site).All(k=>done.Contains(k.EventLevelRow)));
        p.Counters["UI8AH"]=count;
        if (count==5 && K1Done(st,p)) Advance(q,p);
    }

    private static bool MarshSearch(QuestStepDef st) =>
        st is {Seq:1,Type:"kill",TargetNpcs:[],TargetEobjs:[2002201]} &&
        st.TargetEobjPlacements.Contains((2002201,4301936)) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(new[]{4301976,4301980,4301981,4301983}) &&
        st.Kills.All(k=>k is {IsEventEnemy:true,BNpcNameId:43,Placement:{TerritoryId:156,BNpcBaseId:43}});

    private static bool CaveSearch(QuestStepDef st) =>
        st is {Seq:2,Type:"kill",TargetNpcs:[],TargetEobjs:[2002265]} &&
        st.TargetEobjPlacements.Contains((2002265,4301773)) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(new[]{4301775,4301776,4301778}) &&
        st.Kills.All(k=>k is {IsEventEnemy:true,BNpcNameId:236,Placement:{TerritoryId:155,BNpcBaseId:305}});

    private static bool GuardianStep(QuestStepDef st) =>
        st is {Seq:2,Type:"kill",TargetNpcs:[],Kills:[{EventLevelRow:4300668,
            BNpcNameId:1982,Placement:{TerritoryId:148,BNpcBaseId:1894}}]} &&
        st.TargetEobjPlacements.Contains((2002195,4300667));

    // SubWil095. Three distinct EOBJECT/ENEMY pairs. Keep the older receipt replay separate.
    private static readonly (int Object,int Site,int Enemy)[] StoneSites =
        [(2001368,3951891,3952090),(2001369,3951893,3952281),(2001735,4161181,3952286)];

    private static bool StoneRoute(QuestDef q) => q.Id==66039 && q.IsTrial && q.Step(1)?.Type!="station-proof";
    private static bool StoneReady(QuestDef q) =>
        ReportTrades && QuestVars.On && QuestVars.SeedOn && q.IssuerNpc==1002061 && q.ReceiverNpc==1002061 &&
        q.Previous.SequenceEqual([65864]) && q.NextSeq(0)==1 && q.NextSeq(1)==255 &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1002061} &&
        q.Step(1) is {Type:"kill",TargetNpcs:[],Qty:3,TodoCounter:"UI8AH",Kills.Count:3} st &&
        st.TargetEobjPlacements.SetEquals(StoneSites.Select(s=>(s.Object,s.Site))) &&
        st.Kills.All(k=>k.IsEventEnemy && k is {BNpcNameId:901,Placement:{BNpcBaseId:187,TerritoryId:140}}) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual(StoneSites.Select(s=>s.Enemy));

    private static bool StonePending(QuestProgress p,int row) => p.Seq==1 && p.Credited is {} done &&
        !done.Contains(row) && StoneSites.Any(s=>s.Enemy==row && done.Contains(s.Site));

    private static bool OreStep(QuestStepDef st) =>
        st is {Seq:1,Type:"kill",TargetNpcs:[],Qty:3,TodoCounter:"UI8AL",Kills.Count:3} &&
        st.TargetEobjPlacements.SetEquals([(2000268,3505674)]) &&
        st.Kills.All(k=>k.IsEventEnemy && k is {BNpcNameId:575,Placement:{BNpcBaseId:187,TerritoryId:141}}) &&
        st.Kills.Select(k=>k.EventLevelRow).Order().SequenceEqual([3785130,3785131,3785134]);

    // Adapted opening wave followed by two reinforcements. Only committed kills survive a reload.
    private static bool OrePending(QuestProgress p,int row) =>
        p.Credited is { } done && done.Contains(3505674) && !done.Contains(row) &&
        (row==3785130 || (done.Contains(3785130) && row is 3785131 or 3785134));

    private static bool SearchReady(QuestDef q,QuestStepDef st,QuestProgress p) =>
        q.IsTrial && q.Id==66537 ? RelayStep(st) :
        q.IsTrial && q.Id==66522 ? MarshSearch(st) && p.Credited?.Contains(2002201)==true :
        q.IsTrial && q.Id==66518 ? CaveSearch(st) && p.Credited?.Contains(2002265)==true :
        q.IsTrial && q.Id==69406 ? GuardianStep(st) && p.Credited?.Contains(2002195)==true :
        q.IsTrial && q.Id==66446 ? st is {Seq:1,Type:"kill",TargetNpcs:[],Kills:[{EventLevelRow:4293113,
            BNpcNameId:1991,Placement:{TerritoryId:155,BNpcBaseId:1904}}]} :
        q.IsTrial && q.Id==66538 ? SaluteAmbush(q,st) && p.Credited?.Contains(4324033)==true :
        q.IsTrial && q.Id==66475 ? SnowAmbush(q,st) && p.Credited?.Contains(4297079)==true :
        q.IsTrial && q.Id==66425 ? CargoAmbush(q,st) && p.Credited?.Contains(4290068)==true :
        q.IsTrial && q.Id==66422 ? RiderAmbush(q,st) && p.Credited?.Contains(4289908)==true :
        q.VineyardTrial ? q.Id==66386 && p.Seq==2 && p.Credited?.Contains(2002062)==true :
        q.EggTrial ? p.Seq==1 && p.Credited?.Contains(2002646)==true :
        q.Bait is { } bait ? p.Seq==bait.Seq+1 && p.Credited?.Contains(bait.Wait)==true :
        !q.SearchTrial || (p.Credited?.Contains(SearchSite(q.Id).Item1)==true && SearchGroup(q.Id,st));

    private static bool K1Done(QuestStepDef st, QuestProgress p) => IsK1Step(st)
        && st.Kills.Where(k => k.IsEventEnemy).All(k => p.Credited?.Contains(k.EventLevelRow) == true)
        && st.Kills.Where(k => !k.IsEventEnemy).All(k => p.Counters.GetValueOrDefault(k.Counter) >= k.Qty);

    /// <summary>E25-D: the event enemies the front should have alive for the quest's current step (members not yet credited): Level row,
    /// BNpcName, TC name. Empty when the step has none. Where and when to spawn them (sequence start, EObj interaction, item use, area entry)
    /// is the front's (work/e25d/for-A.md); the rules only keep the group.</summary>
    public IReadOnlyList<QuestKillDef> EventEnemyGroup(ClientQuestLog log, QuestDef q)
    {
        if (!log.Active.TryGetValue(q.Id, out var p) || q.Step(p.Seq) is not { } st) return [];
        if (q.ShipParts || p.ShipParts!=null)
            return q.ShipParts && p.Seq==2 ? st.Kills.Where(k=>ShipPartsRoute.Pending(p.ShipParts,k.EventLevelRow)).ToList() : [];
        if (StoneRoute(q))
            return p.Seq==1 && StoneReady(q) ? st.Kills.Where(k=>StonePending(p,k.EventLevelRow)).ToList() : [];
        if (q.Id==65843 && q.IsTrial)
            return OreStep(st) ? st.Kills.Where(k=>OrePending(p,k.EventLevelRow)).ToList() : [];
        if (!SearchReady(q,st,p)) return [];
        return st.Kills.Where(k => k.IsEventEnemy && p.Credited?.Contains(k.EventLevelRow) != true &&
            (!q.IsTrial || q.Id!=66537 || p.Credited?.Contains(RelayOwner(k.EventLevelRow))==true)).ToList();
    }

    /// <summary>E25-D K1: one event enemy of the quest died. <paramref name="levelRow"/> is the TC Level row the front spawned it from; the
    /// BNpcName must match that member (a mismatch is refused, not guessed). Each member counts once (QuestProgress.Credited, cleared on
    /// advance, so saves without event enemies keep their bytes). The step's ToDo counter, when it has one, shows the members credited so far
    /// (INFERRED). Refusals: not-active, not-an-event-enemy (row not in the current step), wrong-bnpcname, already-credited.</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) EventEnemyKilled(ClientQuestLog log, QuestDef q, int levelRow, int bnpcNameId)
    {
        if (q.Id is 67121 or 67128) return (false,"confirmed-field-action-required",null);
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        var st = q.Step(p.Seq);
        var member = st?.Kills.FirstOrDefault(k => k.IsEventEnemy && k.EventLevelRow == levelRow);
        if (st is null || member is null) return (false, "not-an-event-enemy", null);
        if (q.ShipParts || p.ShipParts!=null)
            return q.ShipParts ? ShipPartsRoute.Defeat(p,levelRow,bnpcNameId) : (false,"ship-route-disabled",null);
        if (StoneRoute(q))
        {
            if (bnpcNameId!=901 || !StoneReady(q) || !StonePending(p,levelRow))
                return (false,"wrong-stone-ambush",null);
            // Trial assumption: the matching enemy drops the stone directly. The script requires three at report.
            p.Credited!.Add(levelRow);
            var collected=StoneSites.Count(s=>p.Credited.Contains(s.Enemy));
            p.Counters["UI8AH"]=p.Counters["UI8CH"]=collected;
            if (collected==3)
            {
                Advance(q,p);
                p.Counters.Remove("UI8CH");
                p.Counters["UI8BH"]=collected;
            }
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65843 && q.IsTrial && (!OreStep(st) || !OrePending(p,levelRow) || bnpcNameId!=575))
            return (false,"wrong-ore-ambush",null);
        if (!SearchReady(q,st,p)) return (false,"search-first",null);
        if (q.IsTrial && q.Id==66537 && p.Credited?.Contains(RelayOwner(levelRow))!=true)
            return (false,"relay-first",null);
        if ((bnpcNameId != 0 || (q.Id is 65923 or 66422 or 66425 or 66446 or 66475 or 66518 or 66522 or 66537 or 66538 or 69406 && q.IsTrial) || q.SearchTrial || q.Bait!=null || q.EggTrial || q.VineyardTrial) && member.BNpcNameId != bnpcNameId) return (false, "wrong-bnpcname", null);
        p.Credited ??= [];
        if (!p.Credited.Add(levelRow)) return (false, "already-credited", null);
        // ToDo 255 is a separate field encounter. Only the two cargo objects count.
        if (q.IsTrial && q.Id==65923) return (true,null,View(q.Id,p));
        if (q.IsTrial && q.Id==66537)
        {
            UpdateRelays(q,st,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id is 66425 or 66475 or 66538 && q.IsTrial)
        {
            p.Counters[q.Id==66425?"UI8BL":"UI8AL"]=st.Kills.Count(k=>p.Credited.Contains(k.EventLevelRow));
            return (true,null,View(q.Id,p));
        }
        if (st.TodoCounter is { } c) p.Counters[c] = Math.Min(15, st.Kills.Count(k => k.IsEventEnemy && p.Credited.Contains(k.EventLevelRow)));
        if (K1Done(st, p)) Advance(q, p);
        return (true, null, View(q.Id, p));
    }

    // The Limsa speech is addressed to an NPC. The other two use event objects.
    // Reject missing or disabled rule 8 data instead of treating the first speech as all three.
    public static bool SpeechEnabled => QuestVars.On && QuestVars.CompleteAll &&
        Environment.GetEnvironmentVariable("OF_ROOM_WARP")=="1" && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable("OF_QUEST_EOBJ")=="1" && Environment.GetEnvironmentVariable("OF_QUEST_EOBJ_SPAWN")=="1";

    internal static bool SpeechReady(QuestDef q) =>
        SpeechEnabled && q.Previous.SequenceEqual([65879]) && q.IssuerNpc==1005116 && q.ReceiverNpc==1005122 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,255]) && q.Step(1) is {Type:"talk",TargetNpcs:[1003785]} &&
        q.Step(2) is {} speech && SpeechTargets(q,speech) && q.Step(255) is {Type:"report",TargetNpcs:[1005122]} &&
        q.Rewards.OptionalItems.Count==0;

    private static bool SpeechTargets(QuestDef q, QuestStepDef st) =>
        st.Type == "interact-eobj" && st.TargetNpcs.SequenceEqual([1001029]) &&
        st.TargetEobjPlacements.SetEquals([(2001690,4106969),(2001691,4106943)]) &&
        st.TargetEobjs.Order().SequenceEqual([2001690,2001691]) &&
        QuestVars.Rule8(q,2) is { Kind: "per-target", Targets.Count: 3 } row &&
        row.Target(1001029) is { Var: "UI8AL", Threshold: 1 } &&
        row.Target(2001690) is { Var: "UI8BH", Threshold: 1 } &&
        row.Target(2001691) is { Var: "UI8BL", Threshold: 1 };

    /// <summary>Talk objective: the NPC must be a target of the current talk step. Advances to the next sequence.</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) Talk(ClientQuestLog log, QuestDef q, int npc)
    {
        if (q.Id == QuestContest.Quest) return (false, "contest-return-required", null);
        if (q.Id is 67121 or 67128 && !ExpansionField.Ready(q)) return (false,"expansion-field-disabled",null);
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        if (q.Id==66726 && (!q.OfflineMoogle || p.MoogleRoute)) return (false,"moogle-field-required",null);
        if (IsDawnQuest(q.Id) && (DawnRequested || p.DawnRoute) && !DawnReady(q)) return (false,"dawn-unavailable",null);
        if (q.Id==66005 && q.IsTrial && p.Seq==4) return (false,"instance-result-required",null);
        if (q.Id is >=65957 and <=65960 && q.IsTrial)
        {
            if (!ForkReady(q) || q.Step(p.Seq) is not {Type:"talk"} talk || !talk.TargetNpcs.Contains(npc) ||
                !RunService.ForkProgress(q.Id,p)) return (false,"invalid-fork-talk",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id is 65962 or 65963 && q.IsTrial && (!BanquetReady(q) ||
            (q.Id,p.Seq,npc) is not ((65962,1,1001353) or (65963,1,1010997) or (65963,2,1010998))))
            return (false,"invalid-banquet-talk",null);
        if (q.Id==65956 && q.IsTrial &&
            (!Search65956Ready(q) || !p.Search65956Found || (p.Seq,npc) is not ((2,1011612) or (3,1010979))))
            return (false,"invalid-search-talk",null);
        if (q.Id==65906 && (FlowersOn || p.FlowersTrial) &&
            (!FlowersReady(q) || !p.FlowersTrial || p.Seq!=1 || p.FlowerTrades!=0 || npc!=1010903))
            return (false,"invalid-flowers-talk",null);
        if (q.Id==65901 && (!CrateReady(q) || p.Seq!=3 || npc!=1010853 || !p.CrateDelivered ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return (false,"crate-delivery-required",null);
        if (q.Id==65899 && (!PillarsReady(q) || p.Seq!=1 || npc!=1010844)) return (false,"pillars-talk-required",null);
        if (q.Id==65624 && (!MarshalEnabled || !Marshal101.Ready(q) ||
            (p.Seq,npc) is not ((1,1010045) or (2,1010533)))) return (false,"marshal-talk-required",null);
        if (q.Id==66992 && (!Duel89.Ready(q) || p.Seq!=1 || npc!=1008980)) return (false,"duel-required",null);
        var st = q.Step(p.Seq);
        if (q.Id==69396 && (KeepsakeOn || p.KeepsakeTrial))
        {
            if (!KeepsakeReady(q) || !KeepsakeItems(p) ||
                (p.Seq,npc) is not ((1,1003272) or (3,1007721) or (4,1003393)))
                return (false,"invalid-keepsake-talk",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id is 66280 or 66282 && q.IsTrial && (!RunService.SylphLetterReady(q) ||
            (q.Id,p.Seq,npc)!=(66282,1,1003785))) return (false,"wrong-sylph-talk",null);
        if (q.Id==66883 && q.IsTrial)
        {
            if (!RunService.InquiryReady(q) || (p.Seq,npc) is not ((1,1008600) or (3,1008604) or
                (4,1008608) or (5,1001353) or (7,1001353) or (8,1008608)))
                return (false,"invalid-inquiry-talk",null);
            Advance(q,p);
            if (p.Seq!=6) p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66895 && q.IsTrial)
        {
            if (!RunService.GatesReady(q) || p.Seq!=4 || npc!=1008706 || !RunService.GatesCleared(p))
                return (false,"gates-incomplete",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==69421 && (!ThunderReady(q) || (p.Seq,npc) is not ((1,1009098) or (2,1033555) or (3,1009119))))
            return (false,"thunder-talk-required",null);
        if (q.Id==65620 && q.IsTrial && (!IceReady(q) || (p.Seq,npc) is not ((2,1009996) or (3,1010054))))
            return (false,"invalid-ice-talk",null);
        if (q.IsTrial && q.Id is >=67116 and <=67119 && (!HwProgress(q,p) ||
            q.Step(p.Seq) is not {Type:"talk"} hwTalk || !hwTalk.TargetNpcs.Contains(npc)))
            return (false,"invalid-hw-talk",null);
        if (q.Id==70127 && (!BridgeReady(q) || p.Seq!=3 || npc!=1010978 || !p.BridgeReturned || !BridgeWon(p)))
            return (false,"bridge-return-required",null);
        if (q.Id==65905 && q.IsTrial && (!RiftReady(q) || p.Seq!=1 || npc!=1010879 ||
            p.RiftArrived || p.RiftReturned || p.RiftRegistration!=null || p.RiftInstance!=0 || p.PendingDutyReturn!=null))
            return (false,"invalid-rift-talk",null);
        if (q.Id==65902 && q.IsTrial && (!TowerReady(q) || (p.Seq,npc) is not ((1,1008969) or (2,1010881) or (5,1010881) or (6,1010857)) ||
            (p.Seq>=5 && !TowerReturnConfirmed(p)))) return (false,"invalid-tower-talk",null);
        if (q.Id==65611 && q.IsTrial && (!SnowReady(q) || (p.Seq,npc) is not ((1,1010001) or (2,1009996) or (3,1010054))))
            return (false,"invalid-snow-talk",null);
        if (q.Id==65614 && q.IsTrial && (!CouncilReady(q) ||
            (p.Seq,npc,p.CouncilConfirmed) is not ((1,1010191,false) or (2,1009130,false) or (4,1009130,true))))
            return (false,"invalid-council-talk",null);
        if (q.Id==65618 && q.IsTrial && (!ScholarReady(q) || (p.Seq,npc)!=(2,1010039)))
            return (false,"invalid-scholar-talk",null);
        if (q.Id==65588 && (!ScribeReady(q) || (p.Seq,npc) is not ((1,1010078) or (2,1009959))))
            return (false,"invalid-scribe-talk",null);
        if (q.Id==66996)
        {
            if (!UniformsReady(q) || (p.Seq,npc) is not ((1,1008997) or (3,1009021)))
                return (false,"invalid-uniforms-talk",null);
            Advance(q,p);
            if (p.Seq!=2) p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66894 && q.IsTrial) return (false,"scout-action-required",null);
        if (q.Id==65589)
        {
            if (!RunService.FourthReady(q) || (p.Seq,npc) switch
                {
                    (1,1010078) or (2,1009962)=>p.Station is not {History.Length:0},
                    (3,1009966)=>!RunService.FourthRescue(p),
                    (5,1009112)=>!RunService.FourthComplete(p),
                    _=>true
                }) return (false,"invalid-fourth-talk",null);
            Advance(q,p);
            p.Counters.Clear();
            if (p.Seq==3) p.Counters["UI8AL"]=0;
            if (p.Seq==4) p.Counters["UI8AH"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65954 && q.IsTrial)
        {
            if (!RunService.CrossroadsReady(q) || st is not {Type:"talk"} || !st.TargetNpcs.Contains(npc) ||
                p.Station is not {History.Length:0}) return (false,"invalid-crossroads-talk",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65904)
        {
            if (!RunService.InterceptReady(q) || st is not {Type:"talk"} || !st.TargetNpcs.Contains(npc) ||
                (p.Seq<3 ? p.Station is not {History.Length:0} : !RunService.InterceptComplete(p)))
                return (false,"invalid-intercept-talk",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65900)
        {
            if (!RunService.MarketReady(q) || p.Seq!=1 || npc!=1010846 || p.Station is not {History.Length:0})
                return (false,"invalid-market-talk",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65613)
        {
            if (!RunService.HarriersReady(q) || st is not {Type:"talk"} || !st.TargetNpcs.Contains(npc) ||
                (p.Seq<5 ? p.Station is not {History.Length:0} : !RunService.HarriersComplete(p)))
                return (false,"invalid-harriers-talk",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66995)
        {
            if (!RunService.FrostReady(q) || st is not {Type:"talk"} || !st.TargetNpcs.Contains(npc) ||
                (p.Seq<3 ? p.Station is not {History.Length:0} : !RunService.FrostComplete(p)))
                return (false,"invalid-frost-talk",null);
            Advance(q,p);
            p.Counters.Clear();
            if (p.Seq==3) p.Counters["UI8AL"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==69419)
        {
            if (!RunService.UprisingReady(q) || p.Seq!=2 || npc!=1009050 || !RunService.UprisingComplete(p))
                return (false,"invalid-uprising-talk",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66888)
        {
            if (!RunService.CaravanReady(q) || (p.Seq,npc) switch
                {
                    (1,1008632)=>p.Station is not {History.Length:0},
                    (3,1008640)=>!RunService.CaravanComplete(p),
                    _=>true
                }) return (false,"invalid-caravan-talk",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66882)
        {
            if (!RunService.CrystalTheftReady(q) || (p.Seq,npc) switch
                {
                    (1,1002058)=>p.Station is not {History.Length:0},
                    (3,1008598)=>!RunService.TheftComplete(p),
                    _=>true
                }) return (false,"invalid-theft-talk",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66728)
        {
            if (!RunService.WhiteTrailReady(q) || (p.Seq,npc) switch
                {
                    (1,1007478)=>p.Station is not {History.Length:0},
                    (7,1007751)=>!RunService.TrailComplete(p),
                    _=>true
                }) return (false,"invalid-trail-talk",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66993)
        {
            if (!RecruitmentReady(q) || st is not {Type:"talk"} || !st.TargetNpcs.Contains(npc))
                return (false,"invalid-recruitment-talk",null);
            if (p.Seq is 2 or 5 or 8)
            {
                p.Credited??=[];
                if (p.Credited.Any(id=>!st.TargetNpcs.Any(target=>target==id)) ||
                    p.Counters.GetValueOrDefault("UI8AL")!=p.Credited.Count)
                    return (false,"invalid-recruitment-state",null);
                if (!p.Credited.Add(npc)) return (false,"already-credited",null);
                p.Counters["UI8AL"]=p.Credited.Count;
                if (p.Credited.Count<st.Qty) return (true,null,View(q.Id,p));
            }
            Advance(q,p);
            p.Counters.Clear();
            if (p.Seq is 2 or 5 or 8) p.Counters["UI8AL"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66979)
        {
            if (!UnrestReady(q) || (p.Seq,npc) is not ((1,1008700) or (2,1004576) or
                (3,1001484 or 1001605) or (4,1006359) or (5,1009049))) return (false,"invalid-unrest-talk",null);
            if (p.Seq==3)
            {
                // The guards share a UI counter. Persist their distinct identities across reconnects.
                p.Credited??=[];
                if (p.Credited.Any(id=>id is not (1001484 or 1001605)) || !p.Credited.Add(npc))
                    return (false,"already-credited",null);
                p.Counters["UI8AL"]=p.Credited.Count;
                if (p.Credited.Count<2) return (true,null,View(q.Id,p));
            }
            Advance(q,p);
            p.Counters.Clear();
            if (p.Seq==3) p.Counters["UI8AL"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==69410 && q.IsTrial)
        {
            if (!RunService.ChaseReady(q) || p.Station==null ||
                (p.Seq,npc) is not ((1,1007722) or (2,1006273) or (3,1006309 or 1006306) or (4,1006305) or (6,1007738)) ||
                (p.Seq==6 && !RunService.ChaseCleared(p))) return (false,"invalid-chase-talk",null);
            // Both interviews use AL, so retain their identities independently of the count.
            if (p.Seq==3)
            {
                p.Credited??=[];
                if (!p.Credited.Add(npc)) return (false,"already-credited",null);
                p.Counters["UI8AL"]=p.Credited.Count;
                if (p.Credited.Count<2) return (true,null,View(q.Id,p));
            }
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66337 && q.IsTrial && (!RunService.ManorReady(q) || p.Seq!=4 || npc!=1006263 ||
            p.Station is not {History:[var arrival]} || arrival!=RunService.ManorProof))
            return (false,"wrong-manor-talk",null);
        if (q.Id==66050 && q.IsTrial && (!RunService.TotoReady(q) || p.Seq!=1 || npc!=1000393))
            return (false,"wrong-toto-briefing",null);
        if (q.Id is 66311 or 66314 && q.IsTrial && (!RunService.AmbushReady(q) ||
            (q.Id,p.Seq,npc) is not ((66311,1,1006219) or (66311,2,1000332) or (66311,4,1006679) or (66314,2,1006228)) ||
            (p.Seq>RunService.ReceiptRoute(q.Id)!.Value.Seq && !RunService.AmbushCleared(q.Id,p.Station))))
            return (false,"invalid-ambush-talk",null);
        if (q.Id==69398 && q.IsTrial && (!RunService.PursuitReady(q) ||
            (p.Seq,npc) is not ((1,1006199) or (3,1006201)) ||
            (p.Seq==3 && !RunService.PursuitGuard(p.Station)))) return (false,"wrong-pursuit-talk",null);
        if (TavernRoute(q) && (TavernOn || p.Station!=null)) return (false,"use-tavern-item",null);
        if (q.Id==66251 && q.IsTrial)
        {
            if (!ContactReady(q) || (p.Seq,npc) is not ((1,1006188) or (2,1000580)) ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Counters.GetValueOrDefault("UI8BL")!=p.Seq-1)
                return (false,"contact-briefing-required",null);
            Advance(q,p);
            // The second item, the letter, is issued at the travel briefing.
            p.Counters["UI8BH"]=p.Counters["UI8BL"]=1;
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && (q.Id,p.Seq) is (65856,4) or (65950,3) or (66080,2) or (66087,1) or (66087,2) or (66196,4)) return (false,"instance-result-required",null);
        if (q.Id==66541 && q.IsTrial && p.Seq is >=4 and <=7)
            return (false,"workshop-ride-required",null);
        if (q.Id==66422 && q.IsTrial && p.Seq==1)
        {
            if (npc!=1006731 || st==null || !SearchReady(q,st,p) ||
                !st.Kills.All(k=>p.Credited?.Contains(k.EventLevelRow)==true) || p.Counters.GetValueOrDefault("UI8AL")!=2)
                return (false,"rider-not-rescued",null);
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id == 66047 && p.Seq == 2 && npc == 1001029)
        {
            if (st is null || !SpeechTargets(q,st)) return (false, "speech-targets-unavailable", null);
            return Credit(q,p,st,npc,1);
        }
        if (q.IsTrial && q.Id==66446 && p.Seq==2 &&
            // The sheet owns UI8AL here. Rule8 intentionally refuses a second writer.
            (st is not {Type:"talk",Qty:3,TodoCounter:"UI8AL",TargetNpcs.Count:3} ||
             !st.TargetNpcs.Order().SequenceEqual(new[]{1006408,1006409,1006410}) ||
             npc is <1006408 or >1006410 || QuestVars.Rule8(q,2)!=null))
            return (false,"invalid-rescue-target",null);
        if (q.Id==66255 && p.Seq==1 && p.Station!=null && QuestVars.Rule8(q,1) is null)
            return (false, "interview-counters-unavailable", null);
        // E25-B: the attune-aetheryte step (冒險者入門 variants) ends with a talk; it needs an attunement first (log.Attuned non-empty: which
        // aetheryte is not in the step data, INFERRED: the city aetheryte of the quest's start area)
        if (st is { Type: "attune-aetheryte" } && st.TargetNpcs.Contains(npc) && log.Attuned.Count == 0) return (false, "attune-first", null);
        if (st is null || st.Type is not ("talk" or "attune-aetheryte")) return (false, "not-a-talk-step", null);
        if (!st.TargetNpcs.Contains(npc)) return (false, "wrong-npc", null);
        if (q.IsTrial && q.Id==66412 && p.Seq is 2 or 4)
        {
            bool first=p.Seq==2;
            if (!QuestVars.On || !QuestVars.SeedOn || st.TargetNpcs.Count!=4 ||
                st.TodoCounter!=(first?"UI8AL":"UI8AH") ||
                (first ? npc is <1006345 or >1006348 :
                    npc is not (1006344 or 1006349 or 1006350 or 1006351) ||
                    QuestVars.Rule8(q,4) is not {Kind:"per-target",Targets.Count:4} batch || batch.Target(npc)==null))
                return (false,"missing-funeral-counters",null);
            if (p.Credited?.Contains(npc)==true) return (false,"already-credited",null);
            string item=first?"UI8BH":npc==1006344?"UI8CL":"UI8DH";
            p.Counters[item]=p.Counters.GetValueOrDefault(item)+1;
            return Credit(q,p,st,npc,4);
        }
        if (q.IsTrial && q.Id==66391 && p.Seq==3)
        {
            if (QuestVars.Rule8(q,3) is not {Kind:"per-target",Targets.Count:5} guests || guests.Target(npc)==null)
                return (false,"missing-guest-counters",null);
            return Credit(q,p,st,npc,5);
        }
        if (q.Id==66001 && p.Seq==1)
        {
            // Shared UI8AL is a display count. Only distinct farmer identities prove completion.
            if (st.Type!="talk" || st.Qty!=5 || st.TodoCounter!="UI8AL" ||
                !st.TargetNpcs.Order().SequenceEqual(Enumerable.Range(1002635,5)) || q.NextSeq(1)!=255)
                return (false,"invalid-farmer-step",null);
            p.Credited ??= [];
            if (!p.Credited.Add(npc)) return (false,"already-credited",null);
            var count=st.TargetNpcs.Count(n=>p.Credited.Contains(n));
            p.Counters["UI8AL"]=Math.Max(count,Math.Clamp(p.Counters.GetValueOrDefault("UI8AL"),0,4));
            if (count==5) Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        // E25-B IC-QSTEP-1: a talk step with ToDo qty > 1 (e.g. talk to three people) needs that many distinct NPCs, at most the number of targets
        return Credit(q, p, st, npc, st.Type == "talk" ? Math.Min(st.Qty, Math.Max(1, st.TargetNpcs.Count)) : 1);
    }

    // Narrow scope: only direct NpcTrade calls with one literal event item.
    // Ordinary inventory deliveries still require an authoritative stack selection.
    public readonly record struct EventItemReceipt(int Seq, int Item, int Quantity);
    public static bool RequiresEventItem(int id) => id==67122 || id==69412 && DawnRequested ||
        (id is 65839 or 65916 or 65982 or 65864 or 66225) && Environment.GetEnvironmentVariable("OF_QUEST_ITEM_RECEIPTS") == "1";

    private static bool EventItemRouteReady(QuestDef q) => q.Id==67122 ? ExpansionInteractions.Ready(q) :
        q.Id==69412 ? DawnEnabled && q.Trade==null && q.Step(255)?.ReportTradeNpc==1006530 :
        QuestVars.On && QuestVars.SeedOn && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
        Environment.GetEnvironmentVariable(TradeMulti.HandOverSwitch)=="1" &&
        (q.Id==65839 || ReportTrades) && q.Trade==null &&
        q.Step(255)?.ReportTradeNpc==q.ReceiverNpc;

    private static bool HasEventItem(QuestDef q, QuestProgress p, int npc, int item)
    {
        string? counter = (q.Id,p.Seq,npc,item) switch
        {
            (65839,1,1001455,2000199) or (65916,1,1001280,2000186) or (65982,255,1000100,2000240) or
            (65864,255,1002061,2000368) or (66225,255,1000972,2000520) => "UI8BH",
            (65839,255,1001541,2000238) or (65916,2,1000483,2000187) => "UI8BL",
            (65916,255,1000741,2000188) => "UI8CH",
            (67122,1,1011903,2001573) or (69412,255,1006530,2002997) => "UI8BH",
            _ => null
        };
        var stage = q.Step(p.Seq);
        return counter!=null && stage?.Type==(p.Seq==255 ? "report" : "deliver-item") &&
            stage.TargetNpcs is [var target] && target==npc &&
            q.Vars?.At(p.Seq)?.Items.Where(x=>x.Seed==1).ToArray() is [{EventItemId:var expected,Var:var key}] &&
            expected==item && key==counter && p.Counters.GetValueOrDefault(counter)==1;
    }

    /// <summary>Event-item routes require the server counter and a matching receipt. Legacy E16 hand-over (NpcTrade) step, opt-in (OF_QUEST_ALLOW_HANDOVER=1 on the host): the NPC must be a target of the current step.
    /// A "deliver-item" step advances to the next sequence (the hand-over IS the objective); on the "report" step the hand-over is acknowledged
    /// without a change (the reward scene's complete op finishes the quest). implementation_choice: the handed items are quest event items
    /// (EventItem 2000xxx, e.g. 65839) that the TC inventory model does not hold, so nothing is removed; the answer carrier of the client's trade
    /// window is unmeasured (M2).</summary>
    public (bool Ok, string? Reason, QuestEntry? Entry) HandOver(ClientQuestLog log, QuestDef q, int npc,
        int eventItem=0, EventItemReceipt? receipt=null)
    {
        if (!log.Active.TryGetValue(q.Id, out var p)) return (false, "not-active", null);
        if (q.Id==69412 && (DawnRequested || p.DawnRoute) &&
            (!DawnReady(q) || p.VerifiedReportItem!=0)) return (false,"dawn-trade-unavailable",null);
        if (RequiresEventItem(q.Id))
        {
            if (!EventItemRouteReady(q) || receipt is not { Quantity:1 } proof || proof.Seq!=p.Seq ||
                eventItem!=0 || !HasEventItem(q,p,npc,proof.Item))
                return (false,"event-item-proof-required",null);
            if (q.Id==67122)
            {
                if (p.ExpansionReceipt!=null || p.Counters.GetValueOrDefault("UI8AL")!=0)
                    return (false,"inconsistent-delivery",null);
                Advance(q,p);
                p.ExpansionReceipt = new(q.Id,proof.Seq,proof.Item,[npc]);
                return (true,null,View(q.Id,p));
            }
            if (p.Seq==255)
            {
                // Keep the item until reward settlement. A retry certifies the same transfer.
                p.ReportTradeConfirmed=npc;
                if (q.Id==69412) p.DawnRoute=true;
                p.VerifiedReportItem=proof.Item;
                return (true,null,View(q.Id,p));
            }
        }
        else if (receipt!=null) return (false,"unsupported-event-item",null);
        if (q.Id==65962 && q.IsTrial)
        {
            if (!BanquetReady(q) || p.Seq!=255 || p.BanquetObjects!=3 || npc!=1001353 || eventItem!=2001545 ||
                p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BH")!=1)
                return (false,"banquet-bottle-required",null);
            p.ReportTradeConfirmed=npc;
            p.Counters["UI8BH"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65906 && (FlowersOn || p.FlowersTrial))
        {
            if (!FlowersReady(q) || !p.FlowersTrial ||
                (p.Seq,p.FlowerTrades,npc,eventItem) is not ((2,0,1001304,2001546) or (3,1,1010929,2001547)) ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Counters.GetValueOrDefault("UI8BL")!=0)
                return (false,"invalid-flowers-delivery",null);
            p.FlowerTrades++;
            Advance(q,p);
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65901) return (false,"crate-scenes-required",null);
        if (q.Id==66996)
        {
            if (!UniformsReady(q) || p.Seq!=2 || eventItem!=2001315 || npc is <1009141 or >1009148)
                return (false,"invalid-uniform-delivery",null);
            int delivered=p.Credited?.Count ?? 0;
            if (p.Credited?.Any(id=>id is <1009141 or >1009148)==true ||
                p.Counters.GetValueOrDefault("UI8AL")!=delivered || p.Counters.GetValueOrDefault("UI8BH")!=8-delivered)
                return (false,"invalid-uniform-count",null);
            if (!(p.Credited??=[]).Add(npc)) return (false,"already-credited",null);
            p.Counters["UI8BH"]--;
            p.Counters["UI8AL"]=delivered+1;
            if (p.Credited.Count==8)
            {
                Advance(q,p);
                p.Counters.Clear();
            }
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65610)
        {
            if (!RunService.StrikeReady(q) || (p.Seq,npc,eventItem)!=(255,1006444,2001470) ||
                p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BH")!=1 || !RunService.StrikeRecovered(p))
                return (false,"invalid-strike-trade",null);
            p.ReportTradeConfirmed=npc;
            p.Counters["UI8BH"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66894 && q.IsTrial) return (false,"scout-delivery-required",null);
        if (q.Id==66883 && q.IsTrial)
        {
            if (!RunService.InquiryReady(q) || p.Seq!=6 ||
                (npc,eventItem) is not ((1001966,2001202) or (1001968,2001203)) ||
                QuestVars.Rule8(q,6) is not {} delivery)
                return (false,"invalid-inquiry-trade",null);
            string itemVar=npc==1001966 ? "UI8BL" : "UI8CH";
            if (p.Counters.GetValueOrDefault(itemVar)!=1 || p.Counters.GetValueOrDefault(delivery.Target(npc)!.Var)!=0 ||
                p.Credited?.Contains(npc)==true)
                return (false,"inquiry-item-not-held",null);
            (p.Credited??=[]).Add(npc);
            p.Counters[itemVar]=0;
            QuestVars.MarkTarget(q,p,npc);
            if (QuestVars.StepDone(delivery,p))
            {
                Advance(q,p);
                p.Counters.Clear();
            }
            return (true,null,View(q.Id,p));
        }
        if (q.Id==65808 && ExchangeOn)
        {
            if (!ExchangeReady(q) || p.ReportTradeConfirmed!=0) return (false,"exchange-unavailable",null);
            // The scene lists both items. Only one is held at a time. The receipt
            // stays in the quest log until the reward commits, including on cancel.
            switch (p.Seq,npc,p.Counters.GetValueOrDefault("UI8BH"),p.Counters.GetValueOrDefault("UI8BL"))
            {
                case (1,1001425,1,0):
                    Advance(q,p);
                    p.Counters["UI8BH"]=0;
                    p.Counters["UI8BL"]=1;
                    break;
                case (255,1005116,0,1):
                    p.Counters["UI8BL"]=0;
                    p.ReportTradeConfirmed=npc;
                    break;
                default: return (false,"wrong-exchange-item",null);
            }
            return (true,null,View(q.Id,p));
        }
        if(q.ShipParts || p.ShipParts!=null) return (false,"ship-receipt-required",null);
        if (StoneRoute(q))
        {
            if (!StoneReady(q) || p.Seq!=255 || npc!=1002061 || p.ReportTradeConfirmed!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=3) return (false,"three-stones-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id is 65866 or 65868 or 66164 && ReportTrades && QuestVars.On && QuestVars.SeedOn)
        {
            if (p.Seq!=255 || npc!=q.ReceiverNpc || q.Step(255)?.ReportTradeNpc!=npc ||
                p.Counters.GetValueOrDefault("UI8BH")!=1) return (false,"courier-item-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if(q.IsTrial && q.Id==66087)
        {
            if (!Catalog.Battles.Served(q.Id) || p.Seq!=1 || npc!=1004002 ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 || q.NextSeq(1)!=2)
                return (false,"shadow-letter-required",null);
            Advance(q,p);
            p.Counters.Remove("UI8BH");
            return (true,null,View(q.Id,p));
        }
        if(q.IsTrial && q.Id==66080)
        {
            if (!QuestVars.On || !QuestVars.SeedOn || p.Seq!=1 || npc!=1003282 ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 || q.NextSeq(1)!=2)
                return (false,"swiftperch-letter-required",null);
            Advance(q,p);
            p.Counters.Remove("UI8BH");
            return (true,null,View(q.Id,p));
        }
        if (q.Id==69396 && (KeepsakeOn || p.KeepsakeTrial))
        {
            if (!KeepsakeReady(q) || !KeepsakeItems(p) || (p.Seq,npc) is not ((2,1001208) or (255,1006193)))
                return (false,"invalid-keepsake-trade",null);
            if (p.Seq==2) Advance(q,p);
            else
            {
                p.Counters["UI8BH"]=0;
                p.ReportTradeConfirmed=npc;
            }
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66292 && q.IsTrial)
        {
            if (!RunService.BeaconReady(q) || p.Seq!=255 || p.ReportTradeConfirmed!=0 || npc!=1006196 ||
                !RunService.BeaconRecovered(p) || p.Counters.GetValueOrDefault("UI8BH")!=1 ||
                p.Counters.GetValueOrDefault("UI8BL")!=0) return (false,"amulet-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66310 && (HornRoute || p.AntelopeDeaths!=null))
        {
            if (!HornReady(q) || !FourHorns(p) || p.ReportTradeConfirmed!=0 ||
                (p.Seq,npc) is not ((2,1000332) or (3,1000590) or (255,1006680)) ||
                p.Counters.GetValueOrDefault("UI8BH")!=(p.Seq==255 ? 0 : 4) ||
                p.Counters.GetValueOrDefault("UI8BL")!=(p.Seq==255 ? 1 : 0)) return (false,"wrong-horn-trade",null);
            // GetNpcTradeItemInfo requests the same four horns at both stops;
            // the final trade requests only one ointment.
            if (p.Seq==255)
            {
                p.Counters["UI8BL"]=0;
                p.ReportTradeConfirmed=npc;
            }
            else
            {
                Advance(q,p);
                p.Counters["UI8BH"]=p.Seq==255 ? 0 : 4;
                p.Counters["UI8BL"]=p.Seq==255 ? 1 : 0;
            }
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66280 && q.IsTrial)
        {
            if (!RunService.SylphLetterReady(q) || p.Seq!=255 || p.ReportTradeConfirmed!=0 || npc!=1000168 ||
                p.Station is not {History:[var look]} || look!=RunService.SylphLook ||
                p.Counters.GetValueOrDefault("UI8BH")!=1) return (false,"letter-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66335 && q.IsTrial)
        {
            if (!RunService.JoinReady(q) || !RunService.JoinRecovered(p) || p.Seq!=255 || npc!=1002780 ||
                p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BH")!=1)
                return (false,"recovery-item-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66336 && q.IsTrial && Catalog.Find(66337)?.IsTrial==true)
        {
            if (!RunService.ManorEnabled || p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BH")!=1 ||
                (p.Seq,npc) is not ((1,1000100) or (2,1000146) or (3,1000248) or (255,1006263)))
                return (false,"wrong-button-trade",null);
            // One button is shown again at each of the first three stops.
            if (p.Seq!=255) Advance(q,p);
            else
            {
                p.Counters["UI8BH"]=0;
                p.ReportTradeConfirmed=npc;
            }
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66323 && q.IsTrial)
        {
            if (!RunService.FloatingReady(q) || !RunService.FloatingCleared(66323,p) || p.Seq!=255 ||
                npc!=1006241 || p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BL")!=5 ||
                p.Counters.GetValueOrDefault("UI8BH")!=0) return (false,"five-crystals-required",null);
            p.Counters["UI8BL"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66318 && q.IsTrial)
        {
            if (!RunService.WilredReady(q) || p.Seq!=2 || npc!=1006215 || !RunService.WilredClues(p) ||
                p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Counters.GetValueOrDefault("UI8BL")!=1)
                return (false,"map-and-dagger-required",null);
            Advance(q,p);
            p.Counters.Clear();
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66898 && (p.UndergroundLetter || UndergroundOn))
        {
            if (!p.UndergroundLetter || !UndergroundReady(q) || p.Seq!=255 || npc!=1008694 || eventItem!=2001216 ||
                p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BH")!=1)
                return (false,"underground-letter-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66312 && (p.AmbushLetter || AmbushRoute))
        {
            if (!p.AmbushLetter || !AmbushLetterReady(q) || npc!=1006215 || p.Seq!=255 || p.ReportTradeConfirmed!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=1) return (false,"letter-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66279 && (p.TotoGift || GiftRoute))
        {
            if (!p.TotoGift || !GiftReady(q) || npc!=1000576 || p.Seq!=255 || p.ReportTradeConfirmed!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=1) return (false,"gift-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (WineRoute(q,p))
        {
            if (!WineReport(q,p,npc) || p.ReportTradeConfirmed!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=(q.Id==69397 ? 3 : 1))
                return (false,"invalid-wine-trade",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        // E27-handover (OF_QUEST_TRADE_MULTI=1): per-NPC delivery without early completion for the quests of trade-multi.json
        if (q.Id==66158 && q.IsTrial && (!QuestCatalog.LeafletReady(q) || p.Counters.GetValueOrDefault("UI8BH")!=1 ||
            (p.Seq,npc) is not ((3,1003977) or (4,1004323)))) return (false,"wrong-leaflet-trade",null);
        // A missing table must not turn a multi-recipient delivery into a single-recipient one.
        if (TradeMulti.Handles(q))
            return TradeMulti.On ? TradeMulti.HandOverMulti(q,p,npc) : (false,"trade-multi-off",null);
        if (q.Trade is not null && TradeMulti.On) return TradeMulti.HandOverMulti(q, p, npc);
        var st = q.Step(p.Seq);
        if (st is null || st.Type is not ("deliver-item" or "report")) return (false, "not-a-hand-over-step", null);
        if (!st.TargetNpcs.Contains(npc)) return (false, "wrong-npc", null);
        if (q.Id==66255 && q.IsTrial)
        {
            if (!RunService.SupplyEnabled || p.Seq!=255 || st.ReportTradeNpc!=npc || p.ReportTradeConfirmed!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=1) return (false,"supply-list-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==69394 && q.IsTrial)
        {
            if (!MushroomsReady(q) || p.Seq!=255 || st.ReportTradeNpc!=npc || p.ReportTradeConfirmed!=0 ||
                p.Counters.GetValueOrDefault("UI8BH")!=3) return (false,"three-red-mushrooms-required",null);
            p.Counters["UI8BH"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66251 && q.IsTrial)
        {
            if (!ContactReady(q) || p.Seq!=255 || st.ReportTradeNpc!=npc || p.ReportTradeConfirmed!=0 ||
                !HasContactItems(p)) return (false,"contact-pair-required",null);
            p.Counters["UI8BH"]=p.Counters["UI8BL"]=0;
            p.ReportTradeConfirmed=npc;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66246 && q.IsTrial)
        {
            if (!RunService.MilkrootEnabled || p.Seq!=255 || npc!=1000540 || st.ReportTradeNpc!=npc ||
                p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BL")!=1 ||
                p.Station?.History is not [_,{Kind:StationObjectives.ActionKind.Defeat,Life:>0} kill,
                    {Kind:StationObjectives.ActionKind.Recover,Item:2000831} drop] || kill.Life!=drop.Life)
                return (false,"milkroot-required",null);
            p.Station=null;
            p.ReportTradeConfirmed=npc;
            p.Counters["UI8BL"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66154 && q.IsTrial)
        {
            if (!ReportTrades || p.Seq!=255 || npc!=1003929 || st.ReportTradeNpc!=npc ||
                p.ReportTradeConfirmed!=0 || p.Counters.GetValueOrDefault("UI8BH")!=3)
                return (false,"three-recoveries-required",null);
            p.ReportTradeConfirmed=npc;
            p.Counters["UI8BH"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66064 && q.IsTrial)
        {
            if (string.IsNullOrEmpty(p.EnvoyAcceptance) || !QuestVars.On || !QuestVars.SeedOn || !ReportTrades ||
                p.Counters.GetValueOrDefault("UI8BH")!=(p.Seq==5?1:0) || p.Counters.GetValueOrDefault("UI8BL")!=1 ||
                (p.Seq,npc) is not ((5,1001029) or (255,1000460)) || p.ReportTradeConfirmed!=0)
                return (false,"envoy-letter-required",null);
            if (p.Seq==255)
            {
                p.ReportTradeConfirmed=npc;
                p.Counters["UI8BL"]=0;
                return (true,null,View(q.Id,p));
            }
            Advance(q,p);
            p.Counters["UI8BH"]=0;
            return (true,null,View(q.Id,p));
        }
        if (q.Id==66082 && q.IsTrial && (string.IsNullOrEmpty(p.EnvoyAcceptance) ||
            !QuestVars.On || !QuestVars.SeedOn || !ReportTrades || p.Counters.GetValueOrDefault("UI8BH")!=1 ||
            p.Counters.GetValueOrDefault("UI8BL")!=(p.Seq==5?1:0) ||
            (p.Seq,npc) is not ((5,1000460) or (255,1001821))))
            return (false,"envoy-letter-required",null);
        if (q.Id==65697 && q.IsTrial && (p.Seq!=5 || npc!=1000471 || p.Counters.GetValueOrDefault("UI8BH")!=1))
            return (false,"relic-required",null);
        if (q.Id==65923 && q.IsTrial && (!ReportTrades || st.ReportTradeNpc!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=2)) return (false,"cargo-required",null);
        if (q.Id==65982 && ReportTrades && QuestVars.On && QuestVars.SeedOn &&
            (st.ReportTradeNpc!=npc || p.Counters.GetValueOrDefault("UI8BH")!=1))
            return (false,"sealed-letter-required",null);
        if (q.Id==65916 && ReportTrades && QuestVars.On && QuestVars.SeedOn)
        {
            var letter=(p.Seq,npc) switch { (1,1001280)=>"UI8BH", (2,1000483)=>"UI8BL",
                (255,1000741) when st.ReportTradeNpc==npc=>"UI8CH", _=>null };
            if (letter==null || p.Counters.GetValueOrDefault(letter)!=1) return (false,"letter-required",null);
        }
        if (q.IsTrial && q.Id==69391 && (!ReportTrades || p.Seq!=255 || st.ReportTradeNpc!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=1)) return (false,"egg-required",null);
        if (q.IsTrial && q.Id==65711 && (!ReportTrades || p.Seq!=255 || st.ReportTradeNpc!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Counters.GetValueOrDefault("UI8BL")!=2 ||
            p.Counters.GetValueOrDefault("UI8CH")!=1)) return (false,"survey-items-required",null);
        if (q.Id==69390 && ReportTrades && (p.Seq!=255 || st.ReportTradeNpc!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=3)) return (false,"three-egg-sacs-required",null);
        if (q.IsTrial && q.Id==66057)
        {
            if (p.Seq!=4 || npc!=1006562 || p.Counters.GetValueOrDefault("UI8BH")!=1)
                return (false,"escape-key-required",null);
            Advance(q,p);
            p.Counters.Remove("UI8BH");
            return (true,null,View(q.Id,p));
        }
        if (q.IsTrial && q.Id==66463)
        {
            if (!ReportTrades || !QuestVars.On || !QuestVars.SeedOn) return (false,"meal-trades-disabled",null);
            if (p.Seq==3)
            {
                if (QuestVars.Rule8(q,3) is not {Kind:"per-target",Targets.Count:3} meals ||
                    meals.Target(npc) is not {TradeCount:1} || p.Counters.GetValueOrDefault("UI8CH")<=0)
                    return (false,"meal-delivery-unavailable",null);
            }
            else if (p.Counters.GetValueOrDefault("UI8BH")!=1 || (p.Seq,npc) is not ((2,1006448) or (255,1007567))
                     || (p.Seq==255 && st.ReportTradeNpc!=npc)) return (false,"wrong-meal-trade",null);
        }
        if (q.IsTrial && q.Id==66492 && (!ReportTrades || !QuestVars.On || !QuestVars.SeedOn ||
            p.Counters.GetValueOrDefault("UI8BH")!=1 || (p.Seq,npc) is not ((3,1006495) or (255,1006493)) ||
            (p.Seq==255 && st.ReportTradeNpc!=npc))) return (false,"sealed-jar-required",null);
        if (q.IsTrial && q.Id==66476 && (!ReportTrades || !QuestVars.On || !QuestVars.SeedOn ||
            p.Counters.GetValueOrDefault("UI8BH")!=1 || (p.Seq,npc) is not ((1,1006466) or (2,1006468) or (255,1006444)) ||
            (p.Seq==255 && (st.ReportTradeNpc!=npc || p.Counters.GetValueOrDefault("UI8BL")!=1))))
            return (false,"missing-snow-evidence",null);
        if (q.IsTrial && q.Id==66447 && (!ReportTrades || !QuestVars.On || !QuestVars.SeedOn ||
            p.Counters.GetValueOrDefault("UI8BH")!=2 || (p.Seq,npc) is not ((4,1006413) or (255,1006384)) ||
            (p.Seq==255 && st.ReportTradeNpc!=npc))) return (false,"two-rosaries-required",null);
        if (q.IsTrial && q.Id==66412 && (npc!=1006362 || !QuestVars.On || !QuestVars.SeedOn ||
            (p.Seq,p.Counters.GetValueOrDefault("UI8BH"),p.Counters.GetValueOrDefault("UI8BL")) is not ((3,4,0) or (5,1,3))))
            return (false,"funeral-items-required",null);
        // E28 quest-var-sync rule 8 (OF_QUEST_VARS=1): a deliver-item sequence whose NPCs have their own nibbles (66297, 65889, 66463, 66883)
        // takes one hand-over per NPC and advances at the last one; off = the earlier rule (the first hand-over advances).
        if (st.Type == "deliver-item" && QuestVars.Rule8(q, p.Seq) is { } row && row.Target(npc) is not null)
        {
            p.Credited ??= [];
            if (!p.Credited.Add(npc)) return (false, "already-credited", null);
            QuestVars.MarkTarget(q, p, npc);
            QuestVars.TakeItems(row, p, npc);
            if (!QuestVars.StepDone(row, p)) return (true, null, View(q.Id, p));
        }
        if (q.IsTrial && q.Id==69407 && (!QuestVars.On || !QuestVars.SeedOn || !ReportTrades ||
            p.Counters.GetValueOrDefault("UI8BH")!=1 || p.Counters.GetValueOrDefault("UI8BL")!=1 ||
            (p.Seq==255 && st.ReportTradeNpc!=npc)))
            return (false,"uniform-pair-required",null);
        if (q.Id is 65915 or 65981 or 66054 or 66475 or 66503 or 66537 or 69406 && q.IsTrial && (!ReportTrades || st.ReportTradeNpc!=npc || p.Counters.GetValueOrDefault("UI8BH")!=1))
            return (false,"investigation-item-required",null);
        if (q.VineyardTrial && (!ReportTrades || p.Counters.GetValueOrDefault("UI8BH")!=(q.Id==66384?3:1)))
            return (false,"vineyard-item-required",null);
        if (q.EggTrial && (p.Seq!=3 || npc!=1006279 || p.Counters.GetValueOrDefault("UI8BH")!=1))
            return (false,"egg-required",null);
        if (q.Bait!=null && (!ReportTrades || p.Counters.GetValueOrDefault("UI8BH")!=1))
            return (false,"coast-item-required",null);
        if (q.Id==66004 && q.Step(1)?.Qty==3)
        {
            if (p.Seq!=2 || npc!=1002631 || p.Counters.GetValueOrDefault("UI8BH")!=3)
                return (false,"three-tools-required",null);
            Advance(q,p);
            p.Counters["UI8BH"]=0;
            return (true,null,View(q.Id,p));
        }
        // Reopening after a cancelled reward acknowledges the same trade without a second debit.
        if ((ReportTrades && st.ReportTradeNpc == npc && npc > 0) ||
            (p.EnvoyAcceptance is not null && st.Type == "report")) p.ReportTradeConfirmed = npc;
        if (st.Type == "deliver-item") { p.Seq = q.NextSeq(p.Seq) ?? 255; p.Credited = QuestVars.On ? null : p.Credited; InitCounters(q, p); QuestVars.Seed(q, p); }
        return (true, null, View(q.Id, p));
    }

    /// <summary>Credit one defeat of BNpcName <paramref name="bnpcNameId"/> to every active quest whose current step lists it. Counters stop at the
    /// step's quantity; when every target of the step is full the sequence advances. IC-Q-KILL-1 (implementation_choice): every defeat the
    /// player takes part in counts; the sheet only gives quantities.</summary>
    public List<(int QuestId, QuestEntry Entry, bool Advanced)> Kill(ClientQuestLog log, int bnpcNameId) =>
        Kill(log,bnpcNameId,null);

    internal List<(int QuestId, QuestEntry Entry, bool Advanced)> Kill(ClientQuestLog log, int bnpcNameId, string? fieldDeath)
    {
        var res = new List<(int, QuestEntry, bool)>();
        foreach (var (qid, p) in log.Active)
        {
            if (qid is 67121 or 67128) continue; // placement-bound receipts only
            if (Catalog.Find(qid) is not { } q || q.Step(p.Seq) is not { } st) continue;
            var changed = false;
            if (qid==66310 && (HornRoute || p.AntelopeDeaths!=null))
            {
                if (!HornReady(q) || p.Seq!=1 || bnpcNameId!=4 || string.IsNullOrWhiteSpace(fieldDeath) ||
                    p.AntelopeDeaths is not {Count:<4} horns || horns.Contains(fieldDeath) ||
                    p.Counters.GetValueOrDefault("UI8BH")!=horns.Count) continue;
                horns.Add(fieldDeath);
                if (horns.Count==4) Advance(q,p);
                p.Counters["UI8BH"]=horns.Count;
                p.Counters["UI8BL"]=0;
                res.Add((qid,View(qid,p),p.Seq==2));
                continue;
            }
            if (qid==69397 && WineRoute(q,p))
            {
                if (!WineReady(q) || p.Seq!=1 || bnpcNameId!=28 || string.IsNullOrWhiteSpace(fieldDeath) ||
                    p.WineDeaths is not {Count:<3} deaths || deaths.Contains(fieldDeath) ||
                    p.Counters.GetValueOrDefault("UI8BH")!=deaths.Count) continue;
                deaths.Add(fieldDeath);
                if (deaths.Count==3) Advance(q,p);
                p.Counters["UI8BH"]=deaths.Count;
                res.Add((qid,View(qid,p),p.Seq==255));
                continue;
            }
            // Multiple listener rows may describe one counted objective (65917). A single defeat
            // credits each distinct UI counter once; event enemies still require their Level row.
            var counters = st.Kills.Where(k => k.BNpcNameId == bnpcNameId && !k.IsEventEnemy).GroupBy(k => k.Counter);
            foreach (var counter in counters)
            {
                var cur = p.Counters.GetValueOrDefault(counter.Key);
                if (cur >= counter.Max(k => k.Qty)) continue;
                p.Counters[counter.Key] = cur + 1;
                changed = true;
            }
            if (!changed) continue;
            var advanced = false;
            // SubSea056: two names share AL. One tool per credited defeat is an opt-in assumption.
            bool tools=qid==66004 && p.Seq==1 && st.Qty==3;
            if (tools) p.Counters["UI8BH"]=p.Counters["UI8AL"];
            if (KillStepDone(q, st, p) || K1Done(st, p))
            {
                // 69390 uses the same nibble for collected items and the report trade.
                var collected = qid==69390 && ReportTrades ? p.Counters.GetValueOrDefault("UI8BH") : 0;
                Advance(q, p);
                if (qid==69390 && ReportTrades && p.Seq==255) p.Counters["UI8BH"]=collected;
                if (tools && p.Seq==2) p.Counters["UI8BH"]=3;
                advanced = true;
            }
            res.Add((qid, View(qid, p), advanced));
        }
        return res;
    }

    public static bool ExchangeOn => Environment.GetEnvironmentVariable("OF_QUEST_EXCHANGE")=="1";

    private static bool ExchangeReady(QuestDef q) =>
        ReportTrades && QuestVars.On && QuestVars.SeedOn && q.Previous.SequenceEqual([66110]) &&
        q.IssuerNpc==1005116 && q.ReceiverNpc==1005116 && q.Rewards.OptionalItems.Count==0 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,255]) &&
        q.Step(1) is {Type:"deliver-item",TargetNpcs:[1001425]} &&
        q.Step(255) is {Type:"report",ReportTradeNpc:1005116} &&
        q.Vars?.At(1)?.Items is [{EventItemId:2000461,Var:"UI8BH",Seed:1},{EventItemId:2000462,Var:"UI8BL",Seed:0}] &&
        q.Vars?.At(255)?.Items is [{EventItemId:2000461,Var:"UI8BH",Seed:0},{EventItemId:2000462,Var:"UI8BL",Seed:1}];

    internal static bool ReportTrades => Environment.GetEnvironmentVariable("OF_QUEST_REPORT_TRADE")=="1"
        && Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1"
        && Environment.GetEnvironmentVariable(TradeMulti.HandOverSwitch)=="1";

    /// <summary>Check the receiver, report step and any required hand-over before awarding the quest.</summary>
    public string? CompleteBlock(ClientQuestLog log, QuestDef q, int npc)
    {
        if (!log.Active.TryGetValue(q.Id, out var p)) return "not-active";
        if (q.BatchRoute || p.BatchVersion != 0)
        {
            if (!q.BatchRoute || p.BatchVersion != 1 || !MsqBatchCatalog.Enabled ||
                p.Seq != 255 || npc != q.ReceiverNpc || q.Step(255) is not { Type:"report" } ||
                log.Completed.Contains(q.Id)) return "batch-report-required";
            if (q.Id==65965 && !p.OathWitnessed) return "oath-report-required";
            if (q.Id==MsqRide.Delivery && p.BatchRideLeg!=3) return "batch-ride-history";
            if (q.Id==MsqRide.Lesson && p.BatchRideLeg!=2) return "batch-ride-history";
            return MsqBatchEligibility.ReportBlock(q.Id, log);
        }
        if (q.Id==66897 && (!q.OfflineLeviathan || p.LeviathanRoute) &&
            (!LeviathanDutyReady(q) || !LeviathanWon(p) || !p.LeviathanReturned || npc!=1002694 ||
             !log.Completed.Contains(66896) || log.Completed.Contains(66897))) return "leviathan-return-required";
        if (q.Id==66726 && (!q.OfflineMoogle || p.MoogleRoute) &&
            (!MoogleDutyReady(q) || p is not {MoogleRoute:true,MoogleReturned:true,MoogleInstance:>0,
                MoogleRegistration:not null,PendingDutyReturn:null,Seq:255} ||
             npc!=1007862 || !log.Completed.Contains(66725) || log.Completed.Contains(66726)))
            return "moogle-duty-unavailable";
        if (IsDawnQuest(q.Id) && (DawnRequested || p.DawnRoute) && !DawnReady(q)) return "dawn-unavailable";
        if (q.Id == QuestContest.Quest && (!QuestContest.Ready(Catalog) || !QuestContest.Shape(q) ||
            npc != QuestContest.Reporter || !QuestContest.Reportable(log, p))) return "contest-return-required";
        if (q.IsTrial && q.Id is >=67116 and <=67119 && (!HwProgress(q,p) || p.Seq!=255 || npc!=q.ReceiverNpc))
            return "invalid-hw-report";
        if (q.Id==65906 && (FlowersOn || p.FlowersTrial) && (!FlowersReady(q) || !p.FlowersTrial ||
            p.Seq!=255 || npc!=1010930 || p.FlowerTrades!=2 || p.Counters.GetValueOrDefault("UI8BH")!=0 ||
            p.Counters.GetValueOrDefault("UI8BL")!=0)) return "flowers-delivery-required";
        if (q.Id is >=65957 and <=65960 && q.IsTrial && (!ForkReady(q) || p.Seq!=255 ||
            npc!=q.ReceiverNpc || !RunService.ForkProgress(q.Id,p))) return "fork-report-required";
        if (q.Id is 65962 or 65963 && q.IsTrial && (!BanquetReady(q) || p.Seq!=255 || npc!=q.ReceiverNpc ||
            (q.Id==65962 && (p.BanquetObjects!=3 || p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0))))
            return "banquet-incomplete";
        if (q.Id==65956 && q.IsTrial && (!Search65956Ready(q) || p.Seq!=255 || npc!=1008969 || !p.Search65956Found))
            return "search-report-required";
        if (q.Id==65965 && (!OathReady(q) || p.Seq!=255 || npc!=1010897 || !p.OathWitnessed))
            return "oath-report-required";
        if (q.Id==65901 && (!CrateReady(q) || p.Seq!=255 || npc!=1010891 || !p.CrateDelivered ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "crate-report-required";
        if (q.Id==65899 && (!PillarsReady(q) || p.Seq!=255 || npc!=1010845)) return "pillars-report-required";
        if (q.Id==65624 && (!MarshalEnabled || !Marshal101.Ready(q) || p.Seq!=255 ||
            !p.Marshal101Won || p.MarshalPrompt || npc!=1010063)) return "marshal-victory-required";
        if (q.Id==66992 && (!Duel89.Ready(q) || !p.Duel89Won || npc!=1009021)) return "duel-required";
        var st = q.Step(p.Seq);
        if (st is null || st.Type != "report") return "not-ready";
        if (q.Id is 67121 or 67128 && !ExpansionField.CanReport(q,p,npc)) return "expansion-field-proof-required";
        if (q.Id is 67122 or 67129 && !ExpansionInteractions.CanReport(q,p,npc)) return "expansion-proof-required";
        if (q.Id!=67122 && RequiresEventItem(q.Id) && (!EventItemRouteReady(q) || p.Seq!=255 ||
            p.ReportTradeConfirmed!=npc || !HasEventItem(q,p,npc,p.VerifiedReportItem))) return "trade-first";
        if (q.Id==66292 && q.IsTrial && (!RunService.BeaconReady(q) || npc!=1006196 ||
            !RunService.BeaconRecovered(p) || p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0))
            return "amulet-trade-required";
        if (q.Id==66310 && (HornRoute || p.AntelopeDeaths!=null) && (!HornReady(q) || !FourHorns(p) ||
            npc!=1006680 || p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0 ||
            p.Counters.GetValueOrDefault("UI8BL")!=0)) return "ointment-trade-required";
        if (q.Id==66280 && q.IsTrial && (!RunService.SylphLetterReady(q) || npc!=1000168 ||
            p.Station is not {History:[var look]} || look!=RunService.SylphLook || p.ReportTradeConfirmed!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "letter-trade-required";
        if (q.Id==66282 && q.IsTrial && (!RunService.SylphLetterReady(q) || npc!=1006688 ||
            p.Station is not {History:[var arrival,var cutscene]} || arrival!=RunService.SandsEnter ||
            cutscene!=RunService.SandsScene)) return "sands-scene-required";
        if (q.Id is 66311 or 66314 && q.IsTrial && (!RunService.AmbushReady(q) ||
            !RunService.AmbushCleared(q.Id,p.Station))) return "ambush-incomplete";
        if (q.Id is 66322 or 66323 && q.IsTrial && (!RunService.FloatingReady(q) || !RunService.FloatingCleared(q.Id,p) ||
            (q.Id==66323 && (npc!=1006241 || p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BL")!=0))))
            return "floating-incomplete";
        if (q.Id==66318 && q.IsTrial && (!RunService.WilredReady(q) || !RunService.WilredClues(p) ||
            !Catalog.Battles.Served(q.Id))) return "wilred-incomplete";
        if (q.Id==66898 && (p.UndergroundLetter || UndergroundOn) &&
            (!p.UndergroundLetter || !UndergroundReady(q) || npc!=1008694 || p.ReportTradeConfirmed!=npc ||
             p.Counters.GetValueOrDefault("UI8BH")!=0)) return "underground-letter-required";
        if (q.Id==66312 && (p.AmbushLetter || AmbushRoute) && (!p.AmbushLetter || !AmbushLetterReady(q) ||
            npc!=1006215 || p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0)) return "letter-trade-required";
        if (q.Id==66279 && (p.TotoGift || GiftRoute) && (!p.TotoGift || !GiftReady(q) || npc!=1000576 ||
            p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0)) return "gift-trade-required";
        if (q.Id==66883 && q.IsTrial && (!RunService.InquiryReady(q) || npc!=1008616))
            return "inquiry-incomplete";
        if (q.Id==66895 && q.IsTrial && (!RunService.GatesReady(q) || npc!=1008803 || !RunService.GatesCleared(p)))
            return "gates-incomplete";
        if (q.Id==66894 && q.IsTrial && (!RunService.ScoutsReady(q) || npc!=1006614 ||
            p.Station is not {History:{} scoutProof} || RunService.ScoutMask(scoutProof)!=3 ||
            p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0)) return "scouts-incomplete";
        if (q.Id==65610 && (!RunService.StrikeReady(q) || !RunService.StrikeRecovered(p) || npc!=1006444 ||
            p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0)) return "strike-incomplete";
        if (q.Id==65589 && (!RunService.FourthReady(q) || npc!=1010078 || !RunService.FourthComplete(p)))
            return "fourth-incomplete";
        if (q.Id==65954 && q.IsTrial && (!RunService.CrossroadsReady(q) || p.Seq!=255 || npc!=1006454 || !RunService.CrossroadsComplete(p)))
            return "crossroads-incomplete";
        if (q.Id==65904 && (!RunService.InterceptReady(q) || p.Seq!=255 || npc!=1006646 || !RunService.InterceptComplete(p)))
            return "intercept-incomplete";
        if (q.Id==65900 && (!RunService.MarketReady(q) || p.Seq!=255 || npc!=1010849 || !RunService.MarketComplete(p)))
            return "market-wait-required";
        if (q.Id==65613 && (!RunService.HarriersReady(q) || p.Seq!=255 || npc!=1010191 || !RunService.HarriersComplete(p)))
            return "harriers-incomplete";
        if (q.Id==66995 && (!RunService.FrostReady(q) || npc!=1006530 || !RunService.FrostComplete(p)))
            return "frost-incomplete";
        if (q.Id==69419 && (!RunService.UprisingReady(q) || npc!=1009049 || !RunService.UprisingComplete(p)))
            return "uprising-incomplete";
        if (q.Id==66888 && (!RunService.CaravanReady(q) || !RunService.CaravanComplete(p) ||
            npc!=1008623)) return "caravan-incomplete";
        if (q.Id==66882 && (!RunService.CrystalTheftReady(q) || !RunService.TheftComplete(p) ||
            npc!=1002058)) return "theft-incomplete";
        if (q.Id==66728 && (!RunService.WhiteTrailReady(q) || !RunService.TrailComplete(p) ||
            npc!=1006693)) return "trail-incomplete";
        if (q.Id==69410 && q.IsTrial && (!RunService.ChaseReady(q) || !RunService.ChaseCleared(p) ||
            npc!=1007752)) return "chase-incomplete";
        if (q.Id==66335 && q.IsTrial && (!RunService.JoinReady(q) || !RunService.JoinRecovered(p) ||
            p.ReportTradeConfirmed!=1002780 || p.Counters.GetValueOrDefault("UI8BH")!=0)) return "recovery-trade-required";
        if (q.Id==66336 && q.IsTrial && Catalog.Find(66337)?.IsTrial==true && (!RunService.ManorEnabled ||
            p.ReportTradeConfirmed!=1006263 || p.Counters.GetValueOrDefault("UI8BH")!=0)) return "button-trade-required";
        if (q.Id==66337 && q.IsTrial && (!RunService.ManorReady(q) || !p.ManorReturned || !p.ManorCleared || p.ManorRun==null ||
            p.Station is not {History:[var manorScene]} || manorScene!=RunService.ManorProof)) return "manor-scene-required";
        if (q.Id==66050 && q.IsTrial && (!RunService.TotoReady(q) || !p.TotoReturned || !p.TotoCleared || p.TotoRun==null ||
            p.Station is not {History:[var scene]} || scene!=RunService.TotoProof)) return "toto-scene-required";
        if (q.Id==69398 && q.IsTrial && (!RunService.PursuitReady(q) ||
            !RunService.PursuitGuard(p.Station))) return "pursuit-incomplete";
        if (q.Id==66274 && q.IsTrial && (!RunService.SurveyReady(q) ||
            !RunService.SurveyComplete(p.Station))) return "survey-incomplete";
        if (WineRoute(q,p) && (!WineReport(q,p,npc) || p.ReportTradeConfirmed!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "wine-trade-required";
        if (q.Id==69396 && (KeepsakeOn || p.KeepsakeTrial) && (!KeepsakeReady(q) || !p.KeepsakeTrial ||
            npc!=1006193 || p.ReportTradeConfirmed!=npc || p.Counters.GetValueOrDefault("UI8BH")!=0 ||
            p.Counters.GetValueOrDefault("UI8BL")!=0)) return "keepsake-trade-required";
        if (TavernRoute(q) && (TavernOn || p.Station!=null) && (!TavernReady(q) ||
            p.Station is not {History:[var use]} || use!=RunService.TavernProof ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "tavern-item-required";
        if (q.Id==66047 && q.IsTrial && (!SpeechReady(q) || npc!=1005122)) return "speech-report-unavailable";
        if (q.Id==65808 && ExchangeOn && (!ExchangeReady(q) || p.ReportTradeConfirmed!=1005116 ||
            p.Counters.GetValueOrDefault("UI8BH")!=0 || p.Counters.GetValueOrDefault("UI8BL")!=0)) return "trade-first";
        if (q.Id==66255 && q.IsTrial && (!RunService.SupplyEnabled || npc!=1000580 || p.ReportTradeConfirmed!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "trade-first";
        if (q.Id==69394 && q.IsTrial && (!MushroomsReady(q) || npc!=1000580 || p.ReportTradeConfirmed!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "trade-first";
        if (q.Id==66251 && q.IsTrial && (!ContactReady(q) || npc!=1000580 || p.ReportTradeConfirmed!=npc ||
            p.Counters.GetValueOrDefault("UI8BH")!=0 || p.Counters.GetValueOrDefault("UI8BL")!=0)) return "trade-first";
        if (q.Id==66246 && q.IsTrial && (!RunService.MilkrootEnabled || p.ReportTradeConfirmed!=1000540 ||
            p.Counters.GetValueOrDefault("UI8BL")!=0)) return "trade-first";
        if (q.Id==66154 && q.IsTrial && (!ReportTrades || p.ReportTradeConfirmed!=1003929 ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "trade-first";
        if (StoneRoute(q) && (!StoneReady(q) || p.ReportTradeConfirmed!=1002061 ||
            p.Counters.GetValueOrDefault("UI8BH")!=0)) return "trade-first";
        if(q.ShipParts && p.ShipParts is not {Delivered:true}) return "ship-receipt-required";
        if (!st.TargetNpcs.Contains(npc)) return "wrong-npc";
        if (q.Trade is not null && TradeMulti.On) return TradeMulti.CompleteBlock(q, p);   // E27-handover: a single report trade comes first
        if ((q.Id==66336 || q.VineyardTrial || q.Bait!=null || (q.Id is 69391 or 65711 or 65923 or 65981 or 66054 or 66368 or 66447 or 66463 or 66475 or 66476 or 66492 or 66503 or 66537 or 69406 or 69407 && q.IsTrial)) && (!ReportTrades || st.ReportTradeNpc!=npc)) return "trade-not-configured";
        if (q.Id==65618 && q.IsTrial && (!ScholarReady(q) || p.Seq!=255 || npc!=1010147)) return "scholar-incomplete";
        if (q.Id==65605 && (!TraitorReady(q) || p.Seq!=255 || npc!=1006444)) return "traitor-incomplete";
        if (q.Id==69421 && q.IsTrial && (!ThunderReady(q) || p.Seq!=255 || !p.ThunderArrived || !p.ThunderReturned ||
            p.ThunderRegistration==null || p.ThunderInstance<=0 || p.PendingDutyReturn!=null)) return "thunder-incomplete";
        if (q.Id==65620 && q.IsTrial && (!IceReady(q) || p.Seq!=255 || npc!=1010042 || !p.IceReturned ||
            p.IceRegistration==null || p.IceInstance<=0 || p.PendingDutyReturn!=null)) return "ice-incomplete";
        if (q.Id==70127 && (!BridgeReady(q) || p.Seq!=255 || npc!=1010897 || !p.BridgeReturned || !BridgeWon(p)))
            return "bridge-report-required";
        if (q.Id==65905 && q.IsTrial && (!RiftReady(q) || p.Seq!=255 || npc!=1011000 ||
            !p.RiftArrived || !p.RiftReturned || p.RiftInstance<=0 || string.IsNullOrEmpty(p.RiftRegistration) ||
            p.PendingDutyReturn!=null)) return "rift-incomplete";
        if (q.Id==65902 && q.IsTrial && (!TowerReady(q) || p.Seq!=255 || npc!=1010858 || !TowerReturnConfirmed(p)))
            return "tower-incomplete";
        if (q.Id==65611 && q.IsTrial && (!SnowReady(q) || p.Seq!=255 || npc!=1009996 || !p.SnowReturned ||
            p.SnowRegistration==null || p.SnowInstance<=0 || p.PendingDutyReturn!=null)) return "snow-incomplete";
        if (q.Id==65614 && q.IsTrial && (!CouncilReady(q) || p.Seq!=255 || npc!=1010010 || !p.CouncilConfirmed))
            return "council-incomplete";
        if (q.Id==65588 && (!ScribeReady(q) || p.Seq!=255 || npc!=1008700)) return "scribe-incomplete";
        if (q.Id==66996 && (!UniformsReady(q) || p.Seq!=255 || npc!=1008969)) return "uniforms-incomplete";
        if (q.Id==66993 && (!RecruitmentReady(q) || p.Seq!=255 || npc!=1009021)) return "recruitment-incomplete";
        if (q.Id==66979 && (!UnrestReady(q) || p.Seq!=255 || npc!=1009049 ||
            !p.ReportEmoteConfirmed || p.Counters.GetValueOrDefault("UI8AL")!=1)) return "soothe-first";
        if (q.Id==69399 && !p.ReportEmoteConfirmed) return "soothe-first";
        if (q.Id is 66280 or 66292 or 66323 or 66335 && q.Step(1)?.Type=="station-proof" && !ReportTrades) return "trade-not-configured";
        if ((p.EnvoyAcceptance is not null || (ReportTrades && st.ReportTradeNpc > 0)) && p.ReportTradeConfirmed != npc) return "trade-first";
        return null;
    }
}
