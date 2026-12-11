using Reimagined.Combat;
using Reimagined.Runs;
namespace Reimagined.Server;

public sealed class EncounterSettings
{
    private readonly Dictionary<string, EncounterSet> byId = new(StringComparer.Ordinal);
    public EncounterSet Default { get; }
    public IReadOnlyList<EncounterSet> Routes { get; }
    public IReadOnlyList<EncounterSet> StoryRoutes { get; }
    public IReadOnlyList<EncounterSet> JobTrials { get; }
    public IReadOnlyList<EncounterSet> FieldRoutes { get; }
    public IReadOnlyDictionary<string, EquipmentDefinition> Equipment { get; }
    public IReadOnlyDictionary<string, FieldQuest> Quests { get; }

    public EncounterSettings(IReadOnlyList<EncounterSet> routes, IReadOnlyList<EncounterSet>? jobTrials = null,
        IReadOnlyList<EncounterSet>? storyRoutes = null,IReadOnlyList<EncounterSet>? fieldRoutes = null,
        IEnumerable<EquipmentDefinition>? questEquipment = null)
    {
        if (routes.Count == 0) throw new InvalidDataException("At least one route must be configured.");
        Routes = routes.ToArray();
        JobTrials = jobTrials?.ToArray() ?? [];
        FieldRoutes = fieldRoutes?.ToArray() ?? [];
        StoryRoutes = storyRoutes?.ToArray() ?? [];
        Default = Routes[0];
        var items = new Dictionary<string, EquipmentDefinition>(StringComparer.Ordinal);
        var quests = new Dictionary<string, FieldQuest>(StringComparer.Ordinal);
        foreach (var route in Routes.Concat(JobTrials).Concat(StoryRoutes).Concat(FieldRoutes))
        {
            route.Validate();
            if (!byId.TryAdd(route.Dungeon.Id, route)) throw new InvalidDataException($"Duplicate route: {route.Dungeon.Id}");
            foreach (var equipment in route.Adventure?.Equipment ?? [])
            {
                if (items.TryGetValue(equipment.Id, out var existing) && existing != equipment)
                    throw new InvalidDataException($"Conflicting equipment: {equipment.Id}");
                items[equipment.Id] = equipment;
            }
            if (route.Adventure?.Quest is { } quest && !quests.TryAdd(quest.Id, quest))
                throw new InvalidDataException($"Duplicate field quest: {quest.Id}");
        }
        foreach (var item in questEquipment ?? []) items.Add(item.Id,item);
        foreach (var (alias,id,name,jobs) in new (string,int,string,string[])[]
        {
            ("starter.thm.staff",2055,"風化咒杖",["THM","BLM"]),
            ("starter.cnj.cane",1995,"風化牧杖",["CNJ","WHM"]),
            ("starter.mrd.axe",1749,"風化戰斧",["MRD","WAR"])
        })
        {
            var native=items.GetValueOrDefault("item."+id) ?? new EquipmentDefinition(alias,name,"weapon",AllowedJobs:jobs,SourceItemId:id);
            items[alias]=native with {Id=alias};
        }
        if (questEquipment!=null && byId.Values.SelectMany(r=>r.Adventure?.NativeEquipment ?? []).Any(id=>!items.ContainsKey("item."+id)))
            throw new InvalidDataException("Native dungeon drop is absent from the item catalogue.");
        Equipment = items;
        Quests = quests;
    }

    public EncounterSet Get(string? id) => id is null ? Default : byId.TryGetValue(id, out var route) ? route
        : throw new RuleException("route-unavailable", id);
}

/// <summary>Hand-set flat arena bounds (legacy). Opts into the per-axis wall slide so diagonals along a bound keep moving.</summary>
public sealed record ArenaBounds(double HalfWidth, double HalfDepth, bool[]? Walkable=null) : IPerAxisSlideGeometry
{
    public bool CanStand(CombatPoint position)
    {
        if (!position.IsFinite || Math.Abs(position.X)>HalfWidth || Math.Abs(position.Z)>HalfDepth) return false;
        if (Walkable is null) return true;
        var half=(int)HalfWidth;
        return Walkable[((int)Math.Round(position.Z)+half)*(2*half+1)+(int)Math.Round(position.X)+half];
    }
    public bool HasLineOfSight(CombatPoint from, CombatPoint to) => CanStand(from) && CanStand(to);
}

