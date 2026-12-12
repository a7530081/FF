x=mod.Forecast()
reject(lambda:x.update(1,0,r,0));x.enabled=True
for roll in range(100):
    expected=next(r[f"Weather[{i}]"] for i in range(8) if roll<sum(r[f"Rate[{j}]"] for j in range(i+1)))
    assert x.update(1,roll,r,roll)==expected and x.update(1,roll,r,99)==expected
reject(lambda:x.update(1,0,r,2))
import importlib.util,json
from pathlib import Path
base = Path(directory).parents[4]
spec=importlib.util.spec_from_file_location("weather_front",base/"work/original-client-run/weather_front.py")
front=importlib.util.module_from_spec(spec)
spec.loader.exec_module(front)
tbl=json.loads((base/"data/original-client/weather/weather-rates.json").read_bytes())
clocked=mod.Forecast(enabled=True)
for zone in (128,130,132):
    for second in (1399,1400,2799,2800):
        assert clocked.from_clock(zone,second,front,tbl)==front.weather_for(zone,second,tbl)[0]
    reject(lambda:clocked.from_clock(zone,1399,front,tbl))
reject(lambda:clocked.from_clock(9999999,1400,front,tbl))
