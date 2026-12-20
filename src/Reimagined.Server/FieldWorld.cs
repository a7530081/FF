using System.Numerics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;

namespace Reimagined.Server;

// ---------------------------------------------------------------------------------------------------------------
// Client snapshot (ServerState.World). Coordinates: FFXIV world metres, Y up (the same frame as ServerState.Territory).
// ---------------------------------------------------------------------------------------------------------------
public sealed record FieldSelfView(string Id, string Name, string JobId, double X, double Y, double Z, double Facing, bool Moving,
    string Movement, int MountId, long? MountCallCompletesAt, double Altitude, int Health, int MaxHealth, bool Down, double Speed,
    long InputUntil, bool AutoBattle, bool Companions, long AggroImmuneUntil, JumpSnapshot? Jump, long LoadingUntil = 0, bool Loading = false,
    FieldMountCallView? MountCall = null);
/// <summary>MountId = the mount this companion rides (project rule companion-mount-v1: companions own no mounts, so each rides the
/// leader's mount id; one rider per mount, seats are not shared). 0 on foot.</summary>
public sealed record FieldCompanionView(string Id, string Name, string JobId, double X, double Y, double Z, double Facing, int Health,
    int MaxHealth, bool Riding, bool Fighting, int MountId = 0);
/// <summary>A mount call in progress: who calls, which mount, cast start/complete ticks, and every rider that mounts with it.</summary>
public sealed record FieldMountCallView(string CharacterId, int MountId, long StartedAt, long CompletesAt, IReadOnlyList<string> Riders);
/// <summary>A visible monster. Id is stable for the placement ("m140.&lt;Level instance id&gt;"); Generation counts respawns.</summary>
public sealed record FieldMonsterView(string Id, int BNpcNameId, string Name, int Level, int BNpcBaseId, string? ModelPath, int Variant,
    double ModelScale, double X, double Y, double Z, double Facing, string State, bool Moving, int Health, int MaxHealth, string Aggro,
    string? TargetId, int Generation, string? QuestSpawn = null, string? NameStatus = null);
public sealed record FieldMusicView(int Situation, string? RangeId, bool InCombat, bool ZoneInOnly);
public sealed record FieldKillView(long Tick, string MonsterId, int BNpcNameId, string Name, int Level, int TerritoryId, int Generation);
public sealed record FieldCountsView(int Placements, int Alive, int Active, int Engaged, int Visible);
public sealed record FieldWorldView(int TerritoryId, string Bg, string BgName, string Frame, long ServerTick, long CombatTick,
    FieldSelfView Self, IReadOnlyList<FieldCompanionView> Companions, IReadOnlyList<FieldMonsterView> Monsters,
    IReadOnlyList<TerritoryExitView> Exits, TerritoryExitView? OccupiedExit, FieldMusicView Music, bool InCombat,
    IReadOnlyList<FieldKillView> RecentKills, FieldCountsView Counts, double InterestRadius, string? Status,
    IReadOnlyList<TerritoryNpcView>? Npcs = null, string? PlaceName = null, IReadOnlyList<string>? Defects = null, string? SpawnStatus = null,
    TravelView? Travel = null, FieldQuestBattleView? QuestBattle = null);

/// <summary>Monster statistics where no reviewed definition exists (project balance; documented in docs/server-v31.md).</summary>
public static class FieldMonsterRules
{
    public const string Rule = "field-level-baseline-v1";
    /// <summary>Level-1 anchor: the reviewed field-hunt definitions of 140 (95 HP, 12 damage, 32 run XP).</summary>
    public static int Health(int level) => (int)Math.Round(95 * (1 + 0.45 * (Math.Max(1, level) - 1)));
    /// <summary>E19: max HP of an ordinary field placement (ambient and quest spawns): rule original-front-monster-hp-v2
    /// (<see cref="FieldMonsterHpTable"/>, ~15 s solo at level) when the project has the table, else <see cref="Health"/>.
    /// Quest battles keep <see cref="Health"/> (FieldWorld.QuestBattle.cs). <see cref="Rule"/> stays the placement stat source
    /// marker (FieldWorlds drop lookup and checks compare it), so the HP rule is named separately (<see cref="HealthRule"/>).</summary>
    public static int FieldHealth(FieldMonsterHpTable? table, int level) => table?.Health(level) ?? Health(level);
    public static string HealthRule(FieldMonsterHpTable? table) => table is null ? Rule : FieldMonsterHpTable.Rule;
    public static int Damage(int level) => (int)Math.Round(12 + 6.625 * (Math.Max(1, level) - 1));
    public const int RunExperience = 32;
    /// <summary>Career experience per kill: the existing per-enemy constant of AuthorityHost.RewardEnemy.</summary>
    public const int CareerExperience = 40;
    public const double ChaseSpeed = 3.0, MeleeReach = 1.15, RoamSpeed = 1.6;

    public static EnemyAttackDefinition Strike(int level) =>
        new("field-strike", "circle", TelegraphSeconds: 1.8, Radius: 1.85, Damage: Damage(level), RecoverySeconds: 3.0, TargetsPlayerPosition: false);

    /// <summary>E9 (docs/original-client-play.md E9 item 2), implementation_choice rule original-front-monster-damage-v1: the
    /// original-client route's dataset placements (FieldWorld.OriginalSpawns, used only by Reimagined.OriginalFront) hit for
    /// 0.6 x <see cref="Damage"/>. With original-front-level-hp-v1 a field-strike was 1/10 of a THM's HP every 4.8 s per monster;
    /// e8d (Lv35 alone against Lv33 亡魂 groups) fell three times in 175 s and the E9 offline study twice in 180 s. Reviewed
    /// field-hunt definitions keep their own attacks.</summary>
    public const string OriginalFrontDamageRule = "original-front-monster-damage-v1";
    public const double OriginalFrontDamageScale = 0.6;
    public static EnemyAttackDefinition OriginalFrontStrike(int level) =>
        Strike(level) with { Damage = (int)Math.Round(Damage(level) * OriginalFrontDamageScale) };
    /// <summary>E20 original-front-monster-damage-v2 (with hp-v3): a hit never exceeds 4 % of the at-level reference HP.</summary>
    public static EnemyAttackDefinition OriginalFrontStrikeV2(int level) => Strike(level) with { Damage = FieldMonsterHpV3.StrikeDamage(level) };
}

/// <summary>One ambient placement from spawns.json (BNpcName verbatim from the TC sheet via the spawn extraction).</summary>
public sealed record FieldSpawn(string Id, long InstanceId, string GroupId, int BNpcNameId, string Name, int BNpcBaseId, int Level,
    Vector3 Home, double Facing, string Aggro, double SightRange, double HearingRange, double LeashRange, int RespawnSeconds,
    double WanderRange, string? ModelPath, int Variant, double ModelScale, EnemyDefinition Template, string StatSource)
{
    // Opt-in arena props stay visible at the exact point used by the combat
    // geometry. They must never roam, enter enemy combat or grant kill credit.
    internal bool IsStaticCover { get; init; }
    internal bool IsExpansionObservation { get; init; }
}

public sealed record FieldMusicRange(string Id, Matrix4x4 Inverse, bool Cylinder, int Priority, int Situation, bool ZoneInOnly)
{
    public bool Contains(Vector3 world)
    {
        var local = Vector3.Transform(world, Inverse);
        if (Math.Abs(local.Y) > 1) return false;
        return Cylinder ? local.X * local.X + local.Z * local.Z <= 1 : Math.Abs(local.X) <= 1 && Math.Abs(local.Z) <= 1;
    }
}

/// <summary>Read-only data of one open-field territory: map (collision, exits, pops), ambient placements, music ranges.</summary>
public sealed partial class FieldTerritory
{
    public const float GridCell = 32f;
    public required TerritoryMap Map { get; init; }
    public required IReadOnlyList<FieldSpawn> Spawns { get; init; }
    public required IReadOnlyList<FieldMusicRange> MusicRanges { get; init; }
    public int BaseSituation { get; init; }
    public required RegionalWalkGraphs Regions { get; init; }
    public required IReadOnlyDictionary<(int, int), int[]> Grid { get; init; }
    public required IReadOnlyDictionary<long, Vector3> GroundedPops { get; init; }
    public List<string> Issues { get; } = [];
    /// <summary>Run id prefix override (quest battles: "quest-battle.&lt;id&gt;", never resumed as an open field).</summary>
    public string? RunFieldId { get; init; }
    public string FieldId => RunFieldId ?? "field." + Map.TerritoryId;

    public static (int, int) Cell(Vector3 p) => ((int)MathF.Floor(p.X / GridCell), (int)MathF.Floor(p.Z / GridCell));

    /// <summary>Ground a point with a wide vertical search (PopRange rows can sit metres above or below the floor).</summary>
    public static Vector3? Stand(TerritoryCollision collision, Vector3 near, float above = 3f, float below = 30f)
    {
        var mover = collision.Mover;
        for (var ring = 0; ring <= 6; ring++)
        for (var k = 0; k < Math.Max(1, ring * 8); k++)
        {
            var angle = ring == 0 ? 0 : k * MathF.Tau / (ring * 8);
            var x = near.X + MathF.Cos(angle) * ring * 0.5f; var z = near.Z + MathF.Sin(angle) * ring * 0.5f;
            if (!mover.World.TryGetGround(x, z, near.Y + above, near.Y - below, mover.Settings.MinStandNormalY, out var y, out _)) continue;
            var feet = new Vector3(x, y, z);
            if (mover.CanStandAt(feet)) return feet;
        }
        return null;
    }

    /// <summary>BNpcName ids of the ambient spawn groups (no grounding, no collision): what the field places, for quest binding.</summary>
    public static IReadOnlySet<int> SpawnNames(TerritoryMap map, string projectRoot)
    {
        var path = Path.Combine(projectRoot, "state/conversion-cache/territories", map.BgName, "spawns/spawns.json");
        var names = new HashSet<int>();
        if (!File.Exists(path)) return names;
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            foreach (var group in document.RootElement.GetProperty("groups").EnumerateArray())
                if (group.GetProperty("category").GetString() == "ambient" && group.GetProperty("points").GetArrayLength() > 0)
                    names.Add(group.GetProperty("bnpcName").GetProperty("id").GetInt32());
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException) { }
        return names;
    }

    public static FieldTerritory Load(TerritoryMap map, string projectRoot, IReadOnlyList<EncounterSet> fieldRoutes, bool readSpawns = true, string? datasetPath = null,
        ExpansionFieldIndex? expansion = null)
    {
        var root = Path.Combine(projectRoot, "state/conversion-cache/territories", map.BgName);
        var issues = new List<string>();
        // E19: ordinary placement max HP (original-front-monster-hp-v2); a missing table is recorded, v1 HP is used
        var hpTable = FieldMonsterHpTable.For(projectRoot);
        if (readSpawns && hpTable is null)
            issues.Add($"{map.TerritoryId}: {FieldMonsterHpTable.RelativePath} missing or unreadable; max HP {FieldMonsterRules.Rule} (v1)");
        // Reviewed field-hunt definitions of this territory, keyed by BNpcName (config/travel/field-hunts.json).
        var reviewed = new Dictionary<int, EnemyDefinition>();
        var huntsPath = Path.Combine(projectRoot, "config/travel/field-hunts.json");
        if (File.Exists(huntsPath))
        {
            using var hunts = JsonDocument.Parse(File.ReadAllBytes(huntsPath));
            foreach (var route in hunts.RootElement.EnumerateArray())
            {
                var routeId = route.GetProperty("dungeon").GetProperty("id").GetString() ?? "";
                if (!routeId.StartsWith($"field-hunt.{map.TerritoryId}", StringComparison.Ordinal)) continue;
                var set = fieldRoutes.FirstOrDefault(r => r.Dungeon.Id == routeId);
                foreach (var enemy in route.GetProperty("stages").EnumerateArray().SelectMany(s => s.GetProperty("enemies").EnumerateArray()))
                {
                    if (!enemy.TryGetProperty("bnpcName", out var name) || !name.TryGetInt32(out var nameId)) continue;
                    var id = enemy.GetProperty("id").GetString();
                    var definition = set?.Stages.SelectMany(s => s.Enemies).FirstOrDefault(e => e.Id == id);
                    if (definition is not null) reviewed.TryAdd(nameId, definition);
                }
            }
        }
        var spawns = new List<FieldSpawn>();
        var spawnsPath = Path.Combine(root, "spawns/spawns.json");
        // Original-client route only (FieldWorld.OriginalSpawns.cs): the labelled dataset replaces spawns.json when given.
        bool dedicated = readSpawns && datasetPath is not null && File.Exists(datasetPath);
        if (dedicated)
            spawns.AddRange(ReadDatasetSpawns(map, datasetPath!, reviewed, issues, hpTable, FieldMonsterHpV3.For(projectRoot), MonsterSkillTable.For(projectRoot)));
        if (readSpawns && (!dedicated || FieldWorlds.IsSupplyPath(datasetPath!)) && expansion?.Source(map) is {} path)
        {
            try
            {
                var candidates = ReadDatasetSpawns(map, path, reviewed, issues, hpTable, FieldMonsterHpV3.For(projectRoot),
                    MonsterSkillTable.For(projectRoot), expansion);
                ExpansionFieldIndex.Merge(spawns,candidates,issues);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidOperationException or JsonException)
            {
                issues.Add($"{map.TerritoryId}: expansion observations unavailable ({e.GetType().Name})");
            }
        }
        else if (readSpawns && !dedicated && File.Exists(spawnsPath))
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(spawnsPath));
            foreach (var group in document.RootElement.GetProperty("groups").EnumerateArray())
            {
                if (group.GetProperty("category").GetString() != "ambient") continue;
                var nameId = group.GetProperty("bnpcName").GetProperty("id").GetInt32();
                var name = group.GetProperty("bnpcName").GetProperty("tcName").GetString() ?? "";
                var baseId = group.GetProperty("bnpcBase").GetProperty("id").GetInt32();
                var aggro = group.GetProperty("aggro").GetProperty("derived").GetString() ?? "passive";
                string? model = null; var variant = 1;
                if (group.TryGetProperty("identitySource", out var identity) && identity.TryGetProperty("nativePaths", out var paths))
                {
                    if (paths.TryGetProperty("mdl", out var mdl)) model = mdl.GetString();
                    if (paths.TryGetProperty("variant", out var v) && v.TryGetInt32(out var parsed)) variant = parsed;
                }
                reviewed.TryGetValue(nameId, out var known);
                foreach (var point in group.GetProperty("points").EnumerateArray())
                {
                    var instance = point.GetProperty("instanceId").GetInt64();
                    var pos = point.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
                    var level = point.TryGetProperty("level", out var l) && l.TryGetInt32(out var lv) ? lv : group.GetProperty("levelRange")[0].GetInt32();
                    var reference = point.GetProperty("reference");
                    var sense = reference.GetProperty("SenseInfo");
                    var ranges = sense.GetProperty("SenseRange").EnumerateArray().Select(x => x.GetDouble()).ToArray();
                    var senses = sense.GetProperty("Sense").EnumerateArray().Select(x => x.GetInt32()).ToArray();
                    var leash = sense.TryGetProperty("territoryRange", out var tr) && tr.GetDouble() > 0 ? tr.GetDouble() : 40;
                    var pop = reference.GetProperty("popInfo").GetProperty("popInterval").GetInt32();
                    var wander = reference.GetProperty("Behaviour").GetProperty("wanderingRange").GetDouble();
                    // Sense slot meaning per the spawn extraction (1 = vision, 2 = hearing); range of the first matching slot.
                    double SenseRange(int kind) { for (var i = 0; i < senses.Length && i < ranges.Length; i++) if (senses[i] == kind) return ranges[i]; return 0; }
                    var id = $"m{map.TerritoryId}.{instance}";
                    var home = Stand(map.Collision, new Vector3(pos[0], pos[1], pos[2]), 1.5f, 6f);
                    if (home is null) { issues.Add($"{id} {nameId} {name}: no standable floor near ({pos[0]:F1},{pos[1]:F1},{pos[2]:F1}); placement skipped"); continue; }
                    var template = known is not null
                        ? known with { Id = id, Name = name, Position = new CombatPoint(home.Value.X, home.Value.Z, home.Value.Y), IsBoss = false,
                            PursuitSpeed = FieldMonsterRules.ChaseSpeed, MeleeReach = FieldMonsterRules.MeleeReach, NativeModelPath = known.NativeModelPath }
                        : new EnemyDefinition(id, name, new CombatPoint(home.Value.X, home.Value.Z, home.Value.Y), FieldMonsterRules.FieldHealth(hpTable, level), false,
                            FieldMonsterRules.RunExperience, model ?? "", [FieldMonsterRules.Strike(level)],
                            $"Placement {instance} ({group.GetProperty("groupId").GetString()}); stats {FieldMonsterRules.Rule}; max HP {FieldMonsterRules.HealthRule(hpTable)}.",
                            NativeMaterialVariant: Math.Max(1, variant), PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach);
                    spawns.Add(new FieldSpawn(id, instance, group.GetProperty("groupId").GetString() ?? "", nameId, name, baseId, level, home.Value,
                        point.TryGetProperty("rotation", out var rot) ? rot.GetDouble() : 0, aggro, SenseRange(1), SenseRange(2), leash,
                        Math.Max(5, pop), Math.Max(0, wander), known?.NativeModelPath ?? model, known?.NativeMaterialVariant ?? Math.Max(1, variant),
                        known?.ModelScale ?? 1, template, known is not null ? "reviewed field-hunt definition (config/travel/field-hunts.json)" : FieldMonsterRules.Rule));
                }
            }
        }
        else if (!dedicated) issues.Add($"{map.TerritoryId}: spawns.json missing; no monsters");
        var music = new List<FieldMusicRange>();
        var baseSituation = 0;
        var musicPath = Path.Combine(root, "music/music.json");
        if (File.Exists(musicPath))
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(musicPath));
            if (document.RootElement.GetProperty("territories").TryGetProperty(map.TerritoryId.ToString(), out var territory))
            {
                baseSituation = territory.GetProperty("base").GetProperty("value").GetInt32();
                foreach (var range in territory.GetProperty("ranges").EnumerateArray())
                {
                    if (!range.GetProperty("enabled").GetBoolean() || !range.GetProperty("bgmEnabled").GetBoolean() ||
                        range.GetProperty("festivalId").GetInt32() != 0 || range.GetProperty("temporary").GetBoolean()) continue;
                    var m = range.GetProperty("matrix").EnumerateArray().Select(v => v.GetSingle()).ToArray();
                    var matrix = new Matrix4x4(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9], m[10], m[11], m[12], m[13], m[14], m[15]);
                    if (!Matrix4x4.Invert(matrix, out var inverse)) continue;
                    music.Add(new FieldMusicRange(range.GetProperty("id").GetString() ?? "", inverse,
                        (range.GetProperty("shape").GetString() ?? "").Contains("Cylinder", StringComparison.Ordinal),
                        range.GetProperty("priority").GetInt32(), range.GetProperty("situation").GetInt32(), range.GetProperty("zoneInOnly").GetBoolean()));
                }
            }
        }
        else issues.Add($"{map.TerritoryId}: music.json missing; no music hints");
        var grid = spawns.Select((spawn, index) => (Cell(spawn.Home), index)).GroupBy(entry => entry.Item1)
            .ToDictionary(g => g.Key, g => g.Select(entry => entry.index).ToArray());
        var pops = new Dictionary<long, Vector3>();
        foreach (var (id, pop) in map.Pops)
        {
            if (Stand(map.Collision, pop.Position) is { } feet) pops[id] = feet;
            else issues.Add($"{map.TerritoryId} PopRange {id} ({pop.Position.X:F1},{pop.Position.Y:F1},{pop.Position.Z:F1}): no standable floor within +3/-30 m and 3 m around");
        }
        var field = new FieldTerritory { Map = map, Spawns = spawns, MusicRanges = music.OrderByDescending(r => r.Priority).ToArray(),
            BaseSituation = baseSituation, Regions = new RegionalWalkGraphs(map.Collision), Grid = grid, GroundedPops = pops };
        field.Issues.AddRange(issues);
        return field;
    }
}

