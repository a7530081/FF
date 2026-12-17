using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private bool OptionalActor(ActorState actor, string id) =>
        actor.JobId == id && OptionalJobCatalog.Source(catalog, id) is not null;

    private bool OptionalViper(ActorState actor) =>
        actor.JobId == "VPR" && OptionalJobCatalog.Source(catalog, "VPR")?.Selection == "VPR-B";

    private IEnumerable<(string Id, int Amount)> GaugeCosts(ActorState actor, AbilityDefinition ability) =>
        OptionalActor(actor, "MCH") ? MachinistCostMap(actor, ability) : GaugeMap(ability, "gaugeCost");

    // The simulation has a movement vector rather than a client camera. Reject a directionless request.
    private CombatCommandResult OptionalDash(ActorState actor, AbilityDefinition ability, double meters, string? fallbackTarget)
    {
        if (IsBound(actor)) return new(false, "bound");
        var direction = actor.MoveInput;
        if (direction == default && fallbackTarget != null && enemies.TryGetValue(fallbackTarget, out var enemy) && enemy.Attackable)
            direction = Direction(actor.Position, enemy.Position);
        var length = Math.Sqrt(direction.X * direction.X + direction.Z * direction.Z);
        if (length <= 1e-6) return new(false, "direction-required");
        var from = actor.Position;
        if (!TryStep(from, direction.X * meters / length, direction.Z * meters / length, out var to, out var dropped) ||
            dropped || !geometry.CanStand(to) || !geometry.HasLineOfSight(from, to) || from.Distance(to) <= 1e-6)
            return new(false, "movement-blocked");
        actor.Position = to;
        Emit("gap-closed", actor.Id, fallbackTarget, ability.Id, (int)Math.Round(from.Distance(to) * 100), SourceAction(ability), null);
        return new(true, "accepted");
    }
}
