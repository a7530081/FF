using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// Data-driven effects of statuses and actions on the wielder (plan item B). Every key is read from the status or ability
/// definition; no ability id appears here. Keys of a status (inside "applyStatus"):
/// <list type="bullet">
/// <item><c>damageTakenMultiplier</c>: incoming damage factor while active (0 = invulnerable). Read by <see cref="MitigatedDamage"/>,
/// so the damage a hit does and the healing forecast agree.</item>
/// <item><c>blockFraction</c> with <c>alwaysBlock</c>: every incoming hit is blocked and reduced by the fraction (Bulwark). The engine
/// has no block chance; the fraction is an implementation_choice.</item>
/// <item><c>healthFloor</c>: damage cannot take the actor below this HP while active (Holmgang, floor 1). Applied to the hit and to
/// the forecast (<see cref="ProjectHealth"/>).</item>
/// <item><c>maxHealthMultiplier</c> and <c>healFractionOfMax</c>: maximum HP factor while active, and an immediate heal when applied
/// (Thrill of Battle). The bonus is recomputed every tick from the active statuses, so it ends on expiry, replacement or death.</item>
/// <item><c>freeNextSpell</c>: the next spell that costs MP costs nothing (Thin Air); with <c>consumedBy: "spell"</c> and
/// <c>stacks</c> the existing stack consumption spends it.</item>
/// </list>
/// Ability key <c>gapCloser</c>: after the attack resolves the wielder is moved next to the target (Onslaught); not usable while bound.
/// With none of these keys present every method returns the unchanged value (the legacy golden traces prove it).
/// </summary>
public sealed partial class CombatWorld
{
    private readonly Dictionary<string, int> maxHealthBonus = new(StringComparer.Ordinal);

    private IEnumerable<KitStatus> ActiveStatuses(ActorState actor, long at)
    {
        if (actor.Statuses.Count == 0) yield break;
        foreach (var status in actor.Statuses.Values)
            if (status.ExpiresAt > at && status.Stacks > 0) yield return status;
    }

    /// <summary>Product of the incoming-damage factors of the actor's active statuses at <paramref name="at"/> (1 when none).</summary>
    private double IncomingStatusFactor(ActorState actor, long at)
    {
        var factor = 1.0;
        foreach (var status in ActiveStatuses(actor, at))
        {
            factor *= Prop(status.Definition, "damageTakenMultiplier", 1);
            if (Prop(status.Definition, "blockFraction") is > 0 and var block && FlagOf(status.Definition, "alwaysBlock")) factor *= 1 - block;
        }
        return factor;
    }

    private static bool FlagOf(JsonElement e, string key) => e.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.True;

    /// <summary>Lowest HP an active status lets hits leave the actor at (0 when none).</summary>
    private int HealthFloor(ActorState actor, long at)
    {
        var floor = 0;
        foreach (var status in ActiveStatuses(actor, at)) floor = Math.Max(floor, (int)Prop(status.Definition, "healthFloor"));
        return floor;
    }

    /// <summary>Damage that may actually be applied: never takes a living actor below its health floor.</summary>
    private int ClampToHealthFloor(ActorState actor, int damage)
    {
        var floor = HealthFloor(actor, Tick);
        if (floor <= 0 || damage <= 0) return damage;
        return Math.Clamp(actor.Health - floor, 0, damage);
    }

    /// <summary>Thin Air: an active free-next-spell status makes a spell that costs MP free.</summary>
    private bool FreeNextSpell(ActorState actor, AbilityDefinition ability) =>
        Gameplay.Number(ability, "manaCost") > 0 && ActiveStatuses(actor, Tick).Any(s => FlagOf(s.Definition, "freeNextSpell") ||
            // E24 gauge diff: Freecure (T1 tooltip 120 [32-100], status 155「下次詠唱中療傷時不會消耗MP」) frees one named spell.
            s.Definition.ValueKind == System.Text.Json.JsonValueKind.Object && s.Definition.TryGetProperty("freeNextSpellFor", out var f) &&
            f.ValueKind == System.Text.Json.JsonValueKind.String && f.GetString() == ability.Id);

    /// <summary>Recomputes the maximum-HP bonus from the active statuses (a downed actor keeps none).</summary>
    private void SyncMaxHealth(ActorState actor)
    {
        maxHealthBonus.TryGetValue(actor.Id, out var bonus);
        var factor = 1.0;
        if (actor.Health > 0)
            foreach (var status in ActiveStatuses(actor, Tick)) factor *= Prop(status.Definition, "maxHealthMultiplier", 1);
        if (bonus == 0 && factor == 1.0) return;
        var baseMax = actor.MaxHealth - bonus;
        var wanted = (int)Math.Round(baseMax * (factor - 1));
        if (wanted == bonus) return;
        actor.MaxHealth = baseMax + wanted;
        if (wanted == 0) maxHealthBonus.Remove(actor.Id); else maxHealthBonus[actor.Id] = wanted;
        if (actor.Health > actor.MaxHealth) actor.Health = actor.MaxHealth;
    }

