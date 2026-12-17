using System.Numerics;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront;

// The character and location can change while a bridge is alive. Do not capture either at registration time.
internal sealed record ActivityContext(
    string Project, RunService Runs, Func<string, Operation> Op, Func<Career> Current,
    Func<RoomWarpState> Location, Func<DateTimeOffset> UtcNow, Action<string> Log);

internal readonly record struct ActivityDefeat(int Territory, int BNpcNameId, string Receipt, int? DutyInstance, string? FieldRun = null);

internal interface ILocalActivity
{
    string MessageType { get; }
    object Handle(JsonObject message);
    void Observe(ActivityDefeat defeat) { }
}

// Only ephemeral games participate. Clearing a practice must never cancel a paid
// ticket, touch a character, or roll back a committed transaction.
internal interface IPracticeActivity : ILocalActivity
{
    bool InProgress { get; }
    void Moved(int territory, Vector3 feet);
    void ResetSession();
}

internal sealed class ActivityRouter
{
    private readonly List<IPracticeActivity> practices = [];
    private readonly object practiceGate = new();
    private readonly Dictionary<string, ILocalActivity> active = new(StringComparer.Ordinal);
    public bool HasObservers => active.Count != 0;
    public IEnumerable<string> Routes => active.Keys.Order(StringComparer.Ordinal);

    public void Register(ILocalActivity? activity)
    {
        if (activity is null) return;
        if (!activity.MessageType.EndsWith("-op", StringComparison.Ordinal))
            throw new ArgumentException("An activity needs its own operation name.");
        active.Add(activity.MessageType, activity);
        if (activity is IPracticeActivity practice) practices.Add(practice);
    }

    public void Moved(int territory, Vector3 feet)
    {
        if (practices.Count == 0) return;
        lock (practiceGate)
            foreach (var practice in practices) practice.Moved(territory, feet);
    }

    public void ResetSession()
    {
        lock (practiceGate)
            foreach (var practice in practices) practice.ResetSession();
    }

    public bool TryHandle(string type, JsonObject message, Action<object> emit)
    {
        if (!active.TryGetValue(type, out var service)) return false;
        if (service is not IPracticeActivity practice)
        {
            emit(service.Handle(message));
            return true;
        }
        object reply;
        lock (practiceGate)
        {
            bool wasPlaying = practice.InProgress;
            reply = practice.Handle(message);
            // Only a successful seat or started round can take over another game.
            if (!wasPlaying && practice.InProgress)
                foreach (var other in practices)
                    if (!ReferenceEquals(practice, other)) other.ResetSession();
        }
        emit(reply);
        return true;
    }

    // Only the authoritative field/duty death loop calls this. No command accepts a kill receipt.
    public void Observe(ActivityDefeat defeat)
    {
        foreach (var service in active.Values)
            service.Observe(defeat);
    }
}
