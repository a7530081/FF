namespace Reimagined.Runs;

// SaveStore snapshots are JSON-cloned before returning to the bridge.
// Use named properties: a ValueTuple would lose its fields in buffered mode.
public sealed record ChapterProgress(QuestSnapshot Snapshot, string OriginalClass);

public sealed partial class RunService
{
    // Read the original and current job in the same transaction. No initial quest
    // journal, operation receipt, inventory or career progression is created.
    public ChapterProgress ReadChapterProgress(string ownerId, string characterId)
        => store.Read(state =>
        {
            var actor = Own(state, ownerId, characterId);
            var job = actor.SelectedJobId;
            var snapshot = actor.ClientQuests is null
                ? new QuestSnapshot([], [], [], Level(actor, job), job, QuestCatalog.ClassJobIds.GetValueOrDefault(job, 0))
                : Snap(actor);
            return new ChapterProgress(snapshot, actor.OriginalClass);
        });
}
