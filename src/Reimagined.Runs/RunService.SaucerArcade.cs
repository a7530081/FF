namespace Reimagined.Runs;

// The trusted game host owns position, confirmation and grading. Do not deserialize a
// player's reported score or fee into these service calls. See the local measurements
// in work/codex/systems/gold-saucer/round25-event/STATUS.md and settlement.patch.
public sealed record SaucerArcadeVisit(string Id, int Machine, int ObjectId, int Placement, int Fee);
public sealed record SaucerArcadeReceipt(SaucerArcadeVisit Visit, int Delta, int Balance, long Revision, bool Active);
public enum SaucerArcadeResult { Cancel, Basket, LargeBall, SmallBall, Good, Fine, Excellent }

public sealed partial class RunService
{
    private static bool SaucerMachine(int machine, int objectId, int placement) =>
        (machine, objectId, placement) is
            (2359297, 2004804, 5038690 or 5572104) or
            (2359298, 2005036, 5460148 or 5646183) or
            (2359299, 2005035, 5460142 or 5646182) or
            (2359300, 2005029, 5460149 or 5646184);

    private static int ArcadeAward(int machine, SaucerArcadeResult result, int points) =>
        (machine, result, points) switch
        {
            (_, SaucerArcadeResult.Cancel, 0) => 0,
            (2359297, SaucerArcadeResult.Basket, 1 or 2) => 20,
            (2359297, SaucerArcadeResult.Basket, 3 or 4) => 30,
            (2359297, SaucerArcadeResult.Basket, >= 5) => 50,
            (2359298, SaucerArcadeResult.LargeBall, 0) => 10,
            (2359298, SaucerArcadeResult.SmallBall, 0) => 25,
            (2359299 or 2359300, SaucerArcadeResult.Good, 0) => 10,
            (2359299 or 2359300, SaucerArcadeResult.Fine, 0) => 15,
            (2359299 or 2359300, SaucerArcadeResult.Excellent, 0) => 25,
            _ => throw Error("invalid-arcade-result")
        };

    /// <summary>Server-only. A price must be confirmed before admission. No guessed or client-supplied fee.</summary>
    public SaucerArcadeReceipt SaucerArcadeStart(Operation op, int territory, long revision, int machine,
        int objectId, int placement, int? quotedFee, bool confirmed) =>
        store.Mutate(op, new { kind = "saucer-arcade-admit", op.CharacterId, territory, revision, machine,
            objectId, placement, quotedFee, confirmed }, state =>
        {
            var c = Own(state, op);
            var s = SaucerForChange(state, c, territory, revision);
            if (!confirmed || quotedFee is null or <= 0) throw Error("arcade-quote-required");
            if (!SaucerMachine(machine, objectId, placement)) throw Error("unknown-arcade-machine");
            if (s.Arcade != null || s.TicketId != null) throw Error("saucer-busy");
            if (s.Balance < quotedFee) throw Error("insufficient-mgp");
            var maxAward = machine == 2359297 ? 50 : 25;
            if (s.Balance - quotedFee.Value > SaucerLimit - maxAward) throw Error("mgp-overflow");

            var visit = new SaucerArcadeVisit(Guid.NewGuid().ToString("N"), machine, objectId, placement, quotedFee.Value);
            s.Arcade = visit;
            s.Balance -= visit.Fee;
            s.Revision++;
            c.ClientSaucer = s;
            return new SaucerArcadeReceipt(visit, -visit.Fee, s.Balance, s.Revision, true);
        });

    /// <summary>Only an authoritative grade for the exact active admission can settle it. Cancellation has no refund.</summary>
    public SaucerArcadeReceipt SaucerArcadeClose(Operation op, int territory, long revision,
        SaucerArcadeVisit visit, SaucerArcadeResult result, int points = 0) =>
        store.Mutate(op, new { kind = "saucer-arcade-close", op.CharacterId, territory, revision, visit, result, points }, state =>
        {
            var c = Own(state, op);
            var s = SaucerForChange(state, c, territory, revision);
            if (s.Arcade == null || s.Arcade != visit) throw Error("unknown-arcade-visit");
            int prize = ArcadeAward(visit.Machine, result, points);
            if (s.Balance > SaucerLimit - prize) throw Error("mgp-overflow");
            s.Balance += prize;
            s.Arcade = null;
            s.Revision++;
            return new SaucerArcadeReceipt(visit, prize, s.Balance, s.Revision, false);
        });
}
