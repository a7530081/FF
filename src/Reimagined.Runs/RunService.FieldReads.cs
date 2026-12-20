namespace Reimagined.Runs;

public sealed partial class RunService
{
    public sealed record FieldIdentity(string DisplayName, string? ActiveRunId);

    // SaveStore.Read serializes its return value for isolation. Do not copy the entire
    // inventory, quest journal and run just to produce a field delta.
    public FieldIdentity FieldIdentityOf(string ownerId, string characterId) => store.Read(state =>
    {
        var c = Own(state,ownerId,characterId);
        return new FieldIdentity(c.DisplayName,c.ActiveRunId);
    });

    public bool IsMounted(string ownerId, string characterId) =>
        store.Read(state => Own(state,ownerId,characterId).ClientTravel is { Mounted: > 0 });
}
