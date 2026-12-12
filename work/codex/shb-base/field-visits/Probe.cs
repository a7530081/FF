#nullable enable
using Reimagined.Runs;
using System.Text.Json;
using R=Reimagined.Runs.RunService;

var book=QuestCatalog.Load(Path.GetFullPath("data/original-client/quests/complete.json"));
var jobs=JobData.LoadManifest("data/jobs");
var items=ItemCatalog.Load("data/original-client/items/items.json");
var starter=StarterData.Load(Environment.CurrentDirectory);
int n=0,checks=0,denied=0,paid=0;
Operation Op()=>new($"field-visit-{++n}","offline","10");
void Check(bool ok,string why){if(!ok)throw new InvalidDataException(why);checks++;}
void No(QuestOutcome r){Check(!r.Accepted && r.Entry==null && r.Reward==null && !r.Cleared,"credited");denied++;}

var ledger=new Dictionary<string,R.FieldTrail>();
var observed=new Dictionary<string,R.FieldTrail>();
int guarded=0,stale=0,wrong=0,missingLedger=0,missingTrace=0,wrongBranch=0;
void Attach(R svc)=>svc.AttachFieldTrail(id=>ledger.GetValueOrDefault(id),id=>observed.GetValueOrDefault(id));

// Each negative case uses the real operation and a valid Visit with exactly one changed receipt detail.
// Only a rejection before mutation permits the subsequent accepted operation and post-reopen retry.
void Receipts(Operation op,R.RouteKey key,int stage,R.SceneActor actor,Func<QuestOutcome> visit,
              object[] facts,long? transaction=null,int? item=null,int? amount=null,int? held=null){
    long number=transaction??(10000L+n);
    R.FieldTrail Build(){
        var tag=new R.FieldStamp(key,stage,actor,op.Id,number);
        var parts=facts.Select((value,index)=>new R.FieldPart(tag,index,R.FieldDigest(value))).ToArray();
        return item==null?new(tag,parts):new(tag,parts,item,amount,amount,0,true,held,held,held==null?null:"draw");
    }
    var expected=Build();
    var capture=Build();
    Check(!ReferenceEquals(expected.Parts,capture.Parts) && !ledger.ContainsKey(op.Id),"trail identity");
    observed.Add(op.Id,capture);
    No(visit());missingLedger++;
    ledger.Add(op.Id,expected);
    observed.Remove(op.Id);
    No(visit());missingTrace++;
    var staleTag=capture.Stamp with {Event=number+100000};
    for(int i=0;i<facts.Length;i++){
        var parts=capture.Parts.ToArray();
        parts[i]=parts[i] with {Stamp=staleTag};
        observed[op.Id]=capture with {Parts=parts};
        No(visit());stale++;
    }
    // Even two matching records must fail if they both identify another operation.
    var other=Build();
    var changed=other.Stamp with {Op=op.Id+"-older"};
    other=other with {Stamp=changed,Parts=other.Parts.Select(p=>p with {Stamp=changed}).ToArray()};
    ledger[op.Id]=other;
    observed[op.Id]=other;
    No(visit());wrong++;
    if(held==7){
        ledger[op.Id]=expected with {Branch="win"};
        observed[op.Id]=capture with {Branch="win"};
        No(visit());wrongBranch++;
    }
    ledger[op.Id]=expected;
    observed[op.Id]=capture;
    guarded++;
}

