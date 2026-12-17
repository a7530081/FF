namespace Reimagined.Runs;

/// <summary>Travel between territories (teleport, warp): the fare and the new location are one receipted mutation.</summary>
public sealed partial class RunService
{
    private static bool FinitePosition(double x, double y, double z, double facing) =>
        double.IsFinite(x) && double.IsFinite(y) && double.IsFinite(z) && double.IsFinite(facing);

    private static void ValidateTownLocation(TownLocation? location)
    {
        if (location is null || !FinitePosition(location.X, location.Y, location.Z, location.Facing))
            throw Error("invalid-location");
    }

    /// <summary>
    /// Charge <paramref name="fee"/> gil and move the stored location to <paramref name="destination"/> in one operation
    /// (a replayed request id returns the stored result and never charges twice). Refused when gil is short or during a
    /// run that is not a field visit. The receipt binds the request (<paramref name="purpose"/>, e.g. "teleport 9",
    /// "warp 131102 1004433"), not the fee or arrival derived from the position, so a retried request replays.
    /// </summary>
    public CharacterView PayTravel(Operation operation, long fee, TownLocation destination, string purpose) => store.Mutate(operation,
        new { kind = "travel", operation.CharacterId, purpose }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            if (fee < 0) throw Error("invalid-fee");
            ValidateTownLocation(destination);
            if (career.Gil < fee) throw new RuleException("travel-insufficient-gil", $"金幣不足：需要 {fee} Gil，目前 {career.Gil} Gil。");
            career.Gil -= fee;
            career.TownLocation = destination;
            return View(state, career);
        });

    /// <summary>
    /// Undo a paid trip whose arrival was then refused (e.g. the field run could not start): the fee goes back and the
    /// stored location returns to <paramref name="previous"/>. Its own receipted operation (id of the trip + ":refund").
    /// </summary>
    public CharacterView RefundTravel(Operation operation, long fee, TownLocation? previous, string purpose) => store.Mutate(operation,
        new { kind = "travel-refund", operation.CharacterId, fee, purpose }, state =>
        {
            var career = Own(state, operation);
            if (fee < 0) throw Error("invalid-fee");
            if (previous != null) ValidateTownLocation(previous);
            career.Gil = checked(career.Gil + fee);
            career.TownLocation = previous;
            return View(state, career);
        });

    /// <summary>True when this operation id already has a receipt (a retried request: replay, do not validate again).</summary>
    public bool HasReceipt(Operation operation) => store.Read(state => state.Receipts.ContainsKey(operation.OwnerId + "\0" + operation.Id));
}
