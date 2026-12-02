import json
from pathlib import Path
x=json.loads((Path(__file__).parents[1]/".brain/.testdata/v1/replay_case.json").read_text())
assert x["verification"]["value"] is None and x["verification"]["available_after_issue_time"] is True
print("PASS: replay fixture contains no verification value at issue time")
