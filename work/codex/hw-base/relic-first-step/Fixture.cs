namespace Reimagined.Runs;

// Test-only adapter. The production-facing proposal contains only RelicFirstStep.
public sealed partial class RunService
{
    public QuestEntry? TryRelicTalk(Operation op, string acceptance, RelicFirstStep.Scene scene, bool enabled) =>
        store.Mutate(op, new { kind = "relic-talk-fixture", acceptance, scene, enabled }, state =>
        {
            var career = Own(state, op);
            var selected = QuestCatalog.ClassJobIds.GetValueOrDefault(career.SelectedJobId, 0);
            var current = new RelicFirstStep.Session(op.CharacterId, acceptance, selected);
            return new TalkResult(RelicFirstStep.AfterConversation(QRules(), LogOf(career), current, scene, enabled));
        }).Entry;

    private sealed record TalkResult(QuestEntry? Entry);
}
