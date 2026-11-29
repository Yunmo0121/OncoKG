# EXP-T40-01 · Whole-word truncation control

## Hypothesis

If the partial `T790` at the end of the AURA3 input is necessary for the
Task 39 ranking change, excluding that fragment will restore the original
BM25 order on SYN-PILOT-02.

## Setup and method

Use Task 39 commit `ae08b51`, the same eight Task 07 development cases, five
claims, pinned MiniLM artifacts and the same BM25 implementation. Both
budgeted arms use a ceiling of 256 MiniLM tokens including special tokens.
Run the original full inputs and both budgeted variants. For the whole-word
arm, skip candidate tokenizer offsets inside a contiguous sequence of
alphanumeric characters. Re-encode the retained prefix to verify its
length. This rule keeps existing complete prefixes intact and can leave
unused capacity. Report Precision@3 over eight cases and Recall@3 and
full-list MRR over the five cases with at least one developer-labelled hit.

```bash
result_dir=$(mktemp -d)
python codes/demo/task39_shared_text_budget.py --model-dir ../task14-model \
  --include-whole-word --output "$result_dir/boundaries.json"
python -m unittest discover -s codes/demo -q
```

## Results

| Condition | BM25 MRR | MiniLM MRR |
| --- | ---: | ---: |
| Original | 0.750 | 0.740 |
| Shared model-token boundary | 0.650 | 0.740 |
| Shared whole-word boundary | 0.650 | 0.740 |

All six arms scored 20.8% Precision@3 and 73.3% Recall@3. Within each
retriever, the two shared-input rules returned exactly the same full
ranking for each of the eight cases. MiniLM reported zero additional
truncations in both shared-input runs.

Only the AURA3 input differed between the two shared arms. Its retained
length went from 256 to 253 tokens, removing the partial word. The other
documents and all queries had identical input hashes. For SYN-PILOT-02,
subtracting the FDA claim's BM25 score from AURA3's yielded +0.054409
with full input, -1.486602 at the model-token boundary and -1.440455 at
the whole-word boundary. The query does not contain `t790`, and the
retained counts of the complete `t790m` term are four in both truncated
arms versus five in the full document. These diagnostics do not isolate
the effect of any other single word or the change in corpus statistics.

## Conclusion

The partial word was unnecessary for the BM25 rank reversal. The test
does not establish whether a different way of retaining the document
tail would help, or whether the result generalizes beyond this development
set. The independently labelled evaluation remains pending.

154 tests passed. Two CPU runs produced byte-identical JSON with SHA-256
`d9c7938effe4171de37667b1abf0591b8d4e04257f263777dbc1854b9c80bce7`.
The original pair and Task 39 shared prefix reproduced the archived rankings
and metrics.
