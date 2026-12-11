using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Reimagined.Domain;

public sealed class World
{
    private WorldState state;
    private readonly IWorldGeometry geometry;
    private static readonly JsonSerializerOptions Json = new() { WriteIndented = false };

    public World(WorldMode mode, IWorldGeometry? geometry = null)
    {
        state = new WorldState { Mode = mode };
        this.geometry = geometry ?? new OpenGeometry();
    }

    public long Tick => state.Tick;
    public WorldMode Mode => state.Mode;
    public IReadOnlyList<RuleEvent> Events => state.Events.AsReadOnly();
    public IReadOnlyList<FieldView> Fields => state.Fields.Values.ToArray();

    public void AddActor(ActorSeed seed)
    {
        if (string.IsNullOrWhiteSpace(seed.Id) || string.IsNullOrWhiteSpace(seed.Owner) ||
            seed.Id.Length > 100 || seed.Owner.Length > 100 || !seed.Position.WithinBounds ||
            !geometry.CanStand(seed.Position) || !Enum.IsDefined(seed.Job) ||
            seed.Health is < 0 or > 100 || seed.Mana is < 0 or > 100 || seed.Stamina is < 0 or > 100)
            throw new ArgumentException("Invalid authoritative actor seed.");
        state.Actors.Add(seed.Id, new ActorState
        {
            Id = seed.Id, Owner = seed.Owner, Team = seed.Team, Job = seed.Job, Position = seed.Position,
            Facing = seed.Facing == default ? new Point(1, 0) : seed.Facing,
            Health = seed.Health, Mana = seed.Mana, Stamina = seed.Stamina, AutoPilot = seed.AutoPilot
        });
    }

    // Session identity is supplied by the trusted host, never by a client's command payload.
    public void AddSession(string sessionId, string owner, string controlledActor)
    {
        if (string.IsNullOrWhiteSpace(sessionId) || sessionId == "$ai" || sessionId.Length > 100 ||
            !state.Actors.TryGetValue(controlledActor, out var actor) || actor.Owner != owner ||
            state.Sessions.Values.Any(session => session.ControlledActor == controlledActor))
            throw new ArgumentException("Invalid session ownership.");
        state.Sessions.Add(sessionId, new SessionState { Owner = owner, ControlledActor = controlledActor });
        actor.AutoPilot = false;
    }

    public ActorView GetActor(string id)
    {
        var actor = state.Actors[id];
        return new(actor.Id, actor.Team, actor.Job, actor.Position, actor.Health, actor.Mana,
            actor.ReservedMana, actor.Stamina, actor.ReservedStamina, actor.Guarding,
            actor.GuardBrokenUntil, actor.Airborne, actor.AirBudget, actor.Heat, actor.Armor,
            actor.Stagger, actor.CounterTarget, actor.CounterUntil, actor.Pending?.Ability,
            AnchorUse(actor.Id), actor.AutoPilot);
    }

    public CommandResult Submit(string sessionId, Command command)
    {
        if (sessionId == "$ai") return new(false, "reserved_session");
        return SubmitCore(sessionId, command, false);
    }

