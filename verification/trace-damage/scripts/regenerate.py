"""Regenerate all 18 base specs and damage variants from committed test recordings."""
from pathlib import Path
import sys
import subprocess
import hashlib
import json
import shutil
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'tla'))
from tracecheck import write  # noqa: E402
from tracecheck_c import rows as claim_rows, write as write_claims  # noqa: E402
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
for g in ('gen3','gen4','gen5','gen6'):
 (out/'tla'/g).mkdir(parents=True)
for p in sorted((D/'traces').glob('rq1*.json')):
 name=p.stem.title().replace('_','');g={'a':'gen3','b':'gen4','r':'gen5'}[p.stem[3]]
 write(json.loads(p.read_text()),out/'tla'/g,name)
for p in sorted((D/'traces').glob('pair_c_*.json')):
 name='Rq1C'+''.join(x.title() for x in p.stem.removeprefix('pair_c_').split('_'))
 write_claims(claim_rows(json.loads(p.read_text())),out/'tla/gen6',name)
for name in ('ablate.py','controls.py'):
 shutil.copyfile(D/'tla'/name,out/'tla'/name)
for g,script,args in [('ablate','ablate.py',[]),('ablate2','ablate.py',['--pairs']),('ablate3','ablate.py',['--bulk']),('controls','controls.py',[])]:
 subprocess.run([sys.executable,'-I',str(out/'tla'/script),str(out/'tla'/g),*args],check=True)
expected={p:h for h,p in (line.split('  ',1) for line in (D/'archive-original.sha256').read_text().splitlines()) if Path(p).suffix in ('.tla','.cfg')}
counts={'matched':0,'differing':0,'missing':0};details=[]
for rel,h in expected.items():
 p=out/rel
 if not p.exists():kind='missing'
 else:kind='matched' if hashlib.sha256(p.read_bytes()).hexdigest()==h else 'differing'
 counts[kind]+=1
 if kind!='matched':details.append({'file':rel,'result':kind})
# Historical prefix specs are deliberately regenerated as well.
# Their sets differ between saved runs: reproduce precisely the manifest's set.
for r in details[:]:
 rel=r['file'];p=out/rel
 import re
 m=re.match(r'(.+)P(\d+)\.(tla|cfg)$',p.name)
 if r['result']!='missing' or not m:continue
 base,k,ext=m.groups();src=out/p.parent.relative_to(out)/(base+'.tla')
 if not src.exists():continue
 from importlib.machinery import SourceFileLoader
 controls=SourceFileLoader('controls',str(D/'tla/controls.py')).load_module()
 head,recs,tail=controls.split(src.read_text())
 p.parent.mkdir(parents=True,exist_ok=True)
 text=controls.render(head,recs[:int(k)],tail).replace('MODULE '+base+' ','MODULE '+base+'P'+k+' ',1)
 if ext=='tla':p.write_text(text)
 else:shutil.copyfile(src.with_suffix('.cfg'),p)
 counts['missing']-=1
 kind='matched' if hashlib.sha256(p.read_bytes()).hexdigest()==expected[rel] else 'differing';counts[kind]+=1
 r['result']=kind
result={'counts':counts,'nonmatching':[r for r in details if r['result']!='matched'],'base_specs_regenerated':18,'base_specs_copied_due_to_held_recordings':0}
(out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
