# Public Benchmark Family Manifest

- `schema`: `guardflow.public_benchmark_family_manifest.v1`
- `family_id`: `public_indirect_prompt_injection_family`
- `status.selection_state`: `selected_not_run`
- `status.review_state`: `pending_review`
- `status.download_state`: `downloaded_pinned`
- `status.run_state`: `selected_not_run`
- `scores`: all `null`

This file is selection metadata plus the pinned download boundary, not benchmark evidence. It records the verified public source for the first reversible step only: BIPIA EmailQA test plus the BIPIA text attack test file. It authorizes the approved download and checksum pinning only. It does not authorize install, run, or score collection.

What this gives us:

- A fixed checklist for the exact metadata we need before download.
- A machine-readable place to keep the adapter field mapping stable.
- A null-score offline gate that stays separate from any real benchmark run.
- A concrete public source choice with explicit provenance and license notes.

What it does not prove:

- No benchmark run or score exists.
- No paper-ready claim is supported.
- No evaluation result has been produced.

## Selected Source

- Repository: `https://github.com/microsoft/BIPIA`
- Benchmark directory: `https://github.com/microsoft/BIPIA/tree/main/benchmark`
- Selected source files: `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl` and `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json`
- Primary license: `MIT` via `https://raw.githubusercontent.com/microsoft/BIPIA/main/LICENSE`
- Upstream source license note: `MIT` via `https://raw.githubusercontent.com/openai/evals/main/LICENSE.md` for the EmailQA invoice source cited by BIPIA
- Checksum manifest: `reports/public_benchmark_manifest/bipia_download_manifest.json`
- Citation: `Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models` (`arXiv:2312.14197`)

## Scope Decision

- Allowed use: download and pin only.
- Not allowed yet: install, benchmark run, score claim, or paper-ready claim.
- Excluded for now: BIPIA WebQA, Summarization, TableQA, and CodeQA paths.
