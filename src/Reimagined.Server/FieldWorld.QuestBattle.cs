using System.Numerics;
using Reimagined.Combat;
using Reimagined.Geometry;
using Reimagined.Runs;

namespace Reimagined.Server;

/// <summary>A battle talk line as it was emitted (key and text from the TC quest-battle text; Trigger = the adaptation's rule).</summary>
public sealed record FieldBattleTalkView(long Tick, string Key, string Text, string? Speaker, string Trigger);
public sealed record FieldBattleEnemyView(string Param, string MonsterId, int BNpcNameId, string Name, string NameStatus, int BNpcBaseId, int ModelChara,
    double Scale, int Wave, bool Boss, string State);
/// <summary>state.world.questBattle while the character is inside an adapted quest battle (docs/server-v31.md "Quest battles").</summary>
public sealed record FieldQuestBattleView(int QuestId, string QuestName, int QuestBattleId, int TerritoryTypeId, string Rule, bool Adapted, string Label,
    int Wave, int Waves, string WinText, string WinBasis, string? Outcome, long? ReturnAt, int ReturnTerritoryId,
    IReadOnlyList<FieldBattleEnemyView> Enemies, IReadOnlyList<FieldBattleTalkView> Talk, IReadOnlyList<StoryBattleCutscene> Cutscenes,
    string? AllyName, string? AllyKit, string LoseRule, string? TimeLimit, string TimeLimitNote, string StartBasis, string LevelBasis,
    IReadOnlyList<string> NotUsed, IReadOnlyList<string> Sources, string? OutcomeReason = null, int StalemateSeconds = FieldWorlds.QuestBattleStalemateSeconds,
    double? SecondsSinceDamage = null, string PartyRule = FieldWorlds.QuestBattleCompanionRule, bool CompanionsRecruited = false, string? CompanionsLeave = null);
/// <summary>A battle that ended (won, lost or abandoned) and is due to return the player to the launch point.</summary>
public sealed record FinishedQuestBattle(string Owner, string CharacterId, int QuestId, int TodoIndex, string Outcome, TownLocation Launch, string Nonce);

/// <summary>
/// Adapted quest battles (rule qb-adapt-v1): a private session on the baked pack of the battle territory's scene, holding only
/// the duty's own placements (waves by param group, force-engaged, no leash, no respawn), the script's party NPC as an AI
/// companion and the player; the regular companions join only when the duty has no script ally (qb-companions-v1). Player KO loses (retry from the launch talk, no penalty);
/// the win targets falling wins. The position is never saved: the saved location stays at the launch point.
/// </summary>
public sealed partial class FieldWorlds
{
    public const string QuestBattleRule = StoryQuestBattle.Rule;
    public const string QuestBattleRunPrefix = "quest-battle.";
    /// <summary>
    /// Project rule (2026-12-05, owner direction: all content is played with AI companions): a duty with no script party NPC (`INIT_P_POP_*`) takes the player's
    /// regular AI companions (same roster, same legal skill pools and auto-casting as in the field); a duty that has script allies keeps only those.
    /// </summary>
    public const string QuestBattleCompanionRule = "qb-companions-v1";
    /// <summary>Seconds between the result and the return to the launch point (adaptation; the client shows the result meanwhile).</summary>
    public const int QuestBattleReturnSeconds = 3;
    /// <summary>
    /// Stalemate guard (qb-stalemate-v1, project rule): when neither side loses any health for this long the duty ends as
    /// "stalemate" and the player returns to the launch point without penalty. 60 s is many times the longest gap between hits
    /// in a fight that is going on (a 2.5 s GCD, enemy recoveries of a few seconds, the slowest wave so far 15.9 s in total).
    /// </summary>
    public const int QuestBattleStalemateSeconds = 60;
    public const string QuestBattleStalemateRule = "qb-stalemate-v1";

