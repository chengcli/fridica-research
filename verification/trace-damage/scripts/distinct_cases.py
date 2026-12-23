"""Count saved controls by normalized spec, config and expected action sequence.
Usage: python3 distinct_cases.py ARCHIVE_ROOT OUTPUT_DIRECTORY
No model checking is run. Requires the original archive's controls files.
"""
from pathlib import Path
import json
import sys
import hashlib
import collections
import csv
sys.dont_write_bytecode = True
D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D/'tla'))
from ablate_summary import verdict  # noqa: E402
S, E = map(Path, sys.argv[1:])
E.mkdir(parents=True, exist_ok=True)
scripts = json.loads((S/'tla/controls/SCRIPTS.json').read_text())
basev = {k:v['none'] for k,v in json.loads((D/'rq1/ablation.json').read_text()).items()}
rows=[]; groups=collections.defaultdict(list); oldgroups=collections.defaultdict(list)
cats=['reject_match','reject_differ','accept_differ','accept_match']
normalizations=0
for line in (S/'tla/controls/INDEX').read_text().splitlines():
 n,model,gen,b,kind,tag,acts=line.split()
 def norm(s): return s.replace(n,'NORMALIZED_MODULE').replace(b,'NORMALIZED_RECORDING')
 t=norm((S/'tla/controls'/f'{n}.tla').read_text()); c=norm((S/'tla/controls'/f'{n}.cfg').read_text())
 reference=[norm(a) for a in scripts[b]]
 normalizations += reference != scripts[b]
 old=hashlib.sha256((t+'\0'+c).encode()).hexdigest()
 h=hashlib.sha256((t+'\0'+c+'\0'+json.dumps(reference,separators=(',',':'))).encode()).hexdigest()
 v=verdict(S/'tla/controls'/f'{n}.out'); assert v=='acc' or v.startswith('rej@')
 seq=acts.split(',')==scripts[b]; cat=('accept' if v=='acc' else 'reject')+('_match' if seq else '_differ')
 pos='not_applicable'
 if basev[b]=='acc' and v!='acc' and kind!='prefix':
  at=int(v.split('@')[1]);p=int(tag.split('/')[1]);pos='at' if at==p else 'later' if at>p else 'earlier'
 r=dict(id=n,group=h,base=b,pair='C' if b.startswith('Rq1C') else 'race' if b.startswith('Rq1R') else b[3],kind=kind,tag=tag,tlc=v,sequence_equal=seq,category=cat,position=pos)
 rows.append(r);groups[h].append(r);oldgroups[old].append(r)
def counts(rs):return dict(total=len(rs),**{k:sum(r['category']==k for r in rs) for k in cats})
def grouped(rs):
 gs=collections.defaultdict(list)
 for r in rs:gs[r['group']].append(r)
 result=counts([v[0] for v in gs.values()]); result['damage_types']={}
 for kind in ['relabel','corrupt','swap','drop','prefix','more than one damage type']:
  selected=[v[0] for v in gs.values() if (next(iter({r['kind'] for r in v})) if len({r['kind'] for r in v})==1 else 'more than one damage type')==kind]
  result['damage_types'][kind]=counts(selected)
 positions=collections.Counter()
 for v in gs.values():
  eligible={r['position'] for r in v if r['position']!='not_applicable'}
  assert len(eligible)<=1, v
  positions.update(eligible)
 result['positions']={k:positions[k] for k in ['at','later','earlier']}
 return result
conflicts={h:v for h,v in groups.items() if len({(r['tlc'],r['sequence_equal']) for r in v})!=1}
within={h:v for h,v in groups.items() if max(collections.Counter(r['base'] for r in v).values())>1}
basegroups=collections.defaultdict(list)
for gen in ['gen3','gen4','gen5','gen6']:
 for p in sorted((D/'tla'/gen).glob('*.tla')):
  b=p.stem;content=p.read_text().replace(b,'NORMALIZED_MODULE')+'\0'+p.with_suffix('.cfg').read_text().replace(b,'NORMALIZED_MODULE')
  basegroups[hashlib.sha256(content.encode()).hexdigest()].append(b)
summary=dict(rule='normalized spec + config + expected action sequence',generated=counts(rows),distinct=grouped(rows),per_pair={p:dict(generated=counts([r for r in rows if r['pair']==p]),distinct=grouped([r for r in rows if r['pair']==p])) for p in ['A','B','race','C']},conflicts=conflicts,cross_pair_groups={h:[r['id'] for r in v] for h,v in groups.items() if len({r['pair'] for r in v})>1},within_recording_duplicate_groups=len(within),within_recording_damage_types=dict(collections.Counter('+'.join(sorted({r['kind'] for r in v})) for v in within.values())),accepted_groups={h:[r['id'] for r in v] for h,v in groups.items() if v[0]['category']=='accept_match'},undamaged_groups=[dict(recordings=sorted(v),expected_sequences_match=len({tuple(scripts[b]) for b in v})==1) for v in basegroups.values()],expected_sequence_normalizations=normalizations,without_expected_sequence=len(oldgroups))
assert len(rows)==len({r['id'] for r in rows})==sum(map(len,groups.values()))==2800
assert list(summary['generated'].values())==[2800,1654,1042,98,6]
assert len(oldgroups)==1535 and len(basegroups)==9
assert not conflicts
assert next(r for r in rows if r['id']=='Rq1AMutantK62')['group'] != next(r for r in rows if r['id']=='Rq1AOriginalK115')['group']
(E/'distinct-cases.json').write_text(json.dumps(summary,indent=2)+'\n')
with (E/'case-to-group.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
print(json.dumps({k:summary[k] for k in ['generated','distinct','within_recording_duplicate_groups','within_recording_damage_types','without_expected_sequence']},indent=2))
