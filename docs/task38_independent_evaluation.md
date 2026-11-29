# Task 38 · Independent retrieval evaluation protocol v1

Status is prepared for review. The labels, adjudication and formal results
are pending. The unit of analysis is the synthetic case. The 60 annotations
are 12 cases crossed with the same five evidence claims.

## Hypothesis and comparisons

The primary contrast is two-hop context ranking versus two-hop path ranking.
They share the graph candidates, hop budget and lexical tie-break. The
hypothesis is that context prioritization improves macro Recall@3 on resolved
cases with relevant claims. Report paired differences and the number of
improved, tied and worsened cases. An aggregate difference of zero or below
fails the directional hypothesis. Inspect every case losing a relevant claim
from the top three, including cases where the incoming claim matches the
variant but addresses another population. Report the count even when zero.
Use adjudicated labels and locators to explain cases. Avoid recoding labels to
fit a ranking.

Report BM25, MiniLM, RRF (constant 60) and the Task 15 path/context rankings
at two and four hops as secondary comparisons. Four versus two hops may
alter the candidate pool. Keep the evidence snapshot and claim IDs fixed
across arms. If reports are compared, use one deterministic renderer with
three evidence slots. Keep report retention separate from retrieval relevance.

## Inputs and review workflow

- Packet manifest SHA-256
  `eb26576d26adc0cbddbea4574ea57f380b288bc9c83ee0274864977f2aefaf6b`.
- Canonical case-set SHA-256
  `14f84178b3b0bfd1e2794596f68d5579b80c2fdf589be2af2f7697d0eb3478dc`.
- Evidence digests and fixture hash are in the packet manifest. The package
  reproduces the old Task 11 case, source and blank annotation CSVs byte for
  byte, with the addition of manifest-bound machine-readable cases.
- Give both reviewers separate copies of the same blank packet. Keep system
  outputs, development labels and the other submission out of their review.
  Store reviewer IDs, submission versions and original files separately.
  Require a label, reason and locator for all 60 pairs per reviewer.
- Run Task 12 to compare the original submissions and create the adjudication
  worksheet. Record agreement before adjudication and leave genuinely
  unsettled rows `UNRESOLVED`, with reason and locator. Use Task 13 to freeze,
  then attach the frozen reference digest when exporting rankings. Record the
  exact code revision and local change digest if applicable, model and data
  digests, dependencies, platform and runtime before formal ranking.
- Keep this case set out of implementation and threshold tuning. Log any
  protocol or input changes as a new version before inspecting outcomes.
  Apply the existing Task 13 snapshot and case fingerprint checks.

## Scoring

Only `CONTEXT_MATCHED` is relevant. Macro Precision@3 uses hits divided by
three for each scored case, including cases with zero relevant claims and
short or empty rankings. Macro Recall@3 and full-list MRR average over cases
with at least one relevant claim. Exclude an entire case if any pair is
`UNRESOLVED`, uniformly for every arm. Show denominators, label counts,
unresolved exclusions, per-case results, and counts of retrieved
`NEEDS_INFORMATION` and `NOT_EVALUATED` claims separately. The small case
set calls for descriptive results and case-level interpretation.

## EXP-T38-01 · MiniLM input budget audit

### Hypothesis

The current MiniLM encoder loses part of at least one evidence document at
256 tokens. This can affect comparisons with full-input BM25.

### Change vs. baseline

Measure the existing serialized evidence and query inputs with the same
tokenizer, disabling truncation and padding for counting. No ranks or
reference labels are needed.

### Setup and reproduce

Use the local curated snapshots and the pinned Task 14 model tokenizer.
No random steps, GPU, graph service or LLM API are required. From the repo
root, with the Task 14 environment active and a fresh export directory:

```bash
python codes/demo/task11_review_pack.py --output-dir /tmp/oncokg-task38-packet
PYTHONPATH=codes/demo python - <<'PY'
import json
from pathlib import Path
from tokenizers import Tokenizer
from condition_retrieval import load_sources
from task07_retrieval_pilot import case_query_fields, claim_text_fields
from task14_dense_retrieval import MODEL_SHA256, sha256_file

path = Path("../task14-model/tokenizer.json")
assert sha256_file(path) == MODEL_SHA256["tokenizer.json"]
tokenizer = Tokenizer.from_file(str(path))
tokenizer.no_padding()
tokenizer.no_truncation()
base, extension, _ = load_sources()
cases = json.loads(Path("/tmp/oncokg-task38-packet/cases.json").read_text())["cases"]
queries = {case["case_id"]: case_query_fields(case) for case in cases}
for records in (claim_text_fields(base, extension), queries):
    for record_id, fields in records.items():
        print(record_id, len(tokenizer.encode(json.dumps(fields, ensure_ascii=False)).ids))
PY
```

### Results and observation

With special tokens included, AURA3 uses 286 tokens and Pao 2005 uses
258. The other three claims use 190, 201 and 223. All 12 queries fit
within 256 tokens (171–212). The packet and blank labels verified
successfully, and the local regression suite passed 149 tests.

### Conclusion and next

Task 15's stock dense arm has a different document input budget from stock
BM25. Report stock scores with this limitation. Before making a
text-budget-controlled comparison, implement and test a shared text input:
serialize once, use pinned tokenizer offsets to keep the longest source
prefix fitting 256 tokens with special tokens, and supply precisely that
same prefix to BM25 and MiniLM without reserialization. Apply the same
rule to queries and verify zero truncation on re-encoding. Record the
original and retained lengths per ID. Treat the shared-prefix run as a
separate sensitivity analysis. Leave chunked dense retrieval for a separate
design, since it introduces a document aggregation choice.

The shared-prefix implementation and development-only replay are recorded in
[EXP-T39-01](task39_shared_text_budget.md).
