using Reimagined.Runs;

namespace Reimagined.Combat;

internal sealed record BalladState(AbilityDefinition Ability, long StartedAt, long ExpiresAt, long NextProcAt,
    long? LastRepertoireAt = null);

public sealed partial class CombatWorld
{
    private BardSongSnapshot? SongView(ActorState actor) =>
        actor.Health > 0 && actor.Song is {} song && song.ExpiresAt > Tick
            ? new(song.Ability.Id,song.StartedAt,song.ExpiresAt,song.LastRepertoireAt) : null;

    private ActorState? SongAura(ActorState recipient) => recipient.Health > 0 ? actors.Values
        .Where(a => a.Health > 0 && a.Song is {} s && s.ExpiresAt > Tick &&
            a.Position.Distance(recipient.Position) <= Gameplay.Number(s.Ability,"radiusMeters"))
        .MaxBy(a => a.Song!.ExpiresAt) : null;

    private double SongDamageMultiplier(ActorState actor) => SongAura(actor)?.Song is {} song
        ? Gameplay.Number(song.Ability,"songDamageMultiplier",1) : 1;

    private void UpdateSong(ActorState actor)
    {
        if (actor.Song is not {} song) return;
        if (Tick >= song.ExpiresAt)
        {
            // Song-bound gauges (data: repertoireGaugeGain) are lost when the song ends.
            foreach (var (id, _) in GaugeMap(song.Ability, "repertoireGaugeGain")) actor.SetGauge(id, 0);
            actor.Song = null; return;
        }
        if (Tick < song.NextProcAt) return;
        song = song with { NextProcAt = song.NextProcAt + Seconds(Gameplay.Number(song.Ability,"repertoireIntervalSeconds")) };
        if (Roll(actor,Gameplay.Number(song.Ability,"repertoireChance")))
        {
            var remaining = Math.Max(0,actor.ArrowFullyRestoredAt-Tick);
            var reduction = Math.Min(remaining,Seconds(Gameplay.Number(song.Ability,"arrowRecastReductionSeconds")));
            actor.ArrowFullyRestoredAt -= reduction;
            song = song with { LastRepertoireAt = Tick };
            foreach (var (id, amount) in GaugeMap(song.Ability, "repertoireGaugeGain")) AddGauge(actor, id, amount);
            Emit("repertoire-triggered",actor.Id,actor.Id,song.Ability.Id,(int)reduction,SourceAction(song.Ability),null,"arrow-recast-ticks");
        }
        actor.Song = song;
    }

    private ArrowChargeSnapshot ArrowPool(ActorState actor, AbilityDefinition ability)
    {
        var maximum = (int)Gameplay.Number(ability,"baseCharges");
        // Job trait charges from data ("chargesByJobLevel": {"BRD": {"84": 3}}), no job ids in code.
        if (ability.Gameplay.TryGetProperty("chargesByJobLevel", out var byJob) && byJob.ValueKind == System.Text.Json.JsonValueKind.Object &&
            byJob.TryGetProperty(actor.JobId, out var levels) && levels.ValueKind == System.Text.Json.JsonValueKind.Object)
            foreach (var entry in levels.EnumerateObject())
                if (int.TryParse(entry.Name, out var level) && level <= actor.PermanentLevel) maximum = Math.Max(maximum, entry.Value.GetInt32());
        var period = Seconds(Gameplay.Number(ability,"chargeSeconds"));
        var remaining = Math.Max(0,actor.ArrowFullyRestoredAt-Tick);
        var missing = (int)((remaining+period-1)/period);
        return new((int)Gameplay.Number(ability,"arrowChargeGroup"),maximum-missing,maximum,
            missing == 0 ? 0 : actor.ArrowFullyRestoredAt-(missing-1)*period);
    }

    private ArrowChargeSnapshot? ArrowView(ActorState actor)
    {
        var ability = Acquired(actor).FirstOrDefault(a => Gameplay.Number(a,"arrowChargeGroup") > 0);
        return ability == null ? null : ArrowPool(actor,ability);
    }

    private CombatCommandResult ShootChargedArrow(ActorState actor, AbilityDefinition ability, string? id)
    {
        if (ArrowPool(actor,ability).Available == 0) return new(false,"cooldown");
        if (actor.ArrowAnimationLockUntil > Tick) return new(false,"actor-busy");
        if ((id ?? actor.TargetId) is not {} targetId || !enemies.TryGetValue(targetId,out var enemy) || !enemy.Attackable)
            return new(false,"no-living-target");
        if (!CanReachSpellTarget(actor,ability,enemy.Position)) return new(false,"target-out-of-range-or-sight");
        actor.ArrowFullyRestoredAt = Math.Max(Tick,actor.ArrowFullyRestoredAt)+Seconds(Gameplay.Number(ability,"chargeSeconds"));
        actor.ArrowAnimationLockUntil = Tick+Seconds(.6);
        if (actor.OriginalKit) actor.AnimationLockUntil = Math.Max(actor.AnimationLockUntil, Tick+Seconds(.6));   // E24: shared lock
        var cast = actor.Id+":"+ ++actor.CastCounter;
        var potency = Gameplay.Number(ability,"potency") * actor.WeaponMultiplier * SongDamageMultiplier(actor);
        if (actor.RagingStrikes?.ExpiresAt > Tick) potency *= actor.RagingStrikesMultiplier;
        Emit("cast-started",actor.Id,enemy.Definition.Id,ability.Id,0,SourceAction(ability),cast,castStartedAt:Tick,resolvesAt:Tick);
        DamageEnemy(enemy,actor,ability,(int)Math.Round(potency),cast,Tick,Tick);
        // Area arrows (data radiusMeters) hit every other attackable enemy around the target.
        if (Gameplay.Number(ability,"radiusMeters") is var radius and > 0)
            foreach (var other in enemies.Values.Where(e => e != enemy && e.Attackable && e.Position.Distance(enemy.Position) <= radius)
                         .OrderBy(e => e.Definition.Id, StringComparer.Ordinal).ToArray())
                DamageEnemy(other,actor,ability,(int)Math.Round(potency*Gameplay.Number(ability,"secondaryTargetMultiplier",1)),cast,Tick,Tick);
        Emit("cast-completed",actor.Id,enemy.Definition.Id,ability.Id,0,SourceAction(ability),cast,castStartedAt:Tick,resolvesAt:Tick);
        return new(true,"accepted");
    }
}
