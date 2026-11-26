# Task 13 · Freeze reference labels and score ranked evidence

The final reference is prepared after a human completes the Task 12 worksheet.
Retain the original Task 11 packet and both original reviewer files. The
`freeze` command checks that the reviewer and status columns correspond to
those inputs. Both original reviewers must each cover all expected pairs with
a valid label, reason and source locator. Supply distinct reviewer IDs
(pseudonyms are permitted) and identify both submission versions. Every final
row also needs a label, reason and source locator. Use `UNRESOLVED` with a reason and locator when adjudication cannot
settle a row. Keep the frozen reference separate from system inputs.

```bash
python codes/demo/task13_evaluation.py freeze \
  --packet-dir docs/results/task11-review-packet \
  --reviewer-a /path/to/reviewer-a.csv \
  --reviewer-b /path/to/reviewer-b.csv \
  --reviewer-a-id reviewer-01 --reviewer-a-version v1 \
  --reviewer-b-id reviewer-02 --reviewer-b-version v1 \
  --adjudication /path/to/completed-adjudication.csv \
  --output docs/results/task13-frozen-reference.json
```

Use a Task 11 packet exported by the current code. If an older packet lacks
`cases.json`, regenerate it from the same case and evidence snapshots. Verify
that the original case CSV, source CSV and annotation inventory are identical
before reusing any prior reviews. The frozen v2 JSON records reviewer IDs,
submission versions, input hashes, agreement and final annotations. Retain
the submitted CSVs separately. Software checks their completeness and lineage,
while human review coordination establishes independence and interpretation of
source locators. Use a new output path for any amendments.

## Score a ranking file

Each system returns one row for every case. A row contains a `case_id` and
an ordered `claim_ids` list; use `[]` to report no results. Include `system_id`
and `reference_sha256` (SHA-256 of the frozen reference file bytes). Exporters
also emit the evidence snapshot digests and case fingerprints. Share the
packet's `cases.json`, evidence corpus and reference digest with a system runner.

```json
{
  "system_id": "example-baseline-v1",
  "reference_sha256": "<digest of the frozen reference bytes>",
  "oncokg_dataset_sha256": {"<snapshot ID>": "<evidence SHA-256>"},
  "case_input_sha256": "<canonical case-set digest>",
  "case_sha256_by_id": {"<case ID>": "<canonical case digest>"},
  "cases": [
    {"case_id": "<case ID>", "claim_ids": ["<first claim ID>", "<second claim ID>"]}
  ]
}
```

The case digest covers every declared case field, including the case ID.
JSON formatting, object key order and case-list order do not affect the
canonical case-set digest. List order inside a case is preserved. The digest
of the original Task 11 JSON fixture records file provenance separately.
Generate metadata from the actual ranking inputs using Task 14 or Task 15.
These fingerprints detect accidental mismatches and do not attest to how an
untrusted third-party prediction was generated.

```bash
python codes/demo/task13_evaluation.py score \
  --reference docs/results/task13-frozen-reference.json \
  --predictions /path/to/ranked-claims.json \
  --k 3 \
  --output docs/results/task13-example-score.json
```

- A relevant result is a Claim ID labelled `CONTEXT_MATCHED` by adjudication.
- Precision@k divides hits by the requested k and macro-averages over scored
  cases. Short lists use the same denominator as full lists.
- Recall@k and reciprocal rank are macro-averaged over scored cases with at
  least one relevant claim. Reciprocal rank uses the entire supplied list.
- Any case with an `UNRESOLVED` reference row is excluded for every system and
  listed explicitly. The output records the resulting coverage.
- Use the same frozen reference and k across systems. The output records
  file hashes and case-level metrics. These metrics concern evidence retrieval
  on the benchmark corpus.
