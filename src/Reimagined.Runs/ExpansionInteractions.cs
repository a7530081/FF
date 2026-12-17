namespace Reimagined.Runs;

/// <summary>Survives Advance, which clears the step's temporary UI counters.</summary>
public sealed record ExpansionStepProof(int Quest, int Seq, int Item, int[] Targets);

/// <summary>Only the two reviewed, selected definitions can use these non-dialogue objectives.</summary>
internal static class ExpansionInteractions
{
    internal static bool Configured(int id)
    {
        static bool On(string name) => Environment.GetEnvironmentVariable(name) == "1";
        return QuestVars.On && On("OF_SCENES_NEW") && On("OF_E27_EXPANSION_NPCS") && (id switch
        {
            67122 => QuestVars.SeedOn && On("OF_QUEST_ITEM_RECEIPTS") && On(TradeMulti.HandOverSwitch),
            67129 => QuestVars.CompleteAll && On("OF_QUEST_EMOTE"),
            _ => false
        });
    }

    internal static QvQuest? Variables(int id) => id switch
    {
        67122 => new(id, false, false, [new(1,"single","ok",[],[],[new(2001573,"UI8BH",1,0)])]),
        67129 => new(id, false, false, [new(1,"per-target","ok",[
            new("ACTOR1","npc",1013498,"UI8BL",1,null,0),
            new("ACTOR3","npc",1012359,"UI8AL",1,null,0),
            new("ACTOR4","npc",1012360,"UI8BH",1,null,0)
        ],[new(0,"UI8AH",3)],[])]),
        _ => null
    };

    internal static bool Matches(ExpansionQuestSite site) => site is
        {Seq:1,Op:"emote",Territory:401,Scenes:[]} && (site.Npc, site.Instance) is
        (1013498,5885258) or (1012359,5857497) or (1012360,5857501);

    internal static bool Ready(QuestDef q)
    {
        if (!Configured(q.Id) || !q.IsTrial || q.Level!=50 || q.Trade!=null ||
            q.Steps is not [{Seq:0,Type:"accept"},{Seq:1},{Seq:255,Type:"report"}] ||
            q.Vars?.QuestId!=q.Id || q.Vars.KeepSafe || q.Vars.IntroOwned) return false;
        var step = q.Steps[1];
        return q.Id switch
        {
            67122 => q.Previous is [67121] && q.Capabilities is ["hand-over"] &&
                q.IssuerNpc==1011241 && q.ReceiverNpc==1011231 && q.IssuerTerritory==397 && q.ReceiverTerritory==397 &&
                step is {Type:"deliver-item",TargetNpcs:[1011903]} && q.Steps[2].ReportTradeNpc==0 &&
                q.Vars.At(1)?.Items is [{EventItemId:2001573,Var:"UI8BH",Seed:1,PerCredit:0}],
            67129 => q.Previous is [67128] && q.Capabilities is ["emote"] && q.IssuerNpc==1012060 &&
                q.ReceiverNpc==1012060 && q.IssuerTerritory==401 && q.ReceiverTerritory==401 &&
                step is {Type:"use-emote",TargetNpcs:[1013498,1012359,1012360],Qty:3,EmoteIds:[30],TodoCounter:"UI8AH"} &&
                QuestVars.Rule8(q,1) is { Kind:"per-target", Targets:[
                    {Id:1013498,Var:"UI8BL",Threshold:1}, {Id:1012359,Var:"UI8AL",Threshold:1},
                    {Id:1012360,Var:"UI8BH",Threshold:1}], Todo:[{Index:0,Var:"UI8AH",Max:3}] },
            _ => false
        };
    }

    internal static bool CanReport(QuestDef q, QuestProgress p, int npc) =>
        Ready(q) && p.Seq==255 && npc==q.ReceiverNpc && p.Counters.Values.All(v=>v==0) &&
        p.ExpansionReceipt is {Seq:1} proof && proof.Quest==q.Id && (q.Id switch
        {
            67122 => proof is { Item:2001573, Targets:[1011903] },
            67129 => proof is { Item:0, Targets:[1013498,1012359,1012360] },
            _ => false
        });
}

public sealed partial class QuestRules
{
    // A numeric NPC alone is ambiguous. Only accept a reviewed placement observed by the host.
    internal (bool Ok, string? Reason, QuestEntry? Entry) PlacedEmote(ClientQuestLog log, QuestDef q,
        ExpansionQuestSite site, int emote)
    {
        if (q.Id!=67129 || emote!=30 || !ExpansionInteractions.Ready(q) ||
            !ExpansionInteractions.Matches(site) || !log.Active.TryGetValue(q.Id,out var p) ||
            p.Seq!=1 || p.ExpansionReceipt!=null)
            return (false,"wrong-expansion-target",null);
        var step = q.Steps[1];
        var gates = q.Vars!.At(1)!.Targets;
        var count = p.Credited?.Count ?? 0;
        if (count>=3 || p.Credited?.Any(id=>!gates.Any(t=>t.Id==id))==true ||
            p.Counters.GetValueOrDefault("UI8AH")!=count ||
            gates.Any(t=>p.Counters.GetValueOrDefault(t.Var)!=(p.Credited?.Contains(t.Id)==true ? 1 : 0)))
            return (false,"inconsistent-expansion-credit",null);
        var result = Credit(q,p,step,site.Npc,3);
        if (result.Ok && p.Seq==255)
            p.ExpansionReceipt = new(q.Id,1,0,step.TargetNpcs.ToArray());
        return result;
    }
}

public sealed partial class RunService
{
    public QuestOutcome QuestPlacedEmote(Operation operation, ExpansionQuestSite site, int emote)
        => store.Mutate(operation, new {kind="expansion-emote",operation.CharacterId,site.Territory,site.Instance,site.Npc,emote}, state =>
    {
        const int questId = 67129;
        var career = Own(state,operation);
        RequireOutsideRunOrField(state,career);
        var rules = QRules();
        if (rules.Catalog.Find(questId) is not { } q) return Refuse("emote",questId,"unknown-quest");
        var (ok,reason,entry) = rules.PlacedEmote(LogOf(career),q,site,emote);
        return ok ? new QuestOutcome("emote",questId,true,null,entry,false,false,null,[],entry!.Slot) :
            Refuse("emote",questId,reason ?? "refused");
    });
}
