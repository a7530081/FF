"""Derive a Phantom Job action palette from authoritative job progress while in the linked zone."""
def palette(catalog, *, enabled=False, zone, cfc, job_row, rank, unlocked):
    if not enabled or (zone,cfc)!=(catalog['zone'],catalog['cfc']) or job_row not in unlocked:
        return None
    job=next((j for j in catalog['jobs'] if j['row']==job_row),None)
    if not job or not isinstance(rank,int) or isinstance(rank,bool) or rank<1:
        return None
    if job['maximum']<=0 or rank>job['maximum']:
        return None
    return tuple(a['id'] for a in job['actions'] if a['rank']<=rank)
