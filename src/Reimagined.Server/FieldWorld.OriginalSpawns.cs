// Original-client route (docs/original-client-spawns.md, docs/original-client-play.md E5, 2026-12-06).
// Optional spawn source for FieldTerritory: data/original-client/spawns/<territoryId>.json instead of the conversion-cache
// spawns.json. Off by default (FieldWorlds spawnDataset null); only the OriginalFront host turns it on.
// Used: ambient[] groups only (tier legacy_layout_candidate, labelled per placement in FieldSpawn.StatSource);
// candidateClusters and everything under "separate" are never spawned. The opt-in expansion
// index selects reviewed pairs in ambient (3.x–6.x) and observedAnchors (7.x).
// Interpretation fields come from ambient[].interpreted (tier implementation_choice): respawnSeconds = popIntervalRaw read as
// seconds, wanderRadiusM = wanderingRangeRaw read as metres, aggro = activeType 1 passive, otherwise the first sense slot
// (1 vision, 2 hearing). Max HP = the observed Mappy value for (base, name, level) when the dataset has exactly one distinct
// value at that level (tier observation_cluster); otherwise the project baseline FieldMonsterRules.Health.
// E19 (2026-12-07): superseded when data/original-client/monster-hp-v2.json is present: max HP = original-front-monster-hp-v2
// (FieldMonsterHp.cs, ~15 s solo kill at level); the observed value is kept in the placement's stat source text.
using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;

namespace Reimagined.Server;

public sealed partial class FieldTerritory
{
    public const string DatasetStatRule = "original-client-spawns-v1";

    /// <summary>Ambient placements from one dataset file. Names are the file's tcName (installed TC BNpcName text, checked by
    /// tools/original-client/check_spawns.py).</summary>
    /// <summary>E25 duty placement HP scale (OF_DUTY_PLACEMENT_HP_SCALE, default 1 = the Kawari values as is since E25 dsasdir3 (MEASURED: at 0.35 with level-synced companions bosses fell in 7-19 s); below 1 = implementation_choice).</summary>
    public static double PlacementHpScale => double.TryParse(Environment.GetEnvironmentVariable("OF_DUTY_PLACEMENT_HP_SCALE"),
        System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var v) && double.IsFinite(v) && v > 0 ? v : 1.0;

