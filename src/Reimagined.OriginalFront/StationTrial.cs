using Reimagined.Runs;

namespace Reimagined.OriginalFront;

/// <summary>
/// E26-stations, rules-host side of the trial switches for the capabilities that block main-quest stations 5-16 (all default off).
/// The front side is work/original-client-run/station_flow.py; quests that are not in playable.json are installed by the E26-testplay path
/// (OF_QUEST_TRIAL, QuestTrial.cs). Nothing here changes the catalog, QuestCatalog.FrontServedCapabilities or Reachable.
///
///   OF_QUEST_EVENT_ENEMIES=1         K1 event enemies of the CURRENT step of an active quest are spawned and credited (the Codex K1 wiring in
///                                    QuestHost / RunService.QuestFieldSpawns, which is otherwise off until "event-enemies" is a served capability).
///                                    It also enables the quest-op "abandon", exactly as the served capability would.
///   OF_QUEST_BATTLE=prompt|aid-win   the quest-op "battle-enter" (sent by the front when the quest-battle Yes/No prompt returns Yes) gets an answer:
///                                    prompt  = refused with reason quest-battle-entry-not-served (the quest is not changed; the front closes
///                                              the event with result 0). For measuring the prompt window only.
///                                    aid-win = TEST AID (labelled, no fight): the prompt step is passed and the battle is counted as won.
///                                    NO quest battle is served in either mode: the zone-in / director packets are OPEN and the in-field
///                                    adaptation is not built (enemy names are reference-tier candidates, not bound placements).
///   OF_QUEST_BATTLE=instance         E27 quest-battle: the solo instanced quest battle (QuestBattleInstanceHost.cs). Needs OF_DUTY=1 and the battle in
///                                    data/original-client/quest-battles/instance-bindings.json; its enemy gate and the test tokens of OF_QB_WIRE
///                                    (names=candidate, noenemies, seq=early, companions) are the host's. Prompt / aid-win stay byte-identical.
///
/// The switches are read by Program.Main only and handed to the live Bridge (<see cref="FromEnvironment"/> reads the environment on every
/// call and is never cached), so a self-test Bridge is not affected by the launching shell.
/// ENGINEERING CHECK ONLY: nothing here was run against the original client (work/e26/live/stations.md).
/// </summary>
public sealed class StationTrial(StationTrial.Switches switches, QuestCatalog quests, RunService runs, Func<string, Operation> op, Action<string> say)
{
    public const string EventEnemiesSwitch = "OF_QUEST_EVENT_ENEMIES";
    public const string BattleSwitch = "OF_QUEST_BATTLE";
    public const string BattlePrompt = "prompt", BattleAidWin = "aid-win";
    public const string BattleInstance = "instance";       // E27 quest-battle
    public const string QbWireSwitch = QuestBattleInstanceHost.WireSwitch;
    public const string NotServed = "quest-battle-entry-not-served";

    /// <summary>EventEnemies: K1 spawn / credit on. BattleMode: null (off), "prompt" or "aid-win".</summary>
    public sealed record Switches(bool EventEnemies, string? BattleMode, string QbWire = "")
    {
        public static readonly Switches Off = new(false, null);
        public bool Any => EventEnemies || BattleMode is not null;
        public string Describe() => string.Join(", ", new[] { EventEnemies ? EventEnemiesSwitch + "=1" : null, BattleMode is null ? null : BattleSwitch + "=" + BattleMode,
            BattleMode == BattleInstance && QbWire.Length > 0 ? QbWireSwitch + "=" + QbWire : null }.Where(x => x is not null));
    }

    public static Switches Parse(string? eventEnemies, string? battle, string? qbWire = null)
    {
        var mode = (battle ?? "").Trim().ToLowerInvariant();
        if (mode == BattleInstance)      // E27 quest-battle: OF_QB_WIRE is kept in instance mode only (off and the other modes keep today's record value)
            return new(eventEnemies == "1", mode, string.Join(",", QuestBattleInstanceHost.ParseTokens(qbWire).Order(StringComparer.Ordinal)));
        return new(eventEnemies == "1", mode is BattlePrompt or BattleAidWin ? mode : null);     // any other value (also "1") is off: the mode must be named
    }

    /// <summary>The switches named by the environment right now (read on every call, never cached).</summary>
    public static Switches FromEnvironment() => Parse(Environment.GetEnvironmentVariable(EventEnemiesSwitch), Environment.GetEnvironmentVariable(BattleSwitch),
        Environment.GetEnvironmentVariable(QbWireSwitch));

    public bool EventEnemies => switches.EventEnemies;
    public string? BattleMode => switches.BattleMode;
    /// <summary>E27 quest-battle: the instance-mode host (set by the caller in mode instance; null otherwise).</summary>
    public QuestBattleInstanceHost? Instance { get; init; }

    private static QuestOutcome No(int q, string reason) => new("battle-enter", q, false, reason, null, false, false, null, []);

