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

internal sealed class ActivityRouter
{
    private readonly Dictionary<string, ILocalActivity> active = new(StringComparer.Ordinal);
    public bool HasObservers => active.Count != 0;
    public IEnumerable<string> Routes => active.Keys.Order(StringComparer.Ordinal);

    public void Register(ILocalActivity? activity)
    {
        if (activity is null) return;
        if (!activity.MessageType.EndsWith("-op", StringComparison.Ordinal))
            throw new ArgumentException("An activity needs its own operation name.");
        active.Add(activity.MessageType, activity);
    }

    public bool TryHandle(string type, JsonObject message, Action<object> emit)
    {
        if (!active.TryGetValue(type, out var service)) return false;
        emit(service.Handle(message));
        return true;
    }

    // Only the authoritative field/duty death loop calls this. No command accepts a kill receipt.
    public void Observe(ActivityDefeat defeat)
    {
        foreach (var service in active.Values)
            service.Observe(defeat);
    }
}
