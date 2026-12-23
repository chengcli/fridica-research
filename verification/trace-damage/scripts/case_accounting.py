"""Match the layered and TLC outcomes by case ID using the saved archive.

Usage: python3 case_accounting.py ARCHIVE_ROOT SUMMARY.json [CASES.csv]
The actual schedule gate is whole-action-list equality, not separate invented
length/content checks. 'Inconclusive' must not be relabelled 'TLC rejected'.
"""
from pathlib import Path
import sys
import json
import csv
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'tla'))
from ablate_summary import verdict  # noqa: E402
root=Path(sys.argv[1])/'tla/controls'
schedules=json.loads((root/'SCRIPTS.json').read_text())
rows=[];seen=set()
for line in (root/'INDEX').read_text().splitlines():
    name,model,gen,base,kind,tag,actions=line.split()
    assert name not in seen, name
    seen.add(name)
    v=verdict(root/(name+'.out'))
    assert v=='acc' or v.startswith('rej@'), (name,v)
    schedule=actions.split(',')==schedules[base]
    layered=('acc' if v=='acc' else 'rej') if schedule else 'inconclusive'
    rows.append(dict(case_id=name,trace=base,damage=kind,tag=tag,tlc=v,
                     schedule_equal=schedule,layered=layered))
acc={r['case_id'] for r in rows if r['tlc']=='acc'}
rej={r['case_id'] for r in rows if r['tlc'].startswith('rej@')}
layer_acc={r['case_id'] for r in rows if r['layered']=='acc'}
layer_rej={r['case_id'] for r in rows if r['layered']=='rej'}
inc={r['case_id'] for r in rows if r['layered']=='inconclusive'}
assert acc.isdisjoint(rej) and acc|rej==seen
assert layer_acc<=acc and not (rej & layer_acc)
extra=[r for r in rows if r['case_id'] in acc and r['case_id'] not in layer_acc]
assert {r['case_id'] for r in extra}==acc & inc
extra_table={}
for kind in ('relabel','corrupt','swap','drop','prefix'):
    rs=[r for r in extra if r['damage']==kind]
    # Evaluate each check independently for overlap/only counts, before considering order.
    schedule_caught={r['case_id'] for r in rs if not r['schedule_equal']}
    tlc_caught={r['case_id'] for r in rs if r['tlc'].startswith('rej@')}
    extra_table[kind]=dict(cases=len(rs),schedule_caught=len(schedule_caught),
        schedule_only=len(schedule_caught-tlc_caught),tlc_caught=len(tlc_caught),
        tlc_only=len(tlc_caught-schedule_caught),both=len(schedule_caught&tlc_caught))
exceptions=sorted(rej-layer_rej)
result=dict(cases=len(seen),tlc_accepted=len(acc),tlc_rejected=len(rej),
    tlc_rejected_prefix=sum(r['damage']=='prefix' and r['case_id'] in rej for r in rows),
    tlc_rejected_nonprefix=sum(r['damage']!='prefix' and r['case_id'] in rej for r in rows),
    layered_accepted=len(layer_acc),layered_rejected=len(layer_rej),
    layered_inconclusive=len(inc),layered_not_accepted=len(layer_rej|inc),
    layered_accepted_subset_tlc_accepted=layer_acc<=acc,
    every_tlc_rejection_is_layered_rejection=rej<=layer_rej,
    every_tlc_rejection_is_layered_not_accepted=not bool(rej&layer_acc),
    tlc_rejected_but_layered_inconclusive=len(exceptions),
    first_literal_rejection_exception=exceptions[0] if exceptions else None,
    checks_in_order=['schedule equality','TLC (if schedule matches)'],
    all_cases_by_check={'schedule_caught':len(inc),'schedule_only':len(inc-rej),
        'tlc_caught':len(rej),'tlc_only':len(rej-inc),'both':len(inc&rej)},
    additional_nonaccepted_cases=len(extra),additional_by_check=extra_table,
    six_accepted_ids=sorted(layer_acc),additional_98_ids=sorted(r['case_id'] for r in extra))
result['four_groups'] = {
    'tlc_rejects_sequence_matches': len(rej-inc),
    'tlc_rejects_sequence_differs': len(rej&inc),
    'tlc_accepts_sequence_differs': len(acc&inc),
    'both_accept': len(layer_acc)}
result['execution_note'] = 'TLC ran on every recording; action-sequence equality was applied when results were summarized. Every sequence mismatch is inconclusive, including TLC rejections.'
Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
if len(sys.argv)>3:
    with Path(sys.argv[3]).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(json.dumps({k:v for k,v in result.items() if not k.endswith('_ids')},indent=2))