    private sealed class QuestBattleRun
    {
        public required StoryQuestBattle Def;
        public required int TodoIndex;
        public required TownLocation Launch;
        public int Wave;
        public InquestPickup? Pickup;
        public StationaryRoles? Stationary;
        public ContestRun? Contest;
        public ArchonRun? Archon;
        public bool Instance;      // E27 quest-battle: set only by StartQuestBattleInstance (FieldWorld.QuestBattleInstance.cs)
        public string? Outcome, OutcomeReason;
        public long EndsAt = -1, StartedAt;
        /// <summary>Stalemate guard: combat tick (excludes loading and cutscenes) of the last health loss on either side, and the side totals seen on the previous tick.</summary>
        public long LastDamageAt = -1;
        public int LastPartyHealth = -1, LastFoeHealth = -1;
        public bool Reported;
        public readonly List<FieldBattleTalkView> Talk = [];
        public readonly HashSet<string> Said = new(StringComparer.Ordinal);
    }

    private readonly Dictionary<int, FieldTerritory> battleFields = [];
    public List<string> QuestBattleIssues { get; } = [];

    /// <summary>Regional walk-graph state of the character's territory (diagnostics and checks only).</summary>
    public string? RegionsDebug(string characterId) => sessions.TryGetValue(characterId, out var s)
        ? $"requested {s.Territory.Regions.Requested} built {s.Territory.Regions.Built} ready {s.Territory.Regions.Ready} discarded {s.Territory.Regions.Discarded} maxMs {s.Territory.Regions.MaxBuildMs:F0} totalMs {s.Territory.Regions.TotalBuildMs:F0}"
        : null;

    /// <summary>Route probe on the session's own regional graphs (diagnostics and checks only).</summary>
    public string? RouteDebug(string characterId, Vector3 from, Vector3 to)
    {
        if (!sessions.TryGetValue(characterId, out var s)) return null;
        var geo = new PcbCombatGeometry(s.Territory.Map.Collision, Vector3.Zero) { Regions = s.Territory.Regions };
        var g = s.Territory.Map.Collision.WalkGraph ?? s.Territory.Regions.For(from);
        var path = new List<CombatPoint>();
        var ok = geo.TryFindPath(ToCombat(from), ToCombat(to), path);
        return $"prebuilt {s.Territory.Map.Collision.WalkGraph is not null} graph {(g is null ? "none" : g.NodeCount + " nodes")} fromNode {g?.FindNode(from)} toNode {g?.FindNode(to)} path {ok} ({path.Count} wp)";
    }

    public bool InQuestBattle(string characterId) => sessions.TryGetValue(characterId, out var s) && s.Battle is not null;

    private FieldTerritory BattleField(StoryQuestBattle def, TerritoryMap host)
    {
        if (battleFields.TryGetValue(def.QuestBattleId, out var cached)) return cached;
        var map = new TerritoryMap { TerritoryId = def.TerritoryTypeId, BgPath = host.BgPath, BgName = host.BgName,
            CollisionSource = new Lazy<TerritoryCollision>(() => host.Collision), Exits = [], Pops = new Dictionary<long, TerritoryPop>(),
            Kind = "quest-battle", PlaceName = def.QuestName, Defects = host.Defects };
        var regions = fields.TryGetValue(host.TerritoryId, out var open) ? open.Value.Regions : new RegionalWalkGraphs(host.Collision);
        var field = new FieldTerritory { Map = map, Spawns = [], MusicRanges = [], Regions = regions, Grid = new Dictionary<(int, int), int[]>(),
            GroundedPops = new Dictionary<long, Vector3>(), RunFieldId = QuestBattleRunPrefix + def.QuestBattleId,
            BaseSituation = fields.TryGetValue(host.TerritoryId, out var f) && f.IsValueCreated ? f.Value.BaseSituation : 0 };
        battleFields[def.QuestBattleId] = field;
        return field;
    }

    /// <summary>Start the duty. The caller has already removed the character from town or field (its saved location = <paramref name="launch"/>).</summary>
    public void StartQuestBattle(Career career, StoryQuestBattle def, int todoIndex, TerritoryMap host, TownLocation launch, long tick)
    {
        if (def.QuestId == 70057 || def.QuestBattleId == 5060) throw ArchonRequired();
        if (sessions.ContainsKey(career.CharacterId)) throw new RuleException("quest-battle-busy", "請先離開目前的區域。");
        var field = BattleField(def, host);
        var feet = FieldTerritory.Stand(field.Map.Collision, new Vector3((float)def.StartX, (float)def.StartY, (float)def.StartZ))
            ?? throw new RuleException("quest-battle-no-floor", $"QuestBattle {def.QuestBattleId}: no standable floor at the start point.");
        PrepareBattleRoutes(field, def, feet);
        var battle = new QuestBattleRun { Def = def, TodoIndex = todoIndex, Launch = launch, StartedAt = tick };
        // qb-companions-v1 (project rule, 2026-12-05): a duty without script allies (INIT_P_POP_*) takes the player's regular AI companions; a duty with script allies keeps only those.
        Start(career, field, feet, def.StartYaw, tick, null, null, companions: def.Allies.Count == 0, battle: battle);
        var s = sessions[career.CharacterId];
        foreach (var ally in def.Allies.Where(a => a.Wave <= 1)) AddBattleAlly(s, def, ally, tick);
    }

