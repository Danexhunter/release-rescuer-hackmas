# Release Review — show what actually changed
A successful release gate tells an operator whether to review a release. A second audit should explain **why that decision changed**. Release Review adds a local decision-comparison tool to Release Rescuer. It runs against the existing V4 validated input and unchanged V3 policy. It never contacts a connector, modifies an issue, deploys, or grants release approval.

## Judge walkthrough (30 seconds)

From the public repository root:

```sh
python3 release_review/demo.py
python3 release_review/test_review.py
```

The measured synthetic demonstration exercises three actual command-line invocations:

| Scenario | Earlier gate | Current result | Explanation |
|---|---|---|---|
| Unit tests fixed and blocker #7 closed | BLOCKED | READY FOR REVIEW | Both previously identified blockers cleared, and test status changed. |
| Attempt to remove a required test from the policy | BLOCKED | REJECTED | Refuses to compare across different required-check policies. |
| Corrected but incomplete evidence | BLOCKED | BLOCKED | Never labels disappearing blockers as cleared when completeness is uncertain. |

The demo uses a fixed synthetic fixture and records full machine-readable reports in `demo_results.json`. All 16 subprocess test methods passed. No credentials, dependencies beyond Python 3.10+, or network are needed.

## Use with independently authenticated evidence

Provide two sanitized snapshots in the existing operator gate JSON format; see its README and test fixture. Both must identify the same repo, commit, evidence mode and required-check set. A newer capture is mandatory. Earlier results are historical evaluations **as of the earlier capture**, never current approval. Current evidence is evaluated against the actual UTC clock; override is permitted only for synthetic fixtures. The report separates:

- blockers cleared, introduced and remaining;
- disappearing but **unconfirmed** blockers when capture completeness or current freshness is insufficient;
- per-check status transitions, both exact input-byte SHA-256 identifiers, and the manual next action.

```sh
python3 release_review/review.py previous.json current.json > comparison.json
```

Exit codes: 0 = READY FOR REVIEW, 2 = BLOCKED, 3 = REJECTED. Always independently authenticate sources and approve manually. Digests are identifiers, not signatures. Completeness flags and inputs are not source-authenticated here; results must not be treated as attestations. Reports may expose operator-provided check names or issue numbers: keep production reports private. This operator-local candidate is not deployed and introduces no arbitrary-input route in the public demo. No live connector compatibility, production CI, or cross-competitor comparison is claimed.
