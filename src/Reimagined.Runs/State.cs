namespace Reimagined.Runs;

public sealed record Operation(string Id, string OwnerId, string CharacterId);
public sealed record DungeonDefinition(string Id, int MinimumPermanentLevel, IReadOnlyList<string> RequiredBossIds,
    long ClearCareerExperience = 100, int ActiveSlots = 6, int PassiveSlots = 6);
public sealed record EquipmentDefinition(string Id, string Name, string Slot, int RequiredLevel = 1, int BonusHealth = 0,
    IReadOnlyList<string>? AllowedJobs = null, int WeaponPower = 0, bool Collectible = false,
    IReadOnlyList<string>? OccupiedSlots = null, int SourceItemId = 0,int Defense=0,int PhysicalDefense=0,int MagicalDefense=0)
{
    public bool SupportsJob(string jobId) => AllowedJobs?.Contains(jobId)==true || (AllowedJobs==null && Slot!="weapon");
}
public sealed record EnemyLoot(string ItemId, bool Equipment, int Quantity = 1);
public sealed record FieldQuest(string Id, string Name, string ItemId, string ItemName, int Quantity,
    string RewardEquipmentId, int RequiredLevel = 1);
/// <summary>Field: an open-field visit (no bosses, no settlement record); drafts as Roguelike, career XP credited per kill.</summary>
public enum RunMode { Roguelike, FixedChallenge, Field }
public enum RunPhase { Active, Completed, Failed, Settled }

public sealed class JobProgress
{
    public int Level { get; set; } = 1;
    public long Experience { get; set; }
}

