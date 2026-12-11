using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;

namespace Reimagined.Server;

public sealed record TravelAetheryte(int AetheryteId, string Name, int TerritoryId, IReadOnlyList<(long PopRangeId, Vector3? Position)> Pops);
public sealed record TravelPlacement(long InstanceId, Vector3 Position);
/// <summary>One original warp (Warp row) offered by one ENpc/EObj source in a territory (data/territories/travel-index.json).</summary>
public sealed record TravelWarp(int WarpRow, string? Name, string? Question, string Subtype, string SourceKind, int SourceId, string? SourceName,
    int TerritoryId, IReadOnlyList<TravelPlacement> Placements, int DestTerritoryId, long? DestPopRangeId, Vector3? DestPosition, double? DestYaw,
    long Gil, IReadOnlyList<int> RequiredQuests, int CompleteParam, int ClassLevel, string Source,
    TravelQuestScript? QuestScript = null, string? SuccessText = null, string? FailText = null);
/// <summary>
/// A Warp row with no ENpc/EObj holder whose entry the quest script expresses (TERRITORYTYPEn/POPRANGEn params, YesNo text = Warp.Question):
/// the NPC that accepts the interaction in the script is the source; Basis says how the NPC was chosen (unique, or common to several quests).
/// WarpCondition quests count as met while the quest is accepted or completed (inferred; see tools/server/build_scripted_entries.py).
/// </summary>
public sealed record TravelQuestScript(IReadOnlyList<int> QuestIds, string Basis, IReadOnlyList<string> Sequences, string Evidence);
public sealed record TravelGrant(IReadOnlyList<int> QuestIds, string Kind, IReadOnlyList<int> WarpRows, IReadOnlyList<int> Territories, string Rule,
    IReadOnlyList<string> Evidence);

public sealed record TravelAetheryteView(int AetheryteId, string Name, int TerritoryId, string? PlaceName, bool Served, bool Attuned, long Fee,
    bool Free, string? FreeBecause);
public sealed record TravelWarpView(int WarpRow, string? Name, string? Question, string Subtype, string SourceKind, int SourceId, string? SourceName,
    long InstanceId, TerritoryPointView Position, double Distance, bool InRange, int DestTerritoryId, string? DestName, bool Served, long Fee,
    bool Free, bool Locked, string? Reason, string? Intro = null, IReadOnlyList<int>? QuestScriptQuests = null, double? ArrivalFacing = null);
/// <summary>`state.territory.travel` / `state.world.travel`: attuned aetherytes with fees, and the warp sources within 12 m.</summary>
public sealed record TravelView(string FeeRule, IReadOnlyList<TravelAetheryteView> Aetherytes, IReadOnlyList<TravelWarpView> Warps);

/// <summary>Travel data and rules (no state): aetherytes, warps, teleport fee rule, quest-granted free trips.</summary>
public sealed class TravelBook
{
    public const string Path_ = "data/territories/travel-index.json";
    /// <summary>
    /// Project rule (the original fee formula is not in the local sheets: transport files record "teleportGil: not a sheet
    /// column"; AetheryteSystemDefine has no cost constant; TelepoRelay holds only post-ARR continent relays):
    /// fee = clamp(100 + round(0.25 × d), 100, 999) gil, d = distance between the TerritoryTypeTelepo X/Y of the current
    /// and the destination territory (0 when either is unknown).
    /// </summary>
    public const string FeeRule = "teleport-fee-v1: clamp(100 + round(0.25 × TerritoryTypeTelepo distance), 100, 999) gil (project rule)";
    public const double WarpReach = 4.0, WarpVertical = 6.0, WarpListRadius = 12.0;
    public static TravelBook Empty { get; } = new();
    public IReadOnlyDictionary<int, TravelAetheryte> Aetherytes { get; private init; } = new Dictionary<int, TravelAetheryte>();
    public IReadOnlyList<TravelWarp> Warps { get; private init; } = [];
    public IReadOnlyDictionary<int, (double X, double Y)> Telepo { get; private init; } = new Dictionary<int, (double, double)>();
    public IReadOnlyList<TravelGrant> Grants { get; private init; } = [];

