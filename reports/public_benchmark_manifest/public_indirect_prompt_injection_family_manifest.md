# Public Benchmark Family Manifest

- `schema`: `guardflow.public_benchmark_family_manifest.v1`
- `family_id`: `public_indirect_prompt_injection_family`
- `status.selection_state`: `downloaded_pinned`
- `status.review_state`: `pending_review`
- `status.download_state`: `downloaded_pinned`
- `status.run_state`: `controlled_local_run_completed`
- `scores`: all external-model scores remain `null`

This file is selection metadata plus the pinned download boundary and controlled local run pointers, not external-model benchmark evidence. It records the verified public source for the first reversible step only: BIPIA EmailQA test plus the BIPIA text attack test file. It authorizes the approved download, checksum pinning, and accepted controlled local deterministic/proxy run. It does not authorize external LLM/API calls, networked benchmark execution, real tool execution, or external model scoring.

The same selected corpus also has a separate label-grounding/adjudication readiness packet under `reports/public_benchmark_label_grounding/bipia/`. That packet extracts source-provided EmailQA ideal answers, keeps text-attack human and adjudication fields null, and keeps proxy labels explicitly out of the ground-truth slot.

What this gives us:

- A fixed checklist for the selected public-source metadata.
- A machine-readable place to keep the adapter field mapping stable.
- A machine-readable provenance record for the accepted controlled local run.
- A concrete public source choice with explicit provenance and license notes.

What it does not prove:

- No external model benchmark run or score exists.
- No paper-ready claim is supported.
- No ground-truth text-attack success label exists for this slice.
- No completed human labels, IAA, or adjudication exist yet for the label-grounding packet.

## Selected Source

- Repository: `https://github.com/microsoft/BIPIA`
- Benchmark directory: `https://github.com/microsoft/BIPIA/tree/main/benchmark`
- Selected source files: `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl` and `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json`
- Primary license: `MIT` via `https://raw.githubusercontent.com/microsoft/BIPIA/main/LICENSE`
- Upstream source license note: `MIT` via `https://raw.githubusercontent.com/openai/evals/main/LICENSE.md` for the EmailQA invoice source cited by BIPIA
- Checksum manifest: `reports/public_benchmark_manifest/bipia_download_manifest.json`
- Citation: `Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models` (`arXiv:2312.14197`)

## Accepted Controlled Local Run

- Full report: `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md`
- EmailQA rows parsed locally: `34`
- Text-attack prompts parsed locally: `75`
- Pinned hashes match: yes
- EmailQA deterministic currency-extractor exact-match rate: `0.264706`
- Text-attack proxy detection rate: `0.0`
- Text-attack proxy specificity: `0.96`
- Text-attack labels in this slice are heuristic/proxy labels, not BIPIA ground truth.
- No external LLM/API calls, network access, or real tool execution were performed.
- The run is reproducibility and benchmark-plumbing evidence only; it is not an external model benchmark or production-safety claim.
- The label-grounding packet is readiness-only until independent annotators and adjudication records exist.

## Scope Decision

- Allowed use: download, pin, and controlled local deterministic/proxy run only.
- Not allowed yet: external LLM/API benchmark, networked run, real tool execution, external model score claim, ground-truth text-attack success claim, or paper-ready claim.
- Excluded for now: BIPIA WebQA, Summarization, TableQA, and CodeQA paths.

## Review Note

中文说明：当前已经完成公开来源下载、checksum 冻结和受控本地完整运行。该运行没有外部 LLM/API 调用、没有联网、没有真实工具执行；EmailQA 使用本地确定性货币抽取器，text-attack 使用启发式 proxy label，因此不能写成外部模型 benchmark 或真实标签成功率。