    private CommandResult SubmitCore(string sessionId, Command command, bool trustedAi)
    {
        if (string.IsNullOrWhiteSpace(command.Id) || command.Id.Length > 160 ||
            string.IsNullOrWhiteSpace(command.ActorId) || command.Ability.Length > 100)
            return new(false, "invalid_command");
        if (!state.Actors.TryGetValue(command.ActorId, out var actor)) return new(false, "unknown_actor");
        SessionState? session = null;
        if (sessionId == "$ai" && trustedAi)
        {
            if (!actor.AutoPilot || state.Sessions.Values.Any(s => s.ControlledActor == actor.Id))
                return new(false, "actor_not_ai_controlled");
        }
        else if (!state.Sessions.TryGetValue(sessionId, out session) || session.Owner != actor.Owner)
            return new(false, "ownership_denied");

        string key = sessionId.Length + ":" + sessionId + command.Id;
        string payload = JsonSerializer.Serialize(command, Json);
        if (state.Receipts.TryGetValue(key, out var receipt))
            return receipt.Payload == payload ? receipt.Result : new(false, "command_id_conflict");
        if (session is not null && session.ControlledActor != actor.Id) return new(false, "ownership_denied");
        string actionId = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(key)));
        var result = Accept(actor, session, command, actionId);
        state.Receipts.Add(key, new CommandReceipt { Payload = payload, Result = result });
        return result;
    }

    private CommandResult Accept(ActorState actor, SessionState? session, Command command, string actionId)
    {
        if (command.Ability == "session.switch")
        {
            if (Mode != WorldMode.Offline || session is null) return new(false, "switch_requires_offline_session");
            if (command.TargetId is null || !state.Actors.TryGetValue(command.TargetId, out var next) ||
                next.Owner != session.Owner || next.Team != actor.Team || next.Health == 0 ||
                state.Sessions.Values.Any(s => s != session && s.ControlledActor == next.Id))
                return new(false, "invalid_switch_target");
            actor.AutoPilot = true;
            next.AutoPilot = false;
            session.ControlledActor = next.Id;
            Emit("control_changed", next.Id, actor.Id, actionId);
            return new(true, "switched", actionId);
        }
        if (command.Ability == "action.cancel")
        {
            if (actor.Pending is null) return new(false, "no_action");
            Cancel(actor, "manual_cancel");
            return new(true, "cancelled", actionId);
        }
        if (actor.Health == 0) return new(false, "actor_downed");
        if (command.Ability == "actor.face")
        {
            if (command.Destination is not Point point || !point.WithinBounds || point == actor.Position)
                return new(false, "invalid_facing");
            actor.Facing = new Point(point.X - actor.Position.X, point.Z - actor.Position.Z);
            return new(true, "facing_changed", actionId);
        }
        if (command.Ability is "pld.guard_start" or "pld.guard_end")
        {
            if (actor.Job != Job.Paladin) return new(false, "wrong_job");
            if (command.Ability == "pld.guard_end")
            {
                actor.Guarding = false;
                return new(true, "guard_ended", actionId);
            }
            if (actor.Pending is not null || Tick < actor.GuardBrokenUntil || actor.Stamina == 0)
                return new(false, "guard_unavailable");
            if (!actor.Guarding) actor.GuardStarted = Tick;
            actor.Guarding = true;
            return new(true, "guard_started", actionId);
        }
        if (!Abilities.All.TryGetValue(command.Ability, out var ability)) return new(false, "unknown_ability");
        if (ability.Job != actor.Job) return new(false, "wrong_job");
        if (actor.Pending is not null) return new(false, "actor_busy");
        if (actor.Mana - actor.ReservedMana < ability.Mana || actor.Stamina - actor.ReservedStamina < ability.Stamina)
            return new(false, "insufficient_resource");
        Point destination = command.Destination ?? actor.Position;
        if (command.TargetId is not null && state.Actors.TryGetValue(command.TargetId, out var target))
            destination = command.Destination ?? target.Position;
        var pending = new PendingAction
        {
            Id = actionId, Ability = command.Ability, TargetId = command.TargetId,
            Destination = destination, Started = Tick
        };
        string? failure = ValidateAction(actor, pending, ability);
        if (failure is not null) return new(false, failure);
        actor.Guarding = false;
        actor.ReservedMana += ability.Mana;
        actor.ReservedStamina += ability.Stamina;
        actor.Pending = pending;
        if (pending.Ability == "pld.counter") actor.CounterTarget = null;
        if (pending.Ability == "whm.rescue")
            state.RescueReservations.Add(pending.TargetId!, new Reservation { ActionId = actionId, ExpiresAt = Tick + ability.Impact + 1 });
        Emit("action_started", actor.Id, pending.TargetId, pending.Ability);
        ProcessAction(actor);
        return new(true, "accepted", actionId);
    }

    private string? ValidateAction(ActorState actor, PendingAction action, Ability ability)
    {
        ActorState? target = null;
        if (action.TargetId is not null && !state.Actors.TryGetValue(action.TargetId, out target)) return "unknown_target";
        bool hostile = action.Ability is "pld.counter" or "blm.ice" or "blm.thunder";
        bool friendly = action.Ability is "pld.intercept" or "whm.heal" or "whm.rescue";
        if (hostile && (target is null || target.Team == actor.Team || target.Health == 0)) return "invalid_hostile_target";
        if (friendly && (target is null || target.Team != actor.Team)) return "invalid_friendly_target";
        if (action.Ability == "whm.rescue")
        {
            if (target!.Health != 0) return "target_not_downed";
            if (state.RescueReservations.TryGetValue(target.Id, out var held) && held.ActionId != action.Id)
                return "target_reserved";
        }
        else if (friendly && target!.Health == 0) return "target_downed";
        if (ability.Range > 0)
        {
            Point point = target?.Position ?? action.Destination;
            if (!point.WithinBounds || !actor.Position.InRange(point, ability.Range)) return "out_of_range";
            if (!geometry.HasLineOfSight(actor.Position, point)) return "line_of_sight_blocked";
        }
        if (action.Ability == "pld.intercept" && !geometry.HasPath(actor.Position, target!.Position)) return "path_blocked";
        if (action.Ability == "pld.counter" && !action.Committed && actor.Pending?.Id != action.Id &&
            (actor.CounterTarget != action.TargetId || Tick >= actor.CounterUntil)) return "counter_opportunity_missing";
        if (action.Ability == "drg.jump" && actor.Airborne) return "already_airborne";
        if (action.Ability is "drg.air_shift" or "drg.dive")
        {
            if (!actor.Airborne) return "requires_airborne";
            if (action.Ability == "drg.air_shift" && actor.AirBudget < 1) return "air_budget_exhausted";
            if (!geometry.CanStand(action.Destination)) return "invalid_landing";
        }
        if (action.Ability == "blm.fire" && !action.Committed && actor.Heat >= 75) return "element_unstable";
        if (action.Ability == "whm.protect" && AnchorUse(actor.Id, action.Id) >= 2) return "anchor_limit";
        if (action.Ability is "blm.fire" or "whm.protect" && !geometry.CanStand(action.Destination)) return "invalid_field_position";
        return null;
    }

    public void Advance(int ticks, bool runAi = false)
    {
        if (ticks is < 0 or > 1_000_000) throw new ArgumentOutOfRangeException(nameof(ticks));
        for (int i = 0; i < ticks; i++)
        {
            state.Tick++;
            foreach (var id in state.Fields.Values.Where(f => Tick >= f.ExpiresAt).Select(f => f.Id).ToArray())
                state.Fields.Remove(id);
            foreach (var id in state.RescueReservations.Where(pair => Tick >= pair.Value.ExpiresAt).Select(pair => pair.Key).ToArray())
                state.RescueReservations.Remove(id);
            foreach (var actor in state.Actors.Values)
            {
                if (Tick >= actor.CounterUntil) actor.CounterTarget = null;
                if (Tick >= actor.InterceptUntil) actor.ProtectedTarget = null;
                if (actor.Airborne && Tick >= actor.AirUntil) Land(actor);
                if (!actor.Airborne && ++actor.GroundTicks >= 60) actor.AirBudget = 2;
                if (actor.Health > 0 && !actor.Guarding && Tick - actor.LastDamageAt >= 60)
                {
                    if (++actor.StaminaRecoveryTicks >= 10)
                    {
                        actor.Stamina = Math.Min(100, actor.Stamina + 1);
                        actor.StaminaRecoveryTicks = 0;
                    }
                }
                else actor.StaminaRecoveryTicks = 0;
                ProcessAction(actor);
            }
            if (runAi) RunAi();
        }
    }

    private void ProcessAction(ActorState actor)
    {
        var action = actor.Pending;
        if (action is null) return;
        var ability = Abilities.All[action.Ability];
        long age = Tick - action.Started;
        if (actor.Health == 0)
        {
            Cancel(actor, "actor_downed");
            return;
        }
        if (!action.Committed && age >= ability.Commit)
        {
            string? failure = ValidateAction(actor, action, ability);
            if (failure is not null)
            {
                Cancel(actor, failure);
                return;
            }
            actor.ReservedMana -= ability.Mana;
            actor.ReservedStamina -= ability.Stamina;
            actor.Mana -= ability.Mana;
            actor.Stamina -= ability.Stamina;
            action.Committed = true;
            if (action.Ability == "blm.fire") actor.Heat = Math.Min(100, actor.Heat + 25);
            Emit("action_committed", actor.Id, action.TargetId, action.Ability);
        }
        if (action.Committed && !action.Impacted && age >= ability.Impact)
        {
            action.Impacted = true;
            string? failure = ValidateAction(actor, action, ability);
            if (failure is null) Impact(actor, action);
            else Emit("impact_failed", actor.Id, action.TargetId, failure);
            ReleaseRescue(action);
        }
        if (age >= ability.Recovery && actor.Pending?.Id == action.Id)
        {
            actor.Pending = null;
            ReleaseRescue(action);
        }
    }

    private void Impact(ActorState actor, PendingAction action)
    {
        ActorState? target = action.TargetId is null ? null : state.Actors[action.TargetId];
        switch (action.Ability)
        {
            case "pld.counter":
                if (ApplyAttack(new(action.Id, 0, actor.Id, target!.Id, 10)).Applied) target.Stagger += 15;
                break;
            case "pld.intercept":
                actor.ProtectedTarget = target!.Id;
                actor.InterceptUntil = Tick + 120;
                break;
            case "drg.jump":
                actor.Airborne = true;
                actor.GroundTicks = 0;
                actor.AirUntil = Tick + 90;
                break;
            case "drg.air_shift":
                actor.AirBudget--;
                actor.Position = action.Destination;
                break;
            case "drg.dive":
                actor.Position = action.Destination;
                Land(actor);
                foreach (var foe in state.Actors.Values.Where(a => a.Team != actor.Team && a.Position.InRange(actor.Position, 2000)).ToArray())
                    if (ApplyAttack(new(action.Id, 0, actor.Id, foe.Id, 18, AttackKind.Heavy)).Applied) foe.Stagger += 10;
                break;
            case "blm.fire":
                AddField(action.Id, actor, FieldKind.Fire, action.Destination, 2000, 240);
                break;
            case "blm.stabilize":
                actor.Mana = Math.Min(100, actor.Mana + 20);
                actor.Heat = Math.Max(0, actor.Heat - 25);
                break;
            case "blm.ice":
                if (ApplyAttack(new(action.Id, 0, actor.Id, target!.Id, 8)).Applied) target.BrittleUntil = Tick + 240;
                break;
            case "blm.thunder":
                Thunder(actor, action, target!);
                break;
            case "whm.heal":
                target!.Health = Math.Min(100, target.Health + 25);
                Emit("healed", actor.Id, target.Id, "25");
                break;
            case "whm.protect":
                AddField(action.Id, actor, FieldKind.Protection, action.Destination, 3000, 300);
                break;
            case "whm.rescue":
                target!.Health = 25;
                Emit("rescued", actor.Id, target.Id, "25");
                break;
        }
        Emit("action_impact", actor.Id, action.TargetId, action.Ability);
    }

    private void Thunder(ActorState actor, PendingAction action, ActorState target)
    {
        ApplyAttack(new(action.Id, 0, actor.Id, target.Id, 12));
        var water = state.Fields.Values.Where(f => f.Kind == FieldKind.Water).ToArray();
        var connected = water.Where(f => f.Position.InRange(target.Position, f.Radius)).ToList();
        for (int i = 0; i < connected.Count; i++)
            foreach (var candidate in water)
                if (!connected.Contains(candidate) && candidate.Position.InRange(connected[i].Position, candidate.Radius + connected[i].Radius))
                    connected.Add(candidate);
        foreach (var foe in state.Actors.Values.Where(a => a.Team != actor.Team && a.Id != target.Id &&
                     connected.Any(f => f.Position.InRange(a.Position, f.Radius))))
            ApplyAttack(new(action.Id, 0, actor.Id, foe.Id, 8));
    }

    private void Cancel(ActorState actor, string reason)
    {
        var action = actor.Pending;
        if (action is null) return;
        var ability = Abilities.All[action.Ability];
        if (!action.Committed)
        {
            actor.ReservedMana -= ability.Mana;
            actor.ReservedStamina -= ability.Stamina;
        }
        ReleaseRescue(action);
        actor.Pending = null;
        Emit("action_cancelled", actor.Id, action.TargetId, reason);
    }

    private void ReleaseRescue(PendingAction action)
    {
        if (action.Ability == "whm.rescue" && action.TargetId is not null &&
            state.RescueReservations.TryGetValue(action.TargetId, out var held) && held.ActionId == action.Id)
            state.RescueReservations.Remove(action.TargetId);
    }

    private int AnchorUse(string actorId, string? excludeAction = null) =>
        state.Fields.Values.Count(f => f.OwnerId == actorId && f.Kind == FieldKind.Protection) +
        state.Actors.Values.Count(a => a.Id == actorId && a.Pending is { Ability: "whm.protect", Impacted: false } pending && pending.Id != excludeAction);

    private void AddField(string id, ActorState owner, FieldKind kind, Point position, int radius, int duration) =>
        state.Fields.Add(id, new(id, owner.Id, owner.Team, kind, position, radius, Tick + duration));

    // Authority-only environment hook used by world events, content rules and replay fixtures.
    public void AddWater(string id, Point position, int radius, int duration)
    {
        if (string.IsNullOrWhiteSpace(id) || !position.WithinBounds || radius is <= 0 or > 100_000 || duration is <= 0 or > 1_000_000)
            throw new ArgumentException("Invalid authoritative water field.");
        state.Fields.Add(id, new(id, "$world", -1, FieldKind.Water, position, radius, Tick + duration));
    }

    private void Land(ActorState actor)
    {
        actor.Airborne = false;
        actor.AirUntil = 0;
        actor.GroundTicks = 0;
    }

    public AttackResult ApplyAttack(Attack attack)
    {
        if (string.IsNullOrWhiteSpace(attack.InstanceId) || attack.EventIndex < 0 || attack.Damage is < 0 or > 100_000 ||
            !state.Actors.TryGetValue(attack.SourceId, out var source) ||
            !state.Actors.TryGetValue(attack.TargetId, out var target) || source.Team == target.Team)
            return new(false, "invalid_authoritative_attack");
        string key = JsonSerializer.Serialize(new object[] { attack.InstanceId, attack.EventIndex, attack.TargetId }, Json);
        if (!state.AppliedHits.Add(key)) return new(false, "duplicate_hit");
        if (target.Health == 0) return new(false, "target_downed");
        if (target.Airborne && attack.Kind == AttackKind.Ground) return new(false, "evaded_airborne");
        int damage = attack.Damage;
        bool blocked = false;
        if (attack.Blockable && target.Guarding && Tick >= target.GuardBrokenUntil && Faces(target, source.Position))
        {
            int cost = 10 + damage * 4 / 10;
            if (target.Stamina - target.ReservedStamina >= cost)
            {
                target.Stamina -= cost;
                damage = damage * 4 / 10;
                blocked = true;
                if (Tick - target.GuardStarted < 12)
                {
                    target.CounterTarget = source.Id;
                    target.CounterUntil = Tick + 180;
                }
            }
            else
            {
                target.Stamina = target.ReservedStamina;
                target.Guarding = false;
                target.GuardBrokenUntil = Tick + 60;
                target.CounterTarget = null;
            }
        }
        var interceptor = state.Actors.Values.FirstOrDefault(a => a.Id != target.Id && a.Health > 0 &&
            a.Team == target.Team && a.ProtectedTarget == target.Id && Tick < a.InterceptUntil &&
            a.Position.InRange(target.Position, 5000) && Faces(a, source.Position) && geometry.HasPath(a.Position, target.Position));
        if (interceptor is not null)
        {
            int shared = damage / 2;
            damage -= shared;
            interceptor.Health = Math.Max(0, interceptor.Health - shared);
            interceptor.LastDamageAt = Tick;
            if (interceptor.Health == 0) Down(interceptor);
            Emit("intercepted", interceptor.Id, target.Id, shared.ToString());
        }
        if (state.Fields.Values.Any(f => f.Kind == FieldKind.Protection && f.Team == target.Team && f.Position.InRange(target.Position, f.Radius)))
            damage = damage * 7 / 10;
        if (attack.Kind == AttackKind.Heavy && Tick < target.BrittleUntil)
        {
            target.BrittleUntil = 0;
            target.Armor = Math.Max(0, target.Armor - 20);
            target.Stagger += 10;
        }
        target.Health = Math.Max(0, target.Health - damage);
        target.LastDamageAt = Tick;
        if (target.Health == 0) Down(target);
        else if (attack.Interrupts) Cancel(target, "interrupted_by_hit");
        Emit("damage", source.Id, target.Id, damage.ToString());
        return new(true, "hit", damage, blocked);
    }

    private static bool Faces(ActorState actor, Point source)
    {
        long dx = source.X - (long)actor.Position.X;
        long dz = source.Z - (long)actor.Position.Z;
        Int128 dot = (Int128)dx * actor.Facing.X + (Int128)dz * actor.Facing.Z;
        Int128 norm = (Int128)actor.Facing.X * actor.Facing.X + (Int128)actor.Facing.Z * actor.Facing.Z;
        return dot >= 0 && 4 * dot * dot >= norm * ((Int128)dx * dx + (Int128)dz * dz);
    }

    private void Down(ActorState actor)
    {
        actor.Guarding = false;
        actor.CounterTarget = null;
        actor.ProtectedTarget = null;
        if (actor.Airborne) Land(actor);
        Cancel(actor, "actor_downed");
    }

    public void RunAi()
    {
        foreach (var actor in state.Actors.Values.Where(a => a.AutoPilot && a.Health > 0 && a.Pending is null).ToArray())
        {
            Command? command = null;
            string id = "ai-" + Tick + "-" + actor.Id;
            if (actor.Job == Job.Paladin)
            {
                if (actor.CounterTarget is string enemy && state.Actors[enemy].Health > 0 &&
                    actor.Position.InRange(state.Actors[enemy].Position, 3000))
                    command = new(id, actor.Id, "pld.counter", enemy);
                else if (!actor.Guarding && state.Actors.Values.Any(a => a.Team != actor.Team && a.Health > 0 && actor.Position.InRange(a.Position, 3000)))
                    command = new(id, actor.Id, "pld.guard_start");
            }
            if (actor.Job == Job.WhiteMage)
            {
                var downed = state.Actors.Values.FirstOrDefault(a => a.Team == actor.Team && a.Health == 0 &&
                    actor.Position.InRange(a.Position, 6000) && !state.RescueReservations.ContainsKey(a.Id));
                var hurt = state.Actors.Values.Where(a => a.Team == actor.Team && a.Health is > 0 and <= 60 &&
                    actor.Position.InRange(a.Position, 8000)).OrderBy(a => a.Health).ThenBy(a => a.Id, StringComparer.Ordinal).FirstOrDefault();
                if (downed is not null && actor.Mana >= 35) command = new(id, actor.Id, "whm.rescue", downed.Id);
                else if (hurt is not null && actor.Mana >= 20) command = new(id, actor.Id, "whm.heal", hurt.Id);
            }
            if (command is not null) SubmitCore("$ai", command, true);
        }
    }

    private void Emit(string kind, string actor, string? target, string detail) =>
        state.Events.Add(new(Tick, kind, actor, target, detail));

    public string Snapshot() => JsonSerializer.Serialize(state, Json);

    public void SaveCheckpoint(string path)
    {
        string fullPath = Path.GetFullPath(path);
        Directory.CreateDirectory(Path.GetDirectoryName(fullPath)!);
        string temporary = fullPath + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            byte[] bytes = Encoding.UTF8.GetBytes(Snapshot());
            using (var file = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                file.Write(bytes);
                file.Flush(flushToDisk: true);
            }
            File.Move(temporary, fullPath, overwrite: true);
        }
        finally
        {
            if (File.Exists(temporary)) File.Delete(temporary);
        }
    }

    public static World LoadCheckpoint(string path, IWorldGeometry? geometry = null) =>
        Restore(File.ReadAllText(path, Encoding.UTF8), geometry);

    public static World Restore(string snapshot, IWorldGeometry? geometry = null)
    {
        var restored = JsonSerializer.Deserialize<WorldState>(snapshot, Json) ?? throw new InvalidDataException("Empty snapshot.");
        if (restored.Version != 1 || !Enum.IsDefined(restored.Mode) || restored.Tick < 0)
            throw new InvalidDataException("Unsupported world snapshot.");
        var world = new World(restored.Mode, geometry) { state = restored };
        restored.Actors = new(restored.Actors, StringComparer.Ordinal);
        restored.Sessions = new(restored.Sessions, StringComparer.Ordinal);
        restored.Receipts = new(restored.Receipts, StringComparer.Ordinal);
        restored.Fields = new(restored.Fields, StringComparer.Ordinal);
        restored.RescueReservations = new(restored.RescueReservations, StringComparer.Ordinal);
        restored.AppliedHits = new(restored.AppliedHits, StringComparer.Ordinal);
        foreach (var (id, actor) in restored.Actors)
        {
            if (id != actor.Id || !actor.Position.WithinBounds || actor.Health is < 0 or > 100 ||
                actor.Mana is < 0 or > 100 || actor.Stamina is < 0 or > 100 || actor.ReservedMana < 0 || actor.ReservedMana > actor.Mana ||
                actor.ReservedStamina < 0 || actor.ReservedStamina > actor.Stamina ||
                !Enum.IsDefined(actor.Job) || actor.Heat is < 0 or > 100 || actor.AirBudget is < 0 or > 2 ||
                actor.Pending is not null && (!Abilities.All.ContainsKey(actor.Pending.Ability) || actor.Pending.Started > restored.Tick))
                throw new InvalidDataException("Invalid actor in snapshot.");
            var pending = actor.Pending;
            int reservedMana = pending is { Committed: false } ? Abilities.All[pending.Ability].Mana : 0;
            int reservedStamina = pending is { Committed: false } ? Abilities.All[pending.Ability].Stamina : 0;
            if (actor.ReservedMana != reservedMana || actor.ReservedStamina != reservedStamina)
                throw new InvalidDataException("Invalid resource reservation in snapshot.");
            if (actor.CounterTarget is not null && !restored.Actors.ContainsKey(actor.CounterTarget))
                throw new InvalidDataException("Invalid counter target in snapshot.");
            if (pending?.TargetId is not null && !restored.Actors.ContainsKey(pending.TargetId))
                throw new InvalidDataException("Invalid action target in snapshot.");
        }
        var controlled = new HashSet<string>(StringComparer.Ordinal);
        foreach (var session in restored.Sessions.Values)
            if (!restored.Actors.TryGetValue(session.ControlledActor, out var actor) || actor.Owner != session.Owner ||
                actor.AutoPilot || !controlled.Add(actor.Id))
                throw new InvalidDataException("Invalid session in snapshot.");
        foreach (var (targetId, reservation) in restored.RescueReservations)
            if (!restored.Actors.ContainsKey(targetId) || reservation.ExpiresAt <= restored.Tick ||
                !restored.Actors.Values.Any(a => a.Pending is { Ability: "whm.rescue" } pending &&
                    pending.Id == reservation.ActionId && pending.TargetId == targetId))
                throw new InvalidDataException("Invalid rescue reservation in snapshot.");
        foreach (var field in restored.Fields.Values)
            if (!field.Position.WithinBounds || field.Radius <= 0 || field.ExpiresAt <= restored.Tick ||
                !Enum.IsDefined(field.Kind) || field.Kind != FieldKind.Water && !restored.Actors.ContainsKey(field.OwnerId))
                throw new InvalidDataException("Invalid field in snapshot.");
        return world;
    }
}
