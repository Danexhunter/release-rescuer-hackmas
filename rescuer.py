"""Read-only release review. Offline fixtures are never labeled as live."""
from datetime import datetime, timezone, timedelta
import argparse, html, json
from pathlib import Path
import re
from urllib.parse import urlparse

SHA = re.compile(r"^[0-9a-f]{40}$")
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

def timestamp(value):
    dt = datetime.fromisoformat(value.replace('Z','+00:00'))
    if dt.tzinfo is None: raise ValueError("Timezone required")
    return dt.astimezone(timezone.utc)

def analyze(snapshot, now=None):
    now = now or datetime.now(timezone.utc)
    repo, sha = snapshot["repo"], snapshot["head"]
    if not REPO.fullmatch(repo) or not SHA.fullmatch(sha):
        raise ValueError("Invalid repository or commit")
    mode = snapshot.get("mode")
    if mode not in {"fixture","connector"}: raise ValueError("Unknown evidence type")
    required = snapshot["required_checks"]
    if not required or len(set(required)) != len(required) or any(not isinstance(x,str) or not x for x in required):
        raise ValueError("Explicit unique checks needed")
    link = f"https://github.com/{repo}/commit/{sha}/checks"
    age = now - timestamp(snapshot["captured_at"])
    blockers = []
    evidence = []
    if age < timedelta(seconds=-30) or age > timedelta(minutes=15):
        blockers.append({"reason":"Evidence is stale or future-dated","action":"Refresh the connector snapshot","link":link})
    if snapshot.get("complete") is not True:
        blockers.append({"reason":"Evidence incomplete","action":"Fetch all required pages and checks","link":link})
    for name in required:
        valid = [c for c in snapshot["checks"] if c.get("name")==name and c.get("head_sha")==sha]
        valid.sort(key=lambda x: timestamp(x["observed_at"]),reverse=True)
        c = valid[0] if valid else None
        # If same timestamp with conflicting conclusions, fail closed.
        conflict = c and any(timestamp(x["observed_at"])==timestamp(c["observed_at"]) and (x.get("status"),x.get("conclusion"))!=(c.get("status"),c.get("conclusion")) for x in valid)
        check_time = timestamp(c["observed_at"]) if c else None
        good = c and not conflict and check_time <= now+timedelta(seconds=30) and c.get("status")=="completed" and c.get("conclusion")=="success"
        evidence.append({"check":name,"status":"passed" if good else "missing" if not c else "unverified","link":link})
        if not good: blockers.append({"reason":f"Required check: {name}","action":f"Run or repair {name} on current commit","link":link})
    for issue in snapshot["issues"]:
        if issue.get("state")=="open" and "release-blocker" in issue.get("labels",[]):
            number=issue.get("number")
            if not isinstance(number,int) or number<1: raise ValueError("Invalid issue number")
            blockers.append({"reason":f"Open release blocker #{number}","action":f"Resolve issue #{number}","link":f"https://github.com/{repo}/issues/{number}"})
    return {"repo":repo,"head":sha,"mode":mode,"captured_at":snapshot["captured_at"],"status":"BLOCKED" if blockers else "READY FOR REVIEW","next_action":blockers[0]["action"] if blockers else "Review the evidence and approve release manually", "blockers":blockers,"evidence":evidence}

def render(report):
    e=lambda s:html.escape(str(s),quote=True)
    items=lambda rows: ''.join(f'<li><a href="{e(x["link"])}">{e(x.get("reason",x.get("check")))}</a><span>{e(x.get("action",x.get("status")))}</span></li>' for x in rows) or '<li>No blockers recorded.</li>'
    banner = "SIMULATED FIXTURE — not a live connector read" if report["mode"]=="fixture" else report.get("demo_note","Connector-supplied snapshot — see source evidence")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Release Rescuer</title>
<style>body{{background:#10231f;color:#fff6e1;font:18px system-ui;margin:0;padding:28px}}main{{max-width:950px;margin:auto}}header{{border:3px dashed #d4b684;border-radius:16px;padding:20px;background:#264f42}}h1{{margin:0 0 .5rem;font-size:clamp(32px,6vw,64px)}}small{{display:block;overflow-wrap:anywhere}}.flag{{font-weight:bold;color:#d5f0a5}}article{{background:#e9e3d1;color:#16271f;padding:20px;margin:18px 0;border-radius:16px}}li{{margin:14px 0}}li span{{display:block;font-size:14px}}a{{color:#155e43}}body.sweater{{background:repeating-linear-gradient(45deg,#bb1730 0 18px,#1e763a 18px 36px,#f8dd8c 36px 40px)}}button{{border-radius:10px;border:0;padding:12px 18px;font:inherit;color:#132820;background:#f1cd76}}</style>
<main><header><p>RELEASE RESCUER · YOUR READ-ONLY RELEASE AGENT</p><h1>{e(report["status"])}</h1><p class="flag">{e(banner)}</p><small>{e(report["repo"])} · {e(report["head"])} · captured {e(report["captured_at"])}</small></header><article><h2>One next action</h2><p>{e(report["next_action"])}</p></article>
<article><h2>Blockers</h2><ul>{items(report["blockers"])}</ul></article><article><h2>Required-check evidence</h2><ul>{items(report["evidence"])}</ul></article><button onclick="document.body.classList.toggle('sweater')">Toggle outrageous holiday sweater</button></main></html>"""

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("snapshot",type=Path);p.add_argument("--html",type=Path);p.add_argument("--fixture-now",help="For fixture replay only")
    a=p.parse_args();data=json.loads(a.snapshot.read_text())
    if a.fixture_now and data.get("mode")!="fixture":p.error("Cannot override live clock")
    now=timestamp(a.fixture_now) if a.fixture_now else None
    report=analyze(data,now)
    if a.html:a.html.write_text(render(report))
    print(json.dumps(report,indent=2))