/// <summary>
/// The seamless open field for one human player and their AI companions (single player: one session per character).
/// A session owns one long-lived <see cref="CombatWorld"/> on the territory's original collision (frame origin 0, so
/// combat coordinates are world metres) holding the human and companions; monsters live in the session and are added
/// to that world only while engaged, so the unchanged auto-casting, AI movement and enemy rules run on the engaged set.
/// Single-threaded: callers hold the authority gate.
/// </summary>
public sealed partial class FieldWorlds
{
    public const double ActivationRadius = 60, InterestRadius = 70, ContactRadius = 2.15, TargetRadius = 30;
    public const double VisionHalfAngleDegrees = 37.5; // 75 degree cone
    public const int InputTicks = 24, IdleTicks = 60 * 60, SaveWhileMovingTicks = 60 * 10, ReviveTicks = 5 * 60,
        AggroImmunityTicks = 10 * 60, RestTicks = 3 * 60, LevelGapForNoAggro = 10;
    /// <summary>Extra distance beyond a monster's territory range at which a fleeing player makes it give up.</summary>
    public const double LeashMargin = 10;
    public const double FlightSpeed = 9.0, VerticalSpeed = 5.0, MaxAltitude = 12.0, FlightClearance = 2.0;
    public const int MaxRecentKills = 16, RecentEvents = 48;
    public static double MountSpeed(int groundSpeedTier) => 6.0 + 1.5 * groundSpeedTier;

    private enum MonsterState { Idle, Engaged, Returning, Dead, StaticCover }

    private sealed class Monster
    {
        public required FieldSpawn Spawn;
        public MonsterState RestState => Spawn.IsStaticCover ? MonsterState.StaticCover : MonsterState.Idle;
        public MonsterState State;
        public Vector3 Position;
        public double Facing;
        public int Generation;
        public long RespawnAt;
        public Vector3? RoamTo;
        public long NextRoamAt;
        public bool Moving;
        public int Health;
        public bool Active;
        /// <summary>Quest-layer monster key (StoryQuestSpawn.Key); null for ambient placements.</summary>
        public string? QuestKey;
        /// <summary>Quest-battle enemies: how the displayed name is bound (presumed / unconfirmed-candidate / ...).</summary>
        public string? NameStatus;
        /// <summary>E25 duty director: placement held back (not spawned) until the director releases it (spawn_boss / spawn_bnpc).</summary>
        public bool Held;
    }

    private sealed class Companion
    {
        public required string Id, Owner, Name, JobId;
        public required int Slot;
        public double Facing;
        public bool Fighting;
        public long FormationSampleAt = -1;
        public Vector3 FormationSample;
        public double FormationGap;
        public bool HoldingRange;
        public long StrandedSince = -1;     // E19 companion-strand-recover-v1
    }

    private enum DutyRevival { None, Pending, Restarting }

    private sealed class Session
    {
        public required string Id, Owner, Name, JobId, RunId, Nonce;
        public required FieldTerritory Territory;
        public required CombatWorld World;
        public required Monster[] Monsters;
        public SastashaEncounter? Sastasha;
        public ThunderEncounter? Thunder;
        public MoogleDutyEncounter? MoogleDuty;
        public LeviathanEncounter? Leviathan;
        public MoogleGuard? Guard;
        public required Dictionary<string, Monster> ById;
        /// <summary>Quest-layer monsters placed for the current quest steps (FieldWorld.QuestSpawns.cs).</summary>
        public readonly Dictionary<string, Monster> QuestMonsters = new(StringComparer.Ordinal);
        public QuestSpawnTriggers? QuestTriggers;
        public List<Companion> Companions = [];
        public bool AwaitingDutyParty;
        public DutyRevival Revival;
        public DutySession? FullDutyParty;
        public Vector3 Feet;
        public RubyVisit? Ruby;
        public double Facing, Dx, Dz, Dy, Altitude;
        public long InputUntil, LastSeen, LastSaveTick, AggroImmuneUntil, DownSince = -1, PeaceSince;
        /// <summary>Client loading hold: until this tick (or territory-ready) the character is not simulated as present.</summary>
        public long LoadingUntil;
        public int Mount;
        public MountCall? MountCall;
        public bool Moved, Unsaved, ExitArmed = true, InCombat;
        /// <summary>Mounted on the ground: false while the last mover result was mid-descent (settled every tick).</summary>
        public bool Grounded = true;
        public long? InsideExit, StatusExit;
        public string? Status;
        public required DefeatWindow Defeats;
        public readonly HashSet<Monster> Engaged = [];
        public ulong Random;
        public long Ticks, LevelReadAt = -1;
        public int Level = 1;
        public Monster[] Visible = [];
        // Companion hold (project balance "field-companion-hold-v1"): set once the fight is opened.
        public bool Opened;
        public long OpenCursor, CombatSince = -1, PracticeCursor;
        public string? OpenedBy;
        /// <summary>Adapted quest battle in progress (FieldWorld.QuestBattle.cs); null in the open field.</summary>
        public QuestBattleRun? Battle;
    }

    /// <summary>
    /// Project balance rule (not a TC rule): in the open field, AI companions hold fire at the start of a fight until the
    /// player's first hit lands on an engaged monster (a started cast is not enough), a party member drops below
    /// <see cref="CompanionHoldHealthFraction"/> of max HP, or <see cref="CompanionHoldSeconds"/> pass. Without it, three
    /// synced companions kill level 1-2 field monsters before the player's first cast lands.
    /// </summary>
    public const string CompanionHoldRule = "field-companion-hold-v1";
    public const double CompanionHoldSeconds = 10;
    public const double CompanionHoldHealthFraction = 0.7;
    private readonly List<CombatEvent> openEvents = [];
    /// <summary>Monsters the combat world refused to engage (diagnostic; bounded).</summary>
    public List<string> EngageFailures { get; } = [];
    /// <summary>Off only in checks that measure the behaviour without the rule (before/after numbers).</summary>
    internal bool CompanionHold { get; set; } = true;
    /// <summary>Original-client route (E6, implementation_choice, owner direction 2026-12-06 "allies must visibly help"): the hold
    /// also opens when the player's cast STARTS at an engaged monster, so the allies act during the player's first cast instead
    /// of after it lands (with the landing rule, level 1-10 field monsters died to that one hit and the allies never acted).
    /// Off by default; only Reimagined.OriginalFront turns it on.</summary>
    internal bool CompanionOpenOnPlayerCast { get; set; }

    /// <summary>
    /// Client loading hold (2026-12-05): after field entry or a territory change the character is not simulated as present
    /// (no movement, not noticed by monsters, no fighting commands) until the client sends `territory-ready` or
    /// <see cref="LoadingHoldTicks"/> pass. In-process checks that drive no client turn it off.
    /// </summary>
    public bool ClientLoadingHold { get; set; } = true;
    public const int LoadingHoldTicks = 5 * CombatWorld.TicksPerSecond;
    /// <summary>Combat event kind for a field monster joining the fight (not a dungeon reinforcement).</summary>
    public const string FieldEngagedEvent = "field-engaged";
    /// <summary>A monster that joins a fight already in progress (the party was in combat when it engaged).</summary>
    public const string FieldJoinedEvent = "field-joined";

    private bool CompanionsMayFight(Session s, long tick)
    {
        var w = s.World;
        if (!s.InCombat) { s.Opened = false; s.OpenedBy = null; s.CombatSince = -1; s.OpenCursor = w.LastEventSequence; return false; }
        if (s.CombatSince < 0) s.CombatSince = tick;
        if (s.Opened) return true;
        if (s.Battle is not null) return Open(s, "quest-battle");
        if (!CompanionHold) return Open(s, "rule-off");
        w.EventsSince(s.OpenCursor, openEvents);
        s.OpenCursor = w.LastEventSequence;
        foreach (var e in openEvents)
            if (e.ActorId == s.Id && e.TargetId is { } target && s.ById.TryGetValue(target, out var m) && s.Engaged.Contains(m) &&
                e.Kind == "damage")
                return Open(s, "player-hit");
            else if (CompanionOpenOnPlayerCast && e.ActorId == s.Id && e.TargetId is { } aimed && s.ById.TryGetValue(aimed, out var am) &&
                s.Engaged.Contains(am) && e.Kind == "cast-started")
                return Open(s, "player-cast");
        foreach (var id in s.Companions.Select(c => c.Id).Prepend(s.Id))
            if (w.TryGetActor(id, out _, out var health, out var max) && max > 0 && health < max * CompanionHoldHealthFraction)
                return Open(s, id == s.Id ? "player-hurt" : "companion-hurt");
        if (tick - s.CombatSince >= (long)(CompanionHoldSeconds * CombatWorld.TicksPerSecond)) return Open(s, "hold-timeout");
        return false;
    }

    /// <summary>
    /// Called with (owner, human id, run id, cast instance) for each of the human's own effective hits or heals in the field,
    /// so class/job quest practice counts from normal field play as it does in instanced runs. Set by the authority.
    /// </summary>
    public Action<string, string, string, string>? PracticeListener { get; set; }
    private readonly List<CombatEvent> practiceEvents = [];

    private void ReportPractice(Session s)
    {
        if (PracticeListener is null) { s.PracticeCursor = s.World.LastEventSequence; return; }
        s.World.EventsSince(s.PracticeCursor, practiceEvents);
        s.PracticeCursor = s.World.LastEventSequence;
        foreach (var e in practiceEvents)
            if (e is { Kind: "damage" or "healed", Amount: > 0, SourceActionId: > 0, InstanceId: { } cast } && e.ActorId == s.Id)
                try { PracticeListener(s.Owner, s.Id, s.RunId, cast); } catch (Exception) { /* never aborts the field tick */ }
    }

    private static bool Open(Session s, string reason) { s.Opened = true; s.OpenedBy = reason; return true; }

    /// <summary>Why the companions joined the current fight (null while holding or out of combat). Checks only.</summary>
    internal string? CompanionsOpenedBy(string characterId) => sessions.TryGetValue(characterId, out var s) ? s.OpenedBy : null;

    private readonly TerritoryCatalog territories;
    private readonly RunService runs;
    private readonly SkillCatalog catalog;
    private readonly FieldTravel travel;
    private readonly IReadOnlyDictionary<string, EquipmentDefinition> equipment;
    private readonly IReadOnlyList<EncounterSet> fieldRoutes;
    /// <summary>Field data per served field territory, built on first use (the collision pack loads then too).</summary>
    private readonly Dictionary<int, Lazy<FieldTerritory>> fields = [];
    private readonly Dictionary<int, IReadOnlySet<int>> spawnNames = [];
    private readonly Dictionary<int, List<DropRule>> drops = [];
    private readonly LazyFieldDictionary view;
    private readonly SortedDictionary<string, Session> sessions = new(StringComparer.Ordinal);
    private readonly List<CombatEvent> scratchEvents = [];

    /// <summary>Optional per-territory spawn dataset path (original-client route only; null = conversion-cache spawns.json).</summary>
    private readonly Func<int, string?>? spawnDataset;
    private readonly ExpansionFieldIndex? expansionFields;
    /// <summary>E19: ordinary field monster max HP (original-front-monster-hp-v2) for quest spawns; null = v1 baseline.</summary>
    private readonly FieldMonsterHpTable? monsterHp;
    /// <summary>E20 hp-v3 / exp-v3: only when this host serves the original-client route (a spawn dataset is given).</summary>
    private readonly FieldMonsterHpV3? monsterHpV3;

    /// <summary>
    /// E14: kill loot through the legacy rules store (RunService.AwardEnemyLoot -> Career.Inventory, the conversion-era DropRule
    /// table). True (default) keeps the old servers and their checks unchanged. The original-client front sets false: its kill
    /// loot goes through the TC client inventory (InventoryHost.OnEnemyDefeated, data/original-client/items/loot.json), and the
    /// legacy write was a second store the client never sees (E13 l3 save: item.4758 x37, item.5291 x75). Run XP and AI drafts are unaffected.
    /// </summary>
    public bool LegacyFieldLoot { get; init; } = true;
    /// <summary>E20: active EXP bonus percent of a character (the original-front host: ItemFood.EXPBonusPercent of its 進食 status).</summary>
    public Func<string, int?>? ExperienceBonusPercent { get; set; }

    public FieldWorlds(TerritoryCatalog territories, RunService runs, SkillCatalog catalog, FieldTravel travel,
        IReadOnlyDictionary<string, EquipmentDefinition> equipment, IReadOnlyList<EncounterSet> fieldRoutes, Func<int, string?>? spawnDataset = null,
        bool enableExpansionFields = false)
    {
        this.territories = territories; this.runs = runs; this.catalog = catalog; this.travel = travel; this.equipment = equipment;
        this.fieldRoutes = fieldRoutes; this.spawnDataset = spawnDataset;
        if (enableExpansionFields && spawnDataset is not null && MsqBatchCatalog.Enabled)
            expansionFields = ExpansionFieldIndex.Open(territories.ProjectRoot);
        monsterHp = FieldMonsterHpTable.For(territories.ProjectRoot);
        monsterHpV3 = spawnDataset is not null ? FieldMonsterHpV3.For(territories.ProjectRoot) : null;
        foreach (var (id, map) in territories.FieldMaps)
        {
            var captured = map;
            fields[id] = new Lazy<FieldTerritory>(() => LoadField(captured), LazyThreadSafetyMode.ExecutionAndPublication);
            spawnNames[id] = FieldTerritory.SpawnNames(captured, territories.ProjectRoot);
        }
        view = new LazyFieldDictionary(fields);
    }

    private FieldTerritory LoadField(TerritoryMap map)
    {
        var watch = System.Diagnostics.Stopwatch.StartNew();
        FieldTerritory field;
        try { field = FieldTerritory.Load(map, territories.ProjectRoot, fieldRoutes, datasetPath: spawnDataset?.Invoke(map.TerritoryId), expansion: expansionFields); }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
        {
            // An unreadable spawn table never takes the territory down: served with no monsters, issue recorded.
            field = FieldTerritory.Load(map, territories.ProjectRoot, fieldRoutes, readSpawns: false);
            field.Issues.Add($"{map.TerritoryId}: spawns.json unreadable ({error.Message}); no monsters");
        }
        lock (drops)
        {
            LoadTime += watch.Elapsed;
            // Reviewed drop rules of the territory's field hunts, by BNpcName of the hunted enemy (existing reward path).
            var huntNames = new Dictionary<string, int>(StringComparer.Ordinal);
            foreach (var spawn in field.Spawns.Where(s => s.StatSource != FieldMonsterRules.Rule))
                foreach (var route in fieldRoutes)
                foreach (var enemy in route.Stages.SelectMany(stage => stage.Enemies))
                    if (enemy.NativeModelPath == spawn.ModelPath && enemy.Name == spawn.Name) huntNames.TryAdd(enemy.Id, spawn.BNpcNameId);
            foreach (var drop in fieldRoutes.SelectMany(route => route.Adventure?.Drops ?? []).Where(drop => huntNames.ContainsKey(drop.EnemyId)))
            {
                if (!drops.TryGetValue(huntNames[drop.EnemyId], out var list)) drops[huntNames[drop.EnemyId]] = list = [];
                if (!list.Contains(drop)) list.Add(drop);
            }
        }
        return field;
    }

    private IEnumerable<DropRule> DropsFor(int bnpcNameId) { lock (drops) return drops.TryGetValue(bnpcNameId, out var list) ? list.ToArray() : []; }

    /// <summary>Total time spent building field data so far (fields load on first use).</summary>
    public TimeSpan LoadTime { get; private set; }
    /// <summary>Field data by territory. Reading a value builds that field (and loads its collision) on first use.</summary>
    public IReadOnlyDictionary<int, FieldTerritory> Territories => view;
    public IEnumerable<string> Issues => fields.Values.Where(f => f.IsValueCreated).SelectMany(f => f.Value.Issues);
    public int FieldsLoaded => fields.Values.Count(f => f.IsValueCreated);
    public bool Present(string characterId) => sessions.ContainsKey(characterId);
    public int Count => sessions.Count;
    public bool IsField(int territoryId) => fields.ContainsKey(territoryId);
    /// <summary>The served field places this BNpcName (ambient spawn table, read without loading the field).</summary>
    public bool Places(int territoryId, int bnpcNameId) => spawnNames.TryGetValue(territoryId, out var names) && names.Contains(bnpcNameId);
    public bool Loading(string characterId, long tick) => sessions.TryGetValue(characterId, out var s) && tick < s.LoadingUntil;

    /// <summary>An exit or warp into this territory: the destination PopRange must exist in the field's markers (grounded on entry).</summary>
    public bool CanEnter(int territoryId, long? popId) =>
        fields.ContainsKey(territoryId) && popId is { } pop && territories.FieldMaps[territoryId].Pops.ContainsKey(pop);

    /// <summary>The character belongs in a field world: an active field run, or a saved location in a field territory with no run.</summary>
    public bool ShouldBePresent(CharacterView profile) =>
        profile.Run is { Mode: RunMode.Field, Phase: RunPhase.Active } && profile.Career.TownLocation is { } at && fields.ContainsKey(at.TerritoryId) ||
        profile.Run is { Mode: RunMode.Field, Phase: RunPhase.Active } ||
        profile.Run is null && profile.Career.TownLocation is { } saved && fields.ContainsKey(saved.TerritoryId);

    // -------------------------------------------------------------------------------------------- enter / leave
    /// <summary>Walked into an exit paired with a field PopRange: start the visit there (refused when the pop has no floor).</summary>
    public void EnterFromTown(Career career, int territoryId, long popId, long tick, string? buildId = null)
    {
        var field = fields[territoryId].Value;
        var feet = field.GroundedPops.TryGetValue(popId, out var grounded) ? grounded
            : throw new RuleException("field-arrival-unavailable", $"{territoryId} PopRange {popId} has no standable floor.");
        var facing = field.Map.Pops[popId].Facing;
        Start(career, field, feet, facing, tick, null, buildId);
    }

