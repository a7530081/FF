using System.Text.Json;

namespace Reimagined.Runs;

/// <summary>
/// E26-ranges part A (switch OF_QUEST_RANGE=1, default off): one row of data/original-client/quests/range-triggers.json
/// (tools/original-client/quests/build_range_triggers.py): a quest range listener (listener 5000000, TC Level row of Type 49).
/// MEASURED-static: the row, its sequence, the client's own accept gate (the range is no longer accepted once <see cref="Counter"/>
/// reaches <see cref="Threshold"/>). INFERRED TRIAL: that the server's effect is "set that counter" (<see cref="ServerEffect"/>
/// "set-counter"); what a range event must really do is OPEN. Engineering model only; nothing here was accepted by the client.
/// </summary>
public sealed record QuestRangeRow(int QuestId, int Seq, int LevelRow, int EventType, int Territory, string? Counter, int Threshold, string ServerEffect);

public sealed class QuestRangeTable
{
    public const string RelativePath = "data/original-client/quests/range-triggers.json";
    public const string Switch = "OF_QUEST_RANGE";
    /// <summary>EventStart type of a "within range" listener row (MEASURED-static type constant; 11 = outside range).</summary>
    public const int WithinRange = 10;

    /// <summary>The switch as the environment has it now. Read once per host instance (Bridge field), never cached in a static.</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly List<QuestRangeRow> rows;
    public IReadOnlyList<QuestRangeRow> Rows => rows;
    public QuestRangeTable(IEnumerable<QuestRangeRow> source) { rows = source.ToList(); }

    /// <summary>Every row of the quest for that Level row (one range can have a within and an outside row).</summary>
    public IEnumerable<QuestRangeRow> Find(int questId, int levelRow) => rows.Where(r => r.QuestId == questId && r.LevelRow == levelRow);

    /// <summary>Every row of the data file; an empty table when the file is missing or unreadable (the reason goes to <paramref name="issues"/>).</summary>
    public static QuestRangeTable Load(string projectRoot, List<string>? issues = null)
    {
        var path = Path.Combine(projectRoot, RelativePath);
        if (!File.Exists(path)) { issues?.Add($"{RelativePath} missing (run tools/original-client/quests/build_range_triggers.py)"); return new QuestRangeTable([]); }
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var list = new List<QuestRangeRow>();
            foreach (var r in doc.RootElement.GetProperty("rows").EnumerateArray())
            {
                var counter = r.GetProperty("counter").ValueKind == JsonValueKind.String ? r.GetProperty("counter").GetString() : null;
                var threshold = r.GetProperty("threshold").ValueKind == JsonValueKind.Number ? r.GetProperty("threshold").GetInt32() : 0;
                if (counter is not null && (Array.IndexOf(QuestCatalog.CounterNames, counter) < 0 || threshold is < 1 or > 15))
                    throw new InvalidDataException($"quest {r.GetProperty("questId").GetInt32()} row {r.GetProperty("levelRow").GetInt32()}: counter {counter} threshold {threshold}");
                list.Add(new QuestRangeRow(r.GetProperty("questId").GetInt32(), r.GetProperty("seq").GetInt32(), r.GetProperty("levelRow").GetInt32(),
                    r.GetProperty("eventType").GetInt32(), r.GetProperty("territory").GetInt32(), counter, threshold, r.GetProperty("serverEffect").GetString() ?? "none"));
            }
            return new QuestRangeTable(list);
        }
        catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException or InvalidDataException or FormatException or ArgumentException)
        { issues?.Add($"{RelativePath}: {e.Message}"); return new QuestRangeTable([]); }
    }
}

/// <summary>
/// E26-ranges part A: the quest op "range". Nothing here runs unless a table was attached (AttachQuestRange); without one RangeAttached is
/// false and QuestHost answers the op "unknown-op" exactly as before. One receipted mutation, like every other quest op.
/// </summary>
public sealed partial class RunService
{
    private QuestRangeTable? questRanges;

    /// <summary>Attach (or, with null, detach) the table. The host calls it only when its instance switch is on.</summary>
    public void AttachQuestRange(QuestRangeTable? table) { questRanges = table; }