void Run69212(){
    var path=JsonSerializer.Deserialize<R.MineRoute[]>(File.ReadAllText("mineproofroute.json"))!.Single();
    int sites=0,trades=0;
    for(int serial=0;serial<1;serial++){
        var k=new R.RouteKey("offline","10",69212,serial+1);
        R.RouteLedger? host=null;
        R.MineObservation? trace=null;
        R Open(){
            var svc=new R(jobs,Path.GetFullPath($"mineproofroute-{serial}.json"));
            svc.AttachItems(items,starter);
            svc.AttachQuests(book);
            svc.AttachRouteLedger((o,c,q)=>host);
            svc.AttachMineProof((x,s)=>trace);
            Attach(svc);
            return svc;
        }
        bool alt=serial>=3;
        long balance;
        using(var svc=Open()){
            svc.CreateCharacter(Op(),"GLA");
            svc.BeforeContactChain(Op(),[69211],80);
            balance=svc.GetInventorySnapshot(Op()).Gil;
        }
        var middle=path.Steps.Where(x=>x.Stage==3).ToList();
        int code=serial;
        for(int j=3;j>1;j--){
            int a=code%j;code/=j;
            (middle[a],middle[j-1])=(middle[j-1],middle[a]);
        }
        R.MineStep[] route=[..path.Steps.Take(3),..middle,..path.Steps.TakeLast(2)];
        for(int i=0;i<route.Length;i++){
            var s=route[i];
            int stage=s.Stage;
            bool end=stage==255;
            host=new(k,stage,null,null,null);
            int? answer=s.Menu==0?null:1+serial%(stage==0 && !alt?2:s.Menu);
            var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),0,true,true,true,false);
            int bit=s.Actor.Npc-2010808;
            R.MineSite? hit=stage==3?new(bit,true,i-3,i-2,bit switch {2=>"AL",3=>"BH",_=>null},bit==1?null:0,
                2002905,i-2,true,bit==1?new(11458,8136782,10,true,true,true):null):null;
            R.MineTrade? transfer=stage==4?new(1031732,2002905,3,3,0,1,true,false):null;
            var good=new R.MineObservation(k,stage,s.Actor,true,true,false,s.Scenes,answer,stage==0?alt:null,
                stage is 3 or 255?null:0,end?null:false,hit,transfer,end?true:null,end?true:null);
            var op=Op();
            trace=good;
            using(var svc=Open()){
                QuestOutcome Visit()=>svc.MineProofVisit(op,k,stage,v,answer,true);
                No(svc.MineProofVisit(op,k,stage,v,answer));
                if(hit!=null)Receipts(op,k,stage,s.Actor,Visit,hit.Enemy is {} e ? [hit,e] : [hit]);
                if(transfer!=null)Receipts(op,k,stage,s.Actor,Visit,[transfer],item:2002905,amount:3);
                Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
                var result=svc.MineProofVisit(op,k,stage,v,answer,true);
                Check(result.Accepted && (end?result.Cleared && result.Reward?.Gil==1407:result.Entry?.Seq==route[i+1].Stage),
                    $"route {serial}/{i}/{stage} {result.Reason} next {result.Entry?.Seq}");
                if(end)paid++;
                if(stage==4)trades++;
                if(stage==3)sites++;
            }
            using(var svc=Open()){
                Check(svc.MineProofVisit(op,k,stage,v,answer,true).Accepted,"retry");
                No(svc.MineProofVisit(Op(),k,stage,v,answer,true));
                if(hit!=null && i<5){
                    trace=good with {Site=hit with {BeforeAH=i-2,AfterAH=i-1,AfterCH=i-1}};
                    No(svc.MineProofVisit(Op(),k,stage,v,answer,true));
                }
                Check(svc.GetInventorySnapshot(Op()).Gil==balance+(end?1407:0),"gil");
            }
        }
    }
    Check(sites==3 && trades==1,"mine");
}