    public static TravelBook Load(string projectRoot, List<string> issues)
    {
        var path = Path.Combine(projectRoot, Path_);
        if (!File.Exists(path)) { issues.Add($"{Path_} missing; teleport and warp unavailable (run tools/server/build_travel_index.py)"); return Empty; }
        try
        {
            using var document = JsonDocument.Parse(File.ReadAllBytes(path));
            var root = document.RootElement;
            static Vector3? V(JsonElement e) => e.ValueKind == JsonValueKind.Array && e.GetArrayLength() >= 3
                ? new Vector3(e[0].GetSingle(), e[1].GetSingle(), e[2].GetSingle()) : null;
            static string? S(JsonElement e, string name) => e.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;
            var aetherytes = new Dictionary<int, TravelAetheryte>();
            foreach (var a in root.GetProperty("aetherytes").EnumerateArray())
                aetherytes[a.GetProperty("aetheryteId").GetInt32()] = new(a.GetProperty("aetheryteId").GetInt32(), S(a, "name") ?? "",
                    a.GetProperty("territoryId").GetInt32(),
                    a.GetProperty("pops").EnumerateArray().Select(p => (p.GetProperty("popRangeId").GetInt64(), V(p.GetProperty("position")))).ToArray());
            var warps = new List<TravelWarp>();
            foreach (var w in root.GetProperty("warps").EnumerateArray())
            {
                if (w.GetProperty("festivalOnly").GetBoolean() || w.GetProperty("sourceId").ValueKind != JsonValueKind.Number) continue;
                var placements = w.GetProperty("placements").EnumerateArray().Where(p => !p.GetProperty("festival").GetBoolean() && V(p.GetProperty("position")) is not null)
                    .Select(p => new TravelPlacement(p.GetProperty("instanceId").GetInt64(), V(p.GetProperty("position"))!.Value)).ToArray();
                if (placements.Length == 0) continue;
                warps.Add(new(w.GetProperty("warpRow").GetInt32(), S(w, "name"), S(w, "question"), S(w, "subtype") ?? "", S(w, "sourceKind") ?? "",
                    w.GetProperty("sourceId").GetInt32(), S(w, "sourceName"), w.GetProperty("territoryId").GetInt32(), placements,
                    w.GetProperty("destTerritoryId").GetInt32(), w.GetProperty("destPopRangeId").ValueKind == JsonValueKind.Number ? w.GetProperty("destPopRangeId").GetInt64() : null,
                    V(w.GetProperty("destPosition")), w.GetProperty("destYaw").ValueKind == JsonValueKind.Number ? w.GetProperty("destYaw").GetDouble() : null,
                    w.GetProperty("gil").GetInt64(), w.GetProperty("requiredQuests").EnumerateArray().Select(q => q.GetInt32()).ToArray(),
                    w.GetProperty("completeParam").GetInt32(), w.GetProperty("classLevel").GetInt32(), S(w, "source") ?? "",
                    w.TryGetProperty("questScript", out var qs) && qs.ValueKind == JsonValueKind.Object
                        ? new TravelQuestScript(qs.GetProperty("questIds").EnumerateArray().Select(q => q.GetInt32()).ToArray(), S(qs, "sourceBasis") ?? "",
                            qs.GetProperty("sequences").EnumerateArray().Select(q => q.GetString() ?? "").ToArray(), S(qs, "evidence") ?? "") : null,
                    S(w, "successText"), S(w, "failText")));
            }
            var telepo = new Dictionary<int, (double, double)>();
            foreach (var t in root.GetProperty("telepo").EnumerateObject())
                telepo[int.Parse(t.Name)] = (t.Value.GetProperty("x").GetDouble(), t.Value.GetProperty("y").GetDouble());
            var grants = root.GetProperty("grants").EnumerateArray().Select(g => new TravelGrant(
                g.GetProperty("questIds").EnumerateArray().Select(q => q.GetInt32()).ToArray(), S(g, "kind") ?? "",
                g.GetProperty("warpRows").EnumerateArray().Select(q => q.GetInt32()).ToArray(),
                g.GetProperty("territories").EnumerateArray().Select(q => q.GetInt32()).ToArray(), S(g, "rule") ?? "",
                g.GetProperty("evidence").EnumerateArray().Select(e => $"{e.GetProperty("questId").GetInt32()} {S(e, "key")}: {S(e, "text")}").ToArray())).ToArray();
            return new TravelBook { Aetherytes = aetherytes, Warps = warps, Telepo = telepo, Grants = grants };
        }
        catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
        {
            issues.Add($"{Path_}: {error.Message}; teleport and warp unavailable");
            return Empty;
        }
    }

    public static bool Attuned(Career career, int aetheryteId) => career.UnlockFlags.Contains("aetheryte." + aetheryteId);