    public bool RangeAttached => questRanges is not null;

    /// <summary>The player is inside the range <paramref name="levelRow"/> of an active quest (the front decided that: a client 434, or its
    /// own position check). TRIAL effect (INFERRED): the range's gate counter is set to its threshold, once; the sequence never changes here.
    /// Refusals: range-not-attached, unknown-range, unknown-quest, not-active, wrong-seq, no-server-effect (an outside-range row, a range
    /// without a counter gate, or a row the generator did not give the effect), counter-in-use (the gate counter is a kill counter of the
    /// step or its ToDo counter with a quantity above 1: QuestRules.Credit and the kill rules read those), already-credited.</summary>
    public QuestOutcome QuestRange(Operation operation, int questId, int levelRow) =>
        QuestRange(operation,questId,levelRow,0,null);

    public QuestOutcome QuestRange(Operation operation, int questId, int levelRow, int territory, System.Numerics.Vector3? feet) => store.Mutate(operation,
        new { kind = "quest-range", operation.CharacterId, questId, levelRow }, state =>
    {
        const string name = "range";
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (questRanges is not { } table) return Refuse(name, questId, "range-not-attached");
        var candidates = table.Find(questId, levelRow).ToList();
        if (candidates.Count == 0) return Refuse(name, questId, "unknown-range");
        if (rules.Catalog.Find(questId) is not { } q) return Refuse(name, questId, "unknown-quest");
        var log = LogOf(career);
        if (!log.Active.TryGetValue(questId, out var p)) return Refuse(name, questId, "not-active");
        var atSeq = candidates.Where(r => r.Seq == p.Seq).ToList();
        if (atSeq.Count == 0) return Refuse(name, questId, "wrong-seq");
        if (questId==66425 && q.IsTrial)
        {
            // QST_GaiUsb607, planevent layer 92887, EventRange 4290068.
            if (q.Step(p.Seq) is not {} cargo || !QuestRules.CargoAmbush(q,cargo) ||
                atSeq is not [{LevelRow:4290068,Territory:155,EventType:QuestRangeTable.WithinRange}] ||
                territory!=155 || feet is not {} pos || !(Math.Abs(pos.Y-206.3307)<=4.405188 &&
                Math.Pow(pos.X-4.62256,2)+Math.Pow(pos.Z-465.748,2)<=6.430131*6.430131))
                return Refuse(name,questId,"outside-cargo-range");
            p.Credited ??= [];
            if (!p.Credited.Add(levelRow)) return Refuse(name,questId,"already-credited");
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (questId==66422 && q.IsTrial && q.Step(p.Seq) is {} stage && QuestRules.RiderAmbush(q,stage))
        {
            // QST_GaiUsb604 cylinder, baked scene/markers.json. The client cannot supply the host position.
            if (atSeq is not [{LevelRow:4289908,Territory:155,EventType:QuestRangeTable.WithinRange}] ||
                territory!=155 || feet is not {} v || !(Math.Abs(v.Y-234.9147)<=3.139927 &&
                Math.Pow(v.X-50.78757,2)+Math.Pow(v.Z-348.7843,2)<=3.480394*3.480394))
                return Refuse(name,questId,"outside-rider-range");
            p.Credited ??= [];
            if (!p.Credited.Add(levelRow)) return Refuse(name,questId,"already-credited");
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (atSeq.FirstOrDefault(r => r.EventType == QuestRangeTable.WithinRange && r.ServerEffect == "set-counter" && r.Counter is not null) is not { Counter: { } counter } row)
            return Refuse(name, questId, "no-server-effect");
        if (q.Step(p.Seq) is { } st && (st.Kills.Any(k => k.Counter == counter) || (st.TodoCounter == counter && st.Qty > 1)))
            return Refuse(name, questId, "counter-in-use");
        if (p.Counters.GetValueOrDefault(counter) >= row.Threshold) return Refuse(name, questId, "already-credited");
        p.Counters[counter] = row.Threshold;
        return new QuestOutcome(name, questId, true, null, QuestRules.View(questId, p), false, false, null, [], p.Slot);
    });
}
