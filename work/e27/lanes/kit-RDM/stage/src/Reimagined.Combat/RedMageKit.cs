using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 kit-RDM: the Red Mage rules the generic engine cannot express with data alone (see work/e27/lanes/kit-RDM/HOOKS.md).
/// Everything here is inert unless an ability or status carries one of the new <c>rdm*</c> keys, so no other job changes.
///   rdmEnchanted        {cost:{whiteMana,blackMana}, freeWith:"magicked_swordplay", stackFromLevel:68}: an enchanted melee action spends both
///                       gauges, or one 魔法劍術 stack instead (never both); from stackFromLevel it adds one 魔元集 stack (Trait 482).
///   rdmAcceleratable    a spell that is instant while 促進 is active; the status is spent by the cast (Dualcast is kept) and a spell with
///                       procStatus then always gives its proc (Action 7518 text, TC).
///   rdmGrantsDualcast   a hard cast grants one instant cast for 15 s (Trait 216 連續魔法); an instant cast does not grant it.
///   rdmReplacedByFinisher  Verthunder/Veraero (and II/III) cannot be used at 3 魔元集 (Trait 482: the finisher replaces them).
///   rdmFinisherProc     {status, when: whiteOverBlack | blackOverWhite}: the proc is certain when the gauge comparison holds before the gain.
///   rdmBreaksCombo      Manafication ends the melee combo and the enchanted chain statuses (Action 7521 text: 此技能會中斷連擊).
/// Status keys: <c>fromLevel</c>, <c>stacksByLevel</c> {level: stacks}, <c>onExhaust</c> (status applied when the last stack is spent),
/// <c>rdmChain</c> (engine-internal chain state, cleared by any other GCD attack).
/// Gauge <c>whiteLower</c> is derived (1 while 白魔元 &lt; 黑魔元) because the spec grammar has no gauge-versus-gauge comparison.
/// </summary>
public sealed partial class CombatWorld
{
    private const string RdmWhite = "whiteMana", RdmBlack = "blackMana", RdmStacks = "manaStacks", RdmLower = "whiteLower";
    private const string RdmSwordplay = "magicked_swordplay", RdmAccel = "acceleration", RdmDual = "dualcast", RdmManafication = "manafication";
    private static readonly JsonElement RdmDualcastDefinition = JsonDocument.Parse(
        "{\"id\":\"dualcast\",\"name\":\"連續魔法\",\"sourceStatusId\":1249,\"target\":\"self\",\"seconds\":15,\"stacks\":1}").RootElement.Clone();