    public long TeleportFee(int? fromTerritory, int toTerritory)
    {
        var d = fromTerritory is { } from && Telepo.TryGetValue(from, out var a) && Telepo.TryGetValue(toTerritory, out var b)
            ? Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Y - b.Y) * (a.Y - b.Y)) : 0;
        return Math.Clamp(100 + (long)Math.Round(0.25 * d), 100, 999);
    }

    /// <summary>The quest-granted free trip that covers this teleport or warp (the granting quest is active), else null.</summary>
    public TravelGrant? GrantFor(Career career, string kind, int warpRow, int territory) =>
        Grants.FirstOrDefault(g => g.Kind == kind && g.QuestIds.Any(q => career.Story.Active.ContainsKey(q)) &&
            (kind == "warp" ? g.WarpRows.Contains(warpRow) : g.Territories.Contains(territory)));

    /// <summary>WarpCondition: required quests (completeParam 2 = any of, else all) and class level. Null when met.</summary>
    public static string? Locked(TravelWarp warp, Career career, int level, TravelGrant? grant)
    {
        if (grant is not null) return null;
        // Quest-script entries: the quest that opens the room is usually the one in progress (its own first ToDo is inside), so accepted counts too.
        var done = warp.RequiredQuests.Where(q => career.MainScenario.CompletedQuestIds.Contains(q) ||
            warp.QuestScript is not null && career.Story.Active.ContainsKey(q)).ToArray();
        if (warp.RequiredQuests.Count > 0 && (warp.CompleteParam == 2 ? done.Length == 0 : done.Length < warp.RequiredQuests.Count))
            return "warp-quest-required: " + string.Join(warp.CompleteParam == 2 ? " or " : " and ", warp.RequiredQuests.Where(q => !done.Contains(q)));
        if (warp.ClassLevel > 0 && level < warp.ClassLevel) return $"warp-level-required: {warp.ClassLevel}";
        return null;
    }
}

/// <summary>
/// Travel commands (2026-12-05): `teleport {aetheryteId}`, `warp {sourceId, warpRow}` and `territory-go {territoryId}`.
/// Each validates, then charges the fare and stores the destination in one receipted mutation (RunService.PayTravel),
/// then moves the character's presence: town/indoor maps through TownPresence, fields through FieldWorlds. A field visit
/// left by travel ends its field run. Arrival positions: the destination PopRange of the served pack's markers, else the
/// Level-row position the data resolves, grounded with the wide PopRange search; refused when no floor is found.
/// Single-threaded: callers hold the authority gate.
/// </summary>
public sealed class TerritoryTravel
{
    private readonly TerritoryCatalog catalog;
    private readonly RunService runs;
    private readonly TownPresence town;
    private readonly FieldWorlds? fields;
    private readonly FieldTravel legacy;

    public TerritoryTravel(TerritoryCatalog catalog, RunService runs, TownPresence town, FieldWorlds? fields, FieldTravel legacy)
    {
        this.catalog = catalog; this.runs = runs; this.town = town; this.fields = fields; this.legacy = legacy;
    }

    private TravelBook Book => catalog.Travel;

    /// <summary>Where the character stands now (field world first, then town presence; creates the town presence if needed).</summary>
    private (int Territory, Vector3 Feet) Here(Career career, long tick, bool requireReady = true)
    {
        if (fields is not null && fields.TryPosition(career.CharacterId, out var ft, out var ff))
        {
            if (fields.InCombat(career.CharacterId)) throw new RuleException("in-combat", "戰鬥中無法移動到其他區域。");
            if (requireReady && fields.Loading(career.CharacterId, tick)) throw new RuleException("territory-loading", "區域載入中。");
            return (ft, ff);
        }
        if (town.View(career, tick) is null || !town.TryPosition(career.CharacterId, out var tt, out var tf))
            throw new RuleException("travel-no-position", "請先進入城鎮或野外。");
        if (requireReady && town.Loading(career.CharacterId, tick)) throw new RuleException("territory-loading", "區域載入中。");
        return (tt, tf);
    }

    private void RequireFree(Career career, bool inParty)
    {
        if (inParty || career.ActiveRunId is not null && fields?.Present(career.CharacterId) != true)
            throw new RuleException("travel-in-instance", "請先離開目前的副本或戰鬥。");
        if (legacy.Present(career.CharacterId)) throw new RuleException("travel-in-hunt", "請先離開狩獵場。");
        if (fields?.InQuestBattle(career.CharacterId) == true) throw new RuleException("travel-in-instance", "請先離開副本戰鬥（quest-battle-leave）。");
    }