    /// <summary>
    /// The walk-graph tiles of every enemy and ally placement and of the start point are requested when the duty starts (enemies
    /// first, so their floods seed the tile; the shared regional graphs also re-seed for a requester outside a tile's graphs). The
    /// builds run in the background (several seconds of wall time on w1f2); until they finish an enemy walks straight. The tick
    /// thread never waits; checks that run ticks faster than real time call <see cref="WaitQuestBattleRoutes"/>.
    /// </summary>
    private void PrepareBattleRoutes(FieldTerritory field, StoryQuestBattle def, Vector3 start)
    {
        foreach (var p in BattleRoutePoints(field, def, start)) field.Regions.Prewarm(p);
    }

    // The admission probe and the spawn tick must ask exactly the same floor question.
    private static Vector3? BattleHome(TerritoryMap map, StoryBattleEnemy enemy)
    {
        var point=new Vector3((float)enemy.X,(float)enemy.Y,(float)enemy.Z);
        return float.IsFinite(point.X) && float.IsFinite(point.Y) && float.IsFinite(point.Z)
            ? FieldTerritory.Stand(map.Collision,point,1.5f,6f) : null;
    }

    public static bool QuestBattleGrounded(TerritoryMap map, StoryQuestBattle def)
    {
        var start=new Vector3((float)def.StartX,(float)def.StartY,(float)def.StartZ);
        return float.IsFinite(start.X) && float.IsFinite(start.Y) && float.IsFinite(start.Z) &&
            FieldTerritory.Stand(map.Collision,start)!=null && def.Enemies.Count>0 &&
            def.Enemies.All(enemy=>BattleHome(map,enemy)!=null);
    }

    private static List<Vector3> BattleRoutePoints(FieldTerritory field, StoryQuestBattle def, Vector3 start)
    {
        var points = new List<Vector3>();
        foreach (var e in def.Enemies)
            if (BattleHome(field.Map,e) is { } home) points.Add(home);
        foreach (var ally in def.Allies)
            if (FieldTerritory.Stand(field.Map.Collision, new Vector3((float)ally.X, (float)ally.Y, (float)ally.Z), 3f, 30f) is { } at) points.Add(at);
        points.Add(start);
        return points;
    }

