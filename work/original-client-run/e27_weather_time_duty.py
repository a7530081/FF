# E27 lane c5-sys-weather-time: the weather byte of a duty instance's InitZone (916 @0x10) from the instance territory's own WeatherRate.
#
# Default OFF: OF_E27_WEATHER_DUTY=1 enables it; otherwise duty_weather() returns the caller's fallback unchanged (today: self.a.weather or 1).
# One rule set: this module only READS weather_front's table (data/original-client/weather/weather-rates.json, built from the TC sheets) and
# never computes weather on its own; the field / town weather, the 1400 s period and WeatherChange 233 stay in weather_front.py / bridge_front.py.
#
# Evidence (work/e27/lanes/c5-sys-weather-time/STATUS.md):
#   MEASURED (sheet)   ContentFinderCondition source column 1 = TerritoryType; TerritoryType source column 12 = WeatherRate; e.g. CFC 11 -> 1042 ->
#                      WeatherRate 27 = Weather 15 小雪 100; CFC 79 -> 377 -> WeatherRate 46 = Weather 35 極光 100
#                      (data/original-client/e27-sys-weather-time/duty-weather.json, 793 of 1000 CFC rows have a single 100% entry).
#   MEASURED (doc)     InitZone 916 u8 weather @0x10; flag 0x200 forced weather (docs/original-client-travel-packets.md table, row 916).
#   INFERRED           that retail sends this single weather at instance zone-in. Only single-entry rates are used: the result is then the same
#                      for any clock value, so no period / timer question arises inside the instance.
#   OPEN               multi-entry instance rates (fallback kept), the 0x200 forced-weather flag (not set here), scripted mid-fight changes.
import os

import weather_front as wf

SWITCH = 'OF_E27_WEATHER_DUTY'


def on():
    return os.environ.get(SWITCH, '0') == '1'


def resolve(territory, tbl=None):
    """(weather id, TC name, label) when the territory's WeatherRate has exactly one entry, else (None, None, reason)."""
    try:
        t = (tbl or wf.table()).get('territories', {}).get(str(int(territory)))
    except (OSError, ValueError, KeyError) as e:
        return None, None, 'weather table unavailable %r' % (e,)
    if not t or not t.get('entries'):
        return None, None, 'territory %s has no WeatherRate in the table' % territory
    if len(t['entries']) != 1:
        return None, None, 'territory %s WeatherRate %s has %d entries (multi-entry instance weather OPEN)' % (territory, t['weatherRate'], len(t['entries']))
    wid, _cum, name = t['entries'][0]
    return int(wid), name, 'WeatherRate %s single entry %s %s' % (t['weatherRate'], wid, name)


def duty_weather(territory, fallback, log=None, tbl=None):
    """The InitZone weather for a duty instance. Switch off, or no single-entry rate -> fallback (current behaviour)."""
    if not on():
        return fallback
    wid, _name, why = resolve(territory, tbl)
    if log is not None:
        log('E27 WEATHER duty InitZone territory %s weather %s (%s)' % (territory, wid if wid is not None else fallback,
                                                                       why if wid is not None else 'fallback: ' + why))
    return fallback if wid is None else wid
