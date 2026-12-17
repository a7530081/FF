namespace Reimagined.Runs;

public sealed partial class RunService
{
    // A real promotion and its equipped crystal are required even on a test route.
    public bool JobEventEligible(Career c, JobEventTrial trial)
    {
        var q = trial.Entry;
        return JobEventTrial.Selected(q.Id) && ReferenceEquals(questRules?.Catalog.Find(q.Id), q) &&
            OriginalSoulCrystals && OriginalKitRuns && !QuestLockInterim &&
            c.SelectedJobId=="BRD" && c.QualifiedJobs.Contains("BRD") && c.UnlockedJobs.Contains("BRD") &&
            c.ClientInventory?.Get(InvContainers.Equipped,13)?.ItemId == 4546 &&
            c.ClientQuests is {} log && !log.Completed.Contains(q.Id) && !c.RewardedQuestIds.Contains(q.Id) &&
            q.Previous.All(id=>log.Completed.Contains(id) && c.RewardedQuestIds.Contains(id)) &&
            log.Completed.Contains(66621) && c.RewardedQuestIds.Contains(66621) &&
            OriginalJobQuestBlock(c,q,null) == null;
    }

    public QuestOutcome StartJobEvent(Operation op, JobEventTrial trial, int zone, int actor, int instance, int action) =>
        store.Mutate(op, new { kind="start-job-event", op.CharacterId, trial.Entry.Id, zone, actor, instance, action }, state =>
    {
        const string name = "interact";
        int id = trial.Entry.Id;
        var c = Own(state, op);
        RequireOutsideRunOrField(state,c);
        if (!JobEventEligible(c,trial) || LogOf(c).Active.GetValueOrDefault(id) is not { Seq:1, AcceptJob:23 } p ||
            p.Credited?.Count > 0 || zone!=trial.Wait.Zone || actor!=trial.Wait.Actor ||
            instance!=trial.Wait.Instance || action!=trial.WaitAction)
            return Refuse(name,id,"job-event-not-ready");
        // The object is a separately verified witness. It is never an enemy member.
        p.Credited = [instance];
        return new QuestOutcome(name,id,true,null,QuestRules.View(id,p),false,false,null,[],p.Slot);
    });

    public QuestOutcome ConfirmJobEventDefeat(Operation op, JobEventTrial trial, int zone, int row, int bnpcBase,
        int bnpcName, string actor, string receipt) =>
        store.Mutate(op, new { kind="job-event-defeat", op.CharacterId, trial.Entry.Id, zone, row, bnpcBase, bnpcName,
            actor, receipt }, state =>
    {
        const string name = "event-enemy-kill";
        int id = trial.Entry.Id;
        var c = Own(state,op);
        RequireOutsideRunOrField(state,c);
        var member = trial.Enemies.SingleOrDefault(e=>e.Row==row);
        if (!JobEventEligible(c,trial) || LogOf(c).Active.GetValueOrDefault(id) is not { Seq:1, AcceptJob:23 } p ||
            p.Credited?.Contains(trial.Wait.Instance)!=true || member==null ||
            member.Location.TerritoryId!=zone || member.Base!=bnpcBase || member.Name!=bnpcName ||
            string.IsNullOrEmpty(actor) || string.IsNullOrEmpty(receipt))
            return Refuse(name,id,"job-event-unconfirmed");
        var (ok, reason, entry) = QRules().EventEnemyKilled(LogOf(c),trial.Group,row,bnpcName);
        if (!ok) return Refuse(name,id,reason ?? "job-event-refused");
        // Advance clears the old step. Preserve a closed, server-side receipt set for turn-in
        // and reconnect. No count, action grant or reward is taken from a client request.
        if (p.Seq == 255) p.Credited = [trial.Wait.Instance, .. trial.Enemies.Select(e=>(long)e.Row)];
        return new QuestOutcome(name,id,true,null,entry,false,false,null,[],p.Slot);
    });
}