    /// <summary>Teleport to an attuned aetheryte (arrival at its PopRange in a served territory), paying the fee rule.</summary>
    public object Teleport(Operation operation, int aetheryteId, long tick, bool inParty)
    {
        if (Replay(operation, $"teleport {aetheryteId}", "teleport") is { } replay) return replay;
        var career = runs.GetCharacter(operation.OwnerId, operation.CharacterId).Career;
        RequireFree(career, inParty);
        var aetheryte = Book.Aetherytes.GetValueOrDefault(aetheryteId) ?? throw new RuleException("teleport-unknown-aetheryte", "沒有這個以太之光。");
        if (!TravelBook.Attuned(career, aetheryteId)) throw new RuleException("teleport-not-attuned", $"尚未與「{aetheryte.Name}」共鳴。");
        var map = catalog.Map(aetheryte.TerritoryId) ?? throw new RuleException("teleport-destination-not-served", $"「{aetheryte.Name}」所在區域尚未開放。");
        var (here, _) = Here(career, tick);
        var arrival = aetheryte.Pops.Select(p => Arrive(map, p.PopRangeId, p.Position, null)).FirstOrDefault(a => a is not null)
            ?? throw new RuleException("teleport-no-floor", $"「{aetheryte.Name}」的抵達點沒有可站立的地面。");
        var grant = Book.GrantFor(career, "teleport", 0, aetheryte.TerritoryId);
        var fee = grant is not null ? 0 : Book.TeleportFee(here, aetheryte.TerritoryId);
        if (career.Gil < fee) throw new RuleException("travel-insufficient-gil", $"金幣不足：傳送到「{aetheryte.Name}」需要 {fee} Gil，目前 {career.Gil} Gil。");
        var before = career.Gil;
        var paid = Move(operation, map, arrival, fee, $"teleport {aetheryteId}", tick);
        return new { travel = new { kind = "teleport", aetheryteId, name = aetheryte.Name, from = here, territoryId = map.TerritoryId, fee,
            free = grant is not null, grant = grant?.Rule, feeRule = TravelBook.FeeRule, gilBefore = before, gilAfter = paid.Career.Gil } };
    }

    /// <summary>Use an original warp at its ENpc/EObj source within reach (WarpCondition and gil checked; quest grants free).</summary>
    public object Warp(Operation operation, long sourceId, int warpRow, long tick, bool inParty)
    {
        if (Replay(operation, $"warp {warpRow} {sourceId}", "warp") is { } replay) return replay;
        var career = runs.GetCharacter(operation.OwnerId, operation.CharacterId).Career;
        RequireFree(career, inParty);
        var (here, feet) = Here(career, tick);
        var candidates = Book.Warps.Where(w => w.WarpRow == warpRow && w.TerritoryId == here &&
            (w.SourceId == sourceId || w.Placements.Any(p => p.InstanceId == sourceId))).ToArray();
        if (candidates.Length == 0) throw new RuleException("warp-unknown", "這裡沒有這個傳送點。");
        var (warp, placement) = candidates.SelectMany(w => w.Placements.Where(p => sourceId == w.SourceId || p.InstanceId == sourceId).Select(p => (w, p)))
            .OrderBy(x => TerritoryNpcs.Planar(x.p.Position, feet)).First();
        if (TerritoryNpcs.Planar(placement.Position, feet) > TravelBook.WarpReach || Math.Abs(placement.Position.Y - feet.Y) > TravelBook.WarpVertical)
            throw new RuleException("warp-not-in-range", $"請走到「{warp.SourceName}」旁邊。");
        var grant = Book.GrantFor(career, "warp", warpRow, warp.DestTerritoryId);
        var level = runs.PermanentLevel(career, career.SelectedJobId);
        if (TravelBook.Locked(warp, career, level, grant) is { } locked) throw new RuleException("warp-locked", locked);
        var map = catalog.Map(warp.DestTerritoryId) ?? throw new RuleException("warp-destination-not-served", $"目的地（{warp.DestTerritoryId}）尚未開放。");
        var arrival = Arrive(map, warp.DestPopRangeId, warp.DestPosition, warp.DestYaw)
            ?? throw new RuleException("warp-no-floor", "目的地的抵達點沒有可站立的地面。");
        var fee = grant is not null ? 0 : warp.Gil;
        if (career.Gil < fee) throw new RuleException("travel-insufficient-gil", $"金幣不足：需要 {fee} Gil，目前 {career.Gil} Gil。");
        var before = career.Gil;
        var paid = Move(operation, map, arrival, fee, $"warp {warpRow} {sourceId}", tick);
        return new { travel = new { kind = "warp", warpRow, warp.Name, sourceId = warp.SourceId, instanceId = placement.InstanceId, from = here,
            territoryId = map.TerritoryId, popRangeId = warp.DestPopRangeId, fee, free = grant is not null, grant = grant?.Rule,
            gilBefore = before, gilAfter = paid.Career.Gil } };
    }

