using System.Text.Json;
using Reimagined.Runs;
using E=Reimagined.Runs.ReturnListener.Observation;
var a=new RunService.RouteKey("offline","10",68508,1);
var b=a with {Quest=68721};
int accepted=0,denied=0;
foreach(var e in new E[]{
    new(a,4,11,1024065,621,7074874,0,"a",true,false),
    new(a,4,10,5020000,737,7081922,null,"b",true,false),
    new(b,2,4,1026845,829,7739239,0,"c",true,false),
    new(b,2,5,1026804,621,7722044,0,"d",true,false),
    new(b,2,3,5020000,418,9940107,null,"e",true,false),
    new(b,3,6,5020000,351,7775332,null,"f",true,false)}){
    if(ReturnListener.Eligible(e,_=>throw new Exception()) || !ReturnListener.Eligible(e,_=>e,true))throw new Exception();
    accepted++;
    void Reject(E z,bool stale=false){
        if(ReturnListener.Eligible(z,_=>stale?e:z,true))throw new Exception(z.ToString());
        denied++;
    }
    Reject(e with {Key=e.Key with {Attempt=2}},true);
    Reject(e with {Active=false});Reject(e with {Cancelled=true});Reject(e with {Stage=e.Stage+1});
    Reject(e with {Slot=-1});Reject(e with {Row=0});Reject(e with {Target=1024066});
    Reject(e with {EventId=""});Reject(e with {AL=e.AL==null?0:null});
    if(e.AL!=null){
        for(int i=1;i<=255;i++)Reject(e with {AL=i});
        Reject(e with {AL=-1});Reject(e with {Territory=e.Key==a?737:418});
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{accepted,denied}));
