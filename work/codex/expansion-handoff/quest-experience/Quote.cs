using Reimagined.Runs;

namespace QuestExperienceProposal;

public sealed record FixedQuestRow(int Quest, int Level, int Offset, int Factor);
public sealed record FixedQuestData(int[] ToNext, int[] Scaled, int[] Modifier, FixedQuestRow[] Quests);
public sealed record ExperienceQuote(long BaseExperience, long CareerUnits);

public sealed class FixedQuestExperience
{
    private readonly QuestExpTable table;
    private readonly Dictionary<int, FixedQuestRow> quests;

    public FixedQuestExperience(FixedQuestData data)
    {
        if (data.ToNext.Length != 100 || data.Scaled.Length != 100 || data.Modifier.Length != 100 ||
            data.ToNext.Any(value => value <= 0)) throw new InvalidDataException("Unexpected native level range");
        table = new QuestExpTable(data.ToNext, data.Scaled, data.Modifier);
        quests = data.Quests.ToDictionary(q => q.Quest);
    }

    // Quote an audited, fixed base reward. Eligibility, payout, caps and bonuses are separate host decisions.
    public ExperienceQuote? Quote(int quest, int level, int factor, int playerLevel, bool enabled=false)
    {
        if (!enabled || playerLevel is < 1 or > 100 || !quests.TryGetValue(quest, out var row) ||
            row.Level != level || row.Factor != factor) return null;
        var effective = level + row.Offset;
        if (effective is < 1 or > 100) return null;
        return new ExperienceQuote(table.Original(factor,effective),
            table.Career(factor,effective,playerLevel,RunService.CareerExperienceToNext(playerLevel)));
    }
}