    private static bool RdmObject(AbilityDefinition ability, string key, out JsonElement value)
    {
        value = default;
        return ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out value) && value.ValueKind == JsonValueKind.Object;
    }

    private bool RdmStatusReachedLevel(ActorState actor, JsonElement definition) => actor.PermanentLevel >= Prop(definition, "fromLevel", 1);

    private bool RdmFree(ActorState actor, JsonElement enchanted)
    {
        var id = PropText(enchanted, "freeWith");
        return id.Length > 0 && actor.Statuses.TryGetValue(id, out var s) && s.ExpiresAt > Tick && s.Stacks > 0;
    }

    private void RdmSyncLower(ActorState actor)
    {
        if (GaugeMaximum(actor, RdmLower) <= 0) return;
        actor.SetGauge(RdmLower, actor.Gauge(RdmWhite) < actor.Gauge(RdmBlack) ? 1 : 0);
    }

    /// <summary>Hook (GaugeRestriction): enchanted actions need the gauges or a 魔法劍術 stack; the plain spells give way to the finisher.</summary>
    private string? RdmRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (RdmObject(ability, "rdmEnchanted", out var enchanted) && !RdmFree(actor, enchanted))
        {
            var cost = enchanted.TryGetProperty("cost", out var c) && c.ValueKind == JsonValueKind.Object ? c : default;
            if (cost.ValueKind == JsonValueKind.Object)
                foreach (var p in cost.EnumerateObject())
                    if (p.Value.ValueKind == JsonValueKind.Number && actor.Gauge(p.Name) < (int)p.Value.GetDouble()) return "insufficient-" + p.Name;
        }
        if (Gameplay.Flag(ability, "rdmReplacedByFinisher") && actor.PermanentLevel >= 68 && actor.Gauge(RdmStacks) >= 3) return "replaced-by-finisher";
        return null;
    }

    /// <summary>Hook (GaugeTransactions, before costs and gains): spends the enchanted cost, adds the 魔元集 stack, rolls the finisher proc.</summary>
    private void RdmBeforeGauge(ActorState actor, AbilityDefinition ability)
    {
        if (RdmObject(ability, "rdmEnchanted", out var enchanted))
        {
            if (RdmFree(actor, enchanted))
            {
                var status = actor.Statuses[PropText(enchanted, "freeWith")];
                if (--status.Stacks <= 0) actor.Statuses.Remove(status.Id);
            }
            else if (enchanted.TryGetProperty("cost", out var cost) && cost.ValueKind == JsonValueKind.Object)
                foreach (var p in cost.EnumerateObject())
                    if (p.Value.ValueKind == JsonValueKind.Number) actor.SetGauge(p.Name, Math.Max(0, actor.Gauge(p.Name) - (int)p.Value.GetDouble()));
            var from = Prop(enchanted, "stackFromLevel", 0);
            if (from > 0 && actor.PermanentLevel >= from) AddGauge(actor, RdmStacks, 1);
        }
        if (RdmObject(ability, "rdmFinisherProc", out var proc))
        {
            var when = PropText(proc, "when");
            var holds = when == "whiteOverBlack" ? actor.Gauge(RdmWhite) > actor.Gauge(RdmBlack)
                : when == "blackOverWhite" && actor.Gauge(RdmBlack) > actor.Gauge(RdmWhite);
            if (holds) RdmGiveProc(actor, ability, PropText(proc, "status"), "rdm-finisher");
        }
    }

    private void RdmGiveProc(ActorState actor, AbilityDefinition ability, string statusId, string instance)
    {
        foreach (var definition in StatusDefinitions(ability, "procStatus"))
        {
            if (PropText(definition, "id") != statusId || actor.PermanentLevel < Prop(definition, "fromLevel", 1)) continue;
            actor.Statuses[statusId] = new KitStatus { Id = statusId, SourceId = actor.Id, AbilityId = ability.Id, Definition = definition,
                StartedAt = Tick, ExpiresAt = Tick + Seconds(Prop(definition, "seconds", 30)), Stacks = 1 };
            Emit("proc", actor.Id, actor.Id, ability.Id, 0, SourceAction(ability), instance, statusId);
        }
    }

    /// <summary>Hook (Casting.cs, instant test): 促進 makes the next 赤雷電/赤勁風/散碎 (and their upgrades) instant.</summary>
    private bool RdmAcceleratedCast(ActorState actor, AbilityDefinition ability) =>
        Gameplay.Flag(ability, "rdmAcceleratable") && HasStatus(actor, RdmAccel);

    /// <summary>Hook (ResolveCast, attack path, after RollProc).</summary>
    private void RdmAfterCast(ActorState actor, AbilityDefinition ability, PendingCast cast)
    {
        var isGcd = !Gameplay.Flag(ability, "ogcd");
        if (Gameplay.Flag(ability, "rdmAcceleratable") && cast.Instant && !cast.UsesInstantCharge && HasStatus(actor, RdmAccel))
        {
            actor.Statuses.Remove(RdmAccel);
            foreach (var definition in StatusDefinitions(ability, "procStatus")) RdmGiveProc(actor, ability, PropText(definition, "id"), cast.Id);
        }
        if (actor.InstantCharges == 0) actor.Statuses.Remove(RdmDual);
        if (Gameplay.Flag(ability, "rdmGrantsDualcast") && !cast.Instant && actor.InstantCharges == 0)
        {
            actor.InstantCharges = 1;
            actor.InstantUntil = Tick + 15 * TicksPerSecond;
            actor.Statuses[RdmDual] = new KitStatus { Id = RdmDual, SourceId = actor.Id, AbilityId = ability.Id, Definition = RdmDualcastDefinition,
                StartedAt = Tick, ExpiresAt = actor.InstantUntil, Stacks = 1 };
        }
        if (isGcd && Gameplay.Number(ability, "potency") > 0)
        {
            if (ability.Tags.Contains("magic") && actor.Statuses.TryGetValue(RdmManafication, out var mana) && mana.ExpiresAt > Tick && --mana.Stacks <= 0)
            {
                actor.Statuses.Remove(RdmManafication);
                if (mana.Definition.TryGetProperty("onExhaust", out var exhaust) && exhaust.ValueKind == JsonValueKind.Object && actor.PermanentLevel >= Prop(exhaust, "fromLevel", 1))
                {
                    var id = PropText(exhaust, "id");
                    actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = exhaust,
                        StartedAt = Tick, ExpiresAt = Tick + Seconds(Prop(exhaust, "seconds", 30)), Stacks = 1 };
                    Emit("proc", actor.Id, actor.Id, ability.Id, 0, SourceAction(ability), cast.Id, id);
                }
            }
            foreach (var stale in actor.Statuses.Values.Where(s => s.AbilityId != ability.Id && s.Definition.TryGetProperty("rdmChain", out var chain) &&
                         chain.ValueKind == JsonValueKind.True).ToArray()) actor.Statuses.Remove(stale.Id);
        }
        RdmSyncLower(actor);
    }

    /// <summary>Hook (FinishUtility): Manafication breaks the combo; stacksByLevel sets the stack count of the status the use applied.</summary>
    private void RdmAfterUtility(ActorState actor, AbilityDefinition ability)
    {
        if (Gameplay.Flag(ability, "rdmBreaksCombo"))
        {
            actor.LastWeaponskill = null;
            actor.ComboUntil = 0;
            foreach (var chain in actor.Statuses.Values.Where(s => s.Definition.TryGetProperty("rdmChain", out var c) && c.ValueKind == JsonValueKind.True).ToArray())
                actor.Statuses.Remove(chain.Id);
        }
        foreach (var status in actor.Statuses.Values.Where(s => s.AbilityId == ability.Id && s.Definition.TryGetProperty("stacksByLevel", out var t) &&
                     t.ValueKind == JsonValueKind.Object))
        {
            var table = status.Definition.GetProperty("stacksByLevel");
            foreach (var p in table.EnumerateObject().OrderBy(p => int.Parse(p.Name)))
                if (int.Parse(p.Name) <= actor.PermanentLevel && p.Value.ValueKind == JsonValueKind.Number) status.Stacks = (int)p.Value.GetDouble();
        }
        RdmSyncLower(actor);
    }
}
