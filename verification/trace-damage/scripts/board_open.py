"""Check the recorded event-7 board value on original and retired-corrupted A.

Usage: python3 board_open.py FRESH_OUTPUT_DIR TLC_JAR
The concrete board value is established separately in board-open-evidence.json;
it is not guessed from the model. All work is local, one TLC worker sequentially.
"""
from pathlib import Path
import sys
import hashlib
import json
import subprocess
import time
import tempfile
import shutil
import re
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'tla'))
from ablate_summary import verdict  # noqa: E402
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
jar=Path(sys.argv[2]).resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=='936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88'
original=(D/'tla/gen3/Rq1AOriginal.tla').read_text()
assert original.count('retired |-> TRUE')==1
rows=[]
for damage in (False,True):
    name='Rq1AOriginalBoardKnown'+('Damaged' if damage else 'Control')
    body=original.replace('MODULE Rq1AOriginal ','MODULE '+name+' ',1)
    if damage:
        # The source's only TRUE retirement is event 7; other recorded bytes stay unchanged.
        body=body.replace('retired |-> TRUE','retired |-> FALSE',1)
    anchor="             /\\ i' = i + 1"
    assert body.count(anchor)==1
    body=body.replace(anchor,anchor+"\n             /\\ (i' = 7 => boardOpen' = FALSE)")
    spec=out/(name+'.tla');spec.write_text(body)
    cfg=out/(name+'.cfg');shutil.copyfile(D/'tla/gen3/Rq1AOriginal.cfg',cfg)
    log=out/(name+'.out')
    with tempfile.TemporaryDirectory(dir=out,prefix='tlc-') as tmp:
        work=Path(tmp)
        for p in (spec,cfg,D/'coordination/WatchWake.tla'):shutil.copyfile(p,work/p.name)
        start=time.monotonic()
        with log.open('w') as f:
            p=subprocess.run(['java',f'-Djava.io.tmpdir={work}','-XX:+UseParallelGC','-Xmx512m','-cp',str(jar),'tlc2.TLC','-workers','1','-fp','0','-seed','1','-metadir',str(work/'states'),name],cwd=work,stdout=f,stderr=subprocess.STDOUT,timeout=120)
        seconds=round(time.monotonic()-start,3)
    m=re.search(r'([\d,]+) states generated, ([\d,]+) distinct states found',log.read_text())
    rows.append(dict(case=name,damaged=damage,boardOpen_at_7=False,verdict=verdict(log),states=[int(x.replace(',','')) for x in m.groups()] if m else None,returncode=p.returncode,seconds=seconds))
result={'runs':rows,'control_accepted':rows[0]['verdict']=='acc','damaged_rejected':rows[1]['verdict'].startswith('rej@')}
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if not result['control_accepted']:sys.exit('Control rejected: no explanation may be inferred.')
