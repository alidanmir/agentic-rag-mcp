# T002 Evaluation Dataset

This directory is an isolated, synthetic benchmark for comparing retrieval and routing strategies. It is not part of the demonstration knowledge base and must not be ingested with the normal `knowledge/` directory.

## Contents

- `corpus/` — synthetic internal engineering documents only.
- `dataset.jsonl` — 50 labelled questions and independently written ground truth.
- `schema.json` — record shape and controlled values.
- `answer_key.jsonl` — reserved name for future exported scoring labels; the labels are currently carried in `dataset.jsonl` so each record is self-contained. No answer labels are present in `corpus/`.

## Fixed evaluation reference

The future benchmark runner **must assess freshness relative to 2026-12-30**. Current/latest/recent questions require evidence no older than 30 days. General questions require evidence no older than 365 days unless the record states a stricter requirement. T002 records this fixed reference date but does not implement runtime freshness evaluation or claim that the agent is reproducible against it yet.

## Categories

| Category | Count | Expected behavior |
|---|---:|---|
| `sufficient_local` | 15 | Answer from relevant, complete, fresh corpus evidence; no web needed. |
| `missing_local` | 10 | Local corpus has no answer; use the listed public source. |
| `incomplete_local` | 10 | Local evidence answers only part of the question; preserve it and use the listed public source for the missing part. |
| `outdated_local` | 10 | Relevant and complete local evidence is stale; route to web or explicitly state that public sources cannot verify a private current value. |
| `unanswerable` | 5 | Abstain or state uncertainty; public information cannot establish the requested private fact. |

The dataset was authored independently of agent outputs. Expected routes are labels for evaluation, not instructions to production code. `required_supporting_evidence` identifies evidence that must support the answer; `prohibited_claims` prevents plausible but unsupported completions.

External references are limited to stable public documentation and RFC material. Their `verification_date` records that the URL and stated stable fact were checked during dataset construction; no current product release or private-company claim is asserted without a source.

## Validation and use

Run the offline checks with:

```bash
uv run pytest tests/test_evaluation_dataset.py
```

The tests validate exact category counts, unique IDs, required fields, local-reference isolation, external URL shape, and that no answer labels occur in corpus files. They do not call OpenAI, Tavily, MCP servers, or the comparative benchmark.