public sealed record EncounterSet(DungeonDefinition Dungeon, IReadOnlyList<EncounterDefinition> Stages, IReadOnlyList<CombatPoint> ActorSpawns,
    string SourceReference = "", string BalanceNote = "", AdventureContent? Adventure = null,
    string SceneKey = "totorak", int? RecommendedLevel = null, ArenaBounds? Bounds = null,bool ClearStageOnAllEnemies=false,
    int CompanionPartySize=4)
{
    public RouteView Describe(CombatSceneBinding? collision = null) => new(Dungeon.Id, Dungeon.MinimumPermanentLevel, RecommendedLevel ?? Dungeon.MinimumPermanentLevel,
        SceneKey, Bounds, Adventure, Stages.Select(stage => new RouteStageView(stage.Id, stage.Name, stage.RecommendedRunLevel)).ToArray(),
        collision is null ? null : new RouteCollisionView(collision.TerritoryId, collision.BgName,
            new CombatPoint(Math.Round((double)collision.Origin.X, 5), Math.Round((double)collision.Origin.Z, 5), Math.Round((double)collision.Origin.Y, 5)), "local + origin = FFXIV world metres (Y up); no rotation"));

    public bool UsesStageObjectives => SceneKey=="field-horde" || ClearStageOnAllEnemies;
    public IEnumerable<string> StageObjectives(int index) => UsesStageObjectives ? new[]{Stages[index].Id}
        : Stages[index].Enemies.Where(e=>e.IsBoss && Dungeon.RequiredBossIds.Contains(e.Id)).Select(e=>e.Id);

    public void Validate()
    {
        if (string.IsNullOrWhiteSpace(Dungeon.Id) || Dungeon.MinimumPermanentLevel is < 1 or > 100 ||
            RecommendedLevel is < 1 or > 100 || RecommendedLevel < Dungeon.MinimumPermanentLevel ||
            string.IsNullOrWhiteSpace(SceneKey) || Dungeon.RequiredBossIds.Count < 1 ||
            Stages.Count is < 1 or > 100 || ActorSpawns.Count is < 1 or > 8 ||
            CompanionPartySize is not (4 or 8) || CompanionPartySize==8 && ActorSpawns.Count!=8 ||
            Stages.Any(stage => stage.RecommendedRunLevel is < 1 or > 100))
            throw new InvalidDataException("An encounter set requires stages, required bosses and 1–8 actor spawns.");
        var enemies = Stages.SelectMany(stage => stage.Enemies).SelectMany(enemy => Expand(enemy, 0)).ToList();
        if (enemies.Count > 500) throw new InvalidDataException("Encounter definitions exceed the supported entity budget.");
        if (enemies.Select(enemy => enemy.Id).Distinct().Count() != enemies.Count ||
            enemies.Any(enemy => enemy.MaxHealth <= 0 || enemy.ExperienceReward < 0 || !Finite(enemy.Position)) ||
            ActorSpawns.Any(point => !Finite(point)) ||
            (ClearStageOnAllEnemies && SceneKey!="job-trial") ||
            (UsesStageObjectives ? !Dungeon.RequiredBossIds.SequenceEqual(Stages.Select(s=>s.Id)) ||
                Stages.Any(s=>s.Enemies.Count==0) || enemies.Any(e=>e.IsBoss) ||
                SceneKey=="field-horde" && (Stages.Count<3 || Stages.Any(s=>s.Enemies.Count<2))
                : Dungeon.RequiredBossIds.Any(id => !enemies.Any(enemy => enemy.IsBoss && enemy.Id == id)) ||
                  !Stages.Last().Enemies.Any(enemy => enemy.IsBoss && Dungeon.RequiredBossIds.Contains(enemy.Id))))
            throw new InvalidDataException("Encounter enemies require unique IDs, valid resources/positions and a matching final boss.");
        var ids = enemies.Select(enemy => enemy.Id).ToHashSet(StringComparer.Ordinal);
        Adventure?.Validate(ids);
        if (Bounds is { } bounds && (!double.IsFinite(bounds.HalfWidth) || !double.IsFinite(bounds.HalfDepth) ||
            bounds.HalfWidth is < 2 or > 100 || bounds.HalfDepth is < 2 or > 100 ||
            bounds.Walkable is { } cells && (bounds.HalfWidth!=bounds.HalfDepth || bounds.HalfWidth!=Math.Truncate(bounds.HalfWidth) ||
                                              cells.Length!=Math.Pow(bounds.HalfWidth*2+1,2)) ||
            ActorSpawns.Any(point => !bounds.CanStand(point)) || enemies.Any(enemy => !bounds.CanStand(enemy.Position))))
            throw new InvalidDataException("Arena bounds must contain all spawn points.");
        if (enemies.Any(enemy => enemy.ParentEnemyId is { } parent && !ids.Contains(parent) ||
            enemy.OnDefeat?.TargetEnemyId is { } target && !ids.Contains(target)))
            throw new InvalidDataException("Parent and defeat-effect targets must exist in the encounter set.");
    }
    private static IEnumerable<EnemyDefinition> Expand(EnemyDefinition enemy, int depth)
    {
        if (depth > 12) throw new InvalidDataException("Encounter spawn nesting is too deep.");
        yield return enemy;
        foreach (var phase in enemy.Phases ?? [])
        {
            if (!double.IsFinite(phase.HealthFraction) || phase.HealthFraction <= 0 || phase.HealthFraction >= 1)
                throw new InvalidDataException("Phase health thresholds must be between zero and one.");
            foreach (var child in phase.Spawns.SelectMany(child => Expand(child, depth + 1))) yield return child;
        }
        foreach (var attack in (enemy.Attacks ?? []).Concat((enemy.Phases ?? []).SelectMany(phase => phase.ReplaceAttacks ?? [])))
        {
            if (attack.SpawnOnResolve is { } spawn)
                foreach (var child in Expand(spawn, depth + 1)) yield return child;
        }
    }
    private static bool Finite(CombatPoint point) => double.IsFinite(point.X) && double.IsFinite(point.Z);
}

public sealed record RouteView(string RouteId, int MinimumLevel, int RecommendedLevel, string SceneKey, ArenaBounds? Bounds,
    AdventureContent? Content, IReadOnlyList<RouteStageView> Stages, RouteCollisionView? Collision = null);
/// <summary>The route's combat frame is bound to original collision: world = local + Origin.</summary>
public sealed record RouteCollisionView(int TerritoryId, string BgName, CombatPoint Origin, string Frame);
public sealed record RouteStageView(string Id, string Name, int RecommendedRunLevel);