    /// <summary>Start a visit at a given grounded point (travel arrival: teleport, warp, territory-go).</summary>
    public void EnterAt(Career career, int territoryId, Vector3 feet, double facing, long tick)
    {
        if (!fields.TryGetValue(territoryId, out var field)) throw new RuleException("field-unavailable", territoryId.ToString());
        Start(career, field.Value, feet, facing, tick, null);
    }

    /// <summary>Move a present character within its field (same-territory warp): loading hold, companions follow, saved.</summary>
    public void Relocate(string characterId, Vector3 feet, double facing, long tick)
    {
        var s = sessions[characterId];
        if (s.Mount != 0 || s.MountCall is not null) Dismount(s, tick);
        Teleport(characterId, feet);
        s.Facing = facing; s.Dx = s.Dz = s.Dy = 0; s.InputUntil = tick; s.Grounded = true;
        s.LoadingUntil = ClientLoadingHold ? tick + LoadingHoldTicks : tick;
        s.Unsaved = true;
        Persist(s, tick, force: true);
    }

    /// <summary>
    /// Arrival decided by the original-client route (work/lane-travel: zone line, teleport, aethernet, return). One entry point over the existing pieces:
    /// the same served field -> <see cref="Relocate"/>; another served field -> <see cref="EnterAt"/> (Start leaves the old session first: its field run ends,
    /// its monsters and companions are dropped, and the new territory's Monster[] is built from field.Spawns, i.e. data/original-client/spawns/&lt;id&gt;.json);
    /// a territory with no served field (town, or a client-only scene with no collision pack) -> the session is left and the location is saved.
    /// The point is grounded against the pack's collision when there is one; a point with no floor is refused.
    /// Returns true when the character is now in a field world.
    /// </summary>
    public bool ArriveByClient(Career career, int territoryId, Vector3 feet, double facing, long tick, bool deferDutyParty=false)
    {
        var characterId = career.CharacterId;
        if (!fields.TryGetValue(territoryId, out var lazy))
        {
            Leave(characterId, "travel", tick, new TownLocation(territoryId, feet.X, feet.Y, feet.Z, facing));
            return false;
        }
        if (!CanVisitWithJob(career, territoryId)) throw new RuleException("artisan-field-unavailable", "Equip a combat weapon first.");
        var floor = FieldTerritory.Stand(lazy.Value.Map.Collision, feet) ?? throw new RuleException("field-arrival-unavailable", $"{territoryId} has no standable floor near the arrival point.");
        if (sessions.TryGetValue(characterId, out var s) && s.Territory.Map.TerritoryId == territoryId) { Relocate(characterId, floor, facing, tick); return true; }
        if (sessions.ContainsKey(characterId)) Leave(characterId, "travel", tick, new TownLocation(territoryId, floor.X, floor.Y, floor.Z, facing));
        // For a duty with explicit jobs the next territory-companions command must create
        // the roster. Starting the default companions here would silently ignore those jobs.
        var fresh=runs.GetCharacter(career.OwnerId, characterId).Career;
        if (deferDutyParty && lazy.Value.Map.Kind=="instance")
        {
            Start(fresh,lazy.Value,floor,facing,tick,null,companions:false);
            sessions[characterId].AwaitingDutyParty = true;
        }
        else EnterAt(fresh,territoryId,floor,facing,tick);
        return true;
    }

    /// <summary>
    /// Enter without walking (command territory-enter): at the PopRange a served map's exit pairs with this territory
    /// (Ul'dah 2377075 arrives at the 140 PopRange it names), else the first grounded PopRange.
    /// </summary>
    public void EnterAtArrival(Career career, int territoryId, long tick, string? buildId)
    {
        if (!fields.TryGetValue(territoryId, out var lazy)) throw new RuleException("field-unavailable", territoryId.ToString());
        var field = lazy.Value;
        // Town exits first (in territory order), then exits of other fields.
        var pop = territories.Maps.Values.OrderBy(map => map.TerritoryId).Concat(territories.FieldMaps.Values.OrderBy(map => map.TerritoryId))
            .Where(map => map.TerritoryId != territoryId).SelectMany(map => map.Exits)
            .Where(exit => exit.DestinationTerritoryId == territoryId && exit.DestinationPopId is { } id && field.GroundedPops.ContainsKey(id))
            .Select(exit => exit.DestinationPopId!.Value)
            .DefaultIfEmpty(field.GroundedPops.Keys.DefaultIfEmpty(-1).Min()).First();
        if (pop < 0) throw new RuleException("field-arrival-unavailable", territoryId.ToString());
        EnterFromTown(career, territoryId, pop, tick, buildId);
    }

    /// <summary>E24 level sync per territory (a duty instance: ContentFinderCondition ClassJobLevelSync, SHEET T1). Runs started there play at
    /// min(career level, sync): original kit by level, gear rule, HP (all read PermanentLevelAtEntry). Gear above the sync is not worn
    /// (the original keeps it and caps item level: implementation_choice, recorded). Set by the host on duty entry.</summary>
    public Dictionary<int, int> LevelSync { get; } = [];

    public int? TerritoryOf(string characterId) => sessions.TryGetValue(characterId, out var s) ? s.Territory.Map.TerritoryId : null;
    public bool InCombat(string characterId) => sessions.TryGetValue(characterId, out var s) && s.InCombat;

    /// <summary>E20 owner item 7 (rule original-front-natural-regen-v1): every 3 s server tick, out of combat HP +10 % max and MP +10 % max,
    /// in combat HP +1 % max (MP in combat stays the job's own rule: ManaPerThreeSeconds / Umbral Ice / Astral Fire, never doubled).
    /// Replaces the instant rest-to-full of living members on this route. Owner-stated rates (2026-12-08), not a sheet value.</summary>
    public bool NaturalRegen { get; init; }
    /// <summary>Owner 2026-12-08 (draft cancelled, original behaviour): movement interrupts a hard cast and a hard cast cannot start
    /// while moving (CombatRules.MovementInterruptsHardcasts), instead of the V3.1 Roguelike adaptation "hardcasts continue while
    /// moving at 45 % speed" (thm.elemental_aspects movementPolicy). Off by default (historical checks).</summary>
    public bool OriginalCastMovement { get; init; }
    /// <summary>E22 (owner 2026-12-08): the planner takes its damage choices from the jobs' spec rotations (CombatRules.SpecRotations,
    /// data/jobs/spec-rotations). Off by default (historical checks).</summary>
    public bool SpecRotations { get; init; }
    public const string NaturalRegenRule = "original-front-natural-regen-v1";
    /// <summary>E21: in-combat MP per 3 s for every class (owner value), replaced (not added to) by the job's own MP rule.</summary>
    public const int InCombatManaBaseline = 200;
    /// <summary>E20 owner item 8: a downed human waits for a raise or the client's return-to-home-point (no automatic revive in place).
    /// Downed companions are still stood up after the fight (改編: AI allies are recruited help, they do not walk back).</summary>
    public bool HumanAwaitsReturn { get; init; }
    /// <summary>E21 <see cref="FieldOutputParity"/> (original-front-class-output-parity-v1): per-job output factor for every field actor
    /// (player and AI companions alike). Null = 1.</summary>
    public FieldOutputParity? OutputParity { get; init; }

    /// <summary>E21 original-front-weakness-output-v1: the host's 衰弱/瀕死 output scale for a character in the field. False when not present.</summary>
    public bool SetConditionScale(string characterId, double scale) =>
        sessions.TryGetValue(characterId, out var s) && s.World.SetOutputScale(s.Id, condition: scale);

