// Test-only prerequisite snapshots. No claims of playing the intermediate quests.
void VerifyBranches()
{
    int completedBranches=0;
    for(int permutation=0;permutation<6;permutation++)
    for(int pick=0;pick<5;pick++)
    {
        bool leftFirst=permutation%2==0;
        int northernPick=(permutation/2+pick)%5;
        string file = Path.GetFullPath($"branch-{permutation}-{pick}.json");
        R Reload()
        {
            var svc = new R(jobs,file);
            svc.AttachItems(items, starter);
            svc.AttachQuests(book);
            return svc;
        }
        void Offer(int id,string? reason=null)
        {
            using var svc = Reload();
            var result = svc.QuestAccept(Op(),id,book.Find(id)!.IssuerNpc);
            if(result.Accepted!=(reason==null) || result.Reason!=reason)
                throw new InvalidDataException($"offer {id}: {result.Reason}, expected {reason}");
        }
        using(var svc = Reload())
        {
            svc.CreateCharacter(Op(),"GLA");
            svc.BeforeContactChain(Op(),[67118],50);
        }
        Offer(67133,"prerequisite");
        foreach(int first in leftFirst ? new[]{67119,67126} : new[]{67126,67119}) Offer(first);
        Offer(67119,"already-active");
        Offer(67126,"already-active");
        Offer(67127,"prerequisite");
        long balance;
        using(var svc = Reload()) balance=svc.GetInventorySnapshot(Op()).Gil;
        VerifyGate(Reload,67126,leftFirst?1:2,-1);
        using(var svc = Reload())
            if(svc.GetInventorySnapshot(Op()).Gil-balance!=517)
                throw new InvalidDataException("67126 persisted payout");
        Offer(67126,"already-completed");
        Offer(67119,"already-active");
        Offer(67127);
        Offer(67128,"prerequisite");
        VerifyNorthern(Reload,leftFirst?1:2,northernPick);
        Offer(67128);
        Offer(67129,"prerequisite");
        VerifyObjects(Reload,permutation,pick%4);
        Offer(67129,"already-active");
        VerifyCheer(Reload,permutation,pick);
        Offer(67130,"already-active");
        Offer(67119,"already-active");
        int tail = leftFirst ? 67125 : 67132;
        using(var svc = Reload()) svc.QuestGrant(Op(),[tail]);
        Offer(67133,"prerequisite");
        using(var svc = Reload()) svc.QuestGrant(Op(),[leftFirst ? 67132 : 67125]);
        Offer(67133);
        Offer(67133,"already-active");
        completedBranches++;
    }
    if(completedBranches!=30) throw new InvalidDataException("branch coverage");
}
VerifyBranches();