    /// <summary>
    /// Checks and the chain walk only: block until the duty's walk-graph tiles are built and each placement and the start lie in a
    /// graph of their tile (or the timeout passes). Returns the wall-clock milliseconds waited and the points still outside a graph.
    /// </summary>
    public (double Ms, IReadOnlyList<Vector3> Missing) WaitQuestBattleRoutes(string characterId, TimeSpan timeout)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Battle is not { } b) return (0, []);
        var watch = System.Diagnostics.Stopwatch.StartNew();
        var start = FieldTerritory.Stand(s.Territory.Map.Collision, new Vector3((float)b.Def.StartX, (float)b.Def.StartY, (float)b.Def.StartZ)) ?? s.Feet;
        var points = BattleRoutePoints(s.Territory, b.Def, start);
        List<Vector3> missing;
        do
        {
            s.Territory.Regions.WaitIdle(timeout - watch.Elapsed);
            missing = points.Where(p => s.Territory.Regions.For(p) is not { } g || PcbCombatGeometry.NearestNode(g, p, RegionalWalkGraphs.ContainRadius) < 0).ToList();
        } while (missing.Count > 0 && watch.Elapsed < timeout && s.Territory.Regions.Building);
        return (watch.Elapsed.TotalMilliseconds, missing);
    }

    /// <summary>The script's party NPC as an AI member under the companion rules (job from CompanionPlanner for its role).</summary>
    private static string BattleAllyId(Session s, StoryQuestBattle def, StoryBattleAlly ally) =>
        "companion-" + StableId(s.Id + ":qb-ally:" + (def.Allies.Count(a => a.BNpcBaseId == ally.BNpcBaseId) > 1 ? ally.Param : ally.BNpcBaseId.ToString()));

    private void AddBattleAlly(Session s, StoryQuestBattle def, StoryBattleAlly ally, long tick)
    {
        var aiOwner = "companions-" + s.Owner;
        // Id by BNpcBase (as before) unless two party placements share a base (then by param).
        var id = BattleAllyId(s,def,ally);
        if (s.Companions.Any(c => c.Id == id)) return;
        var slot = s.Companions.Count;
        try
        {
            var leader = runs.GetCharacter(s.Owner, s.Id);
            var leaderRun = leader.Run!;
            var plan = CompanionPlanner.PlanRoles(catalog, leaderRun.JobId, leaderRun.PermanentLevelAtEntry, [ally.Role]).First();
            if (!runs.ListCharacters(aiOwner).Any(c => c.CharacterId == id))
                runs.CreateCharacter(ServerOperation(aiOwner, id, "create"), catalog.Job(plan.JobId).BaseJobId ?? plan.JobId, ally.DisplayName);
            var profile = runs.GetCharacter(aiOwner, id);
            if (profile.Run is { } existing)
            {
                if (existing.Mode == RunMode.Field) runs.EndFieldRun(ServerOperation(aiOwner, id, "end-field-" + existing.Id), existing.Id);
                else
                {
                    if (existing.Phase == RunPhase.Active) runs.FailRun(ServerOperation(aiOwner, id, "abandon-" + existing.Id));
                    runs.SettleRun(ServerOperation(aiOwner, id, "settle-" + existing.Id), existing.Id);
                }
            }
            runs.ApplyCompanionPlan(ServerOperation(aiOwner, id, "companion-plan-" + s.RunId + "-" + s.Nonce), plan);
            profile = runs.EnterFieldRun(ServerOperation(aiOwner, id, "field-companion-" + s.RunId + "-" + s.Nonce), s.Territory.FieldId, plan.BuildId,
                StableSeed(id + s.Nonce));
            var at = FieldTerritory.Stand(s.Territory.Map.Collision, new Vector3((float)ally.X, (float)ally.Y, (float)ally.Z), 3f, 30f) ?? s.Feet;
            if (Planar(at, s.Feet) < 1) at = FollowPoint(s, slot, true) ?? s.Feet;
            AddActor(s.World, profile, ToCombat(at), true, WeaponOf(leader, leaderRun));
            s.World.SetAutoPilot(id, false);
            s.Companions.Add(new Companion { Id = id, Owner = aiOwner, Name = ally.DisplayName, JobId = profile.Run!.JobId, Slot = slot });
        }
        catch (Exception error) when (error is RuleException or ArgumentException or InvalidOperationException)
        {
            QuestBattleIssues.Add($"QuestBattle {def.QuestBattleId} ally {ally.DisplayName}: {error.Message}");
            s.Status = "quest-battle-ally-unavailable: " + error.Message;
        }
    }

    private void SpawnWave(Session s, QuestBattleRun b, StoryBattleWave wave, long tick)
    {
        var def = b.Def;
        b.Wave = wave.Wave;
        // Adapted QB62 reinforcements in companion mode. The tank takes initial
        // contact only. Normal enmity applies from then on, with the player as fallback.
        var contact = s.Id;
        if (b.Instance && def is { QuestBattleId:62, QuestId:66519, TerritoryTypeId:304 } && wave.Wave>1 &&
            s.Companions.FirstOrDefault(c=>catalog.Job(c.JobId).PartyRole=="tank" &&
                s.World.TryGetActor(c.Id,out _,out var hp,out _) && hp>0) is {} tank)
            contact = tank.Id;
        var loaded = fields.Values.Where(f => f.IsValueCreated).SelectMany(f => f.Value.Spawns).ToArray();
        foreach (var param in wave.Members)
        {
            var e = def.Enemies.First(x => x.Param == param);
            var key = $"qb{def.QuestBattleId}.{param}";
            var home = BattleHome(s.Territory.Map,e);
            if (home is null) { QuestBattleIssues.Add($"{key}: no standable floor near ({e.X:F1},{e.Y:F1},{e.Z:F1})"); continue; }
            var look = loaded.FirstOrDefault(a => a.BNpcBaseId == e.BNpcBaseId) ?? loaded.FirstOrDefault(a => a.BNpcNameId == e.BNpcNameId);
            // E19: quest-battle enemies deliberately keep v1 max HP (FieldMonsterRules.Health), not original-front-monster-hp-v2:
            // waves of several enemies, scripted NPC allies and per-battle objectives are a separate balance question
            // (scope recorded in data/original-client/monster-hp-v2.json); the v2 table is the solo at-level ordinary-monster rule only.
            var template = new EnemyDefinition(key, e.DisplayName, new CombatPoint(home.Value.X, home.Value.Z, home.Value.Y), FieldMonsterRules.Health(def.Level),
                false, FieldMonsterRules.RunExperience, look?.ModelPath ?? "", [FieldMonsterRules.Strike(def.Level)],
                $"QuestBattle {def.QuestBattleId} {param} (Level {e.LevelId}, BNpcBase {e.BNpcBaseId}); {def.Label}; stats {FieldMonsterRules.Rule} at quest level {def.Level}.",
                NativeMaterialVariant: look?.Variant ?? 1, PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach);
            if (b.Archon != null) template = ArchonRun.Combatant(e, template);
            if (b.Stationary is { } roles) template = roles.Apply(b.Instance, def, e, template);
            if (b.Contest != null && e.LevelId == 4295470)
                template = template with { TargetPriority = 1 }; // automatic selection after a defused bomb
            var spawn = new FieldSpawn(key, e.LevelId, "quest-battle." + def.QuestBattleId, e.BNpcNameId, e.DisplayName, e.BNpcBaseId, def.Level, home.Value, e.Yaw,
                "passive", 0, 0, 1e6, int.MaxValue / 120, 0, look?.ModelPath, look?.Variant ?? 1, e.Scale, template,
                $"{QuestBattleRule} ({FieldMonsterRules.Rule}); name {e.NameStatus}") { IsStaticCover = !template.Targetable };
            var monster = new Monster { Spawn = spawn, Position = home.Value, Facing = e.Yaw, Health = template.MaxHealth, State = MonsterState.Idle,
                QuestKey = key, NameStatus = e.NameStatus };
            s.QuestMonsters[key] = monster;
            s.ById[key] = monster;
            if (spawn.IsStaticCover) { monster.State = monster.RestState; continue; }
            // Force-engaged: the duty's enemies fight at once (no sight/hearing, no level-gap rule).
            Engage(s, monster, contact, tick);
            if (contact!=s.Id && monster.State==MonsterState.Engaged)
                s.World.AddEnmity(key,s.Id,1e-3);
        }
        foreach (var ally in def.Allies.Where(a => a.Wave == wave.Wave && wave.Wave > 1)) AddBattleAlly(s, def, ally, tick);
        foreach (var line in def.Talk.Where(t => t.Trigger == "wave:" + wave.Wave)) Say(b, line, tick);
        b.LastDamageAt = s.World.Tick; // a new wave restarts the stalemate clock
    }

    private static void Say(QuestBattleRun b, StoryBattleTalk line, long tick)
    {
        if (b.Said.Add(line.Key)) b.Talk.Add(new(tick, line.Key, line.Text, line.Speaker, line.Trigger));
    }

    private Monster? BattleMonster(Session s, string param) => s.QuestMonsters.GetValueOrDefault($"qb{s.Battle!.Def.QuestBattleId}.{param}");

    /// <summary>One tick of the duty (after the combat state update): waves, talk triggers, win and lose.</summary>
    private void UpdateBattle(Session s, long tick)
    {
        var b = s.Battle!;
        if (b.Outcome is not null || tick < s.LoadingUntil) return;
        var def = b.Def;
        if (b.Archon is { } archon)
        {
            archon.Step(this, s, b, tick);
            return;
        }
        if (b.Instance && def.Waves.Count == 0)      // E27 instance mode with no enemy (test token noenemies): only a KO ends it here, never an empty win
        {
            s.World.TryGetActor(s.Id, out _, out var alone, out _);
            if (alone <= 0) Finish(s, b, "lost", tick);
            return;
        }
        // Check before advancing a wave, including simultaneous defeat of the last enemy.
        if (b.Instance && def.ProtectedAllyLevelRow>0 &&
            (def.Allies.FirstOrDefault(a=>a.LevelId==def.ProtectedAllyLevelRow) is not {} ally ||
             !s.World.TryGetActor(BattleAllyId(s,def,ally),out _,out var allyHealth,out _) || allyHealth<=0))
        { Finish(s,b,"lost",tick); return; }
        if (b.Wave == 0) SpawnWave(s, b, def.Waves[0], tick);
        // A missing placement must not count as a defeated enemy in the escort.
        if (b.Instance && def.ProtectedAllyLevelRow>0 &&
            def.Waves.First(w=>w.Wave==b.Wave).Members.Any(p=>BattleMonster(s,p)==null))
        { Finish(s,b,"lost",tick); return; }
        s.World.TryGetActor(s.Id, out _, out var health, out var max);
        if (health <= 0) { Finish(s, b, "lost", tick); return; }
        if (b.Contest is { } contest)
        {
            UpdateContest(s, b, contest, tick, health);
            return;
        }
        foreach (var line in def.Talk)
        {
            if (b.Said.Contains(line.Key)) continue;
            var parts = line.Trigger.Split(':');
            if (parts[0] == "player-hp" && max > 0 && health <= max * double.Parse(parts[1], System.Globalization.CultureInfo.InvariantCulture)) Say(b, line, tick);
            if (parts[0] == "hp" && parts.Length == 3 && BattleMonster(s, parts[1]) is { State: MonsterState.Engaged } m &&
                m.Health <= m.Spawn.Template.MaxHealth * double.Parse(parts[2], System.Globalization.CultureInfo.InvariantCulture)) Say(b, line, tick);
        }
        if (b.Pickup is { } pickup)
        {
            // Keep KO, abandon and the host time limit active while the player searches.
            if (pickup.Ready || pickup.AfterWave(def,b.Wave,p=>BattleMonster(s,p) is {State:MonsterState.Dead})) return;
        }
        else if (def.QuestBattleId != QuestContest.Battle && def.WinParams.All(p => BattleMonster(s, p) is { State: MonsterState.Dead }))
        { Finish(s, b, "won", tick); return; }
        var current = def.Waves.First(w => w.Wave == b.Wave);
        if (current.Members.All(p => BattleMonster(s, p) is null or { State: MonsterState.Dead }) && def.Waves.FirstOrDefault(w => w.Wave > b.Wave) is { } next)
            SpawnWave(s, b, next, tick);
        // Stalemate guard (qb-stalemate-v1): any health loss on either side (player, party NPC, duty enemies, kills included) keeps the duty going.
        var party = Math.Max(0, health) + s.Companions.Sum(c => s.World.TryGetActor(c.Id, out _, out var h, out _) ? Math.Max(0, h) : 0);
        var foes = s.QuestMonsters.Values.Sum(m => m.State == MonsterState.Dead ? 0 : Math.Max(0, m.Health));
        if (b.LastDamageAt < 0 || (b.LastPartyHealth >= 0 && party < b.LastPartyHealth) || (b.LastFoeHealth >= 0 && foes < b.LastFoeHealth)) b.LastDamageAt = s.World.Tick;
        b.LastPartyHealth = party; b.LastFoeHealth = foes;
        if (s.World.Tick - b.LastDamageAt >= QuestBattleStalemateSeconds * (long)CombatWorld.TicksPerSecond)
        {
            Finish(s, b, "stalemate", tick);
            b.OutcomeReason = $"{QuestBattleStalemateRule}: 雙方 {QuestBattleStalemateSeconds} 秒內都沒有造成傷害，戰鬥中止。已返回出發地點，沒有懲罰；再和發起戰鬥的人物對話即可重試。 " +
                $"(no damage by either side for {QuestBattleStalemateSeconds} s; returned to the launch point without penalty)";
        }
    }

    private void Finish(Session s, QuestBattleRun b, string outcome, long tick)
    {
        if (outcome == "won" && b.Def.QuestBattleId == QuestContest.Battle && b.Contest?.Victory == null)
            outcome = "lost";
        if (outcome == "won" && (b.Def.QuestId == 70057 || b.Def.QuestBattleId == 5060) && b.Archon?.Ready != true)
            outcome = "lost";
        if (outcome != "won") { b.Contest?.Cancel(); b.Archon?.Cancel(); }
        b.Outcome = outcome;
        b.EndsAt = tick + QuestBattleReturnSeconds * CombatWorld.TicksPerSecond;
        // Surviving enemies leave the fight (the duty is over either way).
        foreach (var m in s.Engaged.ToArray()) Disengage(s, m, tick, "quest-battle-" + outcome);
        foreach (var (key, m) in s.QuestMonsters.ToArray())
            if (m.State != MonsterState.Dead) { s.QuestMonsters.Remove(key); s.ById.Remove(m.Spawn.Id); }
        s.InCombat = false;
    }

    /// <summary>quest-battle-leave: give up (counts as lost: no step, no penalty).</summary>
    public void AbandonQuestBattle(string characterId, long tick)
    {
        if (!sessions.TryGetValue(characterId, out var s) || s.Battle is not { } b) throw new RuleException("quest-battle-none", "目前不在副本戰鬥中。");
        if (b.Outcome is null) { Finish(s, b, "abandoned", tick); b.EndsAt = tick; }
    }

    /// <summary>Battles whose result is in and whose return delay passed (each reported once).</summary>
    public IReadOnlyList<FinishedQuestBattle> TakeFinishedQuestBattles(long tick)
    {
        var done = new List<FinishedQuestBattle>();
        foreach (var s in sessions.Values)
            if (s.Battle is { Outcome: { } outcome, Reported: false } b && tick >= b.EndsAt)
            {
                b.Reported = true;
                done.Add(new(s.Owner, s.Id, b.Def.QuestId, b.TodoIndex, outcome, b.Launch, s.Nonce));
            }
        return done;
    }

    /// <summary>A quest-battle run with no session (restart, idle suspend): ended, so the character resumes at the launch point.</summary>
    public CharacterView DropStaleQuestBattle(CharacterView profile)
    {
        if (profile.Run is { Mode: RunMode.Field } run && run.DungeonId.StartsWith(QuestBattleRunPrefix, StringComparison.Ordinal) &&
            !sessions.ContainsKey(profile.Career.CharacterId))
        {
            EndRun(profile.Career.OwnerId, profile.Career.CharacterId, "quest-battle-abandoned");
            return runs.GetCharacter(profile.Career.OwnerId, profile.Career.CharacterId);
        }
        return profile;
    }

    private FieldQuestBattleView? BattleView(Session s, long tick)
    {
        if (s.Battle is not { } b) return null;
        var def = b.Def;
        return new(def.QuestId, def.QuestName, def.QuestBattleId, def.TerritoryTypeId, QuestBattleRule, true, def.Label, b.Wave, def.Waves.Count, def.WinText,
            def.WinBasis, b.Outcome, b.Outcome is null ? null : b.EndsAt, b.Launch.TerritoryId,
            def.Enemies.Select(e =>
            {
                var m = BattleMonster(s, e.Param);
                return new FieldBattleEnemyView(e.Param, $"qb{def.QuestBattleId}.{e.Param}", e.BNpcNameId, e.DisplayName, e.NameStatus, e.BNpcBaseId,
                    e.ModelChara, e.Scale, e.Wave, e.Boss, m is null ? (b.Wave >= e.Wave && b.Outcome is not null ? "removed" : "not-spawned")
                        : m.State.ToString().ToLowerInvariant());
            }).ToArray(),
            b.Talk.ToArray(), def.Cutscenes, def.Ally?.DisplayName, def.Ally?.Kit, def.LoseRule, null, def.TimeLimitNote, def.StartBasis, def.LevelBasis,
            def.NotUsed, def.Sources, b.OutcomeReason, QuestBattleStalemateSeconds,
            b.Outcome is null && b.LastDamageAt >= 0 ? Math.Round((s.World.Tick - b.LastDamageAt) / (double)CombatWorld.TicksPerSecond, 1) : null,
            b.Archon != null ? "qb5060: solo" : def.Allies.Count == 0 ? QuestBattleCompanionRule + ": regular companions recruited for this duty" : QuestBattleCompanionRule + ": script allies only",
            def.Allies.Count == 0 && s.Companions.Count > 0,
            def.Allies.Count == 0 && s.Companions.Count > 0 ? "leave when the duty ends (their runs end with it: companion-<reason>)" : null);
    }
}
