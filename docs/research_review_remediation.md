# OncoKG research review remediation

Review baseline `836b45b`. This record tracks the findings from the
2026-11-25 static review. The independent score remains pending.

| Finding | Current state | Acceptance evidence or remaining work |
| --- | --- | --- |
| P0-01 · Incomplete review freeze | Implemented | Each original reviewer must cover every pair with a label, reason and source locator. The reference records distinct reviewer IDs, submission versions, hashes and paired agreement. Task 12 still prepares interim worksheets. |
| P0-02 · Developer label dependence | Disclosed, evaluation pending | Task 07/15 scores are development observations. Obtain two blinded label sets and adjudicate before scoring. |
| P1-01 · Snapshot and case fingerprints | Implemented | Task 13 requires a v2 reference, reference file hash, matching evidence digests, canonical case-set digest and per-case digests. Both rank exporters compute the case digests from actual input. |
| P1-02 · Task 25 causal attribution | Isolated engineering comparisons implemented | The selection comparison uses one renderer. The renderer comparison keeps selected IDs and budget fixed. The hand-authored expectations remain synthetic. |
| P1-03 · Clean checkout | Synthetic smoke implemented | A Python 3.12.14 CI job rebuilds and verifies the demo and checks synthetic evaluation and reporting tests. The full suite, Neo4j, and dense inference still need their documented data and runtime. A complete public dependency lock and data distribution plan remain open. |
| P1-04 · Real trial applicability | Pending | Independently verify source spans and mappings for trial, analysis population, criterion and outcome before importing a separately versioned layer. |
| P1-05 · Fixed snapshot | Pending | Keep v0.2 regression checks. Validate a second versioned snapshot before making the evaluators generic. |
| P2-01 · MiniLM versus BM25 budget | Pending | Report per-claim truncation and compare with a common text budget and a documented chunked dense baseline. |
| P2-02 · LLM factual support | Pending | Evaluate factual support against exact source spans. Keep track of unsupported facts and maintain separation from deterministic fields. |
| P2-03 · Internal report coverage | Interpretation documented | Task 21/23 measure retention relative to the pipeline's full output. Independent source-support and abstention assessment remain open. |
| P2-04 · Paired budget interpretation | Interpretation documented | Task 33/34 cross synthetic variants with budgets. Report scenario-level effects and avoid treating budget pairs as independent cases. |

## Reproduction checks

From a clean checkout without local curated data, use Python 3.12.14.

```bash
demo_dir=$(mktemp -d)
python codes/demo/task26_applicability_demo.py build --bundle "$demo_dir/demo.zip"
python codes/demo/task26_applicability_demo.py verify --bundle "$demo_dir/demo.zip"
python -m unittest discover -s codes/demo -p 'test_task13_evaluation.py' -q
python -m unittest discover -s codes/demo -p 'test_task2[5-8]*.py' -q
python -m unittest discover -s codes/demo -p 'test_task3*.py' -q
```

With the existing local fixtures, run `python -m unittest discover -s codes/demo -q`.
The Task 25 ablation command and comparison fields are documented in
[the Task 25 experiment](task25_trial_applicability.md#isolated-comparisons).

## Independent benchmark plan

Before labels are returned, record the case packet hash, evidence snapshot,
ranking configurations, requested k, evidence budget, metrics and exclusion
rules. Keep the development and review sets separate. Two reviewers each
complete the same 60 case–claim pairs without system predictions or each
other's answers. Preserve originals, report agreement and coverage, adjudicate
against source locations, and freeze the reference before running the formal
comparison. Use the same source corpus and k for every ranking arm. For any
report comparison, also hold the renderer and evidence budget fixed.

Report case-level results alongside aggregate retrieval metrics. Include
no-positive cases, unknown inputs and out-of-scope cases. Note the finite
sample and unresolved cases. Keep the frozen set out of tuning and document
any changes as a new evaluation version.

Task 38 bound the protocol to a regenerated reviewer packet and measured
MiniLM input lengths. See the [versioned protocol](task38_independent_evaluation.md)
for the pending annotation workflow and text-budget sensitivity design.
