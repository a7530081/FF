namespace Reimagined.Combat;

// Formation steering owns SetMoveInput and turns AutoPilot off. Let the field
// controller explicitly request a short evasive step, without piloting the player.
public sealed partial class CombatWorld
{
    // Use the same navigation cache and short wall/ledge probe as the pursuit
    // controller. Formation updates do not own the player's movement input.
    public void MoveToFormation(string id, CombatPoint slot)
    {
        var actor = RequireActor(id);
        if (!slot.IsFinite) throw new ArgumentException("Invalid formation slot.");
        if (actor.Position.Distance(slot) <= .6 || actor.Health <= 0 || Incapacitated(actor) || IsBound(actor))
        {
            SetMoveInput(id,0,0);
            return;
        }
        var direction = SteerDirection(actor.Nav, id, actor.Position, slot);
        SetMoveInput(id,direction.X,direction.Z,noDrop:true);
    }

    public bool TryAvoidGround(string id, CombatPoint formation)
    {
        if (!actors.TryGetValue(id, out var actor) || actor.Health <= 0 || Incapacitated(actor) || IsBound(actor)) return false;
        var at = actor.Position;
        var destination = formation;
        bool unsafeHere = false, unsafeThere = false;
        long end = long.MaxValue, poolEnd = Tick;
        double minimumExit = 0;
        CombatPoint direction = default;
        foreach (var foe in enemies.Values)
        {
            if (!Warns(foe)) continue;
            var w = foe.Telegraph!;
            unsafeThere |= InTelegraph(destination,w);
            if (!InTelegraph(at,w)) continue;
            // Every direction is still unsafe up to this distance. A shelter
            // inside the disk invalidates that bound, as do non-circular shapes.
            if (w.Shape=="circle" && w.Cover is not { Count: >0 })
                minimumExit=Math.Max(minimumExit,w.Radius-at.Distance(w.Origin));
            if (w.ResolvesAt >= end) continue;
            unsafeHere = true;
            end = w.ResolvesAt;
            var radial = Direction(w.Origin,at);
            direction = w.Shape switch
            {
                "donut" when at.Distance(w.Origin)-w.InnerRadius < w.Radius-at.Distance(w.Origin) => new(-radial.X,-radial.Z),
                "cone" or "line" => new(-w.Direction.Z,w.Direction.X),
                _ => radial
            };
        }
        foreach (var area in areas.Values)
        {
            if (!Hurts(area)) continue;
            unsafeThere |= destination.Distance(area.Origin) <= area.Definition.Radius;
            double gap=area.Definition.Radius-at.Distance(area.Origin);
            if (gap<0) continue;
            minimumExit=Math.Max(minimumExit,gap);
            poolEnd=Math.Max(poolEnd,area.ExpiresAt);
            if (unsafeHere) continue;
            unsafeHere=true;
            direction=Direction(area.Origin,at);
        }
        if (!unsafeHere)
        {
            if (!unsafeThere)
            {
                if (!CrossesPool(destination)) return false;
                // Both ends are clear, but walking directly to the slot would cross
                // a pool. Choose the smallest clear heading, trying both sides.
                // Stay still during a cast or if the terrain blocks both routes.
                if (actor.Cast is null && Detour()) return true;
            }
            SetMoveInput(id,0,0);
            return true;
        }

        // Prefer shelter over leaving the entire attack footprint. Use the same
        // visibility/height test as damage resolution, including overlapping casts.
        if (SeekCover()) return true;

        // Search for the nearest reachable escape, not a fixed left turn into
        // a wall. Every step still goes through the normal terrain/drop checks.
        double perTick=OnFootSpeed*MovementMultiplier(actor)/TicksPerSecond;
        double available=((end==long.MaxValue ? poolEnd : end)-Tick)*perTick;
        if (available<=minimumExit) return false;
        // Keep half-metre resolution near the first possible exit. For long
        // durations, widen later rings and always sample the exact limit.
        double reach=Math.Floor(minimumExit*2)*.5;
        for (int ring=0; reach<available && ring<64; ring++)
        {
            double increment=ring<32 ? .5 : Math.Max(.5,(available-reach)/(64-ring));
            reach=ring==63 ? available : Math.Min(available,reach+increment);
            for (int i=0; i<16; i++)
            {
                int offset=(i+1)/2*(i%2==0?-1:1);
                double angle=offset*Math.PI/8;
                var (sin,cos)=Math.SinCos(angle);
                double x=direction.X*cos-direction.Z*sin, z=direction.X*sin+direction.Z*cos;
                var to = new CombatPoint(at.X+x*reach, at.Z+z*reach, at.Y);
                if (!Safe(to) || !geometry.CanStand(to) || !geometry.HasLineOfSight(at,to)) continue;
                double first=Math.Min(reach,perTick);
                if (!TryStep(at,x*first,z*first,out var next,out var drop) ||
                    (drop && at.Y-next.Y>NoDropFall) || next.Distance(to)>=at.Distance(to)) continue;
                SetMoveInput(id,x,z,noDrop:true);
                return true;
            }
        }
        return false;

        bool SeekCover()
        {
            double stride=OnFootSpeed*MovementMultiplier(actor)/TicksPerSecond;
            if (stride<=0) return false;
            double best=double.PositiveInfinity;
            CombatPoint heading=default;
            foreach (var source in enemies.Values)
            {
                if (!Warns(source) || source.Telegraph is not { Cover.Count: >0 } warning ||
                    !InTelegraph(at,warning)) continue;
                foreach (var cover in warning.Cover)
                {
                    double depth=warning.Origin.Distance(cover.Center);
                    if (depth<=cover.Radius) continue;
                    var axis=Direction(warning.Origin,cover.Center);
                    // The projection can be much closer than the back of a distant pillar.
                    double back=cover.Radius+.15;
                    double along=(at.X-cover.Center.X)*axis.X+(at.Z-cover.Center.Z)*axis.Z;
                    for (int i=0;i<2;i++)
                    {
                        if (i==1 && along<=back) break;
                        double d=i==0 ? Math.Max(back,along) : back;
                        var to=Grounded(new CombatPoint(cover.Center.X+d*axis.X,cover.Center.Z+d*axis.Z,at.Y));
                        double gap=at.Distance(to);
                        if (gap<.0001 || gap>=best || gap>(end-Tick)*stride ||
                            warning.Origin.Distance(to)>warning.Radius || !Safe(to) || CrossesPool(to) ||
                            !geometry.CanStand(to) || !geometry.HasLineOfSight(at,to)) continue;
                        var dir=Direction(at,to);
                        double scale=Math.Min(1,gap/stride);
                        if (!TryStep(at,dir.X*stride*scale,dir.Z*stride*scale,out var next,out var drop) ||
                            (drop && at.Y-next.Y>NoDropFall) || next.Distance(to)>=gap || CrossesPool(next)) continue;
                        heading=new CombatPoint(dir.X*scale,dir.Z*scale);
                        best=gap;
                    }
                }
            }
            if (!double.IsFinite(best)) return false;
            SetMoveInput(id,heading.X,heading.Z,noDrop:true);
            return true;
        }

        bool CrossesPool(CombatPoint to)
        {
            double dx=to.X-at.X, dz=to.Z-at.Z, length2=dx*dx+dz*dz;
            if (length2 < 1e-12) return false;
            foreach (var area in areas.Values)
            {
                if (!Hurts(area)) continue;
                double x=area.Origin.X-at.X, z=area.Origin.Z-at.Z;
                double t=Math.Clamp((x*dx+z*dz)/length2,0,1);
                x-=t*dx;
                z-=t*dz;
                if (x*x+z*z<=area.Definition.Radius*area.Definition.Radius) return true;
            }
            return false;
        }

        bool Detour()
        {
            double stride=OnFootSpeed*MovementMultiplier(actor)/TicksPerSecond;
            double distance=at.Distance(destination);
            if (stride<=0 || distance<=.6) return false;
            var forward=Direction(at,destination);
            for (int i=1; i<=24; i++)
            {
                int offset=(i+1)/2*(i%2==0?-1:1);
                var (sin,cos)=Math.SinCos(offset*Math.PI/24);
                double x=forward.X*cos-forward.Z*sin, z=forward.X*sin+forward.Z*cos;
                if (CrossesPool(new CombatPoint(at.X+x*distance,at.Z+z*distance,at.Y))) continue;
                // Check the actual mover result, including wall slides, before steering.
                if (!TryStep(at,x*stride,z*stride,out var next,out var drop) ||
                    (drop && at.Y-next.Y>NoDropFall) || !Safe(next) || CrossesPool(next)) continue;
                SetMoveInput(id,x,z,noDrop:true);
                return true;
            }
            return false;
        }

        bool Warns(EnemyState e) => e.Health>0 && e.Telegraph is { } w && w.ResolvesAt>Tick &&
            e.PendingAttack is { ActionId: >0 } skill && IsGroundHazard(skill);
        bool Hurts(AreaState a) => a.ExpiresAt>=Tick && a.Definition is
            { DamagePerTick: >0 } or { Poison.DamagePerTick: >0 } or { SlowMultiplier: <1 };
        bool Safe(CombatPoint p)
        {
            foreach (var enemy in enemies.Values)
                if (Warns(enemy) && InTelegraph(p,enemy.Telegraph!)) return false;
            foreach (var area in areas.Values)
                if (Hurts(area) && p.Distance(area.Origin)<=area.Definition.Radius) return false;
            return true;
        }
    }
}
