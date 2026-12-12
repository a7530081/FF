using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>One row of data/original-client/opening/exits.json (tools/original-client/opening/build_opening_exits.py): ids only.</summary>
public sealed record OpeningExitRow(int Quest, int OpeningTerritory, int CityTerritory, long? PopRange, int? AfterAcceptScene, string Label);

/// <summary>Where an opening exit arrives. <see cref="PopRange"/> is null for the same-point fallback.</summary>
public sealed record OpeningExitPoint(double X, double Y, double Z, double Facing, long? PopRange, string Why);

/// <summary>
/// E26-cutflags part B (switch OF_OPENING_EXIT=1, default off; effective only together with OF_OPENING=1; engineering check only, never
/// run in the client). With the switch on the opening exit (rule opening-exit-on-accept-v1) changes in two ways:
///  * arrival point: the PopRange of the quest's exits.json row, resolved from the city map's PopRanges (position and matrix yaw), instead
///    of the character's current coordinates. INFERRED: the ids are the quest Lua's own POPRANGE0 / TERRITORYTYPE0 defines (Ul'dah,
///    Gridania) or a layer-name candidate (Limsa); that the server uses them here is not in the data. A missing row or PopRange keeps the
///    same-point move.
///  * sequencing: when the FRONT asked for it on that accept (key "deferExit": true, sent only by a front that has the same switch), the
///    move waits for the front's command "opening exit ready", which the front sends after the EventFinish of the accept interaction is
///    on the wire. The host announces the wait with a message {"type":"opening-exit","state":"pending",...} right after the quest-result;
///    a front that never saw that message never sends the command. Without the key the move happens at accept time as before (at the
///    PopRange point), so a host with the switch and a front without it cannot strand the character.
/// A pending exit that is never released (disconnect, front crash) is repaired at the next login (Bridge.OpeningSelect), now at the
/// PopRange point as well. Nothing here is constructed while the switch is off.
/// </summary>
public static class OpeningExitData
{
    public const string RelativePath = "data/original-client/opening/exits.json";
    public const string Switch = "OF_OPENING_EXIT";
    public const string DeferKey = "deferExit";
    public const string MessageType = "opening-exit";
    public const string ReadyCommand = "opening exit ready";

    /// <summary>The switch as the environment has it now (read per host instance, never cached in a static).</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    /// <summary>Every row of the data file by quest id; empty when the file is missing or unreadable (the reason goes to <paramref name="issues"/>).</summary>
    public static IReadOnlyDictionary<int, OpeningExitRow> Load(string projectRoot, List<string>? issues = null)
    {
        var path = Path.Combine(projectRoot, RelativePath);
        if (!File.Exists(path)) { issues?.Add($"{RelativePath} missing (run tools/original-client/opening/build_opening_exits.py)"); return new Dictionary<int, OpeningExitRow>(); }
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var rows = new Dictionary<int, OpeningExitRow>();
            foreach (var e in doc.RootElement.GetProperty("exits").EnumerateArray())
            {
                long? pop = e.TryGetProperty("popRange", out var p) && p.ValueKind == JsonValueKind.Number ? p.GetInt64() : null;
                int? scene = e.TryGetProperty("afterAcceptScene", out var s) && s.ValueKind == JsonValueKind.Number ? s.GetInt32() : null;
                var row = new OpeningExitRow(e.GetProperty("quest").GetInt32(), e.GetProperty("openingTerritory").GetInt32(), e.GetProperty("cityTerritory").GetInt32(),
                    pop, scene, e.TryGetProperty("label", out var l) ? l.GetString() ?? "" : "");
                rows[row.Quest] = row;
            }
            return rows;
        }
        catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
        { issues?.Add($"{RelativePath}: {e.Message}"); return new Dictionary<int, OpeningExitRow>(); }
    }
}

/// <summary>Per-host state of the switch: the data rows and at most one pending (deferred) exit. One Bridge owns one instance.</summary>
public sealed class OpeningExit
{
    private IReadOnlyDictionary<int, OpeningExitRow> rows = new Dictionary<int, OpeningExitRow>();
    private (string Character, int Quest, int Opening, int City)? pending;

    public IReadOnlyDictionary<int, OpeningExitRow> Rows => rows;
    public (string Character, int Quest, int Opening, int City)? Pending => pending;

    public void Load(string projectRoot, Action<string> line)
    {
        var issues = new List<string>();
        rows = OpeningExitData.Load(projectRoot, issues);
        foreach (var issue in issues) line("OPENING exit data: " + issue);
        line($"OPENING exit switch on ({OpeningExitData.Switch}=1): {rows.Count} quests with an arrival PopRange ({string.Join(",", rows.Values.OrderBy(r => r.Quest).Select(r => $"{r.Quest}->{r.CityTerritory}@{r.PopRange?.ToString() ?? "none"}"))}); " +
            $"the move waits for the front's \"{OpeningExitData.ReadyCommand}\" when the front asks for it; [INFERRED arrival points] code only, never run live");
    }

