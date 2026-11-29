"""Measure shared text budgets on the eight Task 07 development cases."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from pathlib import Path

from benchmark_task07 import sha256_file
from condition_retrieval import load_sources
from task07_retrieval_pilot import (
    PILOT, REFERENCE, case_query_fields, claim_text_fields, read_cases,
    score_ranking, summarize_rankings,
)
from task13_evaluation import write_json
from task14_dense_retrieval import MAX_TOKENS, METHODS, MiniLMEncoder, rank_texts


def fit_prefix(text: str, tokenizer, budget: int, *, whole_word: bool = False) -> tuple[str, dict]:
    original = tokenizer.encode(text)
    if len(original.ids) <= budget:
        prefix, retained = text, original
    else:
        special_count = sum(original.special_tokens_mask)
        if budget <= special_count:
            raise ValueError("Budget must leave room for a source token.")
        source_ends = [end for (_, end), special in zip(
            original.offsets, original.special_tokens_mask, strict=True,
        ) if not special]
        for end in reversed(source_ends[:budget - special_count]):
            if whole_word and 0 < end < len(text) and text[end - 1].isalnum() and text[end].isalnum():
                continue
            prefix = text[:end]
            retained = tokenizer.encode(prefix)
            if len(retained.ids) <= budget:
                break
        else:
            raise ValueError("No source-token prefix fits the requested budget.")
    return prefix, {
        "original_tokens": len(original.ids), "retained_tokens": len(retained.ids),
        "original_chars": len(text), "retained_chars": len(prefix),
        "input_sha256": hashlib.sha256(prefix.encode("utf-8")).hexdigest(),
    }


def prepare_inputs(fields: dict, tokenizer, budget: int, *,
                   whole_word: bool = False) -> tuple[dict, dict, dict]:
    full, shared, audit = {}, {}, {}
    for item_id, values in fields.items():
        full[item_id] = json.dumps(values, ensure_ascii=False)
        shared[item_id], audit[item_id] = fit_prefix(full[item_id], tokenizer, budget, whole_word=whole_word)
    return full, shared, audit


def run(model_dir: Path, *, include_whole_word: bool = False) -> dict:
    from tokenizers import Tokenizer

    encoder = MiniLMEncoder(model_dir)
    tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    tokenizer.no_padding()
    tokenizer.no_truncation()
    base, t790m, hashes = load_sources()
    cases = read_cases()
    queries = {item["case"]["case_id"]: case_query_fields(item["case"]) for item in cases}
    relevant = {item["case"]["case_id"]: set(item["matched_claim_ids"]) for item in cases}
    document_fields = claim_text_fields(base, t790m)
    full_docs, shared_docs, doc_audit = prepare_inputs(document_fields, tokenizer, MAX_TOKENS)
    full_queries, shared_queries, query_audit = prepare_inputs(queries, tokenizer, MAX_TOKENS)
    inputs = [("stock", full_docs, full_queries), ("shared_prefix", shared_docs, shared_queries)]
    audit = {"claims": doc_audit, "queries": query_audit}
    if include_whole_word:
        _, word_docs, word_doc_audit = prepare_inputs(document_fields, tokenizer, MAX_TOKENS, whole_word=True)
        _, word_queries, word_query_audit = prepare_inputs(queries, tokenizer, MAX_TOKENS, whole_word=True)
        inputs.append(("shared_whole_word", word_docs, word_queries))
        audit["whole_word"] = {"claims": word_doc_audit, "queries": word_query_audit}
    arms = {}
    for variant, documents, queries in inputs:
        arms[variant] = {}
        for method in METHODS:
            rows = rank_texts(documents, queries, method, encoder)
            dense = method == "dense_minilm"
            if variant != "stock" and dense and encoder.metadata["truncated_inputs"]:
                raise ValueError("Shared text was truncated again by the dense encoder.")
            arms[variant][method] = {
                "rankings": rows,
                "metrics": summarize_rankings([
                    score_ranking(row["claim_ids"], relevant[row["case_id"]], 3) for row in rows
                ]),
                "encoder_truncated_inputs": encoder.metadata["truncated_inputs"] if dense else None,
            }
    return {
        "reference_type": REFERENCE, "official_evaluation": False, "k": 3,
        "pilot_sha256": sha256_file(PILOT), "oncokg_dataset_sha256": hashes,
        "python_version": platform.python_version(), "model": dict(encoder.metadata),
        **audit, "arms": arms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--include-whole-word", action="store_true", help="Add the Task 40 word-boundary control.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        write_json(args.output, run(args.model_dir, include_whole_word=args.include_whole_word))
    except (ImportError, KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, f"STOP: {error}\n")


if __name__ == "__main__":
    main()