    /// <summary>E20: stand the downed human up (return to the home point / test aid): full HP and MP. Returns false when not downed.</summary>
    public bool ReviveHuman(string characterId, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || !s.World.TryGetActor(s.Id, out _, out var hp, out _) || hp > 0) return false;
        s.World.RestoreActor(s.Id);
        s.DownSince = -1; s.AggroImmuneUntil = tick + AggroImmunityTicks;
        return true;
    }

    /// <summary>E20: whether the human is downed (HP 0) in the field.</summary>
    public bool HumanDown(string characterId) =>
        sessions.TryGetValue(characterId, out var s) && s.World.TryGetActor(s.Id, out _, out var hp, out _) && hp <= 0;

    /// <summary>Recreate the session for a character that belongs in the field (restart, return from an instance, idle reconnect).</summary>
    public void Resume(CharacterView profile, long tick)
    {
        if (sessions.ContainsKey(profile.Career.CharacterId)) return;
        var career = profile.Career;
        // The saved field position, else the field of the active field run ("field.<territory>"), else the lowest served field.
        var territory = career.TownLocation is { } at && fields.ContainsKey(at.TerritoryId) ? at.TerritoryId
            : profile.Run is { Mode: RunMode.Field } fieldRun && fieldRun.DungeonId.StartsWith("field.", StringComparison.Ordinal) &&
              int.TryParse(fieldRun.DungeonId["field.".Length..], out var runField) && fields.ContainsKey(runField) ? runField
            : fields.Keys.Min();
        var field = fields[territory].Value;
        Vector3? feet = null; var facing = 0.0;
        if (career.TownLocation is { } saved && saved.TerritoryId == territory)
        {
            feet = FieldTerritory.Stand(field.Map.Collision, new Vector3((float)saved.X, (float)saved.Y, (float)saved.Z), 1f, 6f);
            facing = saved.Facing;
        }
        if (feet is null)
        {
            // No usable saved point: the lowest grounded PopRange.
            if (field.GroundedPops.Count == 0) throw new RuleException("field-arrival-unavailable", territory.ToString());
            var arrival = field.GroundedPops.OrderBy(p => p.Key).First();
            feet = arrival.Value; facing = field.Map.Pops[arrival.Key].Facing;
        }
        var run = profile.Run is { Mode: RunMode.Field, Phase: RunPhase.Active } active ? active : null;
        Start(career, field, feet.Value, facing, tick, run);
    }

    private void Start(Career career, FieldTerritory field, Vector3 feet, double facing, long tick, RunState? adopt, string? buildId = null,
        bool companions = true, QuestBattleRun? battle = null)
    {
        var passive = CheckArtisanVisit(career, field, adopt, buildId, battle);
        if (sessions.ContainsKey(career.CharacterId)) Leave(career.CharacterId, "re-enter", tick);
        var owner = career.OwnerId; var id = career.CharacterId;
        var nonce = NonceSource?.Invoke() ?? Guid.NewGuid().ToString("N")[..12];
        var run = adopt;
        if (run is null)
        {
            if (career.ActiveRunId is not null) throw new RuleException("field-unavailable", "請先結束目前的戰鬥。");
            var build = passive ? ArtisanField.VisitId : buildId ?? BuildFor(career);
            // Deterministic replays restart their seed sequence after a new process.
            // The revision separates visits in the same durable history while retaining
            // the requested random seed and the production Guid operation format.
            var visit = "field-" + field.Map.TerritoryId + "-" + nonce;
            if (NonceSource != null) visit += "-r" + runs.Revision.ToString("x", System.Globalization.CultureInfo.InvariantCulture);
            run = runs.EnterFieldRun(new Operation(visit, owner, id), field.FieldId, build,
                StableSeed(id + "\0" + nonce), LevelSync.GetValueOrDefault(field.Map.TerritoryId)).Run!;
        }
        var geometry = new PcbCombatGeometry(field.Map.Collision, Vector3.Zero) { Regions = field.Regions };
        var world = new CombatWorld(catalog, geometry: geometry, rules: OriginalCastMovement || SpecRotations ? new CombatRules(MovementInterruptsHardcasts: OriginalCastMovement, SpecRotations: SpecRotations,
            OriginalLimitBreak: SpecRotations) : null) { AutoAttacks = AutoAttacks, LimitBreakArea = !(OriginalCastMovement || SpecRotations) || field.Map.Kind == "instance" };   // E22 (owner 2026-12-08: LB only inside duties): none in the open field on the original-client route
        var held = HeldPlacements.TryGetValue(field.Map.TerritoryId, out var h) ? h : null;
        var monsters = field.Spawns.Select(spawn => held?.Contains(spawn.InstanceId) == true
            ? new Monster { Spawn = spawn, Position = spawn.Home, Facing = spawn.Facing, Health = 0, State = MonsterState.Dead, RespawnAt = long.MaxValue, Held = true }
            : new Monster { Spawn = spawn, Position = spawn.Home, Facing = spawn.Facing, Health = spawn.Template.MaxHealth,
                State = spawn.IsStaticCover ? MonsterState.StaticCover : MonsterState.Idle }).ToArray();
        var session = new Session { Id = id, Owner = owner, Name = career.DisplayName, JobId = run.JobId, RunId = run.Id, Nonce = nonce,
            Territory = field, World = world, Defeats = new(id, world), Monsters = monsters, ById = monsters.ToDictionary(m => m.Spawn.Id, StringComparer.Ordinal),
            Feet = feet, Facing = facing, LastSeen = tick, LastSaveTick = tick, Unsaved = true, PeaceSince = tick, Random = StableSeed(nonce) | 1, Battle = battle };
        session.Sastasha = SastashaEncounter.Bind(session);
        session.Thunder = ThunderEncounter.Bind(session);
        session.MoogleDuty = MoogleDutyEncounter.Bind(session);
        session.Leviathan = LeviathanEncounter.Bind(session);
        var profile = runs.GetCharacter(owner, id);
        AddActor(world, profile, ToCombat(feet), false);
        world.SetAutoCast(id, career.AutoBattle);
        session.LoadingUntil = ClientLoadingHold ? tick + LoadingHoldTicks : tick;
        sessions[id] = session;
        session.InsideExit = InsideExit(session)?.InstanceId;
        session.ExitArmed = session.InsideExit is null;
        if (companions && career.FieldCompanions) AddCompanions(session, run, tick);
        Persist(session, tick, force: true);
        territories.Prefetch(field.Map);
    }

    /// <summary>End the visit: field runs end (career XP was already credited per kill), the position is kept.</summary>
    public void Leave(string characterId, string reason, long tick, TownLocation? destination = null)
    {
        if (!sessions.Remove(characterId, out var session)) return;
        session.Battle?.Contest?.Cancel();
        RemoveMoogle(session);
        if (destination is null) Persist(session, tick, force: true);
        foreach (var companion in session.Companions) EndRun(companion.Owner, companion.Id, "companion-" + reason);
        EndRun(session.Owner, session.Id, reason);
        if (destination is not null) runs.SaveTownLocation(session.Owner, session.Id, destination);
    }

    /// <summary>Drop the session but keep the field run (idle or disconnect); the next state request resumes it.</summary>
    public void Suspend(string characterId, long tick)
    {
        if (!sessions.Remove(characterId, out var session)) return;
        session.Battle?.Contest?.Cancel();
        RemoveMoogle(session);
        Persist(session, tick, force: true);
        foreach (var companion in session.Companions) EndRun(companion.Owner, companion.Id, "companion-suspend");
    }

    private void EndRun(string owner, string id, string reason)
    {
        try
        {
            var profile = runs.GetCharacter(owner, id);
            if (profile.Run is { Mode: RunMode.Field } run)
                runs.EndFieldRun(ServerOperation(owner, id, "end-field-" + run.Id), run.Id);
        }
        catch (RuleException) { }
    }

    private string BuildFor(Career career)
    {
        var job = career.SelectedJobId;
        if (career.LastBuildId is { } last && catalog.Builds.FirstOrDefault(b => b.Id == last) is { } remembered && remembered.JobIds.Contains(job))
            return remembered.Id;
        return catalog.Builds.First(build => build.JobIds.Contains(job)).Id;
    }

    /// <summary>E24 level sync: the original keeps the worn gear under a duty sync (its item level is capped), so the gear filter uses the
    /// career level, not the synced run level; without a sync both are the same. Item-level capping itself is not modelled (OPEN).</summary>
    private int GearLevel(CharacterView profile, RunState run) => run.LevelCap > 0 ? Math.Max(run.PermanentLevelAtEntry, runs.PermanentLevel(profile.Career, run.JobId)) : run.PermanentLevelAtEntry;

    /// <summary>Main-hand weapon power and readiness of a character for its run (same filter as <see cref="AddActor"/>).</summary>
    private (int Power, bool Ready) WeaponOf(CharacterView profile, RunState run)
    {
        var mainHand = profile.Career.Equipment.TryGetValue("weapon", out var itemId) && equipment.TryGetValue(itemId, out var item) &&
            item.Slot == "weapon" && item.RequiredLevel <= GearLevel(profile, run) && profile.Career.OwnedEquipment.Contains(item.Id) ? item : null;
        if (mainHand is not null)
            return mainHand.SupportsJob(run.JobId) ? (mainHand.WeaponPower, true) : (0, false);
        var power = runs.EquippedFieldWeaponPower(profile.Career, run.JobId, GearLevel(profile, run));
        return (power, power > 0);
    }

    private void AddActor(CombatWorld world, CharacterView profile, CombatPoint position, bool ai, (int Power, bool Ready)? mirrorWeapon = null)
    {
        var run = profile.Run ?? throw new InvalidOperationException("A field actor requires an active run.");
        var worn = profile.Career.Equipment.Where(slot => equipment.TryGetValue(slot.Value, out var item) &&
            item.Slot == slot.Key && item.RequiredLevel <= GearLevel(profile, run) && profile.Career.OwnedEquipment.Contains(item.Id) &&
            (item.Slot == "weapon" || item.AllowedJobs == null || item.AllowedJobs.Contains(run.JobId))).Select(slot => equipment[slot.Value]).ToArray();
        // Players and mirrored companions use the same validated weapon source.
        var (power, ready) = mirrorWeapon ?? WeaponOf(profile, run);
        var bonus = worn.Sum(item => item.BonusHealth);
        world.AddActor(profile.Career.CharacterId, run, position, ai, Math.Clamp(bonus, 0, 10000), power,
            worn.Sum(item => item.PhysicalDefense), worn.Sum(item => item.MagicalDefense), ready);
        // E21 original-front-player-hp-v2 (owner: one max HP everywhere, from the original formula): the real level HP replaces the
        // 1000 + gear the content was tuned against; CombatWorld scales incoming damage and potency heals by real / tuned.
        if (LevelHealth is { } levelHealth && levelHealth(run.JobId, run.PermanentLevelAtEntry) is > 0 and var real)
            world.SetRealMaxHealth(profile.Career.CharacterId, real);
        if (OutputParity?.For(run.JobId) is { } parity && parity != 1) world.SetOutputScale(profile.Career.CharacterId, parity: parity);
    }

    /// <summary>Same roster as dungeon companions (AuthorityHost.AddCompanions ids), one per missing light-party role.</summary>
    /// <summary>E11 (rule field-companion-choice-v1, implementation_choice): the owner names the companions' jobs at recruit time
    /// ("recruit PLD SCH NIN"); each must be a job with a build, at most 3, not the leader's own track. A promoted job above the
    /// leader's level plays its base class (the planner's level rule). Everything else is the planner's (level sync, gear rule).</summary>
    private List<CompanionPlan> ChosenPlans(IReadOnlyList<string> jobs, RunState leaderRun)
    {
        var level = Math.Clamp(leaderRun.PermanentLevelAtEntry, 1, 100);
        var plans = new List<CompanionPlan>();
        foreach (var raw in jobs)
        {
            var job = catalog.Jobs.FirstOrDefault(j => string.Equals(j.Id, raw, StringComparison.OrdinalIgnoreCase))
                ?? throw new RuleException("unknown-job", "unknown companion job " + raw);
            if (job.BaseJobId is { } b && job.PromotionLevel > level) job = catalog.Job(b);
            if (catalog.ProgressionTrack(job.Id) == catalog.ProgressionTrack(leaderRun.JobId))
                throw new RuleException("same-job", "a companion cannot play the leader's own job " + job.Id);
            var build = catalog.Builds.FirstOrDefault(x => x.JobIds.Contains(job.Id)) ?? throw new RuleException("no-build", "no build for " + job.Id);
            plans.Add(new CompanionPlan(job.PartyRole, job.Id, build.Id, level, "mirror-leader"));
        }
        return plans;
    }

    private void AddCompanions(Session session, RunState leaderRun, long tick, IReadOnlyList<string>? chosenJobs = null,
        IReadOnlyList<CompanionPlan>? dutyPlans = null)
    {
        if (leaderRun.BuildId == ArtisanField.VisitId) return;
        var aiOwner = "companions-" + session.Owner;
        var roles = new List<string> { "tank", "healer", "damage", "damage" };
        roles.Remove(catalog.Job(leaderRun.JobId).PartyRole);
        // CompanionPlanner: jobs complement the leader, level sync to the leader, promoted job at its level, gear "mirror-leader".
        var plans = dutyPlans ?? (chosenJobs is { Count: > 0 } ? ChosenPlans(chosenJobs, leaderRun)
            : CompanionPlanner.PlanRoles(catalog, leaderRun.JobId, leaderRun.PermanentLevelAtEntry, roles));
        var leaderWeapon = WeaponOf(runs.GetCharacter(session.Owner, session.Id), leaderRun);
        var legacyIds = Enumerable.Range(0, 3).Select(slot => "companion-" + StableId(session.Id + ":" + slot)).ToArray();
        var careers = runs.ListCharacters(aiOwner).ToDictionary(c => c.CharacterId);
        var used = new HashSet<string>(StringComparer.Ordinal);
        var names = careers.Values.Select(c => c.DisplayName).Append(session.Name).ToHashSet(StringComparer.Ordinal);
        var rosterIds = legacyIds.Concat(new[] { "tank:0", "tank:1", "healer:0", "healer:1", "damage:0", "damage:1", "damage:2", "damage:3" }
            .Select(slot => "companion-" + StableId(session.Id + ":" + slot)));
        var kept = CompanionPlanner.KeepRosterJobs(plans, careers, rosterIds, used);
        for (var index = 0; index < plans.Count; index++)
        {
            var plan = plans[index];
            var role = plan.Role;
            // E11: a chosen job gets its own operation ids (the run+nonce ids already hold the default plan's payload after an earlier
            // "recruit" in the same field run: "operation ID reused with another payload"); the default path keeps its ids
            var chosenSuffix = dutyPlans != null || chosenJobs is { Count: > 0 } ? "-chosen-" + plan.JobId : "";
            var roleSlot = plans.Take(index).Count(other => other.Role == role);
            var roleId = "companion-" + StableId(session.Id + ":" + role + ":" + roleSlot);
            var id = kept[index] ?? legacyIds.Prepend(roleId).FirstOrDefault(candidate => !used.Contains(candidate) &&
                careers.TryGetValue(candidate, out var c) && catalog.Job(c.SelectedJobId).PartyRole == role)
                ?? (index < legacyIds.Length && !careers.ContainsKey(legacyIds[index]) && !used.Contains(legacyIds[index]) ? legacyIds[index] : roleId);
            // A slot id already taken by a kept companion of another plan: the next free slot of the role.
            if (kept[index] is null && used.Contains(id)) id = Enumerable.Range(0, 8).Select(slot => "companion-" + StableId(session.Id + ":" + role + ":" + slot)).First(candidate => !used.Contains(candidate));
            used.Add(id);
            try
            {
                if (!careers.ContainsKey(id))
                {
                    var starter = catalog.Job(plan.JobId).BaseJobId ?? plan.JobId;
                    // Project name pool; when an owner's companions use it all up, the pool repeats with a number (never fails the visit).
                    var pool = new[] { "璃奈", "蘇恩", "梅爾", "洛恩", "艾妲", "席諾", "希露", "瑟雅", "米娜", "艾洛", "希里", "奈亞", "洛伊" };
                    var name = pool.Concat(Enumerable.Range(2, 99).SelectMany(k => pool.Select(n => n + k))).First(n => !names.Contains(n));
                    names.Add(name);
                    runs.CreateCharacter(ServerOperation(aiOwner, id, "create"), starter, name);
                }
                var profile = runs.GetCharacter(aiOwner, id);
                if (profile.Run is { } existing)
                {
                    if (existing.Mode == RunMode.Field) runs.EndFieldRun(ServerOperation(aiOwner, id, "end-field-" + existing.Id), existing.Id);
                    else
                    {
                        if (existing.Phase == RunPhase.Active) runs.FailRun(ServerOperation(aiOwner, id, "abandon-" + existing.Id));
                        runs.SettleRun(ServerOperation(aiOwner, id, "settle-" + existing.Id), existing.Id);
                    }
                    profile = runs.GetCharacter(aiOwner, id);
                }
                runs.ApplyCompanionPlan(ServerOperation(aiOwner, id, "companion-plan-" + session.RunId + "-" + session.Nonce + chosenSuffix), plan);
                // E18 (e16-s152a/b, MEASURED): a save that already holds this deterministic run (fixed OF_FIELD_NONCE + a state copied
                // from an earlier session in the same field run) refused every companion with run-id-already-used, so no ally joined.
                // The visit gets the next free attempt id instead; the first attempt keeps the old id, so existing saves are unchanged.
                for (var attempt = 0; ; attempt++)
                {
                    try
                    {
                        profile = runs.EnterFieldRun(ServerOperation(aiOwner, id, "field-companion-" + session.RunId + "-" + session.Nonce + chosenSuffix +
                            (attempt == 0 ? "" : "-again-" + attempt)), session.Territory.FieldId, plan.BuildId, StableSeed(id + session.Nonce),
                            LevelSync.GetValueOrDefault(session.Territory.Map.TerritoryId));
                        // E19 (work/e19/re-s152): a second recruit in the same session reused the attempt-1 id; the store replayed that
                        // receipt and handed back the run that had already ended at the first dismissal (no drafts/EXP afterwards). An entry
                        // whose run is not active is taken as a replay and the next attempt id is used.
                        if (profile.Run is not { Phase: RunPhase.Active } && attempt < 16)
                        { Console.WriteLine($"COMPANION {id} attempt {attempt} replayed an ended run; trying the next id"); continue; }
                        if (attempt > 0) Console.WriteLine($"COMPANION {id} field run id reused in the save; entered with attempt {attempt}");
                        break;
                    }
                    catch (RuleException error) when (error.Code == "run-id-already-used" && attempt < 16) { }
                }
                var slot = session.Companions.Count;
                AddActor(session.World, profile, ToCombat(FollowPoint(session, slot, true) ?? session.Feet), true, leaderWeapon);
                session.World.SetAutoPilot(id, false);
                session.Companions.Add(new Companion { Id = id, Owner = aiOwner, Name = profile.Career.DisplayName, JobId = profile.Run!.JobId, Slot = slot });
            }
            catch (Exception error) when (error is RuleException or ArgumentException)
            {
                if (dutyPlans != null)
                {
                    EndRun(aiOwner, id, "duty-recruit-failed");
                    throw;
                }
                session.Status = "companion-unavailable: " + error.Message;
                Console.WriteLine($"COMPANION unavailable {plan.JobId} ({plan.Role}): {error.Message} at {error.StackTrace?.Split((char)10).Skip(1).Take(3).Aggregate("", (x, y) => x + " | " + y.Trim())}");   // E11: was silent
            }
        }
    }

    // -------------------------------------------------------------------------------------------- commands
    /// <summary>Handle a command for a character standing in a field world. False when the kind is not a field command.</summary>
    public bool Command(Career career, Operation operation, string kind, JsonElement args, long tick, out object? result)
    {
        result = null;
        if (!sessions.TryGetValue(career.CharacterId, out var s)) return false;
        s.LastSeen = tick;
        var human = s.Id;
        if (kind is "territory-ready" or "client-ready")
        {
            // The client finished loading the territory: the character becomes present now (movement, aggro, commands).
            s.LoadingUntil = Math.Min(s.LoadingUntil, tick);
            s.Dx = s.Dz = s.Dy = 0;
            result = new { status = "ready", tick };
            return true;
        }
        if (tick < s.LoadingUntil)
        {
            // Loading hold: movement intents sent before or during the territory change are dropped (no carried move);
            // fighting commands wait until the client is ready.
            if (kind is "territory-move" or "town-move" or "field-move" or "move") { s.Dx = s.Dz = s.Dy = 0; result = new { status = "loading", until = s.LoadingUntil }; return true; }
            if (kind is "territory-target" or "target" or "territory-engage" or "field-engage" or "ability" or "jump")
                throw new RuleException("field-loading", "區域載入中。");
        }
        if (ArtisanField.Supports(s.JobId) && kind is "territory-engage" or "field-engage" or "ability" or "burst"
            or "autocast" or "field-auto" or "territory-auto" or "territory-companions" or "territory-target" or "target")
            throw new RuleException("artisan-no-combat", "Equip a combat weapon first.");
        switch (kind)
        {
            case "territory-move":
            case "town-move":
            case "field-move":
            case "move":
            {
                if (!double.IsFinite(args.Number("x")) || !double.IsFinite(args.Number("z"))) throw new RuleException("invalid-arguments", "x/z");
                s.Dx = Math.Clamp(args.Number("x"), -1, 1); s.Dz = Math.Clamp(args.Number("z"), -1, 1);
                var y = Math.Clamp(args.Number("y"), -1, 1);
                if (y != 0 && !CanFly(career, s)) y = 0;
                s.Dy = y;
                s.InputUntil = tick + InputTicks;
                return true;
            }
            case "territory-target":
            case "target":
            case "territory-engage":
            case "field-engage":
            {
                var targetId = args.OptionalString("targetId");
                if (kind is "territory-engage" or "field-engage" && targetId is null)
                    targetId = s.Visible.Where(m => m.State is MonsterState.Idle or MonsterState.Engaged)
                        .OrderBy(m => Planar(m.Position, s.Feet)).FirstOrDefault(m => Planar(m.Position, s.Feet) <= TargetRadius && SameLevelGround(s, m))?.Spawn.Id
                        ?? throw new RuleException("no-target-nearby", "附近沒有可交戰的怪物。");
                if (targetId is null) { s.World.SetTarget(human, null); result = new CombatCommandResult(true, "accepted"); return true; }
                if (!s.ById.TryGetValue(targetId, out var monster) || monster.State is MonsterState.Dead or MonsterState.Returning or MonsterState.StaticCover)
                    throw new RuleException("invalid-living-target", targetId);
                if (Planar(monster.Position, s.Feet) > TargetRadius) throw new RuleException("target-out-of-range", targetId);
                if (s.Mount != 0 || s.MountCall is not null) Dismount(s, tick);
                if (s.Altitude > 0.01) throw new RuleException("flying", "請先降落。");
                if (monster.State == MonsterState.Idle)
                {
                    if (!career.AutoBattle && kind is "territory-target" or "target")
                    {
                        // Auto-engage off: selecting does not start a fight (a manual ability on it does).
                        result = new CombatCommandResult(true, "selected-idle");
                        return true;
                    }
                    Engage(s, monster, human, tick);
                }
                result = s.World.SetTarget(human, targetId);
                return true;
            }
            case "ability":
            {
                var targetId = args.OptionalString("targetId");
                if (targetId is not null && s.ById.TryGetValue(targetId, out var monster))
                {
                    if (monster.State == MonsterState.StaticCover) throw new RuleException("invalid-living-target", targetId);
                    if (monster.State == MonsterState.Idle && s.Mount == 0 && s.Altitude <= 0.01 &&
                        Planar(monster.Position, s.Feet) <= TargetRadius)
                        Engage(s, monster, human, tick);
                }
                CombatPoint? destination = args.TryGetProperty("x", out _) && args.TryGetProperty("z", out _)
                    ? new CombatPoint(args.Number("x"), args.Number("z")) : null;
                var response = s.World.RequestAbility(human, args.RequiredString("abilityId"), targetId, destination);
                if (!response.Accepted) throw new RuleException(response.Reason, response.Reason);
                result = response;
                return true;
            }
            case "burst":
            {
                var policy = args.RequiredString("policy");
                policy = policy switch { "on-cooldown" => "cooldown", "situational" => "contextual", _ => policy };
                if (policy is not ("cooldown" or "contextual" or "manual")) throw new RuleException("invalid-burst-policy", policy);
                s.World.SetBurstPolicy(human, policy);
                return true;
            }
            case "autocast":
            case "field-auto":
            case "territory-auto":
            {
                var profile = runs.SetAutoBattle(operation, args.Boolean("enabled", true));
                s.World.SetAutoCast(human, profile.Career.AutoBattle);
                result = profile;
                return true;
            }
            case "territory-companions":
            {
                var enabled = args.Boolean("enabled", true);
                var chosen = args.OptionalString("jobs") is { Length: > 0 } js ? js.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries) : null;
                if (chosen is { Length: > 3 })
                    throw new RuleException("party-size-unsupported", "Field recruitment allows up to three companions.");
                if (s.FullDutyParty is { Phase: DutyPhase.Entered or DutyPhase.Cleared })
                {
                    if (!enabled || chosen is { Length: > 0 })
                        throw new RuleException("duty-party-locked", "Leave the duty before changing its party.");
                    result = runs.GetCharacter(s.Owner, s.Id);
                    return true;
                }
                s.AwaitingDutyParty = false;
                s.FullDutyParty = null;
                var profile = runs.SetFieldCompanions(operation, enabled);
                if (!enabled)
                {
                    // A repeated "off" is a no-op. The host replays this setting
                    // when toggling auto combat. Only a real dismissal ends threat.
                    if (s.Companions.Count==0) { result=profile; return true; }
                    foreach (var companion in s.Companions.ToArray())
                    {
                        foreach (var m in s.Engaged) s.World.RemoveEnemy(m.Spawn.Id, "companion-left");
                        s.World.RemoveActor(companion.Id);
                        EndRun(companion.Owner, companion.Id, "companion-dismissed");
                    }
                    s.Companions.Clear();
                    foreach (var m in s.Engaged.ToArray()) Disengage(s, m, tick, "companions-dismissed");
                }
                else if (s.Companions.Count == 0)
                {
                    AddCompanions(s, runs.GetCharacter(s.Owner, s.Id).Run!, tick, chosen);
                }
                result = profile;
                return true;
            }
            case "territory-mount":
            case "field-mount":
            {
                if (s.InCombat) throw new RuleException("in-combat", "戰鬥中無法召喚坐騎。");
                var mountId = args.OptionalId("mountId") ?? travel.Book.Mounts.Where(m => career.MainScenario.CompletedQuestIds.Contains(m.UnlockQuestId))
                    .Select(m => m.Id).DefaultIfEmpty(0).First();
                var ride = travel.Book.Mounts.FirstOrDefault(m => m.Id == mountId);
                if (ride is null || !career.MainScenario.CompletedQuestIds.Contains(ride.UnlockQuestId))
                    throw new RuleException("mount-locked", "此坐騎尚未解鎖。");
                if (s.Mount == ride.Id || s.MountCall?.MountId == ride.Id) return true;
                if (s.Altitude > 0.01) throw new RuleException("flying", "請先降落。");
                s.Mount = 0;
                // Installed TC Action 4 has Cast100ms=10: same summoning time as the legacy field.
                s.MountCall = new MountCall(ride.Id, tick, tick + travel.Book.CallCast100ms * 6L);
                return true;
            }
            case "territory-dismount":
            case "field-dismount":
                if (s.Altitude > 0.01) throw new RuleException("flying", "請先降落。");
                Dismount(s, tick);
                return true;
            case "jump":
            {
                if (s.Mount != 0 && args.Boolean("automaticTakeoff", false) || s.Mount != 0 && s.Altitude <= 0.01 && CanFlyMount(career, s))
                {
                    if (!CanFlyMount(career, s)) throw new RuleException("flight-locked", "尚未解鎖飛行。");
                    s.Altitude = Math.Max(s.Altitude, 0.2);
                    return true;
                }
                if (s.Mount != 0) return true;
                var jump = s.World.Jump(human);
                if (!jump.Accepted) throw new RuleException(jump.Reason, jump.Reason);
                result = jump;
                return true;
            }
            case "field-leave":
            case "territory-leave":
            {
                if (s.InCombat) throw new RuleException("in-combat", "戰鬥中無法離開。");
                var back = TownArrival(s.Territory) ?? throw new RuleException("field-unavailable", "沒有可返回的城鎮。");
                Leave(s.Id, "leave", tick, back);
                return true;
            }
            case "field-boarding":
            case "field-board":
                throw new RuleException("solo-field", "單人野外沒有共乘。");
            case "field-hunt":
                throw new RuleException("field-unavailable", "野外怪物就在附近：直接選取或走近即可交戰。");
            default:
                return false;
        }
    }

    private bool CanFlyMount(Career career, Session s) =>
        s.Mount != 0 && travel.Book.Mounts.FirstOrDefault(m => m.Id == s.Mount)?.Flight == true &&
        travel.Flight.Progress(career, s.Territory.Map.TerritoryId).Unlocked;
    private bool CanFly(Career career, Session s) => s.Altitude > 0.01 && CanFlyMount(career, s);

    private void Dismount(Session s, long tick)
    {
        s.MountCall = null;
        if (s.Mount == 0) return;
        s.Mount = 0;
        s.Altitude = 0;
        s.Grounded = true;
        s.World.PlaceActor(s.Id, ToCombat(s.Feet));
    }

    // -------------------------------------------------------------------------------------------- tick
    public void Tick(long tick)
    {
        foreach (var s in sessions.Values.ToArray())
        {
            if (tick - s.LastSeen > IdleTicks && !s.InCombat) { Suspend(s.Id, tick); continue; }
            TickSession(s, tick);
        }
    }

    private void TickSession(Session s, long tick)
    {
        s.Ticks++;
        s.Defeats.Expire(tick);
        var w = s.World;
        if (tick > s.InputUntil || tick < s.LoadingUntil) s.Dx = s.Dz = s.Dy = 0;
        if (s.MountCall is { } call && tick >= call.CompletesAt) { s.Mount = call.MountId; s.MountCall = null; }
        var length = Math.Sqrt(s.Dx * s.Dx + s.Dz * s.Dz);
        var wasMoving = s.Moved;
        s.Moved = false;
        w.TryGetActor(s.Id, out _, out var humanHealth, out _);
        var humanDown = humanHealth <= 0;
        if (s.Ruby!=null)
        {
            s.Dx=s.Dz=s.Dy=0;
            if (humanDown) s.Ruby=null;
        }
        if (s.Mount != 0 && !humanDown)
        {
            // Mounted: the shared mover at the mount's ground speed tier, or the bounded flight model.
            w.SetMoveInput(s.Id, 0, 0);
            if (length > 1e-6) s.Facing = Math.Atan2(s.Dx, s.Dz);
            var mover = s.Territory.Map.Collision.Mover;
            var settled = false;
            if (s.Altitude > 0.01) { Fly(s, length, tick); s.Grounded = true; }
            else if (length > 1e-6)
            {
                var ride = travel.Book.Mounts.First(m => m.Id == s.Mount);
                var step = MountSpeed(ride.GroundSpeedTier) / CombatWorld.TicksPerSecond / Math.Max(1, length);
                var moved = mover.Move(s.Feet, new Vector3((float)(s.Dx * step), 0, (float)(s.Dz * step)));
                if (MathF.Abs(moved.Position.X - s.Feet.X) + MathF.Abs(moved.Position.Z - s.Feet.Z) > 1e-5f) { s.Feet = moved.Position; s.Moved = true; }
                else if (MathF.Abs(moved.Position.Y - s.Feet.Y) > 1e-5f) { s.Feet = moved.Position; settled = true; } // mid-air, blocked sideways
                s.Grounded = moved.Grounded;
            }
            else if (!s.Grounded)
            {
                // Mid-descent with no input: continue the step-down at the mount's step (Y-only and small sideways changes).
                var ride = travel.Book.Mounts.First(m => m.Id == s.Mount);
                var settle = mover.Settle(s.Feet, mover.Settings.DescentSlope * (float)(MountSpeed(ride.GroundSpeedTier) / CombatWorld.TicksPerSecond));
                settled = Vector3.DistanceSquared(settle.Position, s.Feet) > 1e-10f;
                if (settled) s.Feet = settle.Position;
                s.Grounded = settle.Grounded || !settled;
                if (s.Grounded) s.Unsaved = true;
            }
            if (s.Moved || settled) w.PlaceActor(s.Id, ToCombat(s.Feet));
        }
        else if (!humanDown) w.SetMoveInput(s.Id, s.Dx, s.Dz);
        SteerCompanions(s, tick);
        if (s.Guard != null) SteerMoogle(s);
        var before = s.Feet;
        w.Advance();
        s.Thunder?.Update(this, s, tick);
        ReportPractice(s);
        if (s.Mount == 0 && w.TryGetActor(s.Id, out var at, out _, out _))
        {
            var feet = ToWorld(at);
            if (MathF.Abs(feet.X - before.X) + MathF.Abs(feet.Z - before.Z) > 1e-5f) { s.Moved = true; s.Facing = Math.Atan2(feet.X - before.X, feet.Z - before.Z); }
            s.Feet = feet;
        }
        if (s.Guard != null) ObserveMoogle(s, out _, out _);
        if (s.Moved) s.Unsaved = true;
        UpdateMonsters(s, tick);
        s.MoogleDuty?.Advance(this, s, tick);
        UpdateCombatState(s, tick);
        if (s.Battle is not null) UpdateBattle(s, tick);
        // Saves wait until a mounted body is grounded again (a stop mid-descent is never stored in the air).
        if (s.Grounded && ((wasMoving && !s.Moved) || (s.Moved && tick - s.LastSaveTick >= SaveWhileMovingTicks) || (s.Unsaved && !s.Moved && s.Mount != 0))) Persist(s, tick, force: false);
        UpdateExit(s, tick);
    }

    private void Fly(Session s, double length, long tick)
    {
        var collision = s.Territory.Map.Collision;
        var world = collision.World;
        var absolute = s.Feet.Y + (float)s.Altitude;
        var next = s.Feet;
        if (length > 1e-6)
        {
            var step = FlightSpeed / CombatWorld.TicksPerSecond / Math.Max(1, length);
            var x = Math.Clamp(s.Feet.X + (float)(s.Dx * step), world.OriginX + 1, world.OriginX + world.CellsX * world.CellSize - 1);
            var z = Math.Clamp(s.Feet.Z + (float)(s.Dz * step), world.OriginZ + 1, world.OriginZ + world.CellsZ * world.CellSize - 1);
            // Terrain higher than the flight height (minus clearance) blocks; the body never goes below the ground.
            if (world.TryGetGround((float)x, (float)z, absolute + 200, absolute - 400, collision.Mover.Settings.MinStandNormalY, out var top, out _) &&
                top <= absolute + FlightClearance)
            {
                var ground = world.TryGetGround((float)x, (float)z, absolute + 0.1f, absolute - 400, collision.Mover.Settings.MinStandNormalY, out var below, out _) ? below : top;
                next = new Vector3((float)x, ground, (float)z);
                absolute = Math.Max(absolute, ground + 0.2f);
                s.Moved = true;
            }
        }
        var altitude = Math.Clamp(absolute - next.Y + s.Dy * VerticalSpeed / CombatWorld.TicksPerSecond, 0, MaxAltitude);
        if (altitude < 0.05 && s.Dy < 0) altitude = 0; // landed
        s.Feet = next;
        s.Altitude = altitude;
    }

    private void SteerCompanions(Session s, long tick)
    {
        var w = s.World;
        var riding = s.Mount != 0;
        var fight = CompanionsMayFight(s, tick);
        foreach (var companion in s.Companions)
        {
            if (!w.TryGetActor(companion.Id, out var position, out var health, out _)) continue;
            if (fight && health > 0 && !riding)
            {
                if (CompanionFormation && (s.Thunder?.Priority(s) ?? KeptTarget(s, companion) ?? SpreadTarget(s) ?? FightTarget(s)) is { } foe)
                {
                    // E6 formation (implementation_choice, see CompanionFormation): own stand point and target, auto-cast on
                    if (!companion.Fighting || w.TargetOf(companion.Id) != foe.Id) w.SetTarget(companion.Id, foe.Id);
                    if (!companion.Fighting) { w.SetAutoPilot(companion.Id, false); w.SetAutoCast(companion.Id, true); companion.Fighting = true; }
                    var at = ToWorld(position);
                    // E19 (rule companion-strand-recover-v1, implementation_choice; work/e19/re-s152 analysis of e18-s152a/b/c): a fighting
                    // companion whose height differs from the player's by more than StrandHeight m (a lower collision layer the straight
                    // SetMoveInput walk dropped it onto, x~171 y~-40 in 152) or that is more than StrandPlanar m away for StrandSeconds is
                    // placed back at its follow slot. Before, it stood within auto reach but without line of sight: autos only, no skills.
                    var stranded = Math.Abs(at.Y - s.Feet.Y) > StrandHeight || Planar(at, s.Feet) > StrandPlanar;
                    if (!stranded) companion.StrandedSince = -1;
                    else if (companion.StrandedSince < 0) companion.StrandedSince = tick;
                    else if (tick - companion.StrandedSince >= (long)(StrandSeconds * CombatWorld.TicksPerSecond) && FollowPoint(s, companion.Slot, true) is { } back)
                    {
                        w.PlaceActor(companion.Id, ToCombat(back));
                        Console.WriteLine($"TIMELINE companion-recover {companion.Id} {companion.JobId} from ({at.X:F1},{at.Y:F1},{at.Z:F1}) to ({back.X:F1},{back.Y:F1},{back.Z:F1}) player y {s.Feet.Y:F1} tick={tick}");
                        companion.StrandedSince = -1;
                        StrandRecoveries++;
                        continue;
                    }
                    Vector3? dodgeSlot = DutyCompanionDodge && !stranded && s.Territory.Map.Kind == "instance"
                        ? FormationPoint(s, companion, at, foe.At) : null;
                    if (dodgeSlot is { } destination && w.TryAvoidGround(companion.Id, ToCombat(destination)))
                    {
                        companion.FormationSampleAt = -1;
                        companion.HoldingRange = false;
                        DutyDodgeTicks++;
                        continue;
                    }
                    // A small formation correction must not interrupt a companion's own cast.
                    // Keep recovery above this guard so an unreachable spot cannot hold the group.
                    if (OriginalCastMovement && !stranded && w.IsCasting(companion.Id))
                    {
                        w.SetMoveInput(companion.Id, 0, 0);
                        FormationCastHolds++;
                        continue;
                    }
                    var spot = dodgeSlot ?? FormationPoint(s, companion, at, foe.At);
                    var gap = Planar(at, spot);
                    if (OriginalCastMovement && !stranded && !MeleeJobs.Contains(companion.JobId) &&
                        s.Territory.Map.Kind == "instance" && HoldCastPosition(s, companion, at, spot, gap, foe.At, s.Feet, tick))
                    {
                        w.SetMoveInput(companion.Id, 0, 0);
                        FormationRangeHolds++;
                    }
                    else if (gap > 0.6f && s.Territory.Map.Kind == "instance" && !stranded)
                        w.MoveToFormation(companion.Id, ToCombat(spot));
                    else if (gap > 0.6f)
                    {
                        var mx = spot.X - at.X; var mz = spot.Z - at.Z; var ml = MathF.Sqrt(mx * mx + mz * mz);
                        w.SetMoveInput(companion.Id, mx / ml, mz / ml, noDrop: true);
                    }
                    else w.SetMoveInput(companion.Id, 0, 0);
                    companion.Facing = Math.Atan2(foe.At.X - at.X, foe.At.Z - at.Z);
                    continue;
                }
                if (!companion.Fighting) { w.SetAutoPilot(companion.Id, true); w.SetAutoCast(companion.Id, true); companion.Fighting = true; }
                continue;
            }
            companion.FormationSampleAt = -1;
            companion.HoldingRange = false;
            if (companion.Fighting) { w.SetAutoPilot(companion.Id, false); companion.Fighting = false; }
            // Holding (field-companion-hold-v1): no auto-casting until the fight is opened; out of combat they rest anyway.
            if (s.InCombat) w.SetAutoCast(companion.Id, false);
            if (health <= 0) continue;
            var goal = FollowPoint(s, companion.Slot, false) ?? s.Feet;
            var here = ToWorld(position);
            var distance = Planar(here, goal);
            if (riding || distance > 25)
            {
                // Companions ride along with the player (and catch up when left far behind): placed at their slot.
                if (distance > 0.3 && FollowPoint(s, companion.Slot, true) is { } stand) w.PlaceActor(companion.Id, ToCombat(stand));
                companion.Facing = s.Facing;
                continue;
            }
            if (distance > 1.2)
            {
                var dx = goal.X - here.X; var dz = goal.Z - here.Z; var len = MathF.Sqrt(dx * dx + dz * dz);
                w.SetMoveInput(companion.Id, dx / len, dz / len, noDrop: true);
                companion.Facing = Math.Atan2(dx, dz);
            }
            else w.SetMoveInput(companion.Id, 0, 0);
        }
    }

    /// <summary>
    /// Original-client route (E6, implementation_choice, owner direction 2026-12-06: allies must visibly fight from their own
    /// positions, never stacked on the player). While fighting, each companion targets the player's target (else the nearest
    /// engaged monster) and walks to its own point: melee jobs 2.2 m from the target on their own side, spread by slot;
    /// ranged and healers on the player's side of the target, 9-12 m out, 30 degrees apart by slot. Movement is the companion's
    /// own walk (SetMoveInput, same speed and collision as before); the combat autopilot is not used for these companions.
    /// Off by default; only Reimagined.OriginalFront turns it on.
    /// </summary>
    // A ranged companion can keep sliding against the edge of an arena while
    // trying to reach a slot behind the boss. Stop chasing that slot after a
    // second without progress. A shifted slot or a distant target resumes pursuit.
    private static bool HoldCastPosition(Session s, Companion c, Vector3 at, Vector3 spot, double gap, Vector3 foe, Vector3 leader, long tick)
    {
        if (gap <= .6f || Planar(at, foe) > 20 || Planar(at, leader) > 20 ||
            c.FormationSampleAt < 0 || Planar(spot,c.FormationSample) > 1.5f)
        {
            c.HoldingRange = false;
            c.FormationSampleAt = gap > .6f ? tick : -1;
            c.FormationSample = spot;
            c.FormationGap = gap;
        }
        // While holding, lack of movement is expected and is not fresh evidence
        // of a blocked route. Retry after the next spell finishes or five seconds,
        // whichever is later. IsCasting above keeps this retry from cancelling it.
        else if (c.HoldingRange)
        {
            if (tick - c.FormationSampleAt >= 5L * CombatWorld.TicksPerSecond)
            {
                c.HoldingRange = false;
                c.FormationSampleAt = tick;
                c.FormationSample = spot;
                c.FormationGap = gap;
            }
        }
        else if (tick - c.FormationSampleAt >= CombatWorld.TicksPerSecond)
        {
            var lift = new Vector3(0,1.5f,0);
            c.HoldingRange = c.FormationGap - gap < .25f &&
                s.Territory.Map.Collision.World.HasLineOfSight(at+lift,foe+lift) &&
                s.Territory.Map.Collision.World.HasLineOfSight(at+lift,leader+lift);
            c.FormationSampleAt = tick;
            c.FormationGap = gap;
        }
        return c.HoldingRange;
    }

    public long FormationRangeHolds { get; private set; }
    public long FormationCastHolds { get; private set; }
    internal bool CompanionFormation { get; set; }
    internal bool DutyCompanionDodge { get; set; } = Environment.GetEnvironmentVariable("OF_DUTY_COMPANION_DODGE") == "1";
    public long DutyDodgeTicks { get; private set; }
    public const float StrandHeight = 4f, StrandPlanar = 35f; public const double StrandSeconds = 1.5;
    public int StrandRecoveries { get; private set; }
    public const string CompanionFormationRule = "original-front-formation-v3";
    private static readonly HashSet<string> TankJobs = new(StringComparer.Ordinal) { "GLA", "PLD", "MRD", "WAR", "DRK", "GNB" };
    public const float TankReach = 1.0f;
    private static readonly HashSet<string> MeleeJobs = new(StringComparer.Ordinal) { "GLA", "PLD", "MRD", "WAR", "PGL", "MNK", "LNC", "DRG", "ROG", "NIN", "DRK", "GNB", "SAM", "RPR", "VPR" };

    /// <summary>E9 (original-front-formation-v2): a fighting companion keeps its living engaged target instead of following every
    /// switch of the player's target, so the player's long casts on another monster are not overkilled by the whole party
    /// (elemental-overkill-guard-v1 picks an unfocused target; E9 offline study: four Fire III casts ended "target-removed").</summary>
    private (string Id, Vector3 At)? KeptTarget(Session s, Companion c)
    {
        var w = s.World;
        if (!c.Fighting || w.TargetOf(c.Id) is not { } aim || !s.ById.TryGetValue(aim, out var kept) || !s.Engaged.Contains(kept)) return null;
        return w.TryGetEnemy(aim, out var p, out var h, out _) && h > 0 ? (aim, ToWorld(p)) : null;
    }

    /// <summary>E10 (original-front-formation-v3, implementation_choice): a companion that needs a new target takes the nearest engaged
    /// living monster other than the one the player is casting at (or has an intent for); the player's focus only when it is the
    /// only one (FightTarget). e9c seq 10 / 27: the companions finished their own monster, switched onto the player's Fire II /
    /// Blizzard target and killed it mid-cast ("target-removed").</summary>
    private (string Id, Vector3 At)? SpreadTarget(Session s)
    {
        var w = s.World;
        var focus = w.FocusOf(s.Id);
        if (focus is null) return null;
        (string, Vector3)? best = null; var bestD = float.MaxValue;
        foreach (var m in s.Engaged)
            if (m.Spawn.Id != focus && w.TryGetEnemy(m.Spawn.Id, out var p, out var h, out _) && h > 0)
            {
                var at = ToWorld(p); var d = (float)Planar(at, s.Feet);
                if (d < bestD) { bestD = d; best = (m.Spawn.Id, at); }
            }
        return best;
    }

    private (string Id, Vector3 At)? FightTarget(Session s)
    {
        var w = s.World;
        if (w.TargetOf(s.Id) is { } aim && s.ById.TryGetValue(aim, out var picked) && s.Engaged.Contains(picked) &&
            w.TryGetEnemy(aim, out var p0, out var h0, out _) && h0 > 0) return (aim, ToWorld(p0));
        (string, Vector3)? best = null; var bestD = float.MaxValue;
        foreach (var m in s.Engaged)
            if (w.TryGetEnemy(m.Spawn.Id, out var p, out var h, out _) && h > 0)
            {
                var at = ToWorld(p); var d = (float)Planar(at, s.Feet);
                if (d < bestD) { bestD = d; best = (m.Spawn.Id, at); }
            }
        return best;
    }

    private static Vector3 FormationPoint(Session s, Companion c, Vector3 here, Vector3 foe)
    {
        var melee = MeleeJobs.Contains(c.JobId);
        var from = melee ? here - foe : s.Feet - foe;
        from.Y = 0;
        if (from.LengthSquared() < 0.01f) from = new Vector3(-(float)Math.Sin(s.Facing), 0, -(float)Math.Cos(s.Facing));
        var dir = Vector3.Normalize(from);
        var turn = (c.Slot % 3 - 1) * (melee ? 0.6 : 0.52);           // slots 0/1/2 -> -1/0/+1 steps
        var cs = (float)Math.Cos(turn); var sn = (float)Math.Sin(turn);
        var rotated = new Vector3(dir.X * cs - dir.Z * sn, 0, dir.X * sn + dir.Z * cs);
        // E9 (original-front-formation-v2, implementation_choice): a tank stands 1.0 m from its target, inside the field monster's
        // reach (FieldMonsterRules.MeleeReach 1.15 m) and its strike circle (1.85 m). At 2.2 m (v1) the tank stepped back every time
        // the monster closed in, so the monster chased it and never struck: e8b/e8c allies took almost no damage (MEASURED) and the
        // E9 offline study at 153 Lv35 counted 0 monster hits in 180 s with the WAR holding enmity. Other melee keep 2.2 m.
        var reach = melee ? (TankJobs.Contains(c.JobId) ? TankReach : 2.2f) : 9f + c.Slot % 3 * 1.5f;
        var point = foe + rotated * reach;
        // never on top of the player: a ranged/healer point within 3 m of the player moves 3.5 m sideways (slot side)
        if (!melee && Planar(point, s.Feet) < 3)
            point += new Vector3(-rotated.Z, 0, rotated.X) * (c.Slot % 2 == 0 ? 3.5f : -3.5f);
        return FieldTerritory.Stand(s.Territory.Map.Collision, point + new Vector3(0, 1.5f, 0), 3f, 6f) ?? point;
    }

    /// <summary>Formation slot behind the player (2.5 m back, spread sideways; mounted 4.5 m back and 3.2 m to the side so the
    /// mounts do not overlap), grounded when <paramref name="ground"/>.</summary>
    private static Vector3? FollowPoint(Session s, int slot, bool ground)
    {
        var back = new Vector3(-(float)Math.Sin(s.Facing), 0, -(float)Math.Cos(s.Facing));
        var side = new Vector3(back.Z, 0, -back.X);
        var offset = s.Mount != 0
            ? slot switch { 0 => back * 4.5f, 1 => back * 3.6f + side * 3.2f, _ => back * 3.6f - side * 3.2f }
            : slot switch { 0 => back * 2.5f, 1 => back * 2.2f + side * 1.8f, _ => back * 2.2f - side * 1.8f };
        // Keep the original first row. The four rear slots need separate targets.
        if (s.FullDutyParty != null && slot is >= 3 and <= 6)
            offset = back * 4.4f + side * ((slot - 4.5f) * 1.8f);
        // Sastasha entry (CFC 4 marker 3283219). Turning a full formation here strands the
        // outside follower. Keep the same ground checks and walking speed through the narrow start.
        if (s.Mount==0 && s.Territory.Map.TerritoryId==1036)
        {
            var gap=(float)Planar(s.Feet,new Vector3(373.248f,46.7292f,-225.0198f));
            offset*=0.5f+0.5f*Math.Clamp((gap-10f)/5f,0f,1f);
        }
        var point = s.Feet + offset;
        if (!ground) return point;
        return FieldTerritory.Stand(s.Territory.Map.Collision, point + new Vector3(0, 0.5f, 0), 1.5f, 4f) ?? s.Feet;
    }

    private void UpdateMonsters(Session s, long tick)
    {
        var field = s.Territory;
        var mover = field.Map.Collision.Mover;
        var human = s.Feet;
        var active = 0;
        // Engaged monsters: positions come from the combat world; kills, leash and wipes end the engagement.
        var engaged = s.Engaged.ToArray();
        if (s.Sastasha != null && engaged.Length > 1) SastashaEncounter.LeadersFirst(engaged);
        foreach (var m in engaged)
        {
            if (m.Held) continue; // an earlier boss in this tick withdrew its reinforcements
            if (s.Leviathan != null && m.State != MonsterState.Engaged) continue; // pair already reset or consumed
            if (!s.World.TryGetEnemy(m.Spawn.Id, out var position, out var health, out _)) { Disengage(s, m, tick, "missing"); continue; }
            var next = ToWorld(position);
            m.Moving = Planar(next, m.Position) > 1e-4;
            if (m.Moving) m.Facing = Math.Atan2(next.X - m.Position.X, next.Z - m.Position.Z);
            m.Position = next; m.Health = health;
            if (health <= 0) { Kill(s, m, tick); continue; }
            // E25 Sastasha: 麥迪森船長 of the first fight (BNpcBase 413) leaves the fight at 50 % HP (BossMod ends the module when he turns
            // allied, Sapphire has an empty "Run Away" phase at 50 %: INFERRED; exact behaviour OPEN). He is removed (no death) and the
            // director still sees the placement leave, without a boss defeat or any kill rewards.
            if (s.Territory.Map.Kind == "instance" && RetreatAtHalfBases.Contains(m.Spawn.BNpcBaseId) && health * 2 <= m.Spawn.Template.MaxHealth)
            { Console.WriteLine($"DUTY WORLD retreat {m.Spawn.Name} ({m.Spawn.BNpcNameId}/base {m.Spawn.BNpcBaseId}) at {health}/{m.Spawn.Template.MaxHealth} tick {tick}"); Kill(s, m, tick, "retreat"); continue; }
            // Leash: the monster was drawn beyond its territory range, or every party member left that range (outran it).
            var origin = s.Sastasha?.LeashOrigin(m.Spawn) ?? m.Spawn.Home;
            if (Planar(m.Position, origin) > m.Spawn.LeashRange || Planar(human, origin) > m.Spawn.LeashRange + LeashMargin)
                Disengage(s, m, tick, "leash");
        }
        // Spatial hash: only placements in grid cells within the activation radius are simulated.
        var reach = (int)Math.Ceiling((ActivationRadius + 8) / FieldTerritory.GridCell);
        var (cx, cz) = FieldTerritory.Cell(human);
        var visible = new List<Monster>();
        foreach (var m in s.Monsters) m.Active = false;
        for (var dz = -reach; dz <= reach; dz++)
        for (var dx = -reach; dx <= reach; dx++)
        {
            if (!field.Grid.TryGetValue((cx + dx, cz + dz), out var indices)) continue;
            foreach (var index in indices)
            {
                var m = s.Monsters[index];
                var distance = Planar(m.Position, human);
                if (m.State == MonsterState.Engaged) { if (distance <= InterestRadius) visible.Add(m); continue; }
                if (distance > ActivationRadius) { if (m.State != MonsterState.Dead && distance <= InterestRadius) visible.Add(m); continue; }
                m.Active = true; active++;
                switch (m.State)
                {
                    case MonsterState.Dead:
                        if (tick >= m.RespawnAt)
                        {
                            m.State = m.RestState; m.Position = m.Spawn.Home; m.Facing = m.Spawn.Facing; m.Health = m.Spawn.Template.MaxHealth;
                            m.Generation++; m.RoamTo = null; m.NextRoamAt = tick + 60;
                        }
                        break;
                    case MonsterState.Returning:
                        if (Walk(mover, m, m.Spawn.Home, FieldMonsterRules.ChaseSpeed) || Planar(m.Position, m.Spawn.Home) < 0.3)
                        { m.State = m.RestState; m.Health = m.Spawn.Template.MaxHealth; m.NextRoamAt = tick + 120; m.RoamTo = null; }
                        break;
                    case MonsterState.Idle:
                        Roam(s, m, mover, tick);
                        if (Notices(s, m, tick)) Engage(s, m, s.Id, tick);
                        break;
                }
                if (m.State != MonsterState.Dead) visible.Add(m);
            }
        }
        UpdateQuestMonsters(s, mover, tick, visible);
        // Monsters outside the active cells that are mid-return or dead keep their state; dead ones respawn when next active.
        s.Visible = visible.Where(m => Planar(m.Position, human) <= InterestRadius).OrderBy(m => m.Spawn.Id, StringComparer.Ordinal).ToArray();
        ActiveMonsters = active;
    }

    private void Roam(Session s, Monster m, CharacterMover mover, long tick)
    {
        if (m.Spawn.WanderRange <= 0) { m.Moving = false; return; }
        if (m.RoamTo is { } goal)
        {
            if (Walk(mover, m, goal, FieldMonsterRules.RoamSpeed) || Planar(m.Position, goal) < 0.2)
            { m.RoamTo = null; m.Moving = false; m.NextRoamAt = tick + 240 + (long)(Next(s) % 360); }
            return;
        }
        m.Moving = false;
        if (tick < m.NextRoamAt) return;
        var angle = Next(s) % 3600 / 3600.0 * Math.Tau;
        var radius = Math.Sqrt(Next(s) % 1000 / 1000.0) * m.Spawn.WanderRange;
        m.RoamTo = m.Spawn.Home + new Vector3((float)(Math.Sin(angle) * radius), 0, (float)(Math.Cos(angle) * radius));
    }

    /// <summary>One tick of straight walking with the shared mover. True when it can go no further (arrived or blocked).</summary>
    private static bool Walk(CharacterMover mover, Monster m, Vector3 goal, double speed)
    {
        var dx = goal.X - m.Position.X; var dz = goal.Z - m.Position.Z; var distance = MathF.Sqrt(dx * dx + dz * dz);
        if (distance < 0.05f) { m.Moving = false; return true; }
        var step = (float)Math.Min(distance, speed / CombatWorld.TicksPerSecond);
        var moved = mover.Move(m.Position, new Vector3(dx / distance * step, 0, dz / distance * step));
        var progressed = MathF.Abs(moved.Position.X - m.Position.X) + MathF.Abs(moved.Position.Z - m.Position.Z) > 1e-5f;
        if (!progressed) { m.Moving = false; return true; }
        // Collision can slide a patrol along a wall. Notices uses this heading
        // on the same tick, so face the displacement just as in combat movement.
        m.Facing = Math.Atan2(moved.Position.X - m.Position.X, moved.Position.Z - m.Position.Z);
        m.Position = moved.Position;
        m.Moving = true;
        return false;
    }

    // Match the same level ceiling as field combat. A missing ceiling leaves open-world detection unchanged.
    public static double DetectionScale(int permanentLevel, int monsterLevel, int ceiling)
    {
        var level = ceiling > 0 ? Math.Min(permanentLevel, ceiling) : permanentLevel;
        var gap = Math.Max(0, level - monsterLevel);
        return Math.Max(0, 1 - gap / (double)LevelGapForNoAggro);
    }

    /// <summary>
    /// Aggro: passive monsters never start a fight. Vision: within the sight range and a 75 degree cone in front, with
    /// line of sight. Hearing: within the hearing range in any direction. Both ranges shrink linearly with the level the
    /// player has above the monster and reach zero at a 10-level gap. Mounted, flying, downed or recently revived players
    /// are not noticed.
    /// </summary>
    private bool Notices(Session s, Monster m, long tick)
    {
        if (m.Spawn.Aggro == "passive" || s.Mount != 0 || s.MountCall is not null || s.Altitude > 0.01 || tick < s.AggroImmuneUntil || tick < s.LoadingUntil) return false;
        if (!s.World.TryGetActor(s.Id, out _, out var health, out _) || health <= 0) return false;
        var scale = DetectionScale(PlayerLevel(s), m.Spawn.Level, LevelSync.GetValueOrDefault(s.Territory.Map.TerritoryId));
        if (scale <= 0) return false;
        var distance = Planar(m.Position, s.Feet);
        if (m.Spawn.Aggro=="presence")
            return s.Territory.Map.TerritoryId==1036 && FieldTerritory.IsSastashaPresence(m.Spawn) &&
                distance<=m.Spawn.HearingRange*scale && Math.Abs(m.Position.Y-s.Feet.Y)<=EngageVerticalLimit &&
                s.Territory.Map.Collision.World.HasLineOfSight(m.Position+new Vector3(0,1.4f,0),s.Feet+new Vector3(0,1.4f,0));
        if (!SameLevelGround(s, m)) return false;
        if (m.Spawn.Aggro == "hearing") return distance <= m.Spawn.HearingRange * scale;
        if (m.Spawn.Aggro != "vision" || distance > m.Spawn.SightRange * scale) return false;
        var toward = Math.Atan2(s.Feet.X - m.Position.X, s.Feet.Z - m.Position.Z);
        var off = Math.Abs(Math.IEEERemainder(toward - m.Facing, Math.Tau));
        if (distance > 1.5 && off > VisionHalfAngleDegrees * Math.PI / 180) return false;
        return s.Territory.Map.Collision.World.HasLineOfSight(m.Position + new Vector3(0, 1.4f, 0), s.Feet + new Vector3(0, 1.4f, 0));
    }

    /// <summary>
    /// implementation_choice (E7, original-client run e6b): a monster 35 m below a cliff edge (planar distance 2 m) noticed the
    /// player by hearing, and the auto-engage picked it; nobody could reach or hit it and the fight stalled for 120 s. The client
    /// also checks the vertical difference for actions (MEASURED exe 0x894c1b). Noticing and auto-engage now need a height
    /// difference of at most <see cref="EngageVerticalLimit"/> m and collision line of sight at eye height.
    /// </summary>
    public const float EngageVerticalLimit = 6f;
    /// <summary>Off by default (other hosts unchanged); the OriginalFront host turns it on.</summary>
    public bool EngageSameGround { get; init; }
    /// <summary>E8: optional source of the session nonce (seeds the run, wander, crits and enemy picks). Null = a new Guid per
    /// session (production). Only checks set it, to replay one seed (OriginalFront self-test OF_FIELD_NONCE).</summary>
    public Func<string>? NonceSource { get; init; }
    /// <summary>E8: CombatWorld.AutoAttacks for this host's worlds (off by default; the OriginalFront host turns it on).</summary>
    public bool AutoAttacks { get; init; }
    /// <summary>E8: optional level-scaled max HP per (job id, level) for field actors (player and companions). Null = the rules'
    /// default (1000 + gear). The rules' floor is 1000 + gear, so a smaller value is clamped there (recorded by the host).</summary>
    public Func<string, int, int>? LevelHealth { get; init; }
    private bool SameLevelGround(Session s, Monster m) => !EngageSameGround ||
        Math.Abs(m.Position.Y - s.Feet.Y) <= EngageVerticalLimit &&
        s.Territory.Map.Collision.World.HasLineOfSight(m.Position + new Vector3(0, 1.4f, 0), s.Feet + new Vector3(0, 1.4f, 0));

    /// <summary>The player's permanent level for aggro scaling, re-read once a second (and at session start).</summary>
    private int PlayerLevel(Session s)
    {
        if (s.LevelReadAt >= 0 && s.Ticks - s.LevelReadAt < CombatWorld.TicksPerSecond) return s.Level;
        try { var profile = runs.GetCharacter(s.Owner, s.Id); s.Level = runs.PermanentLevel(profile.Career, profile.Career.SelectedJobId); }
        catch (RuleException) { s.Level = 1; }
        s.LevelReadAt = s.Ticks;
        return s.Level;
    }

    private void Engage(Session s, Monster m, string actorId, long tick)
    {
        if (m.State != MonsterState.Idle) return;
        if (s.Leviathan is {} pair) { pair.Engage(this, s, m, actorId, tick); return; }
        EngageSingle(s, m, actorId, tick);
        if (m.State == MonsterState.Engaged) s.Sastasha?.Assist(this, s, m, actorId, tick);
    }

    private void EngageSingle(Session s, Monster m, string actorId, long tick)
    {
        if (m.State != MonsterState.Idle || s.Revival == DutyRevival.Restarting) return;
        var definition = m.Spawn.Template with { Position = ToCombat(m.Position) };
        try
        {
            s.World.AddEnemy(definition, actorId, 1, s.InCombat ? FieldJoinedEvent : FieldEngagedEvent);
            s.Thunder?.Arm(s, m);
        }
        catch (ArgumentException error)
        {
            // A placement the combat geometry rejects stays idle (no fight) instead of failing the command or the tick.
            EngageFailures.Add($"{m.Spawn.Id} at {m.Position}: {error.Message}");
            if (EngageFailures.Count > 64) EngageFailures.RemoveAt(0);
            return;
        }
        m.State = MonsterState.Engaged; m.RoamTo = null;
        s.Engaged.Add(m);
        // E24: the duty host names the final boss (light party gains its 2nd limit bar when it is engaged)
        if (s.Territory.Map.Kind == "instance" && InstanceFinalBosses.TryGetValue(s.Territory.Map.TerritoryId, out var finals) && finals.Contains(m.Spawn.BNpcNameId) &&
            (s.Territory.Map.TerritoryId!=1048 || m.Spawn.InstanceId==4305719))
            s.World.LimitFinalBoss = true;
        s.InCombat = true; s.PeaceSince = -1;
        foreach (var companion in s.Companions) s.World.AddEnmity(m.Spawn.Id, companion.Id, 1e-3);
    }

    private void Disengage(Session s, Monster m, long tick, string reason)
    {
        if (s.Leviathan is {} pair) { pair.Reset(s, m, tick, reason); return; }
        s.World.RemoveEnemy(m.Spawn.Id, reason);
        s.Engaged.Remove(m);
        if (m.State == MonsterState.Engaged) { m.State = MonsterState.Returning; m.Health = m.Spawn.Template.MaxHealth; }
        s.Sastasha?.End(s, m.Spawn.InstanceId);
        s.Thunder?.End(this, s, m, tick);
        s.MoogleDuty?.Reset(s, m, tick);
    }

    /// <summary>E24: final-boss BNpcName ids per duty instance territory (set by the duty host).</summary>
    public Dictionary<int, HashSet<int>> InstanceFinalBosses { get; } = [];

    public Vector3? UltimaCheckpoint(string characterId)
    {
        if (!sessions.TryGetValue(characterId,out var s) ||
            s.Territory.Map is not {TerritoryId:1048,Kind:"instance",BgName:"w1d5"} map ||
            !map.Pops.TryGetValue(4305700,out var pop)) return null;
        return FieldTerritory.Stand(map.Collision,pop.Position,1.5f,3f);
    }

    public bool OpenUltimaRoom(string characterId,long tick)
    {
        if (UltimaCheckpoint(characterId) is not {} floor ||
            ReleasePlacements(characterId,[4305719],tick)!=1) return false;
        Relocate(characterId,floor,0,tick);
        return true;
    }

    /// <summary>E25 duty director (Sastasha, REF Kawari s1d1_re.lua spawn_boss/spawn_bnpc): per instance territory, the layout instance ids
    /// that are not spawned at entry. Set by the host before entry; <see cref="ReleasePlacements"/> brings them in at their home.</summary>
    public Dictionary<int, HashSet<long>> HeldPlacements { get; } = [];

    /// <summary>E25: spawn held placements now (at home, full HP, idle; the normal aggro rules engage them). Returns the released count.</summary>
    public int ReleasePlacements(string characterId, IEnumerable<long> instanceIds, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return 0;
        if (s.Thunder != null) return 0; // This wave can only begin at the protected HP threshold.
        if (s.MoogleDuty != null) return 0; // The observed roster has its own local release order.
        if (s.Leviathan != null) return 0; // the linked targets always activate together
        var ids = instanceIds.ToHashSet();
        if (s.Sastasha?.DirectorRelease(this, s, ids, tick) is int joined) return joined;
        var n = 0;
        foreach (var m in s.Monsters.Where(m => m.Held && ids.Contains(m.Spawn.InstanceId)))
        {
            ReleaseAtHome(m, tick);
            n++;
        }
        return n;
    }

    private static void ReleaseAtHome(Monster m, long tick)
    {
        // Become alive at once. The respawn branch only runs near the player.
        m.Held = false; m.RespawnAt = long.MaxValue; m.State = m.RestState; m.Position = m.Spawn.Home; m.Facing = m.Spawn.Facing;
        m.Health = m.Spawn.Template.MaxHealth; m.Generation++; m.RoamTo = null; m.NextRoamAt = tick + 60;
    }

    /// <summary>E25: a status on a party member from the duty director (wrong coral: 中毒 18 for 120 s, REF Kawari gain_effect).</summary>
    public bool Afflict(string actorId, int statusId, string name, double seconds, string source)
    {
        foreach (var s in sessions.Values)
            if (s.World.TryGetActor(actorId, out _, out var hp, out _) && hp > 0) return s.World.Afflict(actorId, statusId, name, seconds, source);
        return false;
    }

    /// <summary>E25: duty bosses that leave at half HP (Sastasha Madison #1, BNpcBase 413).</summary>
    public HashSet<int> RetreatAtHalfBases { get; } = Environment.GetEnvironmentVariable("OF_DUTY_MADISON_RETREAT") == "0" ? [] : [413];

    /// <summary>E25: placements that left the fight (Madison #1 at half HP) rather than died; the duty host does not count them as a boss down.</summary>
    public HashSet<string> RetreatedIds { get; } = new(StringComparer.Ordinal);

    private void Kill(Session s, Monster m, long tick, string reason = "defeated")
    {
        if (s.MoogleDuty is { } wave && !wave.AcceptDeath(s, m, tick, reason)) return;
        if (s.Leviathan is {} pair && !pair.TryDefeat(s, ref m, tick, reason)) return;
        s.World.RemoveEnemy(m.Spawn.Id, reason);
        s.Engaged.Remove(m);
        m.State = MonsterState.Dead; m.Health = 0; m.Moving = false;
        // E24 duty-instance-map-v1: nothing respawns inside a duty instance
        m.RespawnAt = s.Territory.Map.Kind == "instance" ? long.MaxValue : tick + m.Spawn.RespawnSeconds * (long)CombatWorld.TicksPerSecond;
        // Dedicated post-tick judges. No field kills, loot or quest credit.
        if (s.Battle?.Contest != null || s.Battle?.Archon != null) return;
        if (s.Thunder?.ConsumeGuardian(m, reason) == true) return;
        if (s.MoogleDuty is { } moogle && !moogle.IsFinal(m)) return;
        if (s.Sastasha is { } encounter)
        {
            encounter.End(s, m.Spawn.InstanceId);
            if (reason == "defeated" && !encounter.MayReward(m.Spawn.InstanceId)) return;
        }
        // A retreat ends the placement for the director but is not a kill. Never publish
        // it to the reward, recent kills, event or quest paths.
        if (s.Defeats.Record(m.Spawn, tick, s.Territory.Map.TerritoryId, m.Generation, reason) is not { } kill)
        {
            RetreatedIds.Add(m.Spawn.Id);
            return;
        }
        RetreatedIds.Remove(m.Spawn.Id);
        // A pending item target respawns on re-entry. Its quest owns the reward.
        if (m.QuestKey == null || SubdueTarget(s, m.Spawn) == null) Reward(s, m);
        KillEvents.Add(kill);
        if (KillEvents.Count > 256) KillEvents.RemoveAt(0);
        // Main scenario kill steps count normal field kills (the party's kills credit the human's quests).
        try { KillListener?.Invoke(s.Owner, s.Id, s.RunId + "-" + s.Nonce + "-" + m.Spawn.Id + "-" + m.Generation, kill); }
        catch (Exception) { /* quest counting never aborts the field tick; the listener records its own failures */ }
    }

    /// <summary>Called after every field kill with (owner, human character id, unique kill key, kill). Set by the authority (story quests).</summary>
    public Action<string, string, string, FieldKillView>? KillListener { get; set; }

    /// <summary>Authoritative field positions of the human characters present (owner, id, territory, feet).</summary>
    public IEnumerable<(string Owner, string Id, int Territory, Vector3 Feet)> Positions() =>
        sessions.Values.Select(s => (s.Owner, s.Id, s.Territory.Map.TerritoryId, s.Feet));

    /// <summary>field-attune in the field world: on foot, out of combat, within 3 m (3D) of the ground aether current.</summary>
    public void RequireGroundCurrent(string characterId, int currentId)
    {
        if (!TryPosition(characterId, out var territory, out var feet)) throw new RuleException("field-unavailable", "請先進入野外。");
        var point = travel.GroundCurrentPosition(territory, currentId);
        if (point is null || !CanInteract(characterId)) throw new RuleException("field-unavailable", "請徒步靠近當地的風脈泉。");
        if (Math.Pow(feet.X - point[0], 2) + Math.Pow(feet.Y - point[1], 2) + Math.Pow(feet.Z - point[2], 2) > 9)
            throw new RuleException("field-unavailable", "請再靠近風脈泉。");
    }

    /// <summary>On foot, standing, out of combat and not flying: may interact with a world object.</summary>
    public bool CanInteract(string characterId) =>
        sessions.TryGetValue(characterId, out var s) && !s.InCombat && s.Mount == 0 && s.MountCall is null && s.Altitude <= 0.01 &&
        s.World.TryGetActor(s.Id, out _, out var health, out _) && health > 0;

    public bool TryPosition(string characterId, out int territory, out Vector3 feet)
    {
        territory = 0; feet = default;
        if (!sessions.TryGetValue(characterId, out var s)) return false;
        territory = s.Territory.Map.TerritoryId; feet = s.Feet;
        return true;
    }

    /// <summary>The existing reward path (AuthorityHost.RewardEnemy rules): run XP + 40 career XP per member, loot for the human, AI drafts by build.</summary>
    private void Reward(Session s, Monster m)
    {
        if (ArtisanField.Supports(s.JobId)) return;
        var key = s.Nonce + "-" + m.Spawn.Id + "-" + m.Generation;
        var experience = m.Spawn.Template.ExperienceReward;
        foreach (var (owner, id, ai) in s.Companions.Select(c => (c.Owner, c.Id, true)).Prepend((s.Owner, s.Id, false)))
        {
            CharacterView profile;
            try { profile = runs.GetCharacter(owner, id); } catch (RuleException) { continue; }
            if (profile.Run is not { Mode: RunMode.Field, Phase: RunPhase.Active } run) continue;
            var career = experience <= 0 ? 0 : FieldMonsterRules.CareerExperience;
            if (experience > 0 && monsterHpV3 is not null && m.Spawn.Template.Level > 0)
            {   // E20 original-front-exp-v3: by monster level, level gap against the member's job level, + food EXP bonus (human only)
                career = monsterHpV3.CareerExperience(m.Spawn.Level, run.PermanentLevelAtEntry);
                if (!ai && ExperienceBonusPercent?.Invoke(id) is int bonus and > 0) career = (int)Math.Round(career * (100 + bonus) / 100.0);
            }
            profile = runs.AwardRunExperience(ServerOperation(owner, id, "field-enemy-" + run.Id + "-" + key), experience, career);
            if (!ai)
            {
                var earned = DropsFor(m.Spawn.BNpcNameId).Where(drop => !drop.OnlyForCurrentJob ||
                        equipment.TryGetValue(drop.Loot.ItemId, out var weapon) && weapon.AllowedJobs?.Contains(run.JobId) == true)
                    .Where(drop => StableSeed("loot/" + run.Id + "/" + key + "/" + drop.Loot.ItemId) % 1000 < (ulong)drop.ChancePerThousand)
                    .Select(drop => drop.Loot).ToArray();
                if (earned.Length > 0 && LegacyFieldLoot) profile = runs.AwardEnemyLoot(ServerOperation(owner, id, "field-loot-" + run.Id + "-" + key), earned);
            }
            else
            {
                while (profile.Run?.Offers is { } offer)
                {
                    var build = catalog.Build(profile.Run.BuildId);
                    var selected = offer.Options.OrderByDescending(option => build.Prefers(catalog.Ability(option.AbilityId)))
                        .ThenBy(option => option.AbilityId, StringComparer.Ordinal).First();
                    profile = runs.SelectAbility(ServerOperation(owner, id, "choice-" + offer.Id), offer.Id, selected.AbilityId,
                        selected.ReplacementRequired ? selected.ReplaceableAbilityIds[0] : null);
                }
            }
            if (profile.Run is { Phase: RunPhase.Active } current) s.World.SyncLoadout(id, current);
        }
    }

    private void UpdateCombatState(Session s, long tick)
    {
        var w = s.World;
        var party = s.Companions.Select(c => c.Id).Prepend(s.Id).ToArray();
        var alive = party.Count(id => w.TryGetActor(id, out _, out var h, out _) && h > 0);
        w.TryGetActor(s.Id, out _, out var humanHealth, out _);
        if (humanHealth <= 0 && s.DownSince < 0) s.DownSince = tick;
        if (alive == 0 && s.Engaged.Count > 0)
        {
            if (s.Territory.Map.Kind == "instance")
            {
                s.Revival = DutyRevival.Pending;
                DutyWipes.Add((s.Id, tick));
                if (DutyWipes.Count > 32) DutyWipes.RemoveAt(0);
            }
            foreach (var m in s.Engaged.ToArray()) Disengage(s, m, tick, "party-defeated");
        }
        var inCombat = s.Engaged.Count > 0;
        if (inCombat) s.PeaceSince = -1;
        else if (s.PeaceSince < 0) s.PeaceSince = tick;
        s.InCombat = inCombat;
        // A full-party restart owns revival. A field rest would bring companions back early.
        if (s.Revival == DutyRevival.Restarting) return;
        if (NaturalRegen && tick % (3 * CombatWorld.TicksPerSecond) == 0)
        {
            var actors = w.Snapshot().Actors;
            foreach (var id in party)
            {
                if (!w.TryGetActor(id, out _, out var h, out _) || h <= 0) continue;
                var view = actors.FirstOrDefault(a => a.Id == id);
                if (view is null) continue;
                // E21 (coordinator decision 2026-12-08): MP never double counts. The job's own tick (Job.ManaPerThreeSeconds, CombatWorld)
                // already runs every 3 s; this baseline only tops it up to the owner value. THM/BLM in Astral Fire (none) or Umbral Ice
                // (its own refill rule) get no in-combat baseline.
                var jobTick = catalog.Job(view.JobId).ManaPerThreeSeconds;
                if (!inCombat)
                {
                    w.RestoreHealthFromItem(id, (int)Math.Ceiling(view.MaxHealth * 0.10));
                    var mp = (int)Math.Ceiling(view.MaxMana * 0.10) - jobTick;
                    if (mp > 0) w.RestoreManaFromItem(id, mp);
                }
                else
                {
                    w.RestoreHealthFromItem(id, (int)Math.Ceiling(view.MaxHealth * 0.01));
                    var elementRule = view.AstralFire > 0 || view.UmbralIce > 0;
                    var mp = InCombatManaBaseline - jobTick;
                    if (!elementRule && mp > 0) w.RestoreManaFromItem(id, mp);
                }
            }
        }
        // Out of combat: the party rests to full; a downed player revives in place with brief aggro immunity.
        if (!inCombat && s.PeaceSince >= 0)
        {
            var downed = s.DownSince >= 0;
            if (NaturalRegen || HumanAwaitsReturn)
            {   // E20: living members regenerate (above) instead of resting to full; downed companions stand up after the rest delay,
                // the downed human only through a raise or the return (ReviveHuman)
                if (tick - s.PeaceSince == RestTicks || downed && tick - s.DownSince == ReviveTicks)
                    foreach (var id in party)
                        if (id != s.Id && !w.RaiseInProgress(id) && w.TryGetActor(id, out _, out var ch, out _) && ch <= 0) w.RestoreActor(id);
                if (downed && !HumanAwaitsReturn && tick - s.DownSince >= ReviveTicks && w.TryGetActor(s.Id, out _, out var hh, out _) && hh <= 0)
                { w.RestoreActor(s.Id); s.AggroImmuneUntil = tick + AggroImmunityTicks; s.DownSince = -1; }
                if (downed && w.TryGetActor(s.Id, out _, out var h2, out _) && h2 > 0) { s.DownSince = -1; s.AggroImmuneUntil = tick + AggroImmunityTicks; }
                return;
            }
            if (downed && tick - s.DownSince >= ReviveTicks || !downed && tick - s.PeaceSince == RestTicks)
            {
                // E11 (rule field-rest-keeps-raise-v1, implementation_choice): a downed ally whose raise is being cast is left to the
                // raise (e10g: the rest revived the BRD 3 s after the fight, silently, and the WHM's 8 s Raise was cancelled at its end)
                foreach (var id in party) if (!w.RaiseInProgress(id)) w.RestoreActor(id);
                if (downed) { s.AggroImmuneUntil = tick + AggroImmunityTicks; s.DownSince = -1; }
            }
        }
    }

    // -------------------------------------------------------------------------------------------- exits, music, persistence
    private TerritoryExit? InsideExit(Session s)
    {
        var waist = s.Feet + new Vector3(0, 0.9f + (float)s.Altitude, 0);
        foreach (var exit in s.Territory.Map.Exits) if (exit.Contains(waist)) return exit;
        return null;
    }

    private string ExitAction(TerritoryExit exit) =>
        territories.Maps.TryGetValue(exit.DestinationTerritoryId, out var town) && exit.DestinationPopId is { } pop && town.Pops.ContainsKey(pop)
            ? "transfer" : CanEnter(exit.DestinationTerritoryId, exit.DestinationPopId) ? "territory" : "unavailable";

    private void UpdateExit(Session s, long tick)
    {
        var exit = InsideExit(s);
        var entered = exit is not null && s.InsideExit != exit.InstanceId;
        s.InsideExit = exit?.InstanceId;
        if (exit is null) { s.ExitArmed = true; s.Status = s.StatusExit is null ? s.Status : null; s.StatusExit = null; return; }
        if (!entered || !s.ExitArmed) return;
        s.ExitArmed = false;
        if (s.InCombat) { s.Status = "in-combat"; s.StatusExit = exit.InstanceId; return; }
        switch (ExitAction(exit))
        {
            case "transfer":
            {
                var town = territories.Maps[exit.DestinationTerritoryId];
                var pop = town.Pops[exit.DestinationPopId!.Value];
                var feet = FieldTerritory.Stand(town.Collision, pop.Position) ?? pop.Position;
                Leave(s.Id, "exit-" + exit.InstanceId, tick,
                    new TownLocation(town.TerritoryId, Math.Round(feet.X, 3), Math.Round(feet.Y, 3), Math.Round(feet.Z, 3), Math.Round(pop.Facing, 4)));
                return;
            }
            case "territory":
            {
                // Field to field (140 <-> 141): a load between territories; the visit restarts at the paired PopRange with the
                // same build, companions and auto-battle settings.
                if (ArtisanField.Supports(s.JobId) && !CanVisitWithJob(runs.GetCharacter(s.Owner, s.Id).Career, exit.DestinationTerritoryId))
                {
                    s.Status = "artisan-field-unavailable";
                    s.StatusExit = exit.InstanceId;
                    return;
                }
                var next = fields[exit.DestinationTerritoryId].Value;
                var popId = exit.DestinationPopId!.Value;
                if (!next.GroundedPops.TryGetValue(popId, out var feet))
                {
                    s.Status = "destination-no-floor";
                    s.StatusExit = exit.InstanceId;
                    return;
                }
                Leave(s.Id, "exit-" + exit.InstanceId, tick, new TownLocation(next.Map.TerritoryId, Math.Round(feet.X, 3), Math.Round(feet.Y, 3),
                    Math.Round(feet.Z, 3), Math.Round(next.Map.Pops[popId].Facing, 4)));
                try { EnterFromTown(runs.GetCharacter(s.Owner, s.Id).Career, next.Map.TerritoryId, popId, tick); }
                catch (RuleException) { /* the saved location is in the destination: the next state request resumes there */ }
                return;
            }
            default:
                s.Status = "destination-not-built";
                s.StatusExit = exit.InstanceId;
                return;
        }
    }

    /// <summary>
    /// territory-leave: the town arrival of the nearest served town by ExitRange hops (breadth first over served fields), so a
    /// field without its own town exit (145, 146, ...) leaves through the chain of zone lines toward the first town reached.
    /// </summary>
    private TownLocation? TownArrival(FieldTerritory field)
    {
        var seen = new HashSet<int> { field.Map.TerritoryId };
        var queue = new Queue<TerritoryMap>([field.Map]);
        while (queue.Count > 0)
        {
            var map = queue.Dequeue();
            foreach (var exit in map.Exits)
                if (territories.Maps.TryGetValue(exit.DestinationTerritoryId, out var town) && town.Kind == "town" && exit.DestinationPopId is { } popId &&
                    town.Pops.TryGetValue(popId, out var pop))
                {
                    var feet = FieldTerritory.Stand(town.Collision, pop.Position) ?? pop.Position;
                    return new TownLocation(town.TerritoryId, Math.Round(feet.X, 3), Math.Round(feet.Y, 3), Math.Round(feet.Z, 3), Math.Round(pop.Facing, 4));
                }
            foreach (var exit in map.Exits.OrderBy(e => e.InstanceId))
                if (territories.FieldMaps.TryGetValue(exit.DestinationTerritoryId, out var next) && seen.Add(next.TerritoryId)) queue.Enqueue(next);
        }
        return null;
    }

    private FieldMusicView Music(Session s)
    {
        var waist = s.Feet + new Vector3(0, 0.9f + (float)s.Altitude, 0);
        foreach (var range in s.Territory.MusicRanges)
            if (range.Contains(waist)) return new FieldMusicView(range.Situation, range.Id, s.InCombat, range.ZoneInOnly);
        return new FieldMusicView(s.Territory.BaseSituation, null, s.InCombat, false);
    }

    private void Persist(Session s, long tick, bool force)
    {
        if (!force && !s.Unsaved) return;
        s.LastSaveTick = tick;
        if (s.Battle is not null || s.Territory.Map.Kind == "instance") { s.Unsaved = false; return; } // quest battles and duty instances never save: the location stays at the launch point
        try
        {
            if (runs.SaveTownLocation(s.Owner, s.Id, new TownLocation(s.Territory.Map.TerritoryId, Math.Round(s.Feet.X, 3), Math.Round(s.Feet.Y, 3),
                    Math.Round(s.Feet.Z, 3), Math.Round(s.Facing, 4))) || true) s.Unsaved = false;
        }
        catch (RuleException) { }
    }

    public void PersistAll(long tick)
    {
        foreach (var s in sessions.Values) Persist(s, tick, force: true);
    }

    // -------------------------------------------------------------------------------------------- views
    public int ActiveMonsters { get; private set; }
    /// <summary>Kill events (BNpcName and territory) for quests and logs; newest last, bounded.</summary>
    public List<FieldKillView> KillEvents { get; } = [];

    /// <summary>E10 (original-front-roam-v1): the nearest idle living placement of at least <paramref name="minLevel"/> within
    /// <paramref name="radius"/> m (planar) and <paramref name="vertical"/> m height of the human, from the whole spawn table (not
    /// only the 70 m interest set), skipping <paramref name="skip"/>. Null when none.</summary>
    public (string Id, string Name, int Level, double X, double Y, double Z)? NearestIdleMonster(string characterId, int minLevel, double radius,
        double vertical, Func<string, bool> skip, IReadOnlySet<int>? wanted = null)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return null;
        var best = s.Monsters.Where(m => (wanted is null || wanted.Contains(m.Spawn.BNpcNameId)) &&
                                         m.State == MonsterState.Idle && m.Health > 0 && m.Spawn.Level >= minLevel &&
                                         Math.Abs(m.Position.Y - s.Feet.Y) <= vertical && !skip(m.Spawn.Id))
            .Select(m => (m, d: Planar(m.Position, s.Feet))).Where(x => x.d <= radius).OrderBy(x => x.d).Select(x => x.m).FirstOrDefault();
        return best is null ? null : (best.Spawn.Id, best.Spawn.Name, best.Spawn.Level, best.Position.X, best.Position.Y, best.Position.Z);
    }

    public bool IsRoamTarget(string characterId, string id, IReadOnlySet<int> wanted) =>
        sessions.TryGetValue(characterId, out var session) && session.ById.TryGetValue(id, out var monster) &&
        monster.State == MonsterState.Idle && monster.Health > 0 && wanted.Contains(monster.Spawn.BNpcNameId);

    /// <summary>E10 (original-front-chain-pull-v1): engage an idle placement at any distance (it runs to the party with the
    /// normal chase rule); the human's target is not changed. False when absent, not idle or the combat geometry rejects it.</summary>
    public bool EngageFar(string characterId, string monsterId, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || !s.ById.TryGetValue(monsterId, out var m) || m.State != MonsterState.Idle) return false;
        // E11 (e11-c2: a 57 m pull was leashed on the next tick and the fight ended): one whose home is beyond the human's leash
        // reach (LeashRange + LeashMargin, 5 m kept in hand) would be dropped at once by the leash rule, so it is not engaged
        if (Planar(s.Feet, m.Spawn.Home) > m.Spawn.LeashRange + LeashMargin - 5) return false;
        Engage(s, m, s.Id, tick);
        return m.State == MonsterState.Engaged;
    }

    /// <summary>E10 (original-front-roam-v1): drop an engaged monster nobody can reach (it returns home like a leash). False when absent.</summary>
    public bool DisengageUnreachable(string characterId, string monsterId, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || !s.ById.TryGetValue(monsterId, out var m) || !s.Engaged.Contains(m)) return false;
        Disengage(s, m, tick, "unreachable");
        return true;
    }

    // The incremental host feed only consumes combatants. Keep position rounding,
    // ordering and generation semantics identical to a full view.
    private static (FieldCompanionView[],FieldMonsterView[]) VisibleActors(Session s)
    {
        static double R(double value) => Math.Round(value, 3);
        var w = s.World;
        var companions = s.Companions.Select(c =>
        {
            w.TryGetActor(c.Id, out var p, out var h, out var max);
            var f = ToWorld(p);
            return new FieldCompanionView(c.Id, c.Name, c.JobId, R(f.X), R(f.Y), R(f.Z), Math.Round(c.Facing, 4), h, max, s.Mount != 0, c.Fighting, s.Mount);
        }).ToArray();
        var monsters = s.Visible.Select(m => new FieldMonsterView(m.Spawn.Id, m.Spawn.BNpcNameId, m.Spawn.Name, m.Spawn.Level, m.Spawn.BNpcBaseId,
            m.Spawn.ModelPath, m.Spawn.Variant, m.Spawn.ModelScale, R(m.Position.X), R(m.Position.Y), R(m.Position.Z), Math.Round(m.Facing, 3),
            m.State switch { MonsterState.Engaged => "engaged", MonsterState.Returning => "returning", _ => m.RoamTo is null ? "idle" : "roaming" },
            m.Moving, m.Health, m.Spawn.Template.MaxHealth, m.Spawn.Aggro, m.State == MonsterState.Engaged ? w.EnemyTarget(m.Spawn.Id) : null, m.Generation, m.QuestKey, m.NameStatus)).ToArray();
        return (companions,monsters);
    }

    internal sealed record FieldActorFrame(int TerritoryId, long ServerTick, long CombatTick,
        FieldCompanionView[] Companions, FieldMonsterView[] Monsters, bool InCombat);

    internal FieldActorFrame? ActorFrame(string characterId, string displayName, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return null;
        s.LastSeen = tick;
        s.Name = displayName;
        var (companions,monsters) = VisibleActors(s);
        return new(s.Territory.Map.TerritoryId,tick,s.World.Tick,companions,monsters,s.InCombat);
    }

    public FieldWorldView? View(Career career, long tick)
    {
        if (!sessions.TryGetValue(career.CharacterId, out var s)) return null;
        s.LastSeen = tick;
        s.Name = career.DisplayName;
        static double R(double v) => Math.Round(v, 3);
        var w = s.World;
        w.TryGetActor(s.Id, out _, out var health, out var maxHealth);
        var speed = s.Mount == 0 ? CombatWorld.OnFootSpeed : s.Altitude > 0.01 ? FlightSpeed :
            MountSpeed(travel.Book.Mounts.First(m => m.Id == s.Mount).GroundSpeedTier);
        var self = new FieldSelfView(s.Id, career.DisplayName, s.JobId, R(s.Feet.X), R(s.Feet.Y), R(s.Feet.Z), Math.Round(s.Facing, 4), s.Moved,
            s.Altitude > 0.01 ? "flight" : s.Mount != 0 ? "mount" : "foot", s.Mount, s.MountCall?.CompletesAt, Math.Round(s.Altitude, 3),
            health, maxHealth, health <= 0, speed, s.InputUntil, !ArtisanField.Supports(s.JobId) && career.AutoBattle,
            !ArtisanField.Supports(s.JobId) && (career.FieldCompanions || s.FullDutyParty != null), s.AggroImmuneUntil, null, s.LoadingUntil, tick < s.LoadingUntil,
            s.MountCall is { } call ? new FieldMountCallView(s.Id, call.MountId, call.StartedAt, call.CompletesAt, s.Companions.Select(c => c.Id).Prepend(s.Id).ToArray()) : null);
        if (s.Ruby!=null && ValidDive(s,career))
            self=self with {Movement="dive",Speed=TravelCatalog.DiveSpeed,Moving=w.IsClientWalking(s.Id)};
        else if (s.Ruby!=null && ValidSurface(s,career))
            self=self with {Movement="swim",Speed=TravelCatalog.SwimSpeed,Moving=w.IsClientWalking(s.Id)};
        var (companions,monsters) = VisibleActors(s);
        var exits = s.Territory.Map.Exits.Select(exit =>
        {
            var centre = exit.Centre;
            var distance = Math.Sqrt(Math.Pow(centre.X - s.Feet.X, 2) + Math.Pow(centre.Z - s.Feet.Z, 2));
            return new TerritoryExitView(exit.InstanceId, exit.DestinationTerritoryId, exit.DestinationName, ExitAction(exit), null,
                new TerritoryPointView(R(centre.X), R(centre.Y), R(centre.Z)), Math.Round(distance, 3), s.InsideExit == exit.InstanceId,
                s.StatusExit == exit.InstanceId ? s.Status : null);
        }).ToArray();
        var alive = s.Monsters.Count(m => m.State is not (MonsterState.Dead or MonsterState.StaticCover));
        return new FieldWorldView(s.Territory.Map.TerritoryId, s.Territory.Map.BgPath, s.Territory.Map.BgName, "ffxiv-world-metres-y-up", tick, w.Tick,
            self, companions, monsters, exits, exits.FirstOrDefault(e => e.Inside), Music(s), s.InCombat, s.Defeats.Recent.ToArray(),
            new FieldCountsView(s.Monsters.Length, alive, s.Monsters.Count(m => m.Active), s.Engaged.Count, monsters.Length), InterestRadius,
            s.StatusExit is null ? s.Status : null, territories.Npcs.Near(s.Territory.Map.TerritoryId, s.Feet), s.Territory.Map.PlaceName,
            s.Territory.Map.Defects, s.Territory.Spawns.Count == 0 ? "no-spawn-table" : null, s.Battle is null ? TerritoryTravel.Options(territories, runs, career, s.Territory.Map.TerritoryId, s.Feet) : null, BattleView(s, tick));
    }

    /// <summary>The session's combat snapshot for the HUD (casting, resources, engaged enemies), with only the latest events.</summary>
    public CombatSnapshot? Combat(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return null;
        var snapshot = s.World.Snapshot();
        return snapshot with { Events = snapshot.Events.Count > RecentEvents ? snapshot.Events.Skip(snapshot.Events.Count - RecentEvents).ToArray() : snapshot.Events };
    }

    public IReadOnlyList<MemberView> Members(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return [];
        var result = new List<MemberView>();
        foreach (var (owner, id, ai) in s.Companions.Select(c => (c.Owner, c.Id, true)).Prepend((s.Owner, s.Id, false)))
        {
            try
            {
                var profile = runs.GetCharacter(owner, id);
                result.Add(new MemberView(id, profile.Career.DisplayName, ai, profile.Run?.JobId ?? profile.Career.SelectedJobId,
                    profile.Career.Equipment, profile.Career.WornAppearances, profile.Career.Appearance));
            }
            catch (RuleException) { }
        }
        return result;
    }

    /// <summary>Re-add the human actor after an out-of-combat equipment or loadout change (keeps position).</summary>
    public void Refresh(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.InCombat) return;
        var profile = runs.GetCharacter(s.Owner, s.Id);
        if (profile.Run is not { Mode: RunMode.Field, Phase: RunPhase.Active }) return;
        s.World.RemoveActor(s.Id);
        AddActor(s.World, profile, ToCombat(s.Feet), false);
        s.World.SetAutoCast(s.Id, profile.Career.AutoBattle);
    }

    /// <summary>Sync a draft selection into the combat world.</summary>
    public void Sync(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return;
        if (runs.GetCharacter(s.Owner, s.Id).Run is { Mode: RunMode.Field, Phase: RunPhase.Active } run) s.World.SyncLoadout(s.Id, run);
    }

    // -------------------------------------------------------------------------------------------- test / measurement access
    internal (Vector3 Feet, bool InCombat, int Engaged, string RunId) Inspect(string characterId)
    {
        var s = sessions[characterId];
        return (s.Feet, s.InCombat, s.Engaged.Count, s.RunId);
    }
    internal void RetreatForCheck(string characterId, string monsterId, long tick)
    {
        var s = sessions[characterId];
        Kill(s, s.ById[monsterId], tick, "retreat");
    }

    internal CombatWorld WorldOf(string characterId) => sessions[characterId].World;
    // A recently defeated monster may already be absent from the visible set.
    internal FieldSpawn? DefeatedSpawn(string characterId, string monsterId) =>
        sessions.TryGetValue(characterId,out var s) && s.ById.TryGetValue(monsterId,out var m) &&
        m.State==MonsterState.Dead && !m.Held ? m.Spawn : null;

    internal string? MonsterState_(string characterId, string monsterId) =>
        sessions.TryGetValue(characterId, out var s) && s.ById.TryGetValue(monsterId, out var m) ? m.State.ToString() : null;
    internal Vector3? MonsterPosition(string characterId, string monsterId) =>
        sessions.TryGetValue(characterId, out var s) && s.ById.TryGetValue(monsterId, out var m) ? m.Position : null;
    internal void Teleport(string characterId, Vector3 feet)
    {
        var s = sessions[characterId];
        RemoveMoogle(s);
        s.Ruby=null;
        s.Feet = feet;
        s.World.PlaceActor(s.Id, ToCombat(feet));
        foreach (var companion in s.Companions)
            if (FollowPoint(s, companion.Slot, true) is { } stand) s.World.PlaceActor(companion.Id, ToCombat(stand));
        s.InsideExit = InsideExit(s)?.InstanceId;
        s.ExitArmed = s.InsideExit is null;
    }
    internal IReadOnlyList<string> CompanionIds(string characterId) => sessions[characterId].Companions.Select(c => c.Id).ToArray();

    /// <summary>
    /// Original-client route (docs/original-client-play.md, 2026-12-06): the installed client moves the human itself and reports
    /// its position. Places only the human (companions and monsters keep their own movement) and keeps exit tracking on the
    /// normal per-tick rule, so walking into an ExitRange transfers exactly as a server-driven walk does. False when absent.
    /// </summary>
    public bool SyncClientPosition(string characterId, Vector3 feet, double facing)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return false;
        if (RubyPosition(s,feet,facing,null) is bool result) return result;
        // The client repeats its position (rotation-only turns, idle resends) several times a second. Only a real move
        // relocates the combat actor, because a relocation interrupts a hard cast exactly as walking does in the game.
        var dxz = new Vector2(feet.X - s.Feet.X, feet.Z - s.Feet.Z).Length();
        var moved = dxz > 0.15f || Math.Abs(feet.Y - s.Feet.Y) > 0.5f;
        s.Facing = facing; s.Dx = s.Dz = s.Dy = 0;
        if (!moved) return true;
        if (s.Battle?.Archon != null && s.World.EncounterBound(s.Id, ArchonRun.ReturnId)) return false;
        s.Feet = feet;
        s.World.PlaceActor(s.Id, ToCombat(feet));
        if (s.Guard != null) ObserveMoogle(s, out _, out _);
        s.Unsaved = true;
        return true;
    }

    /// <summary>E11 (rule original-front-native-path-v1): the rules' walk route from <paramref name="from"/> to <paramref name="to"/> on
    /// the territory's walk graph (prebuilt or regional; PcbCombatGeometry.TryFindPath: grid A*, turning points only, world
    /// coordinates). False when the character is absent or no route is known (graph not built yet, goal off the graph).</summary>
    public bool FindWalkPath(string characterId, Vector3 from, Vector3 to, List<Vector3> waypoints)
    {
        waypoints.Clear();
        if (!sessions.TryGetValue(characterId, out var s)) return false;
        var geo = new PcbCombatGeometry(s.Territory.Map.Collision, Vector3.Zero) { Regions = s.Territory.Regions };
        var path = new List<CombatPoint>();
        if (!geo.TryFindPath(ToCombat(from), ToCombat(to), path)) return false;
        waypoints.AddRange(path.Select(ToWorld));
        return true;
    }

    /// <summary>E12 (rule original-front-native-path-v2): <see cref="FindWalkPath"/> across regional graphs. Full: a route to the
    /// goal; Partial: a route to the reachable point nearest the goal (re-plan from its end); Pending: the start tile's graph is
    /// still being built (retry, do not give up); None: no route.</summary>
    public PcbCombatGeometry.TowardResult FindWalkPathToward(string characterId, Vector3 from, Vector3 to, List<Vector3> waypoints)
    {
        waypoints.Clear();
        if (!sessions.TryGetValue(characterId, out var s)) return PcbCombatGeometry.TowardResult.None;
        var geo = new PcbCombatGeometry(s.Territory.Map.Collision, Vector3.Zero) { Regions = s.Territory.Regions };
        var path = new List<CombatPoint>();
        var r = geo.TryFindPathToward(ToCombat(from), ToCombat(to), path);
        waypoints.AddRange(path.Select(ToWorld));
        return r;
    }

    /// <summary>E22 (S152 review P6): start the walk graph of the tile under a grounded point (a roam goal's stand point, never a raw
    /// monster coordinate: each seed uses one of the tile's four seed slots) so the partial-route re-plan there does not wait.</summary>
    public void PrewarmWalk(string characterId, Vector3 groundedFeet)
    {
        if (sessions.TryGetValue(characterId, out var s)) s.Territory.Regions?.Prewarm(groundedFeet);
    }

    /// <summary>E11: a straight walk from <paramref name="from"/> to <paramref name="to"/> with the rules' character mover (1 m steps)
    /// meets no wall, ledge or dead stop and ends within 0.6 m of the goal (planar).</summary>
    public bool DirectlyWalkable(string characterId, Vector3 from, Vector3 to)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return false;
        var mover = s.Territory.Map.Collision.Mover;
        var pos = from;
        for (var guard = 0; guard < 400; guard++)
        {
            var dx = to.X - pos.X; var dz = to.Z - pos.Z; var d = MathF.Sqrt(dx * dx + dz * dz);
            // E22 (our-code-review P1b): planar arrival alone accepted the foot of a ledge whose top was the target (+160.13 in S152:
            // detour to y -2.69, player ended at -4.106). Arrival now also needs the end height within 0.8 m of the target.
            if (d < 0.6f) return MathF.Abs(pos.Y - to.Y) <= 0.8f;
            var step = MathF.Min(1f, d);
            var r = mover.Move(pos, new Vector3(dx / d * step, 0, dz / d * step));
            if (r.Blocked || r.Dropped) return false;
            var adv = MathF.Sqrt((r.Position.X - pos.X) * (r.Position.X - pos.X) + (r.Position.Z - pos.Z) * (r.Position.Z - pos.Z));
            if (adv < step * 0.5f) return false;
            pos = r.Position;
        }
        return false;
    }

    /// <summary>E11 (rule original-front-manual-move-v1): like <see cref="SyncClientPosition"/>, for a report the host judged to be the
    /// human walking by itself (not a host-started MoveTo or warp): CombatWorld.NoteClientWalk (cast interrupted as in the original,
    /// planners see a moving actor for <paramref name="holdSeconds"/>). Returns true when the report was a real move.</summary>
    public bool SyncClientWalk(string characterId, Vector3 feet, double facing, double holdSeconds)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return false;
        if (RubyPosition(s,feet,facing,holdSeconds) is bool result) return result;
        var dxz = new Vector2(feet.X - s.Feet.X, feet.Z - s.Feet.Z).Length();
        var moved = dxz > 0.15f || Math.Abs(feet.Y - s.Feet.Y) > 0.5f;
        s.Facing = facing; s.Dx = s.Dz = s.Dy = 0;
        if (!moved) return false;
        if (s.Battle?.Archon != null && s.World.EncounterBound(s.Id, ArchonRun.ReturnId)) return false;
        s.Feet = feet;
        s.World.NoteClientWalk(s.Id, ToCombat(feet), holdSeconds);
        if (s.Guard != null) ObserveMoogle(s, out _, out _);
        s.Unsaved = true;
        return true;
    }

    // -------------------------------------------------------------------------------------------- helpers
    private static CombatPoint ToCombat(Vector3 world) => new(Math.Round(world.X, 4), Math.Round(world.Z, 4), Math.Round(world.Y, 4));
    private static Vector3 ToWorld(CombatPoint p) => new((float)p.X, (float)p.Y, (float)p.Z);
    private static double Planar(Vector3 a, Vector3 b) => Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));
    private static ulong Next(Session s)
    {
        s.Random ^= s.Random << 13; s.Random ^= s.Random >> 7; s.Random ^= s.Random << 17;
        return s.Random;
    }
    private static Operation ServerOperation(string owner, string character, string purpose) =>
        new("authority-" + StableId(character + "\0" + purpose), owner, character);
    private static string StableId(string value) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value)))[..24].ToLowerInvariant();
    private static ulong StableSeed(string value) => BitConverter.ToUInt64(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
}

/// <summary>Read-only view of the lazily built field data: reading a value builds that field; keys never do.</summary>
internal sealed class LazyFieldDictionary(Dictionary<int, Lazy<FieldTerritory>> source) : IReadOnlyDictionary<int, FieldTerritory>
{
    public FieldTerritory this[int key] => source[key].Value;
    public IEnumerable<int> Keys => source.Keys;
    public IEnumerable<FieldTerritory> Values => source.Values.Select(v => v.Value);
    public int Count => source.Count;
    public bool ContainsKey(int key) => source.ContainsKey(key);
    public bool TryGetValue(int key, [System.Diagnostics.CodeAnalysis.MaybeNullWhen(false)] out FieldTerritory value)
    {
        if (source.TryGetValue(key, out var lazy)) { value = lazy.Value; return true; }
        value = null;
        return false;
    }
    public IEnumerator<KeyValuePair<int, FieldTerritory>> GetEnumerator() =>
        source.Select(pair => new KeyValuePair<int, FieldTerritory>(pair.Key, pair.Value.Value)).GetEnumerator();
    System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() => GetEnumerator();
}