    public static List<FieldSpawn> ReadDatasetSpawns(TerritoryMap map, string path, IReadOnlyDictionary<int, EnemyDefinition> reviewed, List<string> issues,
        FieldMonsterHpTable? hpTable = null, FieldMonsterHpV3? hpV3 = null, MonsterSkillTable? skills = null,
        ExpansionFieldIndex? expansion = null)
    {
        var spawns = new List<FieldSpawn>();
        bool supply = expansion is null && FieldWorlds.IsSupplyPath(path);
        using var document = expansion is not null ? expansion.Read(map,path) :
            supply ? FieldWorlds.OpenSupplyDataset(path) : JsonDocument.Parse(File.ReadAllBytes(path));
        if (expansion is not null && document is null)
        { issues.Add($"{map.TerritoryId}: expansion field identity mismatch"); return []; }
        if (document is null || (supply && map is not { TerritoryId:397,Kind:"field",BgName:"r2f1" }))
        { issues.Add("397 supply candidate unavailable or disabled"); return []; }
        var root = document.RootElement;
        if (!supply && expansion is null && map.TerritoryId==397 && root.TryGetProperty("tool",out var tool) &&
            tool.ValueKind==JsonValueKind.String && tool.GetString()=="e27-xter-hw/2026-12-13.1")
        { issues.Add("397 supply candidate requires its reviewed path"); return []; }
        if (root.GetProperty("territory").GetProperty("territoryType").GetInt32() != map.TerritoryId)
            throw new InvalidOperationException($"{path}: territory id differs from {map.TerritoryId}");
        // E25 original-front-duty-placement-hp-v1: per-layout max HP beside the dataset (<territory>.hp.json, REF Kawari planmap drop-in)
        bool reviewedLayout=false;
        var hpScale = PlacementHpScale;
        var layoutHp = new Dictionary<long, int>();
        var hpPath = Path.ChangeExtension(path, ".hp.json");
        if (!supply && expansion is null && File.Exists(hpPath))
        {
            using var hpDoc = JsonDocument.Parse(File.ReadAllBytes(hpPath));
            var header=hpDoc.RootElement;
            reviewedLayout=header.TryGetProperty("schema",out var schema) && schema.ValueKind==JsonValueKind.String &&
                schema.GetString()=="e25a/placement-hp/1" &&
                header.TryGetProperty("territory",out var zone) && zone.ValueKind==JsonValueKind.Number &&
                zone.TryGetInt32(out var territory) && territory==map.TerritoryId &&
                header.TryGetProperty("rule",out var rule) && rule.ValueKind==JsonValueKind.String &&
                rule.GetString()=="original-front-duty-placement-hp-v1" &&
                header.TryGetProperty("mismatchedLayouts",out var misses) && misses.ValueKind==JsonValueKind.Array &&
                misses.GetArrayLength()==0 && header.EnumerateObject().DistinctBy(p=>p.Name).Count()==header.EnumerateObject().Count();
            foreach (var row in header.GetProperty("hp").EnumerateObject())
            {
                long site=long.Parse(row.Name, System.Globalization.CultureInfo.InvariantCulture);
                int hp=row.Value.GetInt32();
                if (!layoutHp.TryAdd(site,hp))
                {
                    reviewedLayout=false;  // Never infer from duplicate keys.
                    layoutHp[site]=hp;     // Preserve the original direct lookup.
                }
            }
        }
        var references=expansion is not null ? null : DutyHpReferences.Load(map,path,root,issues,reviewedLayout ? layoutHp : null);
        bool ranged = Environment.GetEnvironmentVariable("OF_FIELD_ACTION_RANGE") == "1";
        var groupSource = expansion is not null && map.TerritoryId>=1187 ? "observedAnchors" : "ambient";
        foreach (var group in root.GetProperty(groupSource).EnumerateArray())
        {
            var nameId = group.GetProperty("bnpcName").GetProperty("id").GetProperty("value").GetInt32();
            var name = group.GetProperty("bnpcName").GetProperty("tcName").GetProperty("value").GetString() ?? "";
            var baseId = group.GetProperty("bnpcBase").GetProperty("value").GetInt32();
            var groupKey = group.GetProperty("groupKey").GetString() ?? "";
            if (supply && groupKey != FieldWorlds.SupplyGroup) continue;
            if (expansion is not null && !expansion.Allows(map.TerritoryId,baseId,nameId)) continue;
            var placementSource = expansion is not null ? "observation_cluster (synthetic id, estimated senses)" :
                supply ? "observation_cluster (synthetic id)" : "legacy_layout_candidate";
            // observed max HP per level (exactly one distinct value only)
            var observedHp = new Dictionary<int, int>();
            if (group.TryGetProperty("hp", out var hp) && hp.TryGetProperty("value", out var hpValues) && hpValues.ValueKind == JsonValueKind.Array)
                foreach (var row in hpValues.EnumerateArray())
                    if (row.GetProperty("distinctMaxHp").GetArrayLength() == 1 && row.GetProperty("maxMaxHp").GetInt32() > 0)
                        observedHp[row.GetProperty("level").GetInt32()] = row.GetProperty("maxMaxHp").GetInt32();
            reviewed.TryGetValue(nameId, out var known);
            bool ordinary = map.Kind == "field" || (map.Kind == "instance" &&
                group.TryGetProperty("x_arr", out var extra) && extra.ValueKind == JsonValueKind.Object &&
                extra.TryGetProperty("bnpcBaseSheet", out var sheet) && sheet.ValueKind == JsonValueKind.Object &&
                sheet.TryGetProperty("value", out var value) && value.ValueKind == JsonValueKind.Object &&
                value.TryGetProperty("rank", out var grade) && grade.ValueKind == JsonValueKind.Number &&
                grade.TryGetInt32(out var rankId) && rankId == 0);
            foreach (var point in group.GetProperty("points").EnumerateArray())
            {
                var instance = point.GetProperty("instanceId").GetInt64();
                var pos = point.GetProperty("position").EnumerateArray().Select(x => x.GetSingle()).ToArray();
                var level = point.GetProperty("level").GetInt32();
                var aggroRaw = point.GetProperty("aggroRaw");
                var senses = aggroRaw.GetProperty("sense").EnumerateArray().Select(x => x.GetInt32()).ToArray();
                var ranges = aggroRaw.GetProperty("senseRange").EnumerateArray().Select(x => x.GetDouble()).ToArray();
                double SenseRange(int kind) { for (var i = 0; i < senses.Length && i < ranges.Length; i++) if (senses[i] == kind) return ranges[i]; return 0; }
                var first = senses.FirstOrDefault(s => s is 1 or 2);
                var aggro = expansion?.Sense(baseId) ??
                    (aggroRaw.GetProperty("activeType").GetInt32() == 1 ? "passive" : first == 1 ? "vision" : first == 2 ? "hearing" : "passive");
                var leash = aggroRaw.TryGetProperty("senseTerritoryRange", out var tr) && tr.GetDouble() > 0 ? tr.GetDouble() : 40;
                var respawn = point.GetProperty("popIntervalRaw").GetInt32();
                var wander = point.GetProperty("wanderingRangeRaw").GetDouble();
                var id = $"m{map.TerritoryId}.{instance}";
                // The legacy parade ground is 1.65 m below the reachable remake surface.
                // Use the remake PopRange height only for the adapted Castrum final actor.
                bool parade=map is {TerritoryId:1043,Kind:"instance",BgName:"w1d4"} &&
                    (instance,nameId,baseId)==(4302710L,2118,1438);
                var home = parade
                    ? map.Pops.TryGetValue(9090008,out var arrival)
                        ? Stand(map.Collision,new Vector3(pos[0],arrival.Position.Y,pos[2]),.25f,.25f)
                        : null
                    : Stand(map.Collision, new Vector3(pos[0], pos[1], pos[2]), 1.5f, 6f);
                // Adapt only the legacy first-room actor whose old floor disappeared.
                // This is a checked arena anchor, not an observed spawn position.
                bool adapted = false;
                if (home is null && map is { TerritoryId: 1038, Kind: "instance", BgName: "w1d1" } &&
                    (instance, baseId, nameId, level) == (2790179L, 107, 548, 17) &&
                    Environment.GetEnvironmentVariable("OF_COPPERBELL_ARENA") == "1" &&
                    Vector3.DistanceSquared(new(pos[0], pos[1], pos[2]), new(21.6343f, .3522f, -92.8599f)) < .01f &&
                    map.Pops.TryGetValue(4087034, out var room) &&
                    Vector3.DistanceSquared(room.Position, new(43.86512f, -9.924997f, -82.50287f)) < .01f)
                {
                    home = Stand(map.Collision, room.Position, .25f, .25f);
                    adapted = home is not null;
                }
                if (home is null) { issues.Add($"{id} {nameId} {name}: no standable floor near ({pos[0]:F1},{pos[1]:F1},{pos[2]:F1}); placement skipped"); continue; }
                // E19: with the v2 table every placement (reviewed definitions included) takes its max HP; the observed value stays
                // in the record. Without the table: observed, else v1 (the E5 rule).
                var observed = observedHp.TryGetValue(level, out var seen) ? $"observed {seen} (observation_cluster)" : "observed none";
                var health = hpTable is not null ? hpTable.Health(level) : observedHp.ContainsKey(level) ? seen : FieldMonsterRules.Health(level);
                var hpSource = hpTable is not null ? $"max HP {FieldMonsterHpTable.Rule} {health}; {observed}"
                    : observedHp.ContainsKey(level) ? "max HP observed (observation_cluster)" : $"max HP {FieldMonsterRules.Rule}";
                var rank = 1;
                if (hpV3 is not null)
                {   // E20 hp-v3: monster-level HP with an observed rank (x1/x2/x5/x9); the placement carries Level for the attacker growth
                    rank = hpV3.Rank(level, observedHp.TryGetValue(level, out var o3) ? o3 : null);
                    health = hpV3.Health(level, rank);
                    hpSource = $"max HP {FieldMonsterHpV3.Rule} {health} (rank x{rank}); {observed}";
                }
                if (layoutHp.TryGetValue(instance, out var placedHp) && placedHp > 0)
                {   // implementation_choice: x OF_DUTY_PLACEMENT_HP_SCALE (default 1 = Kawari values; E25 dsasdir3 boss fights 7-19 s at 0.35)
                    // against retail (E25 self-test: the synced Lv18 party dealt ~11 damage/s to 銳牙夸爾 3828 HP and never killed it in 12 min)
                    health = DutyHpReferences.Scale(placedHp, hpScale);
                    hpSource = $"max HP original-front-duty-placement-hp-v1 {health} = {placedHp} (layout {instance}, REF Kawari planmap) x {hpScale:0.##}; {observed}";
                }
                else if (!observedHp.ContainsKey(level) && references?.Find(instance, baseId, nameId, level, issues) is { } reference)
                {
                    health = DutyHpReferences.Scale(reference.Hp, hpScale);
                    hpSource = $"max HP {DutyHpReferences.Rule} {health} = {reference.Hp} ({(reference.Estimated ? "estimate" : reference.Historical ? "pre-6.1" : "reference")} {reference.Source}, layout {instance}, not TW measured) x {hpScale:0.##}; {observed}";
                }
                var where = new CombatPoint(home.Value.X, home.Value.Z, home.Value.Y);
                var template = known is not null
                    ? known with { Id = id, Name = name, Position = where, IsBoss = false, MaxHealth = health,
                        PursuitSpeed = FieldMonsterRules.ChaseSpeed, MeleeReach = FieldMonsterRules.MeleeReach, Level = hpV3 is not null ? level : 0 }
                    : new EnemyDefinition(id, name, where, health, false, FieldMonsterRules.RunExperience, "",
                        [hpV3 is not null ? FieldMonsterRules.OriginalFrontStrikeV2(level) : FieldMonsterRules.OriginalFrontStrike(level)],
                        $"Placement {instance} ({groupKey}, {placementSource}); {hpSource}; damage " +
                        (hpV3 is not null ? FieldMonsterHpV3.DamageRule : $"{FieldMonsterRules.Rule} x {FieldMonsterRules.OriginalFrontDamageScale} ({FieldMonsterRules.OriginalFrontDamageRule})") + ".",
                        PursuitSpeed: FieldMonsterRules.ChaseSpeed, MeleeReach: FieldMonsterRules.MeleeReach, Level: hpV3 is not null ? level : 0);
                // Reviewed definitions and E25 name/base kits take precedence.
                // Only pinned expansion observations may supply a missing kit.
                if (known is null && skills is not null)
                {
                    var kit = skills.Attacks(nameId, baseId, ranged && ordinary);
                    var rule = MonsterSkillTable.Rule;
                    if (kit is not { Count: > 0 } && expansion is not null && map.Kind == "field")
                    {
                        kit = expansion.Attacks(map.TerritoryId, baseId, nameId, level, ranged);
                        rule = "expansion R10 observation + TC Action, E25 damage estimate";
                    }
                    if (kit is { Count: > 0 })
                        template = template with { Attacks = kit, SourceReference = template.SourceReference + $" Actions {rule}: " +
                            string.Join(",", kit.Select(k => k.ActionId)) + "." };
                }
                spawns.Add(new FieldSpawn(id, instance, groupKey, nameId, name, baseId, level, home.Value, point.GetProperty("rotationRad").GetDouble(),
                    aggro, expansion is null ? SenseRange(1) : 14, expansion is null ? SenseRange(2) : 10, leash, Math.Max(5, respawn), Math.Max(0, wander), known?.NativeModelPath, known?.NativeMaterialVariant ?? 1,
                    known?.ModelScale ?? 1, template, $"{DatasetStatRule}: {groupKey} {placementSource}; {hpSource}; respawn/wander/aggro implementation_choice" + (parade ? "; adapted floor from PopRange 9090008" : adapted ? "; adapted arena from PopRange 4087034" : ""))
                    { IsExpansionObservation = expansion is not null });
            }
        }
        if (skills is not null && expansion is null) DutyCastTrial.Apply(map, path, spawns, issues);
        if (map is {TerritoryId:1036,Kind:"instance",BgName:"s1d1"} &&
            Environment.GetEnvironmentVariable("OF_SASTASHA_PRESENCE")=="1")
        {
            ApplySastashaPresence(root,spawns);
            ApplySastashaPatrols(root, spawns);
        }
        if (supply && !FieldWorlds.CheckSupplyBatch(map,root,spawns))
        { issues.Add("397 supply candidate rejected as a batch"); return []; }
        return spawns;
    }

