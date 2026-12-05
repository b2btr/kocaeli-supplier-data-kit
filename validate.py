"""Reproduce an entirely synthetic capability snapshot. No network or packages."""
import argparse,csv,hashlib,json,re
from collections import Counter
from datetime import date
from pathlib import Path
HEADER='record_id,synthetic_site_id,process_code,material_family,min_batch_pcs,max_batch_pcs,observed_on,evidence_state,evidence_ref,record_origin'.split(',')
PROCESSES={'cnc_turning','sheet_bending','assembly'}
MATERIALS={'aluminium_alloy','carbon_steel','mixed_components'}
EVIDENCE={'self_reported','document_reviewed','unknown'}
def validate(path, cut):
    ids=set(); rows=[]; dates=set()
    with path.open(encoding='utf-8',newline='') as f:
        data=csv.DictReader(f)
        if data.fieldnames!=HEADER: raise ValueError('Unexpected CSV header')
        for i,r in enumerate(data,2):
            def require(test, message):
                if not test: raise ValueError(f'line {i}: {message}')
            require(None not in r and all(v is not None for v in r.values()),'wrong column count')
            key=r['record_id']; site=r['synthetic_site_id']; process=r['process_code']; material=r['material_family']
            require(re.fullmatch(r'SIM-C[0-9]{3}',key) and key not in ids,'invalid or duplicate observation ID')
            ids.add(key)
            require(re.fullmatch(r'SIM-S[0-9]{2}',site),'invalid synthetic site ID')
            require(process in PROCESSES and material in MATERIALS,'invalid vocabulary')
            qty=[]
            for field in ('min_batch_pcs','max_batch_pcs'):
                token=r[field]
                require(not token or (re.fullmatch(r'[0-9]+',token) and int(token)>0),f'invalid quantity: {field}')
                qty.append(int(token) if token else None)
            require(qty[0] is None or qty[1] is None or qty[0]<=qty[1],'minimum exceeds maximum')
            raw=r['observed_on']
            require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',raw),'date must be yyyy-mm-dd')
            try: stamp=date.fromisoformat(raw)
            except ValueError: require(False,'impossible date')
            require(r['evidence_state'] in EVIDENCE,'unknown evidence state')
            if r['evidence_state']=='document_reviewed':
                require(re.fullmatch(r'SIM-E[0-9]{2}',r['evidence_ref']),'evidence reference required')
            else:
                require(not r['evidence_ref'],'reference must be blank for this evidence state')
            require(r['record_origin']=='synthetic','unexpected record origin')
            group=(site,process,material); dated=(group,stamp)
            require(dated not in dates,'ambiguous observation on the same day')
            dates.add(dated)
            rows.append((group,stamp,key,qty,r['evidence_state']))
    eligible=[r for r in rows if r[1]<=cut]; latest={}
    for r in eligible:
        if r[0] not in latest or r[1]>latest[r[0]][1]: latest[r[0]]=r
    scope=list(latest.values())
    return {'as_of':cut.isoformat(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'raw_rows':len(rows),'eligible_rows':len(eligible),'distinct_eligible_sites':len({r[0][0] for r in eligible}),
            'snapshot_records':sorted(r[2] for r in scope),'complete_batch_bounds':sum(None not in r[3] for r in scope),
            'evidence_state_counts':dict(sorted(Counter(r[4] for r in scope).items()))}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv_file',type=Path);p.add_argument('--as-of',type=date.fromisoformat,default=date(2026,12,1))
    a=p.parse_args(); print(json.dumps(validate(a.csv_file,a.as_of),indent=2))