    /// <summary>Immediate effects of a status that was just applied to <paramref name="recipient"/> (maximum HP, then the heal).</summary>
    private void OnStatusApplied(ActorState caster, ActorState recipient, AbilityDefinition ability, JsonElement definition, string instance)
    {
        if (OptionalActor(caster, "GNB")) GnbStatusApplied(recipient, definition);
        if (Prop(definition, "maxHealthMultiplier", 1) == 1 && Prop(definition, "healFractionOfMax") <= 0) return;
        SyncMaxHealth(recipient);
        var heal = (int)Math.Round(recipient.MaxHealth * Prop(definition, "healFractionOfMax"));
        var restored = heal > 0 ? RestoreHealth(caster, recipient, heal) : 0;
        if (restored > 0) Emit("healed", caster.Id, recipient.Id, ability.Id, restored, SourceAction(ability), instance, "status-heal:" + PropText(definition, "id"));
    }

    /// <summary>
    /// Effects of an attack that go beyond its damage, called once after the attack resolved: a gap closer moves the wielder, an
    /// attack with <c>attackHealPotency</c> heals the wielder and the allies within <c>radiusMeters</c> (Assize, whose heal would
    /// otherwise be lost because <c>healPotency</c> turns an action into a heal), <c>attackRestoreManaFraction</c> returns MP.
    /// </summary>
    private void AfterAttackResolved(ActorState actor, AbilityDefinition ability, EnemyState? enemy, string instance)
    {
        E28MonkAfterAttack(actor, ability);   // E27 kit-MNK hook
        ApplyGapCloser(actor, ability, enemy);
        var heal = Gameplay.Number(ability, "attackHealPotency");
        if (heal > 0)
        {
            var amount = (int)Math.Round(Value(actor, ability, "attackHealPotency") * actor.WeaponMultiplier * TraitMultiplier(actor, ability, "healMultiplier"));
            var radius = Gameplay.Number(ability, "radiusMeters", 15);
            foreach (var ally in actors.Values.Where(a => a.Health > 0 && a.Position.Distance(actor.Position) <= radius).OrderBy(a => a.Id, StringComparer.Ordinal).ToArray())
            {
                var restored = RestoreHealth(actor, ally, amount);
                if (restored > 0) Emit("healed", actor.Id, ally.Id, ability.Id, restored, SourceAction(ability), instance, "attack-heal");
            }
        }
        var mana = Gameplay.Number(ability, "attackRestoreManaFraction");
        if (mana > 0 && actor.Mana < actor.MaxMana)
        {
            var gained = Math.Min(actor.MaxMana - actor.Mana, (int)Math.Round(actor.MaxMana * mana));
            actor.Mana += gained;
            if (gained > 0) Emit("resource-gained", actor.Id, null, ability.Id, gained, SourceAction(ability), instance);
        }
    }

    /// <summary>Gap closers cannot be used while bound.</summary>
    private string? GapCloserRestriction(ActorState actor, AbilityDefinition ability) =>
        Gameplay.Flag(ability, "gapCloser") && IsBound(actor) ? "bound" : null;

    /// <summary>
    /// Onslaught: move the wielder next to its target (stop <c>gapCloserStopMeters</c> short of it, default 2) when it is further away,
    /// along the straight line, honouring terrain. Nothing happens when already close or when the way is blocked.
    /// </summary>
    private void ApplyGapCloser(ActorState actor, AbilityDefinition ability, EnemyState? enemy)
    {
        if (enemy is null || !Gameplay.Flag(ability, "gapCloser")) return;
        var stop = Gameplay.Number(ability, "gapCloserStopMeters", 2);
        var distance = actor.Position.Distance(enemy.Position);
        if (distance <= stop + 0.05) return;
        var travel = distance - stop;
        var direction = Direction(actor.Position, enemy.Position);
        var from = actor.Position;
        CombatPoint? arrived = null;
        if (terrain is not null)
        {
            var move = terrain.Move(from, direction.X * travel, direction.Z * travel);
            if (move.Moved) arrived = move.Position;
        }
        else
        {
            var destination = new CombatPoint(from.X + direction.X * travel, from.Z + direction.Z * travel, from.Y);
            if (geometry.CanStand(destination) && geometry.HasLineOfSight(from, destination)) arrived = destination;
        }
        if (arrived is not { } point) return;
        actor.Position = point;
        Emit("gap-closed", actor.Id, enemy.Definition.Id, ability.Id, (int)Math.Round((distance - actor.Position.Distance(enemy.Position)) * 100), SourceAction(ability), null);
    }
}