public sealed partial class Career
{
    public CampaignProgress MainScenario { get; set; } = new();
    /// <summary>Main scenario step runtime state (active quests and their parts; StoryQuests.cs).</summary>
    public StoryProgress Story { get; set; } = new();
    public SortedSet<int> AttunedAetherCurrentIds { get; set; } = [];
    public bool AutoBattle { get; set; } = true;
    public string CharacterId { get; set; } = "";
    public string OwnerId { get; set; } = "";
    public string DisplayName { get; set; } = "冒險者";
    public CharacterAppearance Appearance { get; set; } = new();
    public string SelectedJobId { get; set; } = "";
    // The only career that could be created before birth towns were saved was THM.
    public string? OriginTownId { get; init; } = "uldah";
    public string? StartingJobId { get; init; }
    public string OriginalClass => StartingJobId ?? (OriginTownId switch { "gridania" => "CNJ", "limsa" => "MRD", _ => "THM" });
    public SortedDictionary<string, JobProgress> Progress { get; set; } = new(StringComparer.Ordinal);
    public SortedSet<string> UnlockedJobs { get; set; } = new(StringComparer.Ordinal);
    public SortedSet<string> UnlockFlags { get; set; } = new(StringComparer.Ordinal);
    public SortedSet<string> OwnedEquipment { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string,int> Inventory { get; set; } = new(StringComparer.Ordinal);
    public long Gil { get; set; }
    /// <summary>Travel state of the original-client route (ClientTravel.cs): home point, unlocked mounts, flight zones, session mount/flight/dive state. Null until first used.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientTravelState? ClientTravel { get; set; }
    /// <summary>TC container/slot inventory of the original-client route (ClientInventory.cs). Null until first used; gil stays <see cref="Gil"/>.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientInventory? ClientInventory { get; set; }
    /// <summary>Quest log, completed ids and attuned aetherytes of the original-client route (ClientQuests.cs). Null until first used.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientQuestLog? ClientQuests { get; set; }
    /// <summary>水晶商城 (改編) unlock lists, mailbox and award keys of the original-client route (ClientStore.cs). Null until first used.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientStoreState? ClientStore { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] public ClientMailState? ClientMail { get; set; }   // adapt-mail HOOK
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientEstateState? ClientEstate { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientSaucerState? ClientSaucer { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ClientGatheringState? ClientGathering { get; set; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] public E27MarketState? E27Market { get; set; }   // E27 adapt-market (改編): NPC-simulated market board state. Null until first used.
    public SortedSet<int> RewardedQuestIds { get; set; } = [];
    public SortedSet<int> PendingRewardChoices { get; set; } = [];
    public SortedSet<string> Wardrobe { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string,string> WornAppearances { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string,string> PreferredWeapons { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, int> QuestItems { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, string> Equipment { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, int> DungeonClears { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<int, JobQuestProgress> JobQuests { get; set; } = new();
    public SortedSet<string> QualifiedJobs { get; set; } = new(StringComparer.Ordinal);
    public string? StudyJobId { get; set; }
    public string? ActiveRunId { get; set; }
    public string? LastSettlementRunId { get; set; }
    /// <summary>Last server-authoritative town position (world metres, Y up). Null until the character first stands in a baked town territory.</summary>
    public TownLocation? TownLocation { get; set; }
    /// <summary>AI companions accompany the character in open-field territories (remembered; default on).</summary>
    public bool FieldCompanions { get; set; } = true;
    /// <summary>The build of the last run or field visit entered; field visits started by walking reuse it.</summary>
    public string? LastBuildId { get; set; }
    /// <summary>No-chore defaults: remembered build and route per job, and automatic choices from the recommended build.</summary>
    public SortedDictionary<string, string> BuildByJob { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, string> RouteByJob { get; set; } = new(StringComparer.Ordinal);
    /// <summary>
    /// No-chore default (user decision, 2026-12-05): on for new and existing careers. Off keeps the stacking contract.
    /// Persisted as <see cref="AutoPick"/> (null = default on). The legacy <c>autoPickChoices</c> field is ignored on load:
    /// it was always the model default false, because no client or server command could set it before this change.
    /// </summary>
    [System.Text.Json.Serialization.JsonIgnore]
    public bool AutoPickChoices { get => AutoPick ?? true; set => AutoPick = value; }
    public bool? AutoPick { get; set; }
    /// <summary>Effective value for the client state (read-only, not read back on load).</summary>
    public bool AutoPickEnabled => AutoPickChoices;
    /// <summary>
    /// No-chore default: the auto-casting strategy fires the party limit break on a boss when the gauge is full (default on).
    /// Persisted as <see cref="AutoLimitBreak"/> (null = default on); copied to each run at entry (RunState.AutoLimitBreak).
    /// </summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public bool? AutoLimitBreak { get; set; }
    /// <summary>Effective value for the client state (read-only, not read back on load).</summary>
    public bool AutoLimitBreakEnabled => AutoLimitBreak ?? true;
}

/// <summary>Where a character stands in a town territory: TerritoryType id, FFXIV world metres (Y up) and facing (radians, atan2(x,z)).</summary>
public sealed record TownLocation(int TerritoryId, double X, double Y, double Z, double Facing);

public sealed record CharacterAppearance(
    string ModelRaceCode = "c0101", int FaceId = 1, int HairId = 1,
    string SkinTone = "#c9a77e", string HairColor = "#302821", string EyeColor = "#7b6751", double Height = 0.5,
    int RaceId = 1, int TribeId = 1, int Gender = 0,
    [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    string? HairHighlightColor = null)
{
    internal object RequestFingerprint() => RaceId==1 && TribeId==1 && Gender==0 && HairHighlightColor is null
        ? new { ModelRaceCode,FaceId,HairId,SkinTone,HairColor,EyeColor,Height }
        : this;
}

public sealed record CharacterPartOptions(int[] FaceIds,int[] HairIds);
public sealed record CreationIdentity(int SourceMenuId,int RaceId,int TribeId,int Gender,string ModelRaceCode,
    bool Available,int[] FaceIds,int[] HairIds,Dictionary<int,int> HairFaceRequirements);
public sealed record CharacterAppearanceOptions(Dictionary<string,CharacterPartOptions> Models,CreationIdentity[] Identities,
    string[]? HairHighlightColors=null)
{
    public bool Supports(CharacterAppearance look) => Identities.Any(i=>i.Available && i.RaceId==look.RaceId &&
        i.TribeId==look.TribeId && i.Gender==look.Gender && i.ModelRaceCode==look.ModelRaceCode &&
        i.FaceIds.Contains(look.FaceId) && i.HairIds.Contains(look.HairId) &&
        (!i.HairFaceRequirements.TryGetValue(look.HairId,out var face) || face==look.FaceId));
}

public sealed record OfferOption(string AbilityId, bool ReplacementRequired, IReadOnlyList<string> ReplaceableAbilityIds);
public sealed record IntermissionChoice(string Id, string Status, string NextEncounterId, long DeadlineUtcMs,
    long FinalBonusCareerXp = 0, bool FinalEncounter = false);
public sealed class OfferSet
{
    public string Id { get; set; } = "";
    public bool HasRerollAlternatives { get; set; } = true;
    public int RunLevel { get; set; }
    public List<OfferOption> Options { get; set; } = [];
}

public sealed class RunState
{
    public string Id { get; set; } = "";
    public string CharacterId { get; set; } = "";
    public string JobId { get; set; } = "";
    public string BuildId { get; set; } = "";
    public string DungeonId { get; set; } = "";
    public int PermanentLevelAtEntry { get; set; }
    /// <summary>E24 duty level sync (0 = none): the run never plays above it, also after a level-up during the visit.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public int LevelCap { get; set; }
    /// <summary>Owner 2026-12-08: the run carries the original kit (RunService.OriginalKitRuns); no draft.</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingDefault)]
    public bool OriginalKit { get; set; }   // omitted when false: existing saves, receipts and golden hashes stay byte-identical
    public HashSet<int> AbilityQuestsAtEntry { get; set; } = [];
    public RunMode Mode { get; set; }
    public RunPhase Phase { get; set; } = RunPhase.Active;
    public int Level { get; set; } = 1;
    public long Experience { get; set; }
    public long EarnedCareerExperience { get; set; }
    public int PendingChoices { get; set; }
    public int ChoiceNumber { get; set; }
    public int RerollsRemaining { get; set; } = 3;
    public int ExclusionsRemaining { get; set; } = 3;
    public int OffersWithoutPreferred { get; set; }
    public int ActiveSlots { get; set; } = 6;
    public int PassiveSlots { get; set; } = 6;
    public ulong RandomState { get; set; }
    public SortedDictionary<string, int> Abilities { get; set; } = new(StringComparer.Ordinal);
    public SortedSet<string> ExcludedAbilities { get; set; } = new(StringComparer.Ordinal);
    public SortedSet<string> DefeatedBosses { get; set; } = new(StringComparer.Ordinal);
    public List<string> RequiredBossIds { get; set; } = [];
    public SortedDictionary<string, int> ObtainedLoot { get; set; } = new(StringComparer.Ordinal);
    public long ClearCareerExperience { get; set; }
    public OfferSet? Offers { get; set; }
    public IntermissionChoice? Intermission { get; set; }
    /// <summary>The career's auto limit-break setting at entry, kept in step by the toggle (null = default on).</summary>
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public bool? AutoLimitBreak { get; set; }
}

public sealed record Settlement(string RunId, string CharacterId, string JobId, string DungeonId,
    bool Cleared, long CareerExperienceAwarded, int PermanentLevelAfter, int RunLevel, int ChoicesMade,
    IReadOnlyDictionary<string, int>? Loot = null, long IntermissionCareerExperience = 0,
    IReadOnlyList<string>? NewlyEligibleDraftAbilities = null);
/// <summary>
/// Operation receipt. ResultJson is null once the receipt is compacted to a hash-only idempotency record.
/// CharacterId/RunId/Sequence/Kind/Pinned drive retention; saves written before they existed are attributed on load.
/// </summary>
internal sealed record Receipt(string PayloadHash,
    [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] string? ResultJson,
    [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] string? CharacterId = null,
    [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] string? RunId = null,
    long Sequence = 0,
    [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] string? Kind = null,
    [property: System.Text.Json.Serialization.JsonIgnore(Condition=System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)] bool? Pinned = null);

internal sealed class SaveState
{
    public int SchemaVersion { get; set; } = 1;
    public long Revision { get; set; }
    public SortedDictionary<string, Career> Careers { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, RunState> Runs { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, Settlement> Settlements { get; set; } = new(StringComparer.Ordinal);
    public SortedDictionary<string, Receipt> Receipts { get; set; } = new(StringComparer.Ordinal);
}

public sealed record CharacterView(Career Career, RunState? Run, long Revision);
public sealed record CharacterWithSettlement(CharacterView View, Settlement? LastSettlement);
