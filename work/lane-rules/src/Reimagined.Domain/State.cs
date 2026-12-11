namespace Reimagined.Domain;

internal sealed class ActorState
{
    public string Id { get; set; } = "";
    public string Owner { get; set; } = "";
    public int Team { get; set; }
    public Job Job { get; set; }
    public Point Position { get; set; }
    public Point Facing { get; set; } = new(1, 0);
    public int Health { get; set; } = 100;
    public int Mana { get; set; } = 100;
    public int ReservedMana { get; set; }
    public int Stamina { get; set; } = 100;
    public int ReservedStamina { get; set; }
    public bool AutoPilot { get; set; }
    public bool Guarding { get; set; }
    public long GuardStarted { get; set; }
    public long GuardBrokenUntil { get; set; }
    public long LastDamageAt { get; set; }
    public int StaminaRecoveryTicks { get; set; }
    public string? CounterTarget { get; set; }
    public long CounterUntil { get; set; }
    public bool Airborne { get; set; }
    public long AirUntil { get; set; }
    public int AirBudget { get; set; } = 2;
    public int GroundTicks { get; set; }
    public int Heat { get; set; }
    public int Armor { get; set; } = 100;
    public int Stagger { get; set; }
    public long BrittleUntil { get; set; }
    public PendingAction? Pending { get; set; }
    public string? ProtectedTarget { get; set; }
    public long InterceptUntil { get; set; }
}

internal sealed class PendingAction
{
    public string Id { get; set; } = "";
    public string Ability { get; set; } = "";
    public string? TargetId { get; set; }
    public Point Destination { get; set; }
    public long Started { get; set; }
    public bool Committed { get; set; }
    public bool Impacted { get; set; }
}

internal sealed class SessionState
{
    public string Owner { get; set; } = "";
    public string ControlledActor { get; set; } = "";
}

internal sealed class Reservation
{
    public string ActionId { get; set; } = "";
    public long ExpiresAt { get; set; }
}

internal sealed class CommandReceipt
{
    public string Payload { get; set; } = "";
    public CommandResult Result { get; set; } = new(false, "uninitialized");
}

internal sealed class WorldState
{
    public int Version { get; set; } = 1;
    public WorldMode Mode { get; set; }
    public long Tick { get; set; }
    public SortedDictionary<string, ActorState> Actors { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, SessionState> Sessions { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, CommandReceipt> Receipts { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, FieldView> Fields { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, Reservation> RescueReservations { get; set; } = new(StringComparer.Ordinal);
    public SortedSet<string> AppliedHits { get; set; } = new(StringComparer.Ordinal);
    public List<RuleEvent> Events { get; set; } = [];
}
