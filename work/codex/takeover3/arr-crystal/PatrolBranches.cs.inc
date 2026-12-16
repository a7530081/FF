// Test-only prerequisite snapshots. No claims of playing the intermediate quests.
void VerifyBranches()
{
    int completedBranches=0;
    for(int permutation=0;permutation<2;permutation++)
    {
        bool leftFirst=permutation%2==0;
        int pick=permutation;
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
        FinishNorthern(Reload,permutation,pick,false);
        Offer(67119,"already-active");
        Offer(67133,"prerequisite");
        using(var svc=Reload()) svc.QuestGrant(Op(),[67125]);
        Offer(67133);
        Offer(67133,"already-active");
        completedBranches++;
    }
    if(completedBranches!=2) throw new InvalidDataException("branch coverage");
}
VerifyBranches();

void FinishNorthern(Func<R> Reload,int permutation,int pick,bool continuous)
{
    int attempt=1+permutation*5+pick;
    bool leftFirst=permutation%2==0;
    int northernPick=(permutation/2+pick)%5;
    void Offer(int id,string? reason=null)
    {
        using var svc=Reload();
        var result=svc.QuestAccept(Op(),id,book.Find(id)!.IssuerNpc);
        if(result.Accepted!=(reason==null) || result.Reason!=reason)
            throw new InvalidDataException($"northern {id}: {result.Reason}, expected {reason}");
    }
    if(continuous){
        Offer(67125,"already-completed");
        Offer(67133,"prerequisite");
        Offer(67126);
    }
    long balance;
    using(var svc = Reload()) balance=svc.GetInventorySnapshot(Op()).Gil;
    VerifyGate(Reload,67126,leftFirst?1:2,-1);
    using(var svc = Reload())
        if(svc.GetInventorySnapshot(Op()).Gil-balance!=517)
            throw new InvalidDataException("67126 persisted payout");
    Offer(67126,"already-completed");
    Offer(67127);
    Offer(67128,"prerequisite");
    VerifyNorthern(Reload,leftFirst?1:2,northernPick);
    Offer(67128);
    Offer(67129,"prerequisite");
    VerifyObjects(Reload,permutation,pick%4);
    Offer(67129,"already-active");
    VerifyCheer(Reload,permutation,pick);
    Offer(67130,"already-active");
    VerifySpring(Reload,attempt,(attempt-1)%4);
    Offer(67130,"already-completed");
    Offer(67132,"prerequisite");
    VerifyBridge(Reload,attempt,-1);
    Offer(67131,"already-completed");
    Offer(67133,"prerequisite");
    VerifyReturn(Reload,attempt,(attempt-1)%3);
    Offer(67132,"already-completed");
    if(continuous){
        VerifyBoreal(Reload,attempt,67133);
        Offer(67133,"already-completed");
        Offer(67135,"prerequisite");
        VerifyAudience(Reload,attempt);
        Offer(67134,"already-completed");
        InventorySnapshot before;
        using(var svc=Reload())before=svc.GetInventorySnapshot(Op());
        VerifyGate(Reload,67135,attempt,-1);
        using(var svc=Reload())
            if(svc.GetInventorySnapshot(Op()).Gil-before.Gil!=1607)
                throw new InvalidDataException("67135 persisted payout");
        Offer(67135,"already-completed");
        VerifySearch(Reload,attempt);
        Offer(67136,"already-completed");
        Offer(67138,"prerequisite");
        VerifyRescuePayment(Reload,attempt,pick);
        Offer(67137,"already-completed");
        VerifyMarker(Reload,attempt);
        Offer(67138,"already-completed");
        VerifyRoom(Reload,attempt);
        Offer(67139,"already-completed");
        VerifyPass(Reload,attempt);
        Offer(67140,"already-completed");
        VerifyCollection(Reload,permutation,pick%3);
        Offer(67141,"already-completed");
        VerifyBoreal(Reload,attempt,67142);
        Offer(67142,"already-completed");
        Offer(67144,"prerequisite");
        VerifyInquiries(Reload,permutation,attempt);
        Offer(67143,"already-completed");
        VerifyParcel(Reload,attempt);
        Offer(67144,"already-completed");
        VerifyRidge(Reload,attempt);
        Offer(67147,"already-completed");
        Offer(67149,"prerequisite");
        VerifyFoothill(Reload,67148,attempt);
        Offer(67148,"already-completed");
        VerifyHermit(Reload,attempt);
        Offer(67149,"already-completed");
        using(var svc=Reload())
        {
            var missing=svc.QuestAccept(Op(),67151,book.Find(67151)!.IssuerNpc);
            if(missing.Accepted || missing.Reason is not ("level" or "prerequisite"))
                throw new InvalidDataException("67151 early admission");
            if(missing.Reason=="level")
            {
                var practice=Op();
                var amount=svc.FieldExperienceAfter67149(practice);
                if(amount<=0 || svc.FieldExperienceAfter67149(practice)!=amount ||
                    svc.FieldExperienceAfter67149(Op())!=0)
                    throw new InvalidDataException("training replay");
                Console.WriteLine($"offline field XP {attempt} +{amount}");
            }
        }
        Offer(67151,"prerequisite");
        VerifyFoothill(Reload,67150,attempt);
        Offer(67150,"already-completed");
        VerifyLayout(Reload,attempt);
        Offer(67151,"already-completed");
        VerifyTrial(Reload,attempt);
        VerifyPeak(Reload,attempt);
        Offer(67154,"already-active");
        VerifyLookout(Reload,attempt,permutation);
        Offer(67154,"already-completed");
        using(var svc=Reload()){
            var practice=Op();
            var amount=svc.FieldPractice(practice,67154,54);
            if(amount<0 || svc.FieldPractice(practice,67154,54)!=amount || svc.FieldPractice(Op(),67154,54)!=0)
                throw new InvalidDataException("54 practice replay");
            Console.WriteLine($"offline level54 XP {attempt} +{amount}");
        }
        foreach(int id in new[]{67156,67157,67158,67159}) Offer(id,"prerequisite");
        VerifyBranch55(Reload,67155,attempt,permutation,pick);
        var forkOrder=new[]{"678","687","768","786","867","876"}[permutation];
        foreach(char digit in forkOrder){
            Offer(67159,"prerequisite");
            int id=67150+(digit-'0');
            if(id==67156)VerifyCollection(Reload,permutation,pick,true);
            else VerifyBranch55(Reload,id,attempt,permutation,pick);
            Offer(id,"already-completed");
        }
        Offer(67159);
        Offer(67159,"already-active");
        Offer(67160,"prerequisite");
        VerifyMog(Reload,attempt);
        Offer(67159,"already-completed");
        VerifyNorth60(Reload,attempt);
        VerifyForest(Reload,67161,attempt);
        VerifyForest(Reload,67162,attempt);
        VerifyObject63(Reload,attempt);
        VerifyForest(Reload,67164,attempt);
        Offer(67165);
        Offer(67165,"already-active");
        VerifyTravel(Reload,67165,attempt);
        VerifyTravel(Reload,67166,attempt);
        VerifyTalk67(Reload,67167,attempt);
        VerifyTravel(Reload,67168,attempt);
        void PracticeBefore(int prior,int level){
            using var svc=Reload();
            var token=Op();
            var amount=svc.FieldPractice(token,prior,level);
            if(amount<0 || svc.FieldPractice(token,prior,level)!=amount || svc.FieldPractice(Op(),prior,level)!=0)
                throw new InvalidDataException($"practice {level}");
            Console.WriteLine($"offline level{level} XP {attempt} +{amount}");
        }
        PracticeBefore(67168,55);
        VerifyTalk67(Reload,67169,attempt);
        VerifyWyrm(Reload,attempt);
        VerifySong(Reload,67171,attempt);
        PracticeBefore(67171,56);
        VerifySong(Reload,67172,attempt);
        VerifyTravel(Reload,67173,attempt);
        Offer(67174);
        Offer(67174,"already-active");
        Offer(67529,"prerequisite");
        VerifyNorth74(Reload,attempt);
        foreach(int id in new[]{67529,67530,67531}){
            Offer(id+1,"prerequisite");
            VerifyInn(Reload,id,attempt);
            Offer(id,"already-completed");
        }
        VerifyInquiry32(Reload,attempt);
        PracticeBefore(67532,57);
        Offer(67176,"prerequisite");
        VerifyPass75(Reload,attempt);
        VerifyAlly(Reload,attempt);
        Offer(67177,"already-active");
        VerifyChange(Reload,attempt);
        VerifyArrival79(Reload,attempt);
        VerifyWatch(Reload,attempt);
        VerifyMeeting(Reload,attempt);
        VerifyTravel(Reload,67182,attempt);
        VerifyTrial83(Reload,attempt);
        Offer(67184,"already-active");
        VerifySky(Reload,attempt);
        VerifyVisit86(Reload,67186,attempt);
        VerifyNorth87(Reload,67187,attempt);
        VerifyNorth87(Reload,67188,attempt);
        VerifyVisit86(Reload,67189,attempt);
        VerifyVisit86(Reload,67190,attempt);
        PracticeBefore(67190,58);
        VerifyTravel(Reload,67191,attempt);
        VerifyTravel(Reload,67192,attempt);
        Offer(67193);
        Offer(67193,"already-active");
        VerifyUpland(Reload,attempt);
        Offer(67194);
        Offer(67194,"already-active");
    }
}
