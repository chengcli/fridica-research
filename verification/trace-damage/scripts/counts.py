"""Compute reported control counts solely from saved summaries."""
from pathlib import Path
import json
s=json.loads((Path(__file__).resolve().parents[1]/'rq1/controls.json').read_text())
counts={}
for kind in ('relabel','corrupt','swap','drop','prefix'):
 total=accepted=0
 for base,r in s['per_run'].items():
  x=r[kind];total+=x['total'];accepted+=x['total']-x['detected'] if r['full_check']=='acc' else x['now_accepted']
 counts[kind]={'total':total,'accepted':accepted,'rejected':total-accepted}
accepted=[]
for group in ('undetected','masking'):
 for base,kinds in s[group].items():
  for tag in kinds['corrupt']:accepted.append({'trace':base,'damage':tag,'group':group})
print(json.dumps({'by_kind':counts,'rejected_excluding_prefix':sum(v['rejected'] for k,v in counts.items() if k!='prefix'),'rejected_including_prefix':sum(v['rejected'] for v in counts.values()),'layered_accepted':sum(v['acc'] for v in s['layered'].values()),'six_corrupt_accepted':accepted},indent=2))
