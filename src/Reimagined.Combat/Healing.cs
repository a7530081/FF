using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private int RestoreHealth(ActorState source, ActorState recipient, int potency)
    {
        if (recipient.HealthScale != 1 && potency > 0 && potency < 1_000_000) potency = (int)Math.Ceiling(potency * recipient.HealthScale);
        var restored = Math.Clamp(potency, 0, recipient.MaxHealth - recipient.Health);
        if (restored == 0) return 0;
        recipient.Health += restored;
        var opponents = enemies.Values.Where(enemy=>enemy.Attackable && CanThreatenParty(enemy)).ToArray();
        if (opponents.Length > 0)
        {
            var share = restored * 0.5 * source.StanceEnmityMultiplier / opponents.Length;
            foreach (var enemy in opponents)
                enemy.Enmity[source.Id] = enemy.Enmity.GetValueOrDefault(source.Id) + share;
        }
        return restored;
    }

    private static int ScaledHeal(ActorState patient, int amount) =>
        patient.HealthScale != 1 && amount > 0 && amount < 1_000_000 ? (int)Math.Ceiling(amount * patient.HealthScale) : amount;

    private readonly record struct HealthEvent(long At,int Order,int Amount);
    private readonly record struct Outcome(int Health,long? DeathAt,int Deficit=0);
    private sealed record HealOption(ActorState Patient,AbilityDefinition Spell,long Lands,int Cost,
        Outcome Without,Outcome With,double Risk,bool Stable);

    private CombatPoint ExpectedPosition(ActorState patient,long at)
    {
        var seconds=Math.Clamp((at-Tick)/(double)TicksPerSecond,0,2);
        var step=4.5*MovementMultiplier(patient)*seconds;
        var projected=new CombatPoint(patient.Position.X+patient.MoveInput.X*step,patient.Position.Z+patient.MoveInput.Z*step,patient.Position.Y);
        return geometry.CanStand(projected) && geometry.HasLineOfSight(patient.Position,projected)?projected:patient.Position;
    }

    private bool CanFinishHeal(ActorState caster,AbilityDefinition spell,ActorState patient,long at)
    {
        if (caster.Id==patient.Id) return true;
        var from=ExpectedPosition(caster,at);
        var to=ExpectedPosition(patient,at);
        return from.Distance(to)<=Gameplay.Number(spell,"rangeMeters",25) && geometry.HasLineOfSight(from,to);
    }

    private List<HealthEvent> UpcomingHealthEvents(ActorState patient,long end)
    {
        var events=new List<HealthEvent>();
        foreach(var caster in actors.Values)
        {
            if(caster.Health<=0 || caster.Cast is not {} pending || pending.CompletesAt>end || pending.TargetId!=patient.Id ||
               !Gameplay.IsHeal(pending.Ability) || !CanFinishHeal(caster,pending.Ability,patient,pending.CompletesAt)) continue;
            events.Add(new(pending.CompletesAt,0,ScaledHeal(patient,HealingAmount(caster,pending.Ability))));
        }
        foreach(var enemy in enemies.Values)
        {
            if(enemy.Health<=0 || enemy.Telegraph is not {} warning || enemy.PendingAttack is not {} attack) continue;
            var at=Math.Max(warning.ResolvesAt,Math.Max(enemy.SleepUntil,enemy.FrozenUntil));
            if(at>end || !(warning.Shape=="single" ? enemy.AttackTargetId==patient.Id : InTelegraph(ExpectedPosition(patient,at),warning))) continue;
            var damage=enemy.AddleUntil>at?(int)Math.Ceiling(attack.Damage*(attack.DamageKind=="magical"?.9:.95)):attack.Damage;
            if(enemy.ReprisalUntil>at) damage=(int)Math.Ceiling(damage*ReprisalFactor);
            if (catalog.RoleActionsLoaded) damage = RoleActionOutgoing(enemy, attack.DamageKind, damage, at);
            AddDamage(at,1,damage,attack.DamageKind);
        }
        foreach(var poison in patient.Poisons.Values)
            for(var at=poison.NextTickAt;at<=Math.Min(end,poison.ExpiresAt);at+=Math.Max(1,Seconds(poison.Definition.TickSeconds)))
                AddDamage(at,-1,poison.Definition.DamagePerTick);
        foreach(var area in areas.Values)
        {
            if(area.Definition.DamagePerTick<=0) continue;
            for(var at=area.NextTickAt;at<=Math.Min(end,area.ExpiresAt);at+=Math.Max(1,Seconds(area.Definition.TickSeconds)))
                if(ExpectedPosition(patient,at).Distance(area.Origin)<=area.Definition.Radius)
                    AddDamage(at,1,area.Definition.DamagePerTick);
        }
        events.Sort((a,b)=>a.At!=b.At?a.At.CompareTo(b.At):a.Order.CompareTo(b.Order));
        return events;

        void AddDamage(long at,int order,int amount,string? kind=null)
        {
            amount=MitigatedDamage(patient,amount,at,kind);
            if(amount>0) events.Add(new(Math.Max(at,Tick),order,-amount));
        }
    }

    private Outcome ProjectHealth(ActorState patient,List<HealthEvent> events,long landing=long.MaxValue,int amount=0)
    {
        var hp=patient.Health;
        var shield=patient.Barrier;
        foreach(var e in events)
        {
            // Spell completions precede enemy telegraphs on the same simulation tick.
            if(amount>0 && (landing<e.At || landing==e.At && e.Order>0))
            {hp=Math.Min(patient.MaxHealth,hp+amount);amount=0;}
            if(e.Amount<0)
            {
                if(e.At>=patient.BarrierUntil) shield=0;
                var blocked=Math.Min(shield,-e.Amount);
                shield-=blocked;
                hp+=e.Amount+blocked;
                if(hp<=0 && HealthFloor(patient,e.At) is var floor and >0) hp=Math.Max(hp,floor);
                if(hp<=0) return new(0,e.At,1-hp);
            }
            else hp=Math.Min(patient.MaxHealth,hp+e.Amount);
        }
        return new(Math.Min(patient.MaxHealth,hp+amount),null);
    }

    private bool PlanHealing(ActorState caster,BuildDefinition build)
    {
        // oGCD heals (data: ogcd) are spent by strategy rules, not by the GCD forecast.
        var spells=Acquired(caster).Where(Gameplay.IsHeal).Where(a=>!Gameplay.Flag(a,"ogcd") && GaugeRestriction(caster,a) is null)
            .Where(a=>caster.Cooldowns.GetValueOrDefault(a.Id)<=Tick).Select(a=>(Spell:a,Cost:ManaCost(caster,a).Cost,
                Duration:caster.InstantCharges>0 && !InstantReservedForRaise(caster)?0:CastDuration(caster,a))).Where(s=>s.Cost<=caster.Mana).ToArray();
        if(spells.Length==0) return false;
        var cadence=(long)Math.Ceiling(150*(caster.HasteUntil>Tick?caster.HasteMultiplier:1));
        var end=Tick+cadence+spells.Min(s=>s.Duration);
        var options=new List<HealOption>();
        var hold=false;
        foreach(var patient in actors.Values.Where(p=>p.Health>0))
        {
            var upcoming=UpcomingHealthEvents(patient,end);
            var baseline=ProjectHealth(patient,upcoming);
            double risk=(double)baseline.Health/patient.MaxHealth;
            if(risk>=build.HealBelowHealthFraction) continue;
            foreach(var spell in spells)
            {
                var lands=Tick+spell.Duration;
                if(!CanReachSpellTarget(caster,spell.Spell,patient.Position) || !CanFinishHeal(caster,spell.Spell,patient,lands)) continue;
                int amount=ScaledHeal(patient,HealingAmount(caster,spell.Spell));
                var healed=ProjectHealth(patient,upcoming,lands,amount);
                var buysTime=baseline.DeathAt.HasValue && healed.DeathAt.HasValue &&
                    (healed.DeathAt>baseline.DeathAt || healed.DeathAt==baseline.DeathAt && healed.Deficit<baseline.Deficit);
                if(healed.Health>baseline.Health || buysTime)
                {
                    options.Add(new(patient,spell.Spell,lands,spell.Cost,baseline,healed,risk,
                        healed.Health>=patient.MaxHealth*build.HealBelowHealthFraction));
                    continue;
                }
                // A full-health target cannot bank a heal. Briefly delay a filler
                // only if landing just after the telegraphed hit would actually help.
                var hit=upcoming.FirstOrDefault(e=>e.Amount<0 && e.At>=lands && e.At<=lands+TicksPerSecond/2);
                if(hit.Amount<0 && ProjectHealth(patient,upcoming,hit.At+1,amount).Health>baseline.Health) hold=true;
            }
        }
        var ranked=options.OrderByDescending(o=>o.Without.DeathAt.HasValue)
            .ThenBy(o=>o.With.DeathAt.HasValue)
            .ThenBy(o=>o.Without.DeathAt??long.MaxValue).ThenBy(o=>o.Risk)
            .ThenByDescending(o=>o.Stable).ThenByDescending(o=>o.Stable?0:o.With.Health)
            .ThenByDescending(o=>o.With.DeathAt??long.MaxValue).ThenBy(o=>o.With.Deficit)
            .ThenBy(o=>o.Cost).ThenBy(o=>o.Lands).ThenBy(o=>o.Patient.Id,StringComparer.Ordinal);
        foreach(var option in ranked)
            if(BeginAbility(caster,option.Spell,option.Patient.Id,null,false).Accepted) return true;
        return hold;
    }
}