    /// <summary>For checks: use these rows instead of the data file.</summary>
    public void Use(IEnumerable<OpeningExitRow> custom) => rows = custom.ToDictionary(r => r.Quest);

    /// <summary>The arrival point of <paramref name="questId"/> in <paramref name="city"/>: its PopRange when the row, the city and the PopRange
    /// all exist, else the given point (the same-point rule of E26-opening).</summary>
    public OpeningExitPoint Resolve(int questId, int city, TerritoryCatalog territories, double x, double y, double z, double facing)
    {
        if (!rows.TryGetValue(questId, out var row)) return new(x, y, z, facing, null, "same point (no exits.json row)");
        if (row.CityTerritory != city) return new(x, y, z, facing, null, $"same point (exits.json row names city {row.CityTerritory})");
        if (row.PopRange is not { } id) return new(x, y, z, facing, null, "same point (row has no PopRange)");
        if (!territories.Maps.TryGetValue(city, out var map) || !map.Pops.TryGetValue(id, out var pop))
            return new(x, y, z, facing, null, $"same point (PopRange {id} is not in the map of {city})");
        return new(pop.Position.X, pop.Position.Y, pop.Position.Z, pop.Facing, id, $"PopRange {id} [{row.Label}]");
    }

    private static bool AskedToDefer(JsonObject m) => m[OpeningExitData.DeferKey] is JsonValue v && v.TryGetValue<bool>(out var b) && b;

    /// <summary>Called instead of the E26-opening same-point move after an accepted accept whose quest leaves the opening territory.</summary>
    public void Accepted(JsonObject m, string character, int questId, string questName, int opening, int city, TerritoryCatalog territories,
        Vector3 feet, double facing, long tick, Func<int, double, double, double, double, string, bool> arrive, Action<object> emit, Action<string> say)
    {
        if (AskedToDefer(m))
        {
            pending = (character, questId, opening, city);
            var to = Resolve(questId, city, territories, feet.X, feet.Y, feet.Z, facing);
            Console.WriteLine($"OPENING exit pending: quest {questId} {questName} accepted in {opening}; the move to city {city} at {to.Why} waits for \"{OpeningExitData.ReadyCommand}\" (tick {tick})");
            emit(new { type = OpeningExitData.MessageType, state = "pending", questId, city, popRange = to.PopRange ?? 0 });
            return;
        }
        Move(character, questId, opening, city, territories, feet, facing, tick, arrive, say, "at accept (the front did not ask to wait)");
    }

    /// <summary>The front's "opening exit ready": release the pending exit. Silent (one console line, nothing to the player) when nothing is
    /// pending or the character is no longer in that opening territory.</summary>
    public void Ready(string character, int territory, bool inField, TerritoryCatalog territories, Vector3 feet, double facing, long tick,
        Func<int, double, double, double, double, string, bool> arrive, Action<string> say)
    {
        if (pending is not { } p) { Console.WriteLine($"OPENING exit ready: nothing pending (tick {tick})"); return; }
        pending = null;
        if (p.Character != character || territory != p.Opening || inField)
        {
            Console.WriteLine($"OPENING exit ready: pending exit of quest {p.Quest} dropped (character {character} is in {territory}, not in {p.Opening})");
            return;
        }
        Move(character, p.Quest, p.Opening, p.City, territories, feet, facing, tick, arrive, say, "after the front's ready");
    }

    private void Move(string character, int questId, int opening, int city, TerritoryCatalog territories, Vector3 feet, double facing, long tick,
        Func<int, double, double, double, double, string, bool> arrive, Action<string> say, string when)
    {
        var to = Resolve(questId, city, territories, feet.X, feet.Y, feet.Z, facing);
        Console.WriteLine($"OPENING exit: quest {questId} {when}: {character} {opening} -> city {city} at ({to.X:F2},{to.Y:F2},{to.Z:F2}) facing {to.Facing:F3}, {to.Why} (tick {tick})");
        if (!arrive(city, to.X, to.Y, to.Z, to.Facing, "opening exit"))
            say($"opening exit to {city} refused; quest {questId} stays accepted and the next login enters the city");
    }

    /// <summary>Login repair (Bridge.OpeningSelect): the saved location of a career that holds <paramref name="questId"/> but is still saved in
    /// the opening territory. Also forgets a pending exit of that career.</summary>
    public TownLocation Repair(string character, int questId, int city, TerritoryCatalog territories, TownLocation at)
    {
        if (pending is { } p && p.Character == character) pending = null;
        var to = Resolve(questId, city, territories, at.X, at.Y, at.Z, at.Facing);
        if (to.PopRange is null) return at with { TerritoryId = city };      // the E26-opening same-point repair, unchanged
        return new TownLocation(city, Math.Round(to.X, 3), Math.Round(to.Y, 3), Math.Round(to.Z, 3), Math.Round(to.Facing, 4));
    }
}
