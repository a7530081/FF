using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E28 lane kit-SAM: data-keyed rules the SAM 武士 kit (data/jobs/e28-kits/SAM) needs and the generic engine lacks. No ability id appears
/// here; an ability or status without these keys is untouched (every method is a no-op for it). Keys (all listed in GameplayKeys by hook H1):
/// samGaugeByLevel / samComboGaugeByLevel {gauge: {level: amount}} (劍氣 gains change at Lv52/62), iaijutsuSen N (exactly N of the three 閃
/// held; all are spent), forbidsStatus id, levelStatuses [{id,name,seconds,fromLevel,stacks}] (self statuses gated by level),
/// meikyoApplyStatus {..} (applied while 明鏡止水 is active), senToKenki N (葉隱), startsGcd (默想 shares the GCD), samStatusPotency
/// {status, potencyByLevel}, comboPositionalPotency (flat; level table via binding), castSecondsByLevel {level: s}, morph [ids] (metadata).
/// Status-definition properties read here: damageDealtByLevel (風月), hasteByLevel (風花), comboBypass (明鏡止水), meditate {kenki, seconds}.
/// Derived gauge "sen" = setsu + getsu + ka (3 booleans), synced after every transaction and every tick.
/// </summary>
public sealed partial class CombatWorld
{
    private static readonly string[] SenGauges = ["setsu", "getsu", "ka"];

