# EXP-T39-01 · Shared input budget for BM25 and MiniLM

## Hypothesis

Sharing MiniLM's text budget may change the BM25 ranking compared with its
full-text baseline. Measure top-three membership and ordering on the fixed
Task 07 development cases before using the comparison in an independent run.

## Change vs. baseline

Run the stock BM25 and MiniLM pair and a shared-prefix pair. Keep the case
inputs, claim inventory, JSON serialization, scoring and tie breaking fixed.
For the shared pair, use the pinned tokenizer's source offsets and reserve
space for model special tokens. Pass the same original string prefix to both
rankers. Re-encode each prefix to verify its length and reject any additional
truncation by the stock MiniLM encoder. The methods retain their own
tokenization and scoring.

## Setup and reproduce

Base commit `091a1b6` plus the Task 39 changes. Python 3.12.14 on Linux
x86_64, CPU inference, dependencies pinned in `requirements-dense.txt`.
Use the curated snapshots and pinned model described in
[Task 14](task14_dense_retrieval.md). The runner records their digests,
package versions, ranks and per-input token counts. It takes only the eight
Task 07 development cases and requires no Neo4j or LLM service.

```bash
python -m pip install -r requirements-dense.txt
result_dir=$(mktemp -d)
python codes/demo/task39_shared_text_budget.py \
  --model-dir ../task14-model --output "$result_dir/shared-budget.json"
python -m unittest discover -s codes/demo -q
```

## Results

| Input | Retriever | Precision@3 | Recall@3 | Full-list MRR |
| --- | --- | ---: | ---: | ---: |
| Stock | BM25 | 20.8% | 73.3% | 0.750 |
| Stock | MiniLM | 20.8% | 73.3% | 0.740 |
| Shared prefix | BM25 | 20.8% | 73.3% | 0.650 |
| Shared prefix | MiniLM | 20.8% | 73.3% | 0.740 |

Precision covers eight cases. Recall and MRR cover the five cases with at
least one developer-labelled match. Relative to stock, both retrievers
retained their own top-three membership in all eight cases. MiniLM's entire
ranking stayed identical. BM25 swapped AURA3 and the FDA post-TKI claim in
positions one and two in `SYN-PILOT-02` and `SYN-PILOT-03`. In case 02
the relevant AURA3 claim moved from first to second. In case 03 the
relevant Pao claim stayed fourth. The case 02 shift accounts for all of the
mean MRR drop.

## Observation

AURA3 and Pao 2005 were reduced from 286 and 258 tokens to 256. All eight
queries fit the budget as serialized. MiniLM's additional truncations went
from two to zero. The AURA3 cutoff fell inside the string `T790M` in its
scope note, so the shared-prefix policy can create a partial lexical term.
Pao lost only two trailing JSON punctuation characters. These cuts change
BM25's input statistics, and the experiment did not isolate individual words.

Two CPU runs produced identical JSON, SHA-256
`5eb0680c9b031e9efce673f2421e74bad0e67018d29857aa040bcc3b230d014b`.
Stock rankings and metrics matched the Task 14 pilot run. All 152 tests passed.

## Conclusion and next

The hypothesis held for rank order and the top-three membership test showed
no changes. The observed MRR difference is entirely due to one developer-
labelled case. Retain this as a sensitivity check on the planned independent
evaluation. A whole-word or chunking policy would be a separate comparison,
since either would change the text available to the two methods. Formal
metrics still require the independent reference specified in
[Task 38](task38_independent_evaluation.md).
