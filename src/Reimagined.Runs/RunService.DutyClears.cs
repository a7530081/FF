using System.Text.Json.Serialization;

namespace Reimagined.Runs;

public sealed partial class Career
{
    // Historical duty facts are independent of optional currency and session lifetimes.
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public SortedSet<int>? FirstDutyClears { get; set; }
}

public sealed record DutyClearPayout(bool FirstClear, long Gil);

public sealed partial class RunService
{
    // A legacy store may be the only record. Never infer a clear from an unlocked
    // duty, a quest step, the kill of one enemy, or the presence of a party.
    private static SortedSet<int> KnownClears(Career career)
    {
        var clears = new SortedSet<int>();
        if (career.FirstDutyClears is { } recorded) clears.UnionWith(recorded);
        if (career.ClientStore?.ClearedDuties is { } legacy) clears.UnionWith(legacy);
        return clears;
    }

    public SortedSet<int> DutyClearSnapshot(Operation op) =>
        store.Read(state => KnownClears(Own(state, op)));

    // Caller is the server's successful duty session, never a client grant.
    // The first clear, the actual gil credited and the normal repeatable EXP
    // belong to one mutation even when optional store currency is disabled.
    public DutyClearPayout AwardDutyClear(Operation operation, int cfc, long firstGil, long experience) =>
        store.Mutate(operation, new { kind = "duty-clear-award", operation.CharacterId, cfc, firstGil, experience }, state =>
        {
            if (cfc <= 0 || firstGil < 0 || experience < 0) throw Error("invalid-duty-award");
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            var first = !KnownClears(career).Contains(cfc);
            long credited = 0;
            if (first && firstGil > 0)
            {
                var rules = ItemRules();
                var inv = InventoryOf(career, rules, []);
                var result = rules.ChangeGil(inv, firstGil);
                // Inventory rules reject the entire payment above the gil cap.
                if (result.Accepted)
                {
                    credited = inv.Gil - career.Gil;
                    career.Gil = inv.Gil;
                }
            }
            (career.FirstDutyClears ??= []).Add(cfc);
            if (experience > 0) ApplyDutyExperience(state, career, experience, originalUnits: true);
            return new DutyClearPayout(first, credited);
        });
}