void Run69308(){
    var paths=JsonSerializer.Deserialize<R.Fang69308RoutePath[]>(File.ReadAllText("fang69308route.json"))!;
    int serial=0;
    void SingleRun(R.Fang69308RoutePath path,int pick,int answer,int[] order,int missing){
        var sites=path.Steps.Where(x=>x.Stage==2).ToArray();
        var a=path.Steps.Take(2).Concat(order.Select(i=>sites[i])).Concat(path.Steps.Skip(8)).ToArray();
        var k=new R.RouteKey("offline","10",path.Id,++serial);
        R.RouteLedger? host=null;
        R.Fang69308RouteObservation? trace=null;
        R Open(){
            var svc=new R(jobs,Path.GetFullPath($"fang69308route-{serial}.json"));
            svc.AttachItems(items,starter);
            svc.AttachQuests(book);
            svc.AttachRouteLedger((o,c,q)=>host);
            svc.AttachFang69308Route((x,s)=>trace);
            Attach(svc);
            return svc;
        }
        long balance;
        using(var svc=Open()){
            svc.CreateCharacter(Op(),"GLA");
            svc.BeforeContactChain(Op(),path.Prior.Where(x=>x!=missing).ToArray(),path.Level);
            balance=svc.GetInventorySnapshot(Op()).Gil;
        }
        for(int i=0;i<a.Length;i++){
            var s=a[i];
            int stage=s.Stage;
            bool obj=stage is 2 or 4,end=stage==255,guard=!end && (s.Has || stage==2);
            int count=a.Take(i).Count(x=>x.Stage==stage);
            bool extra=s.Group==null;
            var g=s.Group;
            var kills=g?.Enemies;
            if(kills!=null && order[0]%2!=0)kills=kills.Reverse().ToArray();
            host=new(k,stage,null,null,null);
            int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
            if(s.Menu!=0)answer/=s.Menu;
            var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.LastOrDefault(-1),s.Bound,s.Made,s.Movies),
                path.Steps[0].Has?0:null,true,true,true,false);
            var good=new R.Fang69308RouteObservation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
                guard?count:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,
                obj?true:null,obj?s.Actor.Level:null,obj?true:null,
                g!=null?true:null,g?.Bit,g?.Field,g?.Limit,kills,kills?.Length>0?true:null,extra?true:null,
                stage==2?s.Actor.Slot+(order[1]%2):null,stage==2?2003001:stage==3?2003002:null,stage==2?2003002:null,
                stage==2?"DL/EH":stage==3?"BH":null,stage==3?true:null,stage==2?true:null,stage==2?true:null,
                stage==2?count+1:null,stage==4?true:null);
            var op=Op();
            trace=good;
            using(var svc=Open()){
                QuestOutcome Visit()=>svc.Fang69308RouteVisit(op,k,stage,v,menu,choice,true);
                No(svc.Fang69308RouteVisit(op,k,stage,v,menu,choice));
                if(stage==2)Receipts(op,k,stage,s.Actor,Visit,[good,..kills!]);
                // Synthetic draw fixture. The static callback does not establish a debit quantity.
                if(stage==3)Receipts(op,k,stage,s.Actor,Visit,[good],item:2003002,amount:7,held:7);
                Check(svc.GetInventorySnapshot(Op()).Gil==balance,"early");
                var ok=svc.Fang69308RouteVisit(op,k,stage,v,menu,choice,true);
                Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==a[i+1].Stage),
                    $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
                if(end)paid++;
            }
            using(var svc=Open()){
                Check(svc.Fang69308RouteVisit(op,k,stage,v,menu,choice,true).Accepted,"retry");
                No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice,true));
                if(obj && !end && a[i+1].Stage==stage){
                    trace=good with {Counter=count+1,AfterAH=count+2};
                    No(svc.Fang69308RouteVisit(Op(),k,stage,v,menu,choice,true));
                }
                var inv=svc.GetInventorySnapshot(Op());
                Check(inv.Gil==balance+(end?path.Gil:0),"gil");
                foreach(int item in path.Fixed){
                    var slots=inv.Slots.Where(a=>a.ItemId==item);
                    Check(slots.All(a=>!a.Hq) && slots.Sum(a=>a.Quantity)==(end?1:0),"fixed");
                }
                for(int j=0;j<path.Options.Length;j++){
                    var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                    Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
                }
            }
        }
    }
    SingleRun(paths.Single(),1,0,[0,1,4],0);
}