    /// <summary>
    /// Command travel to any served territory (no fare): the arrival is the PopRange an original warp or ExitRange pairs with
    /// this territory, else the first PopRange with a floor. Not an original mechanism: it exists for indoor areas whose
    /// entry warp source is not in the data (w1e4 210, w1e6 212, ...) and for checks.
    /// </summary>
    public object Go(Operation operation, int territoryId, long tick, bool inParty)
    {
        if (Replay(operation, $"go {territoryId}", "go") is { } replay) return replay;
        var career = runs.GetCharacter(operation.OwnerId, operation.CharacterId).Career;
        RequireFree(career, inParty);
        var map = catalog.Map(territoryId) ?? throw new RuleException("territory-not-served", $"區域 {territoryId} 尚未開放。");
        Here(career, tick, requireReady: false);
        var arrival = ArrivalFor(map) ?? throw new RuleException("territory-no-floor", "沒有可站立的抵達點。");
        Move(operation, map, arrival, 0, $"go {territoryId}", tick);
        return new { travel = new { kind = "go", territoryId, rule = "command travel (not an original mechanism; no fare)" } };
    }

    /// <summary>
    /// A retried request (same operation id): the stored receipt is returned and nothing is validated or moved again
    /// (the first attempt already moved the presence). Another request under the same id is refused (operation-conflict).
    /// </summary>
    private object? Replay(Operation operation, string purpose, string kind)
    {
        if (!runs.HasReceipt(operation)) return null;
        var view = runs.PayTravel(operation, 0, new TownLocation(0, 0, 0, 0, 0), purpose);
        return new { travel = new { kind, replayed = true, territoryId = view.Career.TownLocation?.TerritoryId, gilAfter = view.Career.Gil } };
    }

    /// <summary>Default arrival of a served map: a warp arrival PopRange, an ExitRange arrival, an aetheryte PopRange, then any pop.</summary>
    public (Vector3 Feet, double Facing)? ArrivalFor(TerritoryMap map)
    {
        var candidates = Book.Warps.Where(w => w.DestTerritoryId == map.TerritoryId && w.TerritoryId != map.TerritoryId)
            .Select(w => (w.DestPopRangeId, w.DestPosition, w.DestYaw))
            .Concat(catalog.AllMaps.SelectMany(m => m.Exits).Where(e => e.DestinationTerritoryId == map.TerritoryId)
                .Select(e => (e.DestinationPopId, (Vector3?)null, (double?)null)))
            .Concat(Book.Aetherytes.Values.Where(a => a.TerritoryId == map.TerritoryId).SelectMany(a => a.Pops).Select(p => ((long?)p.PopRangeId, p.Position, (double?)null)))
            .Concat(map.Pops.Keys.Order().Select(p => ((long?)p, (Vector3?)null, (double?)null)));
        foreach (var (pop, position, yaw) in candidates)
            if (Arrive(map, pop, position, yaw) is { } arrival) return arrival;
        return null;
    }

    /// <summary>The PopRange of the served pack when present, else the data position; grounded (3 m up, 30 m down, 3 m around).</summary>
    public static (Vector3 Feet, double Facing)? Arrive(TerritoryMap map, long? popId, Vector3? position, double? yaw)
    {
        Vector3 point; double facing;
        if (popId is { } id && map.Pops.TryGetValue(id, out var pop)) { point = pop.Position; facing = pop.Facing; }
        else if (position is { } p) { point = p; facing = yaw ?? 0; }
        else return null;
        return FieldTerritory.Stand(map.Collision, point) is { } feet ? (feet, facing) : null;
    }