    /// <summary>quest-op "battle-enter" {questId, questBattleId, npc?, eobj?, instance?}. Refusals never change the quest:
    /// unknown-quest, not-active, not-a-battle-prompt-step (the current step is neither the quest-battle step nor the step right before
    /// it), wrong-battle (not the battle of that step), quest-battle-entry-not-served (mode prompt), or the reason of the prompt step's own op.
    /// aid-win: the prompt step is passed with the op its type asks for (interact for an event object, talk for an NPC), then the battle
    /// step is passed with a won battle-result; the answer carries the entry after both.</summary>
    /// <summary>The checks BattleEnter and BattleCheck share (no state is changed): the refusal, or the quest, its entry, the current step and
    /// whether it is the battle step itself.</summary>
    private (QuestOutcome? Refused, QuestDef Q, QuestEntry Entry, QuestStepDef Step, bool AtBattle) Shared(string opName, int questId, int questBattleId)
    {
        QuestOutcome N(string reason) => new(opName, questId, false, reason, null, false, false, null, []);
        if (quests.Find(questId) is not { } q) return (N("unknown-quest"), null!, null!, null!, false);
        var entry = runs.GetQuestSnapshot(op("quest-sync")).Active.FirstOrDefault(e => e.Quest == questId);
        if (entry is null) return (N("not-active"), q, null!, null!, false);
        var step = q.Step(entry.Seq);
        // The contest offers its prompt on the only talk stage. It holds that
        // stage until the authoritative private instance has returned.
        if (questId==QuestContest.Quest)
        {
            if (switches.BattleMode!=BattleInstance || !QuestContest.Ready(quests) ||
                step is not {Seq:1,Type:"talk",TargetNpcs:[QuestContest.Keeper]})
                return (N("not-a-battle-prompt-step"),q,entry,step!,false);
            return (questBattleId==QuestContest.Battle ? null : N("wrong-battle"),q,entry,step,true);
        }
        var atBattle = step is { Type: "quest-battle" };
        var next = !atBattle && q.NextSeq(entry.Seq) is { } n ? q.Step(n) : null;
        if (step is null || (!atBattle && next is not { Type: "quest-battle" })) return (N("not-a-battle-prompt-step"), q, entry, step!, atBattle);
        var battleStep = atBattle ? step : next!;
        // the same rule as QuestRules.BattleResult: the step's battle id when it has one, else one of the quest's
        IReadOnlyList<int> known = battleStep.QuestBattleId != 0 ? [battleStep.QuestBattleId] : q.QuestBattleIds;
        if (questBattleId <= 0 || !known.Contains(questBattleId)) return (N("wrong-battle"), q, entry, step, atBattle);
        return (null, q, entry, step, atBattle);
    }

    /// <summary>E28 qb-entry-ct9003: quest-op "battle-check" {questId, questBattleId, seq, npc, eobj, instance, kind} (the front asks it when the client's
    /// CT 9003 arrives, before it answers the prompt). The same checks as <see cref="BattleEnter"/> and NOTHING is changed: off = unknown-op;
    /// prompt = quest-battle-entry-not-served; aid-win = accepted when the prompt step can be passed; instance = every refusal of the instance
    /// host's Enter without entering (QuestBattleInstanceHost.Check). Accepted answers carry reason null; the quest log is never touched.</summary>
    public QuestOutcome BattleCheck(int questId, int questBattleId, int npc, int eobj, int instance)
    {
        QuestOutcome N(string reason) => new("battle-check", questId, false, reason, null, false, false, null, []);
        if (switches.BattleMode is not { } mode) return N("unknown-op");
        var (refused, q, entry, step, atBattle) = Shared("battle-check", questId, questBattleId);
        if (refused is not null) return refused;
        if (mode == BattleInstance)
            return Instance is { } host ? host.Check(q, entry, step, atBattle, questBattleId, npc, eobj, instance) : N("quest-battle-data-incomplete");
        if (mode == BattlePrompt) return N(NotServed);
        if (!atBattle && !QuestBattleInstanceHost.PromptPassable(step, npc, eobj)) return N("prompt-step-not-passable");
        return new("battle-check", questId, true, null, null, false, false, null, []);
    }

    public QuestOutcome BattleEnter(int questId, int questBattleId, int npc, int eobj, int instance, int eventItem = 0)
    {
        if (switches.BattleMode is not { } mode) return new("battle-enter", questId, false, "unknown-op", null, false, false, null, []);
        var (refused, q, entry, step, atBattle) = Shared("battle-enter", questId, questBattleId);
        if (refused is not null) return refused;
        if (questId==QuestContest.Quest && eventItem!=0) return No(questId,"wrong-contest-prompt");
        if (questId == 66540)
        {
            if (mode != BattleInstance || !atBattle || entry.Seq != 2 || questBattleId != 63)
                return No(questId, "patrol-instance-required");
            if (eobj != 2002329 || instance != 4302067 || eventItem != 2000771)
                return No(questId, "patrol-item-or-site");
        }
        if (mode == BattleInstance)      // E27 quest-battle: the instance host answers (refusals never change the quest)
            return Instance is { } host ? host.Enter(q, entry, step, atBattle, questBattleId, npc, eobj, instance) : No(questId, "quest-battle-data-incomplete");
        if (mode == BattlePrompt)
        {
            say($"quests: quest battle {questBattleId} of quest {questId}: prompt answered Yes; entry is not served ({BattleSwitch}={BattlePrompt}), quest unchanged");
            return No(questId, NotServed);
        }
        if (!atBattle)
        {
            var passed = step.Type switch
            {
                "interact-eobj" when eobj > 0 => runs.QuestInteract(op("quest-interact"), questId, eobj, instance, 0),
                "talk" when npc > 0 => runs.QuestTalk(op("quest-talk"), questId, npc),
                _ => No(questId, "prompt-step-not-passable")
            };
            if (!passed.Accepted) return passed with { Op = "battle-enter" };
            // a counted prompt step (several objects) may still be on the same sequence: then there is no battle yet
            if (passed.Entry is not { } after || q.Step(after.Seq) is not { Type: "quest-battle" }) return passed with { Op = "battle-enter" };
        }
        var won = runs.QuestBattleResult(op("quest-battle-result"), questId, questBattleId, true);
        say($"quests: TEST AID quest battle {questBattleId} of quest {questId} counted as WON with no fight ({BattleSwitch}={BattleAidWin}); "
            + (won.Accepted ? $"quest at seq {won.Entry?.Seq}" : "refused: " + won.Reason));
        return won with { Op = "battle-enter" };
    }
}