void Run69544(){
    var paths=JsonSerializer.Deserialize<R.Storm69544Path[]>(File.ReadAllText("storm69544.json"))!;
    int serial=0;
    void Replay(R.Storm69544Path path,int pick,int answer,int[] order){
        var k=new R.RouteKey("offline","10",path.Id,++serial);
        R.RouteLedger? host=null;
        R.Storm69544Observation? trace=null;
        R Open(){
            var svc=new R(jobs,Path.GetFullPath($"storm69544-{serial}.json"));
            svc.AttachItems(items,starter);
            svc.AttachQuests(book);
            svc.AttachRouteLedger((o,c,q)=>host);
            svc.AttachStorm69544((x,s)=>trace);
            Attach(svc);
            return svc;
        }
        long balance;
        using(var svc=Open()){
            svc.CreateCharacter(Op(),"GLA");
            svc.BeforeContactChain(Op(),path.Prior,path.Level);
            balance=svc.GetInventorySnapshot(Op()).Gil;
        }
        for(int i=0;i<path.Steps.Length;i++){
            var s=path.Steps[i];
            int stage=s.Stage;
            bool end=stage==255,guard=!end && s.Has;

            host=new(k,stage,null,null,null);
            int? menu=s.Menu==0?null:1+answer%s.Menu,choice=end?pick:null;
            if(s.Menu!=0)answer/=s.Menu;
            var v=new R.SceneVisit(k,s.Actor,new(s.Scenes.Last(),s.Bound,s.Made,s.Movies),
                path.Steps[0].Has?0:null,true,true,true,false);
            R.Storm69544Combat? combat=stage==3?new(true,true,order.Select((x,j)=>
                new R.Storm69544Kill(8537813+x,12661,7+x,j,j+1,true,true,true)).ToArray()):null;
            R.Storm69544Pickup? pickup=stage==4?new(2003056,"BH",1,true):null;
            R.Storm69544Receipt? trade=end?new(k,serial,s.Actor,2003056,1,
                new(serial,R.Storm69544Phase.BeforeOffer,2003056,"BH",1),
                new(serial,R.Storm69544Phase.AfterCommit,2003056,"BH",0),1,true,false):null;
            var good=new R.Storm69544Observation(k,stage,s.Actor,true,true,false,true,s.Scenes,s.Movies,
                guard?0:null,s.Gate?true:null,guard?false:null,menu,choice,end?true:null,end?true:null,combat,pickup,trade,stage is 1 or 2 or 4?true:null);
            var op=Op();
            trace=good;
            using(var svc=Open()){
                QuestOutcome Visit()=>svc.Storm69544Visit(op,k,stage,v,menu,choice,true);
                No(svc.Storm69544Visit(op,k,stage,v,menu,choice));
                if(combat!=null)Receipts(op,k,stage,s.Actor,Visit,[combat,..combat.Results]);
                if(pickup!=null)Receipts(op,k,stage,s.Actor,Visit,[pickup]);
                if(trade!=null)Receipts(op,k,stage,s.Actor,Visit,[trade,trade.Before!,trade.After!],trade.Transaction,2003056,1);
                var before=svc.GetInventorySnapshot(Op());
                Check(before.Gil==balance && !before.Slots.Any(a=>path.Options.Any(o=>o.Id==a.ItemId)),"early");
                var ok=svc.Storm69544Visit(op,k,stage,v,menu,choice,true);
                Check(ok.Accepted && (end?ok.Cleared && ok.Reward?.Gil==path.Gil:ok.Entry?.Seq==path.Steps[i+1].Stage),
                    $"route {path.Id}/{stage}/{i} {ok.Reason} next {ok.Entry?.Seq}");
                if(end)paid++;
            }
            using(var svc=Open()){
                Check(svc.Storm69544Visit(op,k,stage,v,menu,choice,true).Accepted,"retry");
                No(svc.Storm69544Visit(Op(),k,stage,v,menu,choice,true));
                var inv=svc.GetInventorySnapshot(Op());
                Check(inv.Gil==balance+(end?path.Gil:0),"gil");
                for(int j=0;j<path.Options.Length;j++){
                    var slots=inv.Slots.Where(a=>a.ItemId==path.Options[j].Id);
                    Check(slots.All(a=>a.Hq==path.Options[j].Hq) && slots.Sum(a=>a.Quantity)==(end && j==pick?path.Options[j].Count:0),"choice");
                }
            }
        }
    }
    Replay(paths.Single(),2,0,[2,0,1]);
}

Run69212();
Check(guarded==4 && paid==1,"mine visits");
Run69308();
Check(guarded==8 && paid==2,"fang visits");
Run69544();
Check(guarded==11 && paid==3,"storm visits");
Check(stale==24 && missingLedger==11 && missingTrace==11 && wrong==11 && wrongBranch==1,"denial coverage");
Console.WriteLine(JsonSerializer.Serialize(new{checks,denied,guarded,paid,stale,wrong,missingLedger,missingTrace,wrongBranch,routes=3}));
