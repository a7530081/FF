using Reimagined.Runs;

namespace Reimagined.Combat;

/// <summary>
/// E8 (docs/original-client-play.md E8 item 3): automatic auto-attacks for physical actors. Off by default
/// (<see cref="AutoAttacks"/>), so every existing host, check and JobSim golden is unchanged; the original-client host turns it on.
///
/// Who: a living automatic actor (AutoCast) whose job is physical (TC ClassJob of a tank or a melee/ranged physical class,
/// <see cref="PhysicalClassJobs"/>), with an attackable, engaged target in reach, not casting.
/// Action ids (MEASURED, installed TC Action sheet 2026-12-06): 7 「攻擊」 (melee, ActionTimelineHit 1875) and 8 「射擊」
/// (ranged, ActionTimelineHit 1876). Interval: the project has no weapon delay data, so <see cref="AutoAttackSeconds"/> is an
/// implementation_choice constant. Potency: 90 melee / 80 ranged (REFERENCE community 7.x tooltips; implementation_choice here),
/// scaled by the same weapon multiplier and outgoing buffs as the actor's own attacks. Damage goes through DamageEnemy, so
/// enmity, kills and time-to-kill samples behave like any hit; the event is "damage" with ability id <see cref="AutoAttackId"/>
/// or <see cref="AutoShotId"/>.
/// </summary>
public sealed partial class CombatWorld
{
    public bool AutoAttacks { get; set; }
    public const string AutoAttackId = "auto-attack", AutoShotId = "auto-shot";
    public const double AutoAttackIntentHoldSeconds = 1.5;
    public const double AutoAttackSeconds = 3.0, MeleeAutoReach = 3.5, RangedAutoReach = 25;
    /// <summary>TC ClassJob rows of physical combat classes/jobs (GLA PGL MRD LNC ARC ROG and their jobs, DRK MCH GNB SAM DNC RPR VPR).</summary>
    public static readonly HashSet<int> PhysicalClassJobs = [1, 2, 3, 4, 5, 19, 20, 21, 22, 23, 29, 30, 31, 32, 34, 37, 38, 39, 41];
    private static readonly HashSet<int> RangedClassJobs = [5, 23, 31, 38];

    private static readonly AbilityDefinition AutoMelee = new() { Id = AutoAttackId, Name = "攻擊", SourceActionIds = [7] };
    private static readonly AbilityDefinition AutoRanged = new() { Id = AutoShotId, Name = "射擊", SourceActionIds = [8] };

    private void UpdateAutoAttack(ActorState actor)
    {
        if (!AutoAttacks || !actor.AutoCast || !actor.JobWeaponReady) { actor.NextAutoAttackAt = 0; return; }
        var job = catalog.Job(actor.JobId).SourceClassJobId;
        if (!PhysicalClassJobs.Contains(job)) return;
        var ranged = RangedClassJobs.Contains(job);
        var target = actor.TargetId is { } id && enemies.TryGetValue(id, out var t) && t.Attackable ? t : null;
        if (target is null || target.Enmity.Count == 0 ||
            actor.Position.Distance(target.Position) > (ranged ? RangedAutoReach : MeleeAutoReach) ||
            (ranged && !geometry.HasLineOfSight(actor.Position, target.Position)))
        {
            actor.NextAutoAttackAt = 0;
            return;
        }
        if (actor.NextAutoAttackAt == 0) { actor.NextAutoAttackAt = Tick + TicksPerSecond / 2; return; }   // first swing after 0.5 s
        if (actor.Cast is not null || Tick < actor.NextAutoAttackAt) return;
        // E19 (rule client-melee-first-v1, client-timed actors only, implementation_choice): while the client's own weaponskill for
        // this target is queued (intent younger than AutoAttackIntentHoldSeconds) the swing waits. e18-gla: every Fast Blade intent
        // lost its Lv1-3 target to a 90-potency swing 0.23 s later (67 target-gone expiries, 2 Fast Blades in 209 s).
        if (actor.ClientTimed && actor.Intent is { } held && held.TargetId == target.Definition.Id && Tick - held.DecidedAt < Seconds(AutoAttackIntentHoldSeconds)) return;
        actor.NextAutoAttackAt = Tick + Seconds(AutoAttackSeconds);
        var potency = (ranged ? 80.0 : 90.0) * actor.WeaponMultiplier;
        if ((actor.RagingStrikes?.ExpiresAt ?? 0) > Tick) potency *= actor.RagingStrikesMultiplier;
        var damage = (int)Math.Round(potency * EnemyTakenMultiplier(target));
        var instance = actor.Id + ":auto:" + ++actor.CastCounter;
        DamageEnemy(target, actor, ranged ? AutoRanged : AutoMelee, damage, instance, Tick, Tick);
        // E24 gauge audit 5: PLD 忠義 +5 per auto-attack hit (T1 trait 209), in combat by construction (a swing needs an engaged target)
        foreach (var r in KitResources(actor).Where(r => r.AutoAttackGain > 0 && GaugeMaximum(actor, r.Id) > 0))
            {
                var before = actor.Gauge(r.Id);
                AddGauge(actor, r.Id, r.AutoAttackGain);
                if (actor.Gauge(r.Id) > before) Emit("resource-gained", actor.Id, null, null, actor.Gauge(r.Id) - before, 0, null, r.Id);
            }
    }
}
