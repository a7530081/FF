using Reimagined.Runs;

internal static class UltimaStages
{
    internal static object Run()
    {
        const int questId = 70058;
        var quests = QuestCatalog.Load("replay/ultima/quest.json");
        var quest = quests.Find(questId)!;
        var duties = DutyCatalog.Load("replay/ultima");
        var results = new DutyQuestResults("replay/ultima/contracts");
        var observations = new List<object>();
        var successes = new List<(int Cfc, int From, int To)>();
        foreach (var def in duties.Duties.Values.OrderBy(d => d.Cfc))
        foreach (var step in quest.Steps)
        {
            var log = new ClientQuestLog();
            log.Active.Add(questId, new QuestProgress { Seq=step.Seq });
            var fixture = def with { Bosses=[new DutyBoss("final",1,"synthetic")] };
            var session = new DutySession(fixture,1,[],(132,1,2,3,4));
            session.Enter(0);
            if (results.Apply(quests,log,session,def.Territory).Count != 0)
                throw new InvalidDataException("early clear");
            session.BossDown(1);
            if (session.Phase != DutyPhase.Cleared)
                throw new InvalidDataException("synthetic clear unavailable");
            if (results.Apply(quests,log,session,def.Territory+1).Count != 0)
                throw new InvalidDataException("wrong territory");
            var applied = results.Apply(quests,log,session,def.Territory);
            if (applied.Count != 0) successes.Add((def.Cfc,step.Seq,log.Active[questId].Seq));
            else if(log.Active[questId].Seq != step.Seq) throw new InvalidDataException("mutated on refusal");
            if (results.Apply(quests,log,session,def.Territory).Count != 0)
                throw new InvalidDataException("duplicate clear");
            observations.Add(new { cfc=def.Cfc, stage=step.Seq, after=log.Active[questId].Seq });
        }
        if (!successes.SequenceEqual(new[] {(16,2,3),(830,4,5)}))
            throw new InvalidDataException("unexpected transitions " + string.Join(", ",successes));
        return new {quest=questId, observations};
    }
}