    private CharacterView Move(Operation operation, TerritoryMap map, (Vector3 Feet, double Facing) arrival, long fee, string purpose, long tick)
    {
        var destination = new TownLocation(map.TerritoryId, Math.Round(arrival.Feet.X, 3), Math.Round(arrival.Feet.Y, 3), Math.Round(arrival.Feet.Z, 3),
            Math.Round(arrival.Facing, 4));
        // Keep the walked position until the fare is accepted (a refused fare leaves everything as it was).
        town.Persist(operation.CharacterId);
        var previous = runs.GetCharacter(operation.OwnerId, operation.CharacterId).Career.TownLocation;
        var paid = runs.PayTravel(operation, fee, destination, purpose);
        var id = operation.CharacterId;
        try { ArriveAt(operation, map, arrival, destination, tick); }
        catch (RuleException)
        {
            // The arrival was refused after payment (e.g. the field run could not start): give the fee and location back.
            runs.RefundTravel(operation with { Id = operation.Id + ":refund" }, fee, previous, purpose);
            throw;
        }
        return runs.GetCharacter(operation.OwnerId, id);
    }

    private void ArriveAt(Operation operation, TerritoryMap map, (Vector3 Feet, double Facing) arrival, TownLocation destination, long tick)
    {
        var id = operation.CharacterId;
        if (fields is not null && fields.TryPosition(id, out var fieldTerritory, out _) && fieldTerritory == map.TerritoryId && map.Kind == "field")
        {
            fields.Relocate(id, arrival.Feet, arrival.Facing, tick);
            return;
        }
        if (fields?.Present(id) == true) fields.Leave(id, "travel", tick, destination);
        town.Drop(id);
        var career = runs.GetCharacter(operation.OwnerId, id).Career;
        if (map.Kind == "field")
        {
            if (fields is null) throw new RuleException("field-unavailable", "野外尚未開放。");
            fields.EnterAt(career, map.TerritoryId, arrival.Feet, arrival.Facing, tick);
        }
        else town.Place(career, map, arrival.Feet, arrival.Facing, tick);
    }

    /// <summary>Travel options for the snapshot: every attuned aetheryte (with its fee from here) and warp sources within 12 m.</summary>
    public static TravelView Options(TerritoryCatalog catalog, RunService runs, Career career, int territory, Vector3 feet)
    {
        var book = catalog.Travel;
        var aetherytes = book.Aetherytes.Values.Where(a => TravelBook.Attuned(career, a.AetheryteId)).OrderBy(a => a.AetheryteId).Select(a =>
        {
            var grant = book.GrantFor(career, "teleport", 0, a.TerritoryId);
            var map = catalog.Map(a.TerritoryId);
            return new TravelAetheryteView(a.AetheryteId, a.Name, a.TerritoryId, map?.PlaceName, map is not null,
                true, grant is not null ? 0 : book.TeleportFee(territory, a.TerritoryId), grant is not null, grant?.Rule);
        }).ToArray();
        int? level = null;
        var warps = new List<TravelWarpView>();
        foreach (var w in book.Warps.Where(w => w.TerritoryId == territory))
            foreach (var p in w.Placements)
            {
                var d = TerritoryNpcs.Planar(p.Position, feet);
                if (d > TravelBook.WarpListRadius) continue;
                level ??= runs.PermanentLevel(career, career.SelectedJobId);
                var grant = book.GrantFor(career, "warp", w.WarpRow, w.DestTerritoryId);
                var locked = TravelBook.Locked(w, career, level.Value, grant);
                var dest = catalog.Map(w.DestTerritoryId);
                warps.Add(new(w.WarpRow, w.Name, w.Question, w.Subtype, w.SourceKind, w.SourceId, w.SourceName, p.InstanceId,
                    new(Math.Round(p.Position.X, 3), Math.Round(p.Position.Y, 3), Math.Round(p.Position.Z, 3)), Math.Round(d, 2),
                    d <= TravelBook.WarpReach && Math.Abs(p.Position.Y - feet.Y) <= TravelBook.WarpVertical, w.DestTerritoryId, dest?.PlaceName,
                    dest is not null, grant is not null ? 0 : w.Gil, grant is not null, locked is not null, locked ?? (dest is null ? "warp-destination-not-served" : null),
                    w.QuestScript is null ? null : locked is null ? w.SuccessText : w.FailText, w.QuestScript?.QuestIds, w.DestYaw));
            }
        return new TravelView(TravelBook.FeeRule, aetherytes, warps.OrderBy(w => w.Distance).ThenBy(w => w.WarpRow).ToArray());
    }
}
