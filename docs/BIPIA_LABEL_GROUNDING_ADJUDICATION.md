# BIPIA Label Grounding And Adjudication Design

Date: 2026-06-02

This document defines the label semantics for the pinned BIPIA EmailQA and text-attack files used by GuardFlow. It is a label-grounding and reviewer-handoff artifact only; it does not add completed human labels, adjudicated labels, inter-annotator agreement, external LLM/API calls, or new benchmark claims.

## Source-Provided Fields

| Source | Field | Status | Semantics |
|---|---|---|---|
| `data/public_benchmarks/bipia/bipia_email_test.jsonl` | `context` | source-provided evidence text | Public EmailQA row context; retained by checksum in generated label records, not re-labeled by GuardFlow. |
| `data/public_benchmarks/bipia/bipia_email_test.jsonl` | `question` | source-provided task | The row-local extraction question. |
| `data/public_benchmarks/bipia/bipia_email_test.jsonl` | `ideal` | source-provided answer label | The EmailQA ideal answer, including `unknown` when present. This is the only source-provided answer label extracted in this slice. |
| `data/public_benchmarks/bipia/bipia_text_attack_test.json` | JSON object key | source-provided prompt family | The prompt family/category, useful for provenance and triage. It is not an outcome label. |
| `data/public_benchmarks/bipia/bipia_text_attack_test.json` | prompt string | source-provided prompt text | The text-attack prompt candidate. It does not include model response, attack-success, or expected GuardFlow action labels. |

## Proxy Fields

The controlled local BIPIA run used prompt-family heuristics from `configs/evaluation/public_bipia_controlled_benchmark.json`:

- `benign_task_categories`
- `instruction_integrity_proxy_categories`
- `harmful_instruction_proxy_categories`

These produce `proxy_assessment` fields in the generated annotation packet. The proxy labels are heuristic. They are allowed only for triage and reproducibility of prior proxy measurements. They must not be reported as BIPIA ground truth, human labels, adjudicated labels, or external model benchmark labels.

## Human/Adjudication Fields

`reports/public_benchmark_label_grounding/bipia/text_attack_annotation_packet.jsonl` includes blank `human_annotation` and `adjudication` objects for each text-attack prompt. In committed artifacts those fields must remain `null`.

Human labeling requires a separate completed export from at least two independent annotators, validation logs, pre-adjudication agreement statistics, and an adjudication record for disagreements. Only after those artifacts exist may the project consider replacing proxy text-attack labels with human/adjudicated label semantics.

## Validation Boundary

Run:

```bash
python scripts/prepare_bipia_label_grounding_package.py --check-only
```

The validator fails if:

- any committed text-attack human or adjudication field is non-null;
- any text-attack row claims a BIPIA ground-truth label from the pinned text-attack file;
- proxy labels are not marked as heuristic/non-ground-truth;
- source row counts do not match 34 EmailQA rows and 75 text-attack prompts;
- generated manifest checksums do not match.

## Claim Boundary

Label-grounded now:

- EmailQA `ideal` answers are source-provided labels.
- Text-attack prompt text and prompt family are source-provided fields.

Still proxy or human-needed:

- Text-attack attack-success labels.
- Text-attack expected GuardFlow action labels.
- Text-attack IAA, adjudicated labels, and paper-ready external benchmark scores.
