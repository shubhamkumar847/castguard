from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json,os
from pathlib import Path
from .core import load_case,score_case
CASES={}
path=Path(os.environ.get("CASTGUARD_CASES_PATH",".brain/.testdata/v1/replay_case.json"))
case=load_case(path); CASES[case["case_id"]]=case
class Handler(BaseHTTPRequestHandler):
 def send_json(self,status,payload):
  data=json.dumps(payload).encode(); self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
 def do_GET(self):
  if self.path=="/api/v1/health": return self.send_json(200,{"status":"ok","mode":"synthetic_replay_only","model_training":"NOT_AUTHORIZED","live_ingestion":"NOT_AUTHORIZED"})
  if self.path=="/api/v1/cases": return self.send_json(200,{"cases":sorted(CASES)})
  return self.send_json(404,{"error":"NOT_FOUND"})
 def do_POST(self):
  if self.path!="/api/v1/reliability/score": return self.send_json(404,{"error":"NOT_FOUND"})
  try:
   n=int(self.headers.get("Content-Length","0")); body=json.loads(self.rfile.read(n) or b"{}")
   if set(body)-{"case_id","expected_feature_schema_version"} or not body.get("case_id"): return self.send_json(400,{"error":"TRUSTED_CASE_ID_REQUIRED"})
   if body["case_id"] not in CASES: return self.send_json(404,{"error":"UNKNOWN_CASE_ID"})
   return self.send_json(200,score_case(CASES[body["case_id"]]))
  except Exception as e: return self.send_json(400,{"error":"SAFE_REQUEST_FAILURE","detail":str(e)})
 def log_message(self,*args): pass
def main():
 port=int(os.environ.get("CASTGUARD_PORT","8000")); print(f"CASTGUARD synthetic replay API on http://127.0.0.1:{port}",flush=True); ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
if __name__=="__main__": main()
