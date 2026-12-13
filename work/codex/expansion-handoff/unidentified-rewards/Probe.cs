using R=Reimagined.Runs.RewardSlotReview;
using System.Text.Json;
int checks=0,matched=0,denied=0;
void Check(bool ok){checks++;if(!ok)throw new Exception("check "+checks);}
Check(R.Review(69502,true)==null);
foreach(var id in new[]{68612,68838,69601}){
    Check(R.Review(id)==null);
    for(int i=0;i<(id==69601?4:1);i++){
        bool optional=id==69601;
        var v=new R.Evidence(id,"op",id==69601?21:id==68612?11:23,optional?i:null,
            id==69601?0:id==68612?2000:1026,true,false,true,true,id==68612?183:null,id==68612?true:null,
            optional?[new(new[]{31904,31900,31902,31907}[i],3,true)]:[]);
        Check(!R.Consistent(id,"op",v));Check(R.Consistent(id,"op",v,true));matched++;
        void Reject(R.Evidence? x){Check(!R.Consistent(id,"op",x,true));denied++;}
        Reject(null);Reject(v with {Choice=4});Reject(v with {Operation="old"});Reject(v with {Complete=null});
        Reject(v with {Cancelled=true});Reject(v with {Isolated=null});Reject(v with {NoOtherChanges=false});
        Reject(v with {Gil=1});Reject(v with {Scene=0});Reject(v with {Emote=0});Reject(v with {Learned=false});
        Reject(v with {Added=[..v.Added,new(0,optional?2:1,false)]});
        if(optional){
            Reject(v with {Added=[]});Reject(v with {Added=[v.Added[0] with {High=false}]});
            Reject(v with {Choice=(i+1)%4});Reject(v with {Added=[v.Added[0] with {Count=2}]});
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,matched,denied}));
