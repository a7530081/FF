// Reuse the five independent counters from mog-dialogues. No client scene dispatch is assumed.
void VerifyMog(Func<R> open,int attempt)
{
    const int id=67159;
    void Must(bool ok,string why)
    {
        if(!ok)throw new InvalidDataException($"67159 attempt {attempt}: {why}");
    }
    void Denied(QuestOutcome a)=>Must(!a.Accepted && !a.Cleared && a.Entry==null && a.Reward==null,"unexpected credit");
    using var proof=JsonDocument.Parse(File.ReadAllBytes("mog.json"));
    var people=proof.RootElement.GetProperty("contacts").EnumerateArray().Select(x=>{
        int I(string key)=>x.GetProperty(key).GetInt32();
        int scene=I("scene");
        return (claim:new MogDialogues.Receipt(id,1,I("npc"),I("level"),400,scene,true,0,
            scene==5?5888314:0,scene==5?5888313:0),field:x.GetProperty("counter").GetString()!,alt:I("alternate"));
    }).ToArray();
    var movie=new MogDialogues.Receipt(id,2,1012077,5814707,400,10,true,823);
    var finish=new MogDialogues.Receipt(id,255,1012078,5814708,400,11,true);
    var q=book.Find(id)!;
    int[] Order(int rank)
    {
        var pool=Enumerable.Range(0,5).ToList();
        var result=new List<int>();
        while(pool.Count>0){
            int index=rank%pool.Count;
            rank/=pool.Count;
            result.Add(pool[index]);
            pool.RemoveAt(index);
        }
        return result.ToArray();
    }
    if(attempt==1){
        var orders=new HashSet<string>();
        for(int rank=0;rank<120;rank++){
            var permutation=Order(rank);
            Must(orders.Add(string.Join(",",permutation)),"duplicate order");
            var progress=new QuestProgress {Seq=1};
            var bytes=new int[6];
            int count=0;
            foreach(int index in permutation){
                var (e,key,alt)=people[index];
                Must(MogDialogues.Credit(q,progress,e,true)==null,"credit");
                int pos=Array.IndexOf(QuestCatalog.CounterNames,key);
                bytes[pos/2]|=1<<(4*(pos%2));
                if(++count<5){
                    Must(progress.Seq==1 && progress.Credited?.Count==count &&
                         progress.VarBytes().SequenceEqual(bytes),"counter state");
                    progress=JsonSerializer.Deserialize<QuestProgress>(JsonSerializer.Serialize(progress))!;
                    Must(MogDialogues.Credit(q,progress,e,true)=="already-credited","duplicate contact");
                }
            }
            Must(progress.Seq==2 && progress.Credited==null && progress.Counters.Count==0 &&
                MogDialogues.Credit(q,progress,movie,true)==null && progress.Seq==255,"movie gate");
        }
    }
    R WithReceipts(){
        var service=open();
        service.AttachMogContacts(true);
        return service;
    }
    int[] prior;
    long gil;
    using(var svc=WithReceipts()){
        var log=svc.GetQuestSnapshot(Op());
        prior=log.Completed.ToArray();
        gil=svc.GetInventorySnapshot(Op()).Gil;
        Must(log.Active.Single() is {Quest:67159,Seq:1} && q.Previous.All(prior.Contains),"start");
    }
    int nSeen=0;
    foreach(int index in Order(attempt-1)){
        var (e,field,alt)=people[index];
        var token=Op();
        using(var svc=WithReceipts()){
            Must(svc.QuestTalk(Op(),id,e.Npc).Reason=="mog-proof-required","talk bypass");
            Denied(svc.MogDialogueConfirmed(Op(),e));
            foreach(var wrong in new[]{movie,e with {Scene=alt},e with {Successful=false},e with {Territory=401},
                e with {Placement=e.Placement+1},e with {BoundActor0=5888313,BoundActor1=5888314}})
                Denied(svc.MogDialogueConfirmed(Op(),wrong,true));
            var ack=svc.MogDialogueConfirmed(token,e,true);
            Must(ack.Accepted && ack.Entry?.Seq==(++nSeen==5?2:1),"contact "+ack.Reason);
        }
        using(var svc=WithReceipts()){
            Must(svc.MogDialogueConfirmed(token,e,true).Accepted,"retry");
            Denied(svc.MogDialogueConfirmed(Op(),e,true));
            Denied(svc.QuestComplete(Op(),id,finish.Npc,0));
            var active=svc.GetQuestSnapshot(Op()).Active.Single();
            Must(nSeen<5?active.Seq==1 && active.Counters.Count==nSeen && active.Counters[field]==1:
                active.Seq==2 && active.Counters.Count==0,"reload");
        }
    }
    var film=Op();
    var payment=Op();
    using(var svc=WithReceipts()){
        Must(svc.QuestTalk(Op(),id,movie.Npc).Reason=="mog-proof-required","movie bypass");
        foreach(var wrong in new[]{movie with {CompletedCutscene=0},movie with {CompletedCutscene=822},
                movie with {Successful=false},movie with {Scene=9}})
            Denied(svc.MogDialogueConfirmed(Op(),wrong,true));
        Must(svc.MogDialogueConfirmed(film,movie,true).Entry?.Seq==255,"movie");
    }
    using(var svc=WithReceipts()){
        Must(svc.MogDialogueConfirmed(film,movie,true).Accepted,"film retry");
        Denied(svc.MogDialogueConfirmed(Op(),movie,true));
        Must(svc.GetInventorySnapshot(Op()).Gil==gil && MogDialogues.Endpoint(finish,true),"end");
        var ack=svc.QuestComplete(payment,id,finish.Npc,0);
        Must(ack.Cleared && ack.Reward?.Gil==485,"reward "+ack.Reason);
    }
    using(var svc=WithReceipts()){
        Must(svc.QuestComplete(payment,id,finish.Npc,0).Accepted,"retry payment");
        Denied(svc.QuestComplete(Op(),id,finish.Npc,0));
        var log=svc.GetQuestSnapshot(Op());
        Must(!log.Active.Any() && log.Completed.Order().SequenceEqual(prior.Append(id).Order())
            && svc.GetInventorySnapshot(Op()).Gil==gil+485,"history");
    }
}
