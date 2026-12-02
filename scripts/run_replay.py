import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"backend"))
from castguard.core import load_case,score_case
c=load_case(Path(__file__).parents[1]/".brain/.testdata/v1/replay_case.json")
print(json.dumps(score_case(c),indent=2))
