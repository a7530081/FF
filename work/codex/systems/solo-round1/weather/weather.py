class Forecast:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.current={}

    def update(self,zone,period,row,roll):
        if not self.enabled or zone<=0 or type(period) is not int or type(roll) is not int or not 0<=roll<100:
            raise ValueError("invalid forecast")
        prev=self.current.get(zone)
        if prev and period<prev[0]:raise ValueError("expired period")
        if prev and period==prev[0]:return prev[1]
        rates=[row[f"Rate[{i}]"] for i in range(8)]
        if min(rates)<0 or sum(rates)!=100:raise ValueError("invalid rates")
        total=0
        for i,weight in enumerate(rates):
            total+=weight
            if roll<total:
                weather=row[f"Weather[{i}]"]
                if not weather:raise ValueError("empty weather")
                self.current[zone]=(period,weather)
                return weather

    def from_clock(self,zone,unix_seconds,front,table):
        """Reuse the project's pure forecast functions; start no timers or front services."""
        if not self.enabled or type(unix_seconds) is not int or unix_seconds<0:
            raise ValueError("invalid clock")
        period=front.period_start(unix_seconds)
        previous=self.current.get(zone)
        if previous and period<previous[0]:
            raise ValueError("expired period")
        if previous and period==previous[0]:
            return previous[1]
        weather=front.weather_for(zone,unix_seconds,tbl=table)
        if weather is None:
            raise ValueError("territory has no weather rate")
        self.current[zone]=(period,weather[0])
        return weather[0]
