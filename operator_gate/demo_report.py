"""Run a fixed synthetic three-step recovery journey using actual local CLIs."""
import json, sys
from pathlib import Path
from test_gate import fixture, compare, run, encode, NOW
HERE=Path(__file__).resolve().parent
x=fixture()
rows=[]
for phase,issues in (
    ("Malformed issue feed",{}),
    ("Corrected feed reveals open blocker",[{"number":7,"state":"open","labels":["release-blocker"]}]),
    ("Corrected feed confirms blocker closed",[{"number":7,"state":"closed","labels":["release-blocker"]}]),
):
    x["issues"]=issues
    raw=encode(x)
    legacy=compare(x)
    code,r=run(raw)
    rows.append({"phase":phase,"input":x.copy(),"v3":legacy,"v4_exit":code,"v4_report":r})
result={"title":"Reject, recover, review", "scope":"Synthetic local operator candidate; no connector authentication or deployment",
        "fixture_clock":NOW,"steps":rows}
print(json.dumps(result,indent=2))
