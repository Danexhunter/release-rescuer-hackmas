"""Reproduce a judge's release-review journey without accounts or network."""
import json
from test_review import pair, run

def main():
    previous,current=pair()
    fixed_code,fixed=run(previous,current)
    weakened=json.loads(json.dumps(current))
    weakened["required_checks"].remove("unit-tests")
    weakened_code,rejected=run(previous,weakened)
    incomplete=json.loads(json.dumps(current))
    incomplete["complete"]=False
    incomplete_code,blocked=run(previous,incomplete)
    assert (fixed_code,weakened_code,incomplete_code)==(0,3,2)
    print(json.dumps(dict(scope="synthetic fixed-time local review; source authenticity not verified",
                         repaired=fixed,policy_drift=rejected,incomplete=blocked),indent=2,sort_keys=True))
if __name__=="__main__":
    main()