    // Only instances produced by the verified six-row batch have this capability.
    // A similarly named spawn, a copied record or a different loader cannot opt in.
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<FieldSpawn,object> PresenceSites = new();
    internal static bool IsSastashaPresence(FieldSpawn spawn) => PresenceSites.TryGetValue(spawn,out _);

    private static void ApplySastashaPresence(JsonElement root,List<FieldSpawn> spawns)
    {
        // Sense 3 is unresolved. This is an opt-in behavioural hypothesis only.
        var sites = new Dictionary<long,(int Base,double[] Position)> {
            [3982023]=(1065,[6.7641,23.9507,1.784]), [3982024]=(1065,[13.7576,23.4283,1.1145]),
            [4125433]=(1065,[-237.2001,6.1834,260.4706]), [4125434]=(1065,[-288.1621,5.8137,235.3703]),
            [4106638]=(1066,[-101.2131,14.2671,152.2698]), [4106641]=(1066,[-101.7822,13.9,110.3973])
        };
        static bool Unique(JsonElement obj) => obj.EnumerateObject().Select(p=>p.Name).Distinct().Count()==obj.EnumerateObject().Count();
        static bool Number(JsonElement obj,string key,int n) => obj.TryGetProperty(key,out var v) &&
            v.ValueKind==JsonValueKind.Number && v.TryGetInt32(out var value) && value==n;
        try
        {
            var header=root.GetProperty("territory");
            if (!Unique(root) || !Unique(header) || header.GetProperty("bg").GetString()!="s1d1") return;
            var seen=new HashSet<long>();
            foreach (var group in root.GetProperty("ambient").EnumerateArray())
            {
                foreach (var point in group.GetProperty("points").EnumerateArray())
                {
                    long id=point.GetProperty("instanceId").GetInt64();
                    if (!sites.TryGetValue(id,out var spec)) continue;
                    var aggro=point.GetProperty("aggroRaw");
                    var extra=group.GetProperty("x_arr");
                    var sheet=extra.GetProperty("bnpcBaseSheet");
                    var row=sheet.GetProperty("value");
                    var name=group.GetProperty("bnpcName");
                    var basis=group.GetProperty("bnpcBase");
                    if (!seen.Add(id) || !Unique(group) || !Unique(point) || !Unique(aggro) ||
                        !Unique(extra) || !Unique(sheet) || !Unique(row) || !Unique(name) || !Unique(basis) ||
                        !Number(row,"rank",0) || !Number(basis,"value",spec.Base) || !Unique(name.GetProperty("id")) || !Number(name.GetProperty("id"),"value",1205) ||
                        group.GetProperty("groupKey").GetString()!=$"1036.ambient.1205.{spec.Base}" ||
                        !Number(group,"count",spec.Base==1065?4:2) ||
                        group.GetProperty("points").GetArrayLength()!=(spec.Base==1065?4:2) ||
                        !Number(point,"layerGroupId",id is 4125433 or 4125434?82747:82746) ||
                        point.GetProperty("layer").GetString()!=(id is 4125433 or 4125434?"LVD_bnpc_ph3_1":"LVD_bnpc_ph2_1") ||
                        !Number(point,"level",15) || !Number(point,"nonpopRaw",0) || !Number(aggro,"activeType",0) ||
                        !point.GetProperty("position").EnumerateArray().Select(v=>v.GetDouble()).SequenceEqual(spec.Position) ||
                        !aggro.GetProperty("sense").EnumerateArray().Select(v=>v.GetInt32()).SequenceEqual([3,0]) ||
                        !aggro.GetProperty("senseRange").EnumerateArray().Select(v=>v.GetDouble()).SequenceEqual([15d,10d])) return;
                }
            }
            if (seen.Count!=sites.Count) return;
        }
        catch (Exception ex) when (ex is KeyNotFoundException or InvalidOperationException or FormatException) { return; }

        var indices=Enumerable.Range(0,spawns.Count).Where(i=>sites.ContainsKey(spawns[i].InstanceId)).ToArray();
        if (indices.Length!=sites.Count || indices.Select(i=>spawns[i].InstanceId).Distinct().Count()!=sites.Count ||
            indices.Any(i=>spawns[i] is not {Aggro:"passive",Level:15,BNpcNameId:1205})) return;
        foreach (int index in indices)
        {
            var spawn=spawns[index];
            spawns[index]=spawn with {Aggro="presence",HearingRange=15,
                StatSource=spawn.StatSource+"; Sastasha sense 3 proximity trial (inferred)"};
            PresenceSites.Add(spawns[index],new object());
        }
    }
}
