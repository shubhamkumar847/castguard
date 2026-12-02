"""CASTGUARD synthetic replay core. No training and no live ingestion."""
import json
from pathlib import Path
ALLOWED_STATES={"TRUST","CAUTION","ABSTAIN"}
def load_case(path):
    case=json.loads(Path(path).read_text())
    if case.get("fixture_type") not in {"SYNTHETIC_REPLAY_ONLY","REAL_REPLAY"}: raise ValueError("fixture_type must be labelled")
    if case.get("verification",{}).get("value") is not None: raise ValueError("verification labels cannot enter t0 scoring")
    required=["case_id","issue_time","valid_time","variable","location","features","forecast"]
    missing=[x for x in required if x not in case]
    if missing: raise ValueError(f"missing case fields: {missing}")
    return case
def score_case(case):
    f=case["features"]
    if not f.get("source_complete",False): state,p,reasons="ABSTAIN",None,["INPUT_INCOMPLETE"]
    elif float(f.get("ood_score",1.0))>=0.8: state,p,reasons="ABSTAIN",None,["OUT_OF_SUPPORTED_SCOPE"]
    elif float(f.get("ensemble_spread",0))>=1.5 or float(f.get("model_disagreement",0))>=2.0: state,p,reasons="CAUTION",0.65,["ELEVATED_DISAGREEMENT"]
    else: state,p,reasons="TRUST",0.20,["NO_ELEVATED_SIGNAL"]
    out={"prediction_id":f"replay:{case['case_id']}","case_id":case["case_id"],"issue_time":case["issue_time"],"valid_time":case["valid_time"],"variable":case["variable"],"location":case["location"],"state":state,"p_bust":p,"abstained":state=="ABSTAIN","advisory_only":True,"evidence":[{"type":"synthetic_replay_feature","fixture_type":case["fixture_type"],"features":f}],"provenance":[{"source":"synthetic_fixture","case_id":case["case_id"],"model":"deterministic_safety_demo","model_status":"NOT_A_TRAINED_MODEL"}],"reason_codes":reasons}
    assert out["abstained"]==(out["p_bust"] is None) and out["state"] in ALLOWED_STATES
    return out
