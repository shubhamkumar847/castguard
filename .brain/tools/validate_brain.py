#!/usr/bin/env python3
from pathlib import Path
import json, sys
BRAIN=Path(__file__).resolve().parents[1]
PACKAGE=BRAIN.parent
errors=[]
def need(rel, root=BRAIN):
    if not (root/rel).exists(): errors.append(f"missing: {rel}")
for rel in ['PROJECT.brain.json','README.md','OPERATING_SYSTEM.md','model/MODEL_SPECIFICATION.md','docs/18_EVALUATION_PROTOCOL.md','docs/19_DEMO_SCRIPT.md','.testdata/v1/replay_case.json']:
    need(rel)
for rel in ['deliverables/CASTGUARD_Paradigm_Shift_2026_FINAL.pptx','deliverables/CASTGUARD_Paradigm_Shift_2026_FINAL.pdf']:
    need(rel, PACKAGE)
try:
    m=json.loads((BRAIN/'PROJECT.brain.json').read_text())
    for key in ['project','team','invariants','open_decisions','model_readiness']:
        if key not in m: errors.append(f"manifest missing key: {key}")
except Exception as e:
    errors.append(f"manifest invalid: {e}")
for p in sorted((BRAIN/'.work/contracts/v1').glob('*.json')):
    try:
        x=json.loads(p.read_text())
        if x.get('type')!='object' or not x.get('properties'):
            errors.append(f"weak schema: {p.relative_to(BRAIN)}")
    except Exception as e:
        errors.append(f"invalid schema {p}: {e}")
try:
    case=json.loads((BRAIN/'.testdata/v1/replay_case.json').read_text())
    if case.get('fixture_type')!='SYNTHETIC_REPLAY_ONLY': errors.append('fixture is not labelled synthetic')
    if case.get('verification',{}).get('value') is not None: errors.append('fixture verification must remain absent at t0')
except Exception as e:
    errors.append(f"fixture invalid: {e}")
if errors:
    print('FAIL'); print('\n'.join(errors)); sys.exit(1)
print('PASS: CASTGUARD brain structure, schemas, fixture, and final assets are present.')
