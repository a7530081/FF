using System.Text.Json.Serialization;

namespace Reimagined.Runs;

// Only non-running, uncompleted journal entries have an authoritative local transition.
public sealed record ClientLeveState(long Version, DateTimeOffset IssuedThrough, int Allowances, int[] Accepted);

public sealed partial class Career
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public ClientLeveState? ClientLeves { get; set; }
}

public sealed record LeveActivityView(string Job, int Level, int[] Completed, ClientLeveState? Journal);

public sealed partial class RunService
{
    private LeveActivityView LeveView(Career career) => new(career.SelectedJobId, Level(career, career.SelectedJobId),
        career.ClientQuests?.Completed.ToArray() ?? [], career.ClientLeves is { } j
            ? j with { Accepted = j.Accepted?.ToArray() ?? throw Error("invalid-journal") } : null);

    public LeveActivityView ReadLeveJournal(Operation operation) =>
        store.Read(state => LeveView(Own(state, operation)));

    // Only the in-process rule adapter supplies the transition. Validate the live job, quests and journal
    // within the same write as the debit. A failed transition leaves no receipt or partial debit.
    public ClientLeveState ChangeLeveJournal(Operation operation, long version, string action, int leveId,
        Func<LeveActivityView, ClientLeveState> transition)
    {
        var applied = false;
        var result = store.Mutate(operation, new { kind = "leve-journal", operation.CharacterId, version, action, leveId }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if ((career.ClientLeves?.Version ?? 0) != version) throw Error("stale-journal");
            var next = transition(LeveView(career));
            if (next.Version != checked(version + 1) || next.Allowances < 0 || next.Accepted is null ||
                next.Accepted.Length != next.Accepted.Distinct().Count()) throw Error("invalid-journal");
            applied = true;
            return career.ClientLeves = next with { Accepted = next.Accepted.ToArray() };
        });
        if (!applied) throw Error("already-applied");
        return result;
    }
}
