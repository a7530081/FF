using System.Text.Json;

namespace Reimagined.Server;

public sealed partial class PlayerStatPipeline
{
    private const int OriginalCap = 50;
    private const int CareerCap = 100; // RunService.AddCareerExperience
    private readonly Dictionary<int, (double Tank, double Other)> attackSlopes = [];

    // A single Lv90 screenshot reference in level-health.json is not a playable range.
    public int PlayableLevelCap { get; private set; } = OriginalCap;
    public int StatLevel(int effectiveLevel) => Math.Clamp(effectiveLevel, 1, PlayableLevelCap);

    private double AttackSlope(string job, int level) =>
        attackSlopes.TryGetValue(level, out var s) ? (tanks.Contains(job) ? s.Tank : s.Other)
            : tanks.Contains(job) && level >= OriginalCap ? 56.0 : 75.0;

    /// <summary>Original host only. Keep the baseline Load API, including the standalone Lv90 test
    /// vector. Validate the whole extension before exposing any levels to gameplay.</summary>
    public static PlayerStatPipeline? LoadForOriginalHost(string project, Action<string>? report = null)
    {
        var pipeline = Load(project);
        if (pipeline is null) return null;
        var path = Path.Combine(project, "data/original-client/e27-level-cap/level-mods.json");
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            pipeline.AddPost50Levels(doc.RootElement);
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException or
            KeyNotFoundException or FormatException or InvalidOperationException or InvalidDataException or OverflowException)
        {
            report?.Invoke($"PLAYER STATS: level-mods.json unavailable or invalid ({error.GetType().Name}), retaining Lv1-50");
            return pipeline;
        }
        report?.Invoke("PLAYER STATS: Lv51-100 ParamGrow SUB/DIV, decadal references, intermediate MAIN/HP/K/fATK estimated, damage reference capped at Lv50");
        return pipeline;
    }

    private void AddPost50Levels(JsonElement document)
    {
        var rows = document.GetProperty("levels");
        if (document.GetProperty("schema").GetString() != "e27-level-cap-level-mods/1" || rows.GetArrayLength() != CareerCap)
            throw new InvalidDataException("level-mods format");
        string[] values = ["main", "levelHp", "kTank", "kOther", "atkSlopeTank", "atkSlopeOther"];
        for (int level = 1; level <= CareerCap; level++)
        {
            var row = rows[level - 1];
            if (row.GetProperty("level").GetInt32() != level) throw new InvalidDataException("level-mods sequence");
            if (level < OriginalCap) continue;
            var sub = row.GetProperty("sub").GetInt32();
            var div = row.GetProperty("div").GetInt32();
            if (sub <= 0 || div <= 0 || sub > div ||
                (level > OriginalCap && (sub < rows[level - 2].GetProperty("sub").GetInt32() ||
                                         div < rows[level - 2].GetProperty("div").GetInt32())))
                throw new InvalidDataException("level-mods ParamGrow");
            if (level % 10 != 0)
            {
                // Never silently replace a future measured value by an estimate.
                if (values.Any(k => row.TryGetProperty(k, out var v) && v.ValueKind != JsonValueKind.Null))
                    throw new InvalidDataException("unexpected non-decadal reference");
                continue;
            }
            if (!row.GetProperty("referenceSubDivAgree").GetBoolean() ||
                values.Any(k => row.GetProperty(k).GetDecimal() is <= 0 or > 100000))
                throw new InvalidDataException("level-mods reference");
            var anchor = (row.GetProperty("main").GetInt32(), sub, div, row.GetProperty("levelHp").GetInt32(),
                row.GetProperty("kTank").GetDouble(), row.GetProperty("kOther").GetDouble());
            if (levels.TryGetValue(level, out var known) && anchor != known)
                throw new InvalidDataException("level-mods conflicts with level-health");
        }

        // SUB and DIV are measured at every level. Only the missing columns are estimated
        // between adjacent references. Decimal arithmetic avoids rounding a K down at a floor boundary.
        for (int level = OriginalCap + 1; level <= CareerCap; level++)
        {
            var row = rows[level - 1];
            int upper = (level + 9) / 10 * 10;
            int offset = level - (upper - 10);
            decimal Value(string key) => (rows[upper - 11].GetProperty(key).GetDecimal() * (10 - offset)
                                        + rows[upper - 1].GetProperty(key).GetDecimal() * offset) / 10;
            int Nearest(string key) => (int)Math.Round(Value(key), MidpointRounding.AwayFromZero);
            levels[level] = (Nearest("main"), row.GetProperty("sub").GetInt32(), row.GetProperty("div").GetInt32(),
                Nearest("levelHp"), (double)Value("kTank"), (double)Value("kOther"));
            attackSlopes[level] = ((double)Value("atkSlopeTank"), (double)Value("atkSlopeOther"));
        }
        PlayableLevelCap = CareerCap;
    }
}