    private static bool SamuraiHasKey(AbilityDefinition a, string key, out JsonElement value)
    {
        value = default;
        return a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out value);
    }

    private static double SamuraiAtLevel(JsonElement map, int level, double fallback = 0)
    {
        if (map.ValueKind != JsonValueKind.Object) return fallback;
        var best = -1;
        foreach (var p in map.EnumerateObject())
            if (int.TryParse(p.Name, out var l) && l <= level && l > best && p.Value.ValueKind == JsonValueKind.Number) { best = l; fallback = p.Value.GetDouble(); }
        return fallback;
    }

    private void SamuraiSyncSen(ActorState actor)
    {
        if (!catalog.Kits.TryGetValue(actor.JobId, out var kit) || kit.Resources.All(r => r.Id != "sen")) return;
        var count = SenGauges.Count(g => actor.Gauge(g) > 0);
        if (actor.Gauge("sen") != count) actor.SetGauge("sen", count);
    }

    /// <summary>iaijutsuSen / forbidsStatus / senToKenki restrictions (GaugeRestriction hook H2).</summary>
    private string? SamuraiRestriction(ActorState actor, AbilityDefinition ability)
    {
        if (actor.JobId != "SAM" || ability.Gameplay.ValueKind != JsonValueKind.Object) return null;
        SamuraiSyncSen(actor);
        if (SamuraiHasKey(ability, "iaijutsuSen", out var need) && need.ValueKind == JsonValueKind.Number &&
            SenGauges.Count(g => actor.Gauge(g) > 0) != (int)need.GetDouble()) return "requires-sen";
        if (Gameplay.Text(ability, "forbidsStatus") is { Length: > 0 } forbid && ActiveStatus(actor, forbid) is not null) return "forbidden-by-" + forbid;
        if (Gameplay.Number(ability, "senToKenki") > 0 && SenGauges.All(g => actor.Gauge(g) == 0)) return "requires-sen";
        return null;
    }

    /// <summary>All SAM transactions; called at the END of GaugeTransactions (hook H3), so generic gains already happened.</summary>
    private void SamuraiTransactions(ActorState actor, AbilityDefinition ability, bool combo)
    {
        if (actor.JobId != "SAM" || ability.Gameplay.ValueKind != JsonValueKind.Object) return;
        var level = actor.PermanentLevel;
        // any action other than 默想 itself breaks the meditation
        if (ActiveStatus(actor, "sam.meditate") is { } med && !Gameplay.Flag(ability, "startsGcd")) actor.Statuses.Remove(med.Id);
        if (Gameplay.Number(ability, "iaijutsuSen") > 0) foreach (var g in SenGauges) actor.SetGauge(g, 0);
        if (Gameplay.Number(ability, "senToKenki") is var per and > 0)
        {
            var held = SenGauges.Count(g => actor.Gauge(g) > 0);
            foreach (var g in SenGauges) actor.SetGauge(g, 0);
            AddGauge(actor, "kenki", held * (int)per);
        }
        foreach (var key in combo ? new[] { "samGaugeByLevel", "samComboGaugeByLevel" } : new[] { "samGaugeByLevel" })
            if (SamuraiHasKey(ability, key, out var map) && map.ValueKind == JsonValueKind.Object)
                foreach (var gauge in map.EnumerateObject()) AddGauge(actor, gauge.Name, (int)SamuraiAtLevel(gauge.Value, level));
        if (SamuraiHasKey(ability, "levelStatuses", out var list) && list.ValueKind == JsonValueKind.Array)
            foreach (var def in list.EnumerateArray()) SamuraiGrant(actor, ability, def);
        if (SamuraiHasKey(ability, "meikyoApplyStatus", out var meikyo) && meikyo.ValueKind == JsonValueKind.Object &&
            actor.Statuses.Values.Any(s => s.ExpiresAt > Tick && s.Stacks > 0 && Prop(s.Definition, "comboBypass") > 0))
            SamuraiGrant(actor, ability, meikyo);
        if (Gameplay.Flag(ability, "startsGcd"))
        {
            actor.SharedRecastStartedAt = Tick;
            actor.NextCastAt = Math.Max(actor.NextCastAt, Tick + GcdTicks(actor, ability));
        }
        SamuraiSyncSen(actor);
    }

    private void SamuraiGrant(ActorState actor, AbilityDefinition ability, JsonElement def)
    {
        var id = PropText(def, "id");
        if (id.Length == 0 || actor.PermanentLevel < Prop(def, "fromLevel", 1)) return;
        var seconds = Prop(def, "seconds", 30);
        actor.Statuses[id] = new KitStatus { Id = id, SourceId = actor.Id, AbilityId = ability.Id, Definition = def, StartedAt = Tick,
            ExpiresAt = Tick + Seconds(seconds), Stacks = Math.Max(1, (int)Prop(def, "stacks", 1)), NextTickAt = Tick + 3 * TicksPerSecond };
        Emit("status-applied", actor.Id, actor.Id, ability.Id, (int)seconds, SourceAction(ability), null, id);
    }

    /// <summary>Potency hook H4: status-conditional potency (燕飛) and combo + positional (月光 / 花車).</summary>
    private double SamuraiPotency(ActorState actor, AbilityDefinition ability, EnemyState? enemy, bool comboMet, double potency)
    {
        if (actor.JobId != "SAM" || ability.Gameplay.ValueKind != JsonValueKind.Object) return potency;
        if (SamuraiHasKey(ability, "samStatusPotency", out var sp) && sp.ValueKind == JsonValueKind.Object && ActiveStatus(actor, PropText(sp, "status")) is not null &&
            sp.TryGetProperty("potencyByLevel", out var table)) potency = SamuraiAtLevel(table, actor.PermanentLevel, potency);
        var positional = Gameplay.Text(ability, "positional");
        if (comboMet && enemy is not null && positional.Length > 0 && PositionalMet(actor, enemy, positional) &&
            Value(actor, ability, "comboPositionalPotency", 0) is var cp and > 0) potency = cp;
        return potency;
    }

    /// <summary>Combo hook H5: 明鏡止水 lets a weaponskill with a combo predecessor combo without it.</summary>
    private bool SamuraiMeikyo(ActorState actor, AbilityDefinition ability) =>
        actor.JobId == "SAM" && Gameplay.Flag(ability, "weaponskill") && HasComboAfter(ability) &&
        actor.Statuses.Values.Any(s => s.ExpiresAt > Tick && s.Stacks > 0 && Prop(s.Definition, "comboBypass") > 0);

    /// <summary>Outgoing damage hook H6: 風月 (10 %, 13 % from Lv78).</summary>
    private double SamuraiOutgoing(ActorState actor)
    {
        var result = 1.0;
        if (actor.JobId != "SAM") return result;
        foreach (var s in actor.Statuses.Values)
            if (s.ExpiresAt > Tick && s.Stacks > 0 && s.Definition.ValueKind == JsonValueKind.Object && s.Definition.TryGetProperty("damageDealtByLevel", out var m))
                result *= SamuraiAtLevel(m, actor.PermanentLevel, 1);
        return result;
    }

    /// <summary>Speed hook H7 (GCD and cast): 風花 shortens recast and cast (10 %, 13 % from Lv78); TC floors to 10 ms.</summary>
    private double SamuraiSpeed(ActorState actor, double seconds)
    {
        var factor = 1.0;
        if (actor.JobId != "SAM") return seconds;
        foreach (var s in actor.Statuses.Values)
            if (s.ExpiresAt > Tick && s.Stacks > 0 && s.Definition.ValueKind == JsonValueKind.Object && s.Definition.TryGetProperty("hasteByLevel", out var m))
                factor = Math.Min(factor, SamuraiAtLevel(m, actor.PermanentLevel, 1));
        return factor == 1 || seconds <= 0 ? seconds : Math.Floor(seconds * factor * 100 + 1e-9) / 100;
    }

    /// <summary>Cast hook H7b: castSecondsByLevel (居合術 1.8 s -> 1.3 s from Lv74, trait 277).</summary>
    private double SamuraiCastBase(ActorState actor, AbilityDefinition ability, double seconds) =>
        actor.JobId == "SAM" && SamuraiHasKey(ability, "castSecondsByLevel", out var m) ? SamuraiAtLevel(m, actor.PermanentLevel, seconds) : seconds;

    /// <summary>UpdateKit hook H8: derived sen, 默想 ticks (in combat only, stationary only).</summary>
    private void SamuraiUpkeep(ActorState actor)
    {
        if (actor.JobId != "SAM") return;
        SamuraiSyncSen(actor);
        if (ActiveStatus(actor, "sam.meditate") is not { } med) return;
        if (actor.MoveInput != default) { actor.Statuses.Remove(med.Id); return; }
        if (med.NextTickAt > Tick) return;
        med.NextTickAt += 3 * TicksPerSecond;
        if (!InCombat() || !med.Definition.TryGetProperty("meditate", out var m)) return;
        AddGauge(actor, "kenki", (int)Prop(m, "kenki"));
        if (actor.PermanentLevel >= Prop(m, "stackFromLevel", 80)) AddGauge(actor, "meditation", (int)Prop(m, "stacks"));
    }
}
