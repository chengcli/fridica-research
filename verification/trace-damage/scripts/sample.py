"""Sequential TLC sample; compare verdict and states, not log bytes."""
from pathlib import Path
import sys
import subprocess
import json
import re
import time
import shutil
import hashlib
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'tla'))
from ablate_summary import verdict  # noqa: E402
out=Path(sys.argv[1]).resolve();jar=Path(sys.argv[2]).resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=='936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88'
results=[]
for row in json.loads((D/'rq1/sample-expectations.json').read_text()):
 g,n,m=row['directory'],row['name'],row['model'];work=out/'sample'/g/n;work.mkdir(parents=True,exist_ok=False)
 for ext in ('.tla','.cfg'):shutil.copyfile(out/'tla'/g/(n+ext),work/(n+ext))
 shutil.copyfile(D/('coordination' if m=='WatchWake' else 'tla')/(m+'.tla'),work/(m+'.tla'))
 log=work/(n+'.out');start=time.monotonic()
 with log.open('w') as f:
  p=subprocess.run(['java',f'-Djava.io.tmpdir={work}','-XX:+UseParallelGC','-Xmx512m','-cp',str(jar),'tlc2.TLC','-workers','1','-fp','0','-seed','1','-metadir',str(work/'states'),n],cwd=work,stdout=f,stderr=subprocess.STDOUT,timeout=120)
 elapsed=time.monotonic()-start
 t=log.read_text()
 v=verdict(log)
 match=re.search(r'([\d,]+) states generated, ([\d,]+) distinct states found',t)
 states=[int(x.replace(',','')) for x in match.groups()] if match else None
 result=dict(row,actual_verdict=v,actual_states=states,seconds=round(elapsed,3),returncode=p.returncode,matched=v==row['verdict'] and states==row['states']);results.append(result)
 print(n,v,states,result['matched'],result['seconds'],flush=True)
(out/'sample-results.json').write_text(json.dumps(results,indent=2)+'\n')
print('matched',sum(r['matched'] for r in results),'of',len(results),'seconds',round(sum(r['seconds'] for r in results),3))
if not all(r['matched'] for r in results):sys.exit(1)
